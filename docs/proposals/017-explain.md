# v0.17 — Explain a program

With can infer a type from a use several lines away. A programmer reading the declaration should be able to put the cursor on the value, see the inferred type and follow the reason to that use.

`with explain`, editor hover, notebook inspection and the debugger ask the compiler the same question. The first answer fits beside the source. Each reason leads to the declaration, expression, rule or recorded event that establishes it.

## A first question

These lines come from a behavior test. Why do the ages occupy different numbers of bytes?

```with
fn consume(u: { name: str, age: i32 }) -> i32: u.age
fn bytes[T](value: T): size_of[T]()
fn main:
    let u = { age: 30, name: "Alice" }
    assert(consume(u) == 30)
    assert(bytes(u.age) == 4)
    let v = { age: 12, name: "Ann" }
    let n: u8 = v.age
    assert(n == 12 and bytes(v.age) == 1)
```

The fixture has a test directive on line 1. Selecting the two literals in the file gives these answers.

```text
$ with explain test/behavior/behav_d284_literal_demand.with:5:20
30  →  i32
  Initializes u.age here.
  consume(u) at 6:12 requires age: i32.
  The parameter is declared at 2:12.

$ with explain test/behavior/behav_d284_literal_demand.with:8:20
12  →  u8
  Initializes v.age here.
  let n: u8 = v.age at 9:5 requires u8.
  12 fits in u8 (0 through 255).
```

Changing the annotation to `u16` changes the second answer as the programmer types. Selecting `bytes(v.age)` shows which `T` the argument fixed. Following that reason leads back to the field. If the demands conflict, the answer shows both locations and the diagnostic.

## Questions the compiler answers

| View | Answer at the selection | Evidence to follow |
|---|---|---|
| Types | Inferred type, generic arguments, collection choice and conversions | The binding constraint, contextual demand or default, in the order applied |
| Ownership | What is observed, borrowed, copied or moved, who owns the result and where it drops | Parameter mode, selected fields, last use, conflicting access and cleanup edges |
| Memory | Size, alignment, storage and operations that can allocate | Target layout, storage decision, allocation site and the condition that reaches it |
| Resolution | Which declaration, import, method or trait implementation supplies a name | Scope, receiver, substitutions and the rule that decided between candidates |
| Execution | Evaluation order, short circuits, generated calls and cleanup | Source expressions and the control-flow edges that order them |
| Safety | What makes an operation safe and which checks run | Proof, checked condition, contract clause or operation requiring `unsafe` |

Answers preserve distinctions that affect what a programmer can conclude. For example, passing a larger record to a smaller shape can copy selected fields and leave the original usable. An explanation names the selected fields and says whether the source survives. A conditional drop lists the exits on which it runs. An allocation inside a capacity check is described as conditional. A claim that it happened requires an observation of that execution.

For a rejected operation, the compiler starts with the conflicting facts. A failed move shows the move, the outstanding view and the use keeping the view alive. A competing declaration links to the candidate and its recorded rejection reason. A suggested edit appears when the compiler has a corresponding diagnostic fix.

## Command line

```text
with explain <file>:<line>[:<column>] [--view=<view>] [--json]
with explain report.with:12
with explain report.with:12:18 --view=ownership
with explain report.with:12:18 --view=resolution --json
```

The position suffix is parsed from the right so drive letters work. Lines and columns start at one. A column counts Unicode scalar values, with a tab counting as one. The file is analyzed in its enclosing project with the target and settings used by `with check`. The answer identifies the effective target when it affects the result.

A line request lists the statements and declarations starting there in source order, with columns for further selection. On a continuation line it shows the innermost enclosing expression. A column selects the token under the cursor and the smallest meaningful construct that owns it. A method name selects dispatch, an argument selects its use at the call, and a binding selects its declaration. The answer prints the selected source range. A blank line, comment or invalid position receives a location diagnostic.

The default view summarizes the decision and its immediate reasons. The six view names are `types`, `ownership`, `memory`, `resolution`, `execution` and `safety`. A selected view expands the relevant chain to its supporting evidence. For a generic body with several concrete answers, the explanation lists the instantiations and their call sites. Selecting a call site gives its particular answer.

An answered query exits successfully, including an explanation of a rejected expression. An invalid request, unavailable answer or analysis failure exits nonzero and gives the reason. `with check` remains the command for deciding whether the program checks.

## One source of evidence

The compiler already answers focused questions through `with analyze`, including `explain:effect`, `explain:origin` and `explain:visible`. It can trace a lowered operation to source and inspect ownership and cleanup. The implementation exposes those facts through a source selection. Existing analysis commands and the new interface share the underlying queries.

1. **Resolution and Sema** retain the deciding declaration, constraints, substitutions, conversions, ownership classification and proof origins. A default is identified as a default. A decision caused by another decision links to it.
2. **MIR** supplies the places, operation order, branches, transfers and cleanup edges. Generated operations retain the source span that caused them. Several operations can belong to a single expression.
3. **Layout and code generation** supply target-specific representation and emitted checks when available. A source-level copy describes value semantics. Emitted instructions and physical storage are separate facts.
4. **The recorder** supplies observations for a particular execution. The compiler supplies the reasons the selected operation was generated.

The phase making a decision owns its explanation. If a reason is missing, the implementation adds it at that decision point. Renderers follow the recorded links. This keeps diagnostic wording, editor hints and command output consistent as language rules change.

### Query and response

Each query selects an immutable snapshot, a document and range, a view and, when applicable, an instantiation or recorded event. The compiler stores half-open UTF-8 byte ranges. Adapters translate the CLI coordinates, negotiated LSP positions and Jupyter code-point offsets at their boundaries.

`--json` emits one versioned response on stdout. The editor and debugger use the same fields. Version 1 carries the following data.

| Field | Meaning |
|---|---|
| `version`, `status` | Schema version and one of `answered`, `unavailable`, `invalid` or `failed` |
| `snapshot`, `target`, `selection` | Source revision, compilation target and resolved document range |
| `roots` | Ordered IDs of the facts answering the selection |
| `facts` | Each fact has an ID, kind, conclusion, origin ranges and ordered links to supporting facts. Conditional facts carry their conditions. |
| `diagnostics` | Relevant diagnostics, related locations and available fixes, including the reason for an unavailable answer |
| `event` | Recording, branch, event, submission and code version for historical inspection, when present |

Fact IDs are local to a snapshot. Shared reasons appear once. Traversal visits a fact once and preserves links back to it. Source order breaks ties. Clients discard replies for superseded revisions and cancel work when a selection changes.

Ordinary checking retains compact origins. Detailed queries request the relevant function and specialization on demand. Inspection uses the same compiler decisions as a normal check and leaves diagnostics, generated objects and execution unchanged. If a dependency supplies only a compiled interface, the answer ends at the published contract and identifies any missing implementation evidence.

## Editing and interactive use

**Editor.** Hover gives the conclusion and the deciding location. **Explain Selection** opens the chain with clickable source excerpts. The six views can independently add inline hints for the visible region. The programmer can enable Ownership while investigating a move, follow a drop to its exit and return to the same cursor position. Detailed overlays start hidden. Clients with ordinary hover support receive the summary and related locations.

**Notebook and REPL.** Document inspection uses the current buffer. Session inspection uses the published bindings and the pending expression. When these differ, the answer labels the document revision and the executed submission separately. Jupyter `inspect_request` returns the summary at the first detail level and supporting reasons at the next. Inspection leaves the session, fibers and execution counter untouched.

**One-liners.** Expansion shows the ordinary With source generated for a command. Explain follows a selected generated operation to the original expression, inferred import or supplied wrapper. Both views use the expansion's source map.

## From a reason to an event

At a debugger stop the programmer can ask **Where did this value come from?** The answer starts with the selected invocation and binding generation. For a moved resource it shows the earlier owner, the transfer and the receiving binding. Selecting the transfer opens that occurrence in the recorded source.

The debugger indexes recorded writes, calls, transfers, allocations and drops by event and affected value when those observations exist. A last-write query follows the selected branch's ancestry, including repeated visits to the same line. A call uses the declaration version that ran. A reused address alone cannot establish identity. An ambiguous or missing link reports the last established fact and the gap in the recording.

Following a link moves the inspection cursor. **Return to Live** restores the original stop. **Resume Here** starts live execution on a new branch, where a file write or other effect can happen again. The answer distinguishes the two occurrences by event ID. When history has expired, the debugger reports the retained range. Static explanations remain available for retained source and compiler snapshots.

## Delivery and release evidence

| Layer | Working result | Evidence |
|---|---|---|
| 1. Source queries | CLI text and structured responses for Types and Resolution | Both age literals above, a changed demand, a conflicting demand, a default, a generic call and competing trait methods resolve to the deciding locations. |
| 2. Lowering and proofs | Ownership, Execution, Memory and Safety | Check a borrowed shape projection, a consuming projection, an early return, a short circuit, conditional allocation and a bounds check. Compare each answer with the owning compiler phase. |
| 3. Interactive clients | Hover, selection, hints, one-liners and session inspection | Query the same expression across clients. Exercise Unicode, unsaved edits, stale replies, a redefined cell and a generated wrapper. Verify matching origins and unchanged session state. |
| 4. Recorded execution | Navigation from a fact to its occurrence | Visit one loop line twice, move a resource, redefine a function, inspect an expired event and resume before a file append. Verify the selected versions, owners, branch and number of writes. |

Each layer checks that enabling explanations preserves program acceptance, diagnostics and object bytes. Measure cold analysis, repeated queries, an edit followed by hover and peak memory on the same project with explanations enabled and disabled. Report the cost of retaining origins separately from the cost of answering a query.
