# D275 — Campaign-Scoped Delegation Protocol and 2026-12-06 UTF-8 / `FromIter` Sweep Rulings

**Date:** 2026-12-06  
**Status:** Ruled by Eric (extends D98, D237, D274)  
**Laws:** 1, 2, 3, 4, 6, 7, 9, 10, 11 (`docs/mission.md`)

## 1. Campaign-Scoped Delegation Protocol (Protocols A–E)

For the Wave 5 `FromIter` / `Gen` prelude / element adaptation / UTF-8 campaign, Eric authorized autonomous execution under five explicit protocols:

- **Protocol A (Mission-settled execution):** Proceed without stopping on any sub-decision clearly settled by `docs/mission.md` and D274/D275, recording normative spec wording in separate revertable commits and logging rulings in `docs/meetings/`.
- **Protocol B (Performance gate on zero-override `FromIter`):** Verify at `-O1` that push-first `FromIter`'s default `from_iter` (with zero stdlib `from_iter` overrides) shows no regression (>5%) against direct `next()` loops; diagnose and fix LLVM IR / MIR CoW issues before opening PRs.
- **Protocol C (Tiered verification):** Show new tests failing before fixes, verify iterate-tier targeted tests + `--no-runtime` + `--validate-all` + `--debug-alloc` + `:drop-audit` + `:gate` per stack layer, and bundle one full battery on the stack top before marking ready and merging.
- **Protocol D (Separate revertable spec commits):** Land normative spec updates and decision-log entries in their own revertable commit on each PR so Eric can review or veto wording independently by revert.
- **Protocol E (Clean stacked PRs):** Keep each wave as an isolated stacked PR in a dedicated worktree with zero AI authorship/trailers and zero leftover temporary hacks.

### Explicit Stop List (Always Stop for Eric)
Stop immediately without guessing if any change would:
1. Weaken or alter `docs/mission.md` or any memory/UTF-8 safety invariant.
2. Require breaking changes to user contract programs (`examples/`, `uat/`) outside blessed spec changes.
3. Introduce a new language-wide syntax keyword, silent default between competing meanings, or public stdlib type not blessed in D274/D275.
4. Fail to reach ~1.00x `-O1` performance parity without adding `from_iter` overrides.

## 2. Blessed UTF-8 and Sweep Rulings (2026-12-06)

1. **Sweep Item 1 (`__IterAsGen` privacy):** `__IterAsGen[T, I]` stays package-private inside `std.traits` (never `pub`).
2. **Sweep Item 2 (Tailored `u8`/`u32` → `str`/`String` collect diagnostic):** Rejecting `u8` or `u32` collection into `str`/`String` emits a tailored diagnostic explicitly naming `List[u8]` with `str.from_utf8` / `str.from_utf8_lossy` and `StringBuilder.push_char`.
3. **Sweep Item 3 (Prelude `Gen[T]` stages):** `map`, `filter`, `take`, and `collect` move into prelude `extend[T] Gen[T]:` in `std.traits`; free `std.generators.{map, filter, take, collect}` are retired so zero-import files freely mix generator and iterator pipelines side by side.
4. **Brief A UTF-8 boundary APIs:** `str.from_utf8`, `str.from_utf8_view` (`from bytes`), and `str.from_utf8_lossy` land in `std.string`; `str` implements `FromIter[str]` only; `StringBuilder` / `FixedString` / `CStr.to_owned` / binary OS I/O UTF-8 cleanup tracks cleanly in follow-up waves.
5. **Brief B Condition 1 & Edits:** All 6 stdlib `FromIter` impls implement `from_gen` only (zero `from_iter` overrides), `Ring` examples use `for x in g: out.push(x)`, and `str.parse` stays explicitly excluded from §11.2b.
