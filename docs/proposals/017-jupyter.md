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

Measurements in this document were taken on macOS arm64: the baseline on
2026-12-22 with the release compiler built from main at `786343b29`, the
session compiler's on 2026-12-23 with the release compiler built from this
work.

---

## 1. Scope

The engine is the backend that runs With source one cell at a time in one
persistent native session. It runs a notebook document by itself, with no
user interface, and it serves every interface that drives it: the Jupyter
kernel and any Jupyter client, `with repl`, one-liners, and With's own
notebook application.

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
- **Running a document with no user interface** (§3.9): a With Notebook
  archive (`.wnb`), a Jupyter notebook (`.ipynb`) and marked With source
  (`.with`). The engine opens the document, runs its code cells in order
  in a fresh session and reports each cell's result.
- **Being driven by a user interface**: Jupyter and other clients over the
  kernel wire, and any other front end over the engine API.

**Moved out of this document**

| Topic | Home |
|---|---|
| Reverse stepping, Resume Here, `%timeline`, `%back`, `%forward`, `%live`, `%resume` | [017-time-travel.md](017-time-travel.md) |
| The DAP debugger (breakpoints, stepping, variables) | [017-debugger.md](017-debugger.md) |
| `%time`, `%type`, `%deps`, `%remove` | [017-repl.md](017-repl.md) |
| Record tables | [017-notebook.md](017-notebook.md) |
| With's own notebook application: the window, editing, saving, the cell and output views | [017-notebook.md](017-notebook.md). Not in scope yet |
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

**The session compiler as built (2026-12-23).** Whole cell, from source
text to a shown value, fastest of seven runs in one warm session:

| Cell | Whole cell | Check | Lower and generate |
|---|---|---|---|
| `x + 1` after 1 definition | 60 ms | 8 ms | 51 ms |
| `let y = x + 1`, nothing shown | 60 ms | 7 ms | 53 ms |
| `x + 1` after 50 function definitions | 63 ms | 8 ms | 55 ms |
| `x + 1` after 200 function definitions | 72 ms | 8 ms | 63 ms |
| A call into an earlier function | 71 ms | 8 ms | 62 ms |
| A record declared and shown by its fields | 85 ms | 9 ms | 78 ms |
| Opening the session | 367 ms | | |
| The first cell | 87 ms | | |
| One cell that defines 50 functions | 86 ms | | |

A shown value costs one check (the first table or `Present` result in a
session costs two, §5.2). Earlier cells' code and library code already
loaded are not lowered again, and a plain library function is lowered only
when a lowered body refers to it. The 51 ms of lowering and generation for
a one-line cell is still mostly not the cell. A sample of a running session
shows about a tenth of lowering time in the cell's own bodies and the rest
in six passes that sweep the whole session on every cell: settling suspend
facts, the reachability walk, the callable snapshot, drop specializations,
type registration and the tail-call scan. They also lower some 250 bodies
no cell has reached (instances of generic functions and methods of trait
impls), which code generation then emits and trims. Making those passes
incremental is step 7 of §6 and would bring a small cell to roughly 20 ms.

**A long session.** A cell's cost rises slowly with the cells run before
it. The same five cells (a redefinition, a syntax error, a panic, an
assignment and an awaited task) run for 400 rounds in one session:

| Cells run so far | 250 cells take | Check, one cell | Lower and generate, one cell | Resident memory |
|---|---|---|---|---|
| 250 | 13.0 s | 9 ms | 55 ms | 131 MB |
| 1,000 | 14.4 s | 10 ms | 63 ms | 218 MB |
| 2,000 | 16.2 s | 12 ms | 69 ms | 305 MB |

The rise is the whole-session passes above, which grow with the
declarations a session holds. Memory grows by about 90 KB a cell, because
nothing a session has loaded is released before reset (§3.3). Before four
fixes found by this measurement the same run took 42.6 s for the last 250
cells, with 45 ms to check and 178 ms to lower and generate one cell.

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
  failed cell with a change of type loses the first value's name.*

### 3.3 Materialization

MIR is lowered to an in-memory LLVM module and handed to ORC with one
resource tracker per cell. Removing a unit releases its tracker. No source
file, object file or manifest is written or read back.

*As built:* every cell's object joins one JIT library and stays loaded
until reset; a replaced function's code is not released, so a session's
code grows with the cells it has run (a 20-round check in
`jupyter_gate_f_test` bounds the growth per round and the JIT byte limit
stops it). Per-cell trackers are not built. The
cell's object is produced in memory and handed to ORC as a buffer; `session_no_files_test` runs nine cells and finds the session
directory unchanged after each. Two things touch disk and are not code
materialization. Output of a cell run outside the kernel (the engine API
used by `with notebook`, the REPL and tests) is captured through a file
that is unlinked as soon as it is opened; the kernel captures through
pipes. A library named with `link: "name"` that exists only as a static
archive member set is linked once into a shared library in the session
directory, because the system loader loads from a path.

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
- **Order of work.** The stub path is built and carries every cross-cell
  call, for plain functions, instances of generic functions, methods and
  trait impls. A later definition with the same ABI repoints the earlier
  stubs; a redefined generic function is instantiated again at the types
  earlier callers used, and an instance that no longer type-checks leaves
  its callers on the old body. Direct calls with invalidation are not
  built.
- **What still blocks.** A function body that a signature change left
  behind can still be reached by every caller and stored function value
  written since the first version with its ABI, in any cell, because each
  same-ABI redefinition repointed their stubs to it. While one of those is
  live, a binding that body uses cannot be moved or change type
  (`session_capture_holes_test`). The rule over-blocks in one case: a
  mutable variable of a function type always counts, whatever it holds. A
  task that had not started when its function was redefined runs the new
  body; one already inside the old body finishes it, so which of the two a
  just-spawned task does depends on whether it has been scheduled yet.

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
live task and drives until none is left, and only then releases the frame
(`session_gate_native_test`). While a slice runs, the kernel answers
heartbeat and control requests from the slice's checkpoints, so an
interrupt reaches a task that does not suspend
(`jupyter_task_interrupt_test`). A task suspended inside a function blocks
a rebinding that function's old body reads, until it finishes
(`session_task_blocks_rebind_test`). A task waiting on something that
never arrives keeps the kernel's thread busy, as it would keep a compiled
program's. The scheduler runs the newest task first, so a loop that keeps
spawning can starve an older task.*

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

*As built (`session_error_contract_test`, `session_catalog_test`):* a
syntax error reports phase `parse`; a blocked move or rebinding, a use of a
binding an earlier cell moved or left unset, and a use of an ended view
report `OwnershipError` in phase `ownership`, with the attempted change as
the position and the earlier declaration as the related submission and
line. `StaleVersion` is never emitted: a caller left on an earlier
signature keeps working and is listed, not refused. A value that cannot be
presented reports `DisplayError`, which the table above does not list.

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

### 3.9 Documents

The engine runs three kinds of document. Running one needs no user
interface: `with notebook` is an interface over the engine, and so is
Jupyter.

| Document | What it is | Where its cells come from |
|---|---|---|
| `.with` | With source with `// %%` and `// %% [markdown]` markers | The markers; a file with none is one cell |
| `.wnb` | A With Notebook: a ZIP archive holding `notebook.toml`, `notebook.with`, `with.toml`, `.with/lock.json`, attachments and saved outputs ([017-notebook.md](017-notebook.md) gives the layout) | `notebook.with`, with one ID per cell from `notebook.toml` |
| `.ipynb` | A Jupyter notebook (nbformat 4) | Its code cells, in order; Markdown and raw cells are not run |

One engine entry takes a document and returns, for each code cell in
order, its identity, output, presented value and error. It opens a fresh
session, resolves the document's project (the archive's own `with.toml`
and lock for a `.wnb`; the nearest project for the other two), submits
each cell through `submit` (§3.6), and stops at the first failing cell
unless told to continue. A command cell (`%get` and the others of §1) is
run as the kernel runs it. The entry can write the results back in the
document's own form: `outputs/<id>/` in a `.wnb`, cell outputs in an
`.ipynb`. A `.with` file is never rewritten.

