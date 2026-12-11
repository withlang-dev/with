# D279 — Product clauses, and iterating an enum by name

- **Date:** 2026-12-10
- **Status:** Ruled by Eric. He put the design in v0.17 ("this is critical. add it to 017"), ruled its one open question, and said "fully implement" it the same day. The specification's words (§13.5e, §13.6, §4.4b, §30) are drafted from the design and are his to amend.
- **Amends:** §13.5, §13.6, §4.4, §30.

## Decision

1. **Product clauses.** `for a in xs, b in ys: body` runs the body for every combination, as the nested loops would: the last clause varies fastest, and a later clause may use an earlier clause's variables.
2. **One loop.** A product loop is one loop to its body. `break` leaves all of it, `continue` goes to the next combination, and a label names the whole loop. To leave some dimensions and not others, the loops are written nested.
3. **Comprehensions** accept a later clause by a comma or by a second `for`, with the same meaning (the ruling on the design's open question). `with fmt` converges on the comma, the form the statement uses.
4. **Enum iteration.** In the iterable position of a clause, the name of an enum none of whose variants carries a payload is the sequence of its values in declaration order. A payload variant, a type parameter and any other type there are errors.

5. **`else` on a `for`** runs when the loop's body never ran. That is what the compiler already did; the specification did not mention it, and one program in the tree used it. Eric ruled to keep that meaning and not Python's "finished without `break`", which is widely misread. On a product loop it runs when the product yielded no combination. `while … else` stays a parse error.

## What the others do

Python, Haskell and Scala write a second generator in a comprehension with a second `for` or a comma and have no product form for the statement. Kotlin and Swift list an enum's values through a member (`entries`, `allCases`). Rust has neither without a crate. None gives the statement a product header.

## Mission fit

**Law 1.** *Test: does this make the programmer state something the compiler can establish, or something with no consequence?* A test matrix written as four nested loops states an indentation and three extra headers that carry nothing: the shape is the list of sources. An enum's values written out as a list restate its declaration.

**Law 9.** *Test: is this route still the unique way to say something, or a habit?* A comprehension now has two spellings of a later clause, the comma and a second `for`. The second `for` is the habit; it stays accepted so existing code compiles, and the formatter rewrites it, so the tree converges on one.

**Law 11.** *Test: is this needed to keep a guarantee, or does it only protect the programmer from themselves?* `break` leaving the whole product loop keeps no guarantee either way; it follows what the header shows, one loop. Nested loops remain for the other meaning.

## What was built

- The parser builds the nested loops. A bare `break` in the body is given the outermost loop's label and `continue 'l` the innermost's, each made only when used; a closure's body is outside the loop.
- A loop over an enum's name becomes a loop over the list of its variants. The list is prepared before the syntax tree is frozen and selected by the checker, which knows the type and the scope: a binding of the same name is a value and wins.
- The formatter rewrites a second `for` in a comprehension to a comma.
- `else` on a product loop, and a fix found on the way: one `for … else` inside another was refused, because both loops' hidden flags had one name.

## Not in this version

- A bound for iterating a type parameter. Ruled the same day: a trait the compiler implements, `Variants`, closed to hand-written impls. It is its own change.

## Prediction

Eric keeps it as landed.
