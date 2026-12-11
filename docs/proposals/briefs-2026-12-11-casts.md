# Briefs, 2026-12-11: what `as` converts, and two housekeeping questions

Seven questions. Questions 1 to 5 arose from rebuilding the cast check as
an allow-list (#3907, merged): each is a conversion the tree uses, which the
list therefore permits today, and which the specification either does not
state or states for a narrower case. Question 1 is a safety defect. The
answers together become one list in §4.2.6; the proposed words are at the
end. Questions 6 and 7 are housekeeping.

Every fact below was run on main unless it says otherwise. Other languages
are cited from `.reference/rust` where a file is named, and from their
language references otherwise.

## Summary

| # | Question | Recommendation |
|---|---|---|
| 1 | May safe code write `ptr as Box[T]`? | No: it requires `unsafe`. `box as *mut T` stays safe. |
| 2 | `bool as i32`, and `n as bool` | Both are casts, with words: 0 and 1; not zero. |
| 3 | An enum to a number: without a representation type, and to a float | Both are casts, with words. |
| 4 | `text as *const u8` | A cast: the address of the text's bytes. |
| 5 | `x as *mut T` and `x as &T` where `x` is a `T` | Refused in written code; `&raw mut x` and `&x` are the spellings. A header's translation and a rendered facade keep it. |
| 6 | #3898, the older spec-words draft | Close it; words now come with each feature. |
| 7 | Six remote branches with no pull request | Delete them. |

---

## 1. `ptr as Box[T]` in safe code

**The fact.** On v0.16.1 and main this program is accepted with no `unsafe`
and the debug allocator reports DOUBLE FREE:

```
fn main:
    let a = Box.new(41)
    let p = a.into_raw()
    let b = p as Box[i64]
    let c = p as Box[i64]
```

A cast from a raw pointer to a `Box` makes an owner. Two casts of one
pointer make two.

**Uses.** `lib/std/box.with` (the body of `Box.new`), and
`src/compiler/ContractRender.with`, which writes `facade_h as Box[Repr]` into
every rendered facade's destructor and failure path, outside `unsafe`. No
test, example or scenario writes it by hand.

**What the others do.** Rust: `Box::into_raw` is safe and `Box::from_raw` is
`unsafe` (`.reference/rust/library/alloc/src/boxed.rs:1434`, `:1324`); there
is no cast. Zig has no owning pointer type; `allocator.destroy(p)` trusts the
caller. Swift's `Unmanaged.fromOpaque(p).takeRetainedValue()` is unchecked
and documented as the caller's responsibility. Go has no manual ownership.

**What the spec says.** §16.2b.9, in `lib/std/box.with`'s own words: the
cell handed to foreign code "owns it from here on … `ptr as Box[T]` takes it
back". §16 lists what requires `unsafe` and the list has "Raw-pointer-to-
reference conversion (`p as &T`)"; it does not mention `Box`.

**Options.**
- A. `ptr as Box[T]` requires `unsafe`. `box as *mut T` (which `into_raw`
  is) stays safe: it gives up an owner and makes none. The renderer wraps
  its casts in `unsafe`; std's is already inside std.
- B. Leave it safe.

**Mission fit.** Law 5: *does this operation create an owner the type
system does not know about?* A: no, outside a block that says so. B: yes,
in safe code, twice from one pointer. Law 4: *what happens if this inference
is wrong?* The cast asserts that the pointer is a live, uniquely owned cell
of that layout; wrong, it is a double free or a free of memory With never
allocated. That is an ownership grant from a spelling, which Law 4 forbids
outside a declaration, a proof or `unsafe`. Option B fails both laws and is
listed only because it is the status quo.

**Prediction.** A, 95%. It is the `p as &T` rule applied to the stronger
claim.

## 2. `bool` and numbers

**The facts.** `true as i32` is 1 and `false as i32` is 0. The ceremony
census refuses `if c: 1 else: 0` and names the cast, so the tree is full of
it. `n as bool` is true when `n` is not zero; a header's translation writes
C's `(bool)n` this way, and the yyjson scenario fails without it.

**What the others do.** Rust: `true as i32` is allowed; an integer `as bool`
is an error ("compare with zero instead"). Zig: `@intFromBool(b)`; no cast
the other way. Go: neither. Swift: neither; `b ? 1 : 0`. C: both, implicitly.

**What the spec says.** §4.2.6 lists what `as` does between integers and
floats and ends "Every other cast is unchanged". `bool` is not mentioned in
either direction. D177: "an integer tests true when nonzero" in a condition.

**Options.**
- A. Both are casts, with words: a `bool` as an integer is 0 or 1; a number
  as a `bool` is whether it is not zero.
- B. `bool as i32` only; `n as bool` is refused and written `n != 0`. The
  translator of C headers would then write `!= 0`.

**Mission fit.** Law 1: *does this make the programmer state something the
compiler can establish, or something with no consequence?* Each direction
has one meaning, so neither option asks for anything redundant; B makes the
programmer write a comparison D177 already performs in a condition. Law 11:
*is this needed to keep a guarantee, or does it only protect the programmer
from themselves?* Refusing `n as bool` keeps no guarantee. Law 9: *is this
route still the unique way to say something, or a habit?* Under A, `n as
bool` and `n != 0` are two spellings of one meaning; that is the cost of A.

**Prediction.** A, 75%. D177 already chose this meaning for a number in a
`bool` position, and the C translation needs a spelling.

## 3. An enum as a number

**The facts.** `Color.Blue as i32` is 2 for `enum Color { Red, Green, Blue
}`, which declares no representation type. The compiler uses it 266 times
and std uses it more. `Kind.Hi as f64` is 200.0 for `enum Kind: u8 { Hi =
200 }`; issue #1502 fixed that cast and left a test of it.

**What the others do.** Rust: a fieldless enum casts to any integer type
with `as`; to a float only through an integer. Zig: `@intFromEnum`. Swift:
`.rawValue`, only for an enum declared with a raw type. Go: enums are
integers.

**What the spec says.** §4.4a, under discriminant enums only: "**Casting:**
`value as i32` extracts the underlying integer (identity cast)." Nothing for
an enum with no representation type, and nothing for a float.

**Options.**
- A. Any enum none of whose variants carries a payload casts to an integer:
  its declared value, or its position from 0 where none is declared. To a
  float it is that integer converted, in one cast.
- B. As A for integers; a float takes two casts (`k as i32 as f64`).
- C. Only an enum with a representation type casts.

**Mission fit.** Law 1, same test: the integer of a variant is established
by the declaration under A and B; C makes the programmer add `: i32` to an
enum only to be allowed to read a number the compiler already assigned. A
against B: the second cast in B states nothing, since the widening is the
implicit one of §4.2.6. Law 7: *did I make the success condition true by
doing the work, or by redefining it?* C would break 266 uses in the
compiler; it is listed because it is what the words say today.

**Prediction.** A, 85%. #1502 was fixed in favour of the one-cast float.

## 4. `text as *const u8`

**The fact.** A `str` casts to a raw pointer: the address of its bytes. The
compiler writes it about 250 times, where it hands text to its own runtime.

**What the others do.** Rust: `s.as_ptr()`; a `&str` does not cast to a
pointer with `as`. Zig: `s.ptr`. Go: `unsafe.StringData(s)`. Swift:
`withCString`/`utf8Start`.

**What the spec says.** §16.3c: "A `str` is lent to a `const char *`
parameter" at a call, which is a different thing: it makes a NUL-terminated
copy where needed. §16's list of safe operations has "address observation"
for a pointer and `&x as *T` for a place. No sentence makes `str` to a
pointer a cast.

**Options.**
- A. It is a cast: the address of the text's first byte, not
  NUL-terminated, valid while the text is. Observing an address is safe;
  reading through it is `unsafe`, as for any raw pointer.
- B. Refuse the cast; std gains `text.as_ptr()` and the 250 uses move to it.

**Mission fit.** Law 9: *is this route still the unique way to say
something, or a habit?* There is no other spelling today, so A adds no
second route; B replaces one spelling with another and changes 250 lines
for no change in meaning. Law 4: *what happens if this inference is wrong?*
Nothing is inferred: the pointer carries no validity, and every use of it is
already `unsafe`.

**Prediction.** A, 70%. The doubt is that a method reads better than a cast
for something that is not a conversion of the value.

## 5. A place as its own address or view: `x as *mut T`, `x as &T`

**The facts.** Where `x` is a `T`, `x as *mut T` is the address of `x` and
`x as &T` is a view of it. The migrated C libraries write the first for
every receiver (`let p: *mut stc_word_stack = self as *mut stc_word_stack`),
199 times in what the compiler builds from source; one test writes the
second inside a C callback. Neither converts a value: both are spellings of
`&raw mut x` and `&x`.

**What the others do.** Rust: `&raw mut x` or `&mut x as *mut T`; a value
does not cast to a pointer to itself. Zig: `&x`. C: `&x`.

**What the spec says.** §16: "`&arr[0] as *const T`" and `&raw mut x`. §4.5
has a cast whose target is a view, for a distinct type (`n as &str`). No
sentence makes a `T` cast to `*mut T`.

**Options.**
- A. Permit it everywhere, with words.
- B. Permit it only in a header's translation and a rendered facade, which
  are generated and never edited; in written code it is an error that names
  `&raw mut x` or `&x`.
- C. Refuse it everywhere and re-render the corpora.

**Mission fit.** Law 9, same test: under A the language has two spellings of
address-of, one of which looks like a value conversion. B keeps one spelling
for people and leaves generated text alone. C fails D112 and D206: a
migrated corpus is never re-migrated by something routine. Law 7, same
test: B does not redefine anything; generated files are already judged by
their own rules elsewhere (`current_file_is_generated`).

**Prediction.** B, 70%. The doubt is whether you would rather the corpora be
re-rendered once so the rule has no exception (C).

## 6. #3898, the older draft of spec words

**The fact.** #3898 is a draft pull request of proposed words for records
and shapes, product clauses, enum iteration and `from`, written 2026-12-10
before any of them was built. Product clauses and enum iteration have since
landed with different words; the rest describes features not started.

**Options.** A. Close it; each feature's words come in that feature's own
specification and pull request, as #3908 does. B. Rewrite it against main
and keep it as the home for the unbuilt features' words.

**Mission fit.** Law 9, same test: a second place for the same words is a
route that has outlived its reason once the per-feature document exists.

**Prediction.** A, 85%.

## 7. Six remote branches with no pull request

**The fact.** `wg-la-test`, `repro-2774`, `fix-2134-linear-resource`,
`i3100b`, `seed-bridge-20261023` and `d90-migrator-wip` are on the remote
with no pull request. None has a commit after 2026-11-10, and the issues
three of them name are closed.

**Options.** A. Delete all six. B. Keep them.

**Prediction.** A, 80%; the doubt is `d90-migrator-wip`, which may hold work
you want for the Rust migrator.

---

## The words, if every recommendation stands

§4.2.6, replacing "Every other cast is unchanged":

> **`as` performs these conversions and no others.** A cast between any
> other two types is an error.
>
> 1. A number to a number, as above.
> 2. A `bool` to an integer: 0 or 1. A number to a `bool`: whether it is
>    not zero.
> 3. An enum none of whose variants carries a payload to an integer: the
>    variant's declared value, or its position counted from 0 where none is
>    declared. To a float it is that integer converted.
> 4. A bit-packed value to its backing integer, and back (§4.3).
> 5. A value into or out of its distinct type, and between two distinct
>    types over one representation (§4.5).
> 6. Text to a type that implements `Parse` (§15.5); a `str` to `[]u8`
>    (§15.2).
> 7. A vector, lane by lane (§4.3d).
> 8. Raw pointers (§16): a pointer to a pointer; a pointer or a function to
>    an integer and back; `&x` to a raw pointer; a `str` to a raw pointer,
>    the address of its bytes; a `Box[T]` to `*mut T`, which gives the cell
>    up. In `unsafe`: a pointer to `&T`, a pointer to a slice, a pointer or
>    an integer to a function type, and a pointer to `Box[T]`, which takes
>    the cell back as its one owner.
>
> A value does not cast to an enum (§4.4a: `from_int`), to a collection, a
> tuple, an array or a struct. A cast written on a type parameter is held to
> this list at each instantiation.
