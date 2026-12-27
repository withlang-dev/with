# D294 — The session compiler's middle layer is replaced by one model for each of reach, commit and identity, with a run-time check behind the static rule

Ruled by Eric, 2026-12-26.

## The question

Four reviews of the session engine each broke the fixes of the review
before, in the same places. A fifth review read the branch `session/m13`
and found that whether old code can still run, what a stopped cell
leaves, and which version of a function a name means are each answered in
several places that disagree. `docs/proposals/017-jupyter-surgery.md`
proposes one model for each, and brought five questions the rulings
D285 to D292 and the Laws did not decide. Its claims were run before the
ruling: on `00c28e3a2`, six programs in safe code read freed or unset
memory (`docs/proposals/017-jupyter.md` §6A.6, group P).

## What the others do

The proposal's §3 has this in full. Rust separates a declaration's
identity from its name and reads every use of a body from one place. Zig
keeps a compiler alive across changes and records what each analysed unit
depends on. Vale gives a reference a way to tell that what it points at is
gone. None of the three redefines a function in a running program that
has destructors.

## The rulings

1. The surgery goes ahead as `docs/proposals/017-jupyter-surgery.md`
   describes it, in the order of its §7. The architecture of
   `017-jupyter.md` §3 and the rulings D285 to D292 stand.
2. A function declared by a cell that stopped stands, when a binding it
   reads was never made. The binding's storage is reserved and empty; a
   cell that reaches the function is refused until a binding of that name
   and type fills it. If the name is bound to another type, the reserved
   storage stays empty and has no name.
3. The presence check ships always on. It covers a read, a borrow and a
   drop of a session binding by a body other than the running cell. A
   trip is reported as a `BUG:`, a defect of the compiler. It never
   stands in for a static check.
4. A body checked in a later cell than its text was written (a generic
   instantiated later, a default method inherited later) binds the
   versions of the names as of the cell that wrote the text.
5. D292 rule 2's "replaces the per-binding flags" is read so: the byte
   beside a binding's storage is its drop flag and stays. It is read for
   nothing else.
6. A library type whose storage is erased gets no new surface to say what
   it holds. The rule of the proposal's §5.4 stands: such storage holds
   only what was handed out.
7. The branch `session/m13` lands first, with group P recorded open, so
   the seed can be cut and A3 closed. The surgery is then a stack on main.

## Mission fit

Law 3: one owner for each of the three facts, where there were several.
Law 4, *what happens if this inference is wrong?* Today, a read of freed
memory; under ruling 3, a refusal at run time that names the binding.
Law 7: a stopped cell's function is kept by doing the work (every path to
it is refused), not by refusing a class of valid cells. Law 10: the
proposal's §8 removes each rule in turn and requires a test to fail.
