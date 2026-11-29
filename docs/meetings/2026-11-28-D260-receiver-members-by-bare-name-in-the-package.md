# D260 — The receiver's fields and methods are in scope by bare name throughout its package (delegated; #727)

- **Date:** 2026-11-28
- **Status:** Delegated under D237 (mission-settled). Supersedes D83's own-module boundary and its rule that every collision is an error. Spec v7.99, §9.5. Not yet implemented.
- **Issue:** #727 (the refusal of an explicit `self` follows this, by Eric's ruling of 2026-11-25).
- **Proposal:** `eliminate-self.md`, with Eric's review of 2026-10-25 folded in.

## Context

D7 made the receiver implicit; D83 put a receiver's *fields* in scope by bare name, in the type's own module only, with every collision an error. The tree still writes `self.` about eighty thousand times (the proposal's October count: 80,137), because `impl Sema` and `impl CiProject` are spread over many modules and methods were never bare. Eric reviewed the first draft on 2026-10-25 ("mostly yes … three things before blessing it") and supplied replacement wording; the revised §9.5 draft waited for a blessing.

## Decision

§9.5 now reads as the proposal's §2, less one sentence:

1. In an instance method declared in the receiver's own package, a field or method of the receiver is in scope by its bare name. In an `extend` of another package's type, `self.` is the only spelling.
2. A parameter or local binding may have a member's name; within its scope the bare name is the binding and the member is `self.name`.
3. A bare name that is both a receiver member and a declaration or explicit import of the method's module is an error at that use.
4. A receiver member shadows a prelude name silently; the prelude's spelling is `builtins.name`.

**Dropped from the draft:** "A bare use of a member is an error when a later binding in the same function has its name." Eric wrote that sentence on 2026-10-25, before Law 11 was written (D177, 2026-10-31). Under it a name is the field before a `let` of that name and the local after, each use having one meaning by scope.

## What the others do

Swift, Kotlin, Scala, C++ and Java put members in scope bare across the whole type, a local or parameter winning and the member reachable through `self`/`this`. Rust, Zig, Go, Mojo and Vale are always explicit. Rust's prelude is shadowed silently by explicit declarations. (From the proposal's survey; not re-verified in `.reference/` for this entry.)

## Mission fit (D237)

- **Law 1.** *Test: does this make the programmer state something the compiler can establish, or something with no consequence?* Inside an `impl` there is exactly one receiver; `self.` on a member the compiler resolves uniquely states what it knows. Where two deliberate names remain (a member and the module's own declaration), the programmer spells which: rule 3.
- **Law 11.** *Test: is this needed to keep a guarantee, or does it only protect the programmer from themselves?* The later-binding error keeps no guarantee of memory, ownership or type; it only stops a name from meaning the field and then a local in one function. It yields to the convenience, so it is not in the words. The same test keeps rule 2 (no error on a parameter named like a field).
- **Law 13.** *Test: does this change what the program means, or only how it looks? If only how it looks, the compiler has no opinion and `with fmt` owns it.* `self.x` and a bare `x` with no collision mean the same; the compiler accepts both, and the ceremony census counts the longer one (phase 5d).
- **Law 9.** *Test: is this route still the unique way to say something, or a habit?* After this, `self.name` is unique only under a shadowing binding, at a collision, or in a foreign `extend`; elsewhere it is a habit the sweep (5c) removes and the census holds down.
- **Law 6.** *Test: is the programmer promising something to a reader who cannot see the body? Then spell it. Otherwise never.* Names from another package's type enter no scope bare: a library's new `pub fn` cannot change what a client's `extend` block means. Inside the package nothing is promised to anyone.
- **Law 10.** *Test: what program would fail if this rule were quietly lost?* The fixtures of phases 5a and 5b (a bare field and a bare method in an `impl` in another module of the package; the collision error; a foreign `extend`; the setter shape; a field named like a prelude function).

## What would reopen it

Evidence from the sweep's counts (5c reports them before it rewrites) that a field-then-local name in one function hides real defects in the tree; or a veto.

## Implementation

Phases 5a to 5d of `eliminate-self.md`, then phase 4 (the #727 refusal). The phases' "later-binding error" items are struck with this entry.