The terminal command that runs a document, the kernel and the notebook
application all call that one entry or `submit`. None of them parses a
document or splits cells on its own.

*As built:* marked `.with` source runs, through a cell splitter and a loop
that live in the command-line code (`JupyterCli.with`), not in the engine.
`.wnb` and `.ipynb` are not read by anything. `examples/jupyter` holds the
same notebook in all three forms; its `.wnb` and `.ipynb` were written by
a script and have been checked only as a ZIP with the right members and as
valid JSON.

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

macOS arm64, release compiler built from this work. Every line is a test
under `test/internals_compiler/`, run by the `internals-compiler-tests`
lane; the gate programs are no longer compiled into the compiler.

| Test | What it covers |
|---|---|
| `d285_gate_a4_test` | D285 unwind, 38 checks |
| `jupyter_protocol_gate_test` | Protocol and transport, 35 checks |
| `jupyter_gate_d1_test` | Display, inspection, commands, 20 checks |
| `jupyter_gate_f_test` | Two kernels and a 20-round growth check |
| `jupyter_stop_on_error_test` | Three cells queued behind a failing one are aborted; `kernel_info`, `inspect` and `complete` in the same queue are answered |
| `jupyter_task_interrupt_test` | An interrupt with no cell running cancels the task running then; its cleanup prints under the cell that started it |
| `session_gate_*_test` (twelve files) | The old session gate, each check restated as cells a notebook would send |
| `session_cell_*_test`, `session_frame_*_test`, `session_fn_replace_test`, `session_tasks_between_cells_test`, `session_task_blocks_rebind_test`, `session_no_files_test`, `session_bundle_admission_test` | The session compiler piece by piece: imports, C imports, native libraries, standard engines in bundles, panics, results, async, replacement, the frame, tasks between cells |
| `with test --orc-agreement test/behavior` (lane `orc-agreement-full`) | Native and ORC agreement over the behavior suite |

Linux and Windows have not been run.

### 5.2 How the engine works

`src/compiler/SessionCompiler.with` holds the session: the committed `Sema`,
the JIT library, and the cell counter. A cell is parsed onto a fork of the
committed tree as its own file, its imports are resolved with the cell as
root, `check_appended` checks only the new declarations, and the fork is
committed if the cell is accepted and discarded if it is refused. A
top-level binding is a slot in the session frame (§3.2); a top-level tuple
pattern binds each of its names the same way. The cell's last expression is
passed to a marker call that Sema resolves while checking it: Sema picks the
presentation from the value's type (`Present`, a table for a list of
records, `Display`, `Debug`, public fields, plain interpolation, a refusal,
or nothing for `Unit`, `Never` and a task) and binds the call to one of a
few fixed generic helpers in the session's opening source. A cell is
checked once, with one exception: the first table or `Present` result in a
session checks its cell a second time beside a fixed `use std.notebook`
line, because that module is loaded on first need
(`session_rich_result_checks_test`).

`Backend.with` lowers and generates the cell as one unit with every earlier
body external, produces the object in memory, and gives each function the
cell wrote, and each instance of a generic function a cell wrote, a stub: a
thunk that jumps through a slot. `SessionCode.follow` keeps a family per
function and ABI and repoints earlier slots when a later cell defines the
same function with the same ABI (§3.4). Native symbols are bound in order:
archive members and shared libraries the cell's `c_import` names, then the
project's, then the system C library; a standard engine that lives in a
bundle is admitted under the D285 checks and loaded once. The cell runs
under the session's unwind root.

`src/compiler/SessionEngine.with` (about 1,300 lines) is the engine API over
that: submission records, `%reset`, limits, diagnostics with cell and line,
the catalog the kernel's completion and inspection read, and task driving
(D291). It also still holds the whole-program ORC runner used by
`with test --orc-agreement` and by one-liners, which compiles a program,
writes its object and manifest to the work directory, and loads it. That
runner is not the cell path and was not rebuilt here.

### 5.3 What was removed

| Component | Disposition |
|---|---|
| The per-cell source rewriter in `SessionEngine.with` (submission parsing, probe compilations, templates, dispatch trampolines, slot and dispatch tables, pins, resume points) | Deleted. |
| `JupyterDebugger.with`, `JupyterGateD2.with`, the time-travel commands and recording limits, the debugger's runtime hooks | Deleted (D290). The session's event trace (64 entries, read by the D285 gate) stays. |
| Gate programs compiled into the compiler (`SessionEngineGate`, `JupyterProtocolGate`, `JupyterGateD1`, `JupyterGateF`, the D285 gate) | Moved to `test/internals_compiler/`. The session gate is twelve notebook-style tests; the commit that deleted it lists each check that asserted only the old engine's internals. |
| `OrcSession.with`, `SessionUnwind.with`, `SessionAdmission.with`, `SessionNative.with`, the wire and kernel modules, `lib/std/notebook.with` | Kept. |

## 6. Implementation order

Each step names what proves it.

1. **Carry one cell end to end on the session compiler. Done.**
   `session_compiler_test`, `session_cell_run_test`,
   `session_cell_imports_test`.
2. **Narrow the documents. Done.** The topics of §1 live in
   `017-time-travel.md`, `017-debugger.md`, `017-repl.md`,
   `017-notebook.md` and `017-kernel-operations.md`; the conformance audit
   that parsed this file is removed (#4033, D290).
3. **Session frame as a storage class** (§3.2). **Done.**
   `session_frame_*_test`, `session_gate_frame_test`,
   `session_gate_ownership_test`.
4. **One compilation per cell on the session compiler** (§3.1). **Done.**
   One check per cell, including a shown value; the engine API, the catalog,
   limits, positions, capture, interrupts and tasks sit on it; the old
   engine is deleted. *Proof: the tests of §5.1 and the table of §2.*
5. **In-memory materialization** (§3.3). **Done** for the cell path.
   *Proof: `session_no_files_test`.*
6. **Stubs for replacement** (§3.4). **Done**, for plain functions, generic
   functions, methods and trait impls. *Proof: `session_fn_replace_test`,
   `session_gate_stored_functions_test`, `session_gate_generics_test`,
   `session_gate_closures_test`.*
7. **Lower every library body only when a cell first reaches it, and make
   the whole-session passes incremental. Partly built.** Plain functions
   are lowered on first use; instances of generic functions and methods of
   trait impls not yet loaded are still lowered in each cell and trimmed
   from the object, and six passes still sweep the whole session on every
   cell (§2). *Proof: both tables of §2 again.*
8. **Direct calls with invalidation** (§3.4), if a call-heavy benchmark
   across cells justifies it. Not built; every call to a session function
   goes through its stub.
9. **Linux and Windows.** Not run. The Windows import table in
   `SessionUnwind.with` was edited without a Windows build.
10. **Move the whole-program ORC runner onto the session compiler** (§5.2).
   Not built.
11. **Run documents from the engine** (§3.9). **Not built.** In order: move
   the `.with` cell splitter and run loop from the command-line code into
   one engine entry; read a `.wnb` (check `notebook.toml`, materialize its
   project, run `notebook.with`); read an `.ipynb`; write results back to
   a `.wnb` and an `.ipynb`. *Proof: a test runs `examples/jupyter` in each
   of its three forms through the engine entry and gets the same cell
   results.*

## 7. Decisions needed

1. **Suspended tasks across a replacement.** A task suspended in cell 2
   resumes in cell 5 after `f` was replaced in cell 4. Does it call the new
   `f` (today's behaviour through indirection) or the one that existed when
   it started (Julia's rule)? *Ruled (D291): the new `f`. A frame already
   inside the old version finishes it (D286).*
2. **The performance target** in §2. *The first bar (170 ms) is met: a
   small warm cell is 60 to 72 ms. The next is set by step 7 of §6.*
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
