# D284 review · §15.9 · Typed JSON numbers

**Ruled by Eric, 2026-12-12.** A for decimals, with one change for
integers. A token without a fraction or exponent must be exactly
representable even for a float target. Thus `16777217` fails for
`f32` and `9007199254740993` fails for `f64`. The diagnostic names
the field. [Revised wording in §15.9](../../spec/015_strings.md#159-typed-json).
The comparison below records the alternatives as presented before the ruling.

**Original question.** Does declaring a float target authorize
the same rounding as ordinary text conversion in §15.5?

**Prediction — A, 95% confidence.** A declared float requests that
width. The dynamic `Json` reader has no such instruction. Its job is to
preserve the number until a target is chosen. A typed read goes straight
from the original token to the requested type.

## What changes

A producer sends `{"rate":1.0000000000000001}`. A client reading `Json`
can still distinguish this number from `1.0`. A client declaring
`rate: f64` has chosen a type that cannot distinguish the two.

- **A. Ordinary target rounding.** The nearest representable float is
  accepted, with ties to even. A nonzero token may round to signed zero.
  Overflow to infinity is an error.
- **B. Decimal reproduction.** The destination must reproduce the token
  at its significant-digit count. The limits would be 9 digits for
  binary32 and 17 for binary64. Excess precision, nonzero underflow to
  zero and overflow are errors. This extends the new dynamic test to
  typed fields.
- **C. Rounding with a nonzero guarantee.** As in A, except that a
  nonzero number rounding to zero is an error. Swift Foundation takes
  this position. Representable subnormals are still accepted.

All three use the original token. An integer target accepts an integer
token in range. A fraction or exponent fails even when the value is
mathematically integral. A string never supplies a number. An error
identifies the JSON Pointer path. The dynamic rule, including integer
`-0` as `Exact`, remains the same in all three options.

| Token | Target | A | B | C |
|---|---|---|---|---|
| `0.1` | `f64` | nearest 0.1 | same | same |
| `0.10000000000000001` | `f64` | nearest 0.1 | same | same |
| `1.0000000000000001` | `f64` | 1.0 | error | 1.0 |
| `1.234567890123456789012345` | `f64` | nearest double | error | nearest double |
| `16777217` | `f32` | 16777216 | error | 16777216 |
| `5e-324` | `f64` | smallest positive subnormal | same | same |
| `-1e-4000` | `f64` | negative zero | error | error |
| `1e400` | `f64` | error | error | error |
| `1.0`, `1e0`, `2147483648` | `i32` | error | error | error |
| `18446744073709551615` | `u64` | maximum | same | same |

The case for B is strongest when a field represents an identifier.
At `f32` precision a read can change account 16777217 to account
16777216. B catches this declaration error. But B also accepts `0.1`,
which has no exact binary representation. Decimal reproduction does
not guarantee exact arithmetic. A field that must identify an account
can require an integer. C protects a different property. A small
positive rate cannot silently become zero, but neighboring large
identifiers can still collapse.

## What the reference implementations do

The paths and revisions below are from the local `.reference/` checkouts.
The comparison follows a JSON token to its conversion where the tree
contains that code. Several language trees ship only a number parser,
a decoding protocol or an unrelated JSON tool. Their evidence stops
there. The separate decoder sources are identified explicitly.

| Local checkout | What the code establishes |
|---|---|
| Go `1c3a1bac8b` | `src/encoding/json/decode.go:1004–1021` parses integers separately and passes the float destination's bit width to `ParseFloat`. The decoder checks the error and overflow. `src/strconv/number.go:74–89` specifies nearest rounding. `src/internal/strconv/atof_test.go:171–198` expects a range error for overflow and accepts underflow to zero. **A**, including strict integer tokens. |
| Zig `9485df42e9` | `lib/std/json/static.zig:237,779–784` parses a float at type `T`. It also tries integral decimal values for integers. `lib/std/fmt/parse_float.zig:97` expects infinity for extreme overflow. The dynamic path separately retains out-of-range text in `lib/std/json/dynamic.zig:29–44`. Supports distinct policies for typed and dynamic reads, with different overflow and integer rules. |
| Rust `5a8cd237d4f` | `library/core/src/num/imp/dec2flt/mod.rs:11–47` explains nearest-even rounding once at the target precision and the double-rounding hazard. `compiler/rustc_target/src/spec/json.rs:20` calls the external serde_json decoder. [serde_json](https://github.com/serde-rs/json/blob/master/src/de.rs#L589) rejects infinite results in its double parser. Its [f32 path](https://github.com/serde-rs/json/blob/master/src/de.rs#L1520) depends on the float_roundtrip feature. Core parsing alone cannot establish a guarantee for every serde configuration. |
| Scala 3 `72c3a66295` | `library/src/scala/collection/StringParsers.scala:315–322` delegates float and double parsing to the corresponding JVM routines. `scaladoc/src/dotty/tools/scaladoc/util/JSON.scala:6–19` constructs strings. For an actual typed decoder, [Circe](https://github.com/circe/circe/blob/series/0.14.x/modules/core/shared/src/main/scala/io/circe/Decoder.scala#L667-L705) converts JSON numbers to Float or Double and expressly permits infinity on overflow. That outcome conflicts with §15.5. |
| Mojo `33cd4694b1` | `mojo/stdlib/std/collections/string/string.mojo:2736` exposes `atof` returning Float64. `_parsing_numbers/parsing_floats.mojo:235,285–302` contains ties-to-even rounding and an infinity path. I found no typed JSON field decoder in that standard library. This is parser evidence only. |
| Vale `6fb98324` | The scan of `stdlib/src` found no typed JSON number decoder. `Backend/src/metal/readjson.cpp:157` recognizes a compiler type tag. The bundled C++ library uses `strtof` and `strtod` in `Backend/src/json.hpp:6851–6859` and rejects nonfinite parsed numbers at line 10442. That is evidence about compiler tooling only. |
| Swift `43a25b19859` | `stdlib/public/core/Codable.swift:1154–1168` separates Float and Double. `FloatingPointFromString.swift:28–29` specifies nearest-even. The [Foundation JSON decoder](https://github.com/swiftlang/swift-foundation/blob/main/Sources/FoundationEssentials/JSON/JSONDecoder.swift#L985-L999) additionally checks both finiteness and whether a zero came from a zero token. **C**. |
| jsmn `25647e6` and jq `9f778b4` | `jsmn.h:135` identifies a primitive's source span. `jq/src/jv_parse.c:534–541` selects a retained literal or a parsed double by build configuration. Both bear on retaining the original token. Neither decides what a With field declaration authorizes. |

Go most closely matches the complete proposal. Swift supplies the
strongest competing rule for underflow. None of the typed float
decoders examined requires a successful same-precision decimal
reproduction before accepting an ordinary finite result.

## With today

[§15.5](../../spec/015_strings.md#155-values-from-text) says “The result
is the nearest value of the type.” It also says “Finite text too large
for the type fails: it does not become infinity.”

The §15.9 draft reviewed at `4d0fb44ec` says “A typed read uses the
token directly and fails on loss or overflow. A decimal read as a
float uses the round-trip test at the target width.”

D125 establishes nearest-even as the float conversion precedent.
D203 distinguishes ways to report a text conversion failure. D283
requires authority for each loss. §15.5 already supplies a conversion.
The open question is whether §15.9 should impose an additional test.

I ran the stack compiler at `f5cfcb3e9` against the same tokens through
the typed reader and ordinary parsing. The reader rejected
`0.10000000000000001`, `1.0000000000000001` and `-1e-4000` as doubles.
Ordinary parsing accepted all three. Both paths rejected `1e400`.
The integer reader rejected `1.0` and `1e0`.

The token `1.0000000596046447753906250000000001` is just above the
midpoint between 1 and the next binary32 value. In With, parsing it
directly as `f32` produced a value above 1. Parsing to `f64` and then
narrowing produced exactly 1. The second route rounds twice. All
options therefore require the original token at the point of conversion.

## Mission fit

**Law 1.** *does this make the programmer state something the compiler can establish, or something with no consequence?*

A uses the declared width once. B requires a separate conversion for
ordinary rounded data. C requires one only when underflow to zero is
intended. Both extra choices matter if the field promises the
corresponding stronger guarantee.

**Law 6.** *is the programmer promising something to a reader who cannot see the body? Then spell it. Otherwise never.*

A gives `f32` and `f64` their existing text conversion contract. B makes
decimal reproduction part of every float field's public promise.
C makes preservation of nonzero magnitude part of that promise. Neither
extra condition is currently expressed by the float type itself.

**Law 14.** *What can the caller observe, rely on, or still do before and after? For every difference, where did the program authorize it?*

Under A a field declared as a float authorizes target rounding, including
underflow. The caller can rely on the nearest finite result or an
overflow error. Under B a successful read also reproduces the token at
its precision. This makes acceptance depend on how the producer printed
it. Under C a nonzero token stays nonzero, at the price of rejecting
a conversion that succeeds under §15.5. In all three, dynamic `Json`
preserves the option to choose a numeric type later.

**Recommendation.** A is the most consistent with With. The type author
has already selected the representation. The dynamic rule still
protects a caller who left that choice open. If nonzero magnitude is a
domain invariant, a field type that checks it can also reject an
explicit zero, which C would accept.

## Proposed wording for A

A typed numeric read converts the original JSON number token directly
to the target type. For `f32` and `f64`, the result is the nearest value
of that type, with ties to even (§15.5). Extra digits are accepted.
Underflow preserves the sign of zero. Overflow to infinity is an error.
An integer target requires an integer token within the target's range.
A fraction or exponent is an error even when the mathematical value is
integral. A conversion error identifies the field or element by its
JSON Pointer path.
