# v0.17 time-travel debugging

When a value goes wrong, the developer can stop the program, step back to the statement that changed it, inspect the earlier state and continue from there. The same controls work in a With notebook, an interactive terminal session and an editor attached to a recording kernel.

## A debugging session

Suppose the loop below has reached the end. The developer wants to know how the total became `54`.

```with
var total = 0
for sale in [12, 18, 24]:
    total += sale
print(total)
```

At the breakpoint before `print`, **Step Back** reaches the addition with `sale = 24` and `total = 30`. Another step back through the loop reaches the preceding addition with `sale = 18` and `total = 12`. Each visit to the same source line has its own identity. **Reverse Continue** finds the previous visit to a breakpoint. The developer can inspect a prior iteration, return to the live stop, or resume from the selected iteration.

## Three actions with distinct effects

| Action | What happens |
|---|---|
| **Inspect** | The debugger shows the recorded source, stack, bindings, ownership state and output for an event. Moving through the recording reads history. The live stop stays available. |
| **Return to Live** | The debugger selects the original live stop and its unchanged state. |
| **Resume Here** | The debugger installs the selected execution state and runs forward on a new branch. The program can perform every ordinary operation available to it at that point. Earlier history remains inspectable while retained. |

**The developer controls repeated effects.** Consider a statement that appends a line to a file. After it executes, the file contains one new line. Looking back before it leaves the file alone. Choosing Resume Here before the statement executes the append again, leaving two lines. The same distinction applies to network requests, database operations, console output, native calls and any other effect. An earlier effect by itself never disqualifies a recorded stop from live execution.

The debugger shows **History** with the branch and event while browsing and **Live** when executing. A short summary identifies recorded effects between the selected and live stops. Resume Here is the explicit choice to execute again. The program sees the external world as it exists when it runs. An old file handle might now fail, a server might return different data, and an append might succeed again. These are ordinary outcomes of live execution.

## Recorder contract

**TT-001 — Identity.** A recording has a stable ID. Every event receives a monotonically increasing ID within it, a parent event and a branch. A submission has a separate immutable ID. Source lines, instruction addresses and Jupyter counters can repeat. The tuple of recording and event identifies one occurrence.

**TT-002 — Code and source.** Each event resolves the precise source snapshot, executable statement, declaration versions, inline call sites and dispatch table that ran. Each retained checkpoint pins the required code, source and debug mappings. Editing a cell or redefining a function preserves the historical version.

**TT-003 — Events.** The engine records submission entry and completion, diagnostics, execution outcomes, binding generations, moves, drops and version changes. In debug mode it also records statement visits, call and return, scheduling and suspension, input, output and foreign-call boundaries. Each event can identify the active task, invocation, stack depth, source and checkpoint. A rejected compilation records its diagnostic and leaves the live catalog intact. A panic records completed effects and the unwind.

**TT-004 — Recording policy.** Ordinary sessions retain the submission timeline. Debug Cell or an attached debugger starts statement recording before the first instruction to be debugged. A debugger attaching partway through starts at the next safe point and reports the earliest available stop. The recorder reports the retained range and which stops it can inspect, restore and resume. The user can see the recording boundary before stepping.

**TT-005 — Historical inspection.** The inspector reads recorded values and availability flags using the compiler’s read-only preview rules. Reading a historical resource never constructs a second owner or invokes a destructor. Historical output is displayed with its event. It is never published as new program output.

## Checkpoints and live execution

**TT-010 — Capture.** The compiler emits a stable statement ID and a continuation point before each executable statement in recording mode. The runtime records a baseline at the first stop, at submission boundaries and periodically during execution. Between baselines it records reversible changes to managed memory, allocation identity, local slots, call frames and scheduler state. Start with a full checkpoint every 1,024 statement events and measure the cost. Every retained stop must have a complete path back to a usable baseline.

**TT-011 — Restoration.** At a safe point the executor parks the participating tasks and captures the active continuation. To restore an event, reconstruct its catalog, dispatch table, live allocations and references, initialization and move state, cleanup obligations, active frames, return positions, runnable queue, suspended tasks and pending results. Reconstruct in isolation and validate the state before activating it. A failed restoration leaves the original live stop usable and reports the exact missing state.

**TT-012 — Crossing the outside world.** The recording keeps the observed inputs, results, errors and memory changes of a boundary call. History traversal uses recorded outcomes. Live execution issues the call again if control reaches it. External systems retain their own state. Binding a recorded handle to an unrelated resource just because the OS reused its number would be incorrect. Track resource identity and expose a stale handle as such. The developer can re-establish the resource or resume earlier at the operation that acquired it.

