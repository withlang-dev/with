# D280 — `Values`, and the product-loop specification completed

- **Date:** 2026-12-11
- **Status:** Ruled by Eric in review of `docs/proposals/017-product-loops-and-enum-iteration.md` ("approved with three changes"), and built under the D275 protocol. The specification's words (§4.4b, §13.5, §13.5e, §13.6, §30) are drafted from that document and are his to amend.
- **Amends:** §4.4b, §13.5, §13.5e, §13.6, §30. Replaces D279's mechanism for iterating an enum.

## Decision

Eric's rulings:

1. `else` on a `for` runs when the loop body never ran. `while`, `do`-`while` and `loop` take no `else`.
2. A comprehension accepts the comma and a second `for` with one meaning; `with fmt` writes the comma.
3. The bound for iterating a type is an ordinary trait with one static method, implemented by the compiler; a hand-written impl is refused; the method is user-callable; flags enums satisfy it; `for v in Color` and `for v in T` go through the same call.
4. A type that implements `Values` may not declare its own associated function named `values`.
5. Changing a collection a clause is iterating is permitted exactly where a single `for` permits it, which follows the element binding.

Delegated, veto by revert:

6. The trait is `Values` and its method `values()`.
7. A header may continue after a comma.
8. `bool` implements `Values`.

Decided while writing and building, each recorded in the specification document: the compiler answers the bound and the call and emits the table where it is used, writing no declarations; a payload-free generic enum implements `Values` per instantiation; only the first clause takes the index form; a type's own function and a trait impl's static method of one name are refused at the declaration; the C refusal says "a C integer type"; `--expand` does not exist and its line is recorded for the one-liners work.

## Why

The list of an enum's variants is a fact the compiler has (Law 1). A type parameter's bound is written because enumeration is a promise to the caller (Law 6). The impl is inferred only where every value of the type is a declaration (Law 4). One mechanism replaces the per-loop list (Law 9).
