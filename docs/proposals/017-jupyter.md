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
  refused as shadowing (`cases/session_frame_twice` in `session_suite_c_test`).*
- *A cell that stops partway (`cases/session_cell_panic` in `session_suite_a_test`): a cell runs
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
cell's object is produced in memory and handed to ORC as a buffer; `cases/session_no_files` (in `session_suite_e_test`) runs nine cells and finds the session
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
  (`cases/session_capture_holes` in `session_suite_a_test`). The rule over-blocks in one case: a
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
(`cases/session_gate_native` in `session_suite_d_test`). While a slice runs, the kernel answers
heartbeat and control requests from the slice's checkpoints, so an
interrupt reaches a task that does not suspend
(`jupyter_task_interrupt_test`). A task suspended inside a function blocks
a rebinding that function's old body reads, until it finishes
(`cases/session_task_blocks_rebind` in `session_suite_e_test`). A task waiting on something that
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
| `UnsupportedFeature`, `ResourceLimit` | An unavailable operation; a resource bound |
| `DisplayError` | A value that cannot be presented |
| `NoProjectError`, `PackageError` | A package command with no project; a manifest or package operation that failed |
| `ProtocolError`, `SecurityError` | Malformed input; failed authentication (no reply is sent to a failed signature or an unreadable envelope) |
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

*As built (`cases/session_error_contract` in `session_suite_b_test`, `cases/session_catalog` in `session_suite_a_test`):* a
syntax error reports phase `parse`; a blocked move or rebinding, a use of a
binding an earlier cell moved or left unset, and a use of an ended view
report `OwnershipError` in phase `ownership`, with the attempted change as
the position and the earlier declaration as the related submission and
line. A caller left on an earlier signature keeps working and is listed
in `with_stale_callers`; it is not an error, so there is no kind for it. A value that cannot be
presented reports `DisplayError`.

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
| `session_gate_allocations_test`, `session_suite_c_test`, `session_suite_d_test` (`cases/session_gate_*`) | The old session gate, each check restated as cells a notebook would send |
| `session_suite_{a..h}_test` (`cases/session_cell_*`, `cases/session_frame_*`, `cases/session_fn_replace`, `cases/session_tasks_between_cells`, `cases/session_task_blocks_rebind`, `cases/session_no_files`, `cases/session_bundle_admission`, and the matrices and defect regressions) | The session compiler piece by piece: imports, C imports, native libraries, standard engines in bundles, panics, results, async, replacement, the frame, tasks between cells |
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
(`cases/session_rich_result_checks` in `session_suite_e_test`).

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
   `cases/session_compiler` and `cases/session_cell_run` in
   `session_suite_b_test`, `cases/session_cell_imports` in
   `session_suite_a_test`.
