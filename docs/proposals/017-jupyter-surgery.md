# With Jupyter engine: surgery on the session compiler's middle layer

**Status.** Ruled, 2026-12-26 (D294): the surgery goes ahead as written
here, and the five questions of §9 are each ruled (a). The branch
`session/m13` lands first; the surgery is then a stack on main. Written from a clean reading of
branch `session/m13` at `9f000fe34` (worktree `~/.local/with-staging/jup-d`),
the five reviews, the rulings D285 to D292 and `docs/mission.md`.

**Nothing in this document was run by its author.** A release-check job
held the worktree while it was written. The claims of §2.5 were run
afterwards and their results are in that table: eight reproduce, one does
not. Every claim about what a program does is from reading
the source. Where a claim needs a run to stand, the line says "not run".
§2.5 lists the claims that should be run before any edit.

Paths with no prefix are under that worktree. Paths under `.reference/` are
under `~/with/.reference/`.

This document proposes changes to `docs/proposals/017-jupyter.md` §3.2, §3.4
and §6A.2. It changes no language rule. The questions that need a ruling
are in §9.

---

## 1. Summary

The architecture of `017-jupyter.md` §3 stays: one compiler kept alive, a
cell appended to it, an object in memory, ORC, stubs, structured unwind.
D285 to D292 stay as ruled. The wire, the kernel, the engine API, the
document layer and the unwind layer are not touched.

Four things in the session compiler's middle layer are replaced, each by one
model.

1. **Reach.** Five routines answer "can old code still run, and what does
   it touch" from different tables (§2.2). They are replaced by one
   function over one graph. The graph is the effect graph Sema already
   keeps for every script (calls, drops, dynamic calls, calls through
   values, reads and writes of top-level bindings), re-keyed by a body
   identity and given the one edge a session adds: a call to a replaceable
   function goes to its *family*, and a family has one current body. MIR
   does not own the graph. MIR audits it on every cell: a use found in a
   lowered body that Sema did not record refuses the cell.
2. **Commit.** Checking no longer leaves the binding table in its
   end-of-cell state for commit to undo. Checking emits an ordered list of
   frame effects, one group per top-level statement. Commit is a fold of
   the effects of the completed statements over the frame as it was before
   the cell. The one-byte record beside each binding stays, because it is
   the binding's drop flag and says something the list cannot.
3. **Identity.** A function version is identified seven ways today and the
   conversions between them are scans that give up silently. Bodies,
   bindings' storage, families and cells get typed identities. A spelling
   is resolved once, by Sema, and every later stage is handed the
   identity. The last step makes one symbol one declaration again, so the
   tables in the rest of the compiler that assume it are right without
   being visited; how is chosen once the earlier steps and the audit are
   in place (§5.6).
4. **A second line.** Today every hole in a static analysis of the whole
   session is a read of freed memory. A read of a binding by any body
   other than the cell that owns the frame checks the byte that says the
   binding has a value. The static rule stays the rule (D286 requires a
   refusal before publication); the check makes a wrong answer a panic
   that names the binding. Review 5 did not propose this. It is the part
   taken from Vale.

Session state moves into one struct on Sema. `SemaFork.with` stays: grouping
fields does not make `Sema` copyable (§2.3).

The design draws on three compilers (§3): Rust for identity apart from
name and for one forward reach over a closed list of uses; Zig for
recording facts under the unit that was analysed and for republishing a
function at its old address; Vale for a reference that can tell when what
it points at is gone. §5 names the source of each type and rule.

---

## 2. Verdict on review 5

### 2.1 History and root causes

