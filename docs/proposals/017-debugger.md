# v0.17 debugger

Source-level debugging of a running With session through the Jupyter debugger protocol: breakpoints, pause, stepping, stack traces and variables. The kernel does not advertise `debugger` until this is implemented and passes on the platform. Reverse stepping and resuming from an earlier stop build on it and are specified in [017-time-travel.md](017-time-travel.md).

The engine supplies what the debugger needs: an immutable ID and source text for every submission, a version identity for every compiled unit, and the statement checkpoint used for interrupts.

**Status.** Not built. The earlier implementation (`src/compiler/JupyterDebugger.with` and its gate) was removed with the old session engine (D290); on macOS arm64 its gate had failed for want of a usable native location for loop locals at a checkpoint.

The clauses below were moved here unchanged from the earlier Jupyter engine proposal, which is now the engine's [architecture and implementation document](../completed/017-jupyter-engine.md). They keep their original rule IDs.

## Debugger integration and source-level stepping

**DBG-001 — Live and recorded debugging.** The kernel supports forward and reverse source debugging. Debugger metadata (DWARF/PDB or equivalent) maps each frame to its compiled version and submitted source (§10). Recorded continuations and state changes supply the earlier execution state.

**DBG-002 — Required debugger.** v0.17 implements Jupyter `debug_request` and `debug_reply` on Control and `debug_event` on IOPub. It supports `debugInfo`, `dumpCell`, DAP initialization, attachment, breakpoint configuration, pause, continue, stepping, threads, stack traces, scopes, variables and disconnect. The release gate requires the compatibility suite and `debugger` in `kernel_info_reply.supported_features`.

**DBG-003 — Immutable source identities.** Every submission has a canonical immutable virtual source identity and source text. Where a debugger requires actual files, mirror exact source bytes in a secure kernel-owned temp directory with stable versioned paths, user-only permissions, and cleanup policy. A new submission or edited cell MUST NOT overwrite the source corresponding to an earlier compiled code version. The Jupyter `dumpCell` mapping must be deterministic for identical source bytes within the session without implying that edited content is the same execution.

**DBG-004 — Statement checkpoints.** The compiler assigns an executable statement ID before optimization and emits a debugger poll before its first effect, using the interrupt checkpoint machinery. Loop back-edges and function entries retain their cancellation checks. The compiler preserves statement order and inline call-site identities at both optimization levels. Breakpoints bind to the first executable statement on the requested line of the specified source version. A line with no such statement returns an unverified breakpoint and a reason. The poll compares the active breakpoint set and step plan with the statement, invocation depth and fiber. Each visit has a new event ID, including repeated visits to the same line.

**DBG-005 — Pause and step.** A matching poll parks the main executor before the statement and emits `stopped`. Control and heartbeat remain responsive. A restricted control loop serves inspection and resume operations. Step In stops at the next dynamic statement, Next at the next statement in the same invocation or its caller, and Step Out at the first caller statement after return. Continue skips the current stop once. An interrupt wakes the pause loop for cancellation. Execution inside a foreign call reaches the next With poll on return. The compiler and runtime implement these stops directly. `debugInfo` reconstructs installed breakpoints and paused state after reconnect.

**DBG-006 — Stack and variable truthfulness.** Source mapping uses statement boundaries, actual compilation versions, inline frame info, live owner states, and target-native debug information. If a value has been moved, dropped, optimized out, or made inaccessible by the runtime, report that exact status rather than inventing a historical value. A debug print must not accidentally call an unsafe formatter or perform arbitrary user side effects.

**JIT-010 — Optimized debugging.** Generate native source mappings and target-correct debugging metadata; on DWARF platforms this includes line tables, location lists where required, inlining ranges, and usable call-frame info for backtraces and debugger inspection. Optimized-away variables MUST be reported unavailable, not fabricated. Debug metadata is a source interpretation layer, not a reverse-execution recorder.

## Verification

**GATE-D-3:** Source maps remain accurate after repeated cell edits and function replacement; older JIT code still maps to its own immutable `submission_id` source version (`TT-030`).  
**GATE-D-4:** A paused debugger can inspect a moved/optimized-out variable without fabricating a value; Control channel remains responsive. `debugger` is advertised only when the Jupyter debugger protocol tests pass.  
