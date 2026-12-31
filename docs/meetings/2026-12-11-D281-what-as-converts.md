# D281 — What `as` converts (exhaustive cast allow-list)

**Laws:** 4, 5, 9 (`docs/mission.md`).

**Date:** Ruled by Eric 2026-12-11; normative §4.2.6 words blessed 2026-12-31
(#3910). Implemented in #3915 (`9e9adce68`, `56483c787`, `8d00199d7`,
`1a263d2fd`). Cross-link: [D282](2026-12-11-D282-corpus-pin-only.md)
(reserved D281 for this cast ruling and withdrew corpus re-promotion from
ruling 5).

## Context

Rebuilding the cast check as an allow-list (#3907) surfaced five conversions
permitted in the tree whose specification was missing or narrower than
practice, including a safety defect where `ptr as Box[T]` was accepted in safe
code and could create two owners of one heap cell (double free under the debug
allocator). Two housekeeping questions were decided alongside them.

## Rulings (Eric, 2026-12-11)

1. **`ptr as Box[T]` and `box as *mut T`:** `ptr as Box[T]` requires `unsafe`
   (Law 4 & Law 5: constructing an owner from a raw pointer is an unchecked
   ownership claim). `box as *mut T` is refused as well: `into_raw()` is the
   one spelling to give up a `Box` (Law 9).
2. **`bool` and numbers:** Both directions are casts. `bool` to integer is `0`
   or `1`. A number to `bool` is whether it is not zero (`0.0` and `-0.0` are
   `false`; every other float including `NaN` is `true`). `bool` does not cast
   to a float.
3. **Payloadless enums:** An enum none of whose variants carries a payload
   casts to an integer (keeping low bits when narrowing) and to a float in one
   cast.
4. **`str` to raw pointer:** A `str` casts to a raw pointer (the address of
   its first byte, not NUL-terminated, valid while the text is).
5. **`x as *mut T` / `x as &T` where `x` is a `T` (amended by D282):** Refused
   everywhere, including generated files; `&raw mut x`, `&raw const x`, and
   `&x` are the spellings. The header translator, facade renderer, and
   `with migrate` emit the address or borrow spelling. Existing bundles stay
   in use; no corpus moves for this ruling (D282).
6. **#3898:** Closed; normative words land with each feature.
7. **Stale remote branches:** `wg-la-test`, `repro-2774`,
   `fix-2134-linear-resource`, `i3100b`, and `seed-bridge-20261023` deleted;
   `d90-migrator-wip` kept.

## Normative wording (blessed 2026-12-31, spec v7.117, §4.2.6)

The blessed allow-list in [§4.2.6](../spec/004_types.md#426-implicit-widening)
replaces "Every other cast is unchanged" and enumerates every conversion `as`
performs (and no others). Key boundary notes settled alongside the wording:

- **Item 8 (`&c as &dyn Shape`):** Listed explicitly as a safe conversion when
  the value's type implements the trait (missing-vtable non-implementer bug
  fixed in `1a263d2fd`).
- **Item 9 (raw pointers & functions):** Function-to-raw-pointer and
  integer-to-raw-pointer are safe (making a pointer asserts nothing; reading
  through it is `unsafe`), while integer-to-function requires `unsafe` because
  calling a non-`unsafe` function value does not (D198).
- **Slice to element pointer:** Refused in user code (`v as *const T`); the
  internal lowering case in `MirLower.lower_slice_ptr` / `CodegenDispatch` is
  retained for `v.as_ptr()` (`behav_3130_slice_as_ptr`).
- **Enum narrowing:** Keeps low bits (`Wide.Hi as u8` = `44` for `300`), and
  negative signed-to-wider-unsigned sign-extends via the integer cast rule
  (#3915).
