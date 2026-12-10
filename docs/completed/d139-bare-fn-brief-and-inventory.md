# Brief 1 Follow-Up: Bare-Function Baseline (Item 3), `put_generic_subst` Inventory (Item 4), and Formal Brief (Item 5)

*All measurements executed against `with` (`v0.16.0.8`, built from `origin/main` `e7a09beb3`) and an isolated throwaway worktree (now removed). Zero tracked files were modified.*

*Item 0 memory-safety audit note: direct, struct, escaping-closure, `spawn_os`, and `chan` escapes on `zip |> collect[List]()` and `zip |> collect[HashMap]()` are rejected; the async-`Task` escape follow-up uncovered a general safe-With use-after-free in ephemeral `Task` origin tracking (§14.22), which was fixed first ahead of A3 (`test/compile_errors/err_ephemeral_task_*.with`). With that defect closed, `collect` over a zip of views of values builds a container of views where D142 says it builds values — a D142 conformance gap closed by A2's tuple clause. Pinned 1-to-1 by 14 standalone zip-collect compile-error tests (`test/compile_errors/err_d139_zip_collect_*.with`) and 1 positive visible-origin behavior test (`test/behavior/behav_d139_zip_collect_visible_origin.with`), plus the 12 ephemeral-`Task` tests from the preceding P0 fix.*

---

## 1. Item 3 — Measured Baseline on `main` (All 8 Observing Adapters, Bare Named Functions)

Executed all 8 observing adapters (`filter`, `take_while`, `skip_while`, `any`, `all`, `none`, `find`, `position`) in **both** `|>` and `.iter().<adapter>` forms across all 3 bare predicates (**48/48 combinations**):
1. `List[Res]` (`Res` non-Copy `impl Drop`) + `fn is_big(r: &Res) -> bool`
2. `List[str]` (heap-allocated `f"..."` strings) + `fn is_long(s: &str) -> bool`
3. `List[str]` + bare method value `str.is_empty`

| Adapter | `items \|> <ad>(is_big)` & `.iter()` (`List[Res]`) | `words \|> <ad>(is_long)` & `.iter()` (`List[str]`) | `words \|> <ad>(str.is_empty)` & `.iter()` (`List[str]`) | MEASURED `with_str_own_view` / copy count in `-O1` IR (inside adapter) |
|---|---|---|---|---|
| `filter` | **PASS & RUNS** (`FilteredViews[Res, ListIter[Res]]`, yields `&Res`) | **PASS & RUNS** (`FilteredViews[str, ListIter[str]]`, yields `&str`) | **PASS & RUNS** (`FilteredViews[str, ListIter[str]]`, yields `&str`) | **0** |
| `take_while` | **PASS & RUNS** (`TakenWhileViews[Res, ListIter[Res]]`, yields `&Res`) | **PASS & RUNS** (`TakenWhileViews[str, ListIter[str]]`, yields `&str`) | **PASS & RUNS** (`TakenWhileViews[str, ListIter[str]]`, yields `&str`) | **0** |
| `skip_while` | **PASS & RUNS** (`SkippedWhileViews[Res, ListIter[Res]]`, yields `&Res`) | **PASS & RUNS** (`SkippedWhileViews[str, ListIter[str]]`, yields `&str`) | **PASS & RUNS** (`SkippedWhileViews[str, ListIter[str]]`, yields `&str`) | **0** |
| `any` | **PASS & RUNS** (`bool`) | **PASS & RUNS** (`bool`) | **PASS & RUNS** (`bool`) | **0** |
| `all` | **PASS & RUNS** (`bool`) | **PASS & RUNS** (`bool`) | **PASS & RUNS** (`bool`) | **0** |
| `none` | **PASS & RUNS** (`bool`) | **PASS & RUNS** (`bool`) | **PASS & RUNS** (`bool`) | **0** |
| `find` | **PASS & RUNS** (`Option[&Res]`) | **PASS & RUNS** (`Option[&str]`) | **PASS & RUNS** (`Option[&str]`) | **0** |
| `position` | **PASS & RUNS** (`Option[i64]`) | **PASS & RUNS** (`Option[i64]`) | **PASS & RUNS** (`Option[i64]`) | **0** |