**TT-013 — Transfer of control.** A historical image is inert data. On Resume Here the executor transfers control to one active version, restores the selected instruction position and uses that version’s ownership map. Reconstructing the image invokes no user code. The active branch performs drops according to its own execution. The debugger records a new event for every repeated operation, including repeated releases and writes.

**TT-014 — Branching.** The first live operation from an earlier stop starts a branch whose parent is that stop. New event IDs continue increasing across branches. Forward navigation follows a chosen branch. At a fork the user chooses the continuation. A source edit is a new compilation with its own version. Previously recorded instructions keep their original source.

**TT-015 — Retention.** Per kernel, start with 256 MiB of recording data, 100,000 events and 30 minutes of history. The first limit reached triggers eviction of the oldest complete, unselected checkpoint intervals. Keep the active reconstruction chain intact. Release source and code pins when the last referencing interval goes away. If the live chain alone exceeds the budget, pause recording and report the range retained and the limiting resource. History is private to the debugging session and stays in memory. Notebook saves carry document content separately.

**TT-016 — Failure.** A recoverable failure keeps the preceding events inspectable and eligible for resumption. A killed kernel loses its in-memory recording. The frontend marks the last confirmed event and reports the lost session. A new kernel gets a new recording identity.

**TT-017 — Commands.** `%timeline` lists retained submission boundaries, outcomes, branch IDs and the current position. `%back` and `%forward` move through that history. An optional event ID selects a specific recorded stop in the requested direction. `%live` returns to the live stop. `%resume` executes from the selected event. The interactive controls and commands operate on the same cursor. A timeline navigation command leaves the program history unchanged.

## Reverse debugging

**TT-020 — Execution state.** The portable With recorder works at source statement boundaries. A resumable stop requires an executable continuation. For JIT code the compiler provides the values, locations and continuations needed to rebuild the active frame chain, including optimized and inlined frames. A native backend working at instruction granularity must additionally capture registers, instruction pointer, machine memory, thread state and nondeterministic inputs. Line tables alone locate source.

**TT-021 — Breakpoints and stepping.** Step Back selects the preceding dynamic statement in the chosen fiber and restores the coherent state of all participating fibers at that point. Reverse Next skips completed child invocations. Reverse Continue searches backward through actual visits to the active breakpoints. The debugger stops before the statement’s effects, just as it does going forward. A history boundary reports the oldest available event.

**TT-022 — Native boundaries.** The With recorder captures entry and return of foreign code as distinct stops. For a call that returns, recording its observable result and affected state permits stepping across it. A backend supporting native instruction history can also stop within it. When some native state is missing, identify the precise call and state needed for restoration. The user can still inspect recorded events on both sides. A missing continuation is a technical limit, distinct from permission to repeat an external effect.

**TT-023 — Editor protocol.** The Debug Adapter Protocol capability `supportsStepBack` covers `stepBack` and `reverseContinue`. A recording debugger implements both, acknowledges the request and emits the corresponding stopped event after state is restored. Its stack, scopes, variables and source requests now describe that event. Continuing from a historical stop is Resume Here. The adapter identifies this action clearly to the developer. Returning to the live stop is a separate action.

## Release evidence

**TT-024 — Fidelity.** Run the following through the production kernel on each supported target at `-O1` and release optimization.

1. Stop in the sales loop, visit all three additions in reverse and verify their distinct values. Step into a nested call, reverse across a return and repeat with an inlined function.
2. Redefine a function and edit the source cell. Inspect the original frame, recover its exact code and resume from it. Check both branches and their results.
3. Cross a move, drop, panic, interrupt and task suspension. Check the owner, live locals and pending cleanups at each stop. Trace two fibers to prove that restoring one stop restores a consistent scheduler.
4. Append once, inspect both sides of the write, return to the live stop and verify one line. Step back again and resume before the append. Verify two lines and two distinct write events. Repeat with a local request counter and a native call.
5. Exercise the DAP requests in a real editor and the timeline in a notebook. Verify that stepping changes inspectable values and resuming changes actual program execution. Exercise retention, expired events, pin release and a failed restore with the original state still usable.

**TT-030 — Implementation order.** Establish event identity and code pins with the first JIT publication. Add the recorder to the same statement checkpoints used by forward debugging. Prove the loop and append cases before connecting notebook and editor controls. The release gate includes backward execution and live resumption on every advertised With debugging target.
