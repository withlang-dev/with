# 4. Types

### 4.1 Primitive Types

Signed integers: `i8`, `i16`, `i32`, `i64`, `i128`
Unsigned integers: `u8`, `u16`, `u32`, `u64`, `u128`
Size integers: `usize`, `isize`: the target's size width, C's `size_t`/`ptrdiff_t`,
wide enough for any length or offset into memory. They are not defined as
pointer-sized; an integer that holds a pointer is a separate FFI type if one
is ever needed. Supported targets today are 64-bit hosts and wasm32; nothing
in the language, stdlib or compiler may assume a particular `isize` width
(D114). Values not bounded by memory use a fixed width: timestamps, file
sizes and offsets, hashes, IDs, money, anything serialized or crossing into a
C struct layout. A serialized or C-layout struct with an `isize` field warns.
Floating point: `f32`, `f64`
Boolean: `bool`
Unit: `Unit` (zero-sized)

`Int` is an alias for `i64`. `UInt` is an alias for `u64`. Always
64-bit, never platform-dependent.

**Friendly aliases are prelude-scoped and shadowable.** `Int`, `UInt`,
`String` (= `str`), `StrView` (= `&str`), and `CStr` are convenience
aliases declared at prelude scope. A user `type` declaration of the same
name shadows the alias by ordinary scoping (the visible user declaration
wins), so `type StrView { … }` in your module means *your* `StrView`.
The core lexical primitives — `i8`…`i128`, `u8`…`u128`, `f32`/`f64`,
`bool`, `str`, `usize`, `isize` — and the core types `Unit` and `Never`
are compiler-reserved and are not shadowable (they are woven through
every function signature and the type system's foundations). See §29.8.
(BDFL ruling 2026-07-05, #627; `Unit`/`Never` deliberately excluded from
demotion — see `docs/meetings/2026-07-05-D3-friendly-aliases-are-shadowable-unit-never-stay-reserved.md` D3.)

**Compile-time types:** At compile time, `type` is a first-class
value (see §17.3). `comptime` functions can accept `T: type` as a
parameter, enabling type-generic metaprogramming. `type` is not a
runtime value — it exists only during compilation and is erased
before code generation.

### 4.1a Members of the Numeric Types

Every integer and floating-point type has `min` and `max`, its least
and greatest values: `i32.min`, `i32.max`, `u64.max`, `f64.max`. For
a floating-point type they are the finite ones: `f64.min` is the most
negative finite `f64`, not the smallest positive one.

A floating-point type also has `inf`, positive infinity, and `nan`,
a quiet NaN: `f64.inf`, `f32.nan`. Negative infinity is `-f64.inf`.

Each is a constant of its type.

### 4.2 Arithmetic and Operators

#### 4.2.1 Numeric Literals

```
42              // decimal integer
1_000_000       // underscores for readability (ignored)
0xFF            // hexadecimal (prefix 0x or 0X)
0b1010          // binary (prefix 0b or 0B)
0o77            // octal (prefix 0o or 0O)
0u8             // suffixed integer literal
0x7FFF_FFFFu32  // suffixed hexadecimal integer literal
3.14            // floating point
1.0e-5          // scientific notation
1.0f32          // suffixed float literal
0x1.0p10        // hex float (value: 1024.0)
```

Underscores may appear between digits in any literal for
readability: `1_000_000`, `0xFF_FF`, `0b1111_0000`.

Integer and float literals may carry a type suffix directly on the
literal token:

- Integer suffixes: `u8`, `u16`, `u32`, `u64`, `i8`, `i16`, `i32`, `i64`, `usize`, `isize`
- Float suffixes: `f32`, `f64`

Examples:

```
255u8
0xDEAD_BEEFu32
42i64
3.14f32
```

The suffix is part of the literal. It is written without whitespace and
without a separator underscore. `0u64` is valid; `0_u64` is not part of
the language surface syntax.

**Default literal types:** if no suffix and no surrounding context forces
another numeric type:

- Unsuffixed integer literals default to `isize`, everywhere, including in
  bracket literals (`[1, 2, 3]` is a `List[isize]`, D113, D114)
- Unsuffixed float literals default to `f64`

Literals and comptime arithmetic are checked at the target's width, not the
host's (D114).

**Locals typed by their uses (D128).** A binding with no annotation whose
initializer is an untyped integer literal expression has the type its
demanding uses in its own function agree on: a parameter, a return, an `Ok`
payload, a typed place, reached by the name or through arithmetic on it.
A shift count is not a demand: it converts the local's type (§4.2.4, D197).
Where no use demands a type narrower than `isize`, the binding is `isize`.
Uses that demand two different types are an error at the second, naming
both. The rule never changes the type of a binding in a program that
compiles without it. A list literal's binding takes the element type a
slice demand names the same way (§4.3c).

```
fn fetch_bytes() -> i32:
    var total = 0          // i32: the return demands it
    total = total + read()
    total
```

**Contextual numeric inference:** unsuffixed numeric literals are resolved
from surrounding type context before falling back to the defaults above.
The compiler may infer an unsuffixed literal's type from:

1. The target type of a typed binding or assignment
2. A function parameter type at the call site
3. The peer operand in a numeric binary operator
4. The enclosing function's declared return type for tail expressions
5. A known array element type
6. A known struct field type
7. The target type of a cast (`as`)
8. The other arms of a join. In an `if`, `match` or `??`, and among a
   function's returns when its return type is inferred, an untyped literal
   arm takes the type of the typed arms. So does a tuple of untyped
   literals, or an `if` whose every arm is one. Beside a view of a number it
   takes the number's type. When every arm is untyped, the join is itself an
   untyped literal expression, and an outer context types it
   (`let x: u8 = if c: 1 else: 2` is `u8`). When the typed arms disagree
   (`i32` in one arm, `i64` in another), the join is an error (§4.2.6); no
   arm's width wins (D125).

An untyped constant expression is evaluated exactly, with no width, until
a context gives it a type. A cast is such a context. The cast converts the
exact value with the same wrap and truncate rule a runtime cast uses. An
untyped constant never passes through `isize` on its way to a cast. Float
constants in a cast follow the runtime rule too: `3.7 as i32` gives 3 (D124).
Exact evaluation has no width limit; a compiler that cannot represent a
value says so as its own limitation, never by typing the constant narrower
(D125).

```
(0 - 1) as u32            // 4294967295 on every target
4294967295 as u32         // fits u32; never an isize first
(1 << 40) as u64          // exact, also where isize is 32 bits
```

Examples:

```
var acc: u64 = 0          // 0 is inferred as u64
take_u32(42)              // 42 is inferred as u32
let y = x + 1             // if x is u64, 1 is inferred as u64
let z = x >> 31           // shift amount defaults independently to u32
fn zero() -> u64: 0       // tail literal is inferred as u64
let p = Point { x: 0, y: 0 } // field literals infer from field types
```

Suffixed literals are explicit and do not participate in contextual
retyping. If a context expects `u32` and the literal is `42u8`, the
program is ill-typed unless an explicit conversion is written.

**Unsuffixed constants.** A `const` declared without a type, whose
initializer is made only of unsuffixed numeric literals, operators on them,
and other such constants, has no numeric type of its own. Each use of it is
typed as its initializer would be if written at that use: by the context of
the use, and by the defaults only where the use gives none. A `const` with a
declared type, or whose initializer has a suffixed literal or any other typed
operand, has that type at every use. A use whose type cannot hold the value is
an error at that use, never at the declaration: `const BIG = 5_000_000_000`
used as an `i32` is refused where it is so used.

```
const STEP = 1.0 / 120.0
const SPEED = 320.0
fn advance(dt: f32) -> f32: SPEED * dt   // SPEED is f32 here
let t: f64 = STEP                        // STEP is f64 here
let n = SPEED                            // no context: f64
```

**Range checking:** a suffixed literal must fit in its declared type. For
example, `256u8` is invalid.

#### 4.2.2 Arithmetic Operators

```
a + b       // addition
a - b       // subtraction
a * b       // multiplication
a / b       // division (integer: truncates toward zero)
a % b       // remainder (sign follows dividend, like C)
a @ b       // matrix multiplication / generalized matmul
-a          // unary negation
```

All arithmetic operators work on all integer types (`i8`–`i64`,
`u8`–`u64`) and floating point types (`f32`, `f64`).

`@` is a distinct infix operator at the same precedence level as
`*`, `/`, and `%`. It is intended for matrix multiplication and
generalized tensor products. Primitive numeric types do not provide
built-in `@`; user-defined types participate through the `MatMul`
operator trait (§11.7).

#### 4.2.3 Integer Overflow

Arithmetic is checked in safe code by default. Integer overflow
causes a panic in all builds unless the project explicitly configures
wrapping or saturating arithmetic; the default is panic.

```toml
# with.toml
[build]
overflow = "panic"      # default: panic on overflow
overflow = "wrap"       # two's complement wrapping
overflow = "saturate"   # clamp to min/max
```

**Explicit wrapping operators** bypass the overflow check:

```
a +% b      // wrapping addition
a -% b      // wrapping subtraction
a *% b      // wrapping multiplication
```

These always produce the two's complement result, regardless of
build mode. Use them for hash functions, checksums, and
cryptographic code.

**Explicit saturating operators** clamp to the type's representable range:

```
a +| b      // saturating addition
a -| b      // saturating subtraction
a *| b      // saturating multiplication
```

When the mathematical result exceeds the type's maximum, the result
is the maximum. When it falls below the minimum, the result is the
minimum. This is useful for audio processing, color blending, health
bars, and any domain where clamping is the correct overflow behavior.

```
let x: u8 = 250
let y: u8 = x +| 20        // 255 (clamped, not 14 or panic)

let a: i8 = 120
let b: i8 = a +| 20        // 127 (clamped)

let c: u8 = 5
let d: u8 = c -| 10        // 0 (clamped, not 251 or panic)
```

Saturating operators are defined for all integer types. They are not
defined for floating-point types (floats already saturate to ±infinity
per IEEE 754). Using them with floats is a compile error.

**All three overflow modes coexist:**

```
x + y       // checked: panic on overflow (default)
x +% y      // wrapping: two's complement wrap
x +| y      // saturating: clamp to min/max
```

#### 4.2.4 Bitwise Operators

```
a & b       // bitwise AND
a | b       // bitwise OR
a ^ b       // bitwise XOR
~a          // bitwise NOT (one's complement)
a << n      // left shift
a >> n      // right shift
```

All bitwise operators work on all integer types (`i8`–`i64`,
`u8`–`u64`).

For `&`, `|`, and `^`, the operation preserves bit patterns, not
numeric values. The operand rules are therefore narrower than
arithmetic promotion:

1. An untyped integer literal adopts the other operand's integer type.
   The literal is valid if its bit pattern fits that type's width, not
   if its signed numeric value fits the type's range.

   ```
   let flags: u32 = 0xf000
   let a = flags | 0xff           // 0xff is a 32-bit mask

   let byte: i8 = -1
   let b: i8 = byte & 0xff        // OK: 0xff is an 8-bit pattern
   let c: i8 = byte & 0x1ff       // ERROR: 9-bit pattern
   ```

2. Two typed operands with the same signedness and different widths
   widen to the wider type. Unsigned operands zero-extend; signed
   operands sign-extend.

   ```
   let a: u8 = 1
   let b: u32 = 0xff00
   let c = a | b                  // u32

   let x: i8 = -1
   let y: i32 = 0xff00
   let z = x & y                  // i32
   ```

3. Two typed operands with different signedness require an explicit
   `as` cast. There is no implicit third-type widening for bitwise
   operators.

   ```
   let u: u32 = 1
   let i: i32 = -1

   u | i                          // ERROR: mixed signedness
   (u as i32) | i                 // OK: caller chose signed bits
   u | (i as u32)                 // OK: caller chose unsigned bits
   (u as i64) | (i as i64)        // OK: caller chose 64-bit signed bits
   ```

The result type is the adopted operand type from rule 1, the wider
same-signedness type from rule 2, or the explicit cast type chosen by
the caller in rule 3.

Unary `~` preserves the operand type.

**Right shift semantics:**

- **Signed types** (`i8`–`i64`): arithmetic right shift
  (sign-extending — the sign bit is replicated into vacated bits).
- **Unsigned types** (`u8`–`u64`): logical right shift
  (zero-filling — vacated bits are filled with zeros).

```
let x: i32 = -8
x >> 1          // -4 (arithmetic: sign preserved)

let y: u32 = 0x80000000
y >> 1          // 0x40000000 (logical: zero-filled)
```

**Shift operations:** The shift operators `<<` (left shift) and `>>`
(right shift) take a left operand of any integer type and a right
operand of any integer type. An unsigned count is taken as it is. A
signed count converts to `u32` as §4.2.6 converts a value at a narrower
demand: with a range check, so a negative count panics (D197). An
untyped count is `u32` (§4.2.1, D160). No cast is written for a count.

When the right operand is less than the bit width of the left operand,
the shift has its usual arithmetic meaning.

When the right operand is greater than or equal to the bit width of the
left operand, the result is defined as follows:

- Left shift (`<<`) produces `0`.
- Logical right shift (`>>` on an unsigned value) produces `0`.
- Arithmetic right shift (`>>` on a signed value) produces `0` for
  non-negative values and `-1` for negative values (the sign bit
  repeated).

Shift operations are defined for all well-typed inputs and cannot cause
undefined behavior.

**Rotation:**

```
x.rotate_left(n)    // bitwise left rotation
x.rotate_right(n)   // bitwise right rotation
```

Rotation is available as a method on all integer types. It wraps
bits that shift off one end back onto the other end. Compiles to
a single `ror`/`rol` instruction on all modern architectures
(via LLVM's `fshl`/`fshr` intrinsics).

```
let x: u32 = 0x12345678
x.rotate_right(8)       // 0x78123456
x.rotate_left(4)        // 0x23456781
```

**Byte swap:**

```
x.swap_bytes()      // reverse byte order of integer value
```

Available on all integer types ≥16 bits. Identity for `i8`/`u8`.
Compiles to LLVM's `@llvm.bswap` intrinsic (single `bswap`
instruction on x86/ARM).

```
let x: u32 = 0x12345678
x.swap_bytes()              // 0x78563412
x.swap_bytes().swap_bytes() // roundtrip: 0x12345678
```

**Byte-order encoding/decoding:**

The `std.crypto.endian` module provides functions for big-endian
and little-endian encoding/decoding from byte buffers:

```
use std.crypto.endian

// Decode from byte buffer at offset
u16_from_be(buf: *const u8, offset: i32) -> u16
u32_from_be(buf: *const u8, offset: i32) -> u32
u64_from_be(buf: *const u8, offset: i32) -> u64
u16_from_le(buf: *const u8, offset: i32) -> u16
u32_from_le(buf: *const u8, offset: i32) -> u32
u64_from_le(buf: *const u8, offset: i32) -> u64

// Encode to byte buffer at offset
u16_to_be(buf: *mut u8, offset: i32, val: u16)
u32_to_be(buf: *mut u8, offset: i32, val: u32)
u64_to_be(buf: *mut u8, offset: i32, val: u64)
u16_to_le(buf: *mut u8, offset: i32, val: u16)
u32_to_le(buf: *mut u8, offset: i32, val: u32)
u64_to_le(buf: *mut u8, offset: i32, val: u64)
```

Usage:

```
let word = u32_from_be(buf, 0)      // read big-endian u32
u32_to_le(out, 4, value)            // write little-endian u32
```

**Bit counting:**

```
x.popcount()        // count set bits (number of 1-bits)
x.clz()             // count leading zeros (from MSB)
x.ctz()             // count trailing zeros (from LSB)
```

Available on all integer types. Return type is `i32` regardless of
input width. Returns the type's bit width when the value is zero
(for `clz` and `ctz`).

```
let x: u32 = 0b00010000
x.popcount()        // 1
x.clz()             // 27
x.ctz()             // 4

let zero: u32 = 0
zero.clz()          // 32
zero.ctz()          // 32

0xFFu8.popcount()   // 8
```

Compiles to single hardware instructions on all modern architectures
(via LLVM's `ctpop`, `ctlz`, `cttz` intrinsics).

**Bit reversal:**

```
x.bitreverse()      // reverse the order of all bits
```

Available on all integer types. Return type matches the input type.
Bit 0 becomes the MSB, bit 1 becomes MSB-1, etc.

```
let x: u8 = 0b10110000
x.bitreverse()      // 0b00001101

let y: u32 = 0x80000000
y.bitreverse()      // 0x00000001
```

Compiles to LLVM's `llvm.bitreverse` intrinsic.

**Compile-time evaluation:** All bit manipulation methods can be
evaluated at compile time when the receiver is a constant.

#### 4.2.5 Compound Assignment Operators

```
a += b      // a = a + b
a -= b      // a = a - b
a *= b      // a = a * b
a /= b      // a = a / b
a %= b      // a = a % b
a &= b      // a = a & b
a |= b      // a = a | b
a ^= b      // a = a ^ b
a <<= n     // a = a << n
a >>= n     // a = a >> n
a +%= b     // a = a +% b (wrapping addition)
a -%= b     // a = a -% b (wrapping subtraction)
a *%= b     // a = a *% b (wrapping multiplication)
a +|= b     // a = a +| b (saturating addition)
a -|= b     // a = a -| b (saturating subtraction)
a *|= b     // a = a *| b (saturating multiplication)
```

Compound assignment requires `a` to be a mutable binding (`var`)
or a mutable reference. The operation and assignment are atomic
from the language's perspective (no intermediate observable state).

Method assignment `a .= f(args)` assigns the result of the method call `a.f(args)` to `a`. Further method calls may follow and apply to the result: `a .= f().g()` is `a = a.f().g()`. The place `a` is evaluated once.

For Drop types, compound assignment is equivalent to: evaluate
`a op b`, drop the old value of `a`, store the result. This
ensures resources are properly released.

#### 4.2.6 Implicit Widening

Implicit widening is only allowed for these numeric conversions:
- Signed integers: `i8 -> i16 -> i32 -> i64`
- Unsigned integers: `u8 -> u16 -> u32 -> u64`
- Floats, in either direction (D182): a float beside a wider float in
  arithmetic or a comparison is the wider float, and a float where a
  narrower float is demanded (a binding, an argument, a return, an element)
  converts to it as `as` does, rounding to nearest, ties to even. Dropping
  mantissa bits is representation, not meaning: there is one float the
  value can become, and the compiler knows it.
- Unsigned to signed only when destination is strictly wider
  (`u8 -> i16`, `u16 -> i32`, `u32 -> i64`)
- Any integer to `f32` or `f64` (D181). An integer beside a float in
  arithmetic or a comparison converts to the float's type, and the result
  is that float: `i / 140.0` is `f64`. An integer where a float is demanded
  (a binding, an argument, a return, an element) converts the same way. The
  conversion is the one `as` performs: round to nearest, ties to even; the
  low bits of a value beyond the float's mantissa are representation, not
  meaning, and the compiler knows the only float this can be.

- An integer where a narrower integer, or an integer of the other
  signedness, is demanded converts with a range check (D183): a value the
  destination cannot hold panics, as an out-of-range index panics (D71).
  In a comptime initializer the check runs at compile time and an
  out-of-range value is an error. `as` is the wrap: it keeps the low bits.
  Positions are `isize` (D108, D114): a loop index from `0..xs.len()` is
  `isize` by inference and indexes with no conversion, so a conversion
  that remains marks the declaration whose width is wrong (an `i32` field
  or parameter), and the lint names that declaration, not the use. The
  lint is not issued when the declaration on the other side of the
  conversion was imported from C; the range check stays in every case.

No other implicit numeric conversion is allowed: a float never becomes an
integer without `as` (truncate or round is a choice, so it is spelled).

```
let big: i64 = 100000
let small: i32 = big          // OK: checked; panics if big does not fit (D183)
let small: i32 = big as i32   // OK: wraps, keeps the low 32 bits

let x: u32 = 300
let y: u8 = x                 // panics at run time: 300 does not fit a u8
let y: u8 = x as u8           // OK: wraps to 44
const Z: u8 = 300             // ERROR: a comptime value out of range

let f: f64 = 3.14
let g: f32 = f                // OK: rounds to nearest (D182); one meaning
let n: i32 = f                // ERROR: truncate or round? write `f as i32` or `f.round() as i32`
```

`as` is written where two meanings remain: a float into an integer
(truncate or round) and the wrap of a narrowing or sign change (wrap or
trap). Where one meaning is forced the conversion is implicit, whatever
bits it drops: representation is never the reason for a spelling (Law 1).

**What a cast does.** `v as T` between integer types takes `v`'s
mathematical value and keeps its low bits in two's complement, so widening
sign- or zero-extends. From a float to an integer it truncates toward zero;
a value out of range saturates to `T`'s minimum or maximum, and NaN gives
0. From an integer to a float, and from a wider float to a narrower one, it
rounds to nearest, ties to even; a value too large for the narrower float
becomes ±infinity (D125). From text to a type that implements `Parse` it is
the conversion of §15.5, and the one cast that can fail: text that spells
no value of the type is a panic. Raw byte sequences (`[]u8`, `[]mut u8`,
`List[u8]`, `[u8; N]`) carry no UTF-8 guarantee and do not convert to `str`
with `as` (§15.6, D204); decode explicitly with `str.from_utf8`,
`str.from_utf8_view`, or `str.from_utf8_lossy`.

**`as` performs these conversions and no others.** A cast between any
other two types is an error.

1. A number to a number, as above. `c_char` is an integer type in this
   list (§16.1).
2. A `bool` to an integer: 0 or 1. A number to a `bool`: whether it is
   not zero. A float zero and negative zero are false; every other float
   is true, NaN included. A `bool` does not cast to a float.
3. An enum none of whose variants carries a payload to an integer: the
   variant's declared value, or its position counted from 0 where none is
   declared. A value that does not fit the target converts as item 1
   converts a number of the enum's representation type: its low bits are
   kept. To a float it is that integer converted, in one cast.
4. A bit-packed value to its backing integer, and back (§4.3).
5. A value into or out of its distinct type, and between two distinct
   types over one representation. A cast whose target is a view of the
   other type (`n as &str`, where `n` is a distinct type over `str`)
   borrows `n` and is that view (§4.5).
6. Text to a type that implements `Parse` (§15.5); a `str` to `[]u8`
   (§15.2).
7. A vector, lane by lane (§4.3d).
8. A view of a value to a view of a trait object, where the value's type
   implements the trait (§11).
9. Raw pointers (§16). In safe code: a raw pointer to a raw pointer; a
   raw pointer to an integer, and an integer to a raw pointer; a function
   to an integer, and a function to a raw pointer; a view (`&x`) to a raw
   pointer; a `str` to a raw pointer, which is the address of its first
   byte, is not NUL-terminated, and is valid while the text is. In
   `unsafe`: a raw pointer to a view (`p as &T`) or to a slice; a raw
   pointer, an integer, or a function of another signature to a function
   type; a raw pointer to `Box[T]`, which takes the cell back as its one
   owner. A cast to an `unsafe fn` type is safe: calling it is what
   requires `unsafe` (D198).

A value does not cast to its own address or to a view of itself: those
are written `&raw mut x`, `&raw const x` and `&x`. A `Box[T]` does not
cast to a raw pointer: `into_raw()` gives its cell up. A value does not
cast to an enum (§4.4a: `from_int`), to a collection, a tuple, an array or
a struct. A cast written on a type parameter is held to this list at each
instantiation.

#### 4.2.7 Comparison Operators and Chaining

```
a == b
a != b
a < b
a <= b
a > b
a >= b
```

Ordered comparisons (`<`, `<=`, `>`, `>=`) may be chained:

```
let valid = 0.0 < x < 1.0
let in_range = lo <= x <= hi
let sorted = a < b < c < d
```

`a < b < c` is equivalent to `(a < b) and (b < c)`, except each
interior operand is evaluated exactly once. When an interior operand
is non-trivial, the compiler introduces a hidden temporary:

```
left() < mid() < right()
// equivalent to:
let __cmp_tmp = mid()
left() < __cmp_tmp and __cmp_tmp < right()
```

Only ordered comparisons chain. Equality and membership operators do
not: `a == b == c` and `x in y in z` are compile errors. Chained
comparisons require each pairwise comparison to produce `bool`. If a
type wants elementwise or non-boolean comparison results, write the
pairwise comparisons explicitly and combine them yourself.

### 4.2a Boolean Tests

An integer expression may stand in a boolean-test context: the
condition of `if`, `while` and `do`-`while`, the operand of `not`, and
the operands of `and` and `or`. Zero tests false; every nonzero integer
tests true. The test does not change the expression's type and
establishes no `bool` demand. `and`, `or` and `not` produce `bool`.
There is no conversion between `bool` and an integer in a binding, an
assignment, a parameter, a return or generic inference. `bool as <int>`
is 1 for `true` and 0 for `false`. An assignment expression may be
tested; it tests the stored value. (D177.)

```
if count: process()
while n: n -= 1
if flags & READY: run()
if not pending: finish()
let b: bool = count          // error: no conversion
fn ready -> bool: count      // error: no conversion
let ones = flag as i32       // 1 or 0
```

### 4.3 Structs

Structs are declared with `type` using either inline braces or an
indented block:

```
type Point { x: f64, y: f64 }

type Config:
    host: str
    port: i32
```

No methods, no constructors, no inheritance. Functions are associated
with types via extension blocks (Section 9.5).

A struct whose fields are all values is a value (§2.3, D120). One whose
meaning forbids duplication declares itself a resource with `resource type`:

```
resource type Permit { id: u64 }    // value fields, but never copied
```

`resource` is contextual: it is a keyword only before `type`. A `Drop` impl
implies it; on a `Drop` type the keyword is allowed and redundant.

**Struct literal forms:**

```
Point { x: 1.0, y: 2.0 }     // named inline
let p = Point:               // named block
    x: 1.0
    y: 2.0
Point { 1.0, 2.0 }           // positional inline
```

Named literals require all non-defaulted fields; fields may appear in
any order. Positional literals require all fields in declaration order.
Mixing named and positional fields in one literal is a compile error.
Positional form is inline only. Block form is named only. Field access
is always by name, regardless of construction form. Inline forms use
commas between fields; block form uses newlines.

**Record update syntax:**

```
let p1 = Point { x: 1.0, y: 2.0 }
let p2 = { p1 with x: 3.0 }        // p2 = Point { x: 3.0, y: 2.0 }
```

`{ base with field: value }` copies (or moves) all fields from `base`,
then overwrites the named fields. If the type is `Copy`, the base is
copied and remains valid. If not, the base is moved — non-overwritten
fields are moved into the new record, and **overwritten fields are
dropped** (the compiler emits `drop` calls for them). The base is
fully consumed.

Multiple fields may be updated:

```
let entity2 = { entity with
    position: new_pos,
    velocity: Vec3.zero(),
    health: entity.health - 10,
}
```

This is the primary mechanism for functional-style immutable updates.
It replaces the need for lenses or builder patterns. This is Form 4
of the `with` construct — see §7.4. Record update supports named
inline and named block fields only; positional record update is invalid.

**Field shorthand:**

When a variable has the same name as a struct field, the `: value`
part may be omitted:

```
let name = "Alice"
let email = "alice@example.com"
let active = true

// Shorthand: name, email, active inferred from variable names
let user = User { name, email, role: Role.Member, active }

// Equivalent to:
let user = User { name: name, email: email, role: Role.Member, active: active }
```

This applies in all struct construction contexts including record
update syntax:

```
let new_email = "new@example.com"
let updated = { user with email: new_email }

// Shorthand also works here:
let email = "new@example.com"
let updated = { user with email }
```

**Default field values:**

Struct fields may declare default values. Fields with defaults may
be omitted at construction sites:

```
type ServerConfig {
    host: str = "127.0.0.1",
    port: u16 = 8080,
    max_conns: usize = 1000,
    timeout: Duration = Duration.secs(30),
}

// Omitted fields use their defaults
let config = ServerConfig { port: 9090 }
// Equivalent to:
let config = ServerConfig {
    host: "127.0.0.1",
    port: 9090,
    max_conns: 1000,
    timeout: Duration.secs(30),
}

// All defaults (every field has a default)
let default_config = ServerConfig {}
```

The block form also supports defaults:

```
type ServerConfig:
    host: str = "127.0.0.1"
    port: u16 = 8080
    max_conns: usize = 1000
    timeout: Duration = Duration.secs(30)
```

Default expressions are evaluated at the construction site, not at
type definition time. Each construction gets a fresh evaluation:

```
type Request {
    id: RequestId = RequestId.generate(),   // unique per construction
    created_at: Instant = Instant.now(),    // evaluated when constructed
    headers: List[Header] = List.new(),       // fresh List each time
}
```

**A field's type from its default.** A field with a default may omit its
type; the field then has the type of its default. When the default is an
unsuffixed numeric constant expression, the field's numeric type is decided
as a literal's is (§4.2.1): by what the field's uses in its module demand,
and by the default (`i32`, `f64`) when no use demands anything. Uses that
demand two different types are an error that asks for the type to be
written. A field without a default states its type.

```
type Ship { pos = Vector2 { x: 480.0, y: 300.0 }, radius = 10.0, ticks = 0, alive = true }
```

**Rules:**

1. Default expressions must be valid at any construction site (no
   capturing locals from the definition scope).
2. Fields without defaults must always be provided at construction.
3. Fields with defaults may be explicitly provided to override.
4. Default field values compose with field shorthand and record
   update syntax.
5. Defaults are a comptime transformation — the compiler inserts
   the default expressions for missing fields at the call site.

**Common pattern — config structs:**

```
type PoolConfig {
    min_conns: usize = 5,
    max_conns: usize = 20,
    idle_timeout: Duration = Duration.secs(300),
    allocator: Allocator = std.heap.page_allocator(),
}

// Library function takes config with all-defaultable fields
fn connect(url: str, config: PoolConfig) -> Result[Pool, DbError]

// Usage: all defaults — just pass an empty struct literal
let pool = connect("postgres://localhost/mydb", PoolConfig {})?

// Usage: override what matters
let pool = connect("postgres://localhost/mydb", PoolConfig {
    max_conns: 50,
})?
```

### 4.3a Fixed-Size Arrays

Fixed-size arrays have a compile-time-known length and are
stack-allocated value types. A fixed array is With's fixed-size value — a
`float3`, a matrix, a hash state, a struct field whose bytes C reads — and
a `List` is the growable sequence (D119):

```
let a: [i32; 4] = [1, 2, 3, 4]
let x = a[0]                    // 1
let y = a[3]                    // 4

var b: [f32; 8] = [0.0; 8]     // fill with 0.0
b[2] = 3.14
```

**Syntax:**

```
[T; N]           // type: array of N elements of type T
[v0, v1, ..., vN] // literal: an array where `[T; N]` is demanded (§4.3c)
[value; N]       // repeat: N elements, value evaluated for each
arr[i]           // index: access element i
arr.len()        // length: returns N (compile-time constant)
```

`[value; N]` is N elements, `value` evaluated once for each element, in
order; `N` is a compile-time constant (§9.1b). Where a fixed array type is
demanded it builds that array; elsewhere it is a `List` (D113, §4.3c).

**Semantics:**

- Length `N` must be a compile-time constant (integer literal or `const`).
- `[T; N]` has size `N * sizeof(T)` and alignment `alignof(T)`.
- Fixed-size arrays are value types and follow normal ownership
  rules.
- `[T; N]` is `Copy` only when `T` is `Copy`; otherwise assignment
  moves the array.
- Argument passing follows the normal call-mode and effect rules for
  the callee. For large arrays, pass by reference unless by-value
  movement or copying is intended.
- Bounds checking in debug mode, unchecked in release.

#### 4.3a.1 Array-to-Pointer Decay
With has no implicit array-to-pointer decay. Use explicit decay:
`&arr[0] as *const T` (or `*mut T`). This applies in all contexts:
assignment, function arguments, and comparisons.

```
fn sum(arr: [i32; 4]) -> i32:
    var total = 0
    for i in 0..4:
        total = total + arr[i]
    total

// Fixed arrays in structs (inline, no pointer indirection):
type Shape { dims: [usize; 8], rank: i32 }
```

**Interaction with pattern matching:**

```
match items:
    []              => "empty"
    [only]          => "single"
    [first, ..rest] => f"head: {first}, {rest.len()} more"
```

**Multidimensional arrays (D119).** `[T; d1, d2, …]` writes a nested
fixed array with its dimensions in the order they are indexed, outermost
first: `[c_int; 2, 3]` is `[[c_int; 3]; 2]`, the same type, row-major and
contiguous. `a[i]` is a row of type `[c_int; 3]`, a fixed array like any
other; `a.len()` is the outer dimension and `a.shape()` lists all of them
(§13.3). A fill or a literal has the shape of its type: `[v; 2, 3]` repeats
`v` in that shape, and a literal nests brackets outermost first. Brackets
make a `List` (D113), so an undemanded fill is a list of fixed rows; a
fixed array is built where one is demanded:

```
let grid = [0; 2, 3]                    // List[[isize; 3]]: a list of fixed rows
let fixed: [c_int; 2, 3] = [0; 2, 3]    // a fixed array: the type demands one
let m: [f32; 2, 2] = [[1.0, 0.0], [0.0, 1.0]]
let x = fixed[1][2]
```

The nested spelling names the same type and stays legal, since generics
produce it (`[Row; 2]` with `Row = [f32; 3]`); the compiler prints the
flat form and the formatter writes it. Array lengths are generic
parameters, by the mechanism `Vector[T, N]` uses (§4.3d); this lands as
its own stage:

```
fn trace[N](m: [f32; N, N]) -> f32
fn transpose[R, C](m: [f32; R, C]) -> [f32; C, R]
```

### 4.3b Bitpacked Structs

The `@[bitpacked]` attribute provides bit-level field packing where
fields occupy exactly their declared bit width with no padding.

```
@[bitpacked]
type Flags {
    enabled: bool,         // 1 bit
    priority: u3,          // 3 bits
    mode: u4,              // 4 bits
}
// Total: 8 bits = 1 byte. sizeof[Flags]() == 1
```

```
@[bitpacked]
type IpHeader {
    version: u4,           // 4 bits
    ihl: u4,               // 4 bits
    dscp: u6,              // 6 bits
    ecn: u2,               // 2 bits
    total_length: u16,     // 16 bits
    identification: u16,   // 16 bits
    flags_frag: u16,       // 16 bits
    ttl: u8,               // 8 bits
    protocol: u8,          // 8 bits
    checksum: u16,         // 16 bits
    src_addr: u32,         // 32 bits
    dst_addr: u32,         // 32 bits
}
// Total: 160 bits = 20 bytes
```

**Rules:**

1. Fields are laid out MSB-first (network byte order) from first
   field to last, with no gaps.
2. Total size is `ceil(sum_of_field_bits / 8)` bytes.
3. All field types must have a known bit width. Pointers, slices,
   strings, structs (except nested bitpacked), and Lists are not
   allowed. Compile error: "bitpacked fields must be integer, bool,
   or bitpacked struct type."
4. `bool` occupies 1 bit. `true` is `1`, `false` is `0`.
5. Non-byte-sized integer types are valid field types (see below).
6. Nested `@[bitpacked]` structs are allowed; their bits are inlined.

**Field access** uses the same dot syntax as regular structs. The
compiler generates shift-and-mask operations:

```
var flags = Flags { enabled: true, priority: 5, mode: 12 }
let p = flags.priority        // extracts bits, returns u3
flags.mode = 3                // inserts bits
```

**Pointers to bitpacked fields** are a compile error. The field may
not be byte-aligned:

```
let f = Flags { enabled: true, priority: 5, mode: 12 }
let p = &f.priority     // error: cannot take address of bitpacked field
```

**Casting** to and from the backing integer type:

```
let flags = Flags { enabled: true, priority: 5, mode: 12 }
let byte = flags as u8    // 0b_1_101_1100 = 0xDC

let flags2 = 0xDCu8 as Flags
// flags2.enabled == true, flags2.priority == 5, flags2.mode == 12
```

The backing integer type is the smallest unsigned integer that holds
all bits: `u8` for 1-8 bits, `u16` for 9-16, `u32` for 17-32,
`u64` for 33-64.

**Non-byte-sized integer types:**

To support bitpacked structs, With provides integer types with
non-standard widths:

```
u1, u2, u3, u4, u5, u6, u7     // unsigned sub-byte
i1, i2, i3, i4, i5, i6, i7     // signed sub-byte
u12, u21, u24                    // selected wider non-standard widths
```

When used as local variables, non-byte-sized integers are stored in
the next larger standard-width register (e.g., `u3` occupies an `i32`
register with the upper bits zeroed). Arithmetic works normally; the
result is masked to the type's range.

### 4.3c Collection Literals

Bracket literals are With's one collection-literal family. The
element form builds sequences and sets; the `key: value` form builds
maps. Brackets make a `List` (D113); another collection is built where its
type is demanded, as with numeric literals (§4.2.1) and enum variant
shorthand (§4.4). `List[T]` is the growable sequence (D118); `Vec` names no
type, and writing it is an error that suggests `List`:

```
let a = [1, 2, 3]                      // List[isize]: brackets make a List
let v: List[i32] = [1, 2, 3]            // List[i32]: the demand types the elements
let t: [i32; 4] = [1, 2, 3, 4]         // fixed array: its type is demanded
for flag in ["-v", "-q"]: apply(flag)  // List[str]; never grown or kept
print(total([1, 2, 3]))                // fn total(xs: &List[i32])
var ys = []                            // List: `push` says what it holds,
ys.push(big)                           // and `big: i64` its element type
let s: HashSet[str] = ["a", "b"]       // HashSet: a set is demanded
let o: BTreeSet[i32] = [3, 1, 2]       // BTreeSet: a set is demanded

let colors = ["red": 0xFF0000, "green": 0x00FF00]
// HashMap[str, isize] — the map-literal default

let ranks: BTreeMap[str, i32] = ["a": 1, "b": 2]

let empty: HashMap[str, i32] = [:]     // the empty map literal
let none: List[i32] = []                // empty sequence (type from context)
```

**Rules:**

1. A bracket literal is a `List[T]`, unless the demanded type is another
   collection that can be built from a list, such as a fixed array or a
   set. Then the literal builds that collection. The collections built
   from a list are `List[T]`, `HashSet[T]`, `BTreeSet[T]` and the fixed
   array `[T; N]` (§4.3a). An annotation may name the collection without
   its arguments, and the elements decide them: `let w: List = [1, 2, 3]` is
   a `List[isize]`.

   The element type comes from the elements, or from the demand: a
   parameter, a typed place assigned to or from, a return, or a method
   only one collection has (`push`). An empty literal waits for the first
   push or the first use to say what it holds. Uses that demand two
   different types are an error at the second, naming both. Demands are
   taken from the literal's own function only; a private module-level
   binding's demands are taken from its own module, and a `pub` binding
   states its type. A slice demand supplies the
   element type to a literal in argument position and views it; it demands
   no collection (a `List` coerces to `[]T`, §4.8a; D126). The repeat
   form `[value; N]` follows the same rule: a `List` of N elements unless a
   fixed array is demanded (D113).

   A literal that is never pushed, grown, moved out, stored or retained
   does not touch the heap: it is placed on the stack, or in static data
   when its elements are constants. This is a guaranteed lowering, not an
   optimization the compiler may skip (D119). The program cannot tell the
   difference.

   Duplicate constants in a set literal warn: `["a", "a"]` demanded as a
   set is almost always a typo. A `List` keeps every element: `let v =
   ["a", "a"]` is a `List[str]` of length 2, and `v[0]` and `v[1]` are both
   `"a"`.

2. The map form `[k: v, ...]` defaults to `HashMap[K, V]`. When the
   expected type is `BTreeMap[K, V]`, it builds that instead. `[:]`
   is the empty map and requires an expected map type.
3. Set and map construction from literals follows insertion order;
   for duplicate keys/elements, later entries win (last-write,
   matching repeated `insert`).
4. Element and map forms cannot be mixed in one literal.
5. The map form requires the target's key type to satisfy the
   container's bound (`Key` for `HashMap`, `Ord` for
   `BTreeMap`), checked as for any construction.

There are no brace-delimited collection literals; `{ }` remains
blocks, struct literals, and record update. The colon key separator
is unambiguous inside brackets (array types and repeats use `;`,
§4.3a).

Enums are declared with the `enum` keyword using either an indented
block or inline braces:

```
enum Shape:
    Circle(radius: f64)
    Rectangle(w: f64, h: f64)
    Triangle(a: f64, b: f64, c: f64)

enum Direction { North | South | East | West }
```

An optional leading `|` is allowed in block form:

```
enum Shape:
    | Circle(radius: f64)
    | Rectangle(w: f64, h: f64)
    | Triangle(a: f64, b: f64, c: f64)
```

**Variant constructors are importable and usable unqualified:**

```
use Shape.{Circle, Rectangle, Triangle}

let s = Circle(5.0)            // idiomatic
let s = Shape.Circle(5.0)      // also valid, fully qualified
```

The standard library prelude automatically imports:
- `Option.{Some, None}`
- `Result.{Ok, Err}`

These never require qualification in normal code.

**Variant shorthand (`.Variant`):**

When the expected type is statically known from context, variant
names may be prefixed with `.` instead of the full type path:

```
enum Role { Admin | Member | Guest }

// Return type is known → .Member is unambiguous
fn default_role -> Role: .Member

// Match subject type is known → .Admin, .Member, .Guest work
fn describe(role: Role) -> str:
    match role:
        .Admin   => "Administrator"
        .Member  => "Member"
        .Guest   => "Guest"

// Parameter type is known → .Urgent works
fn send(msg: str, priority: Priority): ...
send("hello", .Urgent)

// Struct field type is known → .Member works
let user = User { name, email, role: .Member, active: true }
```

The compiler infers the type from: return type annotations, match
subject type, function parameter types, struct field types, variable
type annotations, and generic type arguments. If the type cannot be
inferred, the compiler requires the full path and suggests it:

```
// ERROR: cannot infer type for `.Member`
let x = .Member
//      ^^^^^^^ help: specify the type: `Role.Member`
```

**Qualified patterns in `match`:**

Match patterns may use qualified `Type.Variant` syntax:

```
fn describe(c: Color) -> str:
    match c:
        Color.Red   => "red"
        Color.Green => "green"
        _           => "other"
```

Qualified patterns also work with payloads:

```
fn area(s: Shape) -> f64:
    match s:
        Shape.Circle(r)       => 3.14159 * r * r
        Shape.Rectangle(w, h) => w * h
        _                     => 0.0
```

The compiler validates that the qualifying type matches the match
subject type, producing a compile error for mismatches.

**Auto-generated accessor methods:**

Every enum variant with data automatically generates accessor methods.
For a variant `Foo(T)`, the compiler generates:

```
fn is_foo(self: &MyEnum) -> bool
fn as_foo(self: MyEnum) -> Option[T]         // by value (moves)
fn as_foo_ref(self: &MyEnum) -> Option[&T]   // by shared ref
```

Method names are the variant name converted to `snake_case`.

```
enum Token:
    | TInt(i64)
    | TStr(str)
    | TBool(bool)
    | TNull

// Auto-generated:
// .is_tint() -> bool
// .as_tint() -> Option[i64]           .as_tint_ref() -> Option[&i64]
// .as_tstr() -> Option[str]           .as_tstr_ref() -> Option[&str]
// .as_tbool() -> Option[bool]         .as_tbool_ref() -> Option[&bool]
// (no .as_tnull — no data)
```

The `_ref` variants are essential for navigating tree structures
without cloning:

```
enum JsonValue:
    | Null | Bool(bool) | Number(f64) | Str(str)
    | Array(List[JsonValue]) | Object(HashMap[str, JsonValue])

// Navigate a JSON tree without cloning anything:
let stars = config
    .as_object_ref()?
    .get("meta")?
    .as_object_ref()?
    .get("stars")?
    .as_number_ref()
    ?? &0.0
```

These compose with optional chaining and `??`:

```
// Extract a value you know is there (test/prototype code)
let b = self.expect_token("bool")?.as_tbool() ?? unreachable()

// Safely check and extract by reference
let name = token.as_tstr_ref()?.to_upper()

// Filter a collection
let strings = tokens.iter()
    |> filter(t => t.is_tstr())
    |> map(t => t.as_tstr_ref().unwrap())
    |> collect[List]()
```

For variants with multiple fields, `.as_variant()` returns
`Option[(A, B)]` (a tuple):

```
enum Shape:
    | Circle(radius: f64)
    | Rectangle(w: f64, h: f64)

shape.as_circle()       // Option[f64]
shape.as_rectangle()    // Option[(f64, f64)]
```

Unit variants (no data) generate only `.is_variant()`.

These methods are generated unconditionally for all enums — no
`@[derive]` needed. They are always available.

### 4.3d Vector Types

`Vector[T, N]` is a SIMD vector: `N` lanes of `T`, computed lane-wise.
The element comes first, then its count, as in every array spelling
(§4.3a); the previous spelling `Vector[N, T]` is retired (D119
Amendment 1, ruled 2026-10-12).
`N ≥ 1` is a compile-time constant and `T` is a primitive integer or
floating type (§4.1). `Mask[N, W]` is `N` lanes of a lane-wide boolean
`W` bits wide (`W` ∈ 8, 16, 32, 64, 128); a lane-wise comparison of
`Vector[T, N]` yields `Mask[N, width(T)]`, which is what `m.select(a, b)`
and the hardware take.

**Aliases.** `f32x4`, `i32x8`, `u8x16`, … name `Vector[T, N]`, and
`m32x4`, `m8x16`, … name `Mask[N, W]`, for the native widths
(`N × width(T)` ∈ 128, 256, 512 bits). An alias is presentation: it
denotes the same type, it is what `c_import` prints for a C vector type
(§16.1), and it is the everyday spelling. Generic code spells the
parameterized form:

```
fn dot[N](a: Vector[f32, N], b: Vector[f32, N]) -> f32:
    (a * b).reduce_add()

let v = f32x4(1, 2, 3, 4)       // f32x4 is Vector[f32, 4]
```

**Layout.** A vector has the target's representation for that shape,
recorded in the ABI document (`docs/abi/with-abi.md`). On every
supported target `N × size(T)` rounds up to a power of two, so a
non-power-of-two `N` is legal in the generic (`Vector[f32, 3]` is 16
bytes and 16-aligned, as clang's `ext_vector_type(3)` is) but has no
alias. A shape the target has no register for is still a value; the
compiler lowers it. `Vector` and `Mask` are `Copy`.

**Construction and splat.** `f32x4(1, 2, 3, 4)` and
`Vector[f32, 4](1, 2, 3, 4)` take exactly `N` values of `T`. A scalar
broadcasts to every lane in the two places that have one meaning:

- a literal in a vector context: `let v: f32x4 = 0`;
- a scalar operand, literal or variable, on either side of a lane-wise
  operator with a vector — arithmetic, comparison, bitwise, or a shift
  amount: `v * 2.0`, `s * v`, `0.0 < v`, `0xff & v`, `v >> 2`.

A scalar variable bound alone as a vector is refused: `let v: f32x4 = s`
is spelled `f32x4.splat(s)`, because that is the one place where a type
mistake (a vector was meant) would silently become a broadcast.

**Lanes.** `v[i]` reads lane `i` and `v[i] = x` writes it (§4.3a's array
rules: a constant index is checked at compile time, a runtime index
panics out of range). For `N ≤ 4` the components are `.x .y .z .w`, and
a swizzle names lanes in any order and count: `v.xy`, `v.wzyx`, `v.xxxx`
yield `Vector[T, len]`. This is clang's `ext_vector_type` swizzle
(Clang Language Extensions, "Vectors and Extended Vectors"), which that
half of the C world already writes; it is not an invention.

**Operators.** `+ - * / %`, and for integer lanes `& | ^ << >>` and `~`,
are lane-wise and follow §4.2 per lane. `== != < <= > >=` are lane-wise
and yield a `Mask`. `m.select(a, b)` picks per lane: `a`'s lane where
`m` is true, `b`'s where it is false. `m.all()` and `m.any()` reduce a
mask; `reduce_add`, `reduce_mul`, `reduce_min`, `reduce_max`,
`reduce_and`, `reduce_or` and `reduce_xor` reduce a vector.

**Masks.** `m32x4(true, false, true, true)` and `m32x4.splat(true)`
construct a mask as a vector is constructed, and a `bool` literal in a
mask context broadcasts (`let m: m32x4 = true`). `m[i]` reads lane `i`
as a `bool`, and `m[i] = b` writes it. `&`, `|` and `^` combine masks of
the same shape lane-wise, a `bool` operand broadcasting as a scalar does
(#Construction and splat), and `not m` negates each lane; `not` is the
one spelling, so `~m` is refused. `and` and `or` are refused on a mask:
they short-circuit, and lanes cannot. Masks of different widths do not
combine; `m as Mask[4, 8]` converts the width. A scalar `a` or `b` of
`m.select(a, b)` broadcasts as an operator's scalar operand does. Each of
these has more than one meaning and is refused: `m == n` (a whole-mask
`bool`, or a lane-wise mask — spelled `(m ^ n).any()` or `not (m ^ n)`);
a cast between a mask and a vector, and `.bits()` or `.from_bits` on a
mask (a true lane as `1` or as `-1`); `.x`-style components on a mask
(its lanes are `m[i]`). The width is representation, not meaning: every
width holds the same lane booleans, which is why `W` reaches 128 for
128-bit lanes.

**Casts.** `v as i32x4` converts lane-wise, under §4.2.6 for each lane
(an implicit narrowing is refused as it is for a scalar). `v.bits()`
reinterprets the bytes as the unsigned integer vector of the same lane
width (`f32x4.bits(): u32x4`) and `Vector[T, N].from_bits(u)` reverses
it: a change of representation is a default, a change of meaning is
spelled (§2).

### 4.3e Shapes and anonymous records

A shape is a nonempty set of uniquely named, typed fields. For example,
`{ x: i32, y: i32 }` is a shape type. Equal names and equal field types
give the same type in every package, in any order. A shape has no
private fields, defaults, inherent methods or custom destructor.
`type P = { x: i32 }` names that shape. `type P { x: i32 }` creates a
nominal type. A transparent alias cannot refer to itself, directly or
indirectly, even under indirection. A recursive record requires a declaration.

**Braces.** In a body position (§§30.3–30.4, 30.8), the opening brace
begins the body. In a pattern it opens a named record pattern. In an
expression, `{ base with x: 1 }` is a record update (§4.3), including
when `base` is a shape. Otherwise an initial identifier
followed by `:` or `,` begins a record literal. Other expression braces
open blocks. Thus `{ x }` yields `x`, `{}` is an empty block, and
`{ x, }` is shorthand for `{ x: x }`. This applies in lambda and match
results, colon bodies and interpolations. A record at the start of a
condition requires parentheses. A field list written directly in a
function's body braces requires an inner literal or a colon body.
In each case the diagnostic gives the corresponding correction.

**Construction.** Each field is an initializer or the same-name
shorthand of §4.3. Initializers run once in written order. Duplicate
fields are an error. A demanded declared record or distinct shape is built
directly, subject to its ordinary visibility and default rules. Without
such a demand the literal forms a shape. All shape fields are required.
Operands bind before demand fills any remaining unknowns. A field left
unconstrained takes its type from uses of the binding as in §4.3c.
The diagnostic for conflicting uses appears at the second use and
identifies both. Otherwise the ordinary literal default applies.
A conversion never binds an unknown. An existing shape cannot implicitly
become a declared record. The diagnostic distinguishes the two and
identifies both declarations when nominal types differ.

**Operations.** Field access, mutation, update and named patterns
follow the record rules. A pattern may bind one name as `{ x }` or omit
fields with `..`. Positional shape patterns are invalid. Tuple rules
apply componentwise to value and resource classification, derivation,
views, materialization and unannotated bindings (§§2.3, 3.8, 3.8b,
4.8, 11.8). Type identity, comparison, hashing, reflection, formatting,
serialization and destruction use ascending byte-wise field-name order.
Fields lie inline in decreasing alignment order, with ties broken by
ascending byte-wise name. A shape has no C layout and cannot cross a C boundary.

**Width.** At any value demand for a known shape, including a binding,
argument, return or field initializer, a shape or declared record can
supply the requested fields. Each must be visible at that site (§18.3)
and have exactly the requested type. Width never changes a field type,
recurses into a tuple, collection, option or other enclosing type, or
removes a distinct identity. An exact type match needs no width conversion.

Ownership depends on all fields, including private ones.

1. If every selected field is a value, the conversion observes the source
   and copies those values. The source remains usable. This includes a
   borrowed source and a source with its own custom destructor.
2. If a selected field is a resource and all remaining fields are values
   without custom destructors, the conversion consumes the entire source.
   A borrowed source, a conflicting live view or a source with its own
   custom destructor prevents this transfer. Otherwise each selected
   field transfers once and the remaining values are dropped (§2.2).
3. If a selected field is a resource and an omitted field is a resource
   or has a custom destructor, the conversion is refused. The diagnostic
   identifies the omitted field and shows an explicit destructure that
   retains it. A width conversion never destroys a resource.

A parameter of type `&{ x: i32 }` or `mut p: { x: i32 }` uses §11.2's
implicit bound. No temporary narrowed record intervenes. In any other
position a view of a shape requires the exact shape. On a mismatch the
diagnostic suggests the by-value form where available.

### 4.4a Discriminant Enums

Enums can specify an integer representation type and explicit discriminant
values for each variant. Discriminant enums use the `enum` keyword with a
representation type:

```
enum Color: i32:
    Red = 1
    Green = 2
    Blue = 4
```

Inline form is also supported:

```
enum Color: i32 { Red = 1, Green = 2, Blue = 4 }
```

The type after the first colon is the **representation type** — an integer type
(`i8`, `i16`, `i32`, `i64`, `u8`, `u16`, `u32`, `u64`) that determines the
underlying storage. Each variant
is assigned an explicit integer value with `= N`.

An enum with no representation type and an explicit `= N` on any variant is a
discriminant enum in the default integer representation, payload variants or
not.

**Auto-incrementing:** If a variant omits the `= N`, it defaults to the previous
variant's value plus one (or zero for the first variant):

```
enum Status: i32:
    Pending = 0
    Active          // 1 (auto)
    Suspended = 10
    Archived        // 11 (auto)
```

**Discriminant enums with payloads:** Variants can carry associated data just
like regular enums, combined with explicit discriminant values:

```
enum Msg: i32:
    Quit = 0
    Move(i32, i32) = 1
    Write(str) = 2
```

When any variant has a payload, the LLVM representation is a tagged union
`{ repr_ty, [max_payload_size x i8] }` — the same layout as regular enums but
with the tag being the discriminant value. Pattern matching extracts payloads
the same way as regular enums.

**`@[flags]` attribute:** For bitflag enums, `@[flags]` changes auto-increment
to power-of-two doubling:

```
@[flags]
enum Perms: i32:
    Read         // 1 (default first)
    Write        // 2
    Execute      // 4
```

Bitwise operations work naturally since the enum **is** its integer value.
An `@[flags]` enum with no representation type doubles the same way in its
default integer representation; the attribute is never ignored.

**`@[specified]` attribute:** For boundary-facing discriminant enums,
`@[specified]` requires every variant to provide an explicit value.
It is intended for wire formats, file formats, FFI constants, protocol
messages, and other values where auto-increment would make source
ordering part of the external ABI.

```
@[specified]
enum MessageType: u16:
    Ping = 1
    Pong = 2
    Data = 3
```

`@[specified]` requires an explicit integer representation type and
rejects any variant without `= value`:

```
@[specified]
enum MessageType: u16:
    Ping = 1
    Pong       // ERROR: @[specified] requires explicit variant values
```

**Conversion:** `Type.from_int(n)` converts an integer to `Option[Type]`,
returning `.None` for values that don't match any defined discriminant:

```
let c = Color.from_int(2)    // Some(Color.Green)
let x = Color.from_int(99)   // None
```

`from_int` exists only on an enum whose variants are all unit variants. No
value of the enum exists for a payload variant's discriminant alone, so on an
enum with a payload variant a `from_int` call is a compile error naming that
variant.

**Casting:** `value as i32` extracts the underlying integer (identity cast).

### 4.4b The Values of a Type

```
pub trait Values:
    fn values() -> []Self
```

`Values` is declared in `std.traits` and is in the prelude. `T.values()` is
a slice of a constant table holding the declared values of `T` in
declaration order. The slice views a constant: it may be kept for the life
of the program, and the call allocates nothing.

```
enum Tier { Free | Pro | Enterprise }

for tier in Tier:
    print(tier)

let n = Tier.values().len()         // 3

fn names[T: Values + Display]() -> List[str]:
    [f"{v}" for v in T]
```

**Who implements it.** The compiler, for every enum none of whose variants
carries a payload, generic or not, and for `bool`, which yields `false`
then `true`. No other type implements it. An `impl Values for T` written by
hand is an error, and a type that implements `Values` declares no function
named `values` of its own.

**The loop.** A type name in the iterable position of a `for` clause or a
comprehension clause means that type's `values()`: `for v in Tier` is `for
v in Tier.values()`.

1. The element is the type, by value.
2. An alias of such a type, a module-qualified name (`billing.Tier`) and
   an instance of a generic enum (`Slot[i32]`) are that type. A binding of
   the same name is a value and is iterated as one.
3. A type parameter is iterated only under the written bound: `fn
   every[T: Values]()` may write `for v in T`. The bound is written where
   the parameter is declared. It is declared, where most operations on a
   type parameter are not (§11.2), because that a function runs once per
   value of its type is a promise to its caller.
4. A type name is not a value anywhere else. `let x = Tier` is an error,
   and `t in Tier` is not a membership test.

**Which values.**

1. Declaration order, never value order: `enum Odd: i32 { Big = 9, Small =
   1, Mid = 5 }` yields 9, 1, 5. A discriminant enum (§4.4a) yields its
   variants, not the integers between them.
2. An `@[flags]` enum yields every declared variant, a composite declared
   by value included. These are the named flags, not every value of the
   type: `Read | Write` is a value of the enum whether or not a variant
   names it, and the loop does not produce combinations.
3. An enum with no variants yields the empty slice.

**What does not implement it.** An enum with a payload variant, including
a payload that is itself finite; the error names the first such variant. A
C header's enum, which is an integer type with constants (§16). Any other
type.

**Cost.** A program that never uses a type's `values()` has no table for
it: the table is emitted in each compiled unit that uses it, and nowhere
else. A package's interface records nothing about `Values`.

**Compile time.** `values()` and a loop over a type name work in
compile-time code. `T.variants()` (§17.2) is a different thing: a
compile-time description of each variant of any enum, with no run-time
form; `T.values()` is the values themselves.

**The order of an enum's variants is part of its interface.** Reordering
the variants of a public enum changes what `values()` yields, and adding a
variant adds an iteration to every loop over the type, as it makes every
`match` without a wildcard incomplete.

### 4.5 Distinct Types

A distinct type can wrap a shape directly or through an alias. A brace
literal demanded as that distinct type constructs it directly (§4.3e).
An existing value crosses the wrapper boundary only by explicit `as`.
Two distinct types over the same shape never convert implicitly.

```
type UserId = distinct i64
type Meters = distinct f64
```

Zero-cost wrappers that prevent accidental mixing of semantically
different values.

A literal whose underlying type matches a demanded distinct type (a return
type, an annotated binding, a parameter, a field, an `Option`/`Result`
payload, or a view) takes the distinct type directly: `fn none() -> UserId: 0`,
`let m: Meters = 2.5`, `const N: Name = "lit"`, `let f: Flag = true`
(D153, D301). An unsuffixed numeric literal is checked at the underlying
type's width. An already-typed value still crosses the wrapper boundary
only by explicit `as`.

Casting an owned value into or out of its distinct type (`s as Name`,
`n as str`) moves it: the distinct type has its underlying type's
destructor. A cast whose target is a view (`n as &str`), or any cast through
a reference, borrows and yields a view.

### 4.6 Type Inference

Bidirectional, local inference. Inside function bodies, types are
inferred. At module boundaries, types must be explicit. Inference does
not cross compilation unit boundaries.

### 4.7 Ranges

```
0..10       // exclusive: 0, 1, 2, ..., 9
0..=10      // inclusive: 0, 1, 2, ..., 10
```

Ranges are values of type `Range[T]` or `RangeInclusive[T]`, spellable
as parameter and return types. A range's bounds are its `start` and
`end`, read-only. A range has `iter()` for every `T` with a one and an
order (`T: One + Ord`), the iterator yielding the values from `start`
toward `end` (through it for `..=`), and implements `Contains[T]` for
ordered types, making ranges usable in `for` loops, pipelines (§13.5),
slicing, pattern matching, and membership tests.

Ranges are ordinary first-class values: they can be stored in
variables, passed to functions, and returned like any other value.

```
for i in 0..n:
    process(i)

let window = 100..200
publish_window(window)

let slice = data[2..5]         // elements at index 2, 3, 4

if x in 1..=100:               // membership test (§9.9)
    handle_valid(x)

match code:
    200..=299 => "success"
    400..=499 => "client error"
    _         => "other"
```

---

### 4.8 Tuples

Tuples are anonymous product types for quick groupings of values:

```
let pair: (i32, str) = (42, "hello")
let triple = (1.0, 2.0, 3.0)       // type inferred: (f64, f64, f64)
```

**Destructuring:**

```
let (x, y) = get_position()
let (first, _, third) = triple      // _ ignores a field
let (head, ..rest) = tuple5         // ..rest captures remaining
```

**Access by index:**

```
let x = pair.0                       // 42
let s = pair.1                       // "hello"
```

**Use in generics and containers:**

```
fn swap[A, B](pair: (A, B)) -> (B, A):
    (pair.1, pair.0)

// HashMap iteration yields (&K, &V) views
for (key, value) in map:
    print(f"{key}: {value}")

// Functions can return multiple values naturally
fn divmod(a: i32, b: i32) -> (i32, i32):
    (a / b, a % b)
```

**Ownership:** Tuples follow normal ownership rules. A tuple is
`Copy` if all elements are `Copy`. A tuple is `Send` if all elements
are `Send`. Ephemeral elements make the tuple ephemeral.

**Unit:** The unit type `Unit` is equivalent to the empty tuple `()`.

**Unit elision:** When a function, method, or variant constructor
expects a single argument of type `Unit`, the argument may be
omitted. The compiler inserts `()` automatically:

```
unwrap_or()   // desugars to .unwrap_or(())
Some()        // desugars to Some(())
```

In practice, `Ok()` is rarely needed because of implicit `Ok`
wrapping (§4.9). But Unit elision still helps with other types.

**Applicability:** Unit elision applies **only when the expected
parameter type is statically known to be `Unit`** at the call site
via bidirectional type inference. It does NOT apply to unconstrained
generics:

```
unwrap_or()          // OK: Option[Unit].unwrap_or → expected Unit

fn id[T](val: T) -> T: val
id()                 // ERROR: expected 1 argument, got 0
                     // T is unconstrained — elision does not apply
```

More examples:

```
// These patterns used to need Ok() — now just let the function end:
async fn send_email(to: &str, body: &str) -> Result[Unit, SmtpError]:
    transport.send(to, body).await?
    // implicit Ok(()) — just end the function

fn run_migrations -> Result[Unit, DbError]:
    for m in migrations:
        m.execute(&conn)?
    // implicit Ok(()) — no ceremony needed

// unwrap_or with Unit still uses elision
let _ = cache.set(key, value).await.unwrap_or()   // instead of .unwrap_or(())
```

### 4.8a Slices

Slices are borrowed views into contiguous memory (arrays, Lists):

```
[]T         shared (immutable) slice
[]mut T     exclusive (mutable) slice
```

A slice is a fat pointer: `(ptr: *const T, len: usize)`. It does
not own the data — it borrows from an array, List, or other
contiguous storage.

```
fn sum(data: []f32) -> f32:
    var total: f32 = 0.0
    for i in 0..data.len():
        total = total + data[i]
    total

let arr: [f32; 4] = [1.0, 2.0, 3.0, 4.0]
let s = sum(arr[..])      // slice of entire array
let s2 = sum(arr[1..3])   // slice of elements 1, 2
```

Slices are ephemeral (§5) — they cannot be stored in structs (a
persistent relationship to elements is what handles, §6, are for).
Returning a slice from a function is checked by §21.1 Rule 6: the
result is tied to the intersection of its possible origin parameters'
lifetimes, and the program is rejected if any possible origin dies
before the view's last use. Bounds-checked in debug mode.

**String slices.** A range index on a `str` or `&str` — `s[a..b]`, `s[a..]`,
`s[..b]`, `s[..]` — is a `&str` view of the bytes from `a` to `b`, with the
origin and ephemerality of any view (§5, §21.1). Offsets are byte offsets. An
offset past the end, or one that falls inside a UTF-8 character, panics.

```
let s = "hello, world"
let head = s[..5]        // "hello"
let rest = s[7..]        // "world"
```

**Exclusivity rules for `[]mut T`:** a mutable slice is an exclusive
view of its range. While a `[]mut T` is live (NLL: until its last
use), the borrowed range may not be read or written through any other
path — creating one invalidates outstanding `&T` and `[]T` views of
the same place, and creating a second overlapping `[]mut T` is
rejected (§21.1 Rule 1). Disjoint mutable views are obtained
explicitly:

```
let (left, right) = data.split_at_mut(mid)
// left: []mut T over [0, mid)   right: []mut T over [mid, len)
```

The standard library must provide `split_at(i)` and `split_at_mut(i)`
on slices, arrays, and `List[T]`. As with array indices (§3.6), range
disjointness is not inferred at compile time — `split_at_mut` is the
safe primitive for simultaneous mutable access to disjoint ranges. In
parameter position, `[]T` and `[]mut T` follow §3.8's borrow mode:
the caller's collection coerces to the slice view, and the caller's
binding remains valid after the call (for `[]mut T`, the exclusive
borrow ends when the callee returns).

### 4.9 Implicit `Ok` Wrapping

When a function's return type is `Result[T, E]`, the compiler
automatically wraps the final expression:

- If the last expression has type `T` (not `Result`), it's wrapped
  in `Ok(...)`.
- If the function returns `Result[Unit, E]` and the block ends with
  a statement (no trailing expression), `Ok(())` is returned.
- `?` still early-returns `Err` as normal.

```
// Before: manual Ok wrapping
fn get_user(id: i32) -> Result[User, DbError]:
    let row = db.query("SELECT ...", id)?
    let user = User.from_row(row)
    Ok(user)

// After: implicit Ok wrapping
fn get_user(id: i32) -> Result[User, DbError]:
    let row = db.query("SELECT ...", id)?
    User.from_row(row)                   // auto-wrapped in Ok(...)

// Result[Unit, E] — no trailing expression needed
fn save_all(items: &List[Item]) -> Result[Unit, DbError]:
    for item in items:
        db.insert(item)?
    // implicitly returns Ok(())

// Explicit Err still works normally
fn validate(age: i32) -> Result[Unit, ValidationError]:
    if age < 0: return Err(.InvalidAge)
    if age > 150: return Err(.InvalidAge)
    // implicitly returns Ok(())
```

**The rule is simple:** `?` handles the sad path. The happy path
just returns the value. No wrapping needed.

**When implicit wrapping does NOT apply:**

- If the last expression already has type `Result[T, E]`, no
  wrapping occurs (would produce `Result[Result[T, E], E]`).
- If the return type is not `Result`, implicit Ok wrapping doesn't
  apply (but see §4.10 for implicit default return).
- Explicit `Ok(...)` and `Err(...)` still work everywhere.

**Guideline:** Tuples above 3 elements should usually be replaced
with a named struct for readability. The compiler does not enforce
this, but `with fmt` may suggest it.

### 4.9a Value to Option

**Value to Option.** Where an `Option[T]` is demanded and the expression
has type `T`, the expression is `Some(expression)`. `None` and an
expression already of type `Option[T]` are taken as they are. The
conversion applies once, at the demand; it never applies where no type is
demanded. The conversion does not participate in inference; it applies
only once the demanded type is known.

Demand propagates into the arms of an `if` and a `match` and into a
block's tail the way demand already propagates there, so arms may mix `3`
and `None` under an `Option[i32]` demand; a function's tail and a
collection literal's elements are demand sites too. An operator's
operands are not demand sites: `opt == 3` is an error. Where no type is
demanded because the return type is inferred, §9.1's `None`-beside-a-value
join (D141) applies instead; it is a join, not this conversion.

The conversion is the second of a demand's two phases (mission.md, law
2): a demand first binds the unknowns the expression's own signature
leaves open, then the conversion applies between two known types and
binds nothing; and an expression's own operands bind before the outer
demand fills what remains. `let x: Option[i32] = ident(3)` with
`fn ident[T](t: T) -> T` is `Some(ident(3))` at `T := i32`, never
`ident(Some(3))`.

```
fn first(x: Option[i32]) -> i32: x.unwrap_or(0)
first(3)                         // Some(3)
let slot: Option[&str] = name    // Some(name)
type Box { cb: Option[extern "C" fn(i32) -> i32] }
Box { cb: twice }                // Some(twice)
```

*Commentary.* "Once" is the guardrail: a bare `T` offered where
`Option[Option[T]]` is demanded becomes `Some(x): Option[T]`, which then
mismatches and is refused, so nesting is never guessed. "Does not
participate in inference" keeps `fn first[T](x: Option[T])` called as
`first(3)` an error until `T` is known by other means: the conversion
never solves a type variable (Swift lets promotion take part in solving,
which is the source of its overload-resolution cost and surprising picks).
(D103, 2026-10-07.)

### 4.10 Implicit Default Return

When a function's return type implements the `Default` trait and the
body's last expression is `Unit` (a statement like `print`), the
compiler implicitly returns `T.default()`.

The implicit default applies only when the tail's own type is `Unit`. A
tail of any other type is the body's value: it must match the declared
return type or it is a type error. The compiler never discards a tail's
value to substitute `T.default()`.

```
// Before: manual trailing 0
fn demo_strings -> i32:
    let hello = "Hello, C interop!"
    puts(hello)
    print(f"strlen = {strlen(hello)}")
    0                                      // annoying boilerplate

// After: implicit default return
fn demo_strings -> i32:
    let hello = "Hello, C interop!"
    puts(hello)
    print(f"strlen = {strlen(hello)}")
    // implicitly returns 0 (i32.default())
```

**The `Default` trait:**

```
trait Default:
    fn default -> Self
```

Built-in implementations:

| Type | `default()` |
|------|-------------|
| `i8`, `i16`, `i32`, `i64` | `0` |
| `u8`, `u16`, `u32`, `u64` | `0` |
| `usize` | `0` |
| `f32`, `f64` | `0.0` |
| `bool` | `false` |
| `str` | `""` |
| `Option[T]` | `None` |
| `List[T]` | empty list |
| `HashMap[K, V]` | empty map |
| `HashSet[T]` | empty set |

User types can implement `Default` manually or via `@[derive(Default)]`
(requires all fields to implement `Default`):

```
@[derive(Default)]
type Config {
    port: i32,          // defaults to 0
    debug: bool,        // defaults to false
    name: str,          // defaults to ""
}

fn make_config -> Config:
    print("Creating default config...")
    // implicitly returns Config.default()
```

**Interaction with implicit Ok wrapping:**

Both features compose. If the return type is `Result[T, E]` and the
body ends with a `Unit` statement, implicit Ok wrapping takes
priority (returns `Ok(T.default())` if `T` implements `Default`, or
`Ok(())` if `T` is `Unit`).

**When implicit default return does NOT apply:**

- If any path in the body explicitly returns a value (a `return expr`
  or a non-Unit tail expression on another branch), implicit default
  return does not apply — a function that demonstrably produces
  values elsewhere but falls off the end is reported as a missing
  return, not defaulted. The implicit default exists for functions
  that never spell a return value (entry points, handlers); it never
  papers over a forgotten one.
- If the last expression has a non-Unit type, no default insertion
  occurs (the expression is the return value as usual).
- If the return type does not implement `Default`, the compiler
  reports a type mismatch as usual.
- If the return type is `Unit`, no return value is needed (already
  handled).
- Explicit return values always work and are never overridden.

**Implicit unreachable on unproven paths:** If the compiler cannot
statically prove that all code paths return a value of the declared
return type, it silently inserts `unreachable` at the function exit.
If this path is reached at runtime, the program panics with a
diagnostic that includes file and line. You may add an explicit
`unreachable` for clarity, but it is never required.

---