| Review 5 says | Verdict | Evidence |
|---|---|---|
| Three eras; the first was thrown away and left dead fields | Agree on the dead fields. Commit counts not checked. | `session_prior_end`, `session_storage_sites`, `session_take_sites`, `bind_session_places` are declared at `src/compiler/Zcu.with:184-187`, initialised to nothing at `:288-291`, copied to Sema at `:539-542`, and nothing else assigns them. Their readers are live code that can never fire: `src/Sema.with:7685-7696`, `src/SemaCheck.with:17246-17296`, `src/MirLower.with:1049`, `:6560`, `:14916`. |
| Root cause 1: identity and name were never separated | Agree, and it is worse than stated. | A function version is named by its signature index (`script_capture_records`, `global_calls`), its symbol (`sig_lookup`, `session_fn_abis`, MIR's `body_fn_syms`), its declaration node (`SessionEdge.from`/`.to`, `session_pinned_templates`), its declaration index (`superseded_decls`, `session_decl_abis`, the argument of `session_called_past`), its name as text (`Zcu.session_bodies`, `Sema.session_emitted`, `SessionFnFamily.name`), a session body number (`session_next_body`, the `__wcu$N$` prefix) and, for closures and initialisers, an offset band (`-2 - node`, `GLOBAL_INIT_BODY`, `GLOBAL_PARAM_BODY`, `GLOBAL_DISPATCH_BODY`). Each conversion is a scan, and each scan's failure branch means "not a blocker": `src/Sema.with:11304-11309` (`holder < 0 ... continue`), `:10757` (`to == 0: continue`), `:10846` (out of range returns nothing), `:10729-10732`. |
| Root cause 2: five owners of "can old code still reach this" | Agree on the count. Disagree that all five are heuristics. | Four were added by the session. The fifth, `global_calls` with its dispatchers, is Sema's effect graph, written from about a dozen places in `SemaCheck.with` (`note_call_global_effects` `:4696`, `note_drop_global_effects` `:4766`, dynamic calls `:37983`, callable values `:4659`). Every compiled script already depends on it for D184 and D39. It is the owner the session should have extended. §2.4 item 2. |
| Root cause 3: the transactional commit is half built | Agree. | Checking writes end-of-cell state into `SessionBinding` (`session_settle_cell`, `src/Sema.with:10974-11016`). After the run, `session_settle_run` (`:11156`) and `session_settle_stopped_binding` (`:11181`) work backwards from it using node comparisons (`session_statement_ordinal`, `:11143`), the `$earlier<node>` symbols (`:11191`, `:11235`) and `reached - 1` (`src/compiler/SessionCompiler.with:865`). Stubs are repointed before the cell runs (`:845`). |
| Root cause 4: patching by checkbox | Agree. | `017-jupyter.md` §6A.6 groups M and O: fourteen of O's items reopen an item of M. |

### 2.2 The five defects it claims

| Claim | Verdict | Reading |
|---|---|---|
| 1. A stub repointed before a panic, then a call that reaches the new body through an old caller, reads a binding that never got a value | Agree. Reproduced (§2.5): a segmentation fault in safe code, by a direct call and through a function value. | `check_script_capture_order` (`src/SemaCheck.with:4084-4176`) walks `global_calls` from the cell's `main`. A caller compiled in an earlier cell has an edge to the earlier body's signature index. The capture record of the unset binding is under the new body's index. Nothing in that function follows a stub. |
| 2. A generic redefined with the same header and another inferred return type | Agree. Reproduced (§2.5), and so did the alias variant. | The check side compares header text (`session_fn_abi`, `src/Sema.with:10647-10651`; `session_called_past`, `:10792-10793`) and concludes the old body is dead. The run side compares the instance's concrete shape (`SessionCode.follow`, `src/compiler/SessionCompiler.with:603-615`) and leaves the caller on the old body. Two deciders, one fact. |
| 3. An inherited default trait method that reads a binding directly | Wrong. Did not reproduce (§2.5). | The program never gets as far as `session_capture_blocker`. By reading, a default method's body is not given the top-level bindings at all: `inject_script_captures` (`src/SemaCheck.with:5708-5711`) enters them only for the cell's `main` and for a declaration marked as a script helper, and a default method is neither. The read is refused as "undefined variable", in a script too. The fail-open branch review 5 read (`src/Sema.with:11304-11309`) is real and is unreachable by this route. Review 4's probe 13b was this program, and its silence was the answer. See the note under this table. |
| 4. `Pulled` matched by name; generator state, `TY_EXTERN_FN` and C callbacks missed; destructors unioned onto every callable holder | Agree. The false cycle reproduced (§2.5). | `src/SemaCheck.with:10164` matches the text `"Pulled"`. `:10166-10167` returns false for every pointer, which is why `Pulled` (`lib/std/task.with:335`, one field `core: *mut u8`) needed a name. `TY_EXTERN_FN` has no case. `session_plan_release` adds every session destructor's reach to every binding whose type may hold a callable (`src/Sema.with:10887-10894`). `session_drop_bodies` sees only non-generic `impl Drop` written in cells (`:10858-10867`). |
| 5. Whole-program loops, a growing `global_init_order`, `abandon` leaving `natives`, dead fields | Agree. | `declare_generator_functions` scans `0..sig_names.len()` (`src/Codegen.with:5468-5474`). `order_global_initializers` pushes every initialiser again on every cell and nothing clears the list (`src/SemaCheck.with:4318-4325`, `:4389`; called per cell at `:2996`). `SessionCode.abandon` (`src/compiler/SessionCompiler.with:544-551`) does not undo the pushes at `:394` and `:479`. |

**A note on defect 3.** The run closed the defect and opened a question.
A function may read a top-level binding (D184). An impl's own method may:
the run shows it is seen and blocks the move. A trait's default method
may not, in a notebook or a script, and the message is "undefined
variable", which says the name does not exist when it does. Whether that
difference is meant is not for this document to settle. What the model of
§5 does to the question: nothing in it tells a default method from a
function. An inherited default method is a body with its own identity
(§5.2); if its scope were given the frame's names as a function's is, its
reads would be recorded under that body, once for each impl that inherits
it, and every question of §5.4 would see them with no new rule. The one
thing a ruling would have to say is which cell's frame such a body sees
when the impl is written later than the trait, which is the viewpoint of
§9 question 3.

### 2.3 The three replacements it proposes

**1. One body graph, extracted from MIR. Partly agree.**

Agree: one graph; a first-class identity for every body, never zero; no
scan of declarations; no header text; stub families decided once; a type
rule that fails closed.

Disagree on who writes it. Four reasons.

- *The decision is needed before MIR exists.* Sema's own checks need to
  know what a callee can reach while the cell is being checked:
  `check_script_capture_order`, `check_calls_against_live_global_views`
  (`src/SemaCheck.with:4940`) and `check_script_nonescaping_helpers`
  (`:4210`). They run for every script. If the session's graph comes from
  MIR, those three keep Sema's graph and there are two owners again, which
  is the fault being removed.
- *Law 3 and D292 rule 4.* A call's target is a "what". D292 rule 4 says
  dependencies are "recorded from the calls the checker resolved". H3 read
  them from lowered code instead (`mir_body_fn_uses`,
  `src/MirLower.with:18536-18550`), and each cell's edges reach Sema only
  after that cell has been committed
  (`src/compiler/SessionCompiler.with:304`).
- *MIR does not carry identity today.* `MirLower.with` asks Sema for a
  signature by symbol in 31 places and `Codegen*.with` in 11 (counted with
  `rg 'sema\.get_sig\(|sema\.sig_lookup'`). A body lowered in a later cell
  than the one that checked it resolves its callees against the later
  cell's tables. That is O9 and M13.
- *The extractor as written is not closed.* It reads three kinds of
  constant. A drop, a dynamic call and a call through a value are not
  constants.

What MIR is right for is the proof that the graph is complete. MIR is a
small closed language, and code generation can only emit a call or take an
address that MIR names. So: Sema writes the graph; a MIR visitor with an
exhaustive match over terminators, casts, constants and drops runs on every
lowered body of every cell; a use it finds that Sema's facts for that body
do not contain refuses the cell with a `BUG:` line naming the body and the
construct. That is "may verify" in Law 3's words, and it is always on, not
a test mode. If the audit, first run in report mode (§7 step 4), shows
Sema's recorder is wrong across many kinds of construct, the writer changes
to MIR and nothing else in §5 changes: the model does not depend on who
fills it in.

**2. A forward FrameOp commit, and publication after execution or a clean
rollback. Partly agree.**

Agree: ordered effects; commit folds the completed ones over the state
before the cell; `session_statement_ordinal`, the `$earlier` slots and the
inversion go.

Disagree on two points.

- *The flags cannot be replaced by a cursor.* A cursor says which
  statements completed. It cannot say what a statement that did not
  complete did to a value on its way to failing: `use(move x, boom())`
  gives `x` away and then panics. It cannot say which branch of a top-level
  `if` ran. The byte beside a binding's storage is that binding's drop
  flag (D72, D82), kept in the frame because the frame outlives the
  function that wrote it. Two facts need two records: which names mean
  which storage (ordered, per statement, a cursor) and whether a storage
  holds a value (per storage, last write wins, a byte). D292 rule 2 says
  the rule "replaces the per-binding flags". §9 question 4 asks Eric how
  to read that.
- *Publication after execution is wrong.* A cell's own statements may call
  an earlier function that calls the function the cell redefines. A script
  run of the same text calls the new body. So the stubs move before the
  first statement runs, as they do now. A rollback of declarations after a
  stop is not available either: a completed statement may have stored a
  value whose type or whose function belongs to the cell. A stopped cell's
  declarations stand (§5.5, and §9 question 1).

**3. One `SessionState` on Sema, so Sema is copyable and `SemaFork.with`
goes away. Agree with the struct; the consequence does not follow.**

`sema_fork` is a struct literal that copies every field
(`src/compiler/SemaFork.with:5`). It exists because the intern pool handle
needs `.clone()` and the tree is replaced, and because With does not copy a
non-`Copy` struct implicitly. Grouping 37 fields into one does not change
either. What the struct does buy: the fork today also *resets* some session
fields, buried in a 1,225-line literal (`session_tasks_live: false`,
`session_emitted: [:]`, `session_ownership_refusals: 0`, `:35-45`). With one
struct, what carries over and what starts empty is one function. `SemaFork`
shrinks by about forty-five lines and stays.

"Pass the exact `sig_idx` on `MirBody`" is right and is in §5.1. "Audit
every loop in one sweep" is the same method that failed four times. §5.6
restores the property the loops assume and asserts it after every cell.

### 2.4 What it missed

1. **Nothing checks the checker.** All three replacements leave memory
   safety resting on a static analysis of an open, growing program being
   complete. Each of the nine use-after-frees in review 3 and the six in
   review 4 was a hole in that analysis, and each hole was a read of freed
   memory, not a refusal. Under Law 4 a fact may be inferred only when
   being wrong cannot create unsafety. "No live body reads this binding"
   is inferred, and being wrong is unsafe. §5.5 gives the frame a runtime
   truth and has non-owning readers check it. This is the fourth thing.

2. **Sema already has the graph, and that graph has a whole-program
   assumption of its own.** A dispatcher (the node that stands for "any
   impl of this trait method", "any callable of this type" or "the drop
   of this type") is expanded into its targets once, when it is first
   created (`expand_global_dispatchers`, `src/SemaCheck.with:4665-4686`;
   creation is deduplicated at `:4545-4557`; the pass runs per cell at
   `:4941`). In a whole-program compile every body exists by then. In a
   session, an impl or a callable value that arrives in a later cell never
   joins a dispatcher an earlier cell created. Only one reader recomputes
   it (`session_reached_from`, `src/Sema.with:10941-10942`, the O3 fix).
   A program that should be refused and is not (reproduced, §2.5: a
   segmentation fault in safe code):

   ```with
   // cell 1
   var cb: fn() -> i64 = one        // fn one() -> i64: 1
   fn call_cb() -> i64: cb()
   call_cb()
   // cell 2
   fn reads_y() -> i64: y.x
   cb = reads_y
   call_cb()                        // reads y before its statement has run
   let y = Box.new(Point { x: 1 })
   ```

   No panic and no redefinition is needed. The same shape with a trait
   object and an impl written in the later cell reproduced too.

3. **The other Sema checks that use reach do not follow a stub either.**
   Review 5 names `check_script_capture_order`.
   `check_calls_against_live_global_views` uses the same walk. A view
   into a `var` binding held across a call to an earlier function whose
   callee was redefined to assign that binding is not seen. Reproduced
   (§2.5): the view reads the list's freed buffer.

4. **The frame's storage lives in a cell's code.** Each binding is an LLVM
   global defined in the object of the cell that first declared it
   (`src/Codegen.with:6909-6919`; `session_keep_new_definitions`,
   `src/compiler/Backend.with:255-273`). M11's dangling flag addresses
   came from this. Per-cell resource trackers (D292 rule 3) cannot release
   a cell's code while its bindings live in it.

5. **The binding record is keyed by name.** D292 rule 1 says "identified
   by its storage". `session_binding_index` maps a symbol to a record
   (`src/Sema.with:763`, `:11018-11028`). The `$set` and `$earlier`
   records exist because a second storage for one name needs a second
   name. A helper function still learns the session's bindings from the
   parser's list of top-level names (`inject_script_captures`,
   `src/SemaCheck.with:5713-5716`), which D292 rule 1 said would stop.

6. **Each cell's `main` is a version of one function.**
   `session_fn_versions` (`src/Sema.with:10712-10723`) treats cell N+1's
   top-level statements as replacing cell N's. A closure made at the top
   of a cell was attributed to a body that the next cell "superseded"
   (review 4, 1.1). A cell's statements are not a function with versions.

7. **A value with no name.** If a statement's `let` stores its value and a
   temporary's destructor then panics in the same statement, the statement
   did not complete, the binding is discarded
   (`session_settle_stopped_binding`, `src/Sema.with:11199-11207`), and
   the stored value is never destroyed. The frame's locals are excluded
   from the cell's cleanup (`src/MirLower.with:6624-6630`). Reproduced
   (§2.5).

8. **Sema is two things.** It holds the program (types, signatures,
   declarations) and the scratch state of the body being checked
   (`current_fn_sig_idx`, `current_effect_body`, `closure_owner_sig_idx`,
   scopes). A fork copies both, and "which body am I in" is three
   variables that disagree inside a closure (review 4, 1.1 cause 3). §10
   says what this proposal does not do about it.

### 2.5 Claims to run before any edit

Each in a session of its own, under the debug allocator. A claim that does
not reproduce is struck from this document and from the order of work.

| Claim | Source | Run on `00c28e3a2`, 2026-12-26 |
|---|---|---|
| Stub repointed before a panic | review 5, defect 1 | Reproduced: segmentation fault in safe code, by a direct call and through a function value |
| Generic, same header, other inferred return type; the alias variant | review 5, defect 2 | Reproduced, both: the move is accepted and the old body reads freed memory (shows 0, not 46) |
| Inherited default method reads a binding | review 5, defect 3; review 4 probe 13b | Not reproduced: a default method that reads a top-level binding is refused at check ("undefined variable"), in a script too. An impl's own method that reads one is seen, and the move refused |
| False destruction cycle between two unrelated callables | review 5, defect 4 | Reproduced: two closures and one destructor that calls both are refused as a cycle |
| A callable assigned in a later cell to a variable an earlier function calls | §2.4 item 2 | Reproduced: segmentation fault in safe code |
| A trait impl written in a later cell, called through an earlier function taking the trait object | §2.4 item 2 | Reproduced: segmentation fault in safe code |
| A view held across a call that reaches a redefined writer | §2.4 item 3 | Reproduced: the view reads the list's freed buffer (shows 0, not 1) |
| A temporary's destructor panics after the `let` stored | §2.4 item 7 | Reproduced: the stored value's destructor never runs |

Eight reproduce. One does not, and is struck from §6 and §7; what it left
behind is the note under the table of §2.2.

Two claims were added when this document was revised after those runs.
They have not been run, and each is run before the step that would close
it.

| Claim | Source | Run |
|---|---|---|
| A generator is pulled and left suspended in its body; the generator function is redefined with the same shape and without the read; the binding the old body reads is moved; the pulled generator is resumed | §5.4, the frames root. By reading, `session_called_past` returns false for a same-shape redefinition (`src/Sema.with:10793`) and a pulled generator is not a task the runtime reports | Reproduced: the move is accepted and the resumed generator reads freed memory (shows 0, not 46) |
| A cell names a C library and fails to load; a later cell declares one of that library's functions without naming the library | §2.6 gap 4. By reading, the name stays in `natives` and stays defined | Not run |

### 2.6 A reviewer's four gaps

A reviewer accepted §2.3's four corrections and raised four gaps in this
document. Each was checked against the code.

**1. A value made into a trait object: its methods and its destructor.
Agree, with one correction to the premise.**

§3.1 cited Rust's rule and §5 did not take it. As first written, a drop
of a trait object reached "every type a value of it may hold", which says
nothing for a type whose contents are not in its declaration, and the
methods in a vtable were covered only by the coarse rule that a method is
never dead. A rule that holds only because a coarser one stands in front
of it is the kind of hole this document is about.

The correction: the code is not wrong today. Its expansion of a drop of a
trait object walks every impl of the trait
(`push_drop_glue_bodies`, `src/SemaCheck.with:4628-4644`), so the
reviewer's program is ordered correctly on the branch by this reading
(not run). The gap was in this document's table.

Changed: §5.2 gains the use `MAKES_OBJECT`; §5.4 defines what it reaches,
what a call through a trait object and a drop of one reach, and puts the
objects made in the values root. The reviewer asked that a generator not
yet pulled be confirmed as activating the frames root. It was not
covered: its state is a `TY_STRUCT` (`src/SemaDecl.with:1745-1751`) and
the table had the case only under `TY_GENERIC_INST`. §5.2 gains `STARTS`
and §5.4 says when the frames root is active. Looking at it found the
first claim added to §2.5.

**2. `orphans` need not exist. Agree; one statement in the objection is
not right.**

The value a statement stored before it failed is an obligation of that
statement, and D285 says a panic during scope exit "discharges remaining
live ownership obligations". Destroying it in the unwind, in the order a
script would, is the reading of D285; putting it on a list for the next
cell was a second mechanism for a thing the first already does, and it
ran a destructor at a time no rule describes.

What is not right: it would not have leaked at close or reset. Both run a
cell of their own (`check_release`,
`src/compiler/SessionCompiler.with:167`, `:718`) and that cell would have
destroyed the list. The objection about order stands without it.

Changed: §5.5. `orphans` is deleted from `SessionFrame`; a slot a
statement creates is armed on that statement's unwind path until its
temporaries are done; commit step 4 asserts what it used to repair.

**3. One symbol per version is harder than the displacement code
suggests. Agree.**

`displace_session_imports` handles free functions and extern functions,
skips methods (`src/compiler/FrontendCore.with:410-411`), skips every
declaration whose path is the session's own (`:418`), and the resolver
picks by `current_module_path` (`src/Sema.with:4366`), which every cell
shares. Methods, trait impls' methods, clause groups and generic
candidates are not covered. §5.6 as first written named the mechanism as
if it were there.

One point of detail: with a symbol per version, a loop over every
signature is no longer wrong, only wasteful, since no two entries
collide. It does not matter, because body identity (step 3) removes
those loops before this step is reached.

Changed: §5.6 separates the property (asserted) from the mechanism (not
chosen); the step is the last in §7 and begins by choosing; the audit
line that needs the property moves with it. Nothing before it depends on
it: the MIR audit already refuses a cell in which lowering resolved a
symbol to another version than Sema recorded.

**4. `SessionCode.abandon` belongs in the stack. Agree.**

A name left in `natives`, a library left open and a symbol left defined
after a cell that failed to load are a trace, and I9 says there is none.
Leaving it in §10 contradicted the document's own invariant.

Changed: §7 step 2; §10 loses the item. How a symbol is taken back out of
the session's library was not determined when this was first written; it
is settled in the second round below.

**A second round: two more catches from the same reviewer. Agree with
both.**

*A drop of unnamed storage reached nothing.* `DROPS t` sent unnamed
storage to the opaque body, and the opaque body reaches something only
when a callable was handed to foreign code. A generator's state moved
into `Pulled` is handed out to With's own unnamed storage, so the order
of destruction did not see that destroying the `Pulled` runs the
destructors of what the suspended state owns. Whether a binding may be
given up was not affected: a destructor is a method, and methods are in
the names root always. Changed: §5.4, the `DROPS` row and the paragraph
on the order of destruction. The scenario is added to §8.1's matrix:
`let p = g().pull()`, the suspended state owns a value whose destructor
reads a binding declared after `p`.

*How a symbol is taken out of the session's library: it is not, and it
need not be.* The reviewer read LLVM's C interface for ORC
(`.reference/llvm-project/llvm/include/llvm-c/Orc.h:973-980`):
`LLVMOrcJITDylibDefine` takes no resource tracker, and the only removal
is `LLVMOrcJITDylibClear`, of the whole library. Confirmed by reading.
So step 2 does not remove a symbol. It separates two lists that are one
list today. `natives` is what the session has committed, and `abandon`
rolls it back. What is defined in the JIT library is a second list that
only grows, and the libraries that provide those addresses stay open
until reset or close, so no defined address is ever left pointing into a
closed library. Which names a cell must resolve is decided from
`natives`; which names are passed to the define call is decided from
the second list. A later cell that declares the function without naming
the library therefore still fails to resolve it, as in a new session,
and a later cell that does name the library resolves it and defines
nothing twice. Changed: §7 step 2.

**The note on standard types and D213. The premise was right for the
rule as written; the rule is changed, and D213 has a narrower use than
the note gives it.** §5.4 and §9 question 5.

---

## 3. Prior art

Three compilers are the primary influences. Ideas are taken; no code or
text is.

### 3.1 Rust

**What it has.**

- *Identity apart from name.* A definition is a `DefId`, an index
  (`.reference/rust/compiler/rustc_span/src/def_id.rs:225`, `:242`), with
  `LocalDefId` (`:369`) so that "defined here" and "defined elsewhere"
  cannot be confused by type. Names are resolved once
  (`rustc_resolve`); after that the compiler holds identities and uses
  names for messages.
- *A body has an identity of its own.* `BodyId`
  (`rustc_hir/src/hir.rs:2277`). A monomorphic body is an `Instance`, a
  kind plus type arguments (`rustc_middle/src/ty/instance.rs:33`). The
  kind covers things with no source text: drop glue (`:170`), the shim
  that makes a function pointer, the shim in a vtable, a virtual call
  whose target is not known (`:63-130`).
- *Facts about a body are read from MIR.* Borrow checking, optimised MIR
  and shims are queries keyed by identity
  (`rustc_middle/src/queries.rs:624`, `:709`, `:1224`, `:1404`;
  `instance_mir`, `rustc_middle/src/ty/mod.rs:1829`).
- *One reach, forward from roots.* The collector of everything that needs
  code (`rustc_monomorphize/src/collector.rs`, the description at
  `:1-150`) starts from roots (`:1471`) and visits each body's MIR
  (`:681`). Its list of uses is short and closed: a call (`:828`), a
  function named as a value, of which a call is a special case (`:763`,
  `:774`, `:809`), a drop (`:864`), and a cast to a trait object, which
  uses every method in the vtable (`:737`, `:1221`). A body with no MIR
  available is linked to and not entered (`:1060`).
- *Derived facts are functions of recorded inputs.* The dependency graph
  marks a result reusable only if what it read is unchanged
  (`rustc_middle/src/dep_graph/graph.rs:885`).
- *A validator on the IR* (`rustc_mir_transform/src/validate.rs`).

**What is taken.** Typed identities (§5.1). Body kinds that include the
bodies with no declaration (§5.2). The reach rule's shape: roots, a closed
list of use kinds, taking a value is a use and a call is a special case of
it, making a trait object uses every method in its vtable and the
destructor of the type that went in, no body means opaque (§5.4). No
derived answer is kept across cells
(§5.4). An exhaustive visitor over MIR, used here as the auditor (§2.3).

**What does not transfer.** Rust has no redefinition in a running process:
a changed signature recompiles its callers and none is left on an old
body. MIR can be Rust's single place because borrow checking runs there and
nothing earlier needs a callee's effects; With's Sema needs them while it
checks (D184, D39), and Law 3 puts the call target in Sema. So the visitor
audits and does not own. The query engine itself is not adopted; only its
rule.

### 3.2 Zig

**What it has.**

- *The unit of analysis is the unit of identity.* An `AnalUnit` is one
  thing that undergoes semantic analysis, such as one function body
  (`.reference/zig/src/InternPool.zig:420-451`). A `Sema` is created for
  one unit and its `owner` never changes
  (`.reference/zig/src/Sema.zig:51-55`). Every dependency it records is
  keyed by that owner (`Sema.zig:34252`, `InternPool.zig:828`).
- *A declaration is an index; its name is a field.* `Nav`
  (`InternPool.zig:544`). A generic instance has its own (`:535`). A
  source declaration keeps one identity across edits (`TrackedInst`,
  `:133`).
- *References belong to the unit that made them.* The table is keyed by
  the referencing unit so that all of a unit's references can be removed
  together (`.reference/zig/src/Zcu.zig:311-319`, `resetUnit` at
  `:3715`). What is reachable from the roots is recomputed from that
  table, and the cached answer is dropped whenever any analysis happens
  (`:297-300`, `resolveReferences` at `:4197`).
- *A change invalidates exactly its dependents.* A dependency is on a
  declaration's value, its type, or a function's inferred error set,
  separately (`InternPool.zig:746-759`), so a change to a body that leaves
  the type alone does not disturb callers (`Zcu.zig:270-286`, `:3136`,
  `:3305`).
- *An updated function is republished at its old address.* When the
  linker has to move a function, the old place becomes a jump to the new
  one (`.reference/zig/src/link/Elf/ZigObject.zig:1518`, `:1584-1628`;
  `link/MachO/ZigObject.zig:766`, `:819-853`).

**What is taken.** One owner variable for "the body being checked", set
when the check of a body starts, and the key of every fact recorded
(§5.2). Facts stored under the body that produced them (§5.2). Reach
recomputed when asked (§5.4). The split between depending on a function's
type and on its body, which is exactly the stub family: same type, callers
undisturbed; another type, a new thing (§5.3). Publication as one write to
an indirection every old reference already goes through, driven by
identity and performed by the loading layer (§5.3). Session state held
apart from per-body scratch (§5.6).

**What does not transfer.** Zig has no destructors and no ownership, so
"old code reads a binding that was released" does not arise. Zig
re-analyses outdated dependents; a session cannot re-run code that has
run, or re-type values already in the frame, which is why D286 pins a
caller where Zig would recompile it. Zig edits source in place; a session
only appends. Whether Zig's update path is meant to run while frames of
the old function are active was not determined.

### 3.3 Vale

**What it has.**

- *A reference that can tell.* A non-owning reference carries the
  generation it expects; the object carries its own; a dereference
  compares them, and a mismatch stops the program instead of reading
  (`.reference/Vale/Backend/src/region/common/hgm/hgm.h:106`, `:115`,
  `:159`, `:131`; `docs/IRegion.md`; `docs/GenerationalReferences.md`).
- *Static proof removes the check; it is not what makes the read safe*
  (`docs/hgm/HGM Pointers and Borrows.md`).
- *Reasoning by region, not by object.* A region is known untouched for a
  scope, or it is not (`docs/regions/Regions.md:4-50`, `:394`). Foreign
  code is its own region: what crosses is copied or is checked when it
  comes back (`docs/regions/Regions.md:861`, `docs/FearlessFFI.md`).
- *An honest ranking.* Opening a cell and checking on the way back gives
  the error later than at the move, "not quite as good" but sound
  (`docs/regions/Regions.md:958`).

**What is taken.** The second line (§5.5): a binding's presence byte is a
one-bit generation, and a reader that does not own the frame checks it.
One bit is enough because a rebinding of the same type is meant to be seen
by old readers (D286) and a rebinding of another type takes new storage
whose old byte stays clear. The holder rule (§5.4) is by region: the
frame and module globals are enumerated; storage a declaration does not
name, and foreign code, are regions the compiler cannot see into. As in
Vale, the crossing into such a region is the event that is recorded, and
the region is taken to hold what crossed and nothing else. The ranking:
refusal at the move is the rule; the check at the read is what stands
behind it.

**What does not transfer.** Vale's checks are partly at run time and a
failed check ends the program. D286 requires a refusal before publication,
so the static rule remains the rule and the check is never the intended
path. Vale pays a generation on every object; here only frame bindings pay
a byte they already have. Vale's regions are surface syntax; nothing here
adds surface.

### 3.4 Secondary

Julia's world age (`.reference/julia/doc/src/manual/worldage.md`) is the
known answer to "which version does old code call". D286 and D291 have
ruled it for With and this proposal does not reopen it.

---

## 4. The invariants

Every later section traces to these.

| # | A session keeps this true | Rests on |
|---|---|---|
| I1 | Every unit of code the session can run has one identity, and each fact about it is recorded under that identity by the stage that decided it. | Law 3; D292 rule 4 |
| I2 | A spelling is resolved to a declaration or a storage once, by the checker, and every later stage is handed the identity and never the spelling. | Laws 3 and 4; D292 rule 1 |
| I3 | Whether old code can still run is one computed answer: what the roots reach through recorded uses, where a use of a replaceable function means its family's current body. | Law 3; D286 (versioned calls), D287, D291 rule 7 |
| I4 | A root or a holder is assumed to reach code unless the compiler has enumerated everything it holds, or has recorded everything that was put into it. | Law 4; D287 ("treated as blockers ... not as permitted") |
| I5 | No code that can run uses a binding's storage while it has no value, and no storage is given up while code that can run uses it. | Law 5; D286 (persistent locals); D184 |
| I6 | After a cell, the frame is the frame before it with the effects of the statements that completed, in order, and nothing else; a storage with no value is known to have none. | Laws 7 and 14; D292 rule 2 |
| I7 | Whether two versions of a function share callers is decided once, and that one decision moves the stubs and retires the old body. | Law 3; D286; D6 (`FnAbi`) |
| I8 | A wrong answer from any analysis above stops a cell or a read loudly; it never reads memory. | Laws 4, 7 and 10 |
| I9 | A cell that is refused, or fails before its first statement, leaves nothing. | Law 7; D292 rule 3 |

---

## 5. The data model

### 5.1 Identities

Modelled on `DefId` and `BodyId` (Rust) and `Nav.Index` and `AnalUnit`
(Zig). They join `src/compiler/foundation/Ids.with`.

```with
type BodyId = distinct i32
impl Copy for BodyId
type SlotId = distinct i32
impl Copy for SlotId
type FamilyId = distinct i32
impl Copy for FamilyId
type CellId = distinct i32
impl Copy for CellId
```

- `BodyId(0)` is the opaque body (§5.4). No other body is ever zero.
- A `SlotId` is one storage in the frame. It is not a declaration node
  and not a name.
- A `CellId` is one submission, counted from 1. Cell 0 is the opening
  program and every library.

`MirBody` gains `body: BodyId`. Codegen reads the signature and the family
from the body record. `find_sema_sig_for_mir_body_sym`
(`src/Codegen.with:5483`) and the scan in `declare_generator_functions`
(`:5468`) are deleted.

### 5.2 Bodies and their facts

A **body** is one unit of code Sema checks as a whole. Kinds are modelled
on Rust's `InstanceKind`.

```with
enum BodyKind: i32:
    OPAQUE = 0
    FUNCTION = 1
    INSTANCE = 2
    INHERITED = 3
    DISPATCH = 4
    CLOSURE = 5
    CELL = 6
    INITIALIZER = 7

type BodyRecord {
    kind: BodyKind,
    cell: CellId,
    decl: NodeId,
    parent: BodyId,
    family: FamilyId,
    sig: i32,
    may_suspend: bool,
    first_use: i32,
    use_count: i32,
}
```

| Kind | What it is | Has a family |
|---|---|---|
| `OPAQUE` | Code with no checked body: C, a bundle's function known by its interface | no |
| `FUNCTION` | A declared function or method, or one clause of a clause group | yes, unless it is a clause or a library function |
| `INSTANCE` | A generic function or method at one set of type arguments | yes, when a cell wrote the template |
| `INHERITED` | A trait's default method as one impl has it | yes |
| `DISPATCH` | The function that selects a clause | yes; it is what callers of a clause group call |
| `CLOSURE` | A closure, an `async` block, the body of a comprehension | no |
| `CELL` | One cell's top-level statements | no |
| `INITIALIZER` | A module global's initialiser | no |

A cell's statements are a `CELL` body. It has no versions and nothing
supersedes it (§2.4 item 6).

Bodies that only lowering creates (a callable adapter, a generator's loop
body, a state machine's parts) are not Sema bodies. Each `MirBody` for one
carries the `BodyId` of the Sema body whose text it was lowered from, and
the audit holds it to that body's facts.

`parent` is the enclosing body of a closure, and zero otherwise. It is
for messages. Reach does not use it: a closure is reached because some
body takes its value.

A body's **uses** are its facts, modelled on the collector's closed list
(Rust) and stored under the body that made them (Zig's reference table).

```with
enum UseKind: i32:
    CALLS_FAMILY = 1
    CALLS_BODY = 2
    CALLS_PARAM = 3
    CALLS_VALUE = 4
    CALLS_DYN = 5
    DROPS = 6
    TAKES_FAMILY = 7
    TAKES_BODY = 8
    MAKES_OBJECT = 9
    STARTS = 10
    HANDS_OUT = 11
    READS = 12
    WRITES = 13
    READS_GLOBAL = 14
    WRITES_GLOBAL = 15

type BodyUse {
    kind: UseKind,
    a: i32,
    b: i32,
    node: NodeId,
}

type BodyGraph {
    bodies: List[BodyRecord],
    uses: List[BodyUse],
    taken_families: List[FamilyId],
    taken_bodies: List[BodyId],
    owned_by_callables: List[TypeId],
    objects_made: List[(i32, i32)],
    generators_made: List[FamilyId],
    handed_out: List[i32],
    handed_to_foreign: bool,
}
```

| Use | `a`, `b` | Meaning |
|---|---|---|
| `CALLS_FAMILY` | family | A call to a replaceable function |
| `CALLS_BODY` | body | A call to a body that cannot be replaced: a library function, a clause from its dispatcher |
| `CALLS_PARAM` | parameter index | A call through a callable parameter of this body |
| `CALLS_VALUE` | function type | A call through any other value |
| `CALLS_DYN` | trait, method | A call through a trait object |
| `DROPS` | type | A value of this type is destroyed here: scope end, reassignment, a temporary, a return |
| `TAKES_FAMILY`, `TAKES_BODY` | family or body, type owned | Its address becomes a value: a function named as a value, a closure made, a method bound to its receiver, an argument bound to a callable parameter |
| `MAKES_OBJECT` | type, trait | A value of the type becomes a trait object of the trait |
| `STARTS` | family | A computation that can stop partway and go on later is made: an `async` function is called, a generator is made |
| `HANDS_OUT` | type, where | A value whose type names code (§5.4) leaves the storage that declarations name: it is passed to the opaque body, stored through a raw pointer, or a pointer to it is cast to a pointer whose pointee is not named |
| `READS`, `WRITES` | slot | A session binding's storage |
| `READS_GLOBAL`, `WRITES_GLOBAL` | symbol | A module global (D39, unchanged) |

A callable value may own values: a closure that captured by move, a
method bound to a receiver it owns. A `TAKES_*` use carries in `b` the
type of what the value it makes owns, or nothing. Destroying the callable
destroys what it owns. In Rust this is the drop glue of the closure's own
type. `owned_by_callables` in the graph is the list of those types.

**Who writes.** Sema, and only while checking the body. One variable,
`current_body: BodyId`, is set when the check of a body begins and is the
key of every use recorded (Zig's `Sema.owner`). It replaces
`global_effect_body()`, `current_effect_body`, and `closure_owner_sig_idx`
as a way to find the reader (`src/SemaCheck.with:3662`, `:12659-12668`).

Most recorders exist. For those rows this is a re-keying, not a new
analysis.

| Use | Today |
|---|---|
| calls | `note_call_global_effects` (`src/SemaCheck.with:4696`), rows of `global_calls` |
| through a parameter, bound arguments | `callable_param_body` (`:4504`), `global_call_bindings` |
| through a value | `callable_type_body` (`:4653`) |
| through a trait object | `:37983` |
| drops | `note_drop_global_effects` (`:4766`), `note_scope_exit_drops` (`:4788`) |
| values taken | `note_callable_value` (`:4659`), `script_fn_value_uses` |
| reads and writes of bindings | `note_binding_read` (`:12646`), `script_capture_writes` (`:3657`) |
| a trait object made | New. Recorded where Sema accepts the coercion (`ref_to_dyn_coercion_trait_obj`, `src/Sema.with:11590`, and the owned forms). Today a dynamic call is expanded to every impl instead |
| a generator made | New as a use. Sema already knows the call (`generator_fn_state_types`, `src/SemaDecl.with:1749`) and the pull (`src/SemaCheck.with:39582`) |
| a value handed out | New. A call whose callee has no body, a store through a raw pointer, a pointer cast |
| what a callable owns | New on the use. Today every session destructor is assumed (`src/Sema.with:10887-10894`) |

The four new recorders are where the MIR audit earns its place: each is a
construct MIR names (a vtable made, a store through a pointer, a cast, a
closure's captured operands), so a site Sema misses refuses the cell.

The existing flat tables may stay as the storage in the first pass, with
`BodyId` as their key and one reader, `uses_of(body)`. The offset bands
(`-2 - node`, `GLOBAL_INIT_BODY`, `GLOBAL_PARAM_BODY`,
`GLOBAL_DISPATCH_BODY`) go: an initialiser and a closure are bodies, and a
dispatcher is a kind of use, expanded when asked and never stored.

`taken_families`, `taken_bodies`, `owned_by_callables`, `objects_made`,
`generators_made` and `handed_out` are the union of every `TAKES_*`,
`MAKES_OBJECT`, `STARTS` of a generator and `HANDS_OUT` ever recorded; `handed_to_foreign` is set
by a `HANDS_OUT` into the opaque body. They only grow, so keeping them is
not keeping a derived answer. A `MAKES_OBJECT` also adds each method of
the type's impl of the trait to `taken_families`: a vtable is a set of
function values.

**Who reads.** One function, `reach` (§5.4). Nothing else walks the uses.

**The graph is on Sema, not in the session's struct.** A script is checked
by the same code and is a session of one cell.

### 5.3 Versions and stub families

A **version** is a body with a family. A **stub family** is the set of
versions that share one stub: the versions of one function that have the
same call shape. Modelled on Zig's split between a function's type and its
body, and on Zig's republication at the old address.

```with
type Family {
    identity: i32,
    shape: i32,
    members: List[BodyId],
    replaced_by: FamilyId,
}
```

- `identity` is what a later declaration of the same thing names: the
  function's symbol; a type's identity and a method's name; a template's
  symbol with the type arguments.
- `shape` is an interned key made from the version's settled signature:
  its calling flags, its required-argument count, its export tag, each
  parameter's resolved type and mode, and its resolved return type. This
  is `session_sig_shape` (`src/Sema.with:10700-10710`) applied to the
  concrete signature and nothing else. A template has no shape and no
  family; its instances do.
- The last of `members` is the family's **current body**. Every earlier
  member is dead code unless a frame is inside it (§5.4, the frames
  root).
- `replaced_by` is zero while this is the newest family of its identity.
  A declaration with another shape starts a new family and sets it. The
  old family is then **pinned**: its current body never changes again.

Sema decides, when it settles a new version, which family it joins. That
is the only place "same ABI" is decided (I7). It replaces
`session_fn_abis`, `session_decl_abis`, `session_instance_family`,
`session_instance_abi`, `session_pinned_templates`, `session_cell_retyped`
and the header comparison (`session_decl_header`,
`session_header_without_presentation`). A redefined generic is
instantiated again at each earlier instance's arguments, as now
(`session_follow_generics`); the new instance joins the old instance's
family if its shape is equal, and starts a new family if not. "Pinned" is
no longer a flag set by one path and read by another.

The cell's plan lists `(family, new body, stub symbol)`. The loading layer
holds, per `FamilyId`, the addresses of its stub slots and executes the
list: it writes the new body's address into every slot of the family.
`SessionCode.follow` no longer compares names or shapes.

Codegen asserts what Sema decided: when a body joins a family,
`compute_fn_abi` of the new member equals that of the first, or the cell
is refused with a `BUG:`. `FnAbi` remains the one source of call ABI (D6).

### 5.4 Reach

One function. Forward from a set of roots, modelled on Rust's collector.
It is computed when asked, from the uses and from Sema's tables as they
are at that moment, and its answer is not kept past the cell (Zig's cache
that any analysis clears; this is what makes §2.4 item 2 impossible).

```with
fn reach(sema: &Sema, roots: &List[BodyId]) -> List[BodyId]
```

| From a reached body, this use | reaches |
|---|---|
| `CALLS_FAMILY f`, `TAKES_FAMILY f` | the current body of `f` |
| `CALLS_BODY b`, `TAKES_BODY b` | `b` |
| `CALLS_PARAM i` | every body ever bound to that parameter at a call of this body; if this body's own value was ever taken, also everything `CALLS_VALUE` reaches |
| `CALLS_VALUE t` | the current body of every family in `taken_families` and every body in `taken_bodies` |
| `MAKES_OBJECT (T, trait)` | the current body of every method of `T`'s impl of the trait, inherited ones included, and what `DROPS T` reaches |
| `CALLS_DYN (trait, method)` | that method's current body for every `(T, trait)` in `objects_made`; if a library declares the trait, also the opaque body |
| `DROPS t` | the destructor of every type `t`'s declaration names, as they exist now; for a trait object in it, what `DROPS T` reaches for every `(T, trait)` in `objects_made`, and the opaque body if a library declares the trait; for a function type in it, what `DROPS` reaches for every type in `owned_by_callables`; for unnamed storage in it, what `DROPS u` reaches for every type `u` in `handed_out`, and the opaque body |
| `STARTS f` | the current body of `f` |
| a call to the opaque body | if `handed_to_foreign` is set, what `CALLS_VALUE` reaches |
| `HANDS_OUT` | nothing by itself; it feeds the unnamed-storage root below |

Taking a value reaches the thing taken, and a call is a special case of
it. That one sentence is why a caller that takes a function's value and
calls it (review 3, finding 1) needs no case. Making a trait object is
taking the values in its vtable, and the destructor of the type that went
in is the one thing in a vtable every trait has (Rust's collector,
§3.1). A call through a trait object and a drop of one reach the objects
that were made, not every impl that exists; an object opaque code made is
the opaque body's. A trait object made from another trait object counts
as made from every type made into the first.

`CALLS_VALUE`, `CALLS_DYN` and the opaque body may later be narrowed by
type. Narrowing can only remove a refusal, so it is not needed for
soundness and is not in the first pass.

**The rule for a type that may hold code.** In one sentence that names no
syntax:

> A type may hold code unless every part of every value of it is named by
> the type's own declaration, and no part is code, a trait object, a
> computation that is not finished, or storage whose contents the
> declaration does not name.

The sentence has two reasons in it, and they do not have the same
consequence, so the match answers two questions. It has no default arm: a
new `TypeKind` does not compile until both are answered for it.

| Kind | Names code | Has unnamed storage |
|---|---|---|
| `TY_INT`, `TY_FLOAT`, `TY_BOOL`, `TY_VOID`, `TY_STR`, `TY_NEVER`, `TY_CONST_INT`, `TY_VECTOR`, `TY_MASK` | no | no |
| `TY_FN`, `TY_EXTERN_FN`, `TY_GENERIC_FN`, `TY_TRAIT_OBJ` | yes | no |
| `TY_VA_LIST`, `TY_JMP_BUF` | no | yes |
| `TY_ERR` | yes | yes |
| `TY_TUPLE`, `TY_ARRAY`, `TY_SLICE`, `TY_RANGE` | if an element does | if an element has |
| `TY_REF` | if the referent does | if the referent has |
| `TY_PTR` | if the pointee does | if the pointee has; yes if the pointee is a byte, `void`, or an opaque or foreign type |
| `TY_STRUCT`, `TY_ENUM` | if a field or payload does; yes if Sema made it as a generator's state (`generator_state_yield_types`, `src/SemaDecl.with:1751`) | if a field or payload has; yes if the declaration is opaque or foreign |
| `TY_GENERIC_INST` | if a type argument or a field after substitution does; yes if Sema knows it as a task (`type_holds_task`) | if a type argument or a field after substitution has |
| `TY_ALIAS` | resolved first | resolved first |

A type being walked is not walked again; a recursive type names code only
if some part of it does. Mutability is not consulted anywhere: a channel
bound with `let` is filled through a shared reference. A generator's
state and a task are named as code because each is a computation that is
not finished: something that will run a body later.

**What unnamed storage holds.** Only what was put there, and every putting
is a `HANDS_OUT`. Code gets into storage no declaration names in three
ways: With code passes it to a body with no record; With code stores it
through a raw pointer; With code casts a pointer to it into a pointer
whose pointee is not named. Each is a construct Sema checks and MIR
names. So a type with unnamed storage is not assumed to hold every
function value the session ever took. It is assumed to hold what was
handed out, and if nothing was, it holds no code. A file, a regular
expression, a map and a database handle bound in the frame block nothing
unless the session has, somewhere, put a callable or an unfinished
computation into storage of that kind. This is Vale's treatment of what
crosses into a region it cannot see.

`Pulled[T]` needs no name. Its declaration is one erased pointer
(`lib/std/task.with:335`). `gen_pull` moves a generator's state into it
(`:356-371`), which is a `HANDS_OUT` of a type that names code.

Two narrowings come from declared facts and never from a name (D51).

- *The runtime.* The runtime's functions are classified in one table that
  Sema and the audit both read: it stores its argument in a container
  whose type arguments name it (a list's push); it keeps a computation (a
  task started); or neither. A runtime function not in the table is the
  opaque body. How many functions the table needs was not determined.
- *A C library with a contract.* Passing a callable to a function whose
  contract proves it does not keep that parameter (the contract's
  retention facts, proved from source under D198) is a call that reaches
  the argument and not a `HANDS_OUT`. A function whose contract carries a
  callback clause for the parameter, the setters D213 finds, is a
  `HANDS_OUT` to foreign code. So is a function with no fact either way.

§7 step 6 prints both answers for every type in `lib/std`, and every
`HANDS_OUT` site in it, so the list can be read.

**The roots.** The question "what can still run after this cell" uses all
four.

| Root | Active when | Members | Why |
|---|---|---|---|
| Names | always | The current body of every family whose `replaced_by` is zero | A later cell can name it |
| Values | a *root place*'s type names code | `taken_families`, `taken_bodies` | A later cell can call what a binding or a global holds |
| Unnamed storage | `handed_out` is not empty, and either a root place's type has unnamed storage or `handed_to_foreign` is set | `taken_families`, `taken_bodies` | What was handed out may still be where it was put; foreign code may call it at any time |
| Frames | the runtime reports a live task (`session_tasks_pending`); or `generators_made` is not empty and either a root place's type names a computation or the unnamed-storage root is active with a computation among `handed_out` | every body the session has published, dead members of families included | D286: a frame finishes the version it entered |

A **root place** is a storage that outlives a cell: a session binding
that has a value, and every global of every loaded module, private ones
included.

A generator that has been made and not yet pulled activates the frames
root while a root place holds its state. Nothing has entered a body yet,
but which version it will enter was fixed when it was made, and a later
redefinition with the same shape would otherwise count that version dead.
A pulled generator activates it through the unnamed-storage root. The
first claim added to §2.5 is the program this is for.

Methods are in the names root always, as now: a value of a type a later
cell redeclared may still be in the frame, and its methods are called
through it. With `MAKES_OBJECT` recorded, that coarse rule is no longer
what keeps a vtable's methods alive; it could be made finer later without
opening a hole behind it.

**Bodies the session did not compile.**

- A library function with source (the standard library, the prelude, a
  package) is checked by the same Sema the first time something reaches
  it, and gets a body and uses like any other. It has no family. It
  cannot name a session binding.
- A bundle's function known only by its interface, and a C function, are
  the opaque body. Retention is never inferred from a name (D51).
- The runtime is classified by the table above.
- If `reach` meets a use whose target has no record, it treats the target
  as the opaque body, and the audit reports it.

**The questions, and what they replace.** All call `reach`.

| Question | Asked when | Refuses when | Replaces |
|---|---|---|---|
| May this storage be given up (moved, or rebound to another type or to a view)? | checking a cell, over the state the cell proposes | a body reached from the four roots reads or writes it | `session_capture_blocker`, `session_still_called`, `session_called_past` |
| May this binding become immutable? | the same | a body reached from the four roots writes it | `session_capture_blocker(.., writers_only)` |
| Does each statement find its bindings set? | the same | a body reached from statement *i*'s uses reads a storage that has no value at statement *i* | `check_script_capture_order`, in scripts too |
| Does a call write under a live view? | the same | a body reached from the call writes the viewed place | the reach inside `check_calls_against_live_global_views` |
| In what order are bindings destroyed? | the same, and at close | no order exists in which each binding is destroyed before every binding its destructor's reach reads | `session_plan_release`, `session_drop_bodies`, `session_reached_from`, `session_current_bodies` |
| Which callers were left on an earlier version? | after a family is replaced | (reports, does not refuse) reached bodies with a `CALLS_FAMILY` of the pinned family | `session_stale_callers`, `session_edges` |

For the destruction order, a binding's destructor reaches what `DROPS` of
its type reaches. The union of every session destructor onto every holder
(`src/Sema.with:10887-10894`) is gone, and with it the false cycles. What
that union stood for is kept, exactly: a callable may own values, and
destroying it destroys them. That is `owned_by_callables`, the types
callables in this session do own, where the union assumed every
destructor a cell ever wrote.

Unnamed storage owns values the same way, and the same pattern covers
it. Destroying a `Pulled` destroys the generator state behind its erased
pointer, and that state may own a value whose destructor reads a binding.
Nothing foreign is involved, so the opaque body alone reaches nothing. So
a drop of unnamed storage reaches the drop of every type ever handed out,
as a drop of a function type reaches the drop of every type a callable
owns (§2.6, a second round).

### 5.5 The frame and the commit

```with
type Slot {
    tid: TypeId,
    cell: CellId,
    node: NodeId,
    has_value: bool,
    reserved: bool,
    emptied_at: NodeId,
}

type FrameName {
    name: Symbol,
    slot: SlotId,
    mutable: bool,
    declared: NodeId,
    generation: i32,
}

type SessionFrame {
    slots: List[Slot],
    names: List[FrameName],
    by_name: HashMap[i32, i32, Minted],
}

enum FrameOpKind: i32:
    DEFINE = 1
    REBIND_SAME = 2
    REBIND_NEW = 3
    REBIND_VIEW = 4
    MOVE = 5
    REVIVE = 6
    RELEASE = 7

type FrameOp {
    kind: FrameOpKind,
    statement: i32,
    name: Symbol,
    slot: SlotId,
    earlier: SlotId,
    mutable: bool,
    node: NodeId,
}

type CellPlan {
    cell: CellId,
    statements: i32,
    ops: List[FrameOp],
    slot_of_node: HashMap[i32, i32, Minted],
    published: List[(FamilyId, BodyId)],
    release_order: List[SlotId],
}
```

None of the three references has a frame that outlives the code that
filled it, so the ops and the fold are not modelled on any of them. Two
parts are: a slot's presence byte read by non-owners is Vale's
generational reference (the second line, below), and discarding
everything a failed unit recorded before it is tried again is Zig's
`resetUnit`, which here is the fork that is dropped (I9).

A **slot** is one storage: a type, the bytes, and the presence byte. A
**name** maps to a slot, with the mutability and the declaring node of its
latest binding. D292 rule 1's record, "identified by its storage", is the
slot; the name is the other half that the rule left with it.

| Op | Effect on the frame |
|---|---|
| `DEFINE` | The name maps to a new slot |
| `REBIND_SAME` | Same type: the name keeps its slot; mutability, declaring node and generation change |
| `REBIND_NEW` | Another type: the name maps to a new slot; `earlier` is given up |
| `REBIND_VIEW` | The name is a view for the rest of the cell and unbound after it; `earlier` is given up at the cell's end |
| `MOVE` | The slot is recorded as having no value |
| `REVIVE` | The slot is recorded as having a value again |
| `RELEASE` | The slot is given up (close and reset) |

`MOVE` and `REVIVE` are what the move checker concluded for a statement
as a whole. A move in one branch of a top-level `if` is a `MOVE`: a script
run of the same text refuses a later use, and the notebook must agree
(D286, one-way guarantee).

**Who writes.** Sema emits ops as it checks the cell's statements, on a
working copy of the frame. It records, for each binding node and each
identifier that names a session binding, the `SlotId` it resolved to
(`slot_of_node`).

**Who reads.** MIR lowers every access to a session binding from
`slot_of_node`. It never looks a binding up by name. `ensure_global_local`
loses its session tail (`src/MirLower.with:3982-3993`);
`session_binding_slots`, `session_rebound_from`, `session_storage_writers`
and the `$earlier` symbols are deleted. Codegen names a slot's global
from its `SlotId`. A helper function's scope gets the session's bindings
from the frame, not from the parser's list.

**The cursor.** The generated code calls the host at the start of each
top-level statement with the statement's number, as now
(`session_note_statement`, `src/MirLower.with:3890`; stored in the host at
`src/compiler/SessionUnwind.with:1076-1082`). It is in the host's memory,
not the cell's, so an unwind, an interrupt and an unloaded cell all leave
it as it was. Completed is the number reached, less one if the cell
stopped by a panic or an interrupt.

**The presence byte.** Written by the generated code at each point a slot
gains or loses its value. It is the slot's drop flag. It is read at
commit, at close, and by the check below.

**A slot a statement creates belongs to the statement until the statement
is done.** A `DEFINE` or a `REBIND_NEW` stores into a new slot, and then
the statement's temporaries are destroyed
(`finish_stmt_temp_frame`, `src/MirLower.with:1324`) and, for a
`REBIND_NEW`, the earlier slot's value is destroyed
(`src/MirLower.with:6551`). Between the store
and the end of that, the new slot's value is an obligation of the
statement, not yet of the frame. MIR keeps the slot armed on the
statement's unwind path for that stretch: if a temporary's destructor
panics, D285's unwind destroys the slot's value and clears its byte, in
the order a script run destroys them. When the temporaries are done the
slot is disarmed, and the frame owns it from there. The next thing the
generated code does is the next statement's call to the host, or the
cell's end, which is what makes the statement completed. So a slot whose
defining statement did not complete has no value, by construction, and
there is no list of values waiting for a later cell to destroy them
(§2.4 item 7).

A slot that already had a name is not armed. `REBIND_SAME` and an
assignment store into storage the frame already owns; if the statement
then fails, the value stays, the byte says so, and the name's mutability
and declaring node are those of the last statement that completed.

**Commit.**

1. `frame = fold(frame before the cell, ops whose statement completed)`.
2. For every slot: if its byte is clear, it has no value, whatever step 1
   says. (A statement that did not complete gave the value away.)
3. If step 1 says a slot has no value and its byte is set, it stays
   without a value for the checker, and the frame still owns the value
   and releases it by its drop flag when the slot is given up. (A move in
   a branch not taken.)
4. A slot the cell created whose defining op was not applied has a clear
   byte; that is asserted. If a published body reads it, it is
   `reserved`: it stays, without a value, and a later binding of that
   name and type takes it. Otherwise it is forgotten.
5. Everything else of the checked state (declarations, uses, families) is
   adopted as checked.

When every statement completed, step 1's result must equal the working
copy the checker ended with. That equality is asserted on every cell. It
is the proof that no effect was applied without being recorded.

**Publication.** The stubs in `published` are written after the cell's
object is loaded and before its first statement, as now. They are undone
only when the cell leaves nothing (I9).

**The state after a cell, by where it stopped.**

| The cell | Declarations | Names | Values |
|---|---|---|---|
| is refused by the checker | none | unchanged | unchanged |
| fails in lowering, code generation, linking or loading | none | unchanged | unchanged |
| stops while an imported module initialises | none; the import did not happen | unchanged | unchanged |
| stops inside statement *j* | all stand; stubs stay moved | effects of statements before *j* | per presence byte; a value moved out by statement *j* before it stopped is gone |
| returns at statement *j* | all stand | effects of statements up to *j* | per presence byte |
| stops while its result is shown | all stand | all effects | per presence byte |
| stops in its end-of-cell cleanup | all stand | all effects | per presence byte; D285 discharges what remains |
| completes | all stand | all effects | as checked |

A function the cell declared always stands once the first statement has
begun. If it reads a binding whose statement never completed, that slot is
reserved and empty, and the "bindings set" question refuses every later
cell that reaches the function until the name is bound.

**The second line (I8).** Modelled on Vale's generational reference. A
body that is not the running cell's `CELL` body checks a slot's presence
byte at each access. Clear means a panic that names the binding and the
body. The static questions above remain what the user meets; this is
what a hole in them becomes. It does not cover a view taken before a
suspension and used after it, and it does not cover a write to a binding
that became immutable; those stay with the static rule. Whether it ships
always on is §9 question 2. In tests it is always on and a trip is a
failure.

### 5.6 Session state on the compiler

```with
type SessionState {
    cell: CellId,
    frame: SessionFrame,
    families: List[Family],
    family_of: HashMap[i64, i32],
    plan: CellPlan,
    loads: SessionLoads,
    check: CellCheck,
}
```

- `frame`, `families`: what persists.
- `plan`: what checking this cell produced for MIR, the loader and
  commit. Empty at the start of each cell.
- `check`: scratch for checking this cell (the result marker, the refusal
  count, the task flag). Built new by `session_begin_cell`.
- `loads`: imported paths, C import keys, link libraries, unread
  interface sections.

`sema_fork` copies `session: s.session.carried()`, and `carried` is the
one place that says what a fork keeps. Modelled on Zig, where what
persists is in the pool and the compilation unit and what is scratch dies
with the `Sema` that used it.

**Is that sufficient? No.** It organises the session's own facts. It does
nothing about the rest of the compiler assuming one symbol is one
declaration. The principled close is not to find every site that assumes
it. It is first to make such a site unable to do harm, and then to make
the assumption true again and assert it.

What safety needs comes first and does not wait for that.

1. **No stage after Sema resolves.** MIR and Codegen receive `BodyId`,
   `FamilyId` and `SlotId` (§5.1, §5.3, §5.5).
2. **An audit after every cell** (always on; each line is a `BUG:` that
   refuses the cell):
   - every `MirBody` has a `BodyId` and every lowered use is in that
     body's facts (§2.3). This is also what catches a lookup by symbol
     that found another version than the one Sema resolved: the use MIR
     then names is not one Sema recorded for the body;
   - every member of a family has the first member's `FnAbi`;
   - every slot a body reads exists;
   - the replay equality of §5.5;
   - a slot whose defining statement did not complete has a clear byte.
3. **A census.** A lane counts, in `MirLower.with` and `Codegen*.with`,
   lookups of a signature by symbol and comparisons of a symbol's text.
   The bar is today's count (31 and 11) and may only fall, as the
   ceremony census works.

With those three in place, a site that still assumes one symbol is one
declaration cannot produce wrong code silently: either it agrees with
Sema or the cell is refused. What remains is that such sites exist at
all, and that Sema carries code to hide an old version from them
(`session_retire_plain`, `session_retire_generic`, `session_forget_sig`,
`src/Sema.with:10273-10312`; the reset in `register_fn_clause_decl`,
`:10466`; `superseded_decls`).

4. **One symbol, one declaration, as a property.** Every version of a
   declaration a cell writes has a symbol no other version has. Then the
   name-keyed tables hold one entry for each, the hiding code is deleted,
   and the audit gains a line: no two signatures share a symbol. "Is
   this the newest" is `family.replaced_by == 0`. Types already have an
   identity apart from their name (`TypeId`,
   `type_identity_symbol_for_tid`) and are not changed.

   **The mechanism is not chosen here.** The compiler renames a function
   that collides with another module's (`frontend_displace_fn_decl`,
   `src/compiler/FrontendCore.with:2173`; `record_displaced_fn`,
   `src/Sema.with:4329`; `resolve_displaced_fn_ident`, `:4352`), and the
   first form of this document named that as the way. It is a precedent
   and not a mechanism for this. It covers free functions and extern
   functions only: methods are skipped
   (`src/compiler/FrontendCore.with:411`), and a trait impl's methods,
   the clauses of a clause group and the candidates of a generic are not
   handled. It tells declarations apart by the path of their file
   (`:418`; `src/Sema.with:4366`), and every cell has the session's one
   path. Two ways are open:

   - give a version its own symbol where Sema computes a declaration's
     semantic symbol (`fn_decl_semantic_symbol`,
     `src/SemaDecl.with:2454`, which already serves clause bodies and
     extension methods), with a resolver keyed by cell;
   - leave symbols shared, drive the census of item 3 to nothing, and
     delete the hiding code when no reader is left that needs it.

   The choice is made when steps 1 to 9 of §7 and the audit are in
   place, from what the census and the audit's report then show. The
   step is last in §7 for that reason.
5. **One resolver, whichever way.** A spelling in a cell's text resolves
   to the newest version declared in a cell no later than a viewpoint
   cell. The viewpoint is the cell being checked. For a body checked
   later than its text was written (a generic instantiated in a later
   cell, a default method an impl inherits in a later cell), which
   viewpoint to use is a question of meaning, not safety, and is §9
   question 3.

### 5.7 What is deleted

| Deleted | Because of |
|---|---|
| `SessionEdge`, `session_edges`, `session_note_uses`, `session_fn_versions`, `session_fn_version`, `session_body_owner`, `Zcu.session_fn_uses` | §5.2: Sema's uses are the graph. `mir_body_fn_uses` becomes the auditor and grows an exhaustive match |
| `session_called_past`, `session_still_called`, `session_same_function`, the declaration scans in `session_capture_blocker`, `session_current_bodies`, `session_drop_bodies`, `session_reached_from`, `session_stale_callers` | §5.4: one `reach` |
| `global_dispatchers_expanded` and the stored expansion | §5.4: dispatch is expanded when asked |
| `type_may_call`, `type_may_call_unvisited`, `type_holds_callable` and their `through_trait_objects` flag | §5.4: one rule |
| `session_fn_abis`, `session_decl_abis`, `session_pinned_templates`, `session_cell_retyped`, `session_instance_family`, `session_instance_abi`, `session_fn_abi`, `session_decl_header`, `session_header_without_presentation`, `session_header_word_byte`, `session_pin_instance`, `SessionFnFamily` and the comparisons in `SessionCode.follow` | §5.3 |
| `SessionBinding`, `session_bindings`, `session_binding_index`, `slot_order`, the `$set` and `$earlier` symbols, `session_note_flag`, `session_flag_of`, `session_rebinds`, `session_binding_slots`, `session_storage_writers`, `session_set_rebound_from`, `session_rebound_from`, `session_retire`, `session_frame_stale`, `session_cell_moves`, `session_cell_revives`, `session_revived`, `session_move_sites` as state | §5.5: slots, names, ops |
| `session_settle_cell`'s binding half, `session_settle_rebind`, `session_settle_moves`, `session_settle_run`, `session_settle_stopped_binding`, `session_restore_binding`, `session_statement_ordinal`, `SessionCompiler.commit_ran`'s `reached - 1` argument | §5.5: emit, then fold |
| `session_retire_plain`, `session_retire_generic`, `session_forget_sig`, the clause-group reset, `superseded_decls` as a table passes read | §5.6 item 4, in the last step and by the mechanism chosen then |
| The union of every session destructor onto every callable holder (`src/Sema.with:10887-10894`) | §5.4: `owned_by_callables` |
| `find_sema_sig_for_mir_body_sym`, the name scans in `declare_generator_functions` and `declare_mir_only_functions`, `Sema.session_emitted` and `Zcu.session_bodies` keyed by text | §5.1 |
| `session_prior_end`, `session_storage_sites`, `session_take_sites`, `session_place_takes`, `session_lexical_bindings`, `session_capture_moves`, `session_pattern_site`, `session_pattern_bindings`, `bind_session_places`, `session_place_bindings`, and their readers | Dead (§2.1) |

---

## 6. How each known defect becomes impossible

"By construction" means the fault needs a thing the model does not have.

The rows found by review 5 and by §2.4 were run on `00c28e3a2` (§2.5)
and reproduce, except where a row says otherwise. Review 5's defect 3, a
default method that reads a binding, did not reproduce and has no row:
the program is refused before any of this is reached (§2.2).

| Defect | Found by | Ruled out by | How |
|---|---|---|---|
| A caller that takes a function's value is dropped from the callers | R3 1 (M1) | I3 | Reach is forward. `TAKES_FAMILY` reaches the family. There is no list of callers to be left off |
| A closure, adapter, `async` block or comprehension has no "from" | R3 2 (M2), R4 1.1 | I1 | A closure is a body with an id. A lowering artefact carries its source body's id. The audit refuses a `MirBody` with none |
| A closure made at the top of a cell; a closure returned by a function later redefined | R4 1.1 (O1) | I1, I3 | A cell's statements are a `CELL` body with no versions. A closure is in `taken_bodies` when made; it is reached from the values root whoever made it |
| A closure that captures a local reads a binding under the wrong body | R4 1.1, 1.4 (O1, O4) | I1, I2 | The read is the closure's own `READS`, keyed by `current_body`. MIR gets the `SlotId` |
| A clause group replaced; replaced by another group | R3 3, R4 2.4 (M2, O10) | I1, I7 | The dispatcher is a body and holds the family. Clauses are `CALLS_BODY` from it. Codegen declares it from its `BodyId`, not by a scan for its name |
| An inherited default method that calls a function later redefined, called or never called before | R3 4, R4 2.3 (M2, M13, O9) | I1, I2 | An `INHERITED` body per impl, with uses recorded when the impl is checked. Its callees are identities, so lowering it later resolves nothing |
| A generic redefined with the same header whose instance did not follow; with a renamed parameter; with another inferred return type; through a redefined alias | R3 5, R4 2.11, R5 2 (M3, O17) | I7 | A family's key is the instance's settled signature. Nothing reads header text. One decision moves the stub and retires the body |
| A value in a channel bound with `let` | R3 6 (M4) | I4 | Mutability is not consulted |
| A callable nested deep; a deep or recursive type with none | R3 6, R4 2.10 (M5, O16) | I4 | A set of visited types, no depth |
| A value in an imported module's global | R4 1.2 (O2) | I4 | Root places are every global of every loaded module |
| A value held by a pulled generator | R4 1.2 (O2), R5 4 | I4 | Moving the generator's state behind an erased pointer is a `HANDS_OUT`; a binding with unnamed storage then activates that root. No type is matched by name |
| A generator made and not pulled; a generator pulled and suspended in a body then redefined with the same shape | R5 4; §2.5, added claim (reproduced) | I3, I4 | A generator's state names code. `STARTS` records the making. Either activates the frames root, which keeps dead members |
| `TY_EXTERN_FN`; a callback held by a C library | R5 4 | I4 | The match has no default arm. A `HANDS_OUT` to foreign code sets `handed_to_foreign`, and the unnamed-storage root is active from then on |
| A `Box[dyn Trait]` holder | L1 | I4 | A trait object names code |
| A trait object whose type's destructor, or whose method, reads a binding | §2.6 gap 1 (correct on the branch by reading; a hole in this document's first form) | I3 | `MAKES_OBJECT` takes every method in the vtable and reaches the type's destructor. A drop of a trait object reaches the objects made |
| A pulled generator whose suspended state owns a value whose destructor reads a binding declared later | §2.6, second round (a hole in this document's second form) | I3 | A drop of unnamed storage reaches the drop of every type handed out, so the order of destruction puts the generator before the binding |
| A callable that owns a value whose destructor reads a binding | (what the branch's union of destructors stood for) | I3 | `owned_by_callables`; a drop of a function type reaches their destructors |
| A task suspended in an old body | D291 rule 7 | I3 | The frames root. *Coarse on purpose:* while a suspended computation may exist, every published body is a root |
| A destructor reads a destroyed binding: after a rebinding, through a callable in another binding or a module global, through a generic, through a clause group | R3 8, R4 1.3 (M6, O3) | I3, I5 | The order question uses the same reach as every other, over the frame the cell proposes. `DROPS` of a type that may hold code reaches the taken set |
| Two destructors that need each other fall back to reverse order | R4 1.3 | I5 | No order means the cell is refused. There is no fallback |
| Unrelated callables refused as a cycle | R5 4 | I3 | A binding's destructor reaches what `DROPS` of its own type reaches, not every destructor |
| `abandon` leaves addresses of an unloaded cell's flags | R3 7, R4 3.1 (M11, O22) | I9 | After step 9 the frame is session memory keyed by `SlotId`. Until then the M11 fix stays |
| `abandon` leaves the names, libraries and symbols a failed cell bound | R3 7, R5 5; §2.5, added claim (reproduced) | I9 | The cell's transaction records all three and `abandon` undoes them (§7 step 2). *Not by construction:* it is a list that must be complete, and the test is what says it is |
| Two or three rebindings in one cell stop the compiler | L3, R3 10 (M7) | I2 | MIR takes each binding's slot from the op. It cannot pick the end-of-cell storage by name |
| A view rebinding skipped by a panic loses or restores the wrong value | R3 12, R4 1.5 (M9, O5) | I6 | The op was not applied, so the name still maps to its slot. The byte says the value was given away |
| A completed rebinding to new storage, then a panic, leaks | R4 1.6 (O6) | I6 | The completed op was applied; the name maps to the new slot |
| A completed `var` or `let` rebinding loses its mutability to a skipped one | R3 12, R4 2.6 (O12) | I6 | The fold applies the completed one and stops |
| After a `let` that panicked, a `let` of another type is an internal error; a binding that never ran is listed | R4 2.7 (O13) | I2, I6 | No op, no name. A slot is reused only by type equality |
| A stub repointed before a panic leads an old caller to an unset binding | R5 1 | I3, I5, I8 | The "bindings set" question follows `CALLS_FAMILY` to the current body. If it were wrong, the read panics |
| An impl or callable value from a later cell is not a target of an earlier dispatcher | §2.4 item 2 | I3 | Dispatch is expanded when asked |
| A view held across a call that reaches a redefined writer | §2.4 item 3 | I3 | The same reach |
| A value stored by a statement that then failed is never destroyed | §2.4 item 7 | I6 | The new slot is armed on the statement's unwind path until the statement's temporaries are done. D285's unwind destroys it |
| `declare_generator_functions` and the audit loops walk superseded signatures | R5 5 | I2 | `BodyId` on `MirBody`: Codegen declares what it is handed and scans nothing |
| A file, a map or a database handle in the frame blocks a move it has nothing to do with | §2.6, the note (a fault of this document's first form) | I4 | Unnamed storage holds only what was handed out |
| One mutable callable anywhere blocks every move | L2 | I3 | The values root needs both a holder and a taken value |

Handled by a coarse rule and not by precision, and marked so above or
here: the frames root; the single opaque body; methods always in the names
root; once anything is handed to foreign code, every value ever taken is
a root for the rest of the session. Each can only refuse a valid program.

Not in this table because this proposal does not change them: where
bounds on a followed generic (M8, O11), `impl Drop` through an alias
(L19), the `defer` defects (M12, O7, O15, O23), the emit-C defects (N, O8),
the kernel items.

---

## 7. The order of work

One stack of pull requests, one commit per step, one battery on the top
commit. After every step the tree builds and
`session_suite_{a..h}_test` pass. A step that changes behaviour begins by
showing its new test failing on the commit before it. Steps 3, 4 and 6
touch checks every script goes through; `test/behavior`,
`orc-agreement-full`, `self-audit` and `validate-all-tests` are the lanes
that say they did not move.

**Step 0. Run the claims of §2.5.** Done for the first table, on
`00c28e3a2`: eight reproduce and are scenarios of the steps below; one
does not and is in no step. The eight are written into `017-jupyter.md`
§6A.6 as group P. The two claims added later are run before steps 2 and
6, which would close them.

**Step 1. The struct, and the dead fields.**
*Added:* `SessionState`, with today's session fields moved into it under
their present names; `carried()`.
*Switched:* every `session_x` on Sema becomes `session.x`. Mechanical.
*Deleted:* the Era-1 fields and their readers (§5.7, last row);
`order_global_initializers` clears its list before it fills it.
*Proof:* the eight suites and the three matrices report the counts they
report now (80, 36, 21, none wrong). No test is expected to change.

**Step 2. A cell that fails to load leaves nothing.**
Small and apart from the rest; it is here because I9 is this document's
invariant and the branch does not keep it (§2.6 gap 4 and its second
round). ORC's C interface cannot remove one symbol, so the step does not
try to.
*Added:* `SessionCode.defined`, the names defined in the session's JIT
library, which only grows. `SessionCellCode` records the length of
`natives` when the cell began.
*Switched:*
- Before the load. `bind_engines` and `bind_foreign` finish every check
  that can refuse (admission, archive selection, finding each name's
  provider) before either defines a symbol. Today `bind_engines` defines
  and records its names (`src/compiler/SessionCompiler.with:392-394`)
  before `bind_foreign` has resolved anything. A cell refused before the
  load then defines nothing, and the libraries it opened are closed.
- The define call is given the names that are not in `defined`. A name
  already there whose address the cell resolved differently is refused
  as a conflict, naming both libraries.
- After the load. `abandon` cuts `natives` back to the recorded length.
  `defined` and the libraries that provide its addresses stay until
  reset or close.
- `unbound` and the choice of names to resolve read `natives`, as now.
*Proof, failing first:* the second claim added to §2.5. After a cell
that named a library failed in a module's initializer, a cell that
declares one of that library's functions without naming the library gets
the answer a new session gives, and a cell that names the library runs.
A cell refused before the load leaves `defined` and the open libraries
as they were (§8.2's checker). `cases/session_failed_load` and
`cases/session_module_globals` pass.

**Step 3. Body identity.**
*Added:* `BodyId`, `BodyRecord`, `current_body`; `MirBody.body`.
*Switched:* the effect tables are keyed by `BodyId`; closures and
initialisers become bodies; Codegen takes the signature from the body
record.
*Deleted:* the offset bands; `closure_owner_sig_idx` as a way to find the
reader; `find_sema_sig_for_mir_body_sym` and the two name scans, so
Codegen declares the bodies it is handed and no longer walks every
signature.
*Proof:* no behaviour change intended. `cases/session_reach_escapes` (20
scenarios) and `behav_closure_in_fn_reads_script_binding` are the tests
that exercise the re-keying. Every D184 and D39 behaviour test passes
unchanged.

**Step 4. The audit, and the four new recorders.**
*Added:* the MIR visitor with exhaustive matches, comparing each lowered
body's uses with Sema's. First in report mode: it prints every use Sema
did not record, over the eight suites and over `test/behavior` under
`--orc-agreement`. The recorders §5.2 marks as new: a trait object made,
a generator made, a value handed out, what a callable owns. The table of
runtime functions (§5.4).
*Switched:* each gap is closed in Sema's recorder, each with a behaviour
test, because each is a hole in D184 or D39 for every script. Then a
mismatch refuses the cell.
*Deleted:* `session_note_uses` is still read by the old reach until step
6, so nothing yet.
*Proof:* the report is empty over both corpora. A test removes one
recorder call at a time (§8.3) and sees the cell refused. *This step
decides §2.3's open point:* if the report is long and its entries are of
many kinds, stop and bring it to Eric before step 6.

**Step 5. Families.**
*Added:* `Family`, decided in Sema when a version settles; the plan's
`published` list; the `FnAbi` equality assertion.
*Switched:* `SessionCode` holds stub slots by `FamilyId` and executes the
list.
*Deleted:* §5.7, the families row.
*Proof:* `cases/session_fn_replace`, `session_gate_generics`,
`session_gate_stored_functions`, `session_redefined_kinds`,
`session_generic_bounds`, and the generic scenarios of
`session_reach_escapes` pass. New scenarios, failing first: review 5's
defect 2 and its alias variant.
*Expected to change:* nothing in outcome. `with_stale_callers` is
computed in step 6.

**Step 6. One reach.**
*Added:* `reach`, the roots, the type rule; the census lane of §5.6
item 3; a tool that prints, for every type in `lib/std`, both answers of
the type rule, and every `HANDS_OUT` site in `lib/std`.
*Switched, one consumer per commit, each with its failing scenario first:*
(a) the "bindings set" question, for scripts and sessions (review 5
defect 1, by a direct call and through a function value; §2.4 item 2,
both forms); (b) giving up a storage and becoming immutable (the first
claim added to §2.5, if it reproduces); (c) the destruction order
(review 5 defect 4); (d) stale callers; (e) the write-under-a-view
question (§2.4 item 3).
*Deleted:* §5.7, the first four rows and the union of destructors.
*Proof:* `session_reach_escapes`, `session_matrix_functions`,
`session_capture_holes`, `session_frame_moves`,
`session_task_blocks_rebind`, `session_destruction_order`,
`session_destructor_reaches_later`, `session_drop_hazards` pass. New
scenarios that must be refused and are refused today, so that the union's
removal is shown to lose nothing: a closure that owns a value whose
destructor reads a binding; a trait object whose type's destructor reads
one (§2.6 gap 1). The slow reach of §8.2 agrees on every question asked
in every suite.
*Expected to change, and why it is right:*
- A refusal's text names the blocking body. Where the body is a closure,
  the message will say so and name the enclosing function, instead of
  naming a function found by a scan. Tests that match the whole sentence
  change; tests that match "cannot be moved" do not.
- The two closures and one destructor of review 5's defect 4 are
  accepted where they are refused today. No existing scenario that
  expects such a refusal was found by reading.
- A scenario in which a function value was put behind an erased pointer
  or handed to foreign code, and which expects a later move accepted,
  would be refused. None was found by reading. If one exists it is not
  edited to pass; it shows where narrowing by type is needed.

**Step 7. The frame.**
*Added:* `SessionFrame`, `FrameOp`, `CellPlan`; the fold; the replay
equality assertion; the arming of a new slot on its statement's unwind
path.
*Switched:* Sema emits ops; MIR lowers by `SlotId`; Codegen names slot
globals by `SlotId`; a helper's scope is filled from the frame; commit is
the five steps of §5.5.
*Deleted:* §5.7, the two frame rows.
*Proof:* `session_stopped_cell` (8 cases), `session_cell_panic`,
`session_panic_holes`, `session_rebind_panic`, `session_rebound_twice`,
`session_skipped_view`, `session_frame_*`, `session_var_without_value`,
`session_matrix_bindings` (80) pass. New, failing first: §2.4 item 7,
with the stored value's destructor seen to run during the unwind and
before the cell's error is reported, and the same with a destructor that
itself reads another binding. The equality assertion and the clear-byte
assertion hold on every cell of every suite.
*Expected to change:* `SessionNamed.storage` in the catalog is a `SlotId`
where it was a node number; a test that prints it changes. O13's rule is
kept as it is until §9 question 1 is ruled.

*State on 2026-12-27.* The switch is made, on
`session/surgery-frame-switch`.

- Done: a slot a statement creates is armed on its unwind path until the
  statement's temporaries are done (`d4b065298`; `finish_stmt_temp_frame`
  ends the cleanup region before it disarms, so the block that holds the
  temporaries' destructors unwinds through the slot).
- Done: the presence byte is cleared wherever a binding's value is
  destroyed, moved or its storage given up (`30701f204`, `0819a2e6e`,
  `19852c09e`).
- Done: `SessionFrame` is the stored state (`session.frame`). A slot is
  identified by the node of the binding that made its storage and holds
  its type, whether it has a value, where it lost it, whether its bytes
  are to be zeroed before the next cell's code, and the two symbols MIR
  and code generation key its global and its byte by. `Sema.session_slot`
  is the one function that makes those symbols, from
  `session_slot_global` and `session_flag_global`, and nothing reads
  their text. A name maps to a slot, with the mutability and the
  declaring node of its latest binding. `SessionBinding`,
  `session.bindings`, `session.binding_index`, `slot_order`, the `$set`
  and `$earlier` symbols and the maps of §5.7's first frame row are
  deleted, except `session.move_sites` (below).
- Done: the accessors are the interface and read the frame.
- Done: Sema records the slot of each binding node, of each identifier
  it resolves to a session binding, and of each such capture of a
  closure (`session.slot_uses`; an identifier in a function of the cell
  is resolved when the cell's bindings are settled, since it reads the
  name's storage after the cell). MIR lowers from that
  (`MirBuilder.ensure_slot_local`); `ensure_global_local` has no session
  tail.
- Done: a cell that ran commits `Sema.session_commit_run`: the frame
  before the cell, the ops whose statement completed, the reserved rule,
  then the bytes. `session_settle_run`, `session_settle_stopped_binding`
  and `session_restore_binding` are deleted, and `commit_ran` takes the
  number of completed statements.
- Done: `session_assert_replay` replays every op over the frame before
  the cell and compares the result with the frame the checker ended
  with. It runs when the cell is checked, so a difference is a `BUG:`
  diagnostic that refuses the cell before it runs.

Where the code is not §5.5:

- A name's generation is kept by name, beside the frame
  (`session.generations`). It counts every binding of the name that a
  cell that ran checked, also one that unbound it, so it outlives a
  `FrameName`.
- There is no `CellPlan`. `ops` and `slot_uses` are fields of
  `SessionState`.
- A binding's op is still emitted when the cell's bindings are settled
  after the check, and a `MOVE` or `REVIVE` where the cell's scope ends,
  with the site of the move, not for each statement by the move checker.
  `session_statement_ordinal` stays to stamp an op with its statement,
  and `session.move_sites` stays as the checker's note of where a name
  was last moved.
- A reserved slot has no field that says so: it is a bound name whose
  slot has no value.
- A script's slot (a top-level binding a helper function reads) is
  keyed by the binding's name, as its global is named.
- Commit step 4's assertion, that a slot whose defining statement did
  not complete has a clear byte, is not made.
- Names are listed in the order they were bound. Before, a binding read
  by a function of its own cell came before the cell's other bindings.

What a session answers differently after the switch, beside that order:

- A binding a cell made, which a later statement of that cell was to
  move and stopped before it did, keeps its value
  (`run_session_move_not_reached`). `session_settle_run` left it moved,
  and the shadow reported the disagreement.
- A binding declared without a value, then bound and moved by a later
  cell, is reported as moved, with the place of the move, and no longer
  as having no value.

Found on the way and fixed, each in its own commit with a scenario in
`cases/session_frame_slots.with`:

- a cell that stopped between two rebindings to other types left the
  name on the first, guarded by the byte of the second, so a function
  that read it tripped the presence check;
- a view and then a value bound under one name in one cell stored the
  view into the value's storage;
- an assignment to a binding that had been moved, in a cell that then
  bound the name to another type, ran the destructor on the storage that
  had been moved out;
- storage a stopped cell left with unknown bytes was zeroed by the next
  cell's statements, and never if the next cell had none.

Open, found by the switch and not in it: a function declared by a cell
that stopped, which reads a binding the cell was to rebind to another
type, is compiled against the storage that was never made, while the
question "are the bindings it reads set" is asked by name and finds the
earlier binding. A later call trips the presence check with a `BUG:`.
D294 ruling 2 has the answer (the reserved storage has no name, and a
cell that reaches the function is refused); `check_script_capture_order`
has to ask it by slot.

**Step 8. The second line.** After §9 question 2.
*Added:* the presence check in bodies other than the running cell's.
*Proof:* a test-only switch makes `reach` omit one use kind (§8.3); the
scenario that then moves a binding under a live reader ends in the check's
panic, not in a debug-allocator report.

**Step 9. The frame's memory belongs to the session.**
*Added:* the loader allocates each new slot and its byte and defines them
to the JIT as absolute addresses before the cell's object is loaded.
*Deleted:* the slot globals in cell objects; `note_flags`, `noted_flags`,
`noted_slots`.
*Proof:* `session_module_globals`, `session_failed_load`,
`session_no_files`. Not run: whether a cell's code reaches an address in
the host's heap under the code model the session uses on arm64. This step
is what per-cell trackers need; it is not needed for soundness and can
land after the rest.

**Step 10. One symbol, one declaration.** Last, and its mechanism is
chosen when it is reached (§5.6 item 4, §2.6 gap 3). Nothing before it
depends on it: from step 4 the audit refuses a cell in which a lookup by
symbol found another version than Sema resolved, and from step 3 Codegen
no longer scans signatures.
*First:* read the census of step 6 and the audit's reports over the
suites, and choose between a symbol per version and no lookup by symbol.
A symbol per version has to cover methods, a trait impl's methods, the
clauses of a clause group and the candidates of a generic, none of which
the displacement code handles.
*Added:* the chosen mechanism; the viewpoint argument of the resolver;
the audit line "no two signatures share a symbol" if a symbol per version
is chosen.
*Deleted:* §5.7, the versions row.
*Proof:* `session_fn_replace`, `session_redefined_kinds`,
`session_matrix_functions`, `session_matrix_types`,
`session_facts_follow_declarations`, `session_error_related` (the names
in messages are the short names) pass. The audit is silent over all
suites. The census is at zero if that way was chosen.
*Expected to change:* depends on §9 question 3.

---

## 8. Verification

The suites confirm fixes. These attack the rule.

### 8.1 A generated matrix

A With program in `test/internals_compiler/cases/` builds scenarios from
four lists and runs each in a session of its own, under the debug
allocator, with the second line on.

- *The body that reads the binding:* a function; a method; a trait impl's
  method; an inherited default method; a generic instance; a clause; a
  closure at the top of a cell; a closure inside a function; a closure
  capturing a local; an `async` block; a comprehension; a generator; a
  destructor; the destructor of a value a closure owns; the destructor of
  a value a suspended generator's state owns, where the binding it reads
  is declared after the pulled generator; the destructor or a method of a
  type made into a trait object.
- *How something still holds it:* called by a live function; its value in
  a `let`; in a `var`; in a list; in a record nine deep; in a
  `Box[dyn Trait]`; in a channel; in an imported module's global; in a
  generator made and not pulled; in a pulled generator, as an argument
  and as the body it is suspended in; in a task not yet finished; passed
  to a C function; captured by another closure; held by nothing.
- *What else is in the frame:* nothing; a file; a regular expression; a
  map; a channel of integers. None may change an outcome.
- *What changed since:* nothing; the function redefined with the same
  shape; with another shape; with the same header and another inferred
  result; the holder rebound; the holder's function redefined.
- *The event:* move the binding; rebind it to another type; rebind it to
  a view; make it immutable; close the session; a cell that stops before,
  inside and after the statement that binds it, and inside it after the
  value was stored; a cell that fails to load.

The expected outcome of each scenario is not written by hand. It is
computed from the rule by the slow reach below, and separately each
scenario has a ground truth: after the event, call everything that still
holds the body. A refusal that the ground truth shows was unnecessary is
counted as over-blocking and listed; an acceptance followed by a trip of
the second line or an allocator report is counted as wrong and fails.

### 8.2 Checkers inside the engine

On in every internals test, by one field of `Session`.

- *Slow reach.* For every question a cell asks, the answer is recomputed
  by a fixpoint that visits every body the session has ever recorded,
  expands every dispatch by scanning every object made, every taken value
  and every destructor, and uses none of `reach`'s code. The two must
  agree.
- *The MIR audit* (§2.3), always on in production too.
- *The replay equality* (§5.5), always on.
- *The frame's truth.* After every cell, for every slot: the checker's
  "has a value" and the presence byte agree, except in the one direction
  step 3 of the commit allows; no slot has a value and no name.
- *The audit of §5.6 item 2*, always on.
- *Nothing left by a failed load.* After `abandon`, the loader's lists of
  bound names, open libraries and defined symbols equal what they were
  before the cell.
- *Trips of the second line* are counted; any is a failure.

### 8.3 Remove the rule and see a test fail

Review 4 found seven boxes whose tests passed with the fix removed. For
each use kind, each root and each commit step, the test build can switch
it off. The matrix must then report at least one wrong scenario, and the
test asserts that it does. A rule whose removal no scenario notices has no
test (Law 10).

### 8.4 Script agreement

Every scenario whose cells all complete is joined into one file and run
with `with run`. The output, the order of destruction and the exit must
match the notebook, or both must refuse (D286).

### 8.5 A random session

A generator, in With, draws cells from a small grammar (declare a function
that reads a binding; redefine it with the same or another shape; put its
value in a holder; move, rebind or reassign a binding; panic partway) from
a fixed list of seeds. The oracles are the checkers of §8.2 and the debug
allocator. A failing seed is kept as a scenario.

### 8.6 An outside review before the merge

As `017-jupyter.md` §6A.3 item 4 already says. The reviewer is given §4
and asked for a program that breaks an invariant, not for a reading of the
diff.

---

## 9. Questions that needed Eric's ruling

All five are ruled (a), 2026-12-26 (D294). Each keeps its options and
reasons as they were brought; the ruling is the line in italics.

**1. After a cell stops, does a function it declared stand when a binding
that function reads was never made?**

O13 chose a rule "after asking a second agent" (`017-jupyter.md`, group
O). It has not been ruled.

- *(a) It stands.* The binding's storage is reserved and empty. A later
  cell that reaches the function is refused with "has no value" until the
  name is bound; a `let` of that name and type fills the reserved storage
  and the function works. `%who` does not list the name. This is what the
  branch does, and §5.5.
- *(b) It is withdrawn.* The name means what it meant before the cell.
  Earlier callers go back to the earlier body. A statement of the stopped
  cell that already stored the new function's value somewhere leaves a
  value whose function is withdrawn; that case would have to be refused
  at check time, before the cell runs, for every cell that both declares
  a function reading a new binding and stores its value.

What the others do: Python and Julia have no such case, since a name is
looked up when the call runs. Zig and Rust do not run partial programs.

Law 7, *did I make the success condition true by doing the work, or by
redefining it?* Under (a) the work is done: the reach refuses every path.
Under (b) a class of valid cells is refused to keep the rollback simple.
Law 14, *where did the program authorize it?* The cell's text declared the
function; nothing in it authorises taking it back.

Recommendation: (a). Prediction: (a).

*Ruled: (a). If the name is then bound to another type, the reserved
storage stays empty and has no name: the new binding has storage of its
own, and a cell that reaches the function is still refused.*

**2. Does the presence check ship, or is it a test mode?**

- *(a) Always on.* A helper function's access to a session binding costs
  one byte load and a branch. A hole in the static rule is a panic naming
  the binding and the body. Scripts are not affected; this is session
  code only.
- *(b) Tests only.* No cost. A hole that the tests did not find is a read
  of freed memory in a user's notebook, as the fifteen so far were.

What the others do: Vale checks on every dereference and removes the
check where it has a proof. Rust has no such check and no such open
program.

Law 4, *what happens if this inference is wrong?* Under (b), unsafety.
Under (a), a refusal at run time. Law 10, *what program would fail if
this rule were quietly lost?* Under (a), every scenario of §8.1 with the
rule switched off fails cleanly, which is what makes §8.3 possible.

The cost was not measured. Recommendation: (a). Prediction: (a).

*Ruled: (a). The check covers a read, a borrow and a drop. A trip is
reported as a `BUG:`, a defect of the compiler, and the check never
stands in for a static check: the static rule still refuses before the
cell runs.*

**3. Which version of a name does a body bind when it is checked in a
later cell than its text was written?**

A generic written in cell 1 calls `f`. Cell 2 redefines `f` with another
signature. Cell 3 instantiates the generic at a new type. Likewise a
default method whose trait is from cell 1 and whose impl is from cell 3.

- *(a) As of the cell that wrote the text.* The new instance calls the
  `f` of cell 1's family, as every instance made in cell 1 does. All
  instances of one template agree. It always type-checks if the first
  one did.
- *(b) As of the cell that instantiates.* The new instance calls cell 2's
  `f`. Two instances of one template call different functions. The cell
  may fail with an error inside text the user wrote two cells ago. This
  is what the branch does by this reading (not run).

What the others do: Julia's answer is the world the caller runs in, which
D286 did not take for pinned callers. Zig would re-analyse the template's
dependents. Rust cannot be in this state.

D286: a changed signature creates a new binding "for subsequent
submissions" while pinning "earlier callers". The generic is earlier text.
Law 14: the user wrote `f` in cell 1 meaning cell 1's `f`.

Neither is unsafe. Recommendation: (a). Prediction: (a).

*Ruled: (a).*

**4. How is D292 rule 2's "replaces the per-binding flags" to be read?**

- *(a) The byte stays as the binding's drop flag*, and is read for
  nothing else: not to decide a binding's type, its mutability or whether
  its statement completed. §5.5.
- *(b) No byte.* Then a statement that stops partway, and a move in one
  branch, cannot be known, and every binding such a statement mentions
  must be treated as gone.

Law 5 and D72 give a conditionally moved local a liveness byte. A session
binding is that local, kept. Recommendation: (a), and a status note on
D292 saying so. Prediction: (a).

*Ruled: (a). D292 carries a status note: the byte beside a binding is
its drop flag and stays; nothing else is read from it.*

**5. May a library type whose storage is erased say what it holds?**

This question is smaller than it was. In this document's first form a
type with a pointer to bytes, to `void` or to an opaque type was taken to
hold any function value the session had ever taken, and a reviewer
pointed out what that would flag: a map, a regular expression, a file, a
database handle, the things people bind in notebooks. §5.4 now takes such
storage to hold only what was handed out, and records every handing out.
A file in the frame blocks nothing unless a callable or an unfinished
computation was put behind an erased pointer or given to foreign code
somewhere in the session.

What is left is coarse in one place. Once something is handed to foreign
code, every function value the session has taken is a root for the rest
of the session, because nothing says when foreign code let go of it. And
while a value with unnamed storage is bound, everything handed out behind
any erased pointer is a root, whichever value it went into.

- *(a) No surface.* That refusal stands.
- *(b) A declared fact on the type*, in the manner of D51: never inferred
  from a name, checked where it can be.

**D213.** For a C library with a contract, facts already exist and need
no new annotation, and §5.4 uses them at the boundary: a function proved
not to keep a callable it is passed is not a handing out; a setter with a
callback clause is one. That is evidence deciding *whether* something was
handed out. D213 also says *where* it went: a callback field of a named
record, filled only through the setters the drafter found. That could
later tie the callback to the life of the resource that holds it, so that
it stops being a root when the resource is destroyed. It is not used for
that here, for a reason: a resource holding a callback can itself be
passed on to code with no contract, and then the field's record says
nothing about how long the callback is held. Making that sound needs the
resource's own retention facts as well, and it is a narrowing, so it can
wait for the list from step 6. No clause of the form D213 defines was
found under `lib/std` by a search for its wording; where the shipped
contracts that carry one live was not determined.

Does D213 change the recommendation? No, and it removes most of the
reason for (b): for foreign resources the evidence is in the contracts,
and for storage erased by With code the handing out is seen directly.

Law 4: (a) at worst rejects a valid program. Law 1, *does this make the
programmer state something the compiler can establish?* Under (a) nobody
states anything. D51: no fact here comes from a name.

Recommendation: (a). Bring (b) as its own brief only if step 6's list
shows a refusal people will meet. Prediction: (a).

*Ruled: (a).*

---

## 10. What this does not fix

- **Linux and Windows** (#4037). Nothing here was designed against them
  and step 9 touches loader code that differs on Windows.
- **Code is never released.** Step 9 removes the reason a cell's code
  could not be unloaded. Unloading it, and per-cell trackers, are not in
  this proposal.
- **How one symbol becomes one declaration is not decided** (§5.6 item
  4). Until step 10 the compiler still holds two versions under one
  symbol and Sema still hides the older; what changes earlier is that a
  site which picks the wrong one refuses the cell.
- **Cost per cell.** `reach` is computed when asked and visits the bodies
  the roots reach. That is one more pass that grows with the session,
  beside the six `017-jupyter.md` §2 lists. Making it incremental is step
  7 of that document's §6 and needs a dependency record per question,
  which is the part of Rust's and Zig's machinery this proposal
  deliberately does not take yet.
- **`Sema` is still the program and the scratch of one check in one
  struct**, and a fork still copies both. The Zig split is the right end
  state and is a change to the whole compiler.
- **Coarse rules stay coarse.** While any task or held generator may be
  suspended, no earlier body is considered dead. One opaque body stands
  for all foreign code, and what it was handed it holds for the rest of
  the session. Methods are never considered dead. Each refuses programs a
  finer rule would accept.
- **A default method cannot read a top-level binding**, where a function
  and an impl's own method can (§2.2, the note). This document does not
  change that and does not say whether it should change.
- **The second line does not cover** a view taken before a suspension and
  used after it, or an assignment through a function to a binding that
  became immutable. Those rest on the static rule alone.
- **Sema's recorder is trusted until the audit says otherwise.** If step
  4's report is long, the writer of the graph is reconsidered before step
  6.
- **Direct calls with invalidation** (`017-jupyter.md` §3.4) are not
  built. Every call to a session function still goes through its stub.
- **Interrupts** still reach only session-compiled code.
- **The defects outside the middle layer** that reviews 3 and 4 found
  (where bounds, `impl Drop` through an alias, `defer`, emit-C, the
  kernel) are closed or tracked in `017-jupyter.md` §6A.6 and are not
  reopened here.
