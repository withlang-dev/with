# With Jupyter engine
## Architecture and implementation

**Status.** Adopted 2026-12-22. This document replaces the
earlier requirements catalogue (rule IDs `ENG-001` … `AGT-005`, gates A–F
and the §16 checklist). It describes how the engine is built, what exists
today, and the order of work. The language rules are not restated here:
[D285](../meetings/2026-12-13-D285-session-unwinding.md) and
[D286](../meetings/2026-12-14-D286-interactive-session-semantics.md) and the
specification sections they landed in govern behaviour.

**Platform.** The engine is built and tested on macOS arm64 until it is
finished there. Linux and Windows are fixed afterwards and are not tested
during this work. Nothing here claims support for another platform.

Measurements in this document were taken on 2026-12-22 on macOS arm64 with
the release compiler built from main at `786343b29`.

---

## 1. Scope

The engine is the backend that runs With source one cell at a time in one
persistent native session. It serves the Jupyter kernel, `with repl`,
`with notebook` and one-liners.

**In scope**

- One persistent native session per kernel process. A cell compiles and
  runs once; bindings, functions, types and imports persist.
- Ownership across cells as ruled in D286: session-frame locals, rebinding
  by name, replacement of functions and types.
- Structured unwind, cooperative interrupt and poisoning as ruled in D285.
- C imports and native library resolution inside the session.
- The Jupyter wire: ZMTP, signed envelopes, the five channels, execute,
  status, stream capture, stdin, interrupt, shutdown.
- `complete`, `inspect`, `is_complete`, `history`.
- `display` and `Present` with the plain-text fallback, and the implicit
  result of a final expression.
- The commands `%get`, `%reset`, `%who`, `%help`.
- `with kernel install` and `with kernel status`.

**Moved out of this document**

| Topic | Home |
|---|---|
| Reverse stepping, Resume Here, `%timeline`, `%back`, `%forward`, `%live`, `%resume` | [017-time-travel.md](017-time-travel.md) |
| The DAP debugger (breakpoints, stepping, variables) | [017-debugger.md](017-debugger.md) |
| `%time`, `%type`, `%deps`, `%remove` | [017-repl.md](017-repl.md) |
| Record tables | [017-notebook.md](017-notebook.md) |
| Resource limit table, metrics, soak, two-kernel manager | [017-kernel-operations.md](017-kernel-operations.md) |

The engine keeps the small hooks those documents need: an immutable ID and
source text for every submission, a version identity for every compiled
unit, and the statement checkpoint used for interrupts.

## 2. Performance

Performance is the first design constraint.

**Baseline today.** A trivial cell (`x + 1`) costs about 0.5 s, almost all
of it in compilation:

| Measurement | Time |
|---|---|
| Cell after 1 earlier definition | compile 553 ms, materialize 2 ms |
| Cell after 50 earlier function definitions | compile 577 ms, materialize 2 ms |
| Cell after 200 earlier function definitions | compile 494 ms, materialize 1 ms |
| `with check` of the same two-line program from scratch | 170 ms |
| `with run` of the same program from scratch, including link | 260 ms |
| The same kind of cell on the session compiler of §3.1 (step 1 of §6) | 110 to 125 ms: check 18 ms, compile 92 to 106 ms, load 0.3 ms |

Two facts follow. The cost is a fixed floor, not growth with session size
(at least for small functions; large type definitions were not measured).
And the session, which has already loaded everything, is twice as slow as
compiling and linking the same program from nothing. The floor comes from
running several whole compilations per cell (§5.2).

**Target.** A trivial cell costs less than a from-scratch `with check` of
the same source, because the session has already paid for the standard
library. The number to beat first is 170 ms. A tighter target is set after
the session compiler of §3.1 exists and can be measured.

**Rules that follow from the constraint**

1. One compilation per cell. Types, captures and the result class come out
   of that compilation.
2. The standard library and imports are checked once per session.
3. Cost per cell is proportional to the cell.
4. Nothing is written to disk on the path from source to running code.
5. A call between cells costs the same as a call inside a program, unless
   one of them is later replaced (§3.4).

