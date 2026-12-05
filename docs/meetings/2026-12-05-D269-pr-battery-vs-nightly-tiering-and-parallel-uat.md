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

3. **Cross-target engine `.wo` bundle PR-vs-nightly split.**
   - Ordinary PR builds (`stage2`, `link-compiler`, `build`, `:gate`,
     `:battery`) build and embed host + `wasm32` corpus `.wo` bundles, carrying
     empty slots for the four unused non-wasm cross-OS targets (`linux_x86_64`,
     `linux_aarch64`, `windows_x86_64`, `windows_aarch64`). Both `stage2` and
     `link-compiler` (stage3) embed the identical bundle set so `stage2 ==
     stage3` fixpoint always holds, and all six `rt@<tag>` runtime bundles stay
     embedded so `every-target-check` remains green.
   - Release builds (whenever `WITH_VERSION` or `WITH_CARRIED_BUNDLES=all` is
     set), `:release-checks` (via `:cross-wo-bundles`), and `:cross-*` targets
     keep the full 6-target cross-OS bundle matrix intact.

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
420+ CPU-s building unused cross-OS `.wo` bundles (`bearssl`, `pcre2`, `lexbor`,
`stc`, `tommyds` across four non-host OS targets), plus ~25 CPU-min across
redundant whole-tree sweeps (`emit-c-smoke` 511 s, `validate-all-tests` 481 s,
`tools-tests` 431 s, `d-acceptance` 221 s, `sema-order-check` 120 s,
`c-migrator-*` 129 s). Keeping fast, deterministic high-signal smokes on every
PR and full exhaustive suites in `:release-checks` preserves nightly and release
guarantees while restoring rapid PR iteration.
