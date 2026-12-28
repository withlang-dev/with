# D297 — Main does not move a top-level binding that a function in the file names

**Laws:** 4, 5 (`docs/mission.md`).

**Date:** 2026-12-27. **Status:** ruled by Eric ("yes to both"), with the exact
words of §29.15. Extends D184. Applies to plain scripts; an interactive session
keeps its own rules (D286, D296).

## The question

A script's function captures a top-level binding (D184). Main could still move
that binding away. The function then read a value that was gone, and the value
was destroyed twice: once by its new owner and once at the end of main.

## The ruling

> Main does not move a top-level binding that a function in the file names.

The order of the statements does not matter. `show()` followed by `eat(b)` is
refused when `show` names `b`, although nothing reads `b` afterwards.

## Why not refuse only the moves that go wrong

Earlier designs tried. They had to find every way a function can still run after
the move: a direct call, a function value, a closure, a trait object, a
generator, a task, a destructor, `defer`. Review kept finding ways they had
missed. The rule needs none of that. It is the rule module globals already have
(D52): a place that functions read by name always holds a value.

## What it costs

Some programs that work are refused. The user passes the binding to the function
as a parameter, or moves a clone. The compiler's move report, run on 80 existing
scripts whose functions share a name with a top-level binding, found none that
hands such a binding to a function that takes it. Moves of the form `let c = b`
and the samples inside the docs were not counted.

Strings, lists of values and structs of values copy, so the rule does not touch them.

A closure written in main that would move the binding is refused even if nothing
calls it. The rule is about what main says, not about what runs.

Moving one field out (`eat(move p.left)`) is not covered. The binding keeps its
value and the field is left empty (§2.2, D82).

## The five cases

In the same answer Eric ruled that every safety check must pass five cases as a
required build check: the function is reached through a parameter, a closure, a
struct field or a trait object, and a later cell supplies the bad one. He sees
the design of that build check before it is built. When a check cannot pass a
case without listing forms in other functions, the guarantee belongs in the
signature or in a check at run time.
