# Product Loops and Enum Iteration — Specification

> **Implemented and archived, 2026-12-11** (D280; #3900, #3912). The
> specification's words are §4.4b, §13.5, §13.5e, §13.6 and §30 of spec
> v7.107. One line is not built: what `--expand` prints (B.13), because that
> tool does not exist; it is recorded for `017-concise-oneliners.md`.

Two coupled features: a `for` header that lists several clauses and runs
every combination, and a trait, `Values`, through which a type's declared
values are a sequence a loop can run over.

```
enum Tier { Free | Pro | Enterprise }

for region in regions, tier in Tier:
    run_case(region, tier)
```

Targets: §13.5, §13.5e, §13.6, §4.4b, §11 (the prelude traits), §17.2,
§30.4 and §30.5.

## Decided while writing

Listed most doubtful first. Each is written into the text below as a rule.

1. **Mutating a collection a clause is iterating follows the single
   `for`, which depends on how the element is bound** (A.3 rule 8; revised
   in review). Run on main: over a `List[i32]` the loop variable is a
   value, and `for x in xs: xs.push(x)` runs three times and leaves six
   elements. Over a `List[str]`, and over a list of a type with a
   destructor, the loop variable is a live view and the mutation is
   refused with the existing diagnostic. Over a list of a resource type
   whose fields are plain bits the mutation is accepted today, because the
   loop copies the resource into the variable; §13.5 binds a view there (a
   resource is not `Copy`), so that is a defect of the same family as
   `266ed4d08`, and it is fixed with this feature.
2. **The compiler does not write the table and the impl as declarations.**
   I built that first (a constant and an `impl Values for E` written by the
   parser as source). Inside one program it works. At a package boundary it
   does not: the package's interface has no spelling for an impl nobody
   wrote, and a program that reads the enum from that interface writes a
   second copy. The mechanism specified here is that the checker answers
   `values()` for a qualifying type and code generation emits the table in
   each compiled unit that uses it (B.14, B.15). The surface is the ruled
   one: an ordinary trait, one static method, callable by users.
3. **A payload-free generic enum implements `Values`** (B.9). User code
   cannot have one constant per instantiation (F5), but the compiler's
   table is emitted per concrete type, so `Slot[i32]` and `Slot[str]` each
   get their own. Today `for s in Slot[i32]` crashes the compiler.
4. **A type that implements `Values` may not declare its own associated
   function named `values`** (ruled in review, replacing my first answer).
   It is an error saying the compiler provides it (B.3), so `for v in
   Tier` is always `Tier.values()` and `--expand` is always true. None
   exists in the tree (F6). Separately, a type with an associated function
   and a trait's static method of one name is an internal compiler error
   today ("invalid MIR before codegen: body index map mismatch"); that is
   fixed with this feature whatever the names are.
5. **Only the first clause of a product loop takes the index form** (`for
   i, x in xs`), as landed in #3900. A later clause written that way is
   refused with a message (A.8). An index on a later clause would be a
   position within one pass of that clause, which is rarely what is meant;
   `.enumerate()` says it where it is.
6. **No two variants share a discriminant**, so that case of B.6 does not
   arise: the compiler refuses the declaration today ("duplicate
   discriminant value 1", F7). The document says so instead of specifying
   an order for them.
7. **A composite flag is a variant with an explicit integer value** (`RW =
   3`); `RW = Read | Write` is not accepted today (F7). The loop yields it
   in its declared position. A defect found while establishing this: after
   `RW = 3` the next automatic flag is 6, not 4. It is outside this feature
   and is fixed on its own branch.
8. **A type parameter's bound is written where the parameter is declared**,
   which may be the `impl` header and not the function (B.4).
9. **`t in Tier` and `let x = Tier` get their own messages** (B.5). Today
   the first reports that `Tier` does not implement `Contains[Tier]`, and
   the second fails inside the compiler ("MIR lowering failed").
10. **`else` on a comprehension, and on `while`, `do`-`while` and `loop`,
   get messages** (A.4a); today each is a generic parse error.
11. **The document is in `docs/proposals/` again.** It was archived to
    `docs/completed/` by #3900 as done; it is not done.

## Decided while building

Under the D275 protocol, most doubtful first. Each is in the text below.

1. **`--expand` does not exist.** B.13 said what it shows. No such option
   is in the compiler; it is planned under `017-concise-oneliners.md`. The
   loop's rewrite is an ordinary call in the tree, which is what that tool
   will print, and the requirement is recorded here for it. There is no
   test of it in this change.
2. **A type's own function and a trait impl's static method of one name
   are refused at the declaration**, not made to coexist. They are one
   symbol with two bodies throughout the compiler; the refusal removes the
   internal error and rejects only programs that could not be compiled.
   The instance-method form (`extend T: fn f()` beside `impl Tr for T: fn
   f()`) still fails inside the compiler and is fixed on its own branch.
3. **A declared `Tier.values` is reported where the type's `values()` is
   used**, at the declaration. A plain function is judged when reached
   (D104), and nothing reaches this one.
4. **The C refusal says "a C integer type".** The checker cannot tell a C
   enum from another C integer typedef.
5. **`let x = Tier` and `t in Tier` are refused; a type passed to a
   compile-time function's `type` parameter is not.** That is the one place
   the language takes a type as a value.
6. **The consuming-clause message names no example variable.** The
   compiler cannot choose a sensible name in general.
7. **The cross-package case is covered by
   `behav_enum_variant_order_is_interface`**, which runs the loop in one
   package over an enum declared in another; there is no separate
   `behav_values_across_a_package`.

## Status

Decisions and whose word each is:

| Decision | Whose |
|---|---|
| `else` on a `for` runs when the loop body never ran; `while`, `do`-`while` and `loop` take no `else` | Eric, 2026-12-10 |
| A comprehension accepts the comma and a second `for` with one meaning; `with fmt` writes the comma | Eric, 2026-12-10 |
| The bound is an ordinary trait with one static method, implemented by the compiler, a hand-written impl refused; the method is user-callable; flags enums satisfy it; `for v in Color` and `for v in T` go through the same call | Eric, 2026-12-11 |
| The trait is `Values` and its method `values()` | delegated; decision log; veto by revert |
| A header may continue after a comma | delegated; decision log; veto by revert |
| `bool` implements `Values` | delegated; decision log; veto by revert |

Facts, each established by running it on main (`3e514abad`):

| | Fact |
|---|---|
| F1 | A refutable pattern in a single `for` skips the elements that do not match: `for Some(v) in [Some(1), None, Some(3)]` runs for 1 and 3. |
| F2 | A comprehension accepts one `if` after each clause, with either separator, and the two separators give the same result. `[… for x in a if p for y in b if q]` and `[… for x in a if p, y in b if q]` both run. Two `if`s after one clause are a parse error. A `for` statement accepts no `if` in its header: "expected ':' or '{' to introduce body". |
| F3 | A newline after a comma already continues a `for` header and a comprehension's clauses, at any indentation. A newline before a second `for` in a comprehension also parses. |
| F4 | Only `loop` yields a value: `break 7` inside a `for` is "break with a value is only valid for `loop`" (§13.5a). |
| F5 | A generic impl cannot have one constant per instantiation: a `const` in a generic function cannot name the type parameter ("unknown type 'T'"), and a slice of a literal there is a view into a temporary. A module constant of one concrete instantiation (`[Slot[i32]; 2]`) works. |
| F6 | No enum in the tree has a method or associated function named `values`. No type is named `Values`. Two instance methods are named `values`: `BTreeMap.values()` and `HashMap.values()`. |
| F7 | Two variants cannot share a discriminant: "duplicate discriminant value 1". A flags enum can declare a composite by value (`RW = 3`); the `|` spelling is "expected integer literal for discriminant value". |
| F8 | A C enum from `c_import` is the integer type `i32` and its enumerators are integer constants: `let c: Color = 5` is accepted and `Color.name()` is `i32`. |
| F9 | Compile-time evaluation cannot call a function that returns a slice of a module-level constant: "comptime slicing is supported on str only". |
| F10 | A program with 100 unused four-variant enums is 319,344 bytes against 319,328 without them on main (16 bytes). With a table generated for every enum (the parser-written form of item 2 above), both are 319,280 bytes: the unused tables are not in the binary. |
| F11 | Merged: `7e46fac70` product clauses in loops and comprehensions, an enum iterable by name (D279); `6fde1bcd2` qualified names, guide, example, scenario; `b7b82654a` `else` on a `for` specified, nested, and on a product loop; `266ed4d08` a value that is not Copy is moved once (the ownership rule of A.3 rule 4); `659ce3c55` a module-level array is sliced by its type; `e84fe7f6e` an enum with no variants is iterable; `1fe94a820` `fields()` and `variants()` refused in run-time code. Not merged: everything in Part B that names `Values`. |

What exists and what this document changes: Part A is merged except the
items marked **new** in A.4a, A.5 and A.8. Part B's loop over an enum's
name is merged with a mechanism this document removes (a per-variant list
built at each loop); `Values`, `values()`, the loop over a type parameter,
`bool`, generic enums and compile-time use are not built.

---

## Part A — Product clauses

### A.1 Motivation

Iterating a cartesian product is common: every rule against every input,
every region against every tier, every combination of a handful of flags.
Written as nested loops it costs one indentation level per dimension:

```
for own in [false, true]:
    for xb in [false, true]:
        for yb in [false, true]:
            for o in [false, true]:
                table.push(entry(own, xb, yb, o))
```

The nesting carries no information. It is one loop over four dimensions,
and the indentation hides that.

### A.2 What it looks like

```
for own in bool, xb in bool, yb in bool, o in bool:
    table.push(entry(own, xb, yb, o))

for region in regions, tier in Tier, retries in 0..=3:
    run_case(region, tier, retries)

for user in users, order in user.orders:      // a later clause may use earlier variables
    audit(user.id, order)
```

Each clause is an ordinary `for` clause: any pattern, any iterable, any
element type. Nothing about the clauses has to match.

### A.3 Semantics

A product loop is defined by its expansion into nested loops:

```
for p1 in e1, p2 in e2, ..., pn in en:
    body
```

means

```
for p1 in e1:
    for p2 in e2:
        ...
            for pn in en:
                body
```

except for `break`, `continue` and `else` (A.4, A.4a). Every rule below
follows from the expansion.

1. **Order.** The first clause is the outermost loop. The last varies
   fastest.
2. **Evaluation.** Clause *k*'s iterable is evaluated each time the loop
   reaches clause *k*: once for the first clause, and once per element of
   clause *k−1* for the others. A clause may therefore use the variables of
   earlier clauses.
3. **Implicit iteration** is §13.5's, per clause (D273). A value that is an
   `Iter` (or a `Gen` or a `Receiver`) is used directly. Otherwise its
   shared view's `IntoIter` is used: the collection is observed and never
   consumed, including when the expression is a temporary. Each clause's
   variable is bound by the §13.5 element binding rule: a plain-bits
   element binds by value, any other binds as a shared view.
4. **Ownership.** Each clause follows the ordinary `for` rules (§13.5,
   D44). A clause other than the first whose iterable consumes a binding
   from outside the loop (an iterator value, `move xs`, `.into_iter()`)
   would consume it again on every pass of the clause before it, and is
   refused as a move inside a loop. The refusal covers every type that is
   not `Copy`, including a resource type whose fields are all plain bits:
   before `266ed4d08` only a type with a destructor was caught.
5. **Patterns.** A refutable pattern in a clause skips the elements of that
   clause that do not match, as a single `for` does (F1), and the clause
   goes on to its next element.
6. **Scope.** A clause's variables are in scope in later clauses and in the
   body. Names are distinct across clauses (§29.8).
7. **Empty clauses.** If a clause yields no element on a pass, the body
   does not run for that pass.
8. **Mutation.** Whether the body may change a collection a clause is
   iterating is the single `for`'s rule, and it follows the element
   binding (§13.5):
   - a plain-bits element is bound by value. The clause observes the
     collection as it stood when the clause began (§2.3, D120), and the
     body may change it: `for x in xs: xs.push(x)` over three integers
     leaves six;
   - any other element (`str`, a collection, a type with a destructor, a
     resource type) is bound as a view into the collection, and changing
     the collection while that view is live is refused: "cannot mutate
     `names` while `n` is a live view into it", with the note "the loop
     reads `names` again on its next iteration; collect the changes and
     apply them after the loop".
   A later clause is evaluated again on each pass of the clause before it,
   so where the mutation is permitted it sees the change: `for x in 0..2,
   y in xs: xs.push(y)` over three integers leaves twelve.
9. **The index form.** The first clause may be written `for i, x in xs`. A
   later clause may not (A.8). The index of the first clause counts the
   passes of the outermost loop, which is one number for the whole
   statement. An index on a later clause would start again at zero on
   every pass of the clause before it: it is a position inside one pass,
   not a count of anything the loop as a whole does, and `ys.enumerate()`
   with a tuple pattern says that where it is meant.

### A.4 Control flow

A product loop is one loop, not *n*:

- `break` leaves the whole product loop.
- `continue` goes to the next combination: the next element of the last
  clause, and onward to the earlier clauses when it is exhausted.
- A label names the whole loop. A label is a tick and a name written
  before `for`, with no colon (§30: `LABEL := "'" IDENT`): `'grid for x in
  xs, y in ys:`. `break 'grid` leaves it and
  `continue 'grid` goes to its next combination, from any depth inside it.
- To leave some dimensions and not others, the loops are written nested.
- A `for` does not yield a value (F4), and neither does a product loop:
  `break value` inside one is the §13.5a error it is in any `for`.

This is where the product form is not an abbreviation of the nested form.
If `break` left only the innermost dimension, the header would look like
one loop and behave like several.

### A.4a `else`

On a single `for`, the `else` body runs when the loop's body never ran. On
a product loop it is the same, with the whole product as the loop:

| Case | `else` runs |
|---|---|
| Any source is empty | yes |
| A dependent source is empty for every value of the earlier variable | yes |
| A dependent source is empty for only some values, and a combination ran | no |
| A refutable pattern skips every element | yes |
| The body ran and its first pass ended in `break` or `continue` | no: the body ran |

`else` belongs to `for` alone. **New:** each of these is an error with its
own message.

- A comprehension: "a comprehension takes no `else`: it yields the empty
  collection when no element is produced (§13.6)".
- `while`: "`while` takes no `else`; `else` after a loop belongs to `for`,
  where it runs when the body never ran (§13.5)". The same sentence names
  `do`-`while` and `loop` for those.

### A.5 Comprehensions

A comprehension takes product clauses, in every form: a list (`[e for …]`),
a map (`[k: v for …]`), and any target chosen by the demand through
`FromIter`.

```
[entry(own, xb, yb, o) for own in bool, xb in bool, yb in bool, o in bool]

[(r, t) for r in regions, t in Tier if allowed(r, t)]
```

A later clause is introduced by a comma or by a second `for`. The two mean
the same, including a later source that depends on an earlier variable, and
`with fmt` writes the comma.

**Filters.** Each clause may be followed by one `if`, and the comma form
accepts exactly the placements the two-`for` form accepts (F2). A filter
after clause *k* is tested once per element of clause *k* and may use the
variables of clauses 1 to *k*; a combination that fails it is skipped, and
the later clauses are not evaluated for it. Two `if`s after one clause are
refused; the conditions are joined with `and`.

**No filter on the statement.** **New message:** `for x in xs, y in ys if
c:` is "a `for` header takes no `if`; write the condition in the body: `if
c: …` (§13.5)". The same message is given for a single `for`.

### A.6 Syntax

```
FOR_STMT      := [ LABEL ] 'for' FIRST_CLAUSE { ',' FOR_CLAUSE } BODY [ 'else' BODY ]
FIRST_CLAUSE  := [ IDENT ',' ] PATTERN 'in' EXPR
FOR_CLAUSE    := PATTERN 'in' EXPR

COMPREHENSION := '[' EXPR COMP_CLAUSES ']'
              | '[' EXPR ':' EXPR COMP_CLAUSES ']'
COMP_CLAUSES  := 'for' COMP_CLAUSE { ( ',' | 'for' ) COMP_CLAUSE }
COMP_CLAUSE   := PATTERN 'in' EXPR [ 'if' EXPR ]
```

A top-level comma ends a clause's iterable. With has no unparenthesized
tuple expression and tuple patterns are parenthesized (§30.6), so an
iterable that needs a top-level comma is written in parentheses.

**Line breaks.** A newline after a comma continues a `for` header and a
comprehension's clauses. This is the existing rule (F3), stated here.
`with fmt` puts one clause per line when the header does not fit the line
width, and indents continuation clauses one level deeper than the body, so
a clause is never read as the body's first statement:

```
for region in regions,
        tier in Tier,
        retries in 0..=3:
    run_case(region, tier, retries)
```

### A.7 Lowering

The nested loops of A.3 with the control-flow targets of A.4. No iterator
object, tuple or allocation is introduced; a product loop over ranges and
arrays compiles to the code the hand-written nested loops compile to.

### A.8 Diagnostics

| Case | Message |
|---|---|
| A consuming later clause | "clause 2 (`y in it`) consumes `it`, and runs again for every element of clause 1; collect it before the loop, or iterate a view (§13.5e)" |
| A name bound by two clauses | "clause 2 binds `x`, which clause 1 already binds; the clauses of one `for` share a scope (§29.8)" |
| The index form on a later clause (**new**) | "only the first clause of a `for` takes an index (`for i, x in xs`); write `y in ys.enumerate()` with a tuple pattern here (§13.5e)" |
| An `if` in a `for` header (**new**) | as A.5 |
| `else` where it does not belong (**new**) | as A.4a |
| `break value` | the §13.5a message, unchanged |

`break` and `continue` in a product loop are not diagnosed: A.4 is their
meaning.

---

## Part B — Enum iteration

### B.1 Motivation

A program that wants every value of an enum writes the list by hand:

```
let tiers = [Tier.Free, Tier.Pro, Tier.Enterprise]
```

The compiler already knows that list, and the hand-written one goes stale
the moment a variant is added: the loop still compiles and skips the new
value.

### B.2 What it looks like

```
enum Tier { Free | Pro | Enterprise }

for tier in Tier:
    print(tier)                     // Free, Pro, Enterprise

let n = Tier.values().len()         // 3

fn names[T: Values + Display]() -> List[str]:
    [f"{v}" for v in T]

for region in regions, tier in Tier:
    run_case(region, tier)
```

### B.3 The trait

```
pub trait Values:
    fn values() -> []Self
```

It is declared in `std.traits` and is in the prelude. `values()` returns a
slice of a constant table that holds the type's declared values in
declaration order. The slice views a constant: it may be kept for the life
of the program, and calling `values()` allocates nothing.

**Who implements it.** The compiler, for:

- every enum none of whose variants carries a payload, generic or not
  (B.9);
- `bool`, which yields `false` then `true`.

No other built-in type implements it. A hand-written impl is refused,
whatever the type: "`Values` cannot be implemented by hand for `Pair`: the
compiler implements it for every enum none of whose variants carries a
payload and for `bool`, and for nothing else (§4.4b)".

A type that implements `Values` may not declare an associated function
named `values`: "`Tier` implements `Values`, so `Tier.values()` is
provided by the compiler and cannot be declared; give this function
another name (§4.4b)". An instance method named `values` is not refused:
it is called on a value, never on the type.

### B.4 The loop

A type name in the iterable position of a `for` clause or a comprehension
clause means a loop over that type's `Values` impl: `for v in Tier` is `for
v in Tier.values()`.

1. **One mechanism.** The loop is that call and nothing else. The
   per-variant list that #3900 built at each loop is removed.
2. **It is always that call.** A type that implements `Values` cannot
   declare an associated function named `values` of its own (B.3), so
   `Tier.values()` has one meaning. A trait of the program's own named
   `Values` does not change it: the loop means std's trait.
3. **Names resolve normally.** An alias of a qualifying type and a
   module-qualified name (`for t in billing.Tier`) are that type. A local
   binding of the same name is a value and wins, as everywhere.
4. **A type parameter** needs the written bound: `fn every[T: Values]()`
   may write `for v in T`. Without it: "the type parameter `T` is iterated,
   so it needs the bound `T: Values` (§4.4b)". The bound is written where
   the parameter is declared, the function or the `impl` header. Most
   operations on a type parameter need no declared bound because the body
   is checked at each instantiation and the caller sees the failure there
   (§11.2). This one is declared because it is a promise to a reader who
   cannot see the body: whether a function runs once per value of the type
   it is given is part of what it does, and a caller passing a type with a
   payload variant should be refused at the call by the signature, not by a
   line inside the callee.
5. **Element type.** The type itself, by value: its values are plain bits.

### B.5 Direct use, and what a type name is not

`Tier.values()` is ordinary surface: a count is `Tier.values().len()`, a
pipeline is `Tier.values() |> filter(…)`.

A type name is not a value anywhere else.

- `let x = Tier`: "`Tier` is a type, not a value; its values are
  `Tier.values()` (§4.4b)". The same message serves every other value
  position, and for a type that does not implement `Values` it ends after
  "not a value".
- `t in Tier` as a membership test is not defined: "`in` tests membership
  in a value, and `Tier` is a type; every `Tier` is one of its values, so
  there is nothing to test. For a subset write `t in [Tier.Free,
  Tier.Pro]` (§4.4b)".

### B.6 Which values

- **Declaration order**, never value order: `enum Odd: i32 { Big = 9,
  Small = 1, Mid = 5 }` yields 9, 1, 5.
- **A discriminant enum** (§4.4a) yields its variants, not the integer
  range they span.
- **No two variants share a discriminant**; the declaration is refused
  (F7).
- **A flags enum** yields every declared variant in declaration order, a
  composite declared by value included: `@[flags] enum Perm: u8 { Read,
  Write, RW = 3 }` yields 1, 2, 3. For a flags enum these are the named
  flags and not every value of the type: `Read | Write` is a `Perm` whether
  or not a variant names it, and a loop over `Perm` does not produce the
  combinations.
- **An enum with no variants** yields the empty slice, and a loop's `else`
  runs.

### B.7 What does not implement it

Each is refused with a message; none is deferred.

- **An enum with a payload variant**: "`Shape` does not implement
  `Values`: its variant `Circle` carries a payload, so the enum has no
  finite list of declared values (§4.4b)". The first payload variant in
  declaration order is named. This holds when the payload is itself finite
  (`bool`, another payload-free enum): the values of `Shape` are then
  combinations, not declarations, and a product loop over the parts writes
  that.
- **A C enum** from `c_import` is an integer type with constants (F8), not
  a With enum: "`Color` is a C type, an `i32`; a C integer type does not
  implement `Values`, since any integer may be a value of it (§16)".
- **Any other type** in the iterable position: "`i32` is a type, not a
  value to iterate; a type name is iterable when the type implements
  `Values` (§4.4b)".

### B.8 Consequences to state in §4.4

- **Variant order is part of a public enum's interface.** Reordering the
  variants of an exported enum changes what `values()` yields. It is an
  interface change and stays in the bundle fingerprint and the interface
  digest.
- **Adding a variant extends every loop over the type.** This sits beside
  the rule that adding a variant breaks a non-exhaustive `match`: both are
  the compiler keeping code that enumerates an enum complete.

### B.9 Generic enums

A payload-free generic enum implements `Values` for each instantiation:
`enum Slot[T] { Empty, Full }` gives `Slot[i32].values()` and `for s in
Slot[str]`. User code cannot express one constant per instantiation (F5).
The compiler can: the table belongs to a concrete type and is emitted when
that type's `values()` is used (B.15), so each instantiation has its own.

### B.10 Compile-time use

`values()` is callable in compile-time code, and so is a loop over a type
name. Across a package boundary it follows D227: reflection answered by
the compiler is outside the `comptime fn` rule, and `values()` is answered
by the compiler. A user function that returns a slice of a module-level
constant fails at compile time today (F9); making the evaluator slice an
array is part of this feature.

### B.11 `variants()` and `values()`

Both exist and differ:

| | When | Gives |
|---|---|---|
| `T.variants()` (§17.2) | compile time | a description of each variant: its name and payload types, for any enum |
| `T.values()` | run time and compile time | the values themselves, for a type that implements `Values` |

`Dir.variants()` in run-time code is an error: "`Dir.variants()` is a
compile-time description and has no run-time form; for the values of `Dir`
write `Dir.values()` (§17.2, §4.4b)". The last clause is omitted for an
enum with a payload variant.

### B.12 Cost

A program that never uses a type's `values()` pays nothing for that type's
table: no bytes in the binary and no work at start. This is a requirement
with a test (`behav_values_unused_enums_cost_nothing`): a program with 100
unused payload-free enums is byte-for-byte the size of the same program
without them, allowing the 16 bytes main shows today for the declarations
themselves (F10).

### B.13 What the user sees of the generated parts

Nothing the compiler writes appears as the user's code.

- The loop's iterable is the call `Tier.values()` in the tree, with no
  table and no impl beside it. `--expand`, when it exists
  (`017-concise-oneliners.md`), prints that.
- No diagnostic points into generated text; a diagnostic about a loop
  points at the type name in the loop.
- A package interface records the enum and nothing about `Values`: an
  importing program derives the impl from the enum's declaration, as the
  declaring package does. Variant order is in the interface digest (B.8).

### B.14 Mechanism

The trait is an ordinary declaration. Three things are the compiler's.

1. **The impl.** The checker treats a qualifying type as implementing
   `Values`: it satisfies the bound, and `T.values()` on it has type `[]T`.
   A type that does not qualify fails the bound and the call with the
   message of B.7.
2. **The table.** Code generation emits, in each compiled unit that calls
   a type's `values()`, one constant array of that type's values with
   internal linkage, and the call is the slice of it. A unit that never
   calls it emits nothing.
3. **The loop.** The type name in the iterable position is rewritten to
   the call before the tree is frozen, once, the same in every
   instantiation of a generic body.

### B.15 Lowering and measurements

`for v in Tier` is a loop over a slice of a constant table: a pointer, a
length, and a load per element. Nothing is allocated; `[t for t in Tier]`
allocates only the list it builds.

Measured at `-O1`, 20 million passes over a four-variant enum:

| How the values are produced | Time |
|---|---|
| A counted loop written by hand | 11 ms |
| A slice of a constant table (this design) | 17 ms |
| The form #3900 built (a list of variants made at each loop) | 109 ms |
| `values()` returning a `List` | 710 ms |

---

## Interaction between the parts

The two features are independent and compose without special cases:

```
enum Rule { Xor | East }

for rule in Rule, xb in bool, yb in bool, o in bool:
    check(rule, xb, yb, o)
```

## Boundaries

- Lockstep iteration is `zip`. A product clause is never zip: each variable
  sits beside its own iterable.
- An ordinal for a variant is not part of this feature.
- A product as an iterator value is not part of this feature.
- A product loop runs in order on one thread.

## Mission fit

**Law 1, the compiler never asks for what it already knows.** *Does this
make the programmer state something the compiler can establish, or
something with no consequence?* The list of an enum's variants is
established by its declaration, and the nesting of a product is established
by its header. Both are removed. The bound `T: Values` is kept because it
has a consequence (Law 6).

**Law 6, the signature is the contract.** *Is the programmer promising
something to a reader who cannot see the body? Then spell it. Otherwise
never.* Yes for a type parameter: that the function enumerates its type is
a promise to the caller, so `T: Values` is written. No for `for v in Tier`
in a body: nothing is promised to anyone, so nothing is written.

**Law 4, a fact is inferred only when being wrong cannot create
unsafety.** *What happens if this inference is wrong?* The compiler infers
the impl only from the declaration, for types whose every value is a
declared variant or a flag. A C enum, whose values the declaration does not
bound, is refused; nothing here can produce a value that is no variant.

**Law 5, observing is not owning.** *Does this operation create an owner
the type system does not know about?* No. A clause observes its collection;
a clause that would consume a binding once per pass is refused; `values()`
is a view of a constant.

**Law 3, one owner per fact.** *If deleting this downstream code could
change which programs are accepted, the boundary is wrong.* The checker
alone decides which types implement `Values`. Code generation emits a table
for a type the checker accepted; deleting that code changes no verdict.

**Law 7, fail loudly or do the work.** *Did I make the success condition
true by doing the work, or by redefining it?* Every case that is not
supported is an error with a message naming the reason (A.8, B.5, B.7).
Today three of them fail inside the compiler; those are fixed, not
documented.

**Law 9, delete the old route once the better one exists.** *Is this route
still the unique way to say something, or a habit?* The per-variant list of
#3900 is removed when the call exists. The two comprehension separators are
one meaning with one formatter spelling, by Eric's ruling.

**Law 10, the mission is tested.** *What program would fail if this rule
were quietly lost?* The tests below, each shown failing before the change
it guards.

**Law 11, the compiler guarantees safety, not correctness of intent.** *Is
this needed to keep a guarantee, or does it only protect the programmer
from themselves?* Changing a collection while a clause iterates it is
refused exactly where it would invalidate a live view (A.3 rule 8), which
is a memory guarantee, and permitted where the loop variable is a value,
where refusing it would only police intent. `break` in a product loop is
not diagnosed.

**Law 13, meaning belongs to the compiler; presentation to the
formatter.** *Does this change what the program means, or only how it
looks?* The comma against a second `for`, and where a long header breaks,
are presentation: the compiler accepts every form and `with fmt` chooses.

## Tests

Each is shown failing first where it guards a change. Tests that exist are
marked (exists) and are kept or extended.

**Product clauses**
- `behav_product_for_clauses` (exists): order, dependent source, patterns.
- `behav_product_for_each_source_empty`: the first, a middle and the last
  source empty in turn.
- `behav_product_for_break_continue_label`: `break`, `continue`, `break
  'l` and `continue 'l` from a nested block.
- `behav_product_for_mutates_iterated_collection`: A.3 rule 8 for a
  plain-bits element, both the observed clause and a re-evaluated later
  clause.
- `err_product_for_mutates_collection_under_live_view`: a `List[str]`, a
  list of a type with a destructor, and a list of a plain-field resource
  type, each in a first and in a later clause.
- `err_for_mutates_list_of_plain_resource`: the single `for`, which
  accepts it today.
- `err_product_for_consuming_inner_clause` (exists): a `Drop` type.
- `err_product_for_consuming_inner_clause_plain_resource`: a resource type
  with only plain fields.
- `err_product_for_repeated_name` (exists): the message names both clauses.
- `err_product_for_index_on_later_clause`.
- `err_product_for_break_in_closure` (exists).
- `err_for_header_if`: a single `for` and a product loop.

**`else`**
- `behav_for_else` (exists), `behav_product_for_else` (exists) and
  `behav_for_else_cases`, one case per row of A.4a: a source empty; a dependent source empty
  every time; a dependent source empty for some values; a refutable pattern
  that skips every element; `break` on the first pass; `continue` on the
  first pass.
- `err_else_on_comprehension`, `err_else_on_while`,
  `err_else_on_do_while`, `err_else_on_loop`.

**Comprehensions and the formatter**
- `behav_comprehension_product_separators`: the comma and a second `for`
  give the same result in list, map and `FromIter`-demanded forms, with an
  `if` after each clause.
- `behav_fmt_comprehension_clauses_by_comma` (exists): convergence on the
  comma.
- `behav_for_header_continues_after_comma`: a header broken after a comma.
- `behav_fmt_long_for_header`: one clause per line, continuation clauses
  one level deeper than the body, and idempotent.

**`Values`**
- `behav_values_plain_enum`, `behav_values_explicit_value_enum`
  (declaration order), `behav_values_flags_enum_with_composite`,
  `behav_values_empty_enum` (with a loop's `else`),
  `behav_values_module_qualified_enum`, `behav_values_alias`,
  `behav_values_bool`, `behav_values_generic_enum`.
- `behav_values_type_parameter_with_bound`: a function and an `impl`
  header.
- `err_values_type_parameter_without_bound`.
- `err_values_impl_by_hand` (a struct) and
  `err_values_impl_by_hand_for_an_enum`.
- `err_values_declared_on_a_type_that_implements_values`.
- `err_own_function_and_trait_method_of_one_name`: the internal error,
  for a name other than `values`.
- `behav_values_beside_a_user_trait_named_values`.
- `behav_values_direct_use`: `len()`, a pipeline, a kept slice.
- `err_values_payload_enum`, `err_values_payload_enum_finite_payload`,
  `err_values_c_enum`, `err_values_other_type`.
- `err_type_name_is_not_a_value`, `err_in_type_name_membership`.
- `err_type_variants_at_run_time` (exists): the message names `values()`.
- `behav_values_at_compile_time`: `values()` and a loop in a `comptime`
  block, and across a package boundary.
- `behav_comptime_slice_of_module_constant`: the F9 case.
- `behav_enum_variant_order_is_interface` (exists): reordering changes the
  interface digest and what the importer's loop yields.
- `behav_values_unused_enums_cost_nothing`: B.12.
