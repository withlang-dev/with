# D273 — Associated Types, View-Type Trait Impls, `IntoIter[T]`, Unified Observing Iteration, and `flatten`/`flat_map` Twin Retirement (Stages A–D)

**Date:** 2026-12-06  
**Status:** Ruled by Eric (extends D33, D142, D186, D266; amends D267 §9.6 Step 4)  
**Laws:** 1, 2, 3, 5, 6, 9, 10, 13 (`docs/mission.md`)

## Summary of Rulings (Stages A–C)

### Stage A — Associated Types (§11.6)
- Traits may declare associated types with optional plain or parameterized trait bounds (e.g., `type Iter: Iter[T]`) and optional defaults.
- Single-hop projections (`Self.Assoc` and `T.Assoc` for constrained `T`) are supported across generic signatures, bodies, impl headers, and generic struct/enum fields. Multi-hop projections (`T.A.B`) and ambiguous bare projections are rejected at compile time.
- Semantic analysis owns associated-type binding lookup, bound checking, and projection normalization (D65); MIR and codegen consume resolved concrete types directly.

### Stage B — View-Type Trait Impls & Cross-Package Coherence (§11.4, §11.7, §3.7)
- Traits may be implemented for shared view types `&T` (including generic views `&List[T]`, `&MyColl[T]` and nested views `&&T`). Inherent `impl &T:` blocks and `impl Drop for &T` are forbidden.
- **Orphan rule (`E1101`):** A view target `&...&U` is local iff the outermost nominal type constructor of `U` is defined in the current package; blanket view impls (`impl[T] Trait for &T`) are permitted only in `Trait`'s defining package.
- **Cross-package coherence (`E1201`):** Pairwise overlap checking runs across all packages (concrete, generic-instance, view, blanket, and built-in forwarded view impls) with no specialization, negative bounds, or priorities.
- **Single-home forwarded observing traits (§11.7):** Exactly five traits (`Eq`, `Ord`, `Key`, `Display`, `Debug`) automatically forward through `&T`, owned in one place in Sema (D65) and participating in coherence.
- **`self`-parameter-type method resolution (§11.4, §3.7):** At each deref step `R_k`, exact `self: R_k` (`move fn` on `R_k`, or non-move `fn` on `U` when `R_k = &U`) ranks before auto-ref `self: &R_k` (excluding built-in `Clone for &T` on `&T` and excluding `move fn` on `&R_k` from an owned receiver `R_k`).

### Stage C — `IntoIter[T]` and Unified Observing Iteration (§13.2a, §13.5, §9.6, §11.7)
- `pub trait IntoIter[T]` lives in `std.traits` with `type Iter: Iter[T]` and `move fn into_iter() -> Self.Iter`, plus the blanket `impl[T, I: Iter[T]] IntoIter[T] for I`.
- **One-implementation rule (`E1201`):** A given exact `Self` type may implement `IntoIter[T]` for at most one `T`. Because `Coll[T]` and `&Coll[T]` are distinct `Self` types, a collection provides consuming iteration via `impl IntoIter[T] for Coll[T]` and observing iteration via `impl IntoIter[&T] for &Coll[T]`.
- All 17 standard collections implement `IntoIter` on `&Coll` (plus consuming `IntoIter` on `List`, `HashMap`, `BTreeMap`).
- Implicit iteration (`for`, `|>`, D266 method calls, and `Iter`-constrained arguments) is uniformly driven by `&Self: IntoIter` (plus built-in sequences `[]T`, `[T; N]`, and steppable ranges), replacing duck-typed `.iter()` method lookup. Consuming `impl IntoIter for Self` is never selected implicitly — not even for temporaries.

#### C.1 — General `Iter`-Constrained Parameter Observation (Amends D267)
- Deletes Sema's hardcoded `zip` / `chain` / `zip_with` name check and amends D267's §9.6 Step 4 guardrail: at **any** call (free function, inherent/trait/extension method, or pipeline), when direct applicability fails for an argument passed to a generic parameter constrained by `Iter[E]` (`R: Iter[E]` or `where R: Iter[E]`), if `&Arg` implements `IntoIter[U]` (or is a built-in sequence), the compiler observes the argument via `(&arg).into_iter()` with full ephemeral origin tracking.
- Parameters bounded by `IntoIter` (such as `await_all` or `fn drain[T, C: IntoIter[T]](c: C)`) are unaffected and consume owned arguments as their signature states.

#### C.2 — `chain` Owned-vs-Views Call-Site Diagnostic *(Amended by `#3804`)*
- `Chained[T, L: Iter[T], R: Iter[T]]` keeps a single element parameter `T` (Laws 2 & 6).
- Under `#3804` (§13.5 Iterator and Generator Element Adaptation):
  - For `Copy` values (`List[str]`, `List[i32]`, value structs, D120 `Copy` containers), `xs.into_iter() |> chain(ys)` adapts observed `ys` (`Iter[&T]`) to `Iter[T]` at the known receiver element type `T`, yielding owned values while keeping `ys` alive (ephemerally borrowed).
  - For non-`Copy` resources (`List[File]`, `List[BTreeMap[...]]`), `xs.into_iter() |> chain(ys)` remains rejected cleanly at the call site with the tailored C.2 diagnostic naming `ys.into_iter()`.
  - In the reversed order `ys |> chain(xs.into_iter())`, the receiver fixes `T = &Elem` and the call is rejected cleanly at the call site (owned `Iter[Elem]` cannot adapt to `Iter[&Elem]`).

