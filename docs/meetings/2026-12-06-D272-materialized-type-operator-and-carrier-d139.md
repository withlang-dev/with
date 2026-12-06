# D272 — `Materialized[T]` built-in type operator and §3.8 componentwise conversion of built-in structural carriers

**Date:** 2026-12-06
**Status:** Ruled (Eric)
**Extends:** D139 (contextual view peeling and `Copy` materialization), D142 (implicit iteration and value-element collection), D179 (unannotated `str`/plain-bits binding detach), D271 (callable parameter adaptation)

## Decision

1. **`Materialized[T]` built-in type operator (§3.8b, §13.5).**
   - `Materialized[T]` is a built-in type operator. It names the type `T` becomes when every view of a `Copy` value in it is replaced by the value. Views of resources stay single views, and no container is looked into.
   - Closed 4-clause structural recursion on `T` alone:
     1. `&...&U` (1+ leading `&` layers, `U` not ref) with `U: Copy` → `Materialized[U]` (recursing for `Copy` carriers like `&(&i32, &str)` / `&Option[&i32]` for strict idempotency; yields `U` directly for `i32`, `str`, `Point`, and D120 `Copy` containers such as `List[str]` and `List[&str]`).
     2. `&...&Res` (1+ leading `&` layers, `Res` not ref) with `Res` not `Copy` → `&Res` (single shared view; `&&File` → `&File`, `&List[File]` → `&List[File]`).
     3. Built-in structural carriers (`Option`, `Result`, fixed-arity tuples) recurse on their components:
        - `Materialized[Option[A]] = Option[Materialized[A]]`
        - `Materialized[Result[A, E]] = Result[Materialized[A], Materialized[E]]`
        - `Materialized[(A_1, ..., A_k)] = (Materialized[A_1], ..., Materialized[A_k])`
     4. All other types evaluate to themselves unchanged (`Materialized[U] = U`). Containers (`List`, `HashMap`, `HashSet`, `BTreeMap`, `BTreeSet`, `Box`), slices, fixed arrays, callables, trait objects, raw pointers, and all user-defined structs/enums (e.g. `Pair[&str, &i32]`) are never traversed.
   - Idempotent (`Materialized[Materialized[T]] == Materialized[T]`), general-purpose (usable in any type position), and bounded by the static shape of the type with no traversal of a runtime collection and no heap allocation.
   - A value of type `T` satisfies an independently established demand for `Materialized[T]` for every `T` (including inside generic bodies such as `fn gather[T, I: Iter[T]](xs: I) -> List[Materialized[T]]`).

2. **§3.8 Componentwise conversion of built-in structural carriers.**
   - Strictly phase two (Law 2): whenever an independently established demand asks for `Option[U]`, `Result[U, F]`, or `(U_1, ..., U_k)` and an expression has the matching built-in carrier `Option[A]`, `Result[A, E]`, or `(A_1, ..., A_k)`, the conversion succeeds if every component `A_i` satisfies `U_i` by D139 (recursively across nested built-in carriers).
   - Owned resource components move under ordinary move rules (`(&i32, File)` → `(i32, File)`); borrowed resource components retain their view origins (`(&str, &File)` → `(str, &File)`); borrowed carriers holding non-`Copy` resources stay single views (`&Option[File]`, `&(i32, File)` never partially move out of a borrow).
   - Never applies to an unannotated binding (D179 continues to detach only bare views of plain bits or `str`, so `let x = xs.first()` still binds `Option[&T]` unless the binding demands `Option[T]` or the callee returns `Option[Materialized[T]]`).

3. **Stdlib stability principle & twin-retirement scope.**
   - **Governing principle (Eric):** *"This stack changes no type that a working program sees today, with two kinds of exception: a program that was an error and now works, and a result that did not follow D142 (`zip |> collect`, `generators.collect`)."*
   - **`find` stays option (a):** `iter_find[T, I: Iter[T]](iter: I, pred: fn(&T) -> bool) -> Option[T]` (unchanged; A1 retires `iter_find_views`, matching `List.first`/`List.last`).
   - **`flatten` (`iter_flatten_views`) removed from this stack** for its own dedicated brief (retiring `iter_flatten_views`, `iter_flatten_into`, and `iter_flat_map_into` via borrowing `IntoIter` with associated `type Iter`, avoiding O(M) COW unshare on `List[List[str]] |> flatten`).
   - **`group_by` key types empirically confirmed unchanged** across all four existing twins (`iter_group_by`, `iter_group_by_views`, `iter_group_by_view_keys`, `iter_group_by_owned_view_keys`), with composite view keys upgraded from ephemeral to owned.
   - **Future measurement candidate:** Lazy adapters (`dedup`, `unique`, `intersperse`, `chunks`, `windows`) that currently copy elements under `Materialized[T]` are recorded as a future measurement candidate for whether borrowing/view-preserving lazy variants are warranted once profiling data exists.

4. **Naive-author cliff teaching diagnostics.**
   - When a caller returns or stores a container of copyable views (e.g. `List[&str]`) produced by a generic consumer returning `List[T]` over `.iter()`, diagnostics teach all applicable fixes: changing the generic signature to `-> List[Materialized[T]]`, passing `.into_iter()` **only when the caller owns the source collection** (omitted when the source is a borrowed `&List[...]` parameter), and materializing at the call site via `|> collect[List]()`.

## Context and reasoning

- **Why `Materialized[T]` (and why 0 collisions):** A full repository collision audit found 0 declarations or uses of `Materialized` across `lib/std/`, `src/`, `examples/`, `test/`, and `registry/` (whereas `Value` had 18 live declaration collisions including `examples/c-interop/`).
- **Why closed over `Option`, `Result`, and fixed-arity tuples:** These three are the built-in structural carriers of With's grammar and core semantics (`?`, `Option` lifting D103, tuple syntax, and view-origin tracking). Collections, arrays, and user structs are never traversed so conversion cost is strictly bounded by the static shape of the type with no runtime collection traversal and no heap allocation.
- **Why D120 `Copy` containers fit cleanly:** Under D120, `List[str]` and `List[&str]` are `Copy` via an atomic buffer holder-count retain (zero element traversal, zero heap allocation), while `List[File]` is not `Copy`. Clause 1 therefore evaluates `Materialized[&List[str]] == List[str]` and `Materialized[&List[&str]] == List[&str]` (never looking inside the container), while Clause 2 keeps `Materialized[&List[File]] == &List[File]`.
- **Reconciled twin inventory:** On `origin/main`, `lib/std/` has 43 compiler-dispatched `iter_*` twins: 39 `iter_*_views` + 2 `iter_group_by_*view_keys` (= 41 view twins) + 2 `iter_*_into` (`iter_flat_map_into`, `iter_flatten_into`). A1 + A2 retire 40 of the 41 view twins (9 by A1 alone, 31 by A2 + A1), leaving `iter_flatten_views` (and the 2 `*_into` twins) for the dedicated `flatten` follow-up brief.
