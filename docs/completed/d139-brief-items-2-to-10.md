# Brief 1 Investigation — Items 2–10 (Measured vs Predicted)

*All measurements executed against `with` (`v0.16.0.8`, built from `origin/main` `e7a09beb3`) with isolated scratch programs. Zero tracked files were modified. Every result is explicitly labeled **MEASURED (today's compiler)** or **PREDICTED (candidate design)**.*

---

## Item 0 — Zip-Collect Memory-Safety Audit (MEASURED)

Before proceeding with D139 Brief A, an adversarial memory-safety audit tested escape, mutation-while-live, drop-order, escaping-closure, cross-thread (`spawn_os`), channel (`chan`), and async `Task` cases on `zip |> collect[List]()` (`List[(&K, &V)]`) and `zip |> collect[HashMap]()` (`HashMap[&K, &V]`) across both zipped source origins (`ks` and `vs`) and struct-field storage. Every direct return, mutation, struct-storage, escaping-closure, `spawn_os`, and `chan` escape is rejected; the async-`Task` follow-up uncovered a general safe-With use-after-free in ephemeral `Task` origin tracking (§14.22, affecting `async fn`, `async` methods, `async:` blocks, and `move` arguments), which was fixed first ahead of A3 (`test/compile_errors/err_ephemeral_task_*.with`). With that safety defect closed, **`collect` over a zip of views of values builds a container of views where D142 says it builds values — a D142 conformance gap closed by A2's tuple clause.** Regression tests pin the zip-collect routes 1-to-1: 14 standalone compile-error tests under `test/compile_errors/err_d139_zip_collect_*.with` (7 `List` + 7 `HashMap`) plus 1 positive visible-origin behavior test (`test/behavior/behav_d139_zip_collect_visible_origin.with`), alongside the 11 ephemeral-`Task` compile-error tests and 1 positive visible-origin `Task` behavior test from the preceding P0 fix.

---

## Item 2 — Exact Binding & Views Satisfying `Ord`, `Eq`, `Key` Today

### MEASURED (`item2_bounds.with`, `item2_ops_on_ref.with`)

| Reference Type | `[T: Ord]` | `[T: Eq]` | `[T: Key]` | `x < b` / `a == b` in generic fn |
|---|---|---|---|---|
| `&i32` (direct & `List[i32].iter()`) | **FAIL** | **FAIL** | **PASS** | Blocked at bound |
| `&str` (direct & `List[str].iter()`) | **FAIL** | **FAIL** | **PASS** | Blocked at bound |
| `&MyCopy` (struct impls `Eq`, `Ord`, `Key`) | **PASS** | **PASS** | **PASS** | **PASS & RUNS** (`false`, `true`, `3`) |
| `&MyNonCopy` (non-Copy struct impls `Eq`, `Ord`, `Key`) | **PASS** | **PASS** | **PASS** | **PASS & RUNS** (`3`) |

**Exact compiler diagnostics:**
```text
error: type '&i32' does not implement trait 'Ord' required by bound 'T: Ord'
error: type '&i32' does not implement trait 'Eq' required by bound 'T: Eq'
error: type '&str' does not implement trait 'Ord' required by bound 'T: Ord'
error: type '&str' does not implement trait 'Eq' required by bound 'T: Eq'
```

**Root cause in `origin/main:src/SemaCheck.with`:**
- `Key` (`SemaCheck.with:34608, 35487`) and `Display`/`Debug` (`:34568, 34612`) already peel all `TY_REF` layers universally.
- `Ord`/`Eq` (`:34616–34623`) call `get_type_name(resolved)` (`:44748–44759`), which strips `TY_REF` for nominal structs/enums (`&MyCopy` → `"MyCopy"` → **PASS**), but returns `0` for primitives (`&i32`, `&str`), falling back to `"&i32"` → **FAIL**.
- **Bonus bug found (`item4h_topk_inferred.with`):** Even though `&MyNonCopy` passes `Ord` and `<`, `&&MyNonCopy` fails `<` inside `List[&MyNonCopy].sort()` (`std/algorithms.with:52:12: selected operator receiver cannot accept the exact operand type`) — fixed by Rule 0 (`&&T → &T`).

**Takeaway:** Views of structs *already* satisfy `Ord`/`Eq`/`Key`, and views of primitives *already* satisfy `Key`/`Display`/`Debug`. Fixing the primitive-vs-nominal split makes observing traits (`Ord`/`Eq`/`Key`/`Display`/`Debug`) uniform across all `&T`.

---

## Item 3 — View Lifetime Across `next()`

### 1. Audit of all 77 `impl ... Iter[...]` blocks in `origin/main:lib/std/` (MEASURED)
- **Zero** stdlib iterators are lending/streaming iterators borrowing from an internal buffer mutated by `next()`.
- All 18 collection view iterators (`ListIter`, `SliceIter`, `MapIter`/`Keys`/`Values`, `BTreeMapIter`, `SetIter`, `DequeIter`, etc.) carry `@[iter_of_self]` and borrow the external collection.
- `JsonItems` (`lib/std/json.with:470`) is `ephemeral { source: &str, ... }` borrowing the external JSON buffer. `lines()` returns owned `List[str]`.

### 2. User-Written Lending Iterator Test (MEASURED)
We wrote a lending iterator `MutBufIter { buf: List[str], count: isize }` whose `mut fn next() -> Option[&str]` mutates `self.buf` and yields `Some(&self.buf[0])`:
- In `for s in iter:` (`item3_lending_for.with`): **COMPILES & RUNS** (`line-0`, `line-1`, `line-2`).
- Holding `first` across a second `iter.next()` directly (`item3_lending_direct.with`): **REJECTED:**
  ```text
  error: cannot mutate `iter` while `first` is a live view into it
  18 |     let second: Option[&str] = iter.next()
     |                                ^^^^^^^^^^^
    = label @17:5 `first` views a value stored in `iter`
    = label @18:32 mutation would invalidate that view
    = label @19:5 view is used here after the mutation
  ```
- Holding `first` across `iter.next()` **inside a generic `fn hold_two[T, I: Iter[T]](xs: I)`** (`item3_lending_generic.with`): **ALSO REJECTED** with the exact same diagnostic!
- Same `hold_two` called on `xs.iter()` (`ListIter[str]`, `@[iter_of_self]`) (`item3_list_generic.with`): **COMPILES & RUNS** (`first=alpha-1 second=beta-1`).

### 3. Governing Spec Text
- **§13.2 (`docs/spec/013_iteration.md:85–109`):** `@[iter_of_self]` declares that the iterator borrows the underlying collection (not itself); iterators without `@[iter_of_self]` fall back to conservative borrowing where yielded views borrow `self`.
- **§21.1 Rules 1, 6, 10 (`docs/spec/021_borrow-checker-rules.md:14–18, 34–37, 120–134`):** View-liveness blocks `mut self` (`next()`) while a view into `self` is live, and `Option[&T]` propagates origins transparently.

**Conclusion:** Soundness is already enforced statically. Late materialization across `next()` works on every `@[iter_of_self]` collection iterator and is safely rejected on lending iterators.

---

## Item 4 — Materialization Named by the Author (Existing Machinery FIRST)

### 1. Testing `trait Materialize { type Out; move fn materialize() -> Self.Out }` Today (MEASURED)
Running `item4a*` and `item4b*` against today's compiler hit **four separate hard walls**:
1. **Grammar rejects `impl Trait for &T`:** `error: expected identifier` (`impl Materialize for &i32:` and `impl[T: Copy] Materialize for &T:`).
2. **Generic `impl[T]` rejects `type Out = T`:** `error: unknown type 'T'` (`item4a5_blanket_assoc.with`).
3. **Concrete `T.Out` return type ICEs in MIR (`item4a3_fixed.with`):** even `impl Materialize for i32: type Out = i32` with `fn take_mat[T: Materialize](x: T) -> T.Out` crashes with `internal compiler error: invalid MIR before codegen ... use rvalue type is incompatible with assign destination (dest ty=3 kind=1, src ty=14 kind=4)`.
4. **Overlapping impls (`impl[T] for T` vs `impl[T: Copy] for &T`)** require specialization or negative bounds — which you explicitly ruled out.

### 2. Testing Inferred Return Types + Existing D144/D179 Rules Today (MEASURED)
Writing `fn collect_v[T, I: Iter[T]](xs: I):` with `let v = x; out.push(v)` (no trait, no type function):
- **Works today:** `Iter[&str] → List[str]`, `Iter[&i32] → List[i32]`, `Iter[&MyPlain] → List[MyPlain]`, `Iter[&NonCopyDrop] → List[&NonCopyDrop]`, `Iter[str] → List[str]`, and `ss |> top_k_inferred(2)` compiles and runs!
- **Fails D142 in 4 places (MEASURED):**
  1. Direct `out.push(x)` (without ritual `let v = x`) infers `List[&str]`.
  2. `Copy` structs with `str` fields (D120 values, e.g. `MyCopyStr { label: str, n: i32 }`) infer `List[&MyCopyStr]`, because D179 only copies plain-bits and `str`, not all `Copy` types.
  3. Tuples containing views (`enumerate` → `Iter[(i64, &str)]`) infer `List[(i64, &str)]`.
  4. Cannot spell explicit return types (`-> List[...]`) in public APIs, trait methods, or functions with early-return branches.

### 3. Plain Engineering Report
- **Existing inference + traits cannot express D142's contract today** without either (a) adding `impl for &T` + fixing generic associated types + fixing MIR `T.Out` ICE + adding trait specialization, OR (b) adding **one single general-purpose builtin type operator** (e.g., `Value[T]` / `Owned[T]`) defined by Item 8's closed O(1) rule, usable anywhere in any signature (`List[Value[T]]`, `Option[Value[T]]`, `HashMap[Value[K], Value[V]]`, struct fields, non-iterator generics) with **zero** specialization system and **zero** `impl for &T` grammar changes.
- In compiler size and complexity, **(b) is ~10× smaller** than (a) and meets your standard ("smaller compiler, smaller stdlib, simpler generic algorithms, usable anywhere").

---

## Item 5 — Side-by-Side Comparison on the 5 Exact Programs

**Counting Mechanism (MEASURED):**
- Compiled `item5_measure.with` with `with ir -O1` and audited every `call` / `atomicrmw` in generated LLVM IR via pure-With `audit_ir.with`.
- Verified in `origin/main:rt/rt_core.with:4629–4651`: `with_str_own_view` does `fetch_add(1, .AcqRel)` (1 atomic retain) on every heap `str`; `__drop_struct_16 → with_str_free` does `fetch_sub(1, .AcqRel)` (1 atomic release).
- Benchmarked `item5_bench.with` (`with run -O1`) on **`N = 100,000` non-literal heap `str`s** (`f"val-{v}-payload"`), `k = 10`.

### Measured Baseline (`N = 100,000` heap `str`s, `k = 10`, `-O1`)

| Measured Program (today's compiler) | Per-Element Scan Loop IR | Retains | Releases | Total Atomic Ops | Wall Time |
|---|---|---|---|---|---|
| `top_k_strict_b` (scans `&str`, holds `List[&str]`, materializes `k=10` at end) | **0** retains/drops in 100k scan loop | **10** | **0** (10 via temp) | **10** | **3,537 µs** |
| `top_k_agent_b` (`CopiedStrIter` at stage entrance) | `with_str_own_view` every `next()` + `__drop_struct_16` every reject/evict | **100,000** | **99,990** | **199,990** | **4,703 µs (+33%)** |
| `user_first` on `ListIter[str]` (view) | **0** | **0** | **0** | **0** | O(1) |
| `user_first` on `CopiedStrIter` (owned) | 1 `with_str_own_view` | **1** | **0** (+1 caller) | **1** | O(1) |
| `xs \|> sorted` (`iter_sorted_views`) | 1 retain/push; `List.sort` swaps headers | **100,000** | **0** | **100,000** | O(N log N) |
| `xs \|> filter(it.len() > 8) \|> count` | **0** | **0** | **0** | **0** | O(N) |
| `xs \|> map(it.len()) \|> sum` | **0** | **0** | **0** | **0** | O(N) |

### Side-by-Side Comparison (PREDICTED for Candidate Designs)

| Program | Agent's B (`Copied` at stage entrance) | Strict B (Exact binding + late `Value[T]`) |
|---|---|---|
| **1a. `lines \|> top_k(10)`** (`Iter[str]`) | Author: `fn top_k[T: Ord, I: Iter[T]](xs: I, k: isize) -> List[T]`<br>Inferred `T = str`, caller `List[str]`, **0** extra retains | Author: `fn top_k[T: Ord, I: Iter[T]](xs: I, k: isize) -> List[Value[T]]`<br>Inferred `T = str`, `Value[T] = str`, caller `List[str]`, **0** extra retains |
| **1b. `names \|> top_k(10)`** (`List[str]`, N=100k) | Wraps in `Copied`: `T = str`, caller `List[str]`, **100,000 retains + 99,990 releases = 199,990 atomic ops** | `T = &str`, `Value[T] = str`, caller `List[str]`, **10 retains + 0 scan releases** (**20,000× fewer atomic ops!**) |
| **1c. `files \|> top_k(10)`** (`List[File]`, `File: Ord`, non-Copy) | Cannot wrap in `Copied`; since `&File: Ord` already passes (Item 2), binds `T = &File` → `List[&File]` (inconsistent with `List[str]`) or fails if `Copied` required | `T = &File`, `Value[&File] = &File`, caller `List[&File]` (ephemeral, **0** copies — uniform with D142!) |
| **2. `xs \|> first`** (`fn first[T, I: Iter[T]](xs: I) -> Option[T]`) | If `Copied` triggers on `Option[T]` return: `T = str`, caller `Option[str]`, **1 retain** (breaks Case 2 view return!). | Always `T = &str`, caller `Option[&str]`, **0 retains**. Caller needing `Option[str]` gets 1 retain via Item 8 only on owned demand. |
| **3. `xs \|> sorted`** (`List[str]` / `List[File]`) | `List[str]` → `List[str]` (**100,000 retains, 0 drops**). `List[File]` fails or inconsistently returns `List[&File]`. | `fn sorted[T: Ord, I: Iter[T]](xs: I) -> List[Value[T]]`: `List[str]` → `List[str]` (**100,000 retains, 0 drops**); `List[File]` → sorted ephemeral `List[&File]` (**0 copies**). |
| **4. `xs \|> filter(it.len() > 8) \|> count`** | Still needs Rule 0 (`&&T → &T`) for named `fn(&str) -> bool`, OR pays **200,000 atomic ops** if `Copied` wraps it. | `T = &str` + Rule 0 → **0 retains, 0 releases** (works for closures & named `fn(&str) -> bool`). |
| **5. `xs \|> map(it.len()) \|> sum`** | **0 retains, 0 releases** (unless `map` triggers `Copied` → 200k ops). | `T = &str` in `map`, `isize` in `sum` → **0 retains, 0 releases**. |

---

## Item 6 — Caller Capabilities (4 Cases) & Exact Diagnostics

| Case | Agent's B (PREDICTED) | Strict B (PREDICTED) | MEASURED Today's Compiler Diagnostic |
|---|---|---|---|
| **1. Return owned values** | Works for `top_k` / `sorted`. | Works for `-> List[Value[T]]` and `collect[List]`. Naive `-> List[T]` hits Case 3 cliff (Item 7). | Passes (`item4e_inferred_run.with`). |
| **2. Return views with visible origin** (`fn pick(xs: &List[str]) -> Option[&str]: xs \|> first`) | **Broken** if `first` triggers `Copied`. | **Always works** with 0 copies (`T = &str`, origin `xs` preserved). | **MEASURED PASS & RUNS** (`item6_case2_visible.with`). |
| **3. Return views into dying local** | Triggered for non-Copy resources (`&File`). | Rejected statically whenever result holds views (`first` or naive `List[&str]`). | **MEASURED (`item6_case3_and_item7a.with`):**<br>`error: returned ephemeral value may outlive its origin 'local'` |
| **4. Store views in persistent state** | Triggered for non-Copy views. | Rejected statically by ephemerality + origin tracking. | **MEASURED (`item6_case4_and_item7b.with`, `item6_case4b_diag.with`):**<br>• `type Cache { items: List[&str] }`: `error: ephemeral references cannot be stored in structs` / `...in generic containers` / `...in non-ephemeral structs`<br>• Outer `List[&str]`: `error: view 'outer' may originate from 'local', which no longer lives here (§21.1 Rule 6)` (`= help: copy the data out before the origin's scope ends, or declare 'local' in the outer scope`)<br>• Owned field `CacheOwned { items: xs \|> naive_take_all }`: `error: type mismatch in struct literal field 'items': expected List[str], got List[&str]` |

---

## Item 7 — The Naive Author Cliff

### MEASURED Today (`item6_case3_and_item7a.with`, `item6_case4b_diag.with`, `item7_inferred_cliff.with`)
When a naive author writes `fn top_k[T: Ord, I: Iter[T]](xs: I, k: isize) -> List[T]` and a caller pipes a local `List[str]`:
1. Inferred return: `error: returned ephemeral value may outlive its origin 'local'` (**no help line**).
2. Declared `-> List[str]`: `error: return type mismatch: the function returns List[str], this value is List[&str]` + `error: returned ephemeral value may outlive its origin 'local'` (**no help line**).
3. Struct field `CacheOwned { items: xs |> naive_take_all }`: `error: type mismatch in struct literal field 'items': expected List[str], got List[&str]` (**no help line**).

**Required diagnostic fix under Strict B:** When `List[&E]` (`E: Copy`) fails an owned `List[E]` expectation or escapes a local origin:
- `help: 'top_k' returned views 'List[&str]' into 'local'; pipe 'local.into_iter()' to move elements, or collect with '|> collect[List]()'`
- `note: 'top_k' returns 'List[T]' where 'T' bound to '&str'; to return owned values for Copy elements, declare '-> List[Value[T]]'`

### D142 Compatibility & Honest Verdict on the Cliff
- **D142 (`013_iteration.md:280–284`):** Strict B does **not** contradict D142 for `collect` or any `std` collecting stage (`sorted`, `reversed`, `partition`, `group_by`, etc.), because all of them declare `Value[T]` and return `List[isize]` / `List[str]` (never `List[&isize]`) while keeping `List[&File]` for resources.
- **Candid verdict on the cliff:** The naive-author cliff **is real**. Almost every programmer's first instinct is `fn top_k[T: Ord, I: Iter[T]](xs: I, k: isize) -> List[T]`. It compiles and passes local unit tests (`let top = xs |> top_k(5); print(top[0])`), then fails at the first caller who returns or stores `top`. It is **acceptable only with** (a) the targeted diagnostic above naming `Value[T]` / `.into_iter()`, and (b) clear idiom docs showing `Value[T]` in `std`'s own collecting signatures. On the flip side, Agent's B hides a 200,000-op atomic refcount cliff on `List[str]` and breaks zero-copy `first`/`filter`, which is a worse systems-programming cliff because it fails silently at runtime instead of loudly at compile time.

---

## Item 8 — Small Containers Closed Rule

### MEASURED Today (`item8_containers.with`, `item8_containers_bind.with`)
- Constructor-propagated literals (`let b: Option[i32] = Some(&n)`, `let c: (isize, str) = (0, &s)`) **PASS** today.
- Already-typed expressions (`Option[&i32] → Option[i32]`, `Option[&str] → Option[str]`, `Result[&i32, str] → Result[i32, str]`, `(isize, &str) → (isize, str)`, `(&i32, &str) → (i32, str)`, `List[&str] → List[str]`) **ALL FAIL** today.

### Closed Rule (Strict O(1), Zero Heap Allocation, Zero Hidden Loops)
`Value[S]` (and contextual Copy materialization `S → D` at an owned demand) is defined by **exactly four inductive clauses**:
- **IN (O(1) stack/register carriers only):**
  1. `&E → Value[E]` when `E: Copy` (peeling nested `&` per D139).
  2. `Option[A] → Option[Value[A]]` (1 tag check + ≤1 O(1) Copy).
  3. `Result[A, B] → Result[Value[A], Value[B]]` (1 tag check + ≤1 O(1) Copy).
  4. Fixed-arity tuples `(A_1, ..., A_k) → (Value[A_1], ..., Value[A_k])` (compile-time constant `k` O(1) Copies; handles `enumerate`, `zip`, `MapIter`).
- **OUT (explicitly excluded):**
  1. All dynamic collections (`List[&E]`, `HashMap`, `HashSet`, `BTreeMap`, `BTreeSet`, slices `[]&E`) — prevents hidden O(n) allocations/loops.
  2. Fixed arrays `[&E; N]` — `N` can be arbitrarily large.
  3. User-defined structs and enums — no hidden structural coercion.
  4. Non-`Copy` pointees (`&File`, `&Res`) — `Value[&Res] = &Res`, preserving D111.

**Spec status:** **Needs new normative words** in `docs/spec/003_borrowing.md` (lines 370–418 currently cover only bare `&T`/`&&T`, not `Option`/`Result`/tuples).

---

## Item 9 — Exact Twin Count Reconciliation & Live Runtime Tests

### 1. Reconciling 32 vs 34 vs 36 vs 39 vs 41 vs 43 (MEASURED)

| Count | Exact Meaning | Accounting |
|---|---|---|
| **32** | Pre-D267 (`8c219e56e`) `*_views` minus 2 tuple or 2 special-branch twins | `34 - 2` |
| **34** | Exact `pub fn iter_*_views` in local `HEAD` (`8c219e56e`) | `traits` (8) + `collections` (23) + `algorithms` (2) + `string` (1) |
| **36** | `8c219e56e` `*_views` (34) + `*_into` (2: `flat_map_into`, `flatten_into`) — or +2 PR `#3748` (`reversed_views`, `shuffled_views`) | `34 + 2` |
| **39** | Exact `pub fn iter_*_views` on **`origin/main` (`e7a09beb3`)** | `34` + `reversed_views`, `shuffled_views` (PR `#3748`) + `sorted_with_views`, `min_with_views`, `max_with_views` |
| **41** | All **view-adaptation twins** on `origin/main` (`e7a09beb3`) | **39** `iter_*_views` + **2** `iter_group_by_*view_keys` (`SemaCheck.with:28556–28564`) |
| **43** | All compiler-dispatched iterator twins on `origin/main` | **41** view twins + **2** `IntoIter` twins (`iter_flat_map_into`, `iter_flatten_into`) |

### 2. Live Runtime Tests Today (`item9_runtime_*.with` — MEASURED)

| Program | Measured Today (`origin/main`) | Inferred Type Today |
|---|---|---|
| `strs \|> enumerate \|> collect[List]()` | **PASS** via `iter_collect_pair_views` | `List[(i64, str)]` |
| `strs.iter().zip(ints.iter()) \|> collect[List]()` | **PASS (D142 conformance gap; §14.22 `Task` UAF fixed first):** the compiler rejects every escape (including ephemeral `Task` escape after the P0 fix); `collect` over a zip of views of values builds a container of views where D142 says it builds values — a D142 conformance gap closed by A2's tuple clause. | **`List[(&str, &i32)]`** (ephemeral!) |
| `strs.iter().zip(ints.iter()) \|> unzip` | **PASS** via `iter_unzip_views` | `(List[str], List[i32])` |
| `keys.iter().zip(vals.iter()) \|> collect[HashMap]()` | **PASS (D142 conformance gap; §14.22 `Task` UAF fixed first):** the compiler rejects every escape (including ephemeral `Task` escape after the P0 fix); `collect` over a zip of views of values builds a container of views where D142 says it builds values (`iter_collect_hashmap_views` expects `Iter[&(K,V)]`, not `Iter[(&K,&V)]`) — a D142 conformance gap closed by A2's tuple clause. | **`HashMap[&str, &i32]`** (ephemeral!) |
| `List[List[i32]] \|> flatten \|> collect[List]()` / `sum` | **PASS** via `iter_flatten_views` | `List[i32]` / `i32` |
| `List[List[str]] \|> flatten \|> collect[List]()` | **PASS** via `iter_flatten_views` | `List[str]` |
| `List[List[NonCopyRes]] \|> flatten \|> count` | **FAILS TODAY:** cannot copy `NonCopyRes` out of `&List[NonCopyRes]` (even though `count` never copies!) | Compile error |
| `ints/strs \|> filter_map(closure / named fn)` | **PASS** via `iter_filter_map_views` | `List[i32]` / `List[str]` |

### 3. Elimination Scorecard (41 View Twins on `origin/main` — PREDICTED)
- **Strict B (+ Rule 0 + Item 2 + Item 8 `Value[T]`):** eliminates **40 of 41** view twins cleanly — **8** predicate twins (Rule 0, 0 copies), **26** single-element value twins (`Value[T]` + Item 2, zero-copy late scans for `min`/`max`/`dedup`/`unique`), **4** tuple twins (`Value[(A, &B)]` / `Value[(&A, &B)]` — ALSO closing the 2 `zip |> collect` D142 conformance gaps above!), and **2** `group_by_*view_keys` twins (`HashMap[Value[K], List[Value[T]]]`). Only **1** (`iter_flatten_views`, same family as the 2 `*_into` twins) is an `IntoIter`/`Iterable` issue for `&List[T]` (fixing `List[List[NonCopyRes]] |> flatten |> count` too).
- **Agent's B alone:** cannot eliminate the 8 predicate twins without Rule 0 (or 200k-op cost), cannot eliminate the 2 `group_by_*view_keys` twins (because `&K` comes from the user's key closure, not the input iterator!), still needs Item 8's tuple rule for `enumerate`/`zip`, and cannot eliminate `iter_flatten_views`.

---

## Item 10 — Scope & Law 2 Trace of `xs |> top_k(5)`

### 1. Scope
- **§9.6 Step 4 (MEASURED today, `item10_scope.with`):** Intentionally `Iter`-only (`generic_fn_first_param_iter_bound_sym` checks `trait == "Iter"`). Piping `List[i32]` into `trait Source[T]` fails as expected.
- **Strict B's mechanisms (PREDICTED):** **100% trait-general** — exact binding, observing traits (`Ord`/`Eq`/`Key`) on `&T`, Rule 0 (`&&T → &T`), and `Value[T]` + Item 8 small-container materialization apply to **every** generic function, trait (`Source[T]`, `Producer[T]`), and struct, with zero `Iter`-specific compiler magic.
- **Agent's B (`Copied[I]`):** inherently `Iter`-specific (must synthesize a concrete `Copied[I]: Iter[T]` struct; cannot wrap an arbitrary `trait Source[T]`).

### 2. Step-by-Step Law 2 Trace on `xs |> top_k(5)` (`xs: List[str]`)
1. **Step 1 (own method on `List[str]`):** none.
2. **Step 2 (method on `ListIter[str]`):** none (and once `#3747` deletes `std_iter_adapter_fn`, `std` stages also pass through here identically).
3. **Step 3 (direct free fn `top_k(xs, 5)`):** `top_k` has param 0 `I: Iter[T]`; `List[str]` does not implement `Iter`.
4. **Step 4 (§9.6 implicit observing `.iter()`):** resolves `List[str].iter()` (`@[iter_of_self]`) → `ListIter[str]` (observing borrow of `xs`, not move).
5. **Generic unification & checking (`check_generic_call`):**
   - **Strict B:** `I = ListIter[str]`, exact binding **`T = &str`**, `T: Ord` passes (`&str: Ord`, Item 2), return type `List[Value[T]] = List[Value[&str]] = List[str]` (Item 8). Scan loop holds `List[&str]` (valid across `next()` via `@[iter_of_self]`, Item 3), compares with 0 retains, materializes only the 5 winners (5 atomic retains).
   - **Agent's B:** wraps `ListIter[str]` in `Copied[ListIter[str]]`, binds `T = str`, returns `List[str]`, executes atomic retain + release on all `N` elements.