#### C.3 — Deliberate Change: Uniform `for` Plain-Bits Element Binding Rule
- **Deliberate behavioral change:** Observing `for` loops now apply one uniform plain-bits binding rule across all built-in sequences, all standard collections, borrowed collections, and user collections implementing `IntoIter` on `&Self`: when an iterator yields `&U` (or a tuple of views such as `(&K, &V)`), each plain-bits component (`Copy` with no drop glue and carrying no view) binds the value `U` directly, while any component needing drop (including `str`, collections, and resources) or carrying a view binds `&U`.
- Specifically, loops over `HashSet`, `BTreeMap`, `BTreeSet`, borrowed `&List`, and user collections yielding `&T` change from binding `&i32` (a view of a plain-bits element) to binding `i32` (the value); loops over owned `List` are unchanged.
- **Deliberate contrast with `let` (§3.8):** `for` keeps `&str` where `let` takes an owned `str`, because a `for` loop binding is strictly iteration-scoped while the loop already holds a shared view of the collection — binding `&str` avoids per-iteration atomic retain/release traffic across every loop over strings or collections, while §3.8 (D139) still materializes owned `str` on demand inside the loop body (`out.push(s)`, `let owned: str = s`).
- Attempting `*x` on a `for` binding that took a plain-bits value emits a targeted diagnostic pointing out that `x` already holds the value under §13.5 and suggesting removing `*`.

#### C.4 — `.iter()` as an Optional Convenience Convention
- Implementing `IntoIter` for `&MyColl` alone enables all implicit and explicit observing iteration without a `.iter()` method. Standard collections keep their 1-line `pub fn iter() -> CollIter: self.into_iter()` convenience method; calling `bag.iter()` on a user collection that implements only `IntoIter` for `&MyBag` emits a note and help naming `(&bag).into_iter()` and the 1-line `pub fn iter()` shorthand.

#### C.5 — Pre-1.0 Breaking Change for External `fn iter()`-Only User Collections
- **Pre-1.0 breaking change:** Prior to Stage C, implicit iteration (`for`, `|>`, D266 method calls, and `Iter`-constrained arguments) discovered a user collection's observing iterator by method-name lookup for `fn iter() -> It`. Under Stage C, observing iteration is uniformly trait-driven through `impl IntoIter[Elem] for &Self` (§13.2a, §13.5), with no hidden `.iter()` fallback in Sema (Law 3, D65).
- Within this repository, all 14 `fn iter()`-only stdlib collections and all affected test fixtures are migrated in Stage C (0 occurrences in `src/`, `tools/`, `examples/`, `uat/`, or `test/corpora/`).
- External pre-1.0 code that defines a custom collection with `fn iter()` but no `impl IntoIter for &MyColl` fails to compile at implicit-iteration sites with a diagnostic detecting the existing observing `fn iter()` and printing the exact copy-pasteable 3-line `impl IntoIter` block forwarding to `self.iter()`:
  ```
  error: cannot iterate over `MyBag[i32]`: `&MyBag[i32]` does not implement `IntoIter` (§13.2a, §13.5)
    = note: `MyBag[i32]` defines `fn iter() -> MyBagIter[i32]` (yielding `Iter[&i32]`), but implicit iteration uses `impl IntoIter for &Self` rather than looking up a method named `.iter()`
    = help: add an observing `IntoIter` implementation for `&MyBag`:
            impl[T] IntoIter[&T] for &MyBag[T]:
                type Iter = MyBagIter[T]
                move fn into_iter() -> MyBagIter[T]: self.iter()
  ```

### Stage D — Retirement of `flatten`/`flat_map` Twins & Hardcoded `Iterable[T]` (Status: Implemented)
- `Flattened[C, U, I]` and `FlatMapped[T, U, C, I]` in `lib/std/collections.with` are unified onto `C: IntoIter[U]` with inline `pending: Option[C.Iter]` (zero 1-element `List` heap allocation, advancing `pending` in place via `#2541`).
- Deleted the last 3 compiler-dispatched twins (`iter_flatten_views`/`FlattenedViews`, `iter_flatten_into`/`FlattenedInto`, `iter_flat_map_into`/`FlatMappedInto`) and hardcoded `trait Iterable[T]`. All **43/43** compiler-dispatched `iter_*` twins in `lib/std/` are now 100% retired; `std_iter_adapter_fn` holds only `collect[Target]()` (ready for `FromIter` to delete it completely and close `#3747`).
- Built-in sequences (`[]T`, `&[]T`, `&[T; N]`, and steppable `Range[T]`/`&Range[T]`/`RangeInclusive[T]`/`&RangeInclusive[T]`) satisfy `IntoIter` uniformly in Sema so `List[[]str] |> flatten`, `List[[i32; 2]] |> flatten`, and `List[Range[i32]] |> flatten` flatten cleanly without special-case twins.
