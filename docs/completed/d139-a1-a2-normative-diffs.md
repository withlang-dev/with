# Brief A — Normative Spec Diffs, Empirical Proofs & Stdlib Audit: Item 0, A1 (Callable Adaptation + Identity), and A2 (`Materialized[T]`)

**Baseline commit:** `d0ad308e8f419d49315228e604adbc964cec8293` (`origin/main`)  
**Compiler binary used for all empirical proofs:** `with` (`with v0.16.0.8`, built from `d0ad308e8`)  
**Canonical proposal path:** `docs/completed/d139-a1-a2-normative-diffs.md`  
**Status:** Revised per Eric's review of Brief A (all 5 A1 edits, 6-tree `TY_FN` identity sweep, 26-case Item 0 audit, D120 `&List[str]` audit, complete stdlib consumer table, and all 8 A2 edits applied and verified).

---

## Mission Fit (Verbatim Law Tests from `docs/mission.md`)

- **Law 1 (The compiler never asks for what it already knows):**
  - *Test: does this make the programmer state something the compiler can establish, or something with no consequence?*
  - **A1:** Writing `(x: &&str) => is_long(x)` when `is_long: fn(&str) -> bool` meets an independently established `fn(&&str) -> bool` demand restates a single D139 peel already forced by the two known signatures. A1 removes that ceremony while preserving every guardrail (`&File -> File` and `mut` remain rejected).
  - **A2:** `Materialized[T]` lets generic authors state D142's policy once in the signature (`-> List[Materialized[T]]`) instead of maintaining duplicate `_views` twins or pushing `.map(it.clone())` ceremony onto callers.
- **Law 2 (Demand propagation is one mechanism, not a family of conveniences):**
  - *Test: is this "the compiler figures X out from context" written as an instance of this law, with both guardrails and the order?*
  - **A1:** Strictly phase two — converts only between two independently established known callable types, regardless of argument order, never binds an unknown, never rebinds a generic parameter, and has exactly one way to adapt each parameter position (D139).
  - **A2:** `Materialized[T]` itself only computes a type. Componentwise D139 conversion of `Option`, `Result`, and fixed-arity tuples is strictly phase two between two independently established known carrier types and never applies to an unannotated binding.
- **Law 5 (Observing is not owning; transport is not duplication):**
  - *Test: does this operation create an owner the type system does not know about?*
  - **A1:** No. Reference peeling (`&&U -> &U`) copies nothing and preserves origins; owned-parameter adaptation (`&U -> U`) applies only when `U: Copy`; adapting a move-only closure into an escaping demand moves it with a single owner.
  - **A2:** No. `&Res` stays `&Res` (`&&Res -> &Res`); owned `Res` moves under ordinary move rules; borrowed carriers holding resources (`&Option[File]`, `&(i32, File)`) stay single views; `&List[File]` stays `&List[File]`.
- **Law 6 (The signature is the contract; the body is evidence about the body only):**
  - *Test: is the programmer promising something to a reader who cannot see the body? Then spell it. Otherwise never.*
  - **A1:** Parameter adaptation follows only the declared callable signatures (`fn(P_1..P_n) -> R` vs `fn(Q_1..Q_n) -> R`), never callee bodies.
  - **A2:** A generic signature explicitly states `-> List[Materialized[T]]` when it promises materialized elements versus `-> List[T]` when it preserves `T` verbatim.
- **Law 7 (Fail loudly or do the work; never produce a plausible wrong thing):**
  - *Test: did I make the success condition true by doing the work, or by redefining it?*
  - **A1-Identity:** Today `a == a2` on two materializations of the same bare function silently evaluates to `false`, and `HashMap[fn(i32) -> i32, i32]` silently inserts 3 entries and fails `get(f)`. Under Law 7 and §11.7 (D96), rejecting `==`, `!=`, ordering, and `Key` on `fn(...) -> ...` loudly is required rather than keeping silently broken pointer comparisons.

---

# Section 0 — Item 0 Memory-Safety Audit (`zip |> collect[List]()` and `zip |> collect[HashMap]()`)

### Classification

On `d0ad308e8`, `ks.iter().zip(vs.iter()) |> collect[List]()` produces `List[(&str, &isize)]` and `ks.iter().zip(vs.iter()) |> collect[HashMap]()` produces `HashMap[&str, &isize]`. Direct returns, block escapes, mutations, drops, struct storage, escaping closures, `spawn_os`, and `chan` sends are all statically rejected by `with check` (24 negative + 2 positive standalone programs below).

**However, testing the async-`Task` escape route uncovered a real safe-With use-after-free on `d0ad308e8`:** returning `work(move got)` (where `async fn work(xs: List[(&str, &isize)]) -> str` or `HashMap[&str, &isize]` or bare `&str`) past dying local `ks`/`vs`, returning `h.read_name()` on a local `&self`, returning an `async:` block capturing views, and mutating `ks.clear()` before `t.await` all compiled `ok` — and running the `List` repro under `--debug-alloc` read overwritten freed heap memory (`XXXXXXXXXXXXXXXXXXXXXXXX-1`) with zero `unsafe`. Per the Item 0 ruling, that general §14.22 ephemeral-`Task` origin-tracking defect is fixed **first** ahead of Brief A3 (11 failing-first compile-error tests `test/compile_errors/err_ephemeral_task_*.with` + 1 positive visible-origin `Task` behavior test `test/behavior/behav_ephemeral_task_caller_visible_return.with`, plus restoring the `unsafe` boundary in `test/behavior/behav_ephemeral_task_unsafe_escape_assertion.with`).

With the ephemeral-`Task` safety defect fixed, the remaining `zip |> collect` behavior is a **D142 conformance gap**: it builds a container of views where D142 says collecting views of values builds values, and every invalid escape is rejected. This conformance gap is closed by **A2's tuple clause** (`Materialized[(&str, &i32)] == (str, i32)`). Once A2 lands, an acceptance test will verify that `ks.iter().zip(vs.iter()) |> collect[List]()` produces `List[(str, i32)]` (and `List[(str, isize)]` for unsuffixed literals) and `ks.iter().zip(vs.iter()) |> collect[HashMap]()` produces `HashMap[str, i32]`, both detached from `ks` and `vs`.

### Complete 26-Case Standalone Audit Table (24 Negative + 2 Positive = 26 Standalone Programs)

Every row below corresponds 1-to-1 to one standalone `.with` program verified against `with` (`d0ad308e8`). All 24 negative cases are statically rejected by `with check`; both positive cases compile and run with `debug-alloc: leak count=0`.

| # | Standalone Program | Target | Scenario Tested | Expected | Actual on `d0ad308e8` (Exact Verbatim Diagnostic / Result) |
|---:|---|---|---|---|---|
| 1 | `item0_safety/list_escape_block.with` | `List` | Assign `zip \|> collect[List]()` to outer `var outer: List[(&str, &i32)]` inside `if true:` block; read after block | Reject | **Rejected:** `error: type mismatch in assignment` + `error: view 'outer' may originate from 'vs', which no longer lives here (§21.1 Rule 6)` |
| 2 | `item0_safety/list_escape_return_inferred.with` | `List` | Return `zip \|> collect[List]()` from inferred-return `fn bad()` over local `ks`, `vs` | Reject | **Rejected:** `error: returned ephemeral value may outlive its origin 'ks'` |
| 3 | `item0_safety/list_escape_return.with` | `List` | Return `zip \|> collect[List]()` from `fn bad() -> List[(&str, &i32)]` over local `ks`, `vs` | Reject | **Rejected:** `error: return type mismatch: ... List[(&str, &i32)], ... List[(&str, &isize)]` + `error: returned ephemeral value may outlive its origin 'ks'` |
| 4 | `item0_safety/list_store_field.with` | `List` | Store `zip \|> collect[List]()` in non-ephemeral struct `Holder { items: List[(&str, &i32)] }` | Reject | **Rejected:** `error: ephemeral references cannot be stored in structs` + `error: ephemeral references cannot be stored in generic containers` + `error: ephemeral values cannot be stored in non-ephemeral structs` |
| 5 | `item0_safety/list_use_after_drop.with` | `List` | Move/drop `ks` (`consume(move ks)`) while `got = ks.iter().zip(vs.iter()) \|> collect[List]()` is still live | Reject | **Rejected:** `error: 'ks' is moved while 'got' still views it` + `error: cannot mutate 'ks' while 'got' is a live view into it` |
| 6 | `item0_safety/list_use_after_mut.with` | `List` | Mutate `ks` (`ks.push(...)`, `ks.clear()`) while `got` is still live | Reject | **Rejected:** `error: cannot mutate 'ks' while 'got' is a live view into it` (both mutations) |
| 7 | `item0_safety/map_escape_block.with` | `HashMap` | Assign `zip \|> collect[HashMap]()` to outer `var outer: HashMap[&str, &i32]` inside `if true:` block; read after block | Reject | **Rejected:** `error: type mismatch in assignment` + `error: view 'outer' may originate from 'vs', which no longer lives here (§21.1 Rule 6)` |
| 8 | `item0_safety/map_escape_return_inferred.with` | `HashMap` | Return `zip \|> collect[HashMap]()` from inferred-return `fn bad()` over local `ks`, `vs` | Reject | **Rejected:** `error: returned ephemeral value may outlive its origin 'ks'` |
| 9 | `item0_safety/map_escape_return.with` | `HashMap` | Return `zip \|> collect[HashMap]()` from `fn bad() -> HashMap[&str, &i32]` over local `ks`, `vs` | Reject | **Rejected:** `error: return type mismatch: ... HashMap[&str, &i32], ... HashMap[&str, &isize]` + `error: returned ephemeral value may outlive its origin 'ks'` |
| 10 | `item0_safety/map_store_field.with` | `HashMap` | Store `zip \|> collect[HashMap]()` in non-ephemeral struct `Holder { m: HashMap[&str, &i32] }` | Reject | **Rejected:** `error: ephemeral references cannot be stored in structs` + `error: ephemeral references cannot be stored in generic containers` + `error: ephemeral values cannot be stored in non-ephemeral structs` |
| 11 | `item0_safety/map_use_after_drop.with` | `HashMap` | Move/drop `ks` (`consume(move ks)`) while `got = ks.iter().zip(vs.iter()) \|> collect[HashMap]()` is still live | Reject | **Rejected:** `error: 'ks' is moved while 'got' still views it` + `error: cannot mutate 'ks' while 'got' is a live view into it` |
| 12 | `item0_safety/map_use_after_mut.with` | `HashMap` | Mutate both `ks.clear()` and `vs.clear()` while `got` is still live | Reject | **Rejected:** `error: cannot mutate 'ks' while 'got' is a live view into it` + `error: cannot mutate 'vs' while 'got' is a live view into it` |
| 13 | `item0_safety2/list_escape_block_exact.with` | `List` | Exact-type `var outer: List[(&str, &isize)] = []` assigned inside `if true:` block; read after block | Reject | **Rejected:** `error: view 'outer' may originate from 'vs', which no longer lives here (§21.1 Rule 6)` |
| 14 | `item0_safety2/list_escape_ks_only.with` | `List` | `fn bad(vs: &List[isize]) -> List[(&str, &isize)]` with local `ks` only | Reject | **Rejected:** `error: returned ephemeral value may outlive its origin 'ks'` |
| 15 | `item0_safety2/list_escape_vs_only.with` | `List` | `fn bad(ks: &List[str]) -> List[(&str, &isize)]` with local `vs` only | Reject | **Rejected:** `error: returned ephemeral value may outlive its origin 'vs'` |
| 16 | `item0_safety2/list_use_after_drop_vs.with` | `List` | Move/drop `vs` (`consume(move vs)`) while `got` is still live | Reject | **Rejected:** `error: 'vs' is moved while 'got' still views it` + `error: cannot mutate 'vs' while 'got' is a live view into it` |
| 17 | `item0_safety2/list_use_after_mut_vs.with` | `List` | Mutate `vs` (`vs.clear()`) while `got` is still live | Reject | **Rejected:** `error: cannot mutate 'vs' while 'got' is a live view into it` |
| 18 | `item0_safety2/map_escape_block_exact.with` | `HashMap` | Exact-type `var outer: HashMap[&str, &isize]` assigned inside `if true:` block; read after block | Reject | **Rejected:** `error: view 'outer' may originate from 'vs', which no longer lives here (§21.1 Rule 6)` |
| 19 | `item0_safety2/map_escape_vs_only.with` | `HashMap` | `fn bad(ks: &List[str]) -> HashMap[&str, &isize]` with local `vs` only | Reject | **Rejected:** `error: returned ephemeral value may outlive its origin 'vs'` |
| 20 | `item0_safety2/map_use_after_drop_vs.with` | `HashMap` | Move/drop `vs` (`consume(move vs)`) while `got` is still live | Reject | **Rejected:** `error: 'vs' is moved while 'got' still views it` + `error: cannot mutate 'vs' while 'got' is a live view into it` |
| 21 | `a1_a2_proofs/item0_list_escape_closure.with` | `List` | Capture `got = ks.iter().zip(vs.iter()) \|> collect[List]()` in escaping closure `move () => got.len()` returned from function | Reject | **Rejected:** `error: escaping closure cannot capture ephemeral references` + `error: returned ephemeral value may outlive its origin 'ks'` |
| 22 | `a1_a2_proofs/item0_map_escape_closure.with` | `HashMap` | Capture `got = ks.iter().zip(vs.iter()) \|> collect[HashMap]()` in escaping closure `move () => got.len()` returned from function | Reject | **Rejected:** `error: escaping closure cannot capture ephemeral references` + `error: returned ephemeral value may outlive its origin 'ks'` |
| 23 | `a1_a2_proofs/item0_list_escape_spawn.with` | `List` | Pass `got = ks.iter().zip(vs.iter()) \|> collect[List]()` into OS thread via `std.thread.spawn_os(move () => got.len() as i32)` | Reject | **Rejected:** `error: escaping closure cannot capture ephemeral references` + `error: thread.spawn_os captures non-Send value 'got'` |
| 24 | `a1_a2_proofs/item0_map_escape_spawn.with` | `HashMap` | Pass `got = ks.iter().zip(vs.iter()) \|> collect[HashMap]()` into OS thread via `std.thread.spawn_os(move () => got.len() as i32)` | Reject | **Rejected:** `error: escaping closure cannot capture ephemeral references` + `error: thread.spawn_os captures non-Send value 'got'` |
| 25 | `a1_a2_proofs/item0_list_valid_return.with` | `List` | **Positive:** return `ks.iter().zip(vs.iter()) \|> collect[List]()` from `fn zip_list(ks: &List[str], vs: &List[isize]) -> List[(&str, &isize)]` | Accept | **Accepted & ran cleanly:** stdout `alpha-1:10`, `debug-alloc: leak count=0 allocations=10` |
| 26 | `a1_a2_proofs/item0_map_valid_return.with` | `HashMap` | **Positive:** return `ks.iter().zip(vs.iter()) \|> collect[HashMap]()` from `fn zip_map(ks: &List[str], vs: &List[isize]) -> HashMap[&str, &isize]` | Accept | **Accepted & ran cleanly:** stdout `len=2`, `debug-alloc: leak count=0 allocations=14` |

