# D262 — A bare call with more arguments than any method of that name takes is not the member (delegated; #727)

- **Date:** 2026-11-29
- **Status:** Delegated under D237 (mission-settled). Amends D260's words in §9.5 (spec v7.100). Veto by revert.
- **Issue:** #727

## Context

D260 put a receiver's methods in scope by bare name and had a member shadow a prelude name silently, with a helpful error "when a bare call resolves to a member and does not type-check, and a prelude function of that name would". Implemented as written, the first build of the compiler's own tree met that error in the commonest shape there is: `drop(x)` inside a method of a type that implements `Drop`.

What the builds reported before the rule changed, fixing one site at a time:

- seven `drop(x)` calls in a type that has `drop()`: five in `lib/std` (`box.with`, `rc.with` twice, `collections.with` twice) and two in the compiler (`AstPool.drop`, `InternPool.drop`);
- two calls of a module function from the method of its name, which D260 made a both-names error (`Command.run()` calling `run(args)` in `std.process`; one in the compiler);
- then, with those fixed, the gate: five more `drop(x)` errors, three calls of `new_build(pkg)` in the build layer beside a method `new_build()`, and `Mutex.drop` reaching MIR as an internal error.

A text search finds 25 bare `drop(` calls in `lib/std` in all, and the facade renderer writes `drop(facade_cbox)` into the methods of the resources it renders, for every C library. How many of the 25 sit in a type with `drop()` was not counted.

Each would have become `builtins.drop(x)` or a qualified name, in the standard library, in generated facades, and in any user type with a `Drop` impl.

## Decision

1. **A bare call that passes more arguments than any method of that name takes is not a call of the member.** The name resolves as if the receiver had no such method: to the module's function, an explicit import, or the prelude's. `drop(x)` in a type that has `drop()` is the prelude's `drop`. A call the method *could* take by count is the method, as D260 says, and its collision and shadowing rules are unchanged.
2. **The function a pipeline names is no bare use of a member.** `self.iter() |> enumerate()` in `List.enumerate` finds `enumerate` from the value piped into it, as §5 defines the pipeline; it is not `self.enumerate(...)`.

The count is the whole test: no types, no overload resolution. Fewer arguments than a method requires is still that method (and its arity error).

## Mission fit (D237)

- **Law 1.** *Test: when one meaning is forced, did the programmer still have to write it?* A method of no parameters cannot be what `drop(x)` calls. One meaning is forced; `builtins.` there is a character the program has already determined.
- **Law 2.** *Test: when two remain, does the spelling the programmer writes read as a guardrail?* Where the count fits the method, two meanings can remain, and D260's spellings (`self.name()`, `builtins.name`, the qualified name) are the guardrail. Nothing there changes.
- **Law 12.** *Test: does the diagnostic say what to write?* Under D260 alone, in a generic type, the mistaken reading surfaced as receiver-effect errors ("mut receiver is too weak") and then an internal MIR error, because a generic body's argument count was checked late. The rule removes the case rather than explaining it.

## What it costs

A reader can no longer tell from the name alone that `drop(x)` in a method is not the method; the argument list tells them. A programmer who meant the method and passed too many arguments gets the other function's error, or an undefined name, instead of an arity error on the method.

## Implementation notes

`AstPool.resolve_receiver_field_names` records, for each type, the most arguments any method of a name takes, and leaves a bare call with more alone. Pipeline targets are left alone. Fixture: `test/behavior/behav_d262_overfull_bare_call_is_not_the_member.with`.

One gap is recorded in §9.5's status note: where two types of the package share a name, a method declared outside its type's file reaches that type's members only through `self.`, because which type the method's file means is decided after this pass.