## 3. Architecture

**The session is the compiler kept alive, and a cell is a module added to
it.** No stage re-derives what an earlier stage decided (Law 3).

```text
 Jupyter frontend      with repl      with notebook      one-liners
        |                  |                |                 |
   kernel host        line editor      cell runner         caller
 (ZMTP, protocol)          |                |                 |
        +------------------+----------------+-----------------+
                                  |
                       Engine API (§3.6)
                 submit(source) -> result, read-only queries
                                  |
   +------------------------------+-------------------------------+
   | Session compiler (§3.1)      one Compilation for the session  |
   | Session frame (§3.2)         locals as a storage class        |
   | Replacement (§3.4)           stubs, dependencies, recompile   |
   +------------------------------+-------------------------------+
                                  |
                 Materialization (§3.3): IR module -> ORC
                                  |
        Unwind, interrupt, poison (§3.5)      C and native libraries
```

### 3.1 Session compiler

One `Compilation` lives for the whole session. The standard library and the
session's imports are loaded and checked once.

- A cell is parsed and checked as a new module. Names from earlier cells are
  the live, already-checked symbols of those cells. Nothing earlier is
  re-parsed or re-checked.
- A later cell's definition of a name is found before an earlier one. A
  redefined type is a new type in a new module, so its identity differs from
  the old one without any versioning logic.
- A candidate cell is checked on a fork of the committed compiler state. On
  success the fork becomes the committed state. On any error the fork is
  dropped. "A compile error has no effect" is then a property of the
  structure, not of cleanup code (Law 7).

**Evidence** (experiments run 2026-12-22 against the unmodified compiler at
`786343b29`; each drives the real `Sema` from a test program):

| Experiment | Result |
|---|---|
| Re-run every closing pass of `check_module` on an already-checked program, three times | No new types, signatures, symbols or diagnostics. 7 ms per run over 1,771 declarations. |
| Append a second cell to the checked `Sema` and check only it. The cell declares a type holding an earlier type, a new generic, uses an earlier generic at a new instantiation, an earlier trait method, an earlier global, and passes a closure to an earlier function. | Clean. 3 declarations, 6 types and 3 signatures added. 7.8 ms, against 170 ms for a from-scratch check. |
| Append a cell with two errors | Exactly the two diagnostics, in 7 ms. |
| Fork the whole checked state | 38 µs for all 1,179 fields of `Sema` plus the tree. |
| Run the failing cell on a fork | The committed state is unchanged in declarations, nodes, types, signatures and diagnostics. A second fork then accepts a good cell with no residue, becomes the committed state, and a third cell calls into it. |
| Redefine a function, then a type, in later cells | Accepted without a duplicate error. A later cell that names the type gets the new definition. |
| Build a program as four codegen units | Each module defines only its own functions and references the rest externally; the program runs. |

What these establish:

- *Adding a cell needs no new Sema machinery.* Declaration collection
  already runs over a range of declaration indices
  (`compute_method_origins_range`, `collect_declarations_range`), the parser
  already appends to an existing tree (`Parser.init_with_pool`), and
  `prepare_body_order` keeps the state of bodies already checked.
- *A fork is field-by-field value copy.* Every field of `Sema` except the
  two pool handles is a copy-on-write value (D120): a generated
  1,179-field copy compiled with no field refused. The tree forks by
  copying its state struct, which is also all values. The intern pool is
  shared between forks; a discarded cell leaves a few unused symbols in it
  and nothing else.
- *Truncation is not used.* A later cell overwrites entries in Sema's maps,
  which truncation could not restore. A failed cell also has to be
  discarded and not merely reported: left in place, its body is checked
  again and its errors repeat on the next cell.
- *Later definitions already win.* The redefinition behaviour D286 asks for
  is how name lookup behaves today when declarations are appended.
- *Emitting only the new cell is an existing backend mode.* With more than
  one codegen unit, a `Codegen` generates bodies only for the functions
  assigned to it (`unit_owns` in `src/Codegen.with`). A cell is a unit.