**LLVM IR audit (`with ir -O1`):** Zero calls to `with_str_own_view`, `with_str_clone_ref`, `with_str_retain`, `atomicrmw`, or `__drop_struct_16` inside any of the 8 observing adapters. Deleting the 8 observing `_views` twins without bare-function support would regress **all 48 working cases**. *(Note: `str.is_empty` works on `origin/main` `e7a09beb3`; it only failed on the older pinned seed `./src/main`.)*

---

## 2. Item 4 — Complete Measured Inventory of `put_generic_subst`'s `is_copy` Fallback

**Methodology:** Instrumented `put_generic_subst` (`src/SemaCheck.with:33785–33789`) in an isolated throwaway worktree off `origin/main` (`WITH_AUDIT_PUT_SUBST=1` + `WITH_DISABLE_PUT_SUBST_COPY=1`), built `:dev`, and swept `out/gen/main.with` (compiler + embedded stdlib) plus all **5,343** `.with` files (`examples/` 47, non-engine `lib/std/` 100, `test/behavior/` 2,543, `test/spec/` 210, `test/compile_errors/` 2,279, `test/internals/` 160).

### Totals
- **Compiler + embedded stdlib (`out/gen/main.with`):** 550 trace hits → **498** `cannot infer a single type` errors across 52 files when disabled — **100.0% are `List.push` (435) and `HashMap`/`HashSet.insert` (63); 0 free functions.**
- **All 5,343 repo files:** 228 files hit the fallback (33 non-internals files with own errors; 135 internals tests via imported `src/*.with`; remainder via imported `lib/std/`).

### Structural Decomposition of ALL 600 Unique Error Sites When Disabled

| Category | Unique Error Sites | Share | Exact Mechanism & Sites |
|---|---|---|---|
| **A. Receiver-fixed generic methods** (NOT free-fn inference!) | **595** | **99.17%** | `self` already fixed `T`/`K`/`V`, yet Sema re-runs `put_generic_subst` on method arguments instead of checking them as Law 2 Phase 2 owned demands:<br>• `List[T].push(&T)`: **519** (incl. 1 `v \|> push(v[0])` in `behav_d21_vec_mutator_pipeline.with:15`)<br>• `HashMap`/`HashSet`/`BTreeMap.insert(&K, &V)`: **67**<br>• `Atomic[T].store`/`.fetch_add`/`.swap`/`.compare_exchange`: **8** (`atomic_store_element_view.with`, `examples/ephemerality-and-lowering/test/ephemerality_and_lowering_test.with`)<br>• User generic `Bag[str].put(parts[1])`: **1** (`behav_d111_str_view_args.with:29`) |
| **B. Free generic functions** (EVERY single one in the entire repo!) | **5** | **0.83%** | **ALL 5** are bare named value-taking functions (`fn(i32) -> ...`) passed to `iter_map` or `iter_for_each` over `Iter[&i32]` (`ListIter[i32]`):<br>1. `test/behavior/closure_identity.with:11`: `items \|> map(double)`<br>2. `test/behavior/option_shadow_enum.with:17`: `items \|> map(double) \|> collect[List]()`<br>3. `test/behavior/vec_map_debug.with:16`: `items \|> map(double) \|> collect[List]()`<br>4. `test/behavior/behav_async_fn_value_spawns.with:15`: `[3, 2, 1] \|> map(quick)`<br>5. `test/spec/spec_ss13_3_collection_operations.with:215`: `nums.iter() \|> for_each(add_foreach)` |

**Key takeaway:** Skipping `put_generic_subst` for already-receiver-bound method type parameters (leaving method args to Law 2 Phase 2 owned demands) resolves **595/600 (99.17%)** cleanly. The remaining **5/600** are the exact owned-parameter sibling (`fn(i32)` meeting `fn(&i32)`) of Item 5's bare-function problem (`fn(&U)` meeting `fn(&&U)`).

