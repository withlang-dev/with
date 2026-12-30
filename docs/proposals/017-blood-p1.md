# With v0.17 — Property testing, differential testing and replay

**Priority 1 · R3 · Approved direction, 2026-12-29.** This proposal covers the first milestone from the Blood review. The [v0.18 proposal](018-blood-inspired.md) covers Priorities 2–8 and records all nine rulings. Changes to the specification still require approval of the exact wording.

When two implementations disagree, the developer should get a small input that exposes the difference and one command to rerun it. After changing the implementation, the developer can replay that input to check the fix.

For example, compare a migrated With function against its original C implementation. Generate the input once, run both implementations and show the input and both results on a mismatch. Shrink the input while preserving the failure, then print a `with test --replay wt1_...` command. The same runner can compare LLVM and emit-C builds of a With program.

The design draws on Blood at `6dd66d615` and With at `985fe6de7`. It extends the [v0.17 test foundations](017-plan.md) and follows [Laws 1, 7, 9 and 10](../mission.md). The examples describe the proposed interface.

## Test attributes, inline snapshots and budgets

[§29.14](../spec/029_lexical-and-binding-rules.md#2914-attribute-index) currently marks `@[test]`, `@[bench]`, `@[before]` and `@[after]` as unstable. The first milestone stabilizes them and connects the setup and teardown hooks to `with test`. Assertions retain [D86's lazy message evaluation](../meetings/2026-10-03-D86-assert-require-check-are-compiler-known-forms-with-lazy-messages.md).

```with
use std.testing.*

@[before]
fn setup(): ...

@[after]
fn teardown(): ...

@[test, tag("parser", "fast"), timeout(5.secs())]
fn parses_nested_blocks():
    assert_eq(parse("if a: b"), Ok(expected))

@[test, skip("waiting on #4071")]
fn library_isolation_edge(): ...

@[test]
fn formats_error_message():
    expect(render_err(src), """
        error: undefined variable `nosuchname`
         --> <input>:1:7
        1 | print(nosuchname)
          |       ^^^^^^^^^^
    """)    // `with test --update` rewrites the literal in place

@[test, budget(max_allocs: 0, max_copies: 0)]
fn hot_path_does_not_allocate():
    assert_eq(parse_int_fast("12345"), Some(12345))
```

- Select tests with `@[tag(...)]` and `@[only_on("linux", "macos", "windows")]`. Set a time limit with `@[timeout(d)]`. Both `@[skip("reason")]` and `std.testing.skip("reason")` report a skip. A skip never counts as a cached pass.
- Enforce `@[budget(max_allocs: N, max_copies: N)]` using the debug allocator in `rt/rt_core.with` for allocations and runtime instrumentation for heap-allocating / deep buffer copies (`List`, `Map`, and owned buffer clones — never stack or register copies of `Copy` scalars).
- `std.testing.expect` renders a unified diff on mismatch. Only `with test --update` rewrites the expected string literal (Blood `std/asserts.blood:133-164`, `compiler/drive/test_run/expect.blood:45-155`).
- `assert_eq` and `assert_ne` in `lib/std/testing.with` capture caller location via `loc: str = src()` (matching `assert`) so failure-identity locking distinguishes separate assertions in the same test. `fail_tagged(tag: u64, msg: &str)` gives failures from a shared helper distinct identities that survive shrinking.

## Property testing and native shrinking

```with
use std.testing.*

@[derive(Arbitrary, Eq, Debug)]
type Packet {
    id: u32,
    payload: List[u8],
}

@[prop(trials: 200)]
fn packet_roundtrips(pkt: Packet) where pkt.payload.len() <= 1024:
    let wire = encode(&pkt)
    assert_eq(decode(wire), Ok(pkt))
```

Blood's `std/tape.blood`, `std/tape/shrink.blood` and `compiler/check/stage/prop.blood` supply the reference algorithms. With runs the property and the shrinker natively.

1. **Generate.** `std.testing.Tape` records the choices used to construct each input. The first attempt uses all-zero draws. Subsequent bounded integer draws favor edge cases one time in eight. Zero encodes the simplest value. Recursive `@[derive(Arbitrary)]` generators select base variants at `MAX_DEPTH = 8`. The harness leaves application-owned random generators alone.
2. **Filter.** A pure `where` condition can reject an input before the test runs. If no trial is accepted, report `AllRejected`.
3. **Shrink.** ShortLex prefers shorter sequences, then lexicographically smaller sequences of the same length. `tape.mark_span(len_slot, start)` lets the shrinker remove a whole collection element. Run the nine `ShrinkCursor` phases in order (`Seed`, `TrimHeader`, `Spans`, `Ddmin`, `Zero`, `Halve`, `Swap`, `Scan`, `Reframe`). Keep a candidate only when it reproduces the same failure kind, location and optional tag under [strict replay](#strict-replay). Run each candidate trial in an isolated child process (forked/spawned worker) so `assert` failures, bounds traps, segfaults and `@[timeout]` expirations leave the runner intact without requiring an in-process unwinder.
4. **Fuzz.** `with test --fuzz N|Ns` reuses these properties and generators. Use a 64 KiB edge map from LLVM sanitizer coverage or MIR instrumentation and try bit flips, arithmetic changes, havoc and splicing (Blood `compiler/runner/fuzz.blood`). Reachability milestone tracking (`verify.sometimes`) layers onto this fuzzer in [v0.18 Priority 7](018-blood-inspired.md#43-pure-with-stdverify-model-checking-temporal-liveness-linearizability--reachability).

## Differential testing

Blood's `pkg/verify/compare.blood:1–87` supplies the model for `std.verify.check_compare` and `std.verify.compare`. v0.17 ships the minimal self-contained `std.verify` result types directly (which [v0.18 Priority 7](018-blood-inspired.md#43-pure-with-stdverify-model-checking-temporal-liveness-linearizability--reachability) extends with exhaustive `Proved` and `Bounded` variants without breaking v0.17 callers):

```with
enum FailureKind:
    DiffDiverge
    PropertyFailed

type RenderedDiff {
    input: str,
    candidate: str,
    oracle: str,
}

enum Proof[A]:
    Sampled(accepted: usize, rejected: usize)
    Violated(kind: FailureKind, detail: str, witness: TapeWitness, diff: Option[RenderedDiff])
    Unknown(reason: str, detail: str)
```

`std.verify.check_compare` returns `Proof[Unit]`. `std.verify.compare` fails the test on `Violated` (`FailureKind.DiffDiverge`), printing `RenderedDiff { input, candidate, oracle }` and the `wt1_...` replay token from the shrunk failing trial.

The first v0.17 targets compare existing With and C implementations directly (and the exact same API extends to `rs.*` crates once the [Rust provider](interop-packages-and-rust-interop.md) is available):

```with
use std.verify
use std.testing.*
use c.zlib as c_zlib
use std.engines.zlib as with_zlib

@[test]
fn with_zlib_matches_c_zlib():
    verify.compare(
        trials: 500,
        gen: (mut t) => gen_bytes(mut t, max_len: 4096),
        candidate: data => with_zlib.compress(&data),
        oracle:    data => c_zlib.compress(&data),
    )
    // On first disagreement: shrinks `data` on the choice Tape, prints
    // `RenderedDiff { input, candidate, oracle }`, and emits a `wt1_...` replay token.
```

The comparison establishes agreement on the cases exercised. Further uses depend on the corresponding tools and providers.

| Candidate implementation | Reference oracle | What it verifies |
|---|---|---|
| Migrated C library (With source) | Original C library (`.so`/`.a` via WCL) | Behavioral equivalence of C-to-With migrations |
| Native With re-implementation | Foreign Rust crate (`with get rs.*`) | Drop-in replacement equivalence |
| LLVM backend (`-O1`) | Emit-C backend (`--emit-c`) | Backend codegen agreement |
| Warm incremental compilation | Cold clean compilation | Cache and invalidation soundness |
| SIMD / optimized routine | Straightforward scalar reference | Optimization safety |
| Generated WCL safe wrapper | Original raw foreign API | Wrapper contract faithfulness |

## Strict replay

`wt1_` identifies the token format. Each token records the test, original failure identity, seed and draws. Encode runs of two or more zero draws as `z<k>`. The token also records the generator fingerprint, the versions of any scheduling and simulated host protocols in use, and a fingerprint of how the run interpreted its choices. Both `with test --replay wt1_...` and `with test --failed` use these checks.

In v0.17 the runner records the choices used to generate each input. [Native simulation in v0.18](018-blood-inspired.md#41-native-deterministic-simulation) extends the same format to scheduler and simulated host choices. A test using only input generation needs neither service substitution nor a simulated scheduler.

Blood rejects missing, extra and out-of-range draws (`.reference/blood/compiler/runner/sim_tests.blood:165-171`). With's `StrictReplay` also checks what each draw means. For example, draw `0` remains in range when a generator swaps the order of two enum variants, but now produces the wrong variant.

1. **Before execution**, verify the token format, test identity, generator fingerprint and versions of the scheduling and simulated host protocols in use. Derive the generator fingerprint from its implementation, helpers, configuration and draw rules, including derived generators. Keep the code under test out of that fingerprint so a fix can be tested against the original case.
2. **During execution**, consume only recorded draws. Reject a missing or out-of-range draw immediately. Fingerprint the ordered sequence of choice kinds, bounds and alternatives using stable identities, such as logical task IDs in ready-queue order. Exclude addresses, worker IDs and wall-clock times.
3. **At completion**, reject unconsumed draws or a changed interpretation fingerprint. For pure input generation (v0.17), the generator finishes before the code under test runs, so any mismatch at steps 1–3 is unambiguously `Drift`: report the conflicting inputs and never synthesize replacement draws. (In [v0.18 deterministic simulation](018-blood-inspired.md#41-native-deterministic-simulation), where the code under test itself drives subsequent scheduler and host choices, distinguish harness/generator `Drift` from post-fix execution-path divergence after an edit to the code under test.) Shrinking records a fresh fingerprint for each candidate and strictly replays the final witness before publishing its token.
4. **Report the outcome separately.** A compatible replay may reproduce the original failure, pass after a fix or expose a different failure. Only the original failure identity counts as reproduction. A matching choice stream cannot establish repeatability of uncontrolled external effects.

## Test runner

```text
with test [TARGET...]
  --filter TEXT          --exact
  --tag TAG              --skip-tag TAG
  --fail-fast
  --seed S               --trials N           --shrink-probes N
  --fuzz N|Ns            --replay WT1_TOKEN
  --failed               --last               --list
  --update               --slowest N          --timeout SEC
```

## Priority 1 implementation and acceptance

1. Implement `std.testing.Tape`, `@[derive(Arbitrary)]`, the native `ShrinkCursor`, `fail_tagged`, strict `wt1_` replay, snapshots and runner reporting.
2. Implement `std.verify.check_compare` and `std.verify.compare` with shrinking and replay. Exercise LLVM against emit-C and a migrated With library against its original C implementation.
3. Connect the test attributes and lifecycle hooks in `src/main.with`, add allocation and copy budgets and enable coverage-guided fuzzing on the same properties.

The milestone passes when the following tests succeed.

- Plant a disagreement, shrink it and reproduce it from `wt1_`. Fix only the candidate and replay the same token to get a passing result. A smaller input that triggers a different failure must never replace the original.
- Require `Drift` for missing, extra or out-of-range draws and for a generator that swaps two alternatives while consuming the same number and widths of draws.
- Reject every generated input and require `AllRejected`. Check that changing the harness seed leaves an independently seeded application generator untouched.
- Verify setup and teardown, a skipped test, a snapshot mismatch before and after `--update`, and a deliberate breach of each budget. Run a failing fuzz case through the ordinary replay command.