**Where the per-cell time goes.** For a two-line program the compiler spends
57 ms checking the standard-library bodies it reaches, 22 ms lowering 606
bodies to MIR and 28 ms generating LLVM IR for them. A session does each of
those once, the first time a body is reached. The measured Sema cost of a
later cell is the 7 ms of closing passes, which today run over the whole
program and can later be scoped to the new range.

**Changes this requires**, all small and all in code we own:

1. A `fork` for `Sema` and for `AstPool`. Sema's is field-by-field; a
   cleaner form is to make the two pool handles values so `Sema` copies
   like any other struct.
2. The frontend freezes the tree after its check, and MIR lowering freezes
   symbols and types before codegen. A session forks before each freeze, or
   the freezes become per-cell.
3. `lower_module` walks every declaration. It needs the new cell's range and
   the set of bodies already lowered.
4. A cell that contains a `use` runs import resolution for the new names and
   may append a module to the tree (`parse_imported_file_frontend` already
   does this for ordinary imports).

**Not yet exercised.** The experiments stop at Sema. Not run: MIR lowering,
code generation and ORC loading for an appended cell; a cell with
executable top-level statements; a cell that adds an import or a C header;
async functions, generators and compile-time evaluation in a later cell; the
MIR-level checks (tail calls, suspension, foreign pairs). The comparison of
state before and after is by table sizes and diagnostics, not a full digest
of every table. The step-1 spike in §6 covers these.

Bundle interfaces are not used to carry earlier cells. An interface omits
generic functions ([bundles-and-interfaces](../toolchain/bundles-and-interfaces.md)),
so a generic defined in one cell could not be used in the next.

*Reference: Scala 3 REPL, `.reference/scala3/repl/src/dotty/tools/repl/ReplCompiler.scala`.
Each line is a wrapper object; earlier lines are imported into the root
context; session state is an immutable value that a failed line never
replaces.*

### 3.2 Session frame

A top-level `let` or `var` in a cell is a session-frame local (D286). It is
a storage class that Sema and MIR know about.

- Sema owns each slot's type and its state (uninitialized, live, moved),
  and carries that state forward in session state from cell to cell.
- A move in cell 3 of a binding made in cell 1 is checked by the same code
  that checks a move between two statements (Law 5).
- MIR places initialization, replacement and drops. Codegen addresses a slot
  from one frame pointer.
- Imported module globals keep D52.

*Status on the session compiler (`test/internals_compiler/session_*_test.with`,
each run under the debug allocator with no leak and no double free):*

- *Done: a binding outlives its cell; release at reset and close, latest
  first; a view ends with the cell that made it; a later cell may move a
  binding, and a function that still uses it blocks the move (D287); a later
  cell may bind the name again.*
- *Rebinding: the initializer reads the earlier value, which is dropped once
  after the new one is made unless the initializer moved it. The same type
  keeps the storage, so a function that uses the binding reads the new
  value. Another type takes new storage and is refused while a function of
  an earlier cell uses the binding; a `var` that becomes a `let` is refused
  while such a function assigns to it. An unsuffixed number takes the type
  the name already has.*
- *A name bound more than once in one cell: each binding is settled in
  order, and a later one rebinds the one before it by the same three
  outcomes as a rebinding across cells (same storage, new storage, a view).
  The last one is what later cells see. The language's own rule still
  holds inside a cell: a second binding must consume the first, or it is
  refused as shadowing (`session_frame_twice_test.with`).*
- *A cell that stops partway (`session_cell_panic_test.with`): a cell runs
  under the session's unwind root, so a panic is caught and the session goes
  on. Each binding's storage has a one-byte record that the cell's code sets
  when the binding gets a value and clears when the value is given away.
  After every run the session reads those records: a binding the frame
  holds as live whose record is clear has no value, and a later use is
  refused until it is bound or assigned again. This covers a binding the
  cell never reached, a top-level `return` before a binding, and an
  initializer that gave the earlier value away and then panicked. A binding
  that took new storage and was never set goes back to the value and type it
  had before the cell when that value is still there.*
