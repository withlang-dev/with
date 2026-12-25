# D293 — A variable declared without a value holds zero when zero is a value of its type, and otherwise has no value until it is assigned

**Laws:** 4, 11, 14 (`docs/mission.md`).

Delegated under D237, 2026-12-25 (#4040). Eric vetoes by revert.

## The question

`var x: T` with no initializer gave a zeroed `T` for every `T`, and safe code
could use it. Found while reproducing a review claim about the Jupyter
session (`017-jupyter.md` §6A.6, item B5); an ordinary compiled program did
the same, so the question is the language's.

```
type Point { x: i64 }
fn main:
    var b: Box[Point]
    print(b.x)              // exit 133, no message, no `unsafe` written
```

```
type Guard { id: i64 }
impl Drop for Guard:
    move fn drop(): print(f"drop {id}")
fn main:
    var late: Guard
    late = Guard { id: 4 }  // printed `drop 0`: a destructor ran on a value
    print(late.id)          // the program never made
```

```
use std.collections.HashMap
fn main:
    var m: HashMap[str, i32]
    m.insert("a", 1)        // exit 139
```

And what works and is relied on: `var n: i64` then `n += 1`;
`var words: List[str]` then `words.push("a")`.

## What the others do

- Rust: a declaration without a value is unassigned; a read before definite
  assignment is an error for every type, and the first assignment drops
  nothing.
- Swift: the same for `var x: T`; `var x: T?` is `nil`.
- Go: every type has a zero value, and every zero value is usable by
  convention of its type (a nil map panics on write).
- Zig: `var x: T = undefined` must be written; reading it is illegal
  behaviour, checked in safe builds.
- C: a local is indeterminate; a static is zero.

## What the spec said

Nothing on what a declaration without a value holds. §2.5.1 (the reset
sentinel, D72): zeroed storage is what a moved-out variable holds, and a
`Drop` type whose zero can be live carries a liveness byte, so no destructor
runs on it. §16.2b.3 (D101): `T.zeroed()` is safe on a C record when
all-zero bits are a value of every field's type, defined by structure.

## Mission fit

**Law 11.** *Test: is this needed to keep a guarantee, or does it only
protect the programmer from themselves?* A null `Box` read and a map with no
table are undefined behaviour in safe code. Refusing the read keeps the
guarantee. Refusing `var n: i64` then `n += 1` would keep none: zero is an
`i64`, and requiring `= 0` only protects the programmer from themselves. So
the rule is not "definite assignment for every type".

**Law 4.** *Test: what happens if this inference is wrong?* "This variable
holds a value of `T`" is inferred from the declaration. Where zero is not a
value of `T`, the inference being wrong is a destructor on a value that was
never made, or a pointer the type forbids to be null. Destruction and a null
the type forbids are on the list of things never inferred. Where zero is a
value of `T` by the type's structure, the inference cannot be wrong. A record
that holds a raw pointer keeps invariants in its own `unsafe` code that the
compiler cannot see, so its zero is not taken as a value; that can at worst
reject a valid program.

**Law 14.** *Test: What can the caller observe, rely on, or still do before
and after? For every difference, where did the program authorize it?*
`late = Guard { id: 4 }` asks for one thing, that `late` hold that guard.
Printing `drop 0` is an effect the program did not ask for and could
observe. The assignment to a variable with no value destroys nothing.

The laws settle it: zero where zero is a value by structure (D101's rule,
carried to With's own types), no value otherwise, and no destruction of what
was never there.

## The decision

§29.8a, as written there. In short:

1. A variable declared without a value holds zero when zero is a value of
   its type: numbers, `bool`, raw pointers, `Option`, an enum with a zero
   variant, `str`, `List`, and arrays, tuples and records made of those. A
   record with a `Drop` implementation or a raw-pointer field is not one of
   them; a C record is when `T.zeroed()` accepts it.
2. Otherwise the variable has no value until it is assigned. A read, or an
   assignment to a field, before every path has assigned it is an error. The
   first assignment destroys nothing, and the scope's end destroys it only if
   it was assigned.
3. A global of such a type is declared with a value. In a script, a top-level
   binding declared without one is assigned by a top-level statement before
   any statement that reaches a function using it.
4. In `unsafe` code, `&raw mut x` of a variable with no value hands over its
   storage: the variable counts as assigned from there, and that code answers
   for it. This is the one way to fill storage through a pointer, and it is
   not available to safe code.

## What it changes

- Two places in the compiler filled a declared variable through a raw pointer
  inside `unsafe`; they are unchanged under rule 4.
- `var m: HashMap[K, V]` followed by a use is now an error where it was a
  crash; write `= [:]`.
- A session cell follows the same rule: `var late: Guard` leaves the binding
  unset, as a binding a panic skipped is, and a later cell assigns it.

## Found on the way

- A value moved out and assigned again in only one branch was never
  destroyed (`restore_move_state`); fixed in its own commit, since rule 2's
  "assigned on one path" depends on it.
- A field read through a `Box` as a function's last expression was an
  internal compiler error; fixed in its own commit.

## What would reopen it

A type whose zero is a value but which this structure does not see (a map
whose empty form is all-zero, say) can be given one by its own declaration;
that is a new rule, not a change to this one.
