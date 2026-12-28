# v0.17 kernel operations

Resource ceilings, metrics, endurance and the behaviour of several kernels under one manager. These harden a working kernel; the engine in [017-jupyter-engine.md](../completed/017-jupyter-engine.md) keeps only the inbound wire bounds and the per-submission output cap.

The clauses below were moved here unchanged from the earlier Jupyter engine proposal, which is now the engine's [architecture and implementation document](../completed/017-jupyter-engine.md). They keep their original rule IDs.

## Limits

**RUN-010 — Operational defaults.** Each ceiling applies to one kernel. Repeated `--limit NAME=VALUE` options configure distinct names. Sizes are integer bytes, counts are integers and durations are integer milliseconds. MiB and GiB below denote powers of two. Values are positive except that zero disables the execution deadline.

| Name | Default | Enforcement |
|---|---:|---|
| `compiler-bytes` | 2 GiB | Compiler allocations including unpublished candidates |
| `runtime-bytes` | 2 GiB | Managed runtime allocations including the session heap |
| `jit-bytes` | 512 MiB | Resident generated code and data including retired pins |
| `heap-bytes` | 1 GiB | Live managed session heap within the runtime budget |
| `tasks` | 1,024 | Live tasks including suspended tasks |
| `frame-bytes`, `message-bytes`, `frames` | 64 MiB, 128 MiB, 256 | Each inbound frame, complete multipart message and frame count respectively |
| `output-bytes`, `queue-bytes` | 8 MiB, 16 MiB | Per submission and pending output per kernel respectively |
| `history-entries`, `history-bytes` | 1,000, 64 MiB | Evict oldest unpinned history first. Charge pinned source against compiler memory. |
| `recording-bytes`, `recording-events`, `recording-ms` | 256 MiB, 100,000, 1,800,000 | Retain complete reconstructible intervals, preserving the selected stop. |
| `checkpoint-events` | 1,024 | Maximum interval between recording baselines in statement events |
| `execution-ms` | 0 | Cooperative deadline for active execution, excluding debugger pauses |
| `interrupt-grace-ms` | 2,000 | Delay before reporting an outstanding native call |
| `shutdown-ms` | 5,000 | Manager’s graceful shutdown deadline before forced exit |

Exhaustion reports `ResourceLimit` with the name, current use, requested amount and effective bound. OS allocation failure is distinct. Reject an over-budget candidate before publication. Preserve live pins. Output overflow produces a bounded truncation notice with reserved capacity. Deadlines request cooperative cancellation. Native allocations outside the managed allocators require separate OS accounting.

## Metrics

**JIT-012 — Observability.** Engine metrics MUST include live/pinned/retired code bytes, pin counts and pin reasons per version, code versions per symbol, count/reasons of pinned callbacks, unresolved imports, compilation/materialization time, and per-session frame/heap use. A long-running session cannot accumulate unbounded resources without showing usage and enforcing configured ceilings.

## Process boundary and replacement

**RUN-003 — Process boundary.** Each kernel owns its address space, C globals, descriptors, output pipes, working directory, loaded libraries, scheduler and cancellation state. The manager gives each process its own control and capture channels. Files, databases and other external resources can still be shared.

**RUN-007 — Foreign failure.** Supported With unwind stops at the foreign ABI boundary. A crash or abort ends the kernel. A native call still blocked after the interrupt grace period produces `UninterruptibleNativeCall` on Control. The frontend offers a process restart. The manager can terminate a stuck process independently of its main thread, waits for exit and starts a fresh kernel. It reports lost bindings and retains earlier outputs. Other kernels remain usable.

## Verification

**GATE-C-6:** Start two kernels with different process and session IDs. Run the same imports and conflicting bindings. Interrupt, crash and replace one while the other continues to execute and capture its own output. Exercise a native call that needs manager termination. Verify a fresh session, preserved frontend document and zero replay.

**GATE-E-3:** Pin metrics accurately report live, pinned, and retired code bytes and pin reasons; session reset and teardown release pins in `JIT-011` order.

**GATE-F-3 (battery):** A soak test executes thousands of submissions, redefinitions, asynchronous tasks, compile failures, and runtime errors. Memory use, pin-counted JIT code bytes, descriptor counts, and compilation latency remain bounded (proving unpinned superseded code is reclaimed) or fail visibly at configured limits.  

**GATE-F-4 (battery):** The shutdown path does not leave owned live handles dangling or leak debug/JIT registrations. When a native library prevents unloading, the kernel records and reports that limitation honestly.