- *Not done after a failed cell: a binding the cell would have moved and did
  not reach stays refused, since a partial move cannot be told from none
  (when its value is released is not tested); a name bound twice in the
  failed cell with a change of type loses the first value's name. Not done
  at all: stored function values and suspended tasks as blockers; tasks kept
  in the frame.*

### 3.3 Materialization

MIR is lowered to an in-memory LLVM module and handed to ORC with one
resource tracker per cell. Removing a unit releases its tracker. No source
file, object file or manifest is written or read back.

*Reference: clang-repl, `.reference/llvm-project/clang/lib/Interpreter/`.
One `PartialTranslationUnit` per input; `OrcIncrementalExecutor::addModule`
is the whole of materialization. Its `ErrorRecovery.cpp` (1,770 lines with
its header) is the cost of undoing a failed input inside a mutable
compiler, which §3.1 avoids by discarding an appended region.*

### 3.4 Function replacement

D286 requires that calls and stored function values "follow same-ABI
replacements at every optimization level" and that an active frame finishes
the version it entered. That states behaviour, not mechanism.

- **Stubs.** Every session function has a stable stub as its address. A
  stored function value or a C callback holds the stub, so it follows a
  replacement and never dangles.
- **Direct calls with invalidation.** A static call from one cell to a
  function in another is a direct call and may be inlined. The session
  records the dependency. Replacing a function recompiles its dependents
  from their retained checked bodies.
- **Order of work.** The stub path is built first and carries every
  cross-cell call. Direct calls with invalidation follow once the stub cost
  is measured.

A changed signature is a new binding for later cells; earlier callers keep
the version they were compiled against (D286).

A task that resumes after a function was redefined calls the new version
(D291).

*Reference: Julia, `.reference/julia/doc/src/manual/worldage.md` and
`invalidate_code_instance` in `src/gf.c`. Calls are direct; redefinition
caps the validity of dependents through back-edges and they recompile on
next use.*

### 3.5 Unwind, interrupt and poisoning

As ruled in D285 and already built: native unwinding through one MIR cleanup
plan, cooperative interrupt at checkpoints in session-compiled code, bundle
admission, and process exit on a double panic or a contained panic. This
layer does not depend on how cells are compiled.

Interrupts reach only session-compiled code. A loop inside the standard
library or a package bundle is not interruptible; the kernel reports the
call as uninterruptible after the grace period and the frontend offers a
restart.

A task started in a cell keeps running after the cell ends (D291). While
the kernel waits for the next request it drives the scheduler on its own
thread, so a task never runs during a cell's compilation, a commit or an
inspection of the frame. §14.7 decides which tasks may outlive a cell. What
a background task prints, and a panic in it, are reported on the cell that
started it. An interrupt with no cell running cancels the task running at
that moment. Reset, restart and shutdown cancel and join every live task
before the frame is released.

*Built on macOS: a task carries the id of the cell that started it; the
kernel drives the scheduler in slices of 20 ms between requests and
publishes what a slice printed under that cell's header; a detached task's
panic is reported as an error on that cell; `Session.close` cancels every
live task and drives until none is left. While a slice runs, the kernel
answers heartbeat and control requests from the slice's checkpoints, so an
interrupt reaches a task that does not suspend. Not built: an interrupt is
not yet tested against a task between cells; a task waiting on something
that never arrives keeps the kernel's thread busy, as it would keep a
compiled program's.*

### 3.6 Engine API

Clients see one interface.

- `submit(source) -> result`. The result carries the submission ID,
  execution count, output, the presented value, and a structured error with
  phase, position and related submission.
- Read-only queries against the last committed state: completion,
  inspection, completeness, history, the binding list.
- `interrupt`, `reset`, `dispose`.

One executor on the process main thread owns submission. Queries read
committed state and never run user code.

**Errors.** A failed submission has one kind, stable for clients and tests:

