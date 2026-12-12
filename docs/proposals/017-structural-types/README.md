# Structural type contracts and reader measurement

These are the acceptance criteria for [D284](../../meetings/2026-12-11-D284-structural-types.md).
The 2026-12-12 reviews added five programs to the original 32. The 37
contracts include the [typed reads ruling](typed-reads.md).
The active versions live under `test/behavior` and `test/compile_errors`.
Run them with the ordinary With test runner from the repository root.

```
with test test/behavior/behav_{shape,json,d284}_*.with test/compile_errors/err_{shape,json,d284}_*.with
```

**Layer 1 baseline, 2026-12-11.** All 32 programs are red on the
release build from tree `19a08635c` (the source tree of `1a263d2fd`).
The eight behavior programs need the new syntax, types or API.
The 24 refusal programs require a specific diagnostic. A parse error or
unknown function does not demonstrate the required refusal. Diagnostic
text in these programs is proposed wording. There are no skip directives.

The table describes the contracts by topic. The original files preserve
the baseline and proposed diagnostics. The active cases check the
compiler's specific diagnostics. The old tuple-alias refusal became
`behav_d284_methods_tuple_alias.with` in layer 6.

| Contract | Programs or observable result |
|---|---|
| Identity and literals | `behav_shape_literals` covers direct demand, explicit casts, a default, shorthand, a block and update. The distinct, wrappers, remove-identity and nominal cases reject implicit crossings. |
| Order | `behav_shape_order` initializes z then a, drops a then z, reflects a then z and compares by a despite z's alignment. The records JSON case checks both wire orders. |
| Ownership | `behav_shape_observe` projects a borrowed record with a destructor. `behav_shape_width` keeps a resource alive while observing a value, mutates in place and transfers the resource once. `behav_shape_two_transfers` transfers both files. The consuming cases check borrowing, conflicting views, custom destruction and use after a move. |
| Generics and traits | `behav_shape_bound_members` uses additional visible members through a named parameter. `err_shape_implicit_member` checks that an unnamed parameter exposes only the shape's fields, even in an uncalled function. C cannot instantiate a generic, view bindings are exact, and containers and nested records are invariant. |
| JSON permissions | Local and all-public records work without a derive. A public record with a private field can opt into both or just one. A resource and a custom destructor never acquire automatic permission. |
| Errors and numbers | Nested errors carry paths. Both writers reject non-finite values. The numeric cases exercise both integer limits, exact normalization, overflow, underflow and lost digits. |
| Signed zero and construction | Both writers preserve integer `-0` verbatim and the sign of decimal zero. Parsed and hand-built exact numbers round-trip alike. `ExactNumber.new` refuses both invalid tokens and valid tokens of another kind. |

## Reader cost before the owned reader exists

Run `with run docs/proposals/017-structural-types/reader-cost.with`.
On an Apple M5 Max, Darwin arm64, the release build above produced these
medians. Each sample parses a 240-number JSON array 500 times (120,000
numbers). One warm-up per mode precedes 11 samples per mode with the
order alternating. Both paths parse the document, traverse the tokens,
obtain the text, parse to `f64` and sum the numbers. The checked path
also decides whether the decimal needs exact storage. The program checks
the count against the input.

| Input | Baseline | Checked | Increment per number |
|---|---:|---:|---:|
| 1,981 bytes, at most 15 significant digits | 14.256 ms | 14.234 ms | Within run-to-run variation |
| 2,581 bytes, 25% with 16 or 17 digits, 12.5% needing exact storage | 14.789 ms | 28.243 ms | 112 ns (91% more total) |

The prototype is deliberately bounded to positive `1.x` tokens strictly
between 1 and 2. In this interval the binary spacing is constant and
the short-input test needs only the significant digit count. Longer
inputs test whether the nearest decimal with one fewer digit round
trips, then check the nearest at the input precision. One of the eight
tokens in the second row is `1.5000000000000001`, which would round to
`1.5`. The reported difference includes the prototype's formatting and
reparsing cost. It excludes allocation and normalization of owned exact
numbers. It does not predict the throughput of the layer 7 reader.
Repeat with that reader, including exponents, subnormals, signed zero
and longer documents.

## Layer 7 integrated reader

The control and checked runs use the same owned tree, tokenizer, decimal
parser and allocation paths. Only the round-trip decision differs. The
control accepts the nearest finite float unconditionally. The checked
reader keeps the original text on loss. Each sample processes 120,000
numbers. After a warm-up, the order alternates for eleven pairs. The
harness verifies both the total and the count held exactly.

On 2026-12-12, macOS arm64 at -O1, the medians in milliseconds were

| Document | Bytes | Control | Checked | Added per number |
|---|---:|---:|---:|---:|
| 240 short decimals | 1,981 | 17.116 | 17.650 | 4 ns |
| 240 decimals including 30 precision losses | 2,581 | 17.822 | 31.567 | 115 ns |
| 2,400 numbers including signed zero, subnormals and underflow | 19,501 | 18.581 | 58.519 | 333 ns |
| 240 numbers repeating the four review cases | 4,201 | 19.776 | 40.649 | 174 ns |

The first three documents are unchanged from the previous run. The old
shortest-round-trip check added 5, 122 and 909 ns per number respectively.
The current reader counts significant digits and formats at most once,
at the token's own precision. Normal values with at most 15 significant
digits need no formatting. The last row repeats `0.1`,
`0.10000000000000001`, `1.0000000000000001` and `1.234567890123456789012345`.
The first two become Float. The other two become Exact. These figures
include retaining the exact values.

To reproduce, append `reader-integrated.with.inc` to a scratch copy of
`lib/std/json.with` under a temporary `lib/std/` directory. Change the
single condition `if json_reproduces_decimal(text, x):` in that
copy to `if not check_number or json_reproduces_decimal(text, x):`.
Run the copy with the newly built compiler. The switch exists only in
the measurement copy. Production always checks dynamic decimals.