---

## 3. Item 5 — Formal "Do the Thing" Brief: Bare Named Functions Over Iterators of Views

### Problem & Excluded Option
Once the 8 observing `_views` twins are retired in favor of `fn filter[T, I: Iter[T]](iter: I, pred: fn(&T) -> bool)` (etc.), calling `items |> filter(is_big)` on `List[Res]` binds `T := &Res`, so `pred` demands **`fn(&&Res) -> bool`** while `is_big` has type **`fn(&Res) -> bool`** (and similarly `fn(&str) -> bool` vs `fn(&&str) -> bool` for `is_long` / `str.is_empty`).
- **Excluded option:** Flattening `&&U` everywhere is excluded because [test/spec/spec_ss03_7_auto_dereferencing.with:69](../../test/spec/spec_ss03_7_auto_dereferencing.with#L69) (`assert(**rr == 42)`) and [test/compile_errors/err_d22_origin_additional_reference_layer.with](../../test/compile_errors/err_d22_origin_additional_reference_layer.with) (`nested: &&i32`) are contracts.

### Candidates

1. **(a) Leave it:** `filter(is_big(it))` / `filter(it.is_empty())` is the spelling; bare `filter(is_big)` over views is a compile error whose message names that spelling. Zero compiler cost; regresses all 48/48 working cases from Item 3.
2. **(b) Function-value adaptation (Law 2 Phase 2):** When an expression of known callable type `fn(P_1, ..., P_n) -> R` meets an independently established known callable demand `fn(Q_1, ..., Q_n) -> R`, it satisfies the demand if each `Q_i` satisfies `P_i` under existing safe view-peeling / D139 rules:
   - *Narrow:* `Q_i = &&U` (or deeper shared refs) → `P_i = &U` (works for all `U`, values and non-Copy resources alike).
   - *Generalized D139:* also allows `Q_i = &...&U` → `P_i = U` when `U: Copy` (retiring all 5 remaining free-function sites of `put_generic_subst`'s `is_copy` fallback in Item 4!).
   - **ABI & implementation cost (verified in `Codegen.with:4183–4193, 6044–6099`):**
     - No bitcast possible (`&str` passes as `%str {ptr, len}` while `&&str` passes as `ptr`; `&Res` vs `&&Res` differs by one pointer deref).
     - **Zero ABI change:** Every `TY_FN` in With is already `{ fn_ptr, env_ptr }`, and bare functions converted to callables (`CK_FN`) *already* emit a static, zero-allocation `__fn_thunk_N` via `gen_fn_abi_thunk` (`Codegen.with:6044–6099`).
     - Desugaring the Phase 2 coercion of `expr: fn(P) -> R` to `(x: Q) => expr(x)` in MIR/Sema (or adding one `wl_build_load` in `gen_fn_abi_thunk` for bare fns) requires **0 heap allocations** and **0 copies** for bare functions and non-escaping closure args, and inlines away at `-O1`.
     - **Applies uniformly outside generics:** `let f: fn(&&i32) -> bool = is_even` obeys the exact same Phase 2 rule (no `Iter`- or generic-only magic).
3. **(c) `&T` collapses to `&U` when `T = &U` in generic instantiation:**
   - Concrete contract tests (`spec_ss03_7_auto_dereferencing.with:69`, `err_d22_origin_additional_reference_layer.with`) pass unchanged because they are non-generic.
   - **Hazards inside generic bodies:** Taking `&x` of `x: T` (when `T = &U`) stops taking the address of local slot `x` and instead copies the view `&U` — breaking parametricity (`var x = a; let r = &x; x = b` changes semantics and borrow-checker invalidation), violating D139's *"generics must agree"* with concrete types, and still failing to retire Item 4's 5 `map(double)` / `for_each(add_foreach)` sites.

### 1. What the Others Do (verified in `.reference/`)
- **Rust** (`core/src/iter/traits/iterator.rs:911–958`, `rustc_hir_typeck/src/coercion.rs:326–336`): `Iterator::filter` hands `&&T` on `slice.iter()`; Rust does not adapt `fn(&T) -> bool` to `fn(&&T) -> bool`, forcing `|s| s.is_empty()` (Candidate a).
- **Vale** (`Frontend/TypingPass/.../types.scala:17–72`): `CoordT` carries a single `OwnershipT`; `&&T` cannot be formed.
- **Swift** (`Sequence.swift:751`, `lib/Sema/CSSimplify.cpp:2854, 14697`): borrowing is a convention, not nested `&T`; where callable signatures differ by subtype/convention, Swift applies `SK_FunctionConversion` and emits a SILGen reabstraction thunk (closest to Candidate b).
- **Mojo / Go / Zig:** Mojo uses parametric `Origin` conventions rather than `&&T`; Go/Zig have no `&&T` view-iterator coercion.

### 2. What the Spec Currently Says
- **§3 ([docs/spec/003_borrowing.md:370–389](../spec/003_borrowing.md#L370-L389), D139):** *"When `T: Copy`, an expression of type `&T` may satisfy an independently established owned-value demand. ... The rule applies at every reference layer: a view is `Copy`, so a `&&i32` satisfies the same demand by reading through both layers... Inference alone does not create an owned demand."*
- **§12 ([docs/spec/012_closures.md:79–81, 104–106](../spec/012_closures.md#L79-L106), D63):** *"A callable value has type `fn(A) -> R` whether it is a function, a non-`move` closure, or a `move () =>` closure. ... A call through `fn(A) -> R` is an indirect call through the pair. When a closure literal reaches a parameter within one compilation, the compiler specializes the callee and the call is direct."*
- Neither section currently states whether `fn(&U) -> R` satisfies a `fn(&&U) -> R` demand; D139's decision record explicitly states *"generics must agree"* with concrete types.

### 3. Mission Fit ([docs/mission.md](../mission.md))
- **Law 1 — The compiler never asks for what it already knows.**
  *Test: "does this make the programmer state something the compiler can establish, or something with no consequence?"*
  - **(a) Fails:** Forces `filter(is_big(it))` / `filter(it.is_empty())` when only one meaning is possible, regressing 48/48 working cases on `main`.
  - **(b) Passes:** Removes pure forwarding-lambda ceremony at every demanded callable site.
  - **(c) Passes** for `filter(is_big)`, **fails** for Item 4's `map(double)` / `for_each(add_foreach)`.
- **Law 2 — Demand propagation is one mechanism, not a family of conveniences.**
  *Test: "is this 'the compiler figures X out from context' written as an instance of this law, with both guardrails and the order?"*
  - **(a) Neutral.**
  - **(b) Passes strictly:** Phase 1 binds `T := &Res` from `ListIter[Res]` (never via conversion); Phase 2 adapts known `fn(&Res) -> bool` to known `fn(&&Res) -> bool` once at the demand; nothing fires without a demand; identical inside and outside generics.
  - **(c) Fails uniformity:** Creates a generic-only type rewrite outside Law 2, making `&T` mean different things in generic vs concrete code.
- **Law 3 — One owner per fact.**
  *Test: "if deleting this downstream code could change which programs are accepted, the boundary is wrong."*
  - **(b) Passes:** Sema records the Phase 2 adaptation; MIR lowers the thunk/wrapper; Codegen lowers MIR without guessing.
- **Law 5 — Observing is not owning; transport is not duplication.**
  *Test: "does this operation create an owner the type system does not know about?"*
  - **(a), (b), (c) Pass** for observing predicates (0 copies, 0 new owners). In (b)'s generalized D139 form (`map(double)`), a `Copy` `i32` is copied only because `double(x: i32)` explicitly requested an owned `Copy` parameter (D110).
- **Law 9 — Delete the old route once the better one exists.**
  *Test: "is this route still the unique way to say something, or a habit?"*
  - **(b) Passes completely:** Deletes all 8 observing `_views` twins AND (with receiver-bound method params fixed + generalized D139 param adaptation) deletes `put_generic_subst`'s `is_copy` fallback entirely! **(a)** and **(c)** leave Item 4's 5 free-function sites unresolved.
- **Law 11 — The compiler guarantees safety, not correctness of intent.**
  *Test: "is this needed to keep a guarantee, or does it only protect the programmer from themselves?"*
  - Refusing `items |> filter(is_big)` in **(a)** protects no safety guarantee.

### 4. Program Matrix (All 8 Observing Adapters + Item 4 Free-Fn Sites + Non-Generic Site)

| Program | **MEASURED `main`** (with 8 twins) | **PREDICTED (a): Leave it** (0 twins) | **PREDICTED (b): Fn-value adaptation** (0 twins) | **PREDICTED (c): Generic `&T` collapse** (0 twins) |
|---|---|---|---|---|
| `items \|> <ad>(is_big)` & `.iter()` (`List[Res]`, 8 adapters) | **PASS** (`FilteredViews[Res,...]` / `Option[&Res]` / `bool` / `Option[i64]`, **0 copies**) | **ERROR** (must write `is_big(it)`) | **PASS** (`Filtered[&Res,...]` / `Option[&Res]` / `bool` / `Option[i64]`, **0 copies**) | **PASS** (`Filtered[&Res,...]`, **0 copies**) |
| `words \|> <ad>(is_long)` & `.iter()` (`List[str]`, 8 adapters) | **PASS** (`FilteredViews[str,...]`, **0 retains**) | **ERROR** (must write `is_long(it)`) | **PASS** (`Filtered[&str,...]`, **0 retains**) | **PASS** (`Filtered[&str,...]`, **0 retains**) |
| `words \|> <ad>(str.is_empty)` & `.iter()` (`List[str]`, 8 adapters) | **PASS** (`FilteredViews[str,...]`, **0 retains**) | **ERROR** (must write `it.is_empty()`) | **PASS** (`Filtered[&str,...]`, **0 retains**) | **PASS** (`Filtered[&str,...]`, **0 retains**) |
| `items \|> map(double)` / `nums.iter() \|> for_each(add_foreach)` (Item 4's 5 sites) | **PASS** (via `put_generic_subst` fallback; 1 `i32` bit-copy) | **ERROR** if fallback removed | **PASS** (generalized D139 param adaptation; lets us delete fallback!) | **ERROR** if fallback removed |
| `let f: fn(&&i32) -> bool = is_even` (outside generics) | **MEASURED FAIL** | **FAIL** | **PASS** (static thunk, 0 alloc, 0 copies) | **FAIL** |

### 5. Committed BDFL Prediction
**Prediction: Candidate (b) — Function-value adaptation (Phase 2 of Law 2, generalized to both `&&U → &U` and D139 `&U → U` for `U: Copy`).**
- **Why:** (a) regresses 48/48 working expressions on `main` and fails Law 1; (c) breaks concrete-vs-generic uniformity (explicitly ruled in D139) and changes `&x` semantics inside generic bodies; (b) is pure Law 2 Phase 2, reuses With's existing `{fn_ptr, env_ptr}` static thunk representation with **0 heap alloc and 0 copies** for bare functions, preserves all contract tests untouched, deletes all 8 observing twins, AND lets us delete `put_generic_subst`'s `is_copy` fallback completely (resolving all 600/600 sites when paired with the receiver-bound method-param fix).
- **One narrow detail for Eric to confirm with (b):** Whether (b) covers **both** bare functions + runtime `fn(&U) -> R` closure variables (zero-alloc for bare fns & non-escaping args; 16-byte move env only if a runtime closure variable escapes), and whether to include the D139 `&U → U` (`U: Copy`) case in the same rule so `put_generic_subst`'s `is_copy` fallback can be deleted cleanly right away.