| Kind | Meaning |
|---|---|
| `CompileError`, `LinkError` | Checking failed; materialization failed |
| `OwnershipError` | An invalidated binding or a blocked transition |
| `RuntimePanic`, `Interrupted` | The two unwind outcomes |
| `UninterruptibleNativeCall` | A native call outlasted the interrupt grace period |
| `StaleVersion` | A call into a definition made obsolete by a type replacement |
| `UnsupportedFeature`, `ResourceLimit` | An unavailable operation; a resource bound |
| `ProtocolError`, `SecurityError` | Malformed input; failed authentication (no reply is sent) |
| `PoisonedSession` | The process must be replaced |

The Shell error reply and the IOPub error carry the same `ename`, `evalue`
and `traceback`, plus a `with_diagnostic` object so a client never parses
the message text:

| Field | Meaning |
|---|---|
| `version` | 1 for this record format |
| `submission_id` | The engine's source identity. Not the execution count, which silent requests reuse |
| `execution_count` | The counter the request observed |
| `phase` | `session`, `admission`, `parse`, `sema`, `ownership`, `compile`, `link` or `execute` |
| `line`, `column` | One-based position in the submission; columns count Unicode scalars; 0 means unavailable |
| `related_submission_id`, `related_line` | Where a move, an expired view, a blocked replacement or a failing helper originated; 0 means unavailable |

When a changed signature leaves earlier callers on the old version, the
Shell reply lists them in `with_stale_callers`.

### 3.7 Kernel host

The kernel is transport and protocol around the engine API.

- Pure-With ZMTP 3.0 for the Shell, Control and Stdin ROUTER sockets, the
  IOPub publisher and the heartbeat. No `libzmq` in the kernel.
- Signed Jupyter envelopes, verified before decoding.
- Heartbeat and Control run on their own threads, so interrupt and shutdown
  work while a cell runs.
- Descriptors 1 and 2 are captured for the life of the process and
  published as streams.

*Reference for scale: evcxr's kernel, `.reference/evcxr/evcxr_jupyter`, is
about 1,600 lines and ships without history, a debugger or completeness
checking. evcxr's engine is a source rewriter and is the model this design
moves away from.*

### 3.8 Other clients

`with repl` is a line editor over the engine API ([017-repl.md](017-repl.md)).
`with notebook` and one-liners are callers. No client contains language
logic (Law 9).

## 4. Language semantics

Ruled, with normative words in the specification:

| Topic | Ruling | Specification |
|---|---|---|
| Structured session unwinding, bundle admission | D285 | §10.10, §18.5c |
| Persistent locals | D286 | §29.15, §9.1c |
| Interactive rebinding | D286 | §29.8, §29.15 |
| Versioned calls | D286 | §9.1, §9.3a |
| One-way script guarantee | D286 | §29.15 |

## 5. Current implementation

### 5.1 What runs

The Jupyter gate lane on clean main, macOS arm64:

