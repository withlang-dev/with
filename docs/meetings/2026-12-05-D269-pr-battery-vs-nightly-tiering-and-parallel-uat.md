# D269 — PR `:battery` vs nightly/`:release-checks` tiering and parallel `battery-uat`

**Date:** 2026-12-05
**Status:** Ruled (Eric)
**Extends:** D131 (validation tiers)

## Decision

To cut ordinary PR `:battery` wall time from ~33 min down to ~10 min without
giving up real fidelity, validation is further tiered between ordinary PR
`:battery` and nightly / seed-cut `:release-checks`:

1. **Parallel per-scenario `battery-uat`.**
   - `battery-uat` is split into per-scenario `.allow_parallel()` targets (one
     per `uat/*.uat`), scheduled longest-first right after `build`, each with
     its own isolated output/probe directory (`WITH_UAT_OUT_DIR` /
     `out/uat/<name>/`) and D50 input-keyed caching (so build/docs/tools-only
     PRs skip UAT entirely).
   - An aggregator target `battery-uat` writes `out/battery-uat/uat.stdout`
     (copied to `out/battery/uat.log`) in the exact format `tools/verdict.with`
     expects; `tools/battery.with` also synthesizes `out/battery/uat.log` from
     per-scenario outputs if a scenario fails before the aggregator runs.

2. **UAT PR-vs-nightly split.**
   - Ordinary PR `:battery` runs all applicable `uat/*.uat` scenarios in
     parallel with `--strict` in warm/cached/prebuilt mode (default D212
     resolution with `WITH_GET_REPLAY`, without forcing `--from-source
     --cold-and-warm --cross-check` on all 34 C/C++ libraries), plus three fast
     representative `--from-source --cold-and-warm` smoke scenarios (`zlib`,
     `sqlite3`, `cjson`, each with an isolated build cache directory so both
     cold build and warm restore are exercised on every PR).
   - Full 34-scenario `--strict --from-source --cold-and-warm --cross-check`
     remains available in parallel as `:battery-uat-full`, wired into
     `:release-checks` (nightly / seed cuts) and run directly for PRs touching
     `ConanClient`, `RecipeInterp`, `Uat`, `registry/`, or SDK/build tooling.

3. **Cross-target engine `.wo` bundles (measured finding — kept embedded).**
   - Splitting out the four non-wasm cross-OS corpus `.wo` bundles (`linux_x86_64`,
     `linux_aarch64`, `windows_x86_64`, `windows_aarch64`) was measured on the
     PR battery and reverted: all six target corpus `.wo` bundles build in
     parallel across free cores in ~76 s versus ~69 s for host + `wasm32` alone
     (saving only ~6 s of wall time), while leaving those slots empty breaks
     `test/behavior/behav_2703_cross_target_outside_checkout.with` and
     out-of-checkout cross-compilation on `:install-user` compilers.
   - All six target corpus `.wo` bundles remain embedded in `stage2` and
     `link-compiler` by default.

4. **Tiered whole-tree and heavy test passes.**
   - `sema-order-check`: deterministic 96-fixture sample (all allowlisted
     fixtures plus uniform stride across sorted `test/compile_errors/*.with`) in
     PR `:battery`; full ~2,300-fixture `:sema-order-check-full` in
     `:release-checks`.
   - `validate-all-tests`: all `test/phase/*.with` (including all dedicated
     `validate_*.with`) + all `test/debug_alloc/*.with` + deterministic uniform
     sample from `test/behavior` and `test/spec` in PR `:battery`; full
     ~2,970-file `:validate-all-tests-full` in `:release-checks`.
   - `d-acceptance-corpus` / `d-acceptance-tests`: deterministic 24-fixture
     sample in PR `:battery`; full 179-fixture `:d-acceptance-corpus-full` /
     `:d-acceptance-tests-full` in `:release-checks`.
   - `c-migrator-basic-tests` / `c-migrator-core-tests`: fast high-signal core
     smoke subset in PR `:battery`; full `:c-migrator-tests-full` in
     `:release-checks`.
   - `tools-tests`: core active toolchain/battery tools in PR `:battery`; all
     `tools/*.with` as `:tools-tests-full` in `:release-checks`.
   - `emit-c-smoke`: all 7 inline cases (preserving the `--emit-all` prelude
     case that caught `#682`) + 12 core `test/emit_c/*.with` fixtures in PR
     `:battery`; all 51 fixtures as `:emit-c-smoke-full` in `:release-checks`.

## Context and reasoning

Before D269, an ordinary PR `:battery` spent ~26 min in a single serial
`battery-uat` process rebuilding all 34 C/C++ libraries from source twice, plus
~25 CPU-min across redundant whole-tree sweeps (`emit-c-smoke` 511 s,
`validate-all-tests` 481 s, `tools-tests` 431 s, `d-acceptance` 221 s,
`sema-order-check` 120 s, `c-migrator-*` 129 s). Parallelizing `battery-uat`,
ordering `battery-checks` ahead of `battery-uat` so long lanes (`self-audit`,
`behavior-tests`, `native-compile-error-tests`, `compiler-bundle`) start
immediately after `build`, keeping fast, deterministic high-signal smokes on
every PR, and keeping full exhaustive suites in `:release-checks` preserves
nightly and release guarantees while restoring rapid PR iteration. All six
target corpus `.wo` bundles remain embedded by default because parallelizing
them across free cores adds only ~6 s of wall time (~76 s vs ~69 s) while
keeping out-of-checkout cross-compilation (`#2703` and `:install-user`) intact.
