# With Jupyter Kernel Engine

**Status.** Ground-up proposal (Revision 3 — Gated Risk-Managed Plan), 2026-12-29. Replaces the pre-D300 revision that assumed the deleted 22K-line ORC engine stayed. The previous engine was removed on 2026-12-28 ([D300](../meetings/2026-12-28-D300-the-session-engine-leaves-the-compiler.md); historical record in [017-jupyter-engine.md](../completed/017-jupyter-engine.md)).

**Initial commitment.** **Milestone 1 ("Two cells") ONLY.** Before writing any Jupyter protocol code or amending the specification, prove the worker + shared-library + shared-allocator foundation on macOS, Linux, and Windows with two independently compiled cells sharing one owned `List`. Rulings **J1–J3** are deferred until experimental evidence exists — only experimental authorization for Milestone 1 is needed to begin.

**Scope.** **Headless Jupyter kernel engine ONLY. Zero UI.**
- **Reference:** `.reference/ipykernel` (v7.4.0, Jupyter Wire Protocol 5.3) and `.reference/evcxr` (v0.23.0, for compiled-language worker isolation).
- **Goal:** Replicate `ipykernel` for With through small, independently approved milestones — without repeating the 22K-line sunk cost of the removed engine.
- **CLI surface (two commands, nothing else — introduced at Milestone 2):**
  - `with kernel -f <connection_file>` (runs the headless kernel, matching `python -m ipykernel_launcher -f {connection_file}`)
  - `with kernel install [--user | --sys-prefix]` (writes `kernel.json` with `"interrupt_mode": "message"`, matching `ipykernel/kernelspec.py:47-69`)
