# D298 — Handing a value on is not a move

**Laws:** 3, 5, 14 (`docs/mission.md`).

**Date:** 2026-12-28. **Status:** ruled by Eric, with the exact words of §2.2
and §14.6 ("approved.  proceed."). Extends D32 and D52.

## The question

A block, an `if`, a `match`, a `with`, a `loop` and `??` can end in a name:
`{ print("in"); b }`. What happens to `b` when that expression is used?

The compiler answered twice. The checker decided, kind of expression by kind of
expression, whether `b` had been given away; a kind it did not list counted as
"not given away". The lowering then moved `b` from its type alone. So
`{ print("in"); b }.id` destroyed `b` at the end of the statement while the
checker still allowed `b` to be used, and `eat({ print("in"); b })` gave `b`
away without the checker noticing. Both run on main and on v0.16.1, in safe
code.

## The ruling

On the looking case, 2026-12-27:

> code that only looks at a block's result, like { print("in"); b }.id, must
> stay allowed - begin from the expectations of a python dev, and this is
> obvious.

The words for §2.2, approved 2026-12-28:

> When a block, `if`, `match`, `with`, `loop`, `??`, or any other expression
> hands on a value from inside it, handing it on does not move the outer
> binding that holds the value. What uses the result moves that binding if it
> takes ownership of the result, and leaves it in place if it does not.

The words for §14.6, approved the same day:

> An `async:` block takes ownership of the value its body ends in.

## What follows from it

- `{ print("in"); b }.id`, `look(if ready: a else: b)` and
  `(opt ?? b).show()` leave `a`, `b` and `opt` usable. Law 5: access observes.
  Law 14: reading a field does not authorize destroying the value.
- `let c = { print("in"); b }` and `eat(if ready: a else: b)` give the binding
  away, as `let c = b` and `eat(b)` do. A later use is an error.
- The move the user of the result makes is an ordinary move. A field still
  needs `move` (§2.2, D32), a global is still never moved (D52), and a name
  bound by a pattern over a place still only observes it (§9.7).
- The rule is about handing on. A plain `with b as c:` or `with b as mut c:`
  binds `c` by `let` or `var` (§7.5), so it moves `b` as `let c = b` does.
- `let c = opt ?? b` takes. It gives `opt` away, and `b` when `opt` is `None`,
  as it does today. Law 1: nothing else can produce an owned value from `opt`,
  so the one possible meaning is supplied. A `match` the user writes is
  different: a pattern over a place only observes it, and taking needs
  `match move opt` (§9.7, D224). So the `match` that §10.4 defines `??` by
  behaves as `match move opt` when the result is taken and as `match opt` when
  it is looked at. `p.opt ?? b` still needs `move p.opt` (D32).
- A value made inside the expression, or held by a binding declared inside it,
  moves out as before.
- An `async:` block is not such an expression. Its result is a `Task`, and the
  task owns the value.

## Who decides, in the compiler

Law 3: the checker decides whether a binding is moved, once, where the result
is used. The lowering moves a binding only where the checker recorded the move.
A check on the lowered code reports any read of a named value after it was
given away; a report is a compiler bug.

## What it costs

Programs that use a binding after giving it away through one of these
expressions are refused. They were accepted before and read a value that was
gone.

Found on the way, and fixed as bugs under the existing rules, not by this
decision: `take2(b, b)` is accepted and destroys `b` twice, although §3.2a
evaluates arguments left to right; a view taken through `loop: break &b` or
`with 1 as n: &b` is not tracked; `(opt ?? b).id` empties `opt` although the
`match` §10.4 defines it by leaves `opt` alone.