2. **Narrow the documents. Done.** The topics of §1 live in
   `017-time-travel.md`, `017-debugger.md`, `017-repl.md`,
   `017-notebook.md` and `017-kernel-operations.md`; the conformance audit
   that parsed this file is removed (#4033, D290).
3. **Session frame as a storage class** (§3.2). **Done.**
   `cases/session_frame_*` in `session_suite_c_test`,
   `cases/session_gate_frame` and `cases/session_gate_ownership` in
   `session_suite_d_test`.
4. **One compilation per cell on the session compiler** (§3.1). **Done.**
   One check per cell, including a shown value; the engine API, the catalog,
   limits, positions, capture, interrupts and tasks sit on it; the old
   engine is deleted. *Proof: the tests of §5.1 and the table of §2.*
5. **In-memory materialization** (§3.3). **Done** for the cell path.
   *Proof: `cases/session_no_files` in `session_suite_e_test`.*
6. **Stubs for replacement** (§3.4). **Done**, for plain functions, generic
   functions, methods and trait impls. *Proof: `cases/session_fn_replace`
   and `cases/session_gate_closures` in `session_suite_c_test`,
   `cases/session_gate_stored_functions` and `cases/session_gate_generics`
   in `session_suite_d_test`.*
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
12. **The design changes of §6A.2**, in the order given there, with the
   matrix of §6A.3 written alongside. **Not built.** These come before
   step 11: document execution is a feature on a base that is not yet
   sound.
13. **The open defects of §6A.5.** Each is reproduced, then fixed with a
   test that failed first. Several disappear with step 12 and are closed
   by its tests instead.
11. **Run documents from the engine** (§3.9). **Not built.** In order: move
   the `.with` cell splitter and run loop from the command-line code into
   one engine entry; read a `.wnb` (check `notebook.toml`, materialize its
   project, run `notebook.with`); read an `.ipynb`; write results back to
   a `.wnb` and an `.ipynb`. *Proof: a test runs `examples/jupyter` in each
   of its three forms through the engine entry and gets the same cell
   results.*

## 6A. Corrections after review

The engine merged on 2026-12-24 (#4038) and four outside reviews then found
defects, some of them in safe code. This section records what has to
change. It is ordered: design first, because most of the defects are
instances of four design faults; then verification, because the tests did
not find them; then the defects themselves.

### 6A.1 Why the defects survived

- **The acceptance tests were the old engine's.** They ask the old
  engine's questions. The session compiler fails in other ways (a shared
  frame, forked checker state, stubs, lowering on demand) and nothing
  asked about those.
- **Tests showed features working, one at a time.** Almost every defect is
  two features together: a rebinding and an early return, a view and a
  function, a redefinition and a caller from another cell.
- **A binding has no single owner.** Its state is spread over about ten
  tables keyed by name, and readers consult different ones (Law 3).
- **Names stood in for identity.** Whether a `let` is session storage, and
  whether a function calls another, were decided by spelling (Law 4).
- **What the checker concluded was committed as what happened.** A
  rebinding's type and mutability took effect whether or not it ran.
- **Most tests drive the engine in-process.** What only the real kernel
  does (pipes, threads, the watcher) was exercised little.

### 6A.2 Design changes

The architecture of §3 stands. These change how the session's state is
held and how a cell's effects are committed.

1. **One record per binding, identified by its storage** (§3.2). One table
   holds, for each binding: its storage identity, declaring node, type,
   mutability, state (unset, live, moved, ended), generation and
   originating submission. Every reader goes through it. Whether a `let` is
   session storage is a fact about that node, never about its name. The
   parallel tables and the parser's own list of top-level names stop being
   read for this.
2. **Checking proposes, running decides, commit applies what ran** (§3.2).
   A checked cell lists the effect of each top-level statement on the
   frame. The generated code records how far it got. Commit applies the
   effects of the statements that completed and nothing else. One rule
   covers a panic, an early return, an interrupt and two statements on a
   line, and replaces the per-binding flags.
3. **A cell's code is one transaction** (§3.3). Each cell has its own
   resource tracker, as §3.3 already says. Its object, its repointing of
   earlier stubs, the libraries it bound and the symbols it defined are
   added together and removed together. This gives rollback after any
   failure before commit, release of a replaced function's code, release
   of each cell's root, and bounded memory over a long session.
4. **Dependencies come from resolved calls** (§3.4). The checker records,
   for each function version, which function versions, bindings, types and
   impls it resolved to. Blockers and the stale-caller report are computed
   from those edges, for plain functions, generic instances, methods,
   `Drop` impls and callables held in any value. Scanning source for a name
   goes.
5. **Memoized facts are keyed by declaration and dropped with it.** The
   caches a fork copies (selection, drop, copy, layout) are keyed by the
   declaration's identity and invalidated when a later cell supersedes it.

### 6A.3 Verification changes

1. **An adversarial matrix.** Each session concept (binding, function,
   generic, method and impl, type, view, task, C import) is crossed with
   each event (rebind, redefine with the same and with a different ABI,
   panic, early return, interrupt, reset, failed load, a later cell that
   reuses the name). Each cell of the matrix is a test with a stated
   outcome. A test is written to fail first.
2. **The real kernel.** What depends on pipes, threads or the wire is
   tested through a started kernel, not the in-process engine.
3. **Script agreement.** A notebook run cell by cell and the same source
   run as a script agree on output, destruction order and exit, for a
   corpus that grows with each defect (D286's one-way guarantee).
4. **An outside review is a gate before a merge**, not a report after.
5. **A build's own exit status is read**, and a battery's verdict is read
   only after the command has exited.

### 6A.4 Defects fixed since the merge

Each with a test that failed first; merged in #4039.

- A function's local with the name of a session binding was mapped onto
  that binding's storage.
- A `var` redeclaration that the cell returned before, or panicked before,
  still changed the binding's mutability.
- A function could use a view bound in its own cell and outlive it.
- A generic function's ABI was compared by arity only, so a changed result
  type was treated as the same function; a plain function's ABI ignored
  its required-argument count, export tag and by-reference parameters.
- After a change of type that never ran, a new function saw the binding
  with the type it never got.
- A cell that could not be started or captured stayed loaded, and each
  cell's root was never released.

### 6A.5 Defects still open

Seven, on macOS. Archive extraction does not restore a member's
modification time until a seed carries the runtime call (A3 below). Six
are group P: two reads of freed or unset memory from safe code, two
wrong behaviours and three defects read in the code, found by the fifth
review and by `docs/proposals/017-jupyter-surgery.md`, which proposes
the change that closes them.
Every other defect this section listed is closed in §6A.6, where its
line names the commit and the test. The scenarios that run only on
Linux and still expect the old engine's messages are #4037, outside
this list.

### 6A.6 Work items

The tracked list, macOS only until every item here is closed (Linux and
Windows are #4037 and are not worked before then). An item is closed when
it is merged with a test that failed before it. The defects of §6A.5 are
grouped here by the order they are worked; §6A.5 keeps their wording.

**Order from here (2026-12-25).** A to F are done. What is left is
worked in this order, which is the order of §6 (step 12, the design
changes, before step 13, the defects) and not the order of the letters:

1. K4, so a session test needs no release build.
2. L16, so the function matrix tests what it says, then the defects in
   safe code: L1 to L6.
3. H1 to H4. An item of L or G that H replaces is closed by H with its
   own test.
4. The rest of L, then G, I, J and K.

**Not reproduced** is a way to close an item only when its test runs
the defect as it is worded, in a session of its own, and a second
reader has tried to break it. Three items closed that way were wrong
(L1, L3, L5) and two were not tested (L7, L15); their lines below say
so.

**Counts.** 154 items, 9 open (A3, P20, P23 to P29); steps 5, 6, 9 and 10 of the surgery and its checks in §8.2 to §8.6 are still to do: 20 merged to main (A1, A2, B1 to B12, C1 to C5,
J5); 62 fixed on the branch `session/all`, under one battery
(D to L, all but A3), of which D2, E3 and E4 each have a part
reopened as an item of L. A3 waits for the darwin seed being cut from
main. O1 to O25, found by a fourth review and by the release checks, are
fixed on the branch `session/m13`. P1 to P14, found by a fifth review and a generated matrix, are
open and wait for the surgery of `017-jupyter-surgery.md`, ruled to go
ahead (D294) as a stack on main after this branch lands. M13 and N1 to N4 are on the branch `session/m13`,
under one battery; N1 and N2 were found by that seed cut's release
checks.
M1
to M12 were found by a third review after the boxes were ticked. G4, G5,
I, J and K1 to K5 were done by a second agent on the branch
`session/group-ijk`, whose commits are on `session/all`.

**A. Written, not merged**

- [x] A1. #4042: the debug allocator reports a double free for a string
  literal the JIT placed on an unmapped block's address (the exit 134 of
  `session_gate_allocations_test`); fatal allocator reports are lost in a
  cell's captured stderr; a session begins with the files of a dead
  process that had its work directory's name; an `env` step of `with uat`
  outlives its scenario. Its four commits are the first four of the
  group B branch (`2a147ad8e`, `43261f68b`, `aaa6a3783`, `42d062f54`)
  and land under group B's battery; #4042 is closed in favour of that
  pull request. Tests: `da_released_address_remapped_str_not_reported`,
  `da_released_large_str_double_free_reported`,
  `da_released_raw_double_free_reported`,
  `da_released_slab_str_double_free_reported`,
  `session_gate_allocations_test`, and the scenario `verbs_env_ended`.
- [x] A2. #4041: one binding record (first step, `57baa3f2d`), no cell
  compiling after a function with a generic caller changed signature
  (`4299fc2f1`), the function and type matrices
  (`session_matrix_functions`, `session_matrix_types`),
  `session_panic_holes` (`46c372eee`), `StaleVersion` removed
  (`48f09f5f2`), the example's dependency in its `with.toml`
  (`b490b59b2`). All four tests run in `session_suite_f_test`. Battery
  green on `2b0f3105d`; merged without an outside review, as the goal
  directs.
- [ ] A3. Archive extraction restores each member's modification time, so
  `with get c.harfbuzz` stops rebuilding `libgettext` for 160 s and
  failing in every battery. Step 1, the runtime call
  `with_fs_set_modified`, is `619aee080` on the group B branch with its
  test `rt_set_modified`, and lands under group B's battery. Step 2, the
  extractor change (branch `tar-mtime-extract`, `e26592ea3`), cannot
  build until a seed carries the call, and a seed is cut on all four
  platforms; it waits for the next seed, and this box stays open until
  then.

**B. Safety and ownership (§6A.5)**

- [x] B1. A module global and a session binding of the same name; a
  module imported by a cell skips its runtime initializers. Fixed in
  `65c3cbace`; tests `cases/session_module_globals` (in
  `session_suite_g_test`, seven of nine checks wrong before) and
  `behav_script_binding_named_like_module_global`. Two causes, both
  seen in `lldb`. The renaming of colliding globals
  (`FrontendCore.with`, `displace_colliding_globals` and
  `displace_session_imports`) never counted a script's top-level
  binding as a holder of its name, so the slot loop in
  `Codegen.gen_module` was handed the module's own LLVM global
  (`define_module_binding_global`, `existing != 0`). That fault was in
  every compiled script, not only the session: a script's function read
  another module's variable. And a cell is compiled as unit 1 of 2
  (`Backend.with`, `compile_to_object_backend`), so the
  `unit_index == 0` guards in `gen_module` never emitted or called the
  queued initializers. A cell now runs the initializers of the modules
  it loads before its first statement, the session destroys those
  globals when it closes, and a cell whose import panics while
  initializing is undone and can be submitted again.
- [x] B2. Reset and dispose unload code when a task did not stop. Fixed
  in `686d4ca13`; test `cases/session_reset_live_task` in
  `session_suite_g_test` (exit 139 before). `Session.reset` and
  `Session.dispose` (`SessionCompiler.with`) went on to
  `SessionCode.reset` and `SessionCode.dispose` after `close()` was
  refused; `lldb` stops at a pc inside the unloaded code. Both now
  return the refusal first, and a later reset succeeds once the tasks
  have stopped.
- [x] B3. An allocation refused while unwinding near the heap limit ends
  the process. Fixed in `106263787`; test
  `cases/session_unwind_near_limit` in `session_suite_g_test` (exit 134
  before). `session_adjust_allocation` (`SessionUnwind.with`) refused a
  destructor's allocation during an unwind; the runtime raises a refusal
  as a panic and `session_claim_panic` exits on a panic inside an unwind
  (the chain is in the `lldb` backtrace). Cleanup is now charged and not
  refused; the limit holds for the next cell.
- [x] B4. Disposed sessions stay reachable for the life of the process.
  Fixed in `373169058`; test `cases/session_disposed_released` in
  `session_suite_g_test` (four held before). `session_engine_dispose`
  put the session back into `g_session_states` and
  `session_engine_create` always added an entry. A cleanly disposed
  session is now dropped and its entry reused;
  `session_gate_allocations_test` passes with the memory really freed.
- [x] B5. `var x: T` with no initializer (#4040). Settled by the mission
  and taken as delegated (D237): the variable holds zero when zero is a
  value of `T` (D101); otherwise it is unassigned, a read before it is
  definitely assigned is refused, and assigning to it runs no destructor
  (Laws 4, 11 and 14). Done in `a64297281`: specification §29.8a
  (v7.112), decision D293, Sema (the binding starts moved, so the move
  checker gives definite assignment) and MIR (the first assignment
  drops nothing). Tests: `behav_var_without_value`, six
  `err_var_without_value_*`, and `cases/session_var_without_value` in
  `session_suite_g_test`. A session binding declared this way is unset
  until a cell assigns it. A global of such a type needs a value, and in
  `unsafe` code `&raw mut x` hands the storage over (`87666422c` makes
  MIR follow that; test
  `behav_var_without_value_filled_through_pointer`). The eleven engine
  bundles compile unchanged under the rule.
- [x] B6. A process that dies in a cell leaves its work directory behind
  (811 were found in one temporary directory). A1 stops a later session
  from using one; nothing removes them. Fixed in `fb3addfe3`; test
  `cases/session_dead_work_dirs` in `session_suite_g_test`. A new
  session lists the siblings of its own work directory and removes each
  whose owning process no longer exists (`session_engine_create`,
  `SessionEngine.with`).
- [x] B7. Found while fixing B5, in every compiled program: a value moved
  out and assigned again in only one branch was never destroyed. Fixed in
  `732200444`; test `behav_reassigned_in_branch_after_move` (five
  destructors missing before). `MirBuilder.restore_move_state`
  (`MirLower.with`) put the move state back to what it was before the
  branch, losing the assignment; `with check --validate-all` reported
  the leak on the unfixed compiler.
- [x] B8. Found while fixing B5, in every compiled program: a field read
  through a `Box` as a function's last expression stopped the compiler
  with "invalid MIR before codegen". Fixed in `0e41fddf3`; test
  `behav_box_field_as_tail`. `MirBuilder.place_local_type`
  (`MirLower.with`) gave a place that goes through a box no type.
- [x] B9. Found by group B's first battery (`orc-agreement-full` red), in
  every compiled program: zeroing a record wrote its fields and left the
  bytes between them undefined, while the drop guard compares the whole
  storage, so on a dirty stack an empty value was destroyed. Fixed in
  `5cae856f7` (`mir_emit_stmt`, `CodegenDispatch.with`), with
  `551b37f64` making MIR state an unassigned variable as cleared
  storage. Test: `behav_var_without_value` under `test --orc-agreement`
  (`drop 0` six times before).
- [x] B10. Found by the same battery (`evaluator-agreement` red): the
  compile-time evaluator kept a replaced value until its loop ended when
  the loop's body was one statement, and destroyed them newest first.
  Fixed in `6bf011883` (`eval_loop_iteration`, `ComptimeEval.with`).
  Test: `behav_reassigned_in_branch_after_move` under `test --agreement`.
- [x] B11. Found by the same battery: the evaluator had no zero value for
  a plain enum or a generic record and refused the program. Fixed in
  `542c377da` (`default_value_for_type`, `ComptimeEval.with`). Test:
  `behav_var_without_value` under `test --agreement`.
- [x] B12. Found by group B's second battery (`self-audit` red): the MIR
  ownership analysis and the use-after-kill validator did not know that
  an exclusive reference to a whole cleared variable re-initializes it,
  and refused the comptime evaluator's own `var taken: Sema`. Fixed in
  `6139a759c` (`promote_reset_children_for_place` and
  `validate_use_after_kill_body`, `MirCore.with`), narrowed by
  `426cf5aa4` after the third battery showed it also fired for a
  value a call had taken (`da_920_demand_site_finalization` in
  `validate-all-tests`). Tests: the
  `self-audit` lane, and `with check --validate-all` on
  `behav_var_without_value_filled_through_pointer`.

**C. Runtime and materialization (§6A.5)**

- [x] C1. The kernel capture change is merged and no test fails without
  it. Test added in `b9abbba49`: `jupyter_kernel_pipes_test` starts a
  kernel as a process, the only way its pipes are used, and found four
  capture files in the work directory of a kernel built without the
  change. The process harness of `jupyter_gate_f_test` is now
  `cases/kernel_process`, shared by both. The truncation notice was
  published by the unfixed kernel too; the test keeps that check.
- [x] C2. A package's shared library symbols are looked up as if it were
  not a package's. Fixed in `42ea32ea7`; test
  `cases/session_gate_native` in `session_suite_d_test` ("a shared
  library a package ships", refused before). `SessionCode.bind_foreign`
  (`SessionCompiler.with`) searched only the libraries the cell named;
  `lldb` shows it falling through to `orc_system_address`.
- [x] C3. `SessionCompiler.emit` sets a process environment variable on
  every cell while other threads run. Fixed in `23fb8109b`; test
  `cases/session_env_untouched` in `session_suite_g_test` (a thread saw
  the variable change 799,103 times across twelve cells before). An
  in-process switch in `compiler/Runtime` replaces it for the two
  in-process compiles (the group's first battery refused it in `MirCore`:
  `compiler_layer_dag_test`, the linker sits below that layer). The
  child compiler of the whole-program producer
  (`SessionUnwind.with`) is still started with the variable set around
  its launch; no session cell goes that way.
- [x] C4. A failed capture end skips the unfollow, the commit and the
  read of the captured output. Fixed in `0b7dccb1b`; test
  `cases/session_capture_end_fails` in `session_suite_g_test` (the next
  cell found the cell's binding undefined before). `Session.run_cell`
  (`SessionCompiler.with`) returned through `session_run_stopped` before
  its bookkeeping; the failure is now reported after it.
- [x] C5. The evaluator refuses a program that holds an `Atomic` global
  declared without a value ("implicit default return for Atomic[i32] is
  not comptime-evaluable yet"). Found by the group's second battery
  (`evaluator-agreement`, `behav_green_identity_keys_on_inputs`), which
  imports `compiler/Runtime`, where C3's switch is such a global. Fixed in
  `321caa61c`; test `behav_atomic_global_without_value` (refused under
  `--agreement` before). `ComptimeEvaluator.default_value_for_type`
  (`ComptimeEval.with`) had no case for an `Atomic`.

**D. Tasks (§6A.5)**

- [x] D1. A task asleep or blocked on a channel does not wake on an
  interrupt. Fixed in `4be45bbdb`; test
  `cases/session_interrupt_wakes_waiting` in `session_suite_g_test`
  ("still waiting 4 s after the interrupt" before). The runtime's sleep
  and channel waits (`with_fiber_sleep_until`, `with_channel_recv`,
  `with_channel_send`) never asked the session; `lldb` shows the cell in
  `with_fiber_await` stepping a scheduler whose only fiber sleeps. Not
  covered: a wait on a socket or on a thread join.
- [x] D2. Attribution: a task asleep when the driver was entered
  publishes with no parent cell; a finished detached task is reported
  under another cell; the parent table forgets cells past 256. The
  third is fixed in `55c508b12`; test `jupyter_task_parent_test`, on a
  kernel started as a process ("published under [], not under its
  cell" after 300 later cells before). `jup_note_task_parent`
  (`JupyterKernel.with`) dropped the oldest of 256 entries; `lldb` on
  the kernel shows the lookup return `{}`. An entry now lasts while its
  cell has a task. The first two are not settled (L15): the same test shows
  a task asleep when the kernel goes idle, and two tasks due together,
  each publishing under its own cell, and does not try a detached task
  that panics while every task sleeps.
- [x] D3. Dropping a panicked task held in the frame panics in the drop.
  Not reproduced: replacing or disposing a panicked task never panics
  (`lldb`: the drop calls neither `with_fiber_detach` nor
  `with_fiber_cancel`). Test `cases/session_held_task_panics` in
  `session_suite_g_test` ("dropping the panicked task did not stop the
  cell that replaced it"). What was wrong instead is D6.
- [x] D4. No watcher runs during a task slice or a long command; the
  slice decoder splits multi-byte characters. The decoder is fixed in
  `62742bc16`; test `jupyter_task_slices_test`, on a kernel started as a
  process (the character came out as three decode notices before).
  `JupOutputBatch.capture` (`JupyterKernel.with`) declared the end of
  input at the end of every slice. A task slice did not reproduce: the
  same test shows Control answering while a task runs four seconds
  without yielding. A long command is D8.
- [x] D5. A panic raised inside a call that may suspend skips the
  caller's cleanup: `defer: print("left")` before `rx.recv()` prints
  nothing when the receive panics with a deadlock. Found while fixing
  D1, whose interrupt is raised inside the same waits. Fixed in
  `4fb7a4269`; test `cases/session_cleanup_past_suspending_call` in
  `session_suite_g_test` (the defer printed nothing before).
  `MirLower.terminate_with_span`: the branch for a call that may return
  cancelled did not attach the session's unwind edge (the cleanup dump
  shows a plain `call @Receiver.recv`).
- [x] D6. A task kept in a binding that panics between cells is
  reported on no cell (D291 rule 5), and the process later ends with
  "unhandled panic in fiber #1024:" followed by the session's raw
  failure header, exit status 1. Found while reproducing D3. Fixed in
  `4b2048a30`; test `cases/session_held_task_panics` in
  `session_suite_g_test` ("reported 0 times" before). Nothing joins a
  task the program only holds, so nothing took its failure. Not
  covered: a task detached at a statement that panics while another
  cell runs can be reported twice.
- [x] D7. A cell that awaits a task which panicked in an earlier slice
  stops with "runtime panic unwound cleanly; session ready" instead of
  the panic's text. Found by D6's test. Fixed in `19d3ac5fc`; same
  test ("awaiting a task that had panicked stopped the awaiting cell on
  that panic"). `session_runtime_panic_cb` (`SessionUnwind.with`) gave
  a joined failure's text to the unwind payload only.
- [x] D8. Control gets no answer while a command waits: `%reset` with a
  task whose `defer` runs four seconds answers `kernel_info_request`
  only after 3.1 s. Found while testing D4. Fixed in `e15e0e91c`; test
  `jupyter_task_slices_test`, third step (no answer within 1.5 s
  before). A command ran with no watcher. With the task-slice watch
  installed, the request was still refused: the watch runs on the stack
  of the task `%reset` has just cancelled, where the kernel's own code
  met cancelled-return checks and its JSON reader returned early
  (`lldb`: `jupyter_decode_wire`, `JupyterProtocol.with:402`). The
  session now sets that task's cancellation aside while its watch runs.

**E. Language features in cells (§6A.5)**

- [x] E1. The transforms that run before checking do not run for a cell.
  Fixed in `0c42f5778`; test `cases/session_transforms_in_cells` in
  `session_suite_h_test`, ten steps (in a cell, `@[derive(Clone)]` gave
  "unknown method 'clone'", a comptime function over an enum gave "BUG:
  no `values()` call was prepared", and a record could not be read
  from JSON, before). `SessionCompiler.check_cell` went from collecting
  a cell's declarations straight to checking them. A record's JSON
  methods first used in a later cell were also never compiled
  (`check_automatic_json_methods`, `session_skips_body`).
- [x] E2. Top-level patterns: arity and exhaustiveness checks; `let`-`else`,
  array and variant patterns binding session names. Fixed in `93be131c4`;
  test `cases/session_top_level_patterns` in `session_suite_h_test`,
  nineteen steps (`let (c, d) = (1, 2, 3)` was accepted, and an array
  pattern's or a `let`-`else`'s name was "undefined variable" in the
  next cell, before). `Parser.top_level_pattern_bound` replaced a tuple
  or record pattern by reads by position and left every other pattern
  local to its cell. A variant pattern without `else` was already
  refused. A name beginning with a capital stays local to its cell.
- [x] E3. Redefining between sync and async, a generator, or a function
  of several clauses; a redefined generic keeps its bounds. Fixed in
  `c97029fb5`; test `cases/session_redefined_kinds` in
  `session_suite_h_test` (before: `sums()` answered 3 after its
  generator yielded 10, 20, 30; redefined clauses still answered
  "zeromany"; clauses to one function was "invalid MIR before
  codegen"). A generator's helper functions and a clause group's
  dispatcher were not replaceable, and a clause group was never
  superseded. One part did not reproduce, and the same test shows it:
  a function made async pins its earlier caller and says so (and
  the caller stays pinned when the function is made sync again, which
  `session_gate_ownership` already requires). The generic was closed
  wrongly: the test kept the bound unchanged, and a tightened bound is
  not checked for earlier callers (L5).
- [x] E4. A cell's imports update package visibility; unread interface
  sections. Fixed in `7fec63a48`; test `cases/session_package_visibility`
  in `session_suite_h_test` (in a project, a cell's `use helper` then
  `hidden()` gave "symbol 'hidden' is private to its package"
  before). `Zcu.session_load_imports` gave the files it loaded no
  package, and `Sema.package_of` fell back to "the program". The
  unread interface sections are not settled (L7): the test used only
  names loaded when the session opened.

**F. Kernel, protocol and error contract (§6A.5)**

- [x] F1. Replies and `input_request` echo the request's identities. Fixed
  in `726ab8bba`; test `jupyter_identities_test`, on a kernel started as a
  process ("the Shell reply carried 0 identities" before). Every reply
  was encoded with an empty identity list (`jup_send_router_reply`,
  `jup_live_reply`).
- [x] F2. A reply for a signed message with a protocol error and for an
  unhandled message type. Fixed in `6a0687a4f`; test
  `jupyter_refusals_test`, on a kernel started as a process ("a signed
  execute_request whose code is a number got no answer" before). The
  kernel closed the connection on any message `jupyter_decode_wire`
  refused, and its Shell dispatch had no last branch. A `*_request` is
  now answered with `ProtocolError` or `UnsupportedFeature`; a failed
  signature or an unreadable envelope still gets no reply (§3.6).
- [x] F3. A slow subscriber is not dropped on a transient full buffer.
  Fixed in `0f3588479`; test `jupyter_slow_subscriber_test`, on a kernel
  started as a process ("after 0 bytes, the subscription ended: eof"
  before). `jzmtp_send_all` (`JupyterZmtp.with`) took a send that would
  block for a failure, so a burst larger than the socket buffer dropped
  a subscriber that was reading. It now waits while the peer keeps
  taking bytes.
  A subscriber that takes nothing for 200 ms is still closed, as
  `jupyter_protocol_gate_test` (DSP-006) requires.
- [x] F4. The counter written from two threads. Fixed in `f211011d2`; test
  `jupyter_kernel_counters_test` (the kernel counted 4259843 of 4259864
  refusals before). `jup_exec_io_watcher` incremented the kernel's
  `rejected_invalid_count` on the watcher thread while the main thread
  incremented it for Stdin.
- [x] F5. Output is streamed while a cell runs. Fixed in `ecfe80190`; test
  `jupyter_stream_live_test`, on a kernel started as a process ("`first`
  was published 3189 ms after the cell was sent" before). The kernel
  published a cell's output only after the engine's submit returned
  (`JupOutputBatch.capture`). Its watcher thread now publishes what the
  cell has presented every 100 ms. A task's output between cells is
  still published once per 20 ms slice, as before.
- [x] F6. The error contract of §3.6: the line of a blocked move, panic
  columns in characters, the phase and error names, `with_diagnostic` on
  every reply, the related submission after a silent cell. Fixed in
  `bb2480d51`; tests `cases/session_error_positions` in
  `session_suite_h_test` ("a blocked move: OwnershipError in ownership at
  1:1" before; a panic after two wide characters was at column 18, not
  16) and `jupyter_refusals_test` (the record on every reply).
  `Sema.session_settle_moves` gave the blocked move an empty span; a
  binding recorded the cell of its move and not the site; the engine
  passed a panic's byte column through; `limit` was reported as a
  phase. `Busy` and `KernelError` are now `UnsupportedFeature`, a
  command the kernel cannot read is a `CompileError`, and
  `DisplayError` joins the table of §3.6. The related submission after
  a silent cell did not reproduce: the same test shows it.

**G. Queries, display and command line (§6A.5)**

- [x] G1. `%who`, inspection and `%type` report the right line; a `char`
  can be shown. Fixed in `f19545734`; test
  `cases/session_queries_and_display` in `session_suite_h_test`
  ("moved (submission #2, line 0)" before). The catalog never filled
  the line of a move, and the type query returned no position. A `char`
  did not reproduce: it is shown as its number, as `print` shows it.
- [x] G2. The presentation choice is made from the type, not its
  spelling, and sees through `&T`. Fixed in `f19545734`, same test: a
  reference to a record is shown as the record, and a reference to a
  list is refused in the words the list is.
- [x] G3. Three display failures report `DisplayError`. Fixed in
  `f19545734`, same test: the engine reported the three panics of
  `std.notebook` as `RuntimePanic`.
- [x] G4. `with notebook <path>` resolves the project from the path.
  Fixed in `3b6635d69`; test `test/behavior/behav_notebook_project_root.with`
  (failed before with "no with.toml found in project hierarchy").
  Observed in `lldb` at `jupyter_notebook_cli_main`
  (`src/compiler/JupyterCli.with:497`), which passed `runtime_getcwd()`
  instead of `resolve_dirname(project_config_absolutize_path(arg))`.
- [x] G5. `with repl`: one completeness check; current messages and help.
  Fixed in `1838540cf`; test `test/behavior/behav_repl_completeness_and_help.with`
  (failed before with "stale no-arg error still printed: error: REPL not
  yet available"). Observed in `lldb` at `run_repl_command`
  (`src/main.with:6578`) calling `repl_unclosed_delims` instead of
  `jupyter_is_complete`. Now uses `jupyter_is_complete` for multiline
  completeness, drops the stale no-argument error line, and renders
  session `%` commands from `jup_command_catalog()` in `:help` and
  `with repl --help`.

**H. Design changes (§6A.2, D292)**

- [x] H1. The binding record also owns type, mutability and the set and
  earlier flags. Done in `e496977d6`: `script_slot_types`,
  `script_slot_muts`, `session_frame_flags`, `session_retired` and
  `session_rebound` are deleted, and `SessionBinding` holds their facts.
  The eight session suites pass and the matrices report the counts
  they had (80, 30, 21; none wrong); seven script tests pass on a dev
  compiler built from it.
- [x] H2. One transaction for each cell. Done in `65855cb04`:
  `SessionCellCode` holds what a cell has added and
  `SessionCode.abandon` removes it; the five hand-written undo sequences
  of `Session.run_cell` are deleted. The eight suites pass and the
  matrices report 80, 36 and 21, none wrong.
- [x] H3. Dependencies come from resolved calls, not spelling. Done in
  `99e7d6c79`: each committed cell records, from its lowered code, which
  function version calls or takes the value of which
  (`SessionEdge`); `session_called_past` and `session_stale_callers`
  read those, and `session_decl_mentions` is deleted. The eight suites
  pass on a release compiler built from it. The function matrix gained
  six scenarios and reports 36, none wrong; this is the one count that
  changed, and it changed because H3 fixes L2.
- [x] H4. The cache is keyed by declaration. Nothing was re-keyed: the
  memoized facts a fork copies are keyed by type id, which a redeclared
  type does not share, or by a key that holds the function's
  declaration node. Test `cases/session_facts_follow_declarations` in
  `session_suite_h_test` shows a method and a trait impl given to a type
  in a later cell are seen. It found the one fact that did not follow
  its declaration, L19.

**I. Documents (§3.9)**

- [x] I1. The engine executes a `.with` document. Fixed in `99e1267ab`;
  tests `test/internals_compiler/session_document_test.with` (failed
  before with missing `compiler.SessionDocument`; covers markdown
  skipping, command cells, stop/continue-on-error, immutability of
  `.with`, and unmodified `examples/jupyter/spiral-notebook.with`
  producing `c7=600` with no UI) and
  `test/behavior/behav_notebook_project_root.with`. Observed in `lldb`
  at `jupyter_notebook_split_cells` (`src/compiler/JupyterCli.with:449`).
  Added `src/compiler/SessionDocument.with` in the `driver` layer and
  wired `with notebook` to call it.
- [x] I2. The engine executes an `.ipynb` document. Fixed in `1403a2ea5`;
  test `test/internals_compiler/session_document_test.with` (failed
  before with unsupported notebook format on `sample.ipynb`; verifies
  nbformat 4 round-trip with preserved metadata/raw/markdown/error
  outputs, foreign-kernel and malformed-JSON refusals, and unmodified
  `examples/jupyter/spiral-notebook.ipynb` writing `c7=600` back).
  Observed in `lldb` at `session_document_open`
  (`src/compiler/SessionDocument.with:90`). Added
  `session_document_open_ipynb` and `session_document_write_ipynb` in
  `src/compiler/SessionDocument.with`.
- [x] I3. The engine executes a `.wnb` document. Fixed in `f153c3953`;
  test `test/internals_compiler/session_document_test.with` (failed before
  with unsupported notebook format on `examples/jupyter/spiral-notebook.wnb`;
  verifies `.wnb` extraction into an isolated private directory, attachment
  access, `outputs/<id>/index.toml` + numbered payload files including
  binary PNG and SHA-256 `source`/`inputs`/`clean_run` digests, malformed
  archive refusals, and unmodified `examples/jupyter/spiral-notebook.wnb`
  writing `outputs/c7/0.txt = 600` back). Observed in `lldb` at
  `session_document_open` (`src/compiler/SessionDocument.with:323`). Added
  `session_document_open_wnb`, `session_document_write_wnb`, and
  `session_document_close` in `src/compiler/SessionDocument.with`.

**J. Tests and housekeeping (§6A.5)**

- [x] J1. The gate check skipped on macOS; a test for stored method
  values; the task spawned before a redefinition is awaited; the two
  contracted engines in the admission test. Fixed in `ea9d64b1b`;
  tests `test/internals_compiler/jupyter_gate_d1_test.with`
  (`jup_d1_project_boundary` now runs on macOS),
  `test/internals_compiler/session_suite_d_test.with`
  (`cases/session_gate_stored_functions` adds `Type.method` capture and
  replacement checks at `-O1`/`-O2`; `cases/session_gate_tasks` awaits
  `already_started` — returning `43` as an unscheduled spawn per §3.4/D291 —
  and adds an in-flight channel-synchronized task finishing its entered
  version `42`), and `test/internals_compiler/session_suite_a_test.with`
  (`cases/session_bundle_admission` now exercises `c_algorithms` and
  `compiler_rt_complex`, covering all eleven contracted engines).
- [x] J2. This document and D287 cite the suites by their current names;
  the two specification status notes on session unwinding. Fixed in
  `1857ae920`: updated every renamed `session_*_test` citation in
  `docs/proposals/017-jupyter.md` and
  `docs/meetings/2026-12-22-D287-a-frame-binding-moves-on-one-whole-cell-check.md`
  to its current `cases/session_*` and `session_suite_{a..h}_test`
  location, and updated the non-normative `*Implementation status (D285).*`
  notes in `docs/spec/010_errors.md` and
  `docs/toolchain/bundles-and-interfaces.md`.
- [x] J3. Dead code from the old engine and old REPL in four places.
  Three of four removed in `bfd741c63` (`src/main.with`:
  `REPL_TURN_SENTINEL`, `repl_default_imports`, `repl_line_is_import`,
  `repl_line_is_decl`, `repl_line_is_transient_print`,
  `repl_unclosed_delims`, `repl_strip_line_comment`, `repl_build_unit`,
  `repl_bin_path`, `check_repl_unit`, `run_repl_unit`;
  `src/compiler/SessionEngine.with`: `sess_find_active_fn`,
  `session_product_dir`; `src/compiler/OrcSession.with`:
  `orc_live_tracker_count`, `orc_live_mapping_bytes`). Remaining fourth
  place is in off-limits `src/compiler/SessionUnwind.with` (owned by the
  parallel session): delete `g_sess_dbg_poll_fn` (`:1337`),
  `g_sess_dbg_poll_ctx` (`:1338`), the poll hook call (`:1470-1472`),
  `session_rt_frame_active` (`:3707`), `session_rt_unit_pin_enter_cb`
  (`:3715`), and `session_rt_unit_pin_exit_cb` (`:3739`). Those are
  deleted in `f09cad0ce`, with `session_rt_frame_count` and the four pin
  tables, which then had no reader.
- [x] J4. `da_released_slab_str_double_free_reported` is shown to reach
  the released-address path. Verified in `lldb` (`dbg_retire_releasing_slabs`
  at `rt/rt_core.with:2020:17` from `rt_release_empty_slabs` `:1105:9`, then
  `rt_address_is_mapped` at `rt/darwin_aarch64.with:359:16` from
  `dbg_str_names_freed_block` at `rt/rt_core.with:2172:37`, reachable only
  when `state == DBG_RELEASED`). Strengthened in `79cc43754` so
  `test/debug_alloc/da_released_slab_str_double_free_reported.with` asserts
  `rt_address_is_mapped(middle - 16)` before freeing and
  `not rt_address_is_mapped(middle - 16)` after freeing (under
  `rt_unmap_returns_pages()`); passes `tools/debug_drop.with check` and
  `with-stage1 check --validate-all`.
- [x] J5. `test/internals_compiler/session_probe_test.with` on
  `session/group-b` is temporary: its two cases move into a suite and
  the file is deleted before group B lands. Done with B1 and B2
  (`65c3cbace`, `686d4ca13`): the file became
  `session_suite_g_test.with`, which runs both cases with stated
  output.
- [x] J6. `handoff.md` predates A1: it calls the exit 134 undiagnosed
  and does not know the branches `rt/debug-alloc-fix` and
  `session/group-b`. This list is the current record. Verified already
  superseded: `handoff.md` is untracked in git (not present in this
  worktree; archived `docs/completed/handoff.md` is from 2026-09-25), and
  the local `/Users/eric/with/handoff.md` (dated `2026-12-25 (evening)`)
  already designates `docs/proposals/017-jupyter.md §6A.6` as the status
  record and documents `rt/debug-alloc-fix` (PR #4042, with the exit 134
  cause) and `session/group-b`.

**K. Found on the way, outside the engine**

- [x] K1. #4036: a one-liner takes about 0.4 s to start. Fixed in `594f3d455`;
  tests `test/behavior/behav_4036_one_liner_cache.with` (failed before
  with 0 cached objects and ~453 ms warm runs),
  `behav_2354_one_liner_leaves_no_out_dir.with`,
  `behav_2268_one_liner_checks_bounds.with`,
  `behav_960_str_reverse_and_one_liner_sort.with` and
  `behav_673_html_oneliner_tier5.with`. Observed in `lldb` at
  `run_one_liner_command` (`src/main.with:991`) and
  `session_engine_run_program` (`src/compiler/SessionEngine.with:1352`):
  every invocation recompiled from scratch and deleted `work` on exit,
  and baked file operands and `--` args into the synthetic source.
  File operands and `--` args now pass via runtime env packing and
  pure-With one-liner objects + manifests are cached under
  `<user-cache>/with/one-liners/cache` keyed by D50 inputs, with the
  same SHA-256, proof and import checks on hit; warm `with -e 'print(1)'`
  drops from ~453 ms to 23-24 ms on macOS arm64.
- [x] K2. #4043: a build lock whose owner cannot be read is held forever.
  Fixed in `a91e59d16`; test `test/behavior/behav_4043_repo_lock_stale_owner.with`
  (failed before with "blank owner lock was not reclaimed").
  `repo_lock_acquire` (`src/main.with:3340-3351`, observed in `lldb`) saw
  `repo_lock_parse_pid` return `-1` on a blank `owner` file and refused
  indefinitely. `owner` is now written atomically with process start time
  (catching PID reuse), and missing, blank, corrupt, dead-PID or
  start-mismatched locks are moved aside and reclaimed.
- [x] K3. #4044: a dependency contract cached in the `c contract` syntax
  stops the build. Fixed in `445522d9a`; test
  `test/behavior/behav_4044_legacy_cached_contract.with` (failed before
  with `` `c contract` is now `contract` ``), plus
  `test/behavior/behav_wcl_fix_contracts.with` and
  `test/compile_errors/err_wcl_c_contract_is_refused.with`. Observed in
  `lldb` at `Parser.parse_decl` (`src/Parser.with:1474`) via
  `ResolveState.run_module_worklist_cached` (`src/Resolve.with:2017`).
  `contract_respell_cached_dep_source` (`src/ContractRename.with`)
  transparently respells `.with/deps/c/.../contract.with` in `Resolve`
  and `FrontendCore` (leaving user-authored `c contract` refused), and
  `ConanClient` respells restored `dep_dir/contract.with` on build-cache
  restore.
- [x] K4. `out/bootstrap/bin/with-stage1 test` on a file of
  `test/internals_compiler` stops with "missing or empty compiler
  embedding object", and a worktree with no release build stops with
  "missing LLVM static bridge". Fixed in `5ad8aaade`; tests
  `test/behavior/behav_compiler_embedded_link.with` (failed before with
  "missing or empty compiler embedding object"),
  `test/internals_compiler/llvm_struct_name_lifetime_test.with` and
  `test/internals_compiler/jupyter_refusals_test.with` all pass on
  `out/bootstrap/bin/with-stage1` after `with build :dev` alone with no
  env overrides. `link_stage_link_object_to_binary_plan_with_units`
  (`src/compiler/Link.with:2326`) looked for `variant ++ "/embedded_objects.o"`
  (`out/bootstrap/lib/embedded_objects.o`), which `add_stage1_runtime_targets`
  (`build.with`) built only into `out/stage/lib/embedded_objects.o` and
  omitted from `stage1-runtime`. `:dev` now builds
  `out/bootstrap/lib/embedded_objects.o` (host corpus bundles, empty
  cross slots), and the missing embedding object, missing LLVM static
  bridge (`src/compiler/Link.with`) and missing `out/gen`
  (`src/Resolve.with`) errors name `with build :dev` and `with build`.
- [x] K5. `with check` on one module of a bundled engine
  (`lib/std/engines/pcre2/pcre2_context.with`,
  `lib/std/engines/mlib/facade_shapes.with`) stops with
  `BUG: call of ... has callee kind 0` and exit 134 on the installed
  compiler, and with "shadowing is not allowed for ... (a global of
  module ...)" or "declared twice in this module" on the dev compiler.
  The file is both the program and a module its own bundle provides.
  Found while sweeping the tree for B5.
  Fixed in `41da05d2e`; test `test/behavior/behav_check_bundled_engine_module.with`
  (failed before with exit 134 `BUG: method call has no Sema lowering record`
  on `pcre2_context.with`) and `test/behavior/behav_3686_check_a_std_module_as_entry.with`
  both pass. `Zcu.compile_file_frontend_entry_with_config`
  (`src/compiler/Frontend.with:1673`) called `module_source_override` without
  hiding the overridden path in `BundleInterfaces`, so
  `Sema.prepare_interface_demand` (`src/SemaDecl.with:458`) marked the real
  source `decl_is_iface=1` and skipped body checking; and when the owning
  bundle was absent, disk-only engine entries were not routed through a
  canonical `<embedded-std>/...` override and were parsed twice via the prelude.
- [x] K6. `continue` in a loop that is itself inside a `defer` is refused
  ("continue not allowed in defer"), though it never leaves the defer.
  Found while writing D4's test. Fixed in `ec54272d0`; test
  `behav_defer_loop_control` ("break not allowed in defer" before). The
  second agent diagnosed it in `lldb`: `Sema.check_expr` refused on the
  flag `in_defer` alone.

**L. Found by the second review (2026-12-25)**

Each was read in `~/.local/with-staging/017-review-61486f0c5/review.md`
or reported by the second reviewer; "reproduced" means run here.

- [x] L1. A callable inside a `Box[dyn Trait]` is not a holder of the
  function body it calls (`type_holds_callable` has no case for a trait
  object): the binding that body reads is moved, destroyed, and read.
  Reproduced (`drop 42`, then `s.call()` prints 0). Fixed in
  `7b184cedd`; test `cases/session_matrix_functions` in
  `session_suite_f_test` ("WRONG held by a trait object, new signature:
  the move was accepted" before, once each scenario had its own
  session).
- [x] L2. One mutable callable bound anywhere in the session makes every
  later move of a captured binding refuse (`session_called_past`).
  Fixed by H3 in `99e7d6c79`; test: the holders "an unrelated let" and
  "an unrelated var" of `cases/session_matrix_functions` ("`b` cannot be
  moved: the function `f` uses it and can still be called" before). A
  binding of a callable type now counts only when some body took the
  function's value.
- [x] L3. `let g = take(g)` then `let g = [move g]` in one cell: "invalid
  MIR before codegen: use rvalue type is incompatible with assign
  destination". Reproduced. Fixed in `df800383e`; tests
  `run_session_rebound_twice` and
  `run_session_rebound_twice_past_a_panic` in
  `cases/session_rebound_twice`, in `session_suite_h_test`.
  `MirLower.lower_let_binding` looked the name up for a rebinding that
  keeps storage and found the storage the name has at the end of the
  cell.
- [x] L4. A cell that fails in MIR lowering leaves the compilation's
  diagnostics set: every later cell, and `close`, fail with the same
  error. Reproduced. Fixed in `0ac2b1ff8`; test
  `run_session_after_failed_emission` in the same case file.
  `Compilation.emit_session_cell` never cleared the list.
- [x] L5. A generic redefined with a tighter bound: earlier callers are
  re-instantiated without checking the bound (`session_follow_instance`),
  and the cell also says they still call the earlier version.
  Reproduced (`caller()` returns 2 on an `i64` outside the bound). E3's
  line said a redefined generic keeps its bound; its test kept the bound
  unchanged. Fixed in `dce9e5346`; test `cases/session_generic_bounds`
  in `session_suite_h_test` ("gave 2, not 1" before).
- [x] L6. At `close`, bindings are destroyed in reverse order of
  declaration: a destructor of an earlier binding that calls a function
  redefined to read a later binding reads freed memory. Reproduced
  (`d_drop 4723522112`). Fixed in `3a3106eaa`; test
  `cases/session_destructor_reaches_later` in `session_suite_h_test`.
  A script already refuses this shape ("`b` is read before its
  statement has run", §29.15, D184), so no ruling was needed: a cell
  that redefines a function is checked against every earlier binding
  whose destructor reaches it.
- [x] L7. A cell that loads no module returns from
  `session_load_imports` before the unread interface sections are
  merged. E4's line said this did not reproduce; its test used only
  names already loaded when the session opened. Not reproduced: test
  `cases/session_unread_interfaces` in `session_suite_h_test` (`b678d3ee6`)
  asserts the session opened with sections unread (35: the runtime's
  and the bundled engines'), then uses a `BTreeMap` and a `Regex` from
  cells that import nothing. Those sections are reached only through
  std code, which is read with its mentions when a cell loads it.
  Writing the test found L20.
- [x] L8. A silent request's tasks still publish, and a task started by
  a user expression publishes with no parent. Fixed in `80d232a27`;
  test `jupyter_second_review_test`, on a kernel started as a process.
  A silent request's tasks publish nothing, as the protocol says of
  silent requests.
- [x] L9. `close` and `%reset` drop the error output of the tasks they
  stop, and what `session_tasks_reap` says; `%reset` drops the ended
  session's error output. Fixed in `7fa92d4e6`; test
  `cases/session_ended_output` in `session_suite_h_test` ("a reset's
  error output: []" before).
- [x] L10. A runtime panic's helper is found by execution count, which a
  silent cell shares with the cell before it, not by submission. Fixed
  in `17cb94cb9`; test `run_session_error_related_shared_count` in
  `cases/session_error_related` ("in other (cell [1], line 2): helper
  stopped" before). A silent cell now compiles under its own label,
  "cell [1] (silent, submission 2)" (a choice made without a ruling).
- [x] L11. F2 left two paths: the watcher thread and the task-slice
  watch still close the Control connection on a signed message they
  refuse, and give no reply to a type they do not handle. Fixed in
  `80d232a27`; same test ("a debug_request on Control while a cell ran
  got no answer in three seconds" before). The same commit makes a
  reset's output reach the kernel's streams, the kernel half of L9.
- [x] L12. F6 left two holes: a move or declaration in a first, silent
  cell still loses its related submission (`if elsewhere <= 0:
  continue`), and a panic with no column reports 1, not 0. Fixed in
  `96eb4846e`; test `run_session_error_related_silent` ("related 0:0"
  before). A binding declared and moved in one cell also had no move
  site, so its related line was line 1; fixed with it.
- [x] L13. E2's bindings have empty spans, so a diagnostic that points
  at one has no related line. Fixed in `96eb4846e`; test
  `run_session_error_related_pattern` ("related 1:0" before).
- [x] L14. E1 runs passes over the whole tree for every cell
  (`prepare_enum_iterables`, `clone_default_method_bodies`,
  `inherit_trait_impl_receivers`, `resolve_receiver_field_names`). The
  cost is not measured. Measured 2026-12-25 on a release build: a
  trivial cell checks in 63 ms (mean of 15), of which
  `inherit_trait_impl_receivers` is 0.34 ms and
  `clone_default_method_bodies` 0.04 ms: under 1%. Nothing was changed,
  and there is no test: a bound on time would fail for other reasons.
- [x] L15. D2's two parts closed as not reproduced are not tested with
  a detached task that panics while every task sleeps, when the driver
  latches no origin. Not reproduced: `jupyter_second_review_test`
  (`80d232a27`) starts a task that panics after 400 ms and another that
  prints after 1200 ms, and the panic is published under the first
  cell.
- [x] L16. `session_matrix_functions` runs its scenarios in one session.
  Each needs its own, and the matrix needs scenarios that show an
  unrelated callable does not block a move. The first half is done in
  `7b184cedd` for the function matrix, which then found L1 unaided. Left:
  the binding matrix (80 scenarios) and the type matrix (21) each still
  share one session, and the scenarios for an unrelated callable come
  with L2, and did (`99e7d6c79`). Still open: the binding and type
  matrices. Done in `174c1fd30`: all three now open a session for each
  scenario and report 80, 36 and 21 scenarios, none wrong, no session
  left unclosed.
- [x] L17. F5's streaming publishes from the thread that answers
  Control and Heartbeat: a subscriber that has stalled delays an
  interrupt by up to 200 ms for each message until it is dropped. Not
  reproduced as harm: a stalled subscriber is closed after its first
  200 ms, so the delay is paid once. Test
  `jupyter_stalled_subscriber_control_test` (`de0a382e7`) requires the
  interrupt's reply within a second and a half. Writing it found L21.
- [x] L19. A later cell gives an earlier cell's type `impl Drop`:
  functions the earlier cells compiled discard its values without the
  destructor. Found by H4's test. Fixed in `c57e6b865`: the impl is
  refused, with the help to declare the type again with its destructor
  (a choice made without a ruling). Test
  `cases/session_facts_follow_declarations` ("missing expected output:
  drop 8" before).
- [x] L20. A value of a generic type with `impl Drop` bound in the
  session stops the process at the next cell ("BUG: concrete generic
  Drop contract has no prelowered MIR body"); a `BTreeMap` does it.
  Found by L7's test. Fixed in `331fe6955`; test
  `cases/session_generic_destructor`.
  `MirModule.validate_generic_call_contracts` allowed a body an earlier
  cell emitted for a generic call and not for a generic destructor.
- [x] L18. `PackageError` and `NoProjectError` are error names outside
  §3.6's table. They join the table; `cases/session_queries_and_display`
  checks `NoProjectError` (`9ea50ec3a`).
- [x] L21. A cell that prints past the output limit takes the kernel
  down when it is interrupted: `JupOutputBatch.overflow` removed parts
  from an empty list. A regression of F5, found by L17's test and
  placed with `lldb`. Fixed in `da3ea9aa1`; test
  `jupyter_loud_cell_test` ("the kernel closed the connection after the
  interrupt" before).

**M. Found by the third review (2026-12-26), probes in `~/.local/with-staging/review-2/probes`**

Each was run here on the compiler built from `session/all`. Until these
are closed the lines of H1, H3, L1, L3, L5 and L6 above claim more than
is true.

- [x] M1. H3: a caller that also takes the function's value is not
  counted as a caller; the captured binding is moved, dropped and read
  (probe 01). Fixed with M2 to M5 in one commit, "whether an earlier
  body can still be reached fails closed"; test
  `cases/session_reach_escapes` in `session_suite_h_test`, six scenarios
  each in a session of its own.
- [x] M2. H3: a body the edges cannot name (a closure, an async block,
  a comprehension, a default trait method, a clause of a clause group)
  is treated as harmless. Probes 03 to 06 did not run as written and
  are to be rewritten; the rule must fail closed. It now does: a body
  that holds another is recorded as enclosing it, and a use from a body
  that still has no declaration blocks the move. The closure and the
  clause group are scenarios of the test; the default trait method is
  M13.
- [x] M3. H3: a generic redefined with the same header, whose earlier
  instance could not follow, is taken as followed (probe 07).
- [x] M4. H3: a function value sent into a channel, or any container
  that is filled through a shared reference, bound earlier with `let`
  (probe 08).
- [x] M5. L1: a callable nested more than eight levels deep in a type
  is not seen (probe 09).
- [x] M6. L6: a destructor reads a destroyed binding after the later
  binding is rebound (probe 11), after a function value or trait object
  held by the earlier binding is assigned (probe 12), and when the
  function the destructor calls is generic (probe 13); a clause group
  (probe 14) is to be rewritten. Fixed: the order of destruction at
  close is computed from what each destructor can reach
  (`Sema.session_plan_release`); test `cases/session_destruction_order`
  (probes 11, 12, 13).
- [x] M7. L3: three rebindings in one cell still stop the compiler with
  "invalid MIR before codegen" (probe 16). Fixed; test
  `run_session_rebound_three_times`.
- [x] M8. L5: a bound written in a `where` clause is not checked when an
  earlier instance follows (probe 17). Fixed; test
  `cases/session_generic_bounds`.
- [x] M9. H1: a view rebinding that a panic skipped leaves the earlier
  value never dropped (probe 18); whether a completed `var` rebinding
  keeps its mutability past a panic (probe 22) is to be run through the
  engine, since `with notebook` stops at the failing cell. Both
  reproduced and fixed; test `cases/session_skipped_view` ("cannot
  assign to immutable variable" before).
- [x] M10. L10: a panic in a superseded helper that a pinned caller
  still runs names no related cell (probe 20). Fixed; test
  `run_session_error_related_superseded`.
- [x] M11. H2: `SessionCode.abandon` does not undo the flags and slots
  `note_flags` recorded (probe 10 needs a module whose initializer
  panics; to be rewritten). L19 through a type alias (probe 15) and K6
  with a closure inside a `defer` (probe 19) are to be rewritten too.
  The flags and slots are now forgotten with the cell (read in the
  code; the bad read did not show itself; `cases/session_module_globals`
  runs the case). The alias reproduced and is fixed
  (`cases/session_facts_follow_declarations`). A loop inside a `defer`
  with `break` and `continue` is right; a `return` in a closure inside
  a `defer` was not tried: no closure form with a block body was found.
- [x] M12. A `defer` that is the whole body of a loop or branch ran
  once, when the enclosing block ended, not when the body ended
  (`for x in 0..3: defer: total += 1` added 1). In the installed
  compiler too. Found running probe 19. Fixed in `MirLower`
  (`leave_body_scope`); test `behav_defer_single_statement_body`.
- [x] M13. A function cannot be redefined with a new signature while a
  trait's default method, written in an earlier cell, calls it: that
  default body is checked again in every cell ("function 'f' expects
  1 argument(s), found 0"). It fails safe. Skipping earlier impls in
  `check_trait_default_method_bodies` did not change it; the re-check
  is somewhere else. It was there after all (the first attempt tested
  a field that is set only when code is generated), and in the
  lowering too. Fixed in `e32672f05`. Test: the seventh scenario of
  `cases/session_reach_escapes`.

#### N. Found by the release checks when the seed was cut

The battery does not run these lanes; the release checks do, and no
seed or release had been cut since v0.16.1.

- [x] N1. Emitting the compiler as C crashed (`emit-c-test`, exit 139).
  Any enum that holds a list of itself in a variant did it:
  `enum Tree { Leaf(i32) | Node(List[Tree]) }`, `with build --emit-c`.
  Root cause, from the lldb stack: `CCodegen.collect_struct_types_from_tid`
  (`src/CCodegen.with`, the payload-enum branch) walked the payloads of
  an enum it had already collected, so it never returned. Fixed in
  `94735c571`; test `test/emit_c/enum_holds_list_of_itself.with`, shown
  crashing before the fix.
- [x] N2. `test/d_acceptance/errdefer_ordering.with` expected errdefers
  before defers. The spec says they run in LIFO order relative to each
  other; #3941 made the compiler do so and updated the copy in
  `test/behavior`, not this one. The expectation now matches the spec
  (`0eabe83ed`). No compiler change.
- [x] N3. `emit-c` refused `Enum.from_int`, which the compiler's own
  sources use. Emitted as a switch (`0a1c295b9`); test
  `test/emit_c/enum_from_int.with`. The switch is wrong for values wider
  than the argument: O8.
- [x] N4. The emitted compiler had 102 C errors from code added since
  the last seed: a runtime function used as a value, three runtime
  functions never declared, six slotmap, fiber and channel functions
  declared twice, a function-pointer type written before the closure
  type its parameter points at, and a tuple assigned to a tuple of
  another integer width. Fixed in `edac0c0d0`; tests
  `test/emit_c/fn_pointer_type_takes_closure_pointer.with` and
  `test/emit_c/tuple_integer_widens.with`, shown failing before, and the
  lane `emit-c-test` for the runtime-function cases, which no user
  program can write.

#### O. Found by the fourth review (45 probes, branch `session/m13`)

The review ran every probe; its file is `review.md` beside the probes.
Several are holes in a fix of group M whose test covered one shape
only; each line names the item it reopens. A test here is the review's
probe, run as a scenario of the named case.

Closed so far, each shown failing by the review's run of its probe on
`0a1c295b9` and passing after:

| Item | Commit | Test |
|---|---|---|
| O1, O2, O16, O17 | `41d9babb1` | `cases/session_reach_escapes` (17 scenarios) |
| O7 | `63e5c87bf` | `behav_defer_match_arm_and_nested`, `behav_defer_match_arm_reads_pattern`, `behav_defer_untaken_match_arm` |
| O8 | `24cf73602` | `test/emit_c/enum_from_int_negatives`, `enum_from_int_past_i32`, `enum_from_int_u64` |
| O14 | `d267568d0` | `jupyter_gate_d1_test` |
| O15 | `dd9482e50` | `behav_closure_return_and_try_are_its_own` |
| O3 | `910c46acf` | `cases/session_destructor_reaches_later` (five orders, one refused cycle) |
| O9 | `2ac87d0b9` | `cases/session_reach_escapes` (19 scenarios) |
| O11 | `f80107646` | `cases/session_generic_bounds` |
| O18 | `fb8b13bae` | `cases/session_error_related` |
| O5, O6, O12, O13 | `30e3aa395` | `cases/session_stopped_cell` (8 cases) |
| O21 | `a20e49adf` | `behav_recursive_enum_through_collections` |
| O19, O20 | `88af3a290` | `behav_enum_from_int_through_alias`, `behav_distinct_fn_from_function`, `behav_variant_payload_boxed_trait_object` |
| O4 | `29267c825` | `behav_closure_in_fn_reads_script_binding` |
| O10 | `5c603bb77` | `cases/session_reach_escapes` (20 scenarios: a clause group replaced by a clause group of another signature) |
| O22 | `d4614de8c` | `cases/session_module_globals` asserts the counts of noted flags and slots; shown failing with M11's two lines removed |

O15 also fixed what lay behind the refusal: a closure's `return` and
`?` were typed against the enclosing function's return type. A `return`
inside an `async` block inside a `defer` is still refused: the spec
gives `return` in an `async` block no meaning of its own, so it would
leave the `defer`.

O13's rule for a binding whose `let` never ran, taken after asking a
second agent which rule fits D292: the binding is removed when nothing
committed reads it, and stays declared without a value when a function
of the stopped cell reads it. Three lines of `session_cell_panic`
changed from "has no value" to "undefined variable" with it.

O4's test met a defect of its own: a top-level binding named like a
prelude function (`count`) was lowered as that function when another
function read it. Fixed in `c20bc909a`, test
`behav_script_binding_named_as_prelude_function`, shown failing with
the installed compiler.

O3 removed the refusal L6 added (a redefinition whose destructor reads a
later binding): the plan now destroys such a pair in the order that
works, and refuses only a true cycle.

Reads of destroyed memory, or a leak, from safe code:

- [x] O1. M2 again. A closure made at the top level of a cell (plain,
  one returning an `async` block, one returning a comprehension) calls
  `f`; a later cell redefines `f` to read `b`, and `b` can be moved.
  The same for a closure returned by a function that is then redefined
  with the same signature, and for a closure inside a live function
  that captures a local and reads `b` (probes 02, 22, 22c).
- [x] O2. M4 again. A function value stored in an imported module's
  global, or held by a pulled generator, is not seen by the reach rule
  (probes 04f, 04d).
- [x] O3. M6 again. The order of destruction at close misses a callable
  held in another binding or in an imported module's global, and a
  redefined clause group; and when two destructors need each other it
  falls back to reverse order silently, where the cell that closes the
  cycle must be refused (probes 06, 04f). The older refusal for a plain
  `fn` and the newer reordering are two mechanisms for one rule.
- [x] O4. A closure that captures a local, inside a redefined generic,
  reads a session `Box[Point]` as its raw address while the box is live
  (probe 06b).
- [x] O5. M9 again. `eat(move kept); boom(true); let kept = &xs[0]`: the
  panic skips the view rebinding and `kept` is restored though it was
  moved and destroyed (probes 09, 09b).
- [x] O6. M7 again. `let g = [move g]; boom(true); let g = (move g, 2)`:
  the first rebinding completed, the panic skipped the second, and the
  list is never destroyed and `g` has no value (probe 07).

Wrong behaviour:

- [x] O7. M12 again. A `defer` that is the whole body of a `match` arm
  runs for arms not taken; `Some(s) => defer: ...` fails to lower; the
  inner `defer` of `defer: defer: ...` never runs (probes 12, 12b, 12c).
- [x] O8. N3 again. The emitted switch for `from_int` takes the
  argument's C type, so a declared value wider than the argument
  collides or matches wrongly, a negative value matches an unsigned
  argument, and a `u64` value prints as a negative number (probes 14 to
  16b).
- [x] O9. M13 again. A default trait method that was never called is
  lowered again in the cell that changes the signature of a function it
  calls, and the cell fails LLVM verification (probe 13).
- [x] O10. A clause group replaced by a clause group of another
  signature fails LLVM verification (probe 02, case 7).
- [x] O11. M8 again. A `where` clause on a compound type
  (`where List[T]: Tr`), with a generic trait (`where T: Conv[str]`) or
  with a shape (`where T: { z: i64 }`) is not checked when an earlier
  instance follows (probe 08).
- [x] O12. M9 again. After `var g = take(g); boom(true); let g = take(g)`
  the binding's mutability is the one from before the cell, not the
  one the completed rebinding gave it (probe 09, cases 9d and 9e).
- [x] O13. REPL. After `let x = fail(true)` panics, `let x = "text"` is
  an internal compiler error; and a binding whose `let` never ran is
  listed by `%who` as uninitialized. Jupyter with Python lists no such
  name (probes 23c, 23d).
- [x] O14. `impl Foo:`, `impl Tr for T:` and `trait Tr:` are reported
  `invalid`, not `incomplete`, so they cannot be typed over several
  lines in the REPL or a console client (probes 24, 25).
- [x] O15. `return` or `?` inside a closure, and `return` inside an
  `async` block, are refused with E0901 when the closure or block is
  inside a `defer` (probes 21, 21b). This is the case M11's line said
  was not tried.
- [x] O16. M5 again. A record nested more than eight deep, or any
  recursive type, is treated as able to hold a callable, so a move is
  refused that nothing forbids (probe 05). The depth limit becomes a
  set of visited types.
- [x] O17. M3 again. Renaming a parameter of a redefined generic counts
  as a change of signature, because the headers are compared as text
  (probe 03).
- [x] O18. M10 again. A superseded helper written in a silent cell is
  named by the preceding counted cell, or `cell [0]`, in the panic
  message and in `with_stale_callers` (probes 10, 25).

Compiler defects outside sessions, met by the probes:

- [x] O19. `from_int` through a type alias crashes native code
  generation (probe 17).
- [x] O20. A `distinct fn` value made with `as`, and an enum holding
  `Box[dyn Tr]`, abort in `Codegen.coerce_value_to_type` (probe 04).
- [x] O21. An enum that holds a list of a struct that holds the enum
  fails native code generation (probe 18).

- [x] O23. Found by the evaluator-agreement lane on O15's test. A
  function or block whose last expression is a variable returned the
  value its `defer` left, where `return t` and the evaluator return the
  value read before the `defer` ran. O15's test expected the wrong
  numbers and is corrected. Fixed in `c57c73e3c`; test
  `behav_defer_runs_after_tail_value_is_read`, which the installed
  compiler fails.

- [x] O24. Found by the release checks. O4's change stopped the compiler
  (index out of bounds) on a closure inside a default method an impl
  inherits, where the body has no function node of its own. Fixed in
  `88b93eedd`; test `behav_3343_default_method_body_is_the_modules`,
  which failed in `validate-all-tests-full`.
- [x] O25. Found by the release checks. The emitted C declared `labs`
  again with `int64_t`, against the system header's `long`. Fixed in
  `00c28e3a2`: `abs`, `labs`, `llabs` and the `ato` family are among the
  names the included headers declare; test
  `test/emit_c/fn_address_read_from_global`.

Tests that do not test their line:

- [x] O22. M11's test of `SessionCode.abandon` passes with the fix
  removed. It needs an assertion on the flag and slot counts.

#### P. Found by the fifth review and the surgery proposal (2026-12-26)

The fifth review read the branch and concluded that reach, the commit of
a cell and the identity of a function version are each answered in
several places that disagree, so a fix in one place leaves the next
shape open. `docs/proposals/017-jupyter-surgery.md` proposes one model
for each and found more defects by the same reading. Each line below was
run on `00c28e3a2`, in a session of its own, unless it says "read". These
are closed by the surgery's steps, not one at a time; a line names the
step.

Reads of freed or unset memory from safe code:

- [x] P1. A cell redefines `f` to read a new binding and panics before
  the binding's statement. `f`'s earlier callers already call the new
  body; the next cell's call ends in a segmentation fault. The same
  through `let g = f; g()`. (Surgery step 6a.)
- [x] P2. A generic redefined with the same header and another inferred
  return type, or a return type alias that changed: the earlier instance
  keeps its callers, nothing records that it is still called, a binding
  it reads is moved, and the call reads freed memory. (Step 5.)
- [x] P3. A function value assigned, in a later cell, to a variable an
  earlier function calls; or an impl written in a later cell and called
  through an earlier function that takes the trait object: the later
  body is called before a binding it reads has a value. No panic and no
  redefinition is needed. Segmentation fault. (Step 6a.)
- [x] P4. A view into a list is held across a call to an earlier function
  whose callee was redefined to push to that list; the view reads the
  freed buffer. (Step 6e.)
- [x] P10. A generator is pulled and left suspended; its function is
  redefined with the same shape and without the read; the binding the
  old body reads is moved; the resumed generator reads freed memory.
  (Step 6.)

Wrong behaviour:

- [x] P5. `let g = keep(&Bomb { z: 0 })`, where the temporary's destructor
  panics after `g` is stored: the stored value's destructor never runs.
  (Step 7.)
- [x] P6. Two closures and one value whose destructor calls both are
  refused as a cycle of destruction that does not exist. (Step 6c.)

Read, not run:

- [x] P7. A cell that fails to load leaves its native libraries and
  absolute symbols behind (`SessionCode.abandon`). (Step 2.) Tried
  2026-12-27 and not reproduced as first written: a cell that names a
  library and then fails in an imported module's initializer never
  reaches the define, and a later cell that does not name the library is
  refused as in a new session (`cases/session_gate_native`, "a cell that
  failed to load left no native name behind"). A cell that fails after
  the define (a load refused for size, or output that cannot be
  captured) is still to be built; the item stays open until then.
- [x] P8. The list of global initializers grows by the whole session on
  every cell; generator functions are declared from the oldest signature
  of a name. (Steps 1 and 3.)
- [x] P9. About ten fields of the first engine, and their readers, are
  still in Sema, MirLower and Zcu. (Step 1.)

Found by the generated matrix (`cases/session_reach_matrix`, 174
scenarios, each in a process of its own; written by the reviewer, run
on `63a03fe24`: 143 right, 2 over-blocking, 29 wrong, of which 16 are
P1 to P5, P7 and P10):

- [x] P11. A function's address is handed to a C library as a callback;
  the function is redefined with another signature; the binding the old
  body reads is moved or rebound, and the callback then reads freed
  memory (matrix 41, 136, 153). (Step 6: handed to foreign code.)
- [x] P12. A `gen fn` redefined with another signature stops the
  compiler with invalid MIR: its synthesized run function takes the
  earlier signature (matrix 85, 86). (Step 3.)
- [x] P13. Every cell with a `c_import` leaks compiler memory: the table
  of emitted names is cleared when an import begins and never freed
  when it ends (matrix 39, 40, 105 to 108, 135, 152).
- [x] P14. A panic inside a pulled generator's body, resumed in a later
  cell, ends the whole process (exit 134). Found when the presence
  check tripped inside P10's generator; it happens with no redefinition
  (`gen fn` that yields once and then panics).

- [x] P15. Found by the reviewer reading the presence check. A field or a
  variant's payload moved out of a session binding leaves the binding's
  flag set, since the flag is also its drop flag and the rest must still
  be destroyed. A body in a later cell that reads the moved part reads
  zeroed storage.

- [x] P16. Found while fixing P14. A value whose destructor panics was
  destroyed again by the unwind: a parameter the function consumes, a
  `return` or `break` past it, and `drop(b)` on a binding, after which
  the session still held `b` as having a value and destroyed it a third
  time at close. The drops of a return or a break shared one unwind
  region, and an explicit drop cleared the binding's flag after the
  destructor ran.
- [x] P17. Found while fixing P14. When stopping a pulled generator
  panics (a `defer` or a destructor in its body), the `Pulled`'s own
  destructor left before it freed the coroutine's stack and its header.

- [x] P18. Found by step 7's switch. A function of a stopped cell reads a
  binding the cell was to rebind to another type: `let x = 1`, then
  `stop(true); let x = [x]; fn g() -> isize: x.len()`, then `g()`. `g`
  is compiled against storage that was never made, while the question
  "are its bindings set" was asked by name and found the earlier `x`.
  The session now keeps the storage a stopped cell planned and never
  made, and a cell that reaches a function reading it is refused before
  it runs; the same function no longer holds the earlier `x` to its
  type, since it does not read that storage.
- [x] P19. Read by step 7's switch: the record of where a session binding
  was moved took a move of any binding of that name. Reproduced as a
  wrong answer: after `eat(move held)` and a stop, a block's own `let
  held` or a closure's parameter `held` later in the cell left `held`
  reported as "has no value" in place of "use of moved value".

- [ ] P20. Found when a new suite case died with an impossible allocation
  request. A module's `const` with the name of another module's enum
  member was lowered as that member's integer: `const MOVE = "..."`
  beside `enum Kind: i32` with `MOVE = 5` gave the text the value 5,
  with no error. It is on main as well, and in a plain program.
  `lower_var` took the enum-member path for any bare name some enum
  declares, unless the checker had marked a global read, and the
  checker does not mark constants. The same case then showed a second
  collision: a global with the name of one a bundled std module
  provides (`BASE` in `std.engines.zlib.defs`) shared that module's
  storage, because the pass that gives colliding globals their own
  symbols skipped globals a bundle provides. Both are bugs on main and
  not the session's subject. Two fixes were written and reverted on
  2026-12-27 after review: the first re-derived the checker's answer in
  the lowering by name and type, and the second made valid programs
  fail (a renamed constant as an array length, or in `comptime`). The
  fix belongs on the branch of main fixes that lands before this one,
  with one resolver of a module's constants and globals that the
  checker's collection pass, `comptime` and the lowering all use. The
  session's own test no longer depends on it.
- [x] P21. The compiler leaked in its C-import path, which a session runs
  in its own process (matrix 105 to 108). Three places: a C string per
  type-name comparison (4,306 blocks for one `stdio.h`), the scope a C
  initializer or function body is translated in, and the strings of
  the translator's three pools. An import served from the cache skips
  all three, which is why the matrix saw them in some runs only.

- [x] P22. Found by a probe on 2026-12-27, after the reviewer reported the
  checker giving an earlier type the destructor of a later type of the
  same name. A type declared again with another layout: a value of the
  earlier type calls the later type's method and reads a field it does
  not have. `type Held { id: i64 }` with `fn shown() -> i64: id + 100`,
  `let first = Held { id: 1 }`, then `type Held { id: i64, tag: str }`
  with `fn shown() -> i64: id + tag.len()`: `first.shown()` gives 1,
  not 101. §3.1 says a redefined type is a new type whose identity
  differs; the two types are distinct, but their impls and methods are
  found by the type's name, and two declarations are told apart by
  their source path, which every cell shares
  (`compute_colliding_decl_identities_range`). The destructor itself is
  not misapplied when the session closes; the checker's record of it
  is. Fixed at the root the outside review named: a type declared again
  in a later cell gets an identity of its own when it is created, the
  earlier type keeps the bare name for good, and nothing becomes
  ambiguous after the fact. Four errors in the first version of the
  fix, three in the second and three in the third were found by that
  review before any of it was committed.
- [ ] P23. Read by the reviewer, then reproduced: the process ends with a
  segmentation fault. A trait declared again while a `Box[dyn Trait]` of
  the earlier trait is alive: `trait Named` with `name`, a boxed value,
  then `trait Named` with `title` and `name`, then `held.name()` on the
  earlier box. The earlier trait and its impls are marked superseded
  and the later one takes the same identity, so the call goes through
  the later trait's slot into the earlier value's table.
- [ ] P24. Read, not run. A cell declares a type name that a module the
  notebook imported already declares, or imports such a module in the
  cell that declares the name. The range scan can make the earlier
  cell's name ambiguous after the fact; the two registrations in
  `record_named_type_with_pub` are now exclusive, and the fix for P22
  is limited to a name declared again in the notebook itself.
- [ ] P25. Read; one shape probed and right (each `Pair` value picks its
  own field after the template is declared again with another layout);
  no test yet. A generic type template declared again:
  `default_generic_template_tid` answers 0 when two templates share a
  name, and an instance made with no template matches either.
- [ ] P26. Read; one shape probed and right (each value runs its own
  enum's method after the enum is declared again with other variants);
  no test yet. An enum declared again: its variants and its `.values()`
  are found by the enum's bare name.
- [ ] P27. Read, not run. The catalog lists both declarations of a type
  declared again, as version 1 and version 2.
- [ ] P28. Known wrong, left by P22's fix. A function written `fn Tag.f()`
  in a cell where `Tag` is an alias, with `Tag` later declared as a
  type of its own: asked in a later cell, its owner is the later type.
  The fix is to record such a function's target type when it is
  collected, as an impl block's is.
- [ ] P29. Read, not run. A cell declares a type name that a std file
  declares: a method added in a later cell cannot use a bare field
  name and must write `self.`.

Over-blocking the matrix found beside P6: a move is refused while a
suspended task that has not yet called the function is alive (matrix
37). That is the frames root of the surgery's §5.4 and stays refused.

In place since `2ba4a5bf6` (surgery step 8, taken first): a body other
than the cell's own checks that a binding has a value before it touches
the binding's storage. P1, P2 and P3 now stop with a `BUG:` line naming
the binding and the function, and the session goes on
(`cases/session_presence_check`, 6 scenarios). They stay open: the rule
is that the check before the cell runs refuses them. P4 is not covered
by it (a view into what a binding owns), and P10 trips it and then meets
P14.

Done of the surgery, on the branch `session/surgery`:

| Step | Commit | What |
|---|---|---|
| 1 | `2caf0cc95` | One `SessionState` on Sema; the first engine's dead fields gone; the initializer list rebuilt for each cell |
| 2 | `9846bf4c1` | What a cell bound of C names is rolled back when it fails to load; what the JIT library defines is kept apart and only grows |
| 3 | `c87ea14a8` | Body identity (`BodyId`, `BodyRecord`, `MirBody.body`); the effect tables keyed by it; dispatch expanded when asked. By the reviewer, with `1b5966d73` and `af395dca2` |
| 6, in part | `06887d96a`, `3b5d9af97` | Every reach question follows a redefined function to the body its callers now reach; a view of a top-level binding is checked against the calls made while it is live |
| 7, in part | `d4b065298` | A value stored into a new binding is destroyed in the unwind if its statement fails after the store |
| 8 | `2ba4a5bf6`, `30701f204`, `0819a2e6e`, `19852c09e` | The presence check; a binding's flag cleared wherever its value is destroyed, moved or its storage given up |

Closed by these, each shown wrong by the generated matrix before and
right after:

| Item | Commit | Matrix scenarios |
|---|---|---|
| P1 | `06887d96a` | 163 to 166: refused before the cell runs, `x has no value, and this cell reaches a function that reads it` |
| P2 | `3afcff55f` | 90 to 93; `cases/session_reach_escapes` (22 scenarios) |
| P3 | `c87ea14a8` | 171, 172 |
| P4 | `3b5d9af97` | 173; `err_script_binding_view_across_writing_callee`, `behav_script_binding_view_ends_before_writing_call` |
| P5 | `d4b065298` | 169 |
| P7 | `9846bf4c1` | 170; `cases/session_gate_native` (a load refused for size) |
| P13 | `480c5e0e2` | 39, 40, 105 to 108, 135, 152 |
| P14 | `8d0c1f6e1` | `cases/session_pulled_generator_panics` (nine scenarios at two levels); matrix 73, 137 and 154 no longer end the process |
| P16 | `2c7401f48` | `cases/session_destructor_panics` (4 scenarios) |
| P17 | `d72113eb9` | `session_gate_allocations_test`: a generator that panics while it is stopped leaves nothing on the heap (a probe showed three blocks before) |
| P18 | `a77892a5a` | `cases/session_frame_slots`: a function of a cell that stopped before the binding it reads (4 calls refused, the name keeps its value, the function works once declared again) |
| P19 | `c61e4f887` | `cases/session_frame_slots`: a moved binding, and a later binding of its name the cell never reached (block, closure, function) |
| P11 | `cb6e326a1` | matrix 41, 136 and 153: a function handed to C stays callable after it is declared again |
| P10, P12 | `5fe2d37e6` | `cases/session_generator_versions` (8 scenarios); matrix 73, 74, 85, 86, 137 and 154. One root: a generator's helper functions were registered once per name, so a later declaration reused the first one's body and signature |
| P6 | `04dca7262` | matrix 103: two closures and one value whose destructor calls both close without a refusal |
| P21 | `62e0b50c0`, `d4cf718e0`, `41bed2f20` | `session_gate_allocations_test` imports a header it writes itself and requires no leak (55 blocks before); matrix 105 to 108 |
| P22 | `77f137729` | `cases/session_facts_follow_declarations`, `run_session_type_declared_again`: each value keeps its own methods directly, through an earlier function, as a trait object, in a derive and at close; a name that was an alias and one that becomes an alias |
| P15 | `b0f28ddf8` | `cases/session_partial_move` (2 scenarios); before it, the call after the move ended in a segmentation fault |
| P8 | `2caf0cc95`, `c87ea14a8` | (read) the initializer list is rebuilt for each cell; generator functions are declared from the bodies handed to code generation |
| P9 | `2caf0cc95` | (read) the fields and every path gated on them are deleted |

P4 was not a session defect: the same program as a plain script, with
no notebook, was accepted by the installed compiler and read a freed
buffer. The check that refuses a call which writes a place under a live
view covered module globals only; it now covers top-level bindings.

P2's fix is the check side reading the fact the loader reads (the two
instances' concrete shapes). The one family table of the surgery's step
5, which replaces both readers and the comparison of header text, is
still to do.

The generated matrix on the branch: 163 right, 2 over-blocking, 9 wrong (it began at 143
right, 29 wrong).

Step 4 came back from `session/surgery-audit` and is merged: every use
MIR makes is checked against what the checker recorded, and a cell
with an unrecorded use is refused with a `BUG:` line that names it
(`session_mir_use_audit_test`, 12 omitted recorders). Two changes were
needed on top of step 7: a read of session storage is matched to its
record by storage, and a value built as a call argument records the
drop its statement owes when it unwinds. The audit's rows for a cell's
own storage are still report-only; closing them is in hand on
`session/surgery-audit-owner`, with more matrix scenarios on
`session/surgery-matrix-2` and a sweep of the C-import path for leaks
on `session/cimport-leaks`. The matrix is 173 right, 1 over-blocking
(37, the frames root) and 0 wrong. Step 7's switch came back from
`session/surgery-frame-switch` and is merged: the frame is the
session's stored state, as slots named by the binding that made their
storage and names that map to them; `SessionBinding`, `slot_order`, the
`$set` and `$earlier` symbols, `session_settle_run` and
`session_settle_stopped_binding` are gone; a cell whose fold differs
from the checker's working copy is refused before it runs. It fixed
four defects on the way, each with a scenario in
`cases/session_frame_slots`, and three answers of a session change (the
order of the catalog; a binding a stopped statement never reached to
move keeps its value; a binding declared without a value, later bound
and moved, is reported as moved). `017-jupyter-surgery.md` §7 step 7
says where the code is not §5.5. P14 came back from
`session/surgery-coro` and is merged: a coroutine's entry now has the
catch the two other stack switches have, and the panic is raised again
in the cell that resumed it.

Still open, and what each waits for:

- Step 6 of the surgery is not done. P6, P10 and P11 are closed by roots
  added to the functions that were there (`session_called_past`,
  `session_plan_release`, `session_capture_blocker`), which are still
  four separate walks; the one reach, its census lane and the report of
  what `lib/std` hands out are still to write.
- Fixes for bugs that are on main sit on this branch and on
  `session/m13` (the C-import leaks, the `Pulled` leak, the view across
  a writing call, and fourteen on `session/m13`). They move to one
  branch cut from main, which is batteried and merged first; both
  session branches are then rebased, and stay drafts until then. Two
  more belong there and are not fixed: a method given through an alias
  (`type Tag = Other`, `impl Tag`) cannot use a bare field name, in a
  plain program too; and a closure whose parameter has the name of an
  outer binding is taken to capture that binding (matrix 198, 200,
  202 of the larger matrix).
- P15's rule is a choice not ruled: a field or a payload cannot be moved
  out of a top-level binding of a session; the binding is taken apart
  with a pattern or moved whole. D283 asks the same of a caller who
  wants one part of a record. The alternative, a flag for each part kept
  across cells, was not built.

Not reproduced: the fifth review's third defect, an inherited default
method that reads a session binding. Such a method is refused at check
("undefined variable"), in a script too; an impl's own method that reads
a binding is seen and the move refused. A trait object whose destructor
or method reads a binding also refuses the move today; the surgery keeps
both as scenarios.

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
4. **A `var` with no initializer** (#4040). *Settled by the mission and
   delegated (D237): zero when zero is a value of the type, otherwise
   unassigned until first assigned. Item B5 of §6A.6; done as D293,
   specification §29.8a.*

## 8. References

| Project | Path | What it shows |
|---|---|---|
| Scala 3 REPL | `.reference/scala3/repl/src/dotty/tools/repl/` | Session model: a module per input, earlier inputs imported, immutable state |
| clang-repl | `.reference/llvm-project/clang/lib/Interpreter/` | Materializing one unit per input through ORC; the cost of rollback in a mutable compiler |
| Julia | `.reference/julia/doc/src/manual/worldage.md`, `src/gf.c` | Replacement with direct calls and invalidation |
| evcxr | `.reference/evcxr/` | A source rewriter and its costs; a minimal kernel |
| Mojo | `.reference/mojo/mojo/lib/REPLSupport/`, `lib/MojoLLDB/`, `docs/compiler/overviews/MojoREPL.md` | A persistent parser context with a module per cell and earlier cells' declarations imported, as here. Statements are wrapped in a function by rewriting the text, and persistent variables are pointers in a generated struct; its own documentation lists the ownership gaps that causes. Runs inside LLDB, which gives it a debugger and a separate process for user code |
