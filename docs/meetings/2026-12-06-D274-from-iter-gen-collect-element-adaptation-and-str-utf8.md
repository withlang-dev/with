# D274 — Push-First `FromIter[T]`, §11.2b Bare-Constructor Completion, Prelude `Gen[T]` Stages, Element Adaptation (`#3804`), and `str` UTF-8 Invariant

**Date:** 2026-12-06  
**Status:** Ruled by Eric (`#3747`, `#3804`, `#3813`; extends D44, D69, D134, D204, D272, D273; closes `#3747`, `#3804`, `#3813`)  
**Laws:** 1, 2, 3, 4, 5, 6, 7, 9, 10, 11 (`docs/mission.md`)

## Summary of Rulings

### 1. Unified Push-First `FromIter[T]` and `collect` (§13.2b, `#3747`, `#3813`)
- `pub trait FromIter[T]` lives in the prelude (`lib/std/traits.with`) with a single required push method `fn from_gen[G: Gen[T]](g: G) -> Self` and a default pull method `fn from_iter[I: Iter[T]](iter: I) -> Self` forwarding through package-private `__IterAsGen[T, I]`.
- **Zero stdlib `from_iter` overrides (Brief B Condition 1):** With closure CoW uniqueness propagation and inlining at `-O1` (including `List.new` in `static_constructor_method_intrinsic`), `from_iter`'s default forwarding matches a hand-written `next()` loop (~1.00x at `-O1`). All six standard library implementations (`List[T]`, `HashSet[T]`, `BTreeSet[T]`, `HashMap[K, V]`, `BTreeMap[K, V]`, `str`) implement `from_gen` alone using `for x in g:`.
- **Symmetric 1-line `collect` on `Iter[T]` and `Gen[T]`:** Both `extend[T] Iter[T]:` and `extend[T] Gen[T]:` define `pub move fn collect[C: FromIter[Materialized[T]]]() -> C` calling `C.from_iter(self)` / `C.from_gen(self)` directly with zero `MaterializingIter` / `MaterializingGen` wrappers (powered by §13.5 element adaptation).
- **No silent `List` default (D44 consistency):** Bare `seq.collect()` / `seq |> collect()` infers `C` solely from an independently established outer expected type; undemanded bare `collect()` is a compile error on both `Iter[T]` and `Gen[T]`. Because `collect()` is explicitly spelled, this stays consistent with D44 (`let ks: List[K] = m.keys()` remains a type error). Bracket comprehensions (§13.6) intentionally keep their `List` / `HashMap` defaults.
- **Complete compiler magic retirement:** Deleted `std_iter_adapter_fn`, all 6 `iter_collect*` functions, Sema's hardcoded collect allowlist, and Sema/MIR's `std.generators.collect[List]()` bracket-stripping hack.
- **User collections (`Ring[T]`):** Implementing `from_gen` once (using `for x in g: out.push(x)`) automatically enables `collect[Ring]()`, `collect[Ring[T]]()`, demand-typed `collect()`, `Ring.from_iter(...)`, and `Ring.from_gen(...)` across both pull iterators and zero-fiber push generators.

### 2. §11.2b Explicit Result-Only Call Type Arguments & Bare-Constructor Completion
- Free functions, methods, and pipeline stages (`f[A...](...)`, `x.m[A...](...)`, `x |> m[A...](...)`, `x |> m[A...]`) accept explicit type arguments binding **only** result-only type parameters positionally in declaration order; operand-determined type parameters (such as `id[i32](42)`, `#598`) remain forbidden (Law 1).
- Naming a bare generic type constructor `Target` for a result-only parameter `P` completes `Target`'s type arguments uniquely by unifying visible `impl Trait[...] for Target[...]` headers against `P`'s substituted parameterized trait bounds (including `Materialized[...]`), rejecting all four failure modes (no parameterized bound, no matching impl, ambiguous impls, unconstrained target parameter) eagerly at the call site.
- **`str.parse` exclusion (Eric Edit 5, D204 consistency):** `str.parse` remains explicitly excluded from §11.2b (`text.parse[i32]()` remains an error naming `text as i32`) so `as` stays the single explicit-target spelling for text conversion (Law 9).
- Concrete target types (`collect[List[i32]]()`, `collect[HashMap[str, i64]]()`) and all parameterized trait bound arguments are checked eagerly in full at every call site.

### 3. Prelude `extend[T] Gen[T]:` Stages (`#3813`)
- Moved `MapStage`, `FilterStage`, `TakeStage` and `map`, `filter`, `take`, `collect` into `extend[T] Gen[T]:` in `std.traits` (available in all prelude tiers without importing `std.generators`), retiring the free functions `std.generators.{map, filter, take, collect}` so generator pipelines and iterator pipelines coexist seamlessly with zero imports.
- Push `Gen[T].collect` runs directly through `each` with zero fiber allocation, works in `--no-runtime` builds, materializes local-view `Copy` yields (e.g., `labels(3) |> collect[List]()`), propagates `.await` suspension effects, and preserves full view-origin escape checking on `&Resource` views.

### 4. §13.5 Iterator & Generator Element Adaptation (`#3804`)
- In Law 2 Phase 2 (after an expected element type `To` is independently established), an `Iter[From]` or `Gen[From]` adapts to `Iter[To]` or `Gen[To]` whenever `From -> To` is an implicit §3.8 / §3.8b materialization conversion (e.g., `&Copy -> Copy`, tuple/Option/Result componentwise materialization, preserving view origin and never applying numeric widening or allocating on non-`Copy` resources).
- `List.from_iter(xs)` (Phase 1, no concrete element demand) preserves exact `&i32` views (`List[&i32]`), while `List[i32].from_iter(xs)` (Phase 2, concrete `i32` demand) adapts `Iter[&i32]` to `Iter[i32]` while still observing `xs`.

### 5. `str` Valid-UTF-8 Invariant, `FromIter[str]`, and `str.from_utf8*` (§15.1, §13.2b)
- `str` and `&str` normatively guarantee valid RFC 3629 UTF-8; safe With code cannot construct invalid UTF-8 (extending D134 and Law 11 type–representation consistency).
- `str` (`String`) implements **`FromIter[str]` only** (joining valid strings). `str` does **not** implement `FromIter[u8]` or `FromIter[u32]`; attempting to collect `u8` or `u32` into `str`/`String` fails at compile time with a tailored diagnostic naming `List[u8]` with `str.from_utf8` / `str.from_utf8_lossy` and `StringBuilder.push_char`.
- Added explicit byte-to-text boundary constructors in `std.string`:
  - `str.from_utf8(bytes: []u8) -> Result[str, Utf8Error]`
  - `str.from_utf8_view(bytes: []u8) -> Result[&str, Utf8Error] from bytes`
  - `str.from_utf8_lossy(bytes: []u8) -> str`
