# `std.math` in v0.17

**Status:** Proposal, not started; part of v0.17 (`017-plan.md`, the
standard library track). This page was split out on 2026-12-10 from a
document that carried this name and described something else: an
n-dimensional array library in the manner of NumPy and SciPy. That design
is `future-std-array.md` and is not part of this release.

## What exists

Today `std.math` has seven functions (`abs`, `min`, `max`, `clamp` and 64-bit variants), `std.complex` has forty, the trigonometric and exponential functions are width-generic builtins (D42), numeric type members live in `std.numeric` (D203), and a big-integer type lives inside `std.crypto` for RSA.

## What v0.17 adds

- Integer functions: `gcd`, `lcm`, integer square root, integer power, modular power.
- Float functions not covered by builtins: `hypot`, `copysign`, `next_after`, `frexp`/`ldexp`, and special functions (`erf`, `gamma`, `lgamma`), taken from a migrated libm corpus such as musl's (MIT licensed) rather than written by hand.
- A general `BigInt` and a rational type in `std.math`. The crypto big integer should stay where it is, because constant-time arithmetic and fast general arithmetic want different code; libtommath (public domain) is the candidate engine.

## Rules it follows

- **Migrated, not written** (D37). The float functions come from a libm
  corpus and the big integer from libtommath, each with its upstream tests
  as the bar.
- **Nothing outside the toolchain.** No system libm, no vendor BLAS.
- **Results agree across platforms.** A function's value is the corpus's,
  not the host C library's.

## Open

- Which libm: musl's is the candidate; its license (MIT) and its
  per-architecture files need the corpus review first.
- Whether `gcd`, `lcm` and `is_prime` (asked for by the one-liner cookbook,
  `017-concise-oneliners.md` §12) are generic over the integer types or
  defined for `i64` and `BigInt` only.
- The names of the rational type and of the big integer's conversions.