- **Platform:** Proven on **macOS, Linux, and Windows** starting at Milestone 1 (no macOS-only JIT or platform-specific DWARF/SEH personality code).
- **Cell model ([D299](../meetings/2026-12-28-D299-a-cell-is-always-an-implicit-main.md), [§29.15](../spec/029_lexical-and-binding-rules.md#2915-scripts-top-level-statements)):** **Every cell is strictly an implicit `main` — no `fn main` function.** Enforced from Milestone 1 onward: top-level statements run in order, declaring `fn main` in a cell is always a compile error, and no `main` symbol exists in the session.

---

## 1. Architectural Invariants (Why the Previous Engine Failed)

D300 deleted 21,967 lines across 62 files. After all that work, the removed engine was still macOS-only, accumulated 96 tracked defects (including safe-code use-after-free bugs), failed 11 of 42 `ipykernel` tests, could not interrupt `sleep` or `tcp_accept`, and could not link `spawn`.

Rather than targeting line counts, this design enforces **seven structural invariants** across every milestone:

| # | Invariant | What it eliminates from the removed engine |
|---|---|---|
| **1** | **One owner per fact (Law 3).** ONE `SessionStore` (with binding generations) in the worker owns live values, states, and borrow guards; ONE `CellRegistry` in the kernel owns committed declarations; ONE small `VersionDispatchTable` in the worker owns same-ABI function redirection (M5). | Eliminates `SemaFork` (1,224-field struct copy) and the 10 parallel name-keyed session tables sprayed into `Sema`/`MIR`/`Codegen`. |
| **2** | **One native execution pipeline (Law 9).** Each cell compiles independently into a native shared library (`.dylib`/`.so`/`.dll`) via `Sema -> MIR -> LLVM -> lld -shared` and loads via `dlopen`/`LoadLibrary` inside a **separate worker child process** sharing one runtime and allocator. | Eliminates in-process LLVM ORC JITLink, macOS `allow-jit` entitlements, Windows entryless-PE JIT code, and `dup2` pipe hacks on the kernel's own descriptors. |
| **3** | **Preserve language guarantees via loud refusal (Law 7).** Unsupported operations in intermediate milestones produce explicit diagnostics — never silently weakening ownership, destruction, or rebinding guarantees to make a prototype pass. Early milestones are internal engineering prototypes; shipping a public kernel requires a separate decision. | Eliminates silent UB, half-implemented semantics, and premature public promises. |
| **4** | **One cleanup plan, proven at its own go/no-go gate (M4, §10.10 & §18.5c).** Portable session cleanup and bundle-admission principles are proven on all three OSes before finalizing J1 or amending D285. | Eliminates building a large kernel on unproven unwinding assumptions or silently skipping external resource obligations across unverified frames. |
| **5** | **No kernel-specific language semantics (Law 9).** Plain compiler/stdlib issues (`#4070`–`#4073`) land independently on `main` as needed. Scripts and cells obey the same rules; every cell is strictly implicit-main (D299) from M1 onward. | Eliminates the 7-branch `session_shown` kernel hack, library name leaks, and accepting `fn main` inside cells. |
| **6** | **Zero implementation dependencies in ordinary programs (Law 14).** Ordinary `with build`/`with run` binaries pay zero runtime, ABI, or code-size cost for session unwinding or checkpoints. | Prevents session hooks from leaking into ordinary compiled code. |
| **7** | **Strict `ipykernel` minimality, real-wire testing (M2+), and honest memory bounds (M8).** Headless kernel only; verified over real ZMQ sockets with both pure-With tests and real Python `jupyter_client` from M2 onward. Cell dylibs unload (`dlclose`/`FreeLibrary`) only when refcount is zero and no OS-global TLS/C `atexit` registration pins them; otherwise reclaimed cleanly on worker restart. | Eliminates UI/REPL/notebook/debugger/time-travel/magic scope creep, in-process test blind spots, and unsafe `dlclose` hazards. |

---

## 2. Gated 8-Milestone Plan (Sole Initial Commitment: Milestone 1)

Every milestone has explicit acceptance criteria and a genuine **go/no-go decision point** before proceeding.

### Milestone 1 — Two Cells *(Sole Initial Commitment — Go/No-Go Gate 1)*

This is the **entire** initial commitment. No Jupyter protocol, no unwinding, no redefinition, no async — a small test harness drives the worker directly to prove whether the cross-platform shared-library foundation actually works.

```with
// Cell 1
var numbers = [1, 2, 3]

// Cell 2
numbers.push(4)
print(numbers.len())
// Expected stdout: 4
```

**Requirements (all must pass before authorizing Milestone 2):**
1. Compile each cell independently into a native shared library (`.dylib` / `.so` / `.dll`) via With's own compiler and embedded `lld`.
2. Load both shared libraries into the **same** worker child process via `dlopen` / `LoadLibrary`.
3. Share **one** runtime and allocator (`libwith_session_rt.{dylib,so,dll}`) across the worker and both cells.
4. Preserve the actual owned `List` across cells in `SessionStore` (never re-execute Cell 1).
5. Enforce strict implicit-main: declaring `fn main` in a cell fails with an explicit compile error.
6. Refuse any unsupported feature cleanly with an explicit diagnostic (never silently weaken ownership or drops).
7. Destroy `numbers` **exactly once** on normal worker shutdown, passing the **debug allocator** (zero leaks, zero double frees) on **macOS, Linux, and Windows**.

### Explicitly Deferred Out of Milestone 1

| Feature | Introduced at |
|---|---|
| Compiler/stdlib issues `#4070`–`#4073` | Independently on `main`, as needed |
| Jupyter wire protocol, sockets, HMAC, heartbeat | Milestone 2 |
| Explicit worker crash & session-loss reset | Milestone 2 |
| Ordinary synchronous multi-cell With, automatic final-expr `:?`, `stdin` | Milestone 3 |
| Recoverable panics, §10.10 cleanup, Python-style tracebacks | Milestone 4 |
| 3-tier interrupts preserving bindings | Milestone 4 |
| Function & type redefinition, `VersionDispatchTable` (`operation(10) == 30`) | Milestone 5 |
| Async execution, per-fiber cleanup, background task attribution (D291) | Milestone 6 |
| Foreign libraries (`c_import`), `.wo` bundle admission (§18.5c), callbacks, `spawn` | Milestone 7 |
| `is_complete`, `complete`, `inspect`, `history`, `user_expressions`, rich MIME | Milestone 8 |
| Warm `SemaPreludeSnapshot`, refcounted dylib unloading, full 41-test conformance | Milestone 8 |

### Milestone 2 — A Real Jupyter Notebook *(Go/No-Go Gate 2)*

Connect the proven Milestone 1 worker to the **smallest useful Jupyter wire implementation** (Protocol 5.3 over pure-With ZMTP 3.0):
- `with kernel install` (`"interrupt_mode": "message"`) and `with kernel -f <conn.json>` discovery/port-0 merge (`0600`).
- Connection file, HMAC-SHA256 authentication + replay filter, and dedicated-thread heartbeat.
- `kernel_info_request`, `execute_request` / `execute_reply`, `shutdown_request` (including `restart`), and minimal `comm_info`/`comm_open` (close unknown targets).
- Stdout and stderr streaming (dual drain fences), `status` (`starting` / `busy` / `idle`), and compilation error reporting.
- Explicit worker-crash session-loss contract (§4.5): reset both `CellRegistry` and `SessionStore`, preserve history, never auto-replay cells, allow fresh cells immediately.
- **Gate:** Verified against both a pure-With wire client **and real Python `jupyter_client`**, then open **JupyterLab** and run the exact two Milestone 1 cells (`var numbers = [1, 2, 3]` -> `numbers.push(4); print(numbers.len())` -> `4`) with genuine persistent native state. *(Because the Kernel wire process and Worker process are decoupled across OS pipes, 100% of Milestone 2 survives unchanged regardless of unwinding choices in Milestone 4.)*

### Subsequent Milestones (M3–M8)

| Milestone | Capability | Go/No-Go Gate & Rulings |
|---|---|---|
| **3. Ordinary synchronous With** | Multiple types, structs, helper functions, moves/rebindings across cells, automatic final-expression `:?` display (1,000-item cap, once `#4070` / J3 lands), `stdin` (`read_line(prompt)`, once `#4073` lands), `stop_on_error` queue abort, `display_data` (plain text). | Synchronous multi-cell matrix + `test_simple_print`, `test_raw_input`, `test_execute_stop_on_error`, `test_message_order` pass via `jupyter_client`. *(J3 ruled independently via `#4070`.)* |
| **4. Recoverable panics & 3-tier interrupts** | Portable cleanup stack covering §10.10 synchronous obligations (partial aggregate init, moved fields, destructor panics, D296 exception), Python-style `Cell In[N], line L` tracebacks (with `#4072`), and 3-tier cross-platform interrupts (§4.4: MIR checkpoints + interruptible runtime wait hub + Tier-3 forced kill). | **Architectural Go/No-Go Gate 3:** Exactly-once cleanup under debug allocator on panic + CPU-loop and blocking `sleep`/`tcp_accept`/`read_line` interrupts preserving earlier bindings on macOS, Linux, and Windows. **Finalize J1 and amend D285 here based on evidence.** |
| **5. Function & type redefinition** | `VersionDispatchTable` (`operation(10) == 30`, §9.1), presentation-free unchanged re-run identity (Law 13), type redefinition with `type_hash` mismatch errors (D296), changed-signature handling per J2b. | Redefinition matrix (stored `fn`, closures, trait objects, unchanged type re-run, changed struct field, changed signature) passes. **Finalize J2 / J2b here.** |
| **6. Async execution & background tasks** | Per-fiber cleanup stacks, suspending `async scope` child-task joins, idle fiber ticking, `in_use` task borrow guard, tagged per-cell output attribution (D291), async interrupt. | `test_print_to_correct_cell_from_asyncio`, `test_async_await`, `test_async_interrupt`, and `in_use` mutation-guard tests pass. |
| **7. Foreign library integration** | `c_import`, native libraries, `.wo` bundle admission boundaries (§18.5c), foreign callbacks & re-entry, subprocesses (`spawn`). | `test_subprocess_{print,noprint,error}`, `test_shutdown_subprocesses`, `c_import` + bundle containment tests pass. |
| **8. Full `ipykernel` conformance & performance** | `is_complete`, `complete`, `inspect`, `history`, `user_expressions`, `connect_request`, control-channel `execute_request`, rich MIME `display_data`, warm `SemaPreludeSnapshot`, refcounted dylib retirement. | **All 41 applicable upstream tests** (§5) + transport suites pass in both pure-With harness and real `jupyter_client` across **macOS, Linux, and Windows**, plus live JupyterLab acceptance. |

---

## 3. Target `ipykernel` Surface (Minimal & Essential — Built Incrementally in M2–M8)

Derived from `.reference/ipykernel` (v7.4.0) and `jupyter_client` (v7.4.9).

### 3.1 Wire Protocol & Sockets (M2)
- **5 ZeroMQ sockets** over one pure-With ZMTP 3.0 implementation on existing `std.net`, `std.crypto.hmac`, `std.json`, and `std.thread`: `shell` (`ROUTER`), `iopub` (`PUB`, dedicated thread), `stdin` (`ROUTER`), `control` (`ROUTER`, dedicated thread), and `hb` (`ROUTER`/echo, dedicated thread) (`ipykernel/kernelapp.py:356-425`, `heartbeat.py:106-143`).
- **Connection file (`kernelapp.py:259-353`):** `tcp` (`*` -> `"0.0.0.0"`) and `ipc`; port `0` ephemeral bind with 100× `EADDRINUSE` retry and merge-back (`0600`) preserving unknown keys; cleanup only if kernel-created; `JPY_PARENT_PID` / `JPY_INTERRUPT_EVENT` parent-death exit (`parentpoller.py:19-144`).
- **Framing & HMAC-SHA256 (`jupyter_client/session.py:139, 452-477, 899-900, 1051-1062`):** Protocol `"5.3"`; `[ident..., "<IDS|MSG>", hex_hmac, header, parent_header, metadata, content, buffers...]`; HMAC over the 4 JSON frames only (disabled if `key == ""`), constant-time verify, bounded replay `digest_history` (65,536); malformed frames log and drop without crashing loops (`tests/test_kernel_direct.py:119-182`).
- **`kernel.json`:** Sets `"interrupt_mode": "message"`; idle kernel ignores `SIGINT`; publishes IOPub `status: "starting"` on boot (`kernelbase.py:612`).

### 3.2 Essential Message Handlers

Every handled request on `shell` or `control` is bracketed by IOPub `status: "busy"` before and `status: "idle"` after (`kernelbase.py:372, 390, 441, 531`).

| Inbound `msg_type` | Channel | Milestone | Essential behavior (`ipykernel` reference) |
|---|---|---|---|
| `kernel_info_request` | `shell`, `control` | M2 | `protocol_version: "5.3"`, `implementation: "with_kernel"`, `language_info` (`codemirror_mode: "rust"`), `supported_features: []` (`kernelbase.py:984-1005`, `ipkernel.py:209-221`). |
| `execute_request` | `shell` (M2), `control` (M8) | M2–M8 | `code`, `silent`, `store_history`, `user_expressions`, `allow_stdin`, `stop_on_error`; `execute_input` when `!silent`; `stop_on_error` aborts only queued `execute_request`s (`kernelbase.py:300-307, 454-463, 827-895`). |
| `shutdown_request` | `control`, `shell` | M2 | Cancel/join tasks, drop `SessionStore`, terminate worker process group (`SIGTERM`->`SIGKILL`), reply `shutdown_reply` on channel **and** IOPub, exit (`kernelbase.py:1049-1077, 1623-1656`). |
| `interrupt_request` | `control` | M4 | Drives 3-tier interrupt (§4.4); replies `interrupt_reply {status: "ok"}` (`kernelbase.py:1026-1047`). |
| `comm_info_request`, `comm_open`/`msg`/`close` | `shell` | M2 | `comms: {}`; `comm_open` on unknown target emits IOPub `comm_close` (`comm/manager.py:46-55`). |
| `is_complete_request` | `shell` | M8 | Lexer/parser `complete` / `incomplete` (exact indent) / `invalid` (`kernelbase.py:1079-1102`). |
| `complete_request` | `shell` | M8 | Sema dot-member & scope completion (`kernelbase.py:908-935`). |
| `inspect_request` | `shell` | M8 | Type/signature + `///` docs (`detail_level: 0`) + source (`detail_level: 1`) (`kernelbase.py:937-963`). |
| `history_request` | `shell` | M8 | In-memory history for `range` / `tail` / `search` (`kernelbase.py:965-973`). |
| `connect_request` | `shell` | M8 | Returns the 5 bound ports (`kernelbase.py:975-982`). |

**Explicitly out of scope (all milestones):** UI, `with repl` ([017-repl.md](017-repl.md)), `with notebook` ([017-notebook.md](017-notebook.md)), `std.notebook`, `.wnb`/`.ipynb` document runners, HTML record tables, DAP debugger ([017-debugger.md](017-debugger.md)), time travel ([017-time-travel.md](017-time-travel.md)), kernel subshells, `usage_request`, CurveZMQ, IPyParallel, GUI eventloops, resource-limit manager ([017-kernel-operations.md](017-kernel-operations.md)), IPython `%` magics, cross-cell live views (keeping blessed §29.15 lexical views), and custom JSON extensions.

---

## 4. Target Two-Process Architecture (Built Incrementally Across M1–M8)

```text
  Jupyter Client (JupyterLab / jupyter console / jupyter_client / pure-With harness)
     │  shell (ROUTER) │ iopub (PUB) │ stdin (ROUTER) │ control (ROUTER) │ hb (ROUTER)
     ▼                 ▲             ▼▲               ▼                  ▼▲
┌────────────────────────────────────────────────────────────────────────────────┐
│  KERNEL PROCESS  (`with kernel -f <conn.json>`, M2+)                           │
│  Owns: ZMTP 3.0 wire, Protocol/HMAC, 5-socket server, History, CellRegistry,   │
│        session_generation, warm SemaPreludeSnapshot (M8), Queries (M8)         │
└──────────────────────────┬───────────────────────────────▲─────────────────────┘
                           │ ctrl pipe (RUN / INTERRUPT /  │ ctrl pipe (events,
                           │   INPUT_REPLY / SHUTDOWN)     │   tagged task IO,
                           │                               │   result/error)
                           ▼                               │ + OS stdout/stderr pipes
┌────────────────────────────────────────────────────────────────────────────────┐
│  WORKER CHILD PROCESS  (`with kernel --worker`, M1+, own process group)        │
│  Linked against ONE shared `libwith_session_rt.{dylib,so,dll}`                 │
│                                                                                │
│  Owns:                                                                         │
│  • SessionStore         — ONE flat table of owned slots with generations (M1+) │
│  • VersionDispatchTable — ONE slot per replaceable (fn_name, abi_hash) (M5)    │
│  • Portable Cleanup & CallFrame stack (M4; per-fiber in M6) + §18.5c gate (M7) │
│  • Interruptible runtime wait hub (self-pipe / eventfd / Win32 Event, M4)      │
│  • Loaded cell shared libraries: cell_1.{dylib,so,dll}, cell_2.{dylib,so,dll}  │
└────────────────────────────────────────────────────────────────────────────────┘
```

### 4.1 Single-Owner `SessionStore` & `VersionDispatchTable` (M1, M3, M5)
- `SessionStore` holds one record per persistent binding: `{ name, generation, type_hash, type_name, cell_id, line, state (Live | Moved | Unset), mutability, in_use, ptr, drop_fn, owner_dylib }`.
- Every top-level `let`/`var` commits to `SessionStore` immediately after its initializer succeeds (statement-order commit); compile errors touch zero state.
- At M5, `VersionDispatchTable` provides one stable trampoline per `(fn_name, abi_hash)` so stored function values (`let op = double; fn double(x) = x * 3; op(10) == 30`, §9.1), closures, trait objects, callbacks, and suspended tasks follow same-ABI redefinitions without recompiling values.

### 4.2 Unwinding, Cleanup & Bundle Admission (M4, M6, M7 — §10.10, §18.5c)
- Top-level `?` returns `Err` normally through MIR destructors (zero unwinding).
- M4 proves portable session unwinding across macOS, Linux, and Windows covering partial aggregate init / moved fields (D72, D82, D293), destructor panics during normal exit vs. active unwind (including D296's exception), and Python-style `Cell In[N], line L` tracebacks. M6 extends cleanup stacks per-fiber with suspending `async scope` joins. M7 enforces §18.5c bundle admission so unverified `.wo`/C frames run inside a non-propagating containment boundary rather than silently skipping external resource cleanup.

### 4.3 Output Attribution & Dual Drain Fences (M2, M6 — D291)
- Both raw OS stdout **and** raw OS stderr pipes carry explicit flush fences before every `execute_result`, `display_data`, `error`, `input_request`, or `execute_reply` so stderr never races stdout.
- At M6, every spawned fiber carries its originating `cell_id` so runtime prints and panics route via tagged output frames to the cell that started the task ([D291](../meetings/2026-12-23-D291-session-tasks-run-between-cells.md), `test_print_to_correct_cell_from_asyncio`).

### 4.4 Three-Tier Cross-Platform Interrupts (M4)
Verified against `rt/darwin_aarch64.with:7, 406-415, 1145-1155` and `rt/linux_x86_64.with:398-405, 1076-1080`: With's runtime retries `nanosleep`, `accept`, and pipe reads on `EINTR`, CPU loops have no syscall, and Windows cannot target a specific process group with `CTRL_C_EVENT`. Therefore `"interrupt_mode": "message"` drives three levels:
1. **Cooperative MIR checkpoints** (session-compiled With code checks the worker's atomic `interrupted` flag; zero cost in ordinary binaries).
2. **Interruptible runtime waits** in `libwith_session_rt` (blocking `sleep`, `tcp_accept`, `read_line`, `process.run`, channel/fiber waits poll a cross-platform wakeup pipe / `eventfd` / Win32 `Event` alongside the target operation).
3. **Forced worker termination** (`SIGKILL` / Win32 Job Object) for unresponsive foreign C code past a short grace period, triggering the explicit session-loss contract below.

### 4.5 Explicit Worker-Crash Session-Loss Contract (M2+)
A recoverable panic (M4+, worker survives, `SessionStore` intact) and a worker crash / forced kill are observably distinct outcomes. When the worker dies unexpectedly:
1. Report explicitly that the worker terminated and live execution state was lost.
2. Reset **both** `CellRegistry` and `SessionStore` to a fresh consistent `session_generation` in a newly spawned worker.
3. Preserve kernel `execution_count`, `history`, and prior notebook outputs.
4. Never automatically rerun earlier cells (prevents repeating external side effects, Law 14).
5. Immediately accept and run the next fresh cell.

---

## 5. Full Upstream Conformance Matrix (All 57 Tests — M2 through M8)

Verified directly against `.reference/ipykernel/tests/`: **24** in `test_message_spec.py` + **31** in `test_kernel.py` + **2** in `test_async.py` = **57** total (**41 applicable**, **16 explicitly excluded**), plus transport/startup tests (`test_connect.py`, `test_heartbeat.py`, `test_kernelapp.py`, `test_kernel_direct.py`). Verified against both a pure-With wire harness (D171) **and** real Python `jupyter_client` from Milestone 2 onward.

- **`tests/test_message_spec.py` (22 / 24 applicable):**
  - *M2 (3):* `test_kernel_info_request`, `test_comm_info_request`, `test_execute` (basic).
  - *M3–M4 (7):* `test_execute_silent`, `test_execute_error`, `test_execute_inc`, `test_execute_stop_on_error`, `test_non_execute_stop_on_error`, `test_stream`, `test_display_data` (plain text in M3; rich MIME in M8).
  - *M8 (12):* `test_user_expressions`, `test_user_expressions_fail`, `test_oinfo`, `test_oinfo_found`, `test_oinfo_detail`, `test_oinfo_not_found`, `test_complete`, `test_connect_request`, `test_is_complete`, `test_history_range`, `test_history_tail`, `test_history_search`.
  - *Excluded (2):* `test_subshell`, `test_single_payload`.
- **`tests/test_kernel.py` (17 / 31 applicable):**
  - *M2 (2):* `test_simple_print`, `test_shutdown`.
  - *M3–M4 (7):* `test_execute_reply_error_status`, `test_print_to_correct_cell_from_thread`, `test_raw_input`, `test_message_order`, `test_control_thread_priority`, `test_interrupt_during_input`, `test_interrupt_with_message`.
  - *M6 (1):* `test_print_to_correct_cell_from_asyncio`.
  - *M7 (4):* `test_subprocess_print`, `test_subprocess_noprint`, `test_subprocess_error`, `test_shutdown_subprocesses`.
  - *M8 (3):* `test_is_complete`, `test_complete`, `test_sequential_control_messages`.
  - *Excluded (14):* `test_async_cell_waiting_for_comm_reply`, `test_print_to_correct_cell_from_child_thread`, `test_capture_fd`, `test_subprocess_peek_at_stream_fileno`, `test_sys_path`, `test_sys_path_profile_dir`, `test_save_history`, `test_smoke_faulthandler`, `test_help_output`, `test_matplotlib_inline_on_import`, `test_unc_paths`, `test_interrupt_during_pdb_set_trace`, `test_parent_header_and_ident`, `test_context_vars`.
- **`tests/test_async.py` (2 / 2 applicable):**
  - *M6 (2):* `test_async_await`, `test_async_interrupt`.

---

## 6. Deferred Rulings & Specification Changes {#changes-to-the-specification}

**No specification change is requested to start Milestone 1.** Only experimental authorization for the Milestone 1 worker + shared-library prototype is needed now. Each ruling below is decided at its proving milestone with working cross-platform evidence:

- **J1 (Decided at Milestone 4 — amends D285):** Replace in-process ORC JITLink with the worker child process + compiled shared libraries (`dlopen`/`LoadLibrary`) and finalize the portable cleanup mechanism proven in Milestone 4, while retaining §10.10 cleanup obligations and §18.5c bundle-admission principles.
  - *Mission fit:* Law 3 (MIR owns drop points; `lld`/OS loader own code loading), Law 4 (retaining admission avoids silent skipped destructors; worker isolation protects kernel), Law 7 (proven across macOS/Linux/Windows before amending spec), Law 9 (reuses ordinary native compilation), Law 14 (zero cost in ordinary binaries).
- **J2 (Decided at Milestone 5 — implements D286 / D296 / D299):**
  - **J2a:** Keep §29.15's blessed lexical-view rule (no cross-cell views); implement persistent state with single-owner `SessionStore` (binding generations) + `CellRegistry` + `VersionDispatchTable` preserving §9.1 `operation(10) == 30`.
  - **J2b (Changed function signature):** Explicitly choose between **(a) amending §9.1** so earlier callers recompile against a changed signature and fail naming the stale cell on mismatch (aligning with D296), vs. **(b) keeping D286 §9.1 as written** (pinning earlier callers to their old ABI version).
  - *Mission fit:* Law 1 (`str` is a value; unchanged re-runs keep identity), Law 3 (single owner per fact), Law 5 (no hidden second owner), Law 7 (J2b(a) prevents silently calling outdated logic).
- **J3 (Independent of Jupyter — `#4070`, §15.4, §18.2, §10.2):** Bless the unified `print` / `f"{x}"` / cell `execute_result` `:?` fallback hiding private fields of `pub` types as `..`, plus `?` in an interactive session ending only that submission without exiting or printing to stderr.
  - *Mission fit:* Law 1 (no `:?` ceremony when one text form exists), Law 9 (one formatting rule across scripts and cells), Law 14 (private fields stay `..`; `T: Display` bounds unchanged).
