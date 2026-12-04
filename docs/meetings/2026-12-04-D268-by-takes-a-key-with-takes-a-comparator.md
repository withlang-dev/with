# D268 — `_by` takes a key, `_with` takes a comparator

**Date:** 2026-12-04
**Status:** Ruled (Eric)
**Extends:** D267 (sequence-stage naming)

## Decision

Across sorting and extrema operations in the standard library, the `_by` suffix
takes a 1-argument key extractor (`fn(&T) -> K` with `K: Ord`; `T` itself need
not implement `Ord`), and the `_with` suffix takes a 2-argument comparator
(`fn(&T, &T) -> i32`, negative when `a` precedes `b`):

| Key form (`fn(&T) -> K`, `K: Ord`) | Comparator form (`fn(&T, &T) -> i32`) |
|---|---|
| `sort_by(key)` / `sorted_by(key)` | `sort_with(cmp)` / `sorted_with(cmp)` |
| `stable_sort_by(key)` | `stable_sort_with(cmp)` |
| `min_by(key)` / `max_by(key)` | `min_with(cmp)` / `max_with(cmp)` |
| `group_by(key)` (unchanged) | — |

The in-place and pipeline-stage forms remain matched pairs under D267's naming
rule (`sort`/`sorted`, `sort_by`/`sorted_by`, `sort_with`/`sorted_with`,
`reverse`/`reversed`, `shuffle`/`shuffled`), with no new grants in
`build/seq-overlap-allowances.tsv`.

Passing a 2-argument comparator to `sort_by`, `stable_sort_by`, `sorted_by`,
`min_by`, or `max_by` is a compile-time type error whose diagnostic recognises
the comparator shape and names the corresponding `_with` form.

## Context and reasoning

1. **The spec already showed `_by` with a key.** §9.6 (`docs/spec/009_functions.md`)
   already wrote `items |> sort_by(it.score)`, and the Python migration spec
   already mapped `sorted(iter, key=fn)` / `.sort(key=fn)` to
   `iter.sorted_by(fn)` / `.sort_by(fn)`. The library was out of line with the
   spec.
2. **Internal consistency with `group_by`.** `group_by` already took a key
   extractor, so `_by` previously meant "key" in one place and "comparator" in
   another.
3. **Cross-language convention.** Kotlin (`sortedBy` / `sortedWith`,
   `minBy` / `minWith`) and Scala (`sortBy` / `sortWith`) pair `By` (key) with
   `With` (comparator) across sort, min, and max.
4. **Ergonomics of the common case.** Ordering by a key is far more common than
   writing a three-way comparator, in one-liners and ordinary programs alike, so
   the common case gets the natural `_by` name without adding overloading (D42).
5. **Measured cost.** A full-tree audit found 12 comparator call sites in total
   (1 in `src/CeremonyFix.with`, 1 in `tools/contract_coverage.with`, 10 in
   `test/`), zero in migrated corpora, zero emitted by `with migrate`, and zero
   in published programs.

## Alternatives rejected

- **Overloading `sorted()` / `sort()` to take an optional key** — rejected
  because D42 forbids ad-hoc arity overloading and reopening D42 for one name is
  disproportionate.
- **`sorted_by_key(key)` (Rust spelling)** — rejected as unnecessarily verbose
  for the common case.
- **`sorted_on(key)`** — acceptable fallback, superseded because the measured
  rename cost for `_by`/`_with` was tiny and aligned the library with §9.6.

## Seed boundary handling

`src/CeremonyFix.with` is compiled by the pinned seed (whose stdlib has
comparator `sort_by` and no `sort_with`). `CeremonyEdit` implements `Ord`
directly (by `(start, end)`) and calls `ordered.sort()`, which uses neither
`sort_by` nor `sort_with` and compiles identically before and after the library
change without requiring a seed cut.
