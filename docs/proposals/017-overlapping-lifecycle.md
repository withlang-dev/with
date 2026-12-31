# 017 — Overlapping Lifecycle Owners: Problem Characterization, Root Cause, and Reference-Language Analysis

**Status.** Problem characterization, reference study, and coordinator decision (Revision 2 — aligned with [017-runtime-architecture.md](017-runtime-architecture.md) after adversarial architecture review). Written to nail down what went wrong structurally in the Jupyter kernel architecture and how proven systems languages eliminate this entire class of defect.

---

## 1. Executive Summary

Across two separate attempts at the With Jupyter kernel — the deleted ~22K-line ORC engine ([D300](../meetings/2026-12-28-D300-the-session-engine-leaves-the-compiler.md), postmortem in [017-jupyter-engine.md §6A](../completed/017-jupyter-engine.md#6a-corrections-after-review)) and the unmerged M2c worker supervisor (`feat/jupyter-m2c`, 6 adversarial audit rounds across 19 → 13 → 13 → 8 → 7 → 4 findings) — the same fundamental architectural defect kept reappearing in different disguises:

> **Multiple concurrent components independently own, observe, mutate, and tear down the lifecycle of the same logical operation and the same OS resources.**

In M2b/M2c, this was not a single bug in one function. It was an **ownership topology** in which:

- **Five independent execution contexts** (`KernelServer` shell loop, `KernelServer` control loop, `KernelServer` IOPub loop, `ParentPoller` thread, and CLI `SIGTERM`/`SIGHUP` + `main` caller) can all initiate cancellation or shutdown concurrently;
- **Three independent state machines** (`ServerSharedState.LifecycleState`, `WorkerSupervisorState`, and the embedded worker's `WorkerJobState`) each track their own copy of "is a cell running?", "is cancellation active?", "is shutdown in progress?", and "is the worker alive?";
- **Two pipe reader threads**, **one heartbeat thread**, **one control/shell/IOPub thread trio**, **one parent poller**, **one transient compiler child**, and **one persistent worker child** are each managed through manual `i64`-encoded raw pointers, hand-rolled `refs: AtomicI64` reference counts, raw `AtomicI64` spinlocks, and boolean/integer flags.

Once lifecycle ownership is split across overlapping state machines like this, the state space explodes into the Cartesian product of their states (`|S_server| × |S_supervisor| × |S_worker| × |S_os_child| × |S_readers|`). Every bug fix in Rounds 1–6 plugged one reachable bad cell in that product by adding another flag, another lock, another phase number, or another cleanup list — which enlarged the product and created fresh edge cases for the next round.

This document does four things:

1. **Maps the exact overlapping ownership topology** in our current code (with exact file, type, lock, and state-transition citations).
2. **Catalogs the root causes**, including why With's current `lib/std/` pushed kernel code into raw-pointer C-in-With state machines.
3. **Analyzes nine reference systems** in `.reference/` (`Go`, `Rust`, `Evcxr`, `Zig`, `IPykernel`, `Blood`, `Swift`, `Julia`, `Vale`) to extract the concrete, proven mechanisms by which they make overlapping lifecycle owners impossible or structurally unrepresentable.
4. **Commits to the target coordinator architecture** (channel-driven single-owner coordinator on an OS thread, built directly on [017-runtime-architecture.md](017-runtime-architecture.md) Phases 0–3).

---

## 2. Exact Anatomy of the Problem in Our Current Codebase

### 2.1 The Four Overlapping Lifecycle Machines

In the M2b (`main`) + M2c (`feat/jupyter-m2c`) design, a single Jupyter execution + worker session is tracked simultaneously by four separate mutable state structures across four files:

| Layer | State Struct | File & Lines | Lifecycle Fields Owned | Locks / Atomics |
|---|---|---|---|---|
| **1. Server** | `LifecycleState` inside `ServerSharedState` | `src/compiler/kernel/Server.with:185-256` | `admitting`, `exec_active`, `backend_running`, `cancel_requested`, `cancel_in_flight`, `shutdown_state` (`0/1/2/3`), `shutdown_restart`, `pending_shutdown_replies`, `shutdown_finalized`, `backend_dead`, `deferred_shutdown`, `shutdown_err`, `stop_flag`, `worker_failed`, `shutdown_done`, `shell_alive`, `control_alive`, `iopub_alive` | `refs`, `lifecycle_lock`, `wire_lock`, `iopub_lock`, `poller_lock` (4 spinlocks + 21 atomics) |
| **2. Supervisor** | `WorkerSupervisorState` + `LiveWorkerProc` | `src/compiler/kernel/Worker.with:1337-1392` | `attached_backend`, `exec_active`, `exec_phase` (`0/1/2/3`), `finalized`, `shutdown_state` (`0/1/2`), `shutdown_err`, `pending_cleanup_err`, `unjoined_threads`, `cancel_flag`, `active_compile_pid`, `active_compile_reaping`, `active_worker_pid`, `active_worker_reaping`, `live_worker_raw`, `active_queue_raw`, `worker_was_live_in_gen`, `session_generation`, `reaped`, `stdout_eof`, `stderr_eof` | `refs`, `exec_lock`, `obs_lock`, `shutdown_lock`, `compile_pid_lock`, `worker_pid_lock` (5 spinlocks + 12 atomics) |
| **3. Worker process** | `WorkerJobState` (embedded source) | `src/compiler/kernel/Worker.with:636-646` | `ctrl_started`, `phase` (`0=idle / 1=run_req / 2=running / 3=reply_ready / 4=shutdown_req / 5=shutdown_done`), `ctrl_fd`, `run_seq`, `dylib_path`, `reply_fields` | `lock` spinlock + 2 atomics across 2 threads (`main` + `w_ctrl_loop`) |
| **4. Auxiliary controllers** | `ParentPollerShared`, `HeartbeatState`, `Cli` globals | `ParentPoller.with:42-52`, `Heartbeat.with:15-25`, `Cli.with:20-26` | `ParentPoller`: `stop_flag`, `firing_claim`, `fired_flag`, `stop_handle`; `Heartbeat`: `refs`, `stop_flag`, `alive`, `in_poll`; `Cli`: `G_KERNEL_TERM_SIGNAL` | Separate `refs`, `stop_flag`, `KernelPoller` wakeups, and `ServerStopHandle` retaining `ServerSharedState` |

On top of those four runtime state machines, **session binding state itself** was split across three artifacts:
- Live owned values in the worker's `SessionStore` (`lib/std/session/store.with`),
- Proposed/staged binding metadata in `cell_N.state.tsv` written by the compiler subprocess,
- Committed binding metadata in `state_gen_G.tsv` promoted by the supervisor via filesystem rename (`Worker.with:2544-2551`).

### 2.2 Who Can Mutate What — The Multi-Owner Contention Matrix

Every row below is an actual resource or transition in M2b/M2c that had **two or more independent entry points** able to act on it concurrently:

| Logical Operation / Resource | Competing Mutators in M2b/M2c | Exact Interleaving / Race That Happened |
|---|---|---|
| **Stopping the kernel** | (1) `control` thread receiving `shutdown_request` (`Server.with:714`), (2) `shell` thread receiving `shutdown_request` (`Server.with:867`), (3) `ParentPoller` calling `stop_handle.request_stop()` (`ParentPoller.with:136`), (4) `Cli` `should_stop_fn` observing `SIGTERM`/`SIGHUP` (`Server.with:1239`), (5) `KernelServer.stop_and_join()` / `Drop` (`Server.with:1864`), (6) IOPub/control error calling `srv_fail_worker` (`Server.with:393`) | Required `shutdown_state` (`0/1/2/3`), `pending_shutdown_replies`, `shutdown_finalized`, `deferred_shutdown`, `backend_dead`, and a custom synchronization hook `before_shutdown_pub_fn` just to verify simultaneous wire `shutdown_request` + `ParentPoller` death didn't double-finalize or skip backend shutdown. |
| **Cancelling an active cell** | (1) `Server.with` `srv_cancel_active_exec` (called in a 25ms retry loop from `srv_handle_shutdown`, `srv_iopub_worker_loop`, `srv_control_worker_loop`, and `stop_and_join`!), (2) `WorkerSupervisor.cancel()` direct public method, (3) `wrk_state_shutdown` 2ms retry loop, (4) `KernelIoSink.is_cancelled()` polled inside `Worker.with` | Created the `exec_phase` (`0/1/2/3`) completion-vs-cancellation race (`W7e-A`, `W7e-B`), the re-entrant `is_cancelled_fn` deadlock under `exec_lock` (`W7e-C`), and the Round 5 bug where `wrk_state_cancel` bypassed `SIGTERM` grace with a direct `with_exec_kill(wpid)`. |
| **Backend (`WorkerSupervisor`) lifetime** | (1) Caller holding `var sup: WorkerSupervisor`, (2) `KernelServer` holding `KernelBackend` (which retained a `refs` count on `WorkerSupervisorState`), (3) `KernelServer.stop_and_join()` calling `backend.shutdown()`, (4) Caller calling `sup.shutdown()` or `sup.execute_with_callbacks()` or `sup.state_path()` concurrently, (5) `Drop` of `KernelServer` vs `Drop` of `WorkerSupervisor` | Caused Round 1 P0-2 (backend lifetime disconnected from supervisor), Round 2 P0-1 (exclusive attachment didn't block direct execution on `sup`), Round 3 P0-1 (public raw fields on `KernelBackend`), Round 3 P0-2 (unsynchronized observer getters on `sup`), and required a 5-lock DAG (`shutdown_lock -> exec_lock -> {compile_pid_lock, worker_pid_lock} -> obs_lock`). |
| **OS Worker Child PID** | (1) `wrk_state_cancel` (previously killed PID directly), (2) `wrk_check_worker_idle_death`, (3) `wrk_run_dylib_on_worker` mid-cell probe, (4) `wrk_teardown_live_worker` polling loop + `wrk_signal_pgid_then_reap`, (5) `wrk_rollback_worker_startup` (7 sites), (6) `rt/darwin_aarch64.with`'s `with_exec_wait` (which itself silently sends `kill(-pid, SIGTERM/SIGKILL)` on timeout and mutates global `posix_active_child_pgid`!) | Caused ALL of Rounds 4, 5, and 6: double-reap risk, signaling `-pgid` after leader reap (PID reuse), `ECHILD` ownership loss not being terminal across two probe sites, `WaitError` clearing `active_worker_pid` without reaping, and `reap_pid_fn` returning `-1` being stored as `Some(-1)`. |
| **Pipe reader threads & event queue** | (1) Main execution thread reading `WorkerEventQueue` + updating `fence_seq`, (2) `stdout` reader thread pushing into queue + closing pipe, (3) `stderr` reader thread pushing into queue + closing pipe, (4) `wrk_teardown_live_worker` setting `stop_flag`, waking poller, and calling `join_reader_fn` | Caused Round 1 P1-3 (UAF when reader outlived failed join), Round 2 P1-4 (failed join leaked thread ownership), Round 3 P1-2 (retired queue reused across rollback/next worker), Round 3 P1-4 (backpressure deadlock when destructor printed during `SHUTDOWN`), and Round 4 P1-3 (silent abandonment of `unjoined_threads` on final `Drop`). |
| **Session binding state** | (1) Compiler subprocess staging `cell_N.state.tsv`, (2) Worker `SessionStore` committing bindings via `commit_tx()`, (3) Supervisor renaming `cell_N.state.tsv` → `state_gen_G.tsv` | If worker commits and supervisor rename fails, kernel must destroy the live session (`Worker.with:2547`). Worse, whole-cell `commit_tx()`/`rollback_tx()` cannot represent partial statement execution when a later statement panics (repeating the exact D292 fault from the deleted ORC engine). |

### 2.3 Why Rounds 1–6 Kept Finding New Bugs in the Same Spot

1. **Duplicate state representations drift out of sync.**
   `Server.with` has `LifecycleState.backend_running` and `LifecycleState.backend_dead`. `Worker.with` *also* has `exec_active`, `exec_phase`, `finalized`, and `shutdown_state`. `LiveWorkerProc` *also* has `reaped`. Because no single owner holds the authoritative state transition, every caller checks its own local boolean and takes action — so `Server` calls `backend.cancel()` in a 25ms polling loop while `Worker` is already transitioning from `phase 2` to `phase 3` or tearing down.
2. **Boolean flags represent impossible states.**
   `LifecycleState` alone has 10 boolean/integer fields; `WorkerSupervisorState` spreads child ownership across `live_worker_raw`, `(*w).pid`, `(*w).reaped`, `active_worker_pid`, and `active_worker_reaping` — allowing `active_worker_pid` to become `0` and `(*w).reaped` to become `true` even when no OS reap ever succeeded.
3. **Failure erases ownership instead of preserving it.**
   Whenever a wait, probe, or join failed (`WaitError`, `reap_pid_fn` returning `-1`, `join_reader_fn` returning `< 0`), the original code cleared the tracking variable (`active_worker_pid = 0`, `reaped = true`, `out_thread = 0`) and returned an error — silently dropping responsibility for a still-live OS thread or child process.
4. **Shared mutable heap pointers bypass With's own ownership model.**
   `ServerSharedState`, `WorkerSupervisorState`, `WorkerEventQueue`, `WorkerPipeReaderArgs`, `HeartbeatState`, and `ParentPollerShared` all escape With's borrow checker via `Box.new(...).into_raw() as i64`, manual `refs: AtomicI64` retain/release functions, and raw `*mut` pointer dereferences inside `unsafe` blocks.
5. **This is the exact same structural fault as D292 — one layer up.**
   In the deleted ORC engine ([017-jupyter-engine.md §6A.1](../completed/017-jupyter-engine.md#6a1-why-the-defects-survived) and [D292](../meetings/2026-12-24-D292-session-state-has-one-owner.md)), session binding state was spread across ~10 parallel tables. In M2b/M2c, we recreated the exact same multi-owner fault at the **runtime orchestration layer** across `Server`, `Worker`, `ParentPoller`, and the child process.

---

## 3. Root Cause Beneath the Surface: Why We Fell Into Raw C-in-With State Machines

Direct inspection of `lib/std/` and `rt/` revealed four concrete runtime gaps (all addressed directly by [017-runtime-architecture.md](017-runtime-architecture.md)):

1. **`lib/std/sync.with` (`Mutex[T]`, `RwLock[T]`, `Condvar`, `Barrier`) is spin-only on OS threads and uses copy-out/write-back for `ScopedMut`:**
   - `sync_mutex_lock_state` (`lib/std/sync.with:103-106`) busy-spins on OS threads (`sync_wait_for_progress()` is a no-op when `with_runtime_has_fibers() == 0`).
   - Although `Scoped[&T]` is generic (`lib/std/sync.with:161-174`), `ScopedMut[T]` (`L176-184`) copies out a value on enter and writes it back on exit (and `MutexGuard.exit()` is constrained to `T: Copy`), leaving no clean in-place `&mut T` / `Condvar` borrow-transition protocol for mutating a non-`Copy` state struct safely.
2. **`lib/std/channel.with` (`chan[T]`) cannot block OS threads:**
   - Calling `rx.recv()` or `tx.send()` from an OS thread without active fibers hits a false `#1000` deadlock panic (`rt/channel_runtime.with:226`), forcing OS threads into shared-memory queues behind raw spinlocks + `KernelPoller.wake()`.
3. **`lib/std/thread.with` (`JoinHandle`, `spawn_os`) does not enforce single-join or generic `T: Send` results:**
   - While `rt/rt_core.with:2482-2544` already releases D63-tagged heap closure environments, `lib/std/thread.with:29-35` only exposes `fn() -> i32` (not arbitrary generic `T: Send` returns) and borrows `&JoinHandle` on `join()` instead of consuming it by move — permitting double-join UAF and leaked handles while colliding join errors with negative `i32` returns.
4. **`lib/std/process.with` (`Child`) couples pipes, killing, and reaping into one indivisible `&mut` struct and hides OS errors:**
   - `stdin`/`stdout`/`stderr` (`lib/std/process.with:181-188`) cannot be `.take()`n independently; `try_wait()` (`L267-271`) caches `ended = Some(-1)` on wait failure (causing `Drop` to skip killing/reaping!); `kill()` requires `&mut` on the whole `Child`; and `rt/darwin_aarch64.with:1780-1826` races global `posix_piped_*` arrays and mutates global `posix_active_child_pgid` + `SIGPIPE`.

**Takeaway:** Without OS-thread-capable `chan[T]`, non-spinning `std.sync`, move-consuming `JoinHandle`s, and a split-capability `Child` / `SignalHandle`, *every* multi-threaded subsystem in With is forced downward into C-style shared mutable pointers and ad-hoc lock hierarchies.

---

## 4. How Our Reference Languages Solve Overlapping Lifecycle Owners

We inspected all nine relevant codebases in `.reference/` to see how mature languages and real kernels prevent this exact failure mode. Every single one eliminates overlapping lifecycle owners using one (or a deliberate combination) of **five fundamental architectures**.

---

### Pattern A — Single-Owner Event Loop / Channel-Confined Loops (No Cross-Owner Mutation)

#### 1. IPykernel (`.reference/ipykernel`)
- **Files:** `ipykernel/kernelapp.py:431-561, 756-783`, `ipykernel/kernelbase.py:407-549, 602-689, 1016-1085, 1179-1305, 1620-1660`, `ipykernel/subshell_manager.py:35-274`, `ipykernel/socket_pair.py:12-50`, `ipykernel/iostream.py:47-357`, `ipykernel/thread.py:34-57`, `ipykernel/parentpoller.py:19-64`.
- **Key mechanism:** Every socket and registry belongs to exactly one event-loop thread (`ShellChannelThread`, `IOPubThread`, `ControlThread`). Zero direct cross-thread mutation: `control` posts JSON commands over an `inproc` ZMQ `PAIR` socket to `ShellChannelThread`, which asserts thread confinement. `shutdown_request` schedules `io_loop.stop`; `ParentPollerUnix` does not race teardown.

#### 2. Julia (`.reference/julia` + `libuv`)
- **Files:** `base/process.jl:3-156, 254-361, 442-495, 762-875`, `base/libuv.jl:44-80, 120`, `src/jl_uv.c:136-191, 418-496, 547-580`, `base/stream.jl:130-202, 764-819`, `base/cancellation.jl:1-85`.
- **Key mechanism:** One event loop (`jl_io_loop`) + one serialization gate (`jl_uv_mutex`) serializes `uv_spawn`, `uv_process_kill`, `uv_close`, and child-exit callbacks, replacing per-object lock matrices. Consumers get a read-only `CancellationToken`; only the owner holds `CancellationTokenSource`.

---

### Pattern B — Split Authority + Channel / Handle Handoff (Signal vs. Reap)

#### 3. Evcxr (`.reference/evcxr`)
- **Files:** `evcxr_jupyter/src/core.rs:32-40, 60-294, 320-528`, `evcxr_jupyter/src/connection.rs:24-112`, `evcxr/src/eval_context.rs:50-62, 513-555, 682-691, 898-985`, `evcxr/src/child_process.rs:15-193`.
- **Key mechanism:** Strict 4-role split: `handle_control` is the sole shutdown coordinator (using `ConnectionGroup` drop-barrier); `handle_shell` serializes requests over a channel; `EvalContext` is the **sole reaper and restarter**; `interrupt_request` holds only a signal-only handle, never locking `EvalContext`, never reaping, never restarting. Rule at `core.rs:32`: *"Each thread should lock at most one mutex at a time."*

#### 4. Go (`os/exec`, `os`, `context`) (`.reference/go`)
- **Files:** `src/os/exec/exec.go:147-354, 435-445, 633-1019`, `src/os/exec.go:27-193, 303-332`, `src/os/exec_unix.go:32-112`, `src/os/wait_waitid.go:1-37`, `src/os/wait_unimp.go:1-21`, `src/context/context.go:68-159, 300-558`.
- **Key mechanism:**
  - **Unbuffered channel ownership handoff (`Cmd.Wait` vs `Cmd.watchCtx`):** `Cmd.Wait()` is the sole reaper; `watchCtx` transfers cancellation ownership cleanly across an unbuffered `ctxResult` channel (strict happens-before, zero shared-state mutexes).
  - **`os/exec_unix.go` `sigMu` + `statusDone` separation:** `pidSignal` takes `sigMu.RLock()` and checks `statusDone`; `pidWait` marks `statusDone` and drains `sigMu.Lock()/Unlock()` before releasing the PID. *(Important Darwin reality: Go's `wait_waitid.go:5-8` explicitly excludes Darwin due to issue `#19314`, falling back to `wait_unimp.go:8-20` which leaves a narrow blocking-wait race on macOS! In With we preserve Go's `sigMu` + `statusDone` design and close that Darwin gap with `kqueue` `EVFILT_PROC` wake-to-probe + non-blocking `wait4(WNOHANG)` under the short `sigMu` gate — see [017-runtime-architecture.md §3.5](017-runtime-architecture.md#35-darwin-process-supervision-r2-signals-r3--d292-session-transactions-phase-3).)*

---

### Pattern C — Static / Linear Ownership & Lexical Structured Concurrency

#### 5. Rust (`std::process::Child`) (`.reference/rust`)
- **Files:** `library/std/src/process.rs:163-224, 1927-2008, 2294-2434`, `library/std/src/sys/process/unix/unix.rs:52-164, 956-1143`.
- **Key mechanism:** Compile-time exclusive `&mut self` for `kill`/`wait`/`try_wait`; decoupled `.take()`able `stdin`/`stdout`/`stderr`; sticky `status: Option<ExitStatus>` cached **only upon confirmed OS reap** (never on error); live `Process` separated from terminal `ExitStatus`.

#### 6. Zig (`std.process.Child` & `std.Io`) (`.reference/zig`)
- **Files:** `lib/std/process/Child.zig:1-39, 89-153`, `lib/std/process.zig:507-557`, `lib/std/Io/Threaded.zig:15279-15531`.
- **Key mechanism:** Minimal 2-state struct (`id: ?Id`). **Cautionary upstream lesson (`Threaded.zig:15394`):** Zig's `childWait` unconditionally nulls `child.id` via `defer` even on `error.Canceled` before reaping, disabling `defer child.kill(io)` — confirming why **a failed or canceled wait must NEVER clear ownership state.**

#### 7. Blood (`.reference/blood`)
- **Files:** `std/tasks.blood:23-135, 342, 1645-1785`, `std/rt/task_box.blood:1-207`, `std/sys/process/capture.blood:5-31, 162-215`.
- **Key mechanism:** `linear` single-consumer handles (`close(move c)` / `abort(move c)`); stack-pinned single-owner `ScopeFrame`; 2-party additive atomic box (`DONE | CANCELLED`, second party drops and frees).

---

### Pattern D — Actor Isolation + Single-Atomic-Word State Machines

#### 8. Swift Concurrency (`.reference/swift`)
- **Files:** `include/swift/Concurrency/Actor.h:24-67`, `stdlib/public/Concurrency/Actor.cpp:947-1480, 1606-2245`, `TaskGroup.cpp:156-654`, `Task.cpp:1795-1848`.
- **Key mechanism:** Single draining owner mutates actor state while external callers only push commands to an inbox; teardown is an explicit `Zombie_ReadyForDeallocation` state drained by the sole owner.

---

### Pattern E — Unique Destruction Authority + Generational Handles

#### 9. Vale (`.reference/Vale`)
- **Files:** `DestructorCompiler.scala:52-84`, `Backend/src/region/common/hgm/hgm.cpp:784-812`.
- **Key mechanism:** Exactly one `OwnT` holder can destroy a resource; observers hold non-owning generation-tagged handles whose drop is a no-op and whose stale generation fails deterministically after owner destruction.

---

## 5. Cross-Language Synthesis: The Six Universal Invariants

| # | Universal Invariant | Who Demonstrates It | How M2b/M2c Violated It | Governing With Law |
|---|---|---|---|---|
| **I1** | **One authoritative owner mutates each lifecycle state machine.** Other threads/components only send typed commands, events, or revocable signal requests — never reach into the state to reap, close, or tear down. | IPykernel, Swift Actors, Evcxr, Julia | `Server` + `Worker` + `ParentPoller` + `Cli` all tracked and mutated overlapping `exec`/`cancel`/`shutdown` flags directly. | **Law 3**, **D292** |
| **I2** | **Encode lifecycle as a small explicit sum-type / single-word FSM, never a bag of independent booleans.** Make illegal states unrepresentable. | Swift, Go (`statusOK/Done/Released`), Zig, Julia, Blood | `LifecycleState` (10 flags) × `WorkerSupervisorState` (10+ flags) × `LiveWorkerProc` × `WorkerJobState` created thousands of representable states. | **Law 3**, **Law 7** |
| **I3** | **Separate external triggers ("request cancel / signal") from authoritative teardown ("reap / restart / free").** External cancel handles are generation-bound and revocable so stale requests can never terminate a later execution or restarted worker. | Evcxr (`control` signals; `EvalContext` reaps on EOF), Go (`CancelFunc` vs `Cmd.Wait`), Julia, Vale | `Server` called `backend.cancel()` in a 25ms polling loop while `Worker.cancel()` directly killed PIDs and `Server.stop_and_join()` raced `sup.shutdown()`. | **Law 5**, **Law 14** |
| **I4** | **Ownership transfers happen across ONE explicit synchronization boundary (channel handoff, consuming move, or two-party atomic quiescence), never via polling `alive` flags.** | Go (`ctxResult` channel), Blood (`move` + 2-party atomic box), Evcxr (`ConnectionGroup`), Swift (`Zombie` handoff) | Manual `refs: AtomicI64` + polling `while (*st).exec_active != 0: sleep(2)` + polling `while shell_alive != 0: sleep(2)`. | **Law 5**, **Law 14** |
| **I5** | **A failed or canceled observation NEVER clears ownership of an OS resource.** Ownership ends ONLY on confirmed OS reap (`wait4` returning terminal status) or proven OS authority loss (`ECHILD`), guarded by an exclusive reaper with short non-blocking signal/reap exclusion (never holding the signal lock across a blocking wait). | Rust (`Option<ExitStatus>` cached only on confirmed reap), Go (`sigMu` + `statusDone` separation, closed on Darwin via `EVFILT_PROC` + non-blocking `wait4`), Julia (`iolock`); Zig's `defer childCleanup` bug proves the danger of violating this. | `Worker.with` cleared `active_worker_pid = 0` and set `reaped = true` on `WaitError` and negative reap `-1`; `lib/std/process.with` cached `ended = Some(-1)`. | **Law 4**, **Law 7** |
| **I6** | **Lifecycle orchestration uses trivial lock discipline: zero locks (single-owner channel/event-loop) OR at most one lock held at a time.** *(Low-level internal runtime sync algorithms like multi-channel `selectgo` may acquire multiple locks only with deduplication, total address order, and zero user callbacks under lock — never lifecycle orchestration!)* | Evcxr, Go `os/exec`, Julia, IPykernel | M2c required a 5-lock acyclic DAG (`shutdown_lock -> exec_lock -> {compile_pid_lock, worker_pid_lock} -> obs_lock`) plus `Server`'s 4 spinlocks. | **Law 3**, **Law 11** |

---

## 6. Why Splitting Into 4 Systems Directly Attacks This Root Cause

1. **System 1 — Transport (`zeromq/libzmtp` migrated corpus + WCL + `std.zmtp`):**
   Pure wire framing and socket roles (`#4084`). Zero knowledge of Jupyter execution, shutdown policies, abort snapshots, or worker processes.
2. **System 2 — Native Darwin Process & Runtime Foundation ([017-runtime-architecture.md](017-runtime-architecture.md) Phases 0–3):**
   Go-ported `ForkLock` + `forkExec` + `osinit_hack` (+ `posix_spawn` route for multithreaded foreign-library hosts) + split `Child` (`.take_stdin/stdout/stderr()`) + revocable `SignalHandle` + Darwin exclusive reaping (`probe → NOTE_EXIT → probe → park → probe` under short `sigMu` + `wait4`, proven by Phase 3 acceptance tests) + OS-thread-capable `chan[T]` & `std.sync` + `kqueue` reactor + D292 statement-level session transactions. The kernel never touches raw `waitpid`, `kill(-pgid)`, `proc_listpids`, or `O_NONBLOCK` directly.
3. **System 3 — Single-Owner Session Coordinator + Standalone Worker (`with-session-worker`):**
   One single-owner coordinator owns the session lifecycle (`Idle | Compiling | Running | Draining | Lost | Closing | Closed`), talks to the standalone worker over private inherited pipes (no loopback TCP auth listener, no string-embedded source), and advances committed declarations **strictly from worker-acknowledged D292 statement deltas**.
4. **System 4 — Jupyter Protocol Server (`with-kernel` executable launched by `with kernel`):**
   Thin wire protocol adapter translating Jupyter `shell`/`control`/`iopub`/`stdin`/`hb` messages into typed commands sent to the single-owner Session Coordinator and forwarding coordinator events back to IOPub/routers — holding **no** second copy of execution/cancellation/worker lifecycle state.

---

## 7. Committed Coordinator Architecture (Phase 4 of `017-runtime-architecture.md`)

Rather than deferring the concurrency choice until after the runtime lands, we commit now to the cleanest isolation boundary:

1. **Channel-Driven Single-Owner Coordinator on an OS Thread (initially):**
   - Built directly on [017-runtime-architecture.md](017-runtime-architecture.md) Phases 1–3 (`chan[T]`, `std.sync`, Go-ported `Child` + `SignalHandle`).
   - Isolates process ownership and D292 session transactions from any ongoing fiber-scheduler optimizations, while using the exact same typed command/event channels if moved onto fibers later.
   - Dedicated thin socket loops (`shell`, `control`, `iopub`, `hb`) own **only** their own sockets and communicate exclusively via typed channels with the single-owner Coordinator (which is the **sole** mutator of session state and the **sole** reaper/restarter of the worker `Child`).
2. **Generation + Execution-ID Bound Commands, Queue Policy, & Control Priority (Phase 4 Acceptance Conditions):**
   - Every command and cancellation carries `{ session_gen, exec_id, req_id }`, and cancellation validates **both `session_gen` and `exec_id`** (two consecutive cells share one `session_gen`!). A stale interrupt or cancel arriving after a cell finishes or a worker restarts is dropped harmlessly — it can never kill the next cell or restarted worker.
   - Define explicit bounded coordinator/IOPub queue capacities, overflow policy, control-channel priority, and shutdown acknowledgement so a saturated IOPub queue cannot starve `interrupt_request`, `shutdown_request`, or worker pipe draining (enqueue and wire publication remain distinct events; proven by Phase 4 backpressure stress tests).
3. **Unified External Termination (`ParentPoller`, `SIGTERM`, `shutdown_request`):**
   - `ParentPoller`, `std.signal` (`SIGTERM`/`SIGINT`), and `control` `shutdown_request` all converge by posting one typed `StopRequested(reason)` event into the Coordinator's inbox — zero shared `LifecycleState` mutation and zero race between simultaneous triggers.
4. **D292 Authoritative Session State (Landed in Phase 3 Before Coordinator Integration):**
   - The Coordinator treats the worker's acknowledged statement-delta + generation reply as the single source of truth for committed bindings (never inferring committed state from a compiler-staged TSV alone, and transitioning to `Lost` on ambiguous/unacknowledged worker death).

---

## 8. Key Citations Summary

- **Our repo:**
  - [017-runtime-architecture.md](017-runtime-architecture.md) (foundational Go-ported runtime redesign)
  - `src/compiler/kernel/Server.with:185-256, 360-440, 463, 714-850, 1864-1990` (`LifecycleState`, `ServerSharedState`, publication fence, shutdown/cancel races)
  - `/Users/eric/.local/with-staging/jupyter-m2c/src/compiler/kernel/Worker.with:636-646, 1337-1392, 1556-1645, 1831-1985, 2544-2551` (`WorkerSupervisorState`, `LiveWorkerProc`, `WorkerJobState`, child reap/ownership)
  - `/Users/eric/.local/with-staging/jupyter-m2c/src/compiler/kernel/ParentPoller.with:42-150`, `Heartbeat.with:15-212`, `Cli.with:390-468`
  - `lib/std/sync.with:42-184`, `lib/std/channel.with:1-58`, `lib/std/thread.with:1-35`, `lib/std/process.with:180-296`, `rt/darwin_aarch64.with:1475-1505, 1780-1826`
  - `docs/mission.md` (Laws 3, 4, 5, 7, 10, 14), `docs/meetings/2026-12-24-D292-session-state-has-one-owner.md`, `docs/completed/017-jupyter-engine.md` (§6A)
- **Reference codebases (`.reference/`):**
  - **Go:** `.reference/go/src/os/exec/exec.go:633-1019`, `src/os/exec.go:27-332`, `src/os/exec_unix.go:32-112`, `src/os/wait_waitid.go:1-37`, `src/os/wait_unimp.go:1-21`, `src/context/context.go:383-558`
  - **Rust:** `.reference/rust/library/std/src/process.rs:163-2434`, `src/sys/process/unix/unix.rs:956-1143`
  - **Evcxr:** `.reference/evcxr/evcxr_jupyter/src/core.rs:32-528`, `connection.rs:24-112`, `evcxr/src/child_process.rs:15-193`, `eval_context.rs:50-691`
  - **Zig:** `.reference/zig/lib/std/process/Child.zig:1-153`, `process.zig:507-557`, `Io/Threaded.zig:15393-15531`
  - **IPykernel:** `.reference/ipykernel/ipykernel/kernelbase.py:407-1660`, `subshell_manager.py:35-274`, `iostream.py:47-357`, `parentpoller.py:19-64`
  - **Blood:** `.reference/blood/std/tasks.blood:23-2319`, `std/rt/task_box.blood:1-207`, `std/sys/process/capture.blood:5-215`
  - **Swift:** `.reference/swift/stdlib/public/Concurrency/Actor.cpp:947-2245`, `TaskGroup.cpp:156-1931`, `Task.cpp:1795-1848`, `TaskStatus.cpp:51-1017`
  - **Julia:** `.reference/julia/base/process.jl:3-875`, `src/jl_uv.c:136-580`, `base/stream.jl:130-819`, `base/cancellation.jl:1-85`
  - **Vale:** `.reference/Vale/Frontend/.../types.scala:17-76`, `DestructorCompiler.scala:52-84`, `Backend/.../hgm.cpp:271-812`, `docs/concurrency/ConcurrencyRegions.md:1-24`
