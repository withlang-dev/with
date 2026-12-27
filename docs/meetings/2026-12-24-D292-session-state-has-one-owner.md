# D292 — A session binding has one record, and a cell commits only what ran

Delegated under D237, 2026-12-24. Eric vetoes by revert.

**Status note, 2026-12-26 (D294).** Rule 2's "replaces the per-binding
flags" is read so: the byte beside a binding's storage is its drop flag
and stays; it is read for nothing else.

## The question

The Jupyter engine on the session compiler merged on 2026-12-24 (#4038).
Four outside reviews then found defects in it, several in safe code: a
function's local written into a session binding's storage, a `let` made
writable by a `var` declaration that never ran, a function outliving a
view it used, a caller reading a value that had been destroyed.

Two courses were open: fix each reported defect where it shows, or change
how the session's state is held and committed, and then fix what remains.

## What the mission says

**Law 3, one owner per fact.** *Test: if deleting this downstream code
could change which programs are accepted, the boundary is wrong.* A
session binding's state is held in about ten tables keyed by its name,
beside the parser's own list of top-level names. Readers consult different
ones, and which one a reader consults changes which programs are accepted.
Three of the defects are that one fault. The boundary is wrong.

**Law 4, a fact is inferred only when being wrong cannot create
unsafety.** *Test: what happens if this inference is wrong?* Whether a
`let` is session storage was inferred from its name, and whether one
function calls another from its spelling. When the first is wrong, one
value is written over another. When the second is wrong, a value is
destroyed while a caller can still read it.

**Law 7, fail loudly or do the work.** *Test: did I make the success
condition true by doing the work, or by redefining it?* A fix at each
reported site makes each reported program pass and leaves the fault that
produced them.

**Law 10, the mission is tested, not described.** *Test: what program
would fail if this rule were quietly lost? If there is none, write it
before.* No program crossed one session feature with another, which is
where every defect was.

The laws settle the question, and the order of the work inside it.

## The decision

1. A session binding has one record, identified by its storage: declaring
   node, type, mutability, state, generation and originating submission.
   Every reader goes through it. Whether a `let` is session storage is a
   fact about that node.
2. Checking a cell proposes the effect of each top-level statement on the
   frame. The generated code records how far it got. Commit applies the
   effects of the statements that completed.
3. A cell's code is one transaction: its object, its repointing of earlier
   stubs, the libraries it bound and the symbols it defined are added
   together and removed together.
4. What a function depends on is recorded from the calls the checker
   resolved, for each version of the function, and blockers and the
   stale-caller report are computed from that.
5. A memoized fact is keyed by the declaration it describes and dropped
   when a later cell supersedes that declaration.

The tests come first: each session concept crossed with each event, with a
stated outcome, written to fail before the change that makes it pass.

Document execution (`.wnb`, `.ipynb`, `.with` from the engine) waits for
this.

## What it does not change

The architecture of `017-jupyter.md` §3: one checked session that each cell
forks and appends to, the frame as a storage class, stubs for replacement,
ORC for loading, structured unwind. No language rule changes; D285, D286,
D287 and D291 govern behaviour as before.

## Where it is written

`017-jupyter.md` §6A and steps 12 and 13 of its order of work.