---

# Section 1 — A1: Callable Parameter Adaptation (Candidate (b), Revised)

## 1.1 Exact Revised Normative Spec Diff (against `d0ad308e8`)

Applies cleanly (`patch -p1`) to `docs/spec/003_borrowing.md` and `docs/spec/012_closures.md` at `d0ad308e8` (disjoint from A2's hunks in `docs/spec/003_borrowing.md`). Incorporates all 5 of Eric's edits:
1. Rule stated once, in §12.4 (`docs/spec/003_borrowing.md` keeps `kept2` + one single sentence referring to §12.4).
2. §12.4 explicitly states the demanded callable type may be established by any other argument or by context, regardless of argument order.
3. Deleted `(`R == R`)`.
4. Kept the allocation sentence as written.
5. Kept the pointer-equality bullet until A1-identity lands (Section 2's `a1id.patch` deletes it).

```diff
--- a/docs/spec/003_borrowing.md
+++ b/docs/spec/003_borrowing.md
@@ -382,7 +382,11 @@
 // view's origin, grants no mutable access, and lives no longer than it.
 fn is_long(s: &str) -> bool: s.len() > 3
 let kept = words.iter().filter(is_long(it)).count()   // it: &&str meets &str
+let kept2 = words.iter().filter(is_long).count()      // fn(&str) -> bool adapts to fn(&&str) -> bool (§12.4)
 ```
+
+A known callable may also satisfy an independently established callable
+demand whose parameter types differ by D139 (§12.4).
 
 An owned-value demand is established independently by:
 
--- a/docs/spec/012_closures.md
+++ b/docs/spec/012_closures.md
@@ -107,7 +107,72 @@
   captureless closure coerces to an `extern "C"` function pointer
   (§14.19): C receives the code pointer alone.
 
+**Callable parameter adaptation.** A known callable value of type
+`fn(P_1, ..., P_n) -> R` satisfies an independently established known
+callable demand `fn(Q_1, ..., Q_n) -> R` when every parameter position `i`
+either matches identically (`Q_i == P_i`) or converts from `Q_i` to `P_i`
+by D139 (§3.8):
+
+- **Reference peeling (`&&U` → `&U`, and nested `&...&U` → `&U`):**
+  permitted for values and non-`Copy` resources alike. Peeling copies
+  nothing; the callee receives the inner view with the caller's origin.
+- **Owned-parameter copy (`&U` → `U`, and nested `&...&U` → `U`):**
+  permitted only when `U: Copy` and the callee declared an owned parameter
+  `P_i = U`. Copying a non-`Copy` resource (`&File` → `File`) is rejected.
+  For `Copy` types such as `str`, this performs the ordinary `Copy`
+  operation (`str`'s O(1) hold increment, D111) because the callee demanded
+  ownership.
+
+The rule is uniform across every callable value by its type — named
+functions, method values, and closure variables, inside and outside
+generics — and is subject to the following boundaries:
+
+- **Known types on both sides (Law 2, phase two).** Both the callable's
+  type and the demanded callable type must already be known. The demanded
+  callable type may be established by any other argument or by the
+  context, regardless of argument order (for example, a generic function
+  whose callable parameter comes before the parameter that fixes `T`).
+  Adaptation never binds an unknown, never rebinds a generic type
+  parameter, and never drives type inference: an unconstrained generic
+  call `apply(is_long)` against `fn apply[A](f: fn(A) -> bool)` binds
+  `A = &str` directly.
+- **Identical return type.** Return types must be identical; there is no
+  return-type adaptation.
+- **No mutable parameters or mutable views.** Neither `P_i` nor `Q_i` at
+  an adapted position may be a `mut` parameter mode (`fn(mut T) -> R`,
+  §3.8a) or a mutable view (`&mut`, excluded from safe With per §3.1).
+- **Semantic reference.** An adapted callable has the exact semantics of
+  the equivalent ordinary With forwarding closure —
+  `(x_1: Q_1, ..., x_n: Q_n) => f(x_1, ..., x_n)` in non-escaping
+  positions, and `move (x_1: Q_1, ..., x_n: Q_n) => f(x_1, ..., x_n)` where
+  ownership of `f` transfers into an escaping adapted callable. The
+  compiler may optimize the representation (for example, to a direct ABI
+  thunk or specialized call), but never gives it weaker rules:
+  - It preserves capture ownership, borrow origins, mutation permissions,
+    effects, `may_suspend`, and escape restrictions (§12.1–§12.4).
+  - It never creates a second owner of a move-only closure: adapting an
+    owned closure into an escaping demand moves it, invalidating the
+    original binding.
+  - It never extends the lifetime of a captured view: an ephemeral
+    (non-`move`) callable cannot be adapted into an escaping position.
+  - It must not introduce a heap allocation that the equivalent ordinary
+    forwarding closure would not require: bare functions, method values,
+    and non-escaping closure variables allocate nothing; only an escaping
+    adapted closure variable may allocate an environment.
+  - An adapted callable is a distinct forwarding callable value and carries
+    no promise of pointer equality with the original callable.
+
 ```with
+fn is_long(s: &str) -> bool: s.len() > 3
+let kept = words.iter().filter(is_long).count()         // fn(&str) -> bool meets fn(&&str) -> bool
+let empties = words.iter().filter(str.is_empty).count() // method value adapts the same way
+
+let min = 3
+let pred: fn(&str) -> bool = (s: &str) => s.len() > min
+let long_count = words.iter().filter(pred).count()      // non-escaping closure variable, zero heap alloc
+```
+
+```with
 let xs = List.new()
 let f = () => xs.push(1)   // capture effect on xs: {write}
 f()                     // mutates xs
```

## 1.2 Empirical Proofs for A1 (Run on `d0ad308e8`)

### Allocation & `-O1` LLVM IR Beside Forwarding-Closure Equivalents

All six isolated programs were built with `with build -O1 --debug-alloc`, run under `WITH_DEBUG_ALLOC=1` / `WITH_DEBUG_ALLOC_TRACE=1`, and inspected via `with ir -O1`:

| Case | Forwarding-Closure Equivalent | Heap Allocs | Peak Live Bytes | Leaks | `-O1` LLVM IR Representation |
|---|---|---:|---:|---:|---|
| **1a. Bare named function** (`iso_1a_bare.with`, `iso_1a_filter_ir.with`) | `is_long` vs `(x: &&str) => is_long(x)` in non-escaping `filter`/`apply_sync`, local `let`, and escaping `return` | **0** | **0** | **0** | `{ ptr @__closure, ptr null }` (same shape as `{ ptr @__fn_thunk_0, ptr null }`; `env_ptr = null`) |
| **1b. Method value** (`iso_1b_method.with`, `iso_1a_filter_ir.with`) | `str.is_empty` vs `(x: &&str) => x.is_empty()` in `filter`, local `let`, and escaping `return` | **0** | **0** | **0** | `{ ptr @__closure, ptr null }` (`env_ptr = null`) |
| **1c. Non-escaping closure variable** (`iso_1c_nonesc_var.with`) | `let pred: fn(&str) -> bool = (s: &str) => s.len() > min` wrapped in `(x: &&str) => pred(x)` passed to sync HOF / `filter` | **0** | **0** | **0** | Both envs stack-allocated (`%4 = alloca { ptr }` for `&min`, `%0 = alloca { ptr }` for `&pred`); zero `with_alloc` calls |
| **1d. Escaping adapted closure variable** (`iso_1d_esc_var.with`) | `fn wrap_escaping(pred: fn(&str) -> bool) -> fn(&&str) -> bool: move (x: &&str) => pred(x)` | **2** (1 inner `pred` + **1 wrapper**) | **64** (24B + **32B** in 32B buckets) | **0** | `call ptr @with_alloc_aligned(i64 32, i64 8)` for `{ ptr @__closure_env_drop_1, ptr null, { { ptr, ptr } } }`, tagged `\| 2`; non-`move` return rejected (`returned closure captures pred by place and may outlive it`) |
| **1e. Move-only closure** (`iso_1e_move_only.with`, `a1_1e_move_only_err.with`) | `Token: Drop` (non-`Copy`, non-`Clone`) moved into `pred`, then into `wrap_move(pred)` | **2** (24B + 32B) | **64** | **0** | `Token.drop` executes **once** (`dropped == 42`); second use of `pred` rejected (`use of moved value 'pred': a callable is not Copy (§12.4)`) |
| **1f. `&str -> str` copy** (`iso_1f_str_copy.with`) | `(x: &str) => take_str(x)` and `(x: &&str) => take_str(x)` on a 47B heap `str` | **5** (all inside `.to_owned()`; **0** in adapters) | **128** | **0** | Ordinary counted `str` hold increment; no second string buffer allocated; original `s` remains valid |

### Boundary & Inference Proofs

- **Return adaptation rejected:** `fn(&str) -> &str` meeting `fn(&str) -> str` and `fn(&&str) -> &&str` meeting `fn(&&str) -> &str` both fail (`error: type mismatch in binding`).
- **`mut` mode and `&mut` views rejected:** `fn(mut i32) -> bool` vs `fn(&i32) -> bool` rejected in both directions (`the two modes do not convert (§3.8a)`); `&mut i32` rejected (`&mut T is not part of safe With (§3.1)`).
- **`&Resource -> Resource` rejected:** `(x: &File) => close_file(x)` fails (`parameter 'f' expects File, actual type: &File`).
- **Never drives inference:** `fn capture_param_type[A](f: fn(A) -> bool) -> fn(A) -> bool` called with `is_long` infers `actual type: fn(&str) -> bool` directly (`A = &str`).

---

# Section 2 — A1-Identity: Forbidding `==`, `!=`, Ordering, and `Key` on `fn(...) -> ...` (`TY_FN`)

## 2.1 Root Cause on `d0ad308e8` (`f == f` Evaluates to `false`)

Observed runtime behavior of `a1_4_identity.with` on `d0ad308e8`:
- `let a: fn(i32) -> i32 = f; let a2: fn(i32) -> i32 = f; a == a2` → **`false`** (`a == a.clone()` → `true`).
- `var m: HashMap[fn(i32) -> i32, i32] = [:]; m.insert(f, 1); m.insert(f, 2); m.insert(f, 3)` → **`m.len() == 3`** and **`m.get(f).is_some() == false`**.
- `let c1: fn(i32) -> i32 = move (x: i32) => x + k; let c2 = c1.clone(); c1 == c2` → **`false`**.

Exact compiler root-cause chain at `d0ad308e8`:
1. **`src/Codegen.with:6151-6154`** (`gen_fn_abi_thunk`, called from `src/CodegenDispatch.with:1946, 1954, 1965` via `src/Codegen.with:2145-2151`): mints a fresh uncached internal LLVM function `@__fn_thunk_N` (`closure_counter += 1`) every time a bare function is materialized as a `{ ptr, ptr }` `TY_FN` value (6 distinct thunks `@__fn_thunk_0..5` in `a1_4_identity.ll`).
2. **`src/SemaCheck.with:16705-16707`**: includes `TypeKind.TY_FN` and `TypeKind.TY_GENERIC_FN` in `lhs_ptr_like`/`rhs_ptr_like`. In codegen (`src/CodegenDispatch.with:2404-2405, 2490`), `{ ptr, ptr }` is an LLVM struct rather than a pointer, so `mir_build_eq_from_sema` returns `0` and falls through to `src/CodegenDispatch.with:3776-3783` → `compare_aggregate_eq` (`src/Codegen.with:3000-3035`), comparing `(a.0 == b.0) && (a.1 == b.1)` — distinct thunk addresses for `a` vs `a2`, and distinct heap env addresses for `c1` vs `c1.clone()`.
3. **`src/SemaCheck.with:35496-35532`** (`map_key_problem`): only rejects `TY_FLOAT` and custom `eq` without `Key`, failing to reject `TY_FN` even though §11.7 (`docs/spec/011_traits.md:458-466`, D96) never listed `fn(...) -> ...` as a `Key`. `src/CodegenDispatch.with:3102-3113, 3269-3270, 2572` then hashes and compares the raw 16-byte `{ fn_ptr, env_ptr }` of distinct thunks.

## 2.2 Full 6-Tree Empirical Compiler Sweep (`d0ad308e8`)

An instrumented `with-stage1` binary built from `d0ad308e8` rejected all `==`, `!=`, `<`, `<=`, `>`, `>=` on `TypeKind.TY_FN` / `TypeKind.TY_GENERIC_FN` (`src/SemaCheck.with:16682`) and all `Key` / `HashMap` / `HashSet` uses containing `TY_FN` / `TY_GENERIC_FN` (`src/SemaCheck.with:35513`), while keeping `TypeKind.TY_EXTERN_FN` (`extern "C" fn`) accepted.

**Sanity verification of the instrumented compiler:**
- `a1_4_identity.with`: flagged all 3 `TY_FN` `==` comparisons (`a == a2`, `a == a_clone`, `c1 == c2`) and all 5 `HashMap[fn(i32) -> i32, i32]` key sites.
- `sanity_extern_fn.with`: `extern "C" fn(i32) -> i32` `a == b` and `HashMap[extern "C" fn(i32) -> i32, i32]` passed cleanly (`ok`).

**Sweep results across all trees (cleanly separated between published/production trees and `test/`):**

| Category | Tree | Scope Swept | `TY_FN` `==`/`!=`/Ord Hits | `TY_FN` `Key` Hits | Exact `file:line` List |
|---|---|---|---:|---:|---|
| **Compiler & Build** | `src/` + `build.with` | Full compiler graph (`src/main.with` covering all 151 `src/` modules) + `build.with` | **0** | **0** | *(none)* |
| **Standard Library & Engines** | `lib/` | All 11 engine `bundle.with` roots (covering all 346 migrated engine files across `bearssl`, `c_algorithms`, `compiler_rt_complex`, `lexbor`, `libspng`, `llhttp`, `mlib`, `pcre2`, `stc`, `tommyds`, `zlib`) + all 104 non-engine `lib/std/` files | **0** | **0** | *(none)* |
| **Tooling** | `tools/` | All 64 `.with` files | **0** | **0** | *(none)* |
| **Examples (Published Code)** | `examples/` | All 47 `.with` files across all standalone examples and `with.toml` projects (`c-interop`, `channels`, `ecs`, `ephemerality-and-lowering`, `idiomatic`, `json-parser`, `nebula`, `service`, `spiral`) | **0** | **0** | *(none)* |
| **Corpora** | `test/corpora/` | All 85 `.with` files across `c_algorithms`, `mlib`, `stc`, `stc_harness` | **0** | **0** | *(none)* |
| **UAT & Benchmarks** | `uat/` + `benchmarks/` | All 30 `uat/` files + all `benchmarks/` files | **0** | **0** | *(none)* |
| **Test Suite** | `test/` (excl. `test/corpora/`) | 5,929 `.with` files: first 1,568 files checked unconditionally (`behav_0..behav_generic_fn_calls_itself.with`) + all 1,216 remaining files matching the sound union of `fn(`, `HashMap`/`HashSet`, closure literals, locally declared bare `fn <name>` value uses, and fn/closure/eq/cmp/ord/key filenames (also verified `Option[fn(...)]` grep: 0 comparisons) | **0** | **0** | *(none)* |
| **TOTAL** | **All trees** | **Entire repository at `d0ad308e8`** | **0** | **0** | **Zero breaking sites anywhere** |

Forbidding `==`, `!=`, ordering, and `Key` on `TY_FN` breaks **zero** files across `src/`, `lib/`, `tools/`, `examples/`, `test/corpora/`, `uat/`, `benchmarks/`, and `test/`.

## 2.3 Exact Normative Spec Diff for A1-Identity (Stacked on A1)

Applies cleanly (`patch -p1`) to `docs/spec/011_traits.md` and `docs/spec/012_closures.md` immediately after A1's patch, deleting the temporary pointer-equality bullet in §12.4.

```diff
--- a/docs/spec/011_traits.md
+++ b/docs/spec/011_traits.md
@@ -457,13 +457,15 @@
 
 **Keys (D96).** A type is a *key*, a `HashMap` key or a `HashSet` element,
 when its `==` is structural and no part of it is a float: the integers,
-`bool`, `str`, raw pointers, and tuples, fixed arrays, `List`, `Option`,
-`Result`, `Box` and declared types whose parts are keys. Every key
-implements `Key`, which is the bound a generic container states
-(`K: Key`). A float part is refused as a key; the error names `std`'s
-`TotalF64`, a float with a total order. The map owns its keys and nothing
-else can mutate one while it is inside, so a `List` is as good a key as an
-integer.
+`bool`, `str`, raw pointers (`*const T`, `*mut T`, and `extern "C" fn`),
+and tuples, fixed arrays, `List`, `Option`, `Result`, `Box` and declared
+types whose parts are keys. Every key implements `Key`, which is the bound
+a generic container states (`K: Key`). A float part is refused as a key;
+the error names `std`'s `TotalF64`, a float with a total order. A With
+callable type (`fn(A) -> R`, §12.4) has no equality, ordering, or `Key`
+(neither directly nor as a part of a composite key). The map owns its keys
+and nothing else can mutate one while it is inside, so a `List` is as good
+a key as an integer.
 
 `std.TotalF64` (and `TotalF32`) wraps a float as a key. Its `==` is
 numeric with two changes: every NaN equals every NaN, and `-0.0` equals
--- a/docs/spec/012_closures.md
+++ b/docs/spec/012_closures.md
@@ -106,6 +106,12 @@
   the compiler specializes the callee and the call is direct. Only a
   captureless closure coerces to an `extern "C"` function pointer
   (§14.19): C receives the code pointer alone.
+- `fn(A) -> R` has no equality (`==`, `!=`), ordering (`<`, `<=`, `>`,
+  `>=`), or `Key` (§11.7). A With callable value may be a bare function
+  thunk, a frame-borrowing closure, a heap-owning `move` closure, or an
+  adapted forwarding callable, so it has no stable identity to compare or
+  hash. An `extern "C" fn` pointer is a single C code pointer and retains
+  pointer equality and `Key`.
 
 **Callable parameter adaptation.** A known callable value of type
 `fn(P_1, ..., P_n) -> R` satisfies an independently established known
@@ -159,8 +165,6 @@
     forwarding closure would not require: bare functions, method values,
     and non-escaping closure variables allocate nothing; only an escaping
     adapted closure variable may allocate an environment.
-  - An adapted callable is a distinct forwarding callable value and carries
-    no promise of pointer equality with the original callable.
 
 ```with
 fn is_long(s: &str) -> bool: s.len() > 3
```

## 2.4 Exact Compiler Diagnostics for A1-Identity

**Comparison (`==`, `!=`, `<`, `<=`, `>`, `>=` on `fn(...) -> ...`):**
```
error: cannot compare function values of type `fn(i32) -> i32` with `==`: function values have no identity to compare (§12.4)
 --> src/app.with:9:10
9 |     if a == b:
  |        ^^^^^^
  = note: a With `fn(...)` value may be a bare function thunk, a closure, or an adapted wrapper, so two values naming the same function need not have the same representation
  = help: compare an explicit tag, enum variant, or integer ID instead — or use `extern "C" fn(...)` when you need C function-pointer identity
```

**Map / Set `Key` (`HashMap[fn(...), V]`, `HashSet[fn(...)]`, or a composite key holding `fn(...)`):**
```
error: `fn(i32) -> i32` cannot be a map key: it is a function value, and function values have no identity to hash or compare (§11.7, §12.4)
 --> src/app.with:11:12
11 |     var m: HashMap[fn(i32) -> i32, i32] = [:]
   |            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
   = help: key the map by an enum tag, string name, or integer ID — or use `extern "C" fn(...)` for C function-pointer keys
```
*(When the `fn(...)` is nested inside a composite key `T`, the message reads `` `{T}` cannot be a map key: it holds a function value `{part}`, and function values have no identity to hash or compare (§11.7, §12.4) ``, matching the existing `TY_FLOAT` diagnostic structure in `src/SemaCheck.with:35542`.)*

## 2.5 Decision-Log Draft (`docs/meetings/README.md`)

> **D___ (Eric, 2026-12-06): With callable values (`fn(...) -> ...`) have no equality, ordering, or `Key` (§11.7, §12.4).** Empirical verification on `d0ad308e8` showed that `let a: fn(i32) -> i32 = f; let a2: fn(i32) -> i32 = f; a == a2` evaluated to `false` and `HashMap[fn(i32) -> i32, i32]` inserted 3 distinct entries for `f` with `m.get(f) == None`, because `gen_fn_abi_thunk` (`src/Codegen.with:6151-6154`) mints a fresh internal thunk per materialization while `SemaCheck` accepted `TY_FN` as pointer-like (`src/SemaCheck.with:16705`) and omitted `TY_FN` from `map_key_problem` (`src/SemaCheck.with:35496`), even though §11.7 (D96) never included `fn(...) -> ...` as a `Key`. A full compiler sweep across `src/`, `lib/` (including all 11 engines), `tools/`, `examples/`, `test/corpora/`, `uat/`, `benchmarks/`, and `test/` found 0 uses of `TY_FN` equality, ordering, or `Key`. `==`, `!=`, `<`, `<=`, `>`, `>=`, and `Key` are forbidden on `TY_FN` (Law 7), while `extern "C" fn` retains C function-pointer equality and `Key`.

---

# Section 3 — A2: `Materialized[T]` Built-in Type Operator & Closed 4-Clause Rule (Revised)

## 3.1 Complete Collision Audit (`d0ad308e8`)

| Candidate Name | `lib/std/` Decls (All Hits) | `src/` Decls (All Hits) | `examples/` Decls / Uses (All Hits) | `test/` Decls (All Hits) | `registry/` Decls |
|---|---:|---:|---:|---:|---:|
| **`Materialized`** | **0** (0) | **0** (0) | **0** (0) | **0** (0) | **0** |
| **`Value`** | **0** (4 comments/strings) | **0** (20 comments + 1 help string `src/main.with:7080`) | **0 decls, 2 live type uses** (`examples/c-interop/src/main.with:24`, `examples/c-interop/test/database_test.with:10` using `&[Value]`; 5 hits) | **13 With decls + 4 C `typedef struct Value` + 4 enum variants** (102 hits) | **1** (`registry/c/sqlite3/facts.with:36`: `handle Value wraps *mut sqlite3_value`) |

**All 18 `Value` declaration collisions at `d0ad308e8`:**
- `test/behavior/behav_1944_drop_after_field_vacate.with:17` (`type Value`)
- `test/behavior/behav_1944_nested_tail_move_cleanup.with:6` (`type Value`)
- `test/behavior/behav_derive_clone_recursive.with:10` (`enum Value:`)
- `test/behavior/behav_tagged_union.with:6` (`enum Value:`)
- `test/behavior/lib/issue37/core.with:1` (`pub type Value`)
- `test/behavior/lib/issue40/combo21.with:4` (`type Value`)
- `test/compile_errors/err_derive_clone_recursive_still_checks_payloads.with:10` (`enum Value:`)
- `test/compile_errors/err_union_cf_read_requires_unsafe.with:6` (`type Value = union`)
- `test/compile_errors/err_union_literal_two_fields.with:3` (`type Value = union`)
- `test/compile_errors/err_union_read_not_last_written_requires_unsafe.with:3` (`type Value = union`)
- `test/debug_alloc/da_1944_whole_move_or_field_vacate_join.with:17` (`type Value`)
- `test/emit_c/drop_enum_payloads.with:13` (`enum Value:`)
- `test/spec/spec_ss16_4_union_safety.with:6` (`type Value = union`)
- `registry/c/sqlite3/facts.with:36` (`handle Value wraps *mut sqlite3_value`, live in `examples/c-interop/`)
- `test/compile_errors/err_c_facade_byte_buffer_resource_effect.with:6` (`typedef struct Value`)
- `test/compile_errors/err_c_facade_element_buffer_resource_effect.with:6` (`typedef struct Value`)
- `test/compile_errors/err_c_facade_producer_on_parent_effect.with:17` (`typedef struct Value`)
- `test/contract/ok_effect_projection.with:14` (`typedef struct Value`)

## 3.2 `&List[str]` & D120 `Copy` Audit (Verified by Source & Live Run on `d0ad308e8`)

**Compiler source (`src/Sema.with:12935-12948`):**
- `List[T]` is `Copy` if and only if `T: Copy` (D120 copy-on-write buffer sharing under an atomic holder count; a copy increments the count without traversing elements or allocating).
- `HashMap[K, V]` and `HashSet[T]` are `Copy` if and only if all type arguments are `Copy` (D120 COW table sharing).
- Since `&T` is `Copy` (`src/Sema.with:12851`), `List[&str]` is also `Copy` under D120.
- `List[File]` and `HashMap[str, File]` are **not** `Copy` (`File: Drop` → `is_copy(File) == 0`).

**Live empirical verification (`d120_copy_pos.with` and `d120_copy_neg.with` on `with`):**
- `d120_copy_pos.with` (`let b: List[str] = &a`, `let b: List[&str] = &a`, `let b: HashMap[str, i32] = &a`, plus reusing `a` afterward): **compiled, ran, printed `List[str], List[&str], HashMap[str, i32] are ALL Copy!`, `debug-alloc: leak count=0`**.
- `d120_copy_neg.with` (`let b: List[File] = &a`, `let b: HashMap[str, File] = &a`): **both rejected** (`error: type mismatch in binding`).

**Exact `Materialized[...]` evaluation for containers (strictly consistent across Clause 1, Clause 2, Clause 4, and prose):**

| Input Type `T` | `Copy` Status of Pointee | Clause Applied | Result `Materialized[T]` | Runtime Cost & Semantics |
|---|---|---|---|---|
| `&List[str]` | `List[str]: Copy` (D120) | Clause 1 → Clause 4 | **`List[str]`** | Single COW buffer holder-count retain; zero element traversal, zero heap allocation |
| `&List[&str]` | `List[&str]: Copy` (D120) | Clause 1 → Clause 4 | **`List[&str]`** | Single COW buffer holder-count retain; `&str` elements inside the list are **never traversed** and retain their view origins |
| `&List[File]` | `List[File]` not `Copy` | Clause 2 | **`&List[File]`** | Single shared view; `&&List[File]` peels to `&List[File]` |
| `List[&str]` | *(not a ref)* | Clause 4 | **`List[&str]`** | Identity; containers are **never traversed** |

**What this means for the `flatten` twin (`iter_flatten_views` in `lib/std/collections.with:2376-2391`):**
- Today, `iter_flatten_views[T, I: Iter[&List[T]]]` (`collections.with:2388`) ALREADY relies on D120 `List[T]: Copy` via `self.cur = l` (where `l: &List[T]` and `self.cur: List[T]`), and Sema (`src/SemaCheck.with:28377-28382`) manually rejects `List[List[File]]` (`is_copy(inner) == 0`).
- Because `Materialized[&List[str]] == List[str]` (a single counted retain, zero element traversal), **`iter_flatten_views` can be eliminated completely** by unifying `iter_flatten_into` over `I: Iter[C]` where `Materialized[C]: IntoIter[U]` (`let owned: Materialized[C] = c; self.pending = owned.into_iter()`):
  - `List[List[str]].iter().flatten()` gets `C = &List[str]` → `Materialized[C] = List[str]` (D120 COW retain) → `ListIntoIter[str]` yielding `str`, with no special-case `iter_flatten_views` twin!
  - `List[List[File]].iter().flatten()` gets `C = &List[File]` → `Materialized[C] = &List[File]`, which does not implement `IntoIter`, honestly refusing to move non-`Copy` resources out of a borrowed list (matching today's behavior without special-case Sema code).

## 3.3 Exact Revised Normative Spec Diff for A2 (against `d0ad308e8`)

Applies cleanly (`patch -p1`) to `docs/spec/003_borrowing.md` and `docs/spec/013_iteration.md` at `d0ad308e8`, both alone and stacked after A1 + A1-Identity. Incorporates all Eric edits:
- Conversion from any `T` including an unbound type parameter (`T -> Materialized[T]`), with all instantiation cases and the `top_k` spec test compiled once and run over `Iter[str]`, `Iter[&str]`, `Iter[&File]`.
- Zero occurrences of `"O(1)"` or `"closed O(1) guarantee"`; replaced everywhere with `"bounded by the static shape of the type, with no traversal of a runtime collection and no heap allocation"`.
- Componentwise conversion rule moved into **§3.8** beside D139; §3.8b refers to it; explicitly never applies to an unannotated binding.
- Shortened "Why this exact carrier set" (core language-type-system reason only; dropped protocol argument).
- Prose uses `"never traversing containers"` / `"containers are never traversed"` consistently with D120 `&List[str] -> List[str]`.
- Diagnostic description removed from normative `docs/spec/013_iteration.md`.

```diff
--- a/docs/spec/003_borrowing.md
+++ b/docs/spec/003_borrowing.md
@@ -396,6 +396,21 @@
 view`, an inferred function return (§9.1), a pattern binding, or a closure
 capture preserves the reference type.
 
+**Componentwise conversion of built-in structural carriers.** Whenever an
+independently established demand asks for `Option[U]`, `Result[U, F]`, or
+a fixed-arity tuple `(U_1, ..., U_k)` and an expression has the matching
+built-in carrier `Option[A]`, `Result[A, E]`, or `(A_1, ..., A_k)`, the
+conversion succeeds if every component `A_i` satisfies `U_i` by D139
+(recursively across nested built-in carriers). Every component conversion
+is bounded by the static shape of the type, with no traversal of a runtime
+collection and no heap allocation; owned resource components move under
+ordinary move rules and borrowed resource components retain their view
+origins. This applies only between two known carrier types; it never
+applies to an unannotated binding (D179 continues to detach only bare
+views of plain bits or `str`, so an unannotated `let x = xs.first()` on a
+`List` still binds `Option[&T]` unless the callee itself returns
+`Option[Materialized[T]]` or the binding demands `Option[T]`).
+
 A view that cannot outlive its statement is the exception (D174): an
 unannotated binding or function return whose inferred view would refer to a
 statement temporary requires an owned result. If the viewed type supports
@@ -492,7 +507,132 @@
   `fn(T) -> R`, and neither converts to the other. A call through a value
   of this type follows the same rules as a direct call. A C function
   pointer type has no `mut` parameter (D218).
+
+### 3.8b Materialized Types (`Materialized[T]`)
+
+`Materialized[T]` is a built-in type operator that computes the
+materialized form of a type `T`: the type obtained by detaching every
+copyable view in work bounded by the static shape of the type, with no
+traversal of a runtime collection and no heap allocation, while leaving
+non-`Copy` resources borrowed and never traversing containers.
+
+**Type operator, not a conversion.** `Materialized[T]` only computes a
+type; naming it performs no runtime work by itself. Separately, an
+independently established demand for `Materialized[T]` (for example, a
+declared return type `-> List[Materialized[T]]`, a parameter or binding
+annotation, or a container element demand) permits the corresponding D139
+conversion (§3.8), including componentwise conversion of built-in
+structural carriers (§3.8). Inference alone never triggers materialization
+(Law 2).
+
+**Closed four-clause definition.** For any type `T`, `Materialized[T]` is
+defined by the following closed structural recursion on `T` alone:
+
+1. **View of a `Copy` type:** For `&U` (and nested `&...&U` with one or
+   more leading `&` layers where `U` is not a reference) with `U: Copy`,
+   `Materialized[&...&U] = Materialized[U]`. For non-carrier `Copy` types
+   (`i32`, `str`, `Point`, and D120 `Copy` containers such as `List[str]`
+   or `List[&str]`), Clause 4 yields `U` directly (`&str` → `str`,
+   `&&i32` → `i32`, `&List[str]` → `List[str]` as a single counted buffer
+   retain with no element traversal); for a `Copy` built-in carrier
+   (`&(&i32, &str)`, `&Option[&i32]`), recursing into `U` ensures strict
+   idempotency.
+2. **View of a non-`Copy` type (resource):** For `&Res` (and nested
+   `&...&Res` with one or more leading `&` layers where `Res` is not a
+   reference) with `Res` not `Copy`, `Materialized[&...&Res] = &Res` — a
+   single shared view (`&File` → `&File`, `&&File` → `&File`,
+   `&List[File]` → `&List[File]`). Nested views peel, but a view of a
+   resource never becomes an owned resource.
+3. **Built-in structural carriers:** `Option`, `Result`, and fixed-arity
+   tuples recurse on their component types:
+   - `Materialized[Option[A]] = Option[Materialized[A]]`
+   - `Materialized[Result[A, E]] = Result[Materialized[A], Materialized[E]]`
+   - `Materialized[(A_1, ..., A_k)] = (Materialized[A_1], ..., Materialized[A_k])`
+4. **All other types (unchanged):** Every other type evaluates to itself
+   (`Materialized[U] = U`). Owned values, owned resources (`File`),
+   containers (`List[A]`, `HashMap[K, V]`, `HashSet[A]`, `BTreeMap[K, V]`,
+   `BTreeSet[A]`, `Box[A]`), slices (`[]A`), fixed arrays (`[A; N]`),
+   callables, trait objects, raw pointers, and all user-defined structs
+   and enums (such as a user's `Pair[A, B]`) are never traversed.
+
+**Why this exact carrier set.** Clause 3 is closed over `Option`,
+`Result`, and fixed-arity tuples because they are the built-in structural
+carriers of the language's own grammar and core semantics — `?`
+propagation (§10), `Option` value lifting (D103), tuple literal and
+destructuring syntax (§4.3a, §9.7), and view-origin tracking (§3.4, §21.1
+Rule 10). Inclusion is a property of the language's type system, not of
+standard-library membership; collections, arrays, and user-defined nominal
+types such as `Pair[A, B]` are outside this set and are never traversed.
 
+**Conversion from any type `T`, including an unbound type parameter.**
+A value of type `T` satisfies an independently established demand for
+`Materialized[T]` for every `T` — including an unbound generic type
+parameter `T` inside a generic body (so a generic function may write
+`out.push(item)` where `item: T` and `out: List[Materialized[T]]`). At
+each concrete instantiation, the conversion is:
+
+- when `T` is `&...&U` with `U: Copy`: copies `U` through its view layers
+  (a counted header retain for `str` or a D120 `Copy` container; ordinary
+  value copy for plain bits), then converts `U` to `Materialized[U]` if
+  `U` is a built-in carrier;
+- when `T` is `&...&Res` with `Res` not `Copy`: peels any extra reference
+  layers to a single `&Res` view, copying nothing and preserving the
+  view's origin;
+- when `T` is an owned resource `Res`: moves `Res` under ordinary move
+  rules;
+- when `T` is a built-in structural carrier (`Option`, `Result`, fixed-arity
+  tuple): applies the componentwise D139 conversion (§3.8) to each
+  component;
+- otherwise: the value itself, unchanged.
+
+**Properties and guarantees:**
+
+- **Idempotent:** `Materialized[Materialized[T]] == Materialized[T]` for
+  every type `T`.
+- **General-purpose:** Usable in any generic signature, type alias, struct
+  field, or type expression — not restricted to iteration.
+- **Cost bound:** Converting `T` to `Materialized[T]` at an independently
+  established demand performs work bounded by the static shape of the
+  type, with no traversal of a runtime collection and no heap allocation.
+- **Ordinary ownership, move, origin, and drop rules:** Owned resource
+  components move under ordinary move rules (`(&i32, File)` → `(i32, File)`
+  copies the `i32` and moves `File`); borrowed resource components remain
+  borrowed with their original view origins (`(&str, &File)` →
+  `(str, &File)` detaches `str` and preserves `&File`'s origin); a
+  borrowed carrier holding a non-`Copy` resource stays a single view
+  (`&(i32, File)` → `&(i32, File)` and `&Option[File]` → `&Option[File]`,
+  never partially moving out of a borrow).
+
+```with
+// One generic definition, compiled once, works over owned values, value views, and resource views:
+fn top_k[T: Ord, I: Iter[T]](xs: I, k: isize) -> List[Materialized[T]]:
+    var out: List[Materialized[T]] = []
+    for item in xs:
+        out.push(item)          // T -> Materialized[T] inside generic body
+    out
+
+// top_k(owned_strs.into_iter(), 3)  -> List[str]   (Iter[str]:   Materialized[str]   == str)
+// top_k(local_strs.iter(), 3)       -> List[str]   (Iter[&str]:  Materialized[&str]  == str)
+// top_k(files.iter(), 3)            -> List[&File] (Iter[&File]: Materialized[&File] == &File)
+
+// Examples of static evaluation:
+// Materialized[&str]             == str
+// Materialized[&&i32]            == i32
+// Materialized[&File]            == &File
+// Materialized[&&File]           == &File
+// Materialized[(&str, &i32)]     == (str, i32)
+// Materialized[(&str, &File)]    == (str, &File)
+// Materialized[(&i32, File)]     == (i32, File)
+// Materialized[&(&i32, &str)]    == (i32, str)
+// Materialized[Option[&str]]     == Option[str]
+// Materialized[&Option[File]]    == &Option[File]
+// Materialized[&List[str]]       == List[str]       // D120 Copy container: counted retain, no traversal
+// Materialized[&List[&str]]      == List[&str]      // D120 Copy container: elements not traversed
+// Materialized[&List[File]]      == &List[File]     // non-Copy container: stays single view
+// Materialized[List[&str]]       == List[&str]      // containers are never traversed
+// Materialized[Pair[&str, &i32]] == Pair[&str, &i32] // user structs are never traversed
+```
+
 ### 3.9 Implicit Trait Object Coercion
 
 When a function takes `&dyn Trait` and you pass `&T` where `T`
--- a/docs/spec/013_iteration.md
+++ b/docs/spec/013_iteration.md
@@ -285,6 +285,19 @@
 |> map(it * 2)` iterates it through its `iter()` (§4.7); `for i in 0..n`
 is the counter loop it always was.
 
+**Materializing iterator elements (`Materialized[T]`).** D142's policy is
+not special to `collect`: any standard-library or user-written generic
+iterator consumer states it with the built-in type operator
+`Materialized[T]` (§3.8b). A consumer returning `List[Materialized[T]]`,
+`Option[Materialized[T]]`, or a tuple of `Materialized[...]` detaches
+views of `Copy` values (`&str` → `str`, `&i32` → `i32`, `(&str, &i32)` →
+`(str, i32)`), keeps views of non-`Copy` resources borrowed (`&File` →
+`&File`, `(&str, &File)` → `(str, &File)`), and moves owned resources
+(`File` → `File`), in work bounded by the static shape of the type with no
+traversal of a runtime collection and no heap allocation. A generic
+consumer written with plain `-> List[T]` preserves the iterator's element
+type `T` unchanged (so over `local.iter()` it produces `List[&str]`).
+
 **A method call iterates a sequence (D266).** When a method call names no
 method of a sequence and names an applicable method of the iterator its
 canonical observing `.iter()` returns, the call iterates, as `for` and `|>`
```

## 3.4 Authoritative Stdlib Iterator Twin Inventory & Clean Consumer/Stage Table

*All source citations, line numbers, and Before/After types verified against `origin/main` (`429f13b62`).*

**Governing stability principle (D272):** This stack changes no type that a working program sees today, with two kinds of exception: a program that was an error and now works, and a result that did not follow D142 (`zip |> collect`, `generators.collect`).

### A. Reconciliation of Twin Counts

| Count | Exact Definition | Verified Arithmetic |
|---:|---|---|
| **39** | All `pub fn iter_*_views` in `lib/std/` | `traits` (8) + `collections` (25) + `algorithms` (4) + `string` (1) + `random` (1) |
| **40** | **Exact view twins retired by A1 + A2** (`41` view twins minus `iter_flatten_views`, handled in its own brief) | `39 - 1 + 2 = 40` (**9** by A1 alone + **31** by A2 + A1) |
| **41** | All view-adaptation twins in `lib/std/` (`39` `iter_*_views` + `2` `iter_group_by_*view_keys`) | `39 + 2` |
| **43** | All compiler-dispatched `iter_*` twins in `lib/std/` (`41` view twins + `2` `IntoIter` twins: `iter_flat_map_into`, `iter_flatten_into`) — **all 43/43 now retired (40 by D272 A1+A2, final 3 by D273 Stage D)** | `41 + 2` |

*(Non-iterator temporary-`List` in-place reorder fast paths — `list_sorted_owned`, `list_sorted_by_owned`, `list_sorted_with_owned`, `list_reversed_owned`, `list_shuffled_owned` — are not view twins and are unaffected by A1/A2.)*

### B. Authoritative Named List of All 43 `iter_*` Dispatch Twins

#### Group 1 — `lib/std/traits.with` (8 `_views` twins; all 8 retired by A1 alone)

| # | Twin Function (`lib/std/traits.with:line`) | Base Function (`traits.with:line`) | `src/SemaCheck.with` Dispatch Site | Disposition |
|---:|---|---|---|---|
| 1 | `iter_filter_views` (`traits.with:911`) | `iter_filter` (`:818`) | `predicate_over_views` | Retire via A1 |
| 2 | `iter_take_while_views` (`traits.with:926`) | `iter_take_while` (`:876`) | `predicate_over_views` | Retire via A1 |
| 3 | `iter_skip_while_views` (`traits.with:942`) | `iter_skip_while` (`:893`) | `predicate_over_views` | Retire via A1 |
| 4 | `iter_any_views` (`traits.with:944`) | `iter_any` (`:1077`) | `predicate_over_views` | Retire via A1 |
| 5 | `iter_all_views` (`traits.with:954`) | `iter_all` (`:1087`) | `predicate_over_views` | Retire via A1 |
| 6 | `iter_none_views` (`traits.with:964`) | `iter_none` (`:1097`) | `predicate_over_views` | Retire via A1 |
| 7 | `iter_find_views` (`traits.with:966`) | `iter_find` (`:1100`) | `predicate_over_views` | Retire via A1 (`find` stays `-> Option[T]`, option (a)) |
| 8 | `iter_position_views` (`traits.with:976`) | `iter_position` (`:1111`) | `predicate_over_views` | Retire via A1 |

#### Group 2 — `lib/std/collections.with` (25 `_views` + 2 `*_view_keys` + 2 `*_into` = 29 twins)

| # | Twin Function (`lib/std/collections.with:line`) | Base Function (`collections.with:line`) | `src/SemaCheck.with` Dispatch Site | Disposition |
|---:|---|---|---|---|
| 9 | `iter_collect_views` (`collections.with:1659`) | `iter_collect` (`:1646`) | `values_from_views` | Retire via A2 |
| 10 | `iter_collect_hashset_views` (`collections.with:1682`) | `iter_collect_hashset` (`:1673`) | `values_from_views` | Retire via A2 |
| 11 | `iter_collect_btreeset_views` (`collections.with:1701`) | `iter_collect_btreeset` (`:1692`) | `values_from_views` | Retire via A2 |
| 12 | `iter_collect_pair_views` (`collections.with:1712`) | `iter_collect` (`:1646`) | tuple `(A, &B)` special case | Retire via A2 |
| 13 | `iter_collect_hashmap_views` (`collections.with:1732`) | `iter_collect_hashmap` (`:1723`) | `values_from_views` | Retire via A2 |
| 14 | `iter_collect_btreemap_views` (`collections.with:1751`) | `iter_collect_btreemap` (`:1742`) | `values_from_views` | Retire via A2 |
| 15 | `iter_sum_views` (`collections.with:1819`) | `iter_sum` (`:1810`) | `values_from_views` | Retire via A2 |
| 16 | `iter_product_views` (`collections.with:1838`) | `iter_product` (`:1829`) | `values_from_views` | Retire via A2 |
| 17 | `iter_min_views` (`collections.with:1861`) | `iter_min` (`:1849`) | `values_from_views` | Retire via A2 |
| 18 | `iter_max_views` (`collections.with:1885`) | `iter_max` (`:1873`) | `values_from_views` | Retire via A2 |
| 19 | `iter_min_by_views` (`collections.with:1919`) | `iter_min_by` (`:1900`) | `values_from_views` | Retire via A1 + A2 |
| 20 | `iter_max_by_views` (`collections.with:1957`) | `iter_max_by` (`:1938`) | `values_from_views` | Retire via A1 + A2 |
| 21 | `iter_min_with_views` (`collections.with:1994`) | `iter_min_with` (`:1979`) | `values_from_views` | Retire via A1 + A2 |
| 22 | `iter_max_with_views` (`collections.with:2018`) | `iter_max_with` (`:2006`) | `values_from_views` | Retire via A1 + A2 |
| 23 | `iter_reduce_views` (`collections.with:2044`) | `iter_reduce` (`:2032`) | `values_from_views` | Retire via A1 + A2 |
| 24 | `iter_partition_views` (`collections.with:2069`) | `iter_partition` (`:2057`) | `values_from_views` | Retire via A1 + A2 |
| 25 | `iter_unzip_views` (`collections.with:2096`) | `iter_unzip` (`:2082`) | tuple `(&A, &B)` special case | Retire via A2 |
| 26 | `iter_chunks_views` (`collections.with:2152`) | `iter_chunks` (`:2133`) | `values_from_views` | Retire via A2 |
| 27 | `iter_windows_views` (`collections.with:2197`) | `iter_windows` (`:2175`) | `values_from_views` | Retire via A2 |
| 28 | `iter_dedup_views` (`collections.with:2228`) | `iter_dedup` (`:2214`) | `values_from_views` | Retire via A2 |
| 29 | `iter_unique_views` (`collections.with:2257`) | `iter_unique` (`:2243`) | `values_from_views` | Retire via A2 |
| 30 | `iter_intersperse_views` (`collections.with:2295`) | `iter_intersperse` (`:2277`) | `values_from_views` | Retire via A2 |
| 31 | `iter_flatten_views` (`collections.with:2391`) | `iter_flatten` (`:2358`) | `flatten` special case | **Retired in D273 Stage D** (unified onto `Flattened[C: IntoIter[U], U, I]` with `pending: Option[C.Iter]`) |
| 32 | `iter_filter_map_views` (`collections.with:2406`) | `iter_filter_map` (`traits.with:833`) | `filter_map` special case | Retire via A1 *(also requires `FilterMapped.next()` origin propagation fix at `traits.with:831`)* |
| 33 | `iter_group_by_views` (`collections.with:2428`) | `iter_group_by` (`:2410`) | `values_from_views` | Retire via A1 + A2 |
| 34 | `iter_group_by_view_keys` (`collections.with:2446`) | `iter_group_by` (`:2410`) | `group_by` view-key dispatch | Retire via A1 + A2 |
| 35 | `iter_group_by_owned_view_keys` (`collections.with:2462`) | `iter_group_by` (`:2410`) | `group_by` view-key dispatch | Retire via A1 + A2 |
| 36 | `iter_flat_map_into` (`collections.with:1805`) | `iter_flat_map` (`:1786`) | `flat_map` `IntoIter` dispatch | **Retired in D273 Stage D** (unified onto `FlatMapped[T, U, C: IntoIter[U], I]` with `pending: Option[C.Iter]`) |
| 37 | `iter_flatten_into` (`collections.with:2372`) | `iter_flatten` (`:2358`) | `flatten` `IntoIter` dispatch | **Retired in D273 Stage D** (unified onto `Flattened[C: IntoIter[U], U, I]` with `pending: Option[C.Iter]`) |

#### Group 3 — `lib/std/algorithms.with` (4 `_views` twins; all 4 retired by A2 + A1)

| # | Twin Function (`lib/std/algorithms.with:line`) | Base Function (`algorithms.with:line`) | `src/SemaCheck.with` Dispatch Site | Disposition |
|---:|---|---|---|---|
| 38 | `iter_sorted_views` (`algorithms.with:256`) | `iter_sorted` (`:246`) | `values_from_views` | Retire via A2 |
| 39 | `iter_sorted_by_views` (`algorithms.with:273`) | `iter_sorted_by` (`:268`) | `values_from_views` | Retire via A1 + A2 |
| 40 | `iter_sorted_with_views` (`algorithms.with:285`) | `iter_sorted_with` (`:280`) | `values_from_views` | Retire via A1 + A2 |
| 41 | `iter_reversed_views` (`algorithms.with:296`) | `iter_reversed` (`:291`) | `values_from_views` | Retire via A2 |

#### Group 4 — `lib/std/string.with` (1 `_views` twin; retired by A2)

| # | Twin Function (`lib/std/string.with:line`) | Base Function (`string.with:line`) | `src/SemaCheck.with` Dispatch Site | Disposition |
|---:|---|---|---|---|
| 42 | `iter_collect_string_views` (`string.with:796`) | `iter_collect_string` (`:787`) | `values_from_views` | Retire via A2 |

#### Group 5 — `lib/std/random.with` (1 `_views` twin; retired by A2)

| # | Twin Function (`lib/std/random.with:line`) | Base Function (`random.with:line`) | `src/SemaCheck.with` Dispatch Site | Disposition |
|---:|---|---|---|---|
| 43 | `iter_shuffled_views` (`random.with:153`) | `iter_shuffled` (`:148`) | `values_from_views` | Retire via A2 |

### C. Clean Stdlib Iterator Consumer & Stage Table (A1 + A2; `flatten` Removed; `find` Set to `(a) Option[T]`)

*(In the Before → After columns, `xs` is a local place `List[str]` or `List[File]`, so `xs |> op` iterates via `xs.iter()` yielding `&str` or `&File`, except `first`, `last`, and `join`, which are inherent `List` methods.)*

#### Eager Consumers & Sequence-End Operations

| Operation (`lib/std/` file:line) | Current Signature(s) | Unified Signature (A1 + A2) | `let x = xs \|> op` on `List[str]` (Before → After) | `let x = xs \|> op` on `List[File]` (Before → After) | Test Coverage Marker |
|---|---|---|---|---|---|
| `first` (`collections.with:182,183`) | `List.first() -> Option[&T]` / `move fn first() -> Option[T]` | Keep `List` methods (D117) | `Option[&str]` → `Option[&str]` | `Option[&File]` → `Option[&File]` | `UNCHANGED` *(explicit `: Option[str]` demand upgraded via componentwise D139)* |
| `last` (`collections.with:187,188`) | `List.last() -> Option[&T]` / `move fn last() -> Option[T]` | Keep `List` methods (D117) | `Option[&str]` → `Option[&str]` | `Option[&File]` → `Option[&File]` | `UNCHANGED` *(explicit `: Option[str]` demand upgraded via componentwise D139)* |
| `collect[List]` (`collections.with:1646,1659,1712`) | `iter_collect` + `_views` + `iter_collect_pair_views` | `iter_collect[T, I: Iter[T]](iter: I) -> List[Materialized[T]]` | `List[str]` → `List[str]` *(on `zip`: `List[(&str, &i32)]` → `List[(str, i32)]`)* | `List[&File]` → `List[&File]` *(on `zip(strs, files)`: `List[(&str, &File)]` → `List[(str, &File)]`)* | `UNCHANGED` (bare) / `UPGRADED (View → Owned)` (on `zip`) |
| `collect[HashSet]` (`collections.with:1673,1682`) | `iter_collect_hashset` + `_views` | `iter_collect_hashset[T, I: Iter[T]](iter: I) -> HashSet[Materialized[T]]` (`Materialized[T]: Key`) | `HashSet[str]` → `HashSet[str]` | Error (`cannot copy`) → `HashSet[&File]` if `File: Key` (ephemeral), else `Key` error | `UNCHANGED` (`str`) / `ERROR → EPHEMERAL OR KEY ERROR` (`File`) |
| `collect[BTreeSet]` (`collections.with:1692,1701`) | `iter_collect_btreeset` + `_views` | `iter_collect_btreeset[T, I: Iter[T]](iter: I) -> BTreeSet[Materialized[T]]` (`Materialized[T]: Ord`) | `BTreeSet[str]` → `BTreeSet[str]` | Error (`cannot copy`) → `BTreeSet[&File]` if `File: Ord` (ephemeral), else `Ord` error | `UNCHANGED` (`str`) / `ERROR → EPHEMERAL OR ORD ERROR` (`File`) |
| `collect[HashMap]` (`collections.with:1723,1732`) | `iter_collect_hashmap` + `_views` | `iter_collect_hashmap[K, V, I: Iter[(K, V)]](iter: I) -> HashMap[Materialized[K], Materialized[V]]` (`Materialized[K]: Key`) | `HashMap[str, i32]` → `HashMap[str, i32]` *(on `zip`: `HashMap[&str, &i32]` → `HashMap[str, i32]`)* | On `zip(strs, files)`: `HashMap[&str, &File]` → `HashMap[str, &File]` | `UNCHANGED` (pairs) / `UPGRADED (View → Owned)` (on `zip`) |
| `collect[BTreeMap]` (`collections.with:1742,1751`) | `iter_collect_btreemap` + `_views` | `iter_collect_btreemap[K, V, I: Iter[(K, V)]](iter: I) -> BTreeMap[Materialized[K], Materialized[V]]` (`Materialized[K]: Ord`) | `BTreeMap[str, i32]` → `BTreeMap[str, i32]` *(on `zip`: `BTreeMap[&str, &i32]` → `BTreeMap[str, i32]`)* | On `zip(strs, files)`: `BTreeMap[&str, &File]` → `BTreeMap[str, &File]` | `UNCHANGED` (pairs) / `UPGRADED (View → Owned)` (on `zip`) |
| `collect[String]` (`string.with:787,796`) | `iter_collect_string` + `_views` | `iter_collect_string[T, I: Iter[T]](iter: I) -> str` (with `T` satisfying `u8` via D139) | N/A (`List[u8]`: `str` → `str`) | N/A (`u8` only) | `UNCHANGED` |
| `find` (`traits.with:1100,966`) | `iter_find` + `iter_find_views` | **`iter_find[T, I: Iter[T]](iter: I, pred: fn(&T) -> bool) -> Option[T]`** *(option (a) per D272)* | `Option[&str]` → `Option[&str]` | `Option[&File]` → `Option[&File]` | `UNCHANGED` *(A1 adapts `pred`)* |
| `min` / `max` (`collections.with:1849-1895`) | `iter_min`/`max` + `_views` | `iter_min`/`max[T, I: Iter[T]](iter: I) -> Option[Materialized[T]]` (`Materialized[T]: Ord`) | `Option[str]` → `Option[str]` | Error (`cannot copy`) → `Option[&File]` (if `File: Ord`) | `UNCHANGED` (`str`) / `ERROR → OK` (`File: Ord`) |
| `min_by` / `max_by` (`collections.with:1900-1974`) | `iter_min_by`/`max_by` + `_views` | `iter_min_by`/`max_by[T, K: Ord, I: Iter[T]](iter: I, key: fn(&T) -> K) -> Option[Materialized[T]]` | `Option[str]` → `Option[str]` | Error (`cannot copy`) → `Option[&File]` | `UNCHANGED` (`str`) / `ERROR → OK` (`File`) |
| `min_with` / `max_with` (`collections.with:1979-2028`) | `iter_min_with`/`max_with` + `_views` | `iter_min_with`/`max_with[T, I: Iter[T]](iter: I, f: fn(&T, &T) -> i32) -> Option[Materialized[T]]` | `Option[str]` → `Option[str]` | Error (`cannot copy`) → `Option[&File]` | `UNCHANGED` (`str`) / `ERROR → OK` (`File`) |
| `reduce` (`collections.with:2032,2044`) | `iter_reduce` + `_views` | `iter_reduce[T, I: Iter[T]](iter: I, f: fn(Materialized[T], Materialized[T]) -> Materialized[T]) -> Option[Materialized[T]]` | `Option[str]` → `Option[str]` | Error (`cannot copy`) → `Option[&File]` | `UNCHANGED` (`str`) / `ERROR → OK` (`File`) |
| `fold` (`traits.with:1051`) | `iter_fold[T, U, I: Iter[T]](iter: I, init: U, f: fn(U, T) -> U) -> U` | Keep `T` *(A1 adapts `f`)* | `U` → `U` | `U` → `U` | `UNCHANGED` |
| `sum` (`collections.with:1810,1819`) | `iter_sum` + `_views` | `iter_sum[T, I: Iter[T]](iter: I) -> Materialized[T]` (`Materialized[T]: Default`) | N/A (`List[i32]`: `i32` → `i32`) | N/A (not numeric) | `UNCHANGED` |
| `product` (`collections.with:1829,1838`) | `iter_product` + `_views` | `iter_product[T, I: Iter[T]](iter: I) -> Materialized[T]` (`Materialized[T]: One`) | N/A (`List[i32]`: `i32` → `i32`) | N/A (not numeric) | `UNCHANGED` |
| `sorted` (`algorithms.with:246,256`) | `iter_sorted` + `_views` | `iter_sorted[T, I: Iter[T]](iter: I) -> List[Materialized[T]]` (`Materialized[T]: Ord`) | `List[str]` → `List[str]` | Error (`cannot copy`) → `List[&File]` (if `File: Ord`) | `UNCHANGED` (`str`) / `ERROR → OK` (`File: Ord`) |
| `sorted_by` (`algorithms.with:268,273`) | `iter_sorted_by` + `_views` | `iter_sorted_by[T, K: Ord, I: Iter[T]](iter: I, key: fn(&T) -> K) -> List[Materialized[T]]` | `List[str]` → `List[str]` | Error (`cannot copy`) → `List[&File]` | `UNCHANGED` (`str`) / `ERROR → OK` (`File`) |
| `sorted_with` (`algorithms.with:280,285`) | `iter_sorted_with` + `_views` | `iter_sorted_with[T, I: Iter[T]](iter: I, cmp: fn(&T, &T) -> i32) -> List[Materialized[T]]` | `List[str]` → `List[str]` | Error (`cannot copy`) → `List[&File]` | `UNCHANGED` (`str`) / `ERROR → OK` (`File`) |
| `reversed` (`algorithms.with:291,296`) | `iter_reversed` + `_views` | `iter_reversed[T, I: Iter[T]](iter: I) -> List[Materialized[T]]` | `List[str]` → `List[str]` | Error (`cannot copy`) → `List[&File]` | `UNCHANGED` (`str`) / `ERROR → OK` (`File`) |
| `shuffled` (`random.with:148,153`) | `iter_shuffled` + `_views` | `iter_shuffled[T, I: Iter[T]](iter: I) -> List[Materialized[T]]` | `List[str]` → `List[str]` | Error (`cannot copy`) → `List[&File]` | `UNCHANGED` (`str`) / `ERROR → OK` (`File`) |
| `group_by` (`collections.with:2410,2428,2446,2462`) | 4 twins (`iter_group_by`, `_views`, `_view_keys`, `_owned_view_keys`) | `iter_group_by[T, K, I: Iter[T]](iter: I, f: fn(&T) -> K) -> HashMap[Materialized[K], List[Materialized[T]]]` (`Materialized[K]: Key`) | `HashMap[K, List[str]]` → `HashMap[Materialized[K], List[str]]` *(verified identical across all 4 twins)* | Error (`cannot copy`) → `HashMap[Materialized[K], List[&File]]` | `UNCHANGED` (`str`, all 4 twins) / `UPGRADED (View → Owned)` (tuple view key) / `ERROR → OK` (`File`) |
| `partition` (`collections.with:2057,2069`) | `iter_partition` + `_views` | `iter_partition[T, I: Iter[T]](iter: I, pred: fn(&T) -> bool) -> (List[Materialized[T]], List[Materialized[T]])` | `(List[str], List[str])` → `(List[str], List[str])` | Error (`cannot copy`) → `(List[&File], List[&File])` | `UNCHANGED` (`str`) / `ERROR → OK` (`File`) |
| `unzip` (`collections.with:2082,2096`) | `iter_unzip` + `iter_unzip_views` | `iter_unzip[A, B, I: Iter[(A, B)]](iter: I) -> (List[Materialized[A]], List[Materialized[B]])` | On `zip(strs, i32s)`: `(List[str], List[i32])` → `(List[str], List[i32])` | On `zip(strs, files)`: `(List[&str], List[&File])` → `(List[str], List[&File])` | `UNCHANGED` (`str, i32`) / `UPGRADED (View → Owned)` (`str, File`) |
| `position` (`traits.with:1111,976`) | `iter_position` + `_views` | Keep `T` (`iter_position[T, I: Iter[T]](iter: I, pred: fn(&T) -> bool) -> Option[i64]`) | `Option[i64]` → `Option[i64]` | `Option[i64]` → `Option[i64]` | `UNCHANGED` |
| `any` / `all` / `none` (`traits.with:1077-1097,944-964`) | `iter_any`/`all`/`none` + `_views` | Keep `T` (single signature each, A1 adapts `pred`) | `bool` → `bool` | `bool` → `bool` | `UNCHANGED` |
| `count` (`traits.with:1061`) | `iter_count[T, I: Iter[T]](iter: I) -> i64` | Keep `T` | `i64` → `i64` | `i64` → `i64` | `UNCHANGED` |
| `for_each` (`traits.with:1069`) | `iter_for_each[T, I: Iter[T]](iter: I, f: fn(T) -> Unit)` | Keep `T` *(A1 adapts `f`)* | `Unit` → `Unit` | `Unit` → `Unit` | `UNCHANGED` |
| `join` (`collections.with:2523`) | `List[str].join(sep: &str) -> str` | Keep `List[str]` method | `str` → `str` | N/A | `UNCHANGED` |
| `generators.collect` (`generators.with:63`) | `pub fn collect[T](g: impl Gen[T]) -> List[T]` | `pub fn collect[T](g: impl Gen[T]) -> List[Materialized[T]]` | On `gen fn -> &str`: `List[&str]` → `List[str]` | On `gen fn -> &File`: `List[&File]` → `List[&File]` | `UPGRADED (View → Owned)` (`&str`) / `UNCHANGED` (`&File`) |

#### Lazy Iterator Stages / Adapters (`flatten` Excluded — Dedicated Follow-Up Brief)

*(Note: lazy adapters `chunks`, `windows`, `dedup`, `unique`, and `intersperse` copy `Copy` elements under `Materialized[T]` and are recorded as a future measurement candidate under D272.)*

| Stage (`lib/std/` file:line) | Current Signature(s) | Unified Signature (A1 + A2) | Yields on `List[str]` (Before → After) | Yields on `List[File]` (Before → After) | Test Coverage Marker |
|---|---|---|---|---|---|
| `filter` (`traits.with:818,911`) | `iter_filter` + `_views` | Keep `T` (`Filtered[T, I]`, A1 adapts `pred`) | `Iter[&str]` → `Iter[&str]` | `Iter[&File]` → `Iter[&File]` | `UNCHANGED` |
| `take_while` / `skip_while` (`traits.with:876,893,926,942`) | `iter_take_while` / `iter_skip_while` + `_views` | Keep `T` (A1 adapts `pred`) | `Iter[&str]` → `Iter[&str]` | `Iter[&File]` → `Iter[&File]` | `UNCHANGED` |
| `map` (`traits.with:804`) | `iter_map[T, U, I: Iter[T]](iter, fn(T) -> U)` | Keep `T` *(A1 adapts `f`)* | `Iter[U]` → `Iter[U]` | `Iter[U]` → `Iter[U]` | `UNCHANGED` |
| `filter_map` (`traits.with:833`, `collections.with:2406`) | `iter_filter_map` + `iter_filter_map_views` | Keep `T` (`FilterMapped[T, U, I]`, A1 adapts `f` + fix `traits.with:831` origin) | `Iter[U]` → `Iter[U]` *(unannotated `s => Some(s)` yields `Iter[&str]`, materialized at `collect`)* | Error (`origin 'x'` at `traits.with:831`) → `Iter[&File]` | `UPGRADED (Error → OK)` (`File`) |
| `flat_map` (`collections.with:1786,1805`) | `iter_flat_map` + `iter_flat_map_into` | Keep `T` *(A1 adapts `f`; `Iter` vs `IntoIter` return dispatch handled with `flatten` brief)* | `Iter[U]` → `Iter[U]` | `Iter[U]` → `Iter[U]` | `UNCHANGED` |
| `chunks` (`collections.with:2133,2152`) | `iter_chunks` + `_views` | `Chunked[T, I]` yielding `List[Materialized[T]]` | `Iter[List[str]]` → `Iter[List[str]]` | Error (`cannot copy`) → `Iter[List[&File]]` | `UNCHANGED` (`str`) / `ERROR → OK` (`File`) |
| `windows` (`collections.with:2175,2197`) | `iter_windows` + `_views` | `Windowed[T, I]` yielding `List[Materialized[T]]` (`Materialized[T]: Clone`) | `Iter[List[str]]` → `Iter[List[str]]` | Error (`cannot copy`) → `Iter[List[&File]]` | `UNCHANGED` (`str`) / `ERROR → OK` (`File`) |
| `dedup` (`collections.with:2214,2228`) | `iter_dedup` + `_views` | `Deduped[T, I]` yielding `Materialized[T]` (`Materialized[T]: Eq + Clone`) | `Iter[str]` → `Iter[str]` | Error (`cannot copy`) → `Iter[&File]` (if `File: Eq`) | `UNCHANGED` (`str`) / `ERROR → OK` (`File: Eq`) |
| `unique` (`collections.with:2243,2257`) | `iter_unique` + `_views` | `Uniqued[T, I]` yielding `Materialized[T]` (`Materialized[T]: Key + Clone`) | `Iter[str]` → `Iter[str]` | Error (`cannot copy`) → `Iter[&File]` (if `File: Key`) | `UNCHANGED` (`str`) / `ERROR → OK` (`File: Key`) |
| `intersperse` (`collections.with:2277,2295`) | `iter_intersperse` + `_views` | `iter_intersperse[T, I: Iter[T]](iter: I, sep: Materialized[T]) -> Interspersed[T, I]` yielding `Materialized[T]` | `Iter[str]` → `Iter[str]` | Error (`cannot copy`) → `Iter[&File]` (with `sep: &File`) | `UNCHANGED` (`str`) / `ERROR → OK` (`File`) |
| `take` / `skip` / `step_by` / `enumerate` / `zip` / `zip_with` / `chain` / `scan` / `peekable` (`traits.with`, `collections.with`) | Single generic signatures over `Iter[T]` (no `_views` twins) | Keep `T` *(A1 adapts `zip_with` / `scan` callables)* | Unchanged (`&str`, `(i64, &str)`, `(&str, &B)`) | Unchanged (`&File`, `(i64, &File)`, `(&File, &B)`) | `UNCHANGED` |

### D. Empirical `group_by` Key-Type Verification Across All 4 Twins

Across all four existing `group_by` twins (`iter_group_by`, `iter_group_by_views`, `iter_group_by_view_keys`, `iter_group_by_owned_view_keys`), `HashMap[Materialized[K], List[Materialized[T]]]` leaves every caller-visible key type and bucket type unchanged (`HashMap[isize, List[str]]` and `HashMap[str, List[str]]`). For the composite-view-key case (`fn(&str) -> (&str, isize)`), it upgrades an ephemeral `HashMap[(&str, isize), List[str]]` to an owned `HashMap[(str, isize), List[str]]`.

## 3.5 D179 Unannotated `let x = xs |> first` Behavior (`d0ad308e8`)

Verified against `with check` (`src/SemaCheck.with:17786-17797`, `18520-18533`):

| Collection (`xs`) | `let x = xs \|> first` Inferred Type Today | `xs.push(...)` While `x` Live Today | Contrast: `let y = xs[0]` Under D179 Today | `let x: Option[T] = xs \|> first` Today → Under A2 |
|---|---|---|---|---|
| `List[str]` | `Option[&str]` | Rejected (`x` views `xs`) | Detaches to `str` (`push` OK) | Rejected → **Accepted** (componentwise D139, detaches) |
| `List[i32]` | `Option[&i32]` | Rejected (`x` views `xs`) | Detaches to `i32` (`push` OK) | Rejected → **Accepted** (componentwise D139, detaches) |
| `List[MyCopyStr]` (`{ s: str }`) | `Option[&MyCopyStr]` | Rejected (`x` views `xs`) | Stays `&MyCopyStr` (`needs_drop != 0`) | Rejected → **Accepted** (`MyCopyStr: Copy`, detaches) |
| `List[PlainPair]` (`{ a: i32, b: i32 }`) | `Option[&PlainPair]` | Rejected (`x` views `xs`) | Detaches to `PlainPair` (plain bits) | Rejected → **Accepted** (componentwise D139, detaches) |
| `List[File]` (`impl Drop`) | `Option[&File]` | Rejected (`x` views `xs`) | Stays `&File` (non-`Copy`) | Rejected → **Still rejected** (`File` not `Copy`) |

D179 fires only on bare `TY_REF` (`SemaCheck.with:18521`), never on `Option[&T]`. Under A2, unannotated `let x = xs |> first` continues to bind `Option[&T]` on `List.first()`, while an explicit `Option[T]` demand detaches via §3.8's componentwise D139 rule, and any consumer returning `Option[Materialized[T]]` yields detached `Option[T]` directly on unannotated `let`.

## 3.6 Exact Teaching Diagnostic Texts for the Naive-Author Cliff (`top_k`)

For `fn top_k[T: Ord, I: Iter[T]](xs: I, k: isize) -> List[T]`, the `.into_iter()` suggestion is emitted **only when the caller owns the source collection** (e.g. a local `let`/`var` or owned parameter), and **omitted** when the source is a borrowed parameter (`&List[str]`).

### Variant (a) — Returning `List[&str]` Past a Local Origin (Caller Owns `local` → `.into_iter()` Help Included)

```
error: cannot return `List[&str]` because it borrows from local `local` (§3.4, §5.2)
 --> src/app.with:14:5
14 |     top_k(local.iter(), 2)
   |     ^^^^^^^^^^^^^^^^^^^^^^ inferred result type is `List[&str]`
   = label @13:9 `local` is dropped at the end of this function
   = note: `top_k` preserves its iterator's element type (`T = &str` from `local.iter()`), so it returns views into `local`
   = help: if you can change `top_k`, materialize copyable elements in its signature:
           `fn top_k[T: Ord, I: Iter[T]](xs: I, k: isize) -> List[Materialized[T]]`
   = help: if ownership transfer is intended, pass an owning iterator:
           `top_k(local.into_iter(), 2)`
   = help: if you cannot change `top_k`, materialize at the call site:
           `top_k(local.iter(), 2) |> collect[List]()`
```

### Variant (b1) — Storing `List[&str]` in a Struct Field From an Owned Local `names` (Caller Owns `names` → `.into_iter()` Help Included)

```
error: cannot store `List[&str]` in field `winners` of non-ephemeral struct `Report` (§3.3, §5.2)
 --> src/app.with:23:23
23 |     Report { winners: winners }
   |                       ^^^^^^^ inferred type is `List[&str]` (field `winners` expects `List[str]`)
   = label @22:19 `winners` came from `top_k(names.iter(), 2)`
   = note: `top_k` preserves its iterator's element type (`T = &str` from `names.iter()`), so it returns views into `names`
   = help: if you can change `top_k`, materialize copyable elements in its signature:
           `fn top_k[T: Ord, I: Iter[T]](xs: I, k: isize) -> List[Materialized[T]]`
   = help: if ownership transfer is intended, pass an owning iterator:
           `top_k(names.into_iter(), 2)`
   = help: if you cannot change `top_k`, materialize at the call site:
           `top_k(names.iter(), 2) |> collect[List]()`
```

### Variant (b2) — Storing `List[&str]` in a Struct Field From a Borrowed Parameter `names: &List[str]` (Caller Does NOT Own `names` → `.into_iter()` Help Omitted)

```
error: cannot store `List[&str]` in field `winners` of non-ephemeral struct `Report` (§3.3, §5.2)
 --> src/app.with:23:23
23 |     Report { winners: winners }
   |                       ^^^^^^^ inferred type is `List[&str]` (field `winners` expects `List[str]`)
   = label @22:19 `winners` came from `top_k(names.iter(), 2)`
   = note: `top_k` preserves its iterator's element type (`T = &str` from `names.iter()`), so it returns views into `names`
   = help: if you can change `top_k`, materialize copyable elements in its signature:
           `fn top_k[T: Ord, I: Iter[T]](xs: I, k: isize) -> List[Materialized[T]]`
   = help: if you cannot change `top_k`, materialize at the call site:
           `top_k(names.iter(), 2) |> collect[List]()`
```