| Gate | Result |
|---|---|
| D285 unwind (`__d285-gate-a4`) | Pass, 38 checks |
| Session engine (`__jupyter-session-gate`) | Pass, 106 checks |
| Protocol and transport (`__jupyter-protocol-gate`) | Pass, 35 checks |
| Display, inspection, commands (`__jupyter-gate-d1`) | Pass, 20 checks (the pipe-quota check runs on macOS since #4033) |
| Two kernels (`__jupyter-gate-c6`) | Pass since #4033. The kernel's output pipes were Linux-only; they are portable now |
| Debugger and time travel (`__jupyter-gate-d2`) | Out of this lane (D290): its own lane `jupyter-debugger-gate`, which no battery depends on. Its check `JIT-010` is deleted. Not run to the end on macOS |
| Native and ORC agreement over `test/behavior` | `behav_async_fiber_large_frame.with` failed about one run in eight; fixed in #4033 (`Codegen.deinit` freed the context before the target machine), 100 runs clean |
| Soak (`__jupyter-watch-f`) | Not finished when this was written |

Earlier evidence was Linux x86-64 only. This is the first run on macOS.

### 5.2 How the engine works today

`src/compiler/SessionEngine.with` (6,787 lines) is a source rewriter. For
each cell it synthesizes With source text containing the source of every
earlier type and import, a generated trampoline for every earlier function,
an `unsafe` cast of a runtime slot address for every earlier binding, and
the new cell. It builds a fresh `Compilation` for that text up to seven
times: six probe compilations that discover types, captures and the result
class, and one that produces the object. The object and a manifest are
written to disk, read back, hashed and loaded into ORC. Types are held as
strings.

The same facts therefore have two owners, Sema and the engine's copy, and
every language feature needs its own text emission. That is the cause of the
0.5 s floor in §2.

### 5.3 Disposition

The engine API is the seam. What sits on either side of it does not depend
on the rewriter.

| Component | Lines | Disposition |
|---|---:|---|
| `OrcSession.with` | 1,703 | Keep. §3.3 changes its input from an object file to an IR module. |
| `SessionUnwind.with`, `SessionAdmission.with`, `SessionContainment.with` | 5,632 | Keep. |
| `lib/std/internal/zmtp.with`, `JupyterZmtp.with`, `JupyterProtocol.with` | 2,415 | Keep. |
| `JupyterKernel.with`, `JupyterCli.with` | 1,834 | Keep. |
| `lib/std/notebook.with` | 405 | Keep. |
| Session hooks in Sema, MIR and codegen | — | Keep and extend into §3.2. |
| `SessionEngine.with` | 6,787 | Replace behind the engine API (§3.1, §3.2, §3.4). |
| `JupyterSemantic.with` | 843 | Rework to read committed compiler state. |
| `JupyterDebugger.with`, `JupyterGateD2.with` | 3,113 | Removed when the old engine is deleted (D290). Not repaired, not carried onto the session compiler. |
| Gate programs compiled into the compiler (`SessionEngineGate`, `JupyterProtocolGate`, `JupyterGateD1`, `JupyterGateF`) | 5,605 | Keep as the acceptance tests for the replacement, then move out of the compiler binary into `test/`. |

The branch `docs/jupyter-implementation-checklist` (64 commits past main)
mostly hardens the rewriter and is not merged.

## 6. Implementation order

Each step names what proves it.

1. **Carry one cell end to end on the session compiler. Done.** `src/compiler/SessionCompiler.with`, `SemaFork.with`, and the session-cell path in `Backend.with`; `test/internals_compiler/session_compiler_test.with` and `session_cell_run_test.with`. A cell's object defines only what no earlier cell defined and joins one JIT library. A `use` written in a cell is resolved by the ordinary resolver with the cell as its root, its modules join the tree and the module graph on the cell's fork, and a later cell sees them (`Zcu.session_load_imports`, `Sema.session_note_imports`; `session_cell_imports_test.with` covers a standard module, a selected name, a module beside the notebook, a missing module, and a failed cell whose import leaves nothing behind). A module a cell imports is read whole; the standard-library sections the session opened without reading are still read by mention, and what stays unread travels with the fork. A standard-library name used with no `use` loads its module as it does in an ordinary program; names the session already defines are bound for that purpose, so an earlier cell's `count` does not load `std.iter`. A cell's object keeps only the functions the cell wrote plus what they reach, so an imported module's unused bodies are not compiled. Not covered yet and carried into the steps below: a C import in a cell, an imported body that calls a runtime function outside the session's approved table (it fails at load), top-level statements, engines that live in bundles, session unwind lowering for these objects, and lowering only the new range (today every body is lowered again and the unneeded ones dropped, which is most of the 92 ms). The step as planned was:

   **Carry one cell end to end on the session compiler.** The Sema half is
   shown in §3.1: fork, append, check, discard or commit. This step adds the
   rest for one appended cell: import resolution for a `use`, MIR lowering
   of the new range only, code generation as one unit with earlier bodies
   external, and loading through ORC, with a top-level statement that runs.
   *Proof: an internals test that submits three cells this way, the second
   failing, and prints the third cell's result; it compares a digest of the
   committed tables before and after the failing cell, and counts body
   checks to show earlier bodies were checked once.* Sema may be changed to
   make this clean.
2. **Narrow the documents.** *The audit is removed (#4033, D290); the document moves are still to do.* Move the topics in §1 to their homes and update
   `017-plan.md`. Remove the `jupyter-conformance` audit's dependence on
   this file: `tools/jupyter/requirements.with` parses it and requires 166
   rule IDs. The audit runs only on Linux, so it does not block work on
   macOS, but it must not be left pointing at a document that no longer has
   those IDs.
3. **Session frame as a storage class** (§3.2), behind the existing engine
   API. *Proof: the ownership checks of the session gate, unchanged.*
4. **One compilation per cell on the session compiler** (§3.1). *In progress.
   Built so far, each with an internals test: a cell runs under the
   session's unwind root and a panic is caught (`session_cell_panic_test`);
   the frame's record is corrected after every run (§3.2); a cell's final
   expression is shown (`session_cell_result_test`). The shown result takes
   a second check of the cell: the first gives the expression's type, from
   which the presentation is chosen by the old engine's rules (`Present`, a
   table for a list of records, `Display`, `Debug`, public fields, plain
   interpolation, or a refusal), and the second checks the cell with that
   expression passed to a small generated function. That one generated
   function is the only source text the session compiler writes; moving the
   choice into Sema would remove it and the second check. Not built: the
   engine API on top of this (submission records, `%reset`, `%get`, limits,
   diagnostics with positions, output capture, interrupts, tasks), the
   catalog for completion and inspection, and the removal of the old
   engine.* Remove the
   probes and the text synthesis. *Proof: the full session gate, the
   protocol gate and the ORC agreement run; the latency table of §2
   re-measured against the 170 ms bar.*
5. **In-memory materialization** (§3.3). *Proof: the same gates; no file
   created under the session directory during a cell.*
6. **Stubs for replacement** (§3.4). *Proof: the replacement and stored
   handle checks of the session gate.*
7. **Direct calls with invalidation** (§3.4), if the measurement in step 6
   justifies it. *Proof: a call-heavy benchmark across cells before and
   after, and the replacement checks.*
8. **Fix what fails on macOS today. Done (#4033).** The
   `behav_async_fiber_large_frame` disagreement and GATE-C-6 are both fixed.

## 7. Decisions needed

1. **Suspended tasks across a replacement.** A task suspended in cell 2
   resumes in cell 5 after `f` was replaced in cell 4. Does it call the new
   `f` (today's behaviour through indirection) or the one that existed when
   it started (Julia's rule)? *Ruled (D291): the new `f`. A frame already
   inside the old version finishes it (D286).*
2. **The performance target** in §2.
3. **The existing debugger and time-travel code.** *Ruled (D290): removed
   when the old engine is deleted; the old engine is deleted once the
   session compiler is behind the engine API.*

## 8. References

| Project | Path | What it shows |
|---|---|---|
| Scala 3 REPL | `.reference/scala3/repl/src/dotty/tools/repl/` | Session model: a module per input, earlier inputs imported, immutable state |
| clang-repl | `.reference/llvm-project/clang/lib/Interpreter/` | Materializing one unit per input through ORC; the cost of rollback in a mutable compiler |
| Julia | `.reference/julia/doc/src/manual/worldage.md`, `src/gf.c` | Replacement with direct calls and invalidation |
| evcxr | `.reference/evcxr/` | A source rewriter and its costs; a minimal kernel |
| Mojo | `.reference/mojo/mojo/lib/REPLSupport/`, `lib/MojoLLDB/`, `docs/compiler/overviews/MojoREPL.md` | A persistent parser context with a module per cell and earlier cells' declarations imported, as here. Statements are wrapped in a function by rewriting the text, and persistent variables are pointers in a generated struct; its own documentation lists the ownership gaps that causes. Runs inside LLDB, which gives it a debugger and a separate process for user code |
