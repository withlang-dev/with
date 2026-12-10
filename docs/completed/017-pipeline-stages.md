# Pipeline Stages as First-Class Sequence Functions

*Companion to `docs/proposals/017-concise-oneliners.md` — Rev 3 (accepted; D267 Parts A, B, and C implemented in PR #3748; Phase 2 tracked in #3747).*

## Standing Principle

> There should be nothing the standard library can express that an ordinary
> library author cannot express with the same language mechanisms. Where the
> compiler recognizes a list of library functions, treat it as a sign of a
> missing general feature and report it.

## Motivation

In `017-concise-oneliners.md`, multi-step whole-input rows were written as
method chains (`lines.counts().sorted().reversed()`). A dot-chain reads as
*"this concrete object happens to have a method called `counts`, whose return
type happens to have `sorted`, whose return type happens to have `reversed`."*
It is brittle when an intermediate type changes and nudges programmers toward
JS-style method chaining.

With already has the better idiom: the pipeline operator `|>`.

```with
with -e 'lines |> counts |> sorted |> reversed'
```

A pipeline says *"a sequence flows through these stages."* It maps one-to-one
onto the shell pipeline it replaces (`sort | uniq -c | sort -rn`), and — once
free-function stages work on sequences without friction — any user can write
their own stage (`fn top(...)`) and drop it into a pipeline
(`lines |> counts |> top(10)`) without extending any type.

---

## 1. What already works today (verified against `main`)

Every row below was executed directly against current `main` (post-D266 and
post-`#3746` / `#3738`):

| Expression | Result today | Notes |
|---|---|---|
| `xs |> sorted` | `[1, 2, 3]` | Bare stage (no `()`) **already works** (§9.6, `#2024`). |
| `xs |> count` | `3` | Bare iterator terminal works on any sequence (D142). |
| `let a: [i32; 3] = [1, 2, 3]; a \|> map(it * 10) \|> sum` | `60` | Fixed arrays `[T; N]` iterate under `|>`, method calls, `zip`/`chain`, and `.iter()` as of PR `#3746` (`Fixes #3738`). |
| `[3, 1, 2] |> sort |> reverse` | `[3, 2, 1]` | Bare `mut fn` stages chain via D21 place-threading. |
| `xs |> sorted |> reverse` | `[3, 2, 1]` | `sorted` returns a fresh `List`; D21 reverses it in place. |
| `let ys = xs |> sort` (named `List`) | `ys == [1, 2, 3]` **and `xs == [1, 2, 3]`** | D21 mutates the named `xs` in place (an owned `let` allows `mut fn` under D172), then copies into `ys`. |
| `xs.iter() |> sort` | `error: undefined variable` | Iterators have `sorted` / `sorted_by`, not `sort`. |
| `xs |> map(it * 2) |> collect[List]` | **ICE** (`BUG: index expression has no Sema element type`) | Bug B1: bare bracketed `collect[List]` without `()`. |
| `let dbl = (x: i32) => x * 2; 21 |> dbl` | Types as `fn(i32) -> i32`, not `i32` | Bug B2: bare local closure variable is not invoked. |
| `fn my_count[T, I: Iter[T]](s: I) -> i64: s.count()` then `xs |> my_count` | `error: type 'List[isize]' does not implement trait 'Iter'` | Part A: D142 does not yet fire for user free functions taking `I: Iter[T]`. |

Two facts from `lib/std/` are worth stating explicitly:

1. **Bare stages (`x |> f` without `()`) need no new language ruling.** The
   parser and `check_pipeline` already treat a bare identifier in stage position
   as a call with the piped value as first argument (filling any remaining
   default parameters). Only Bugs B1 and B2 need fixing.
2. **Standard-library iterator stages are already generic free functions, not
   methods of `Stream`.** In `lib/std/algorithms.with` and `lib/std/traits.with`,
   `iter_sorted`, `iter_sorted_by`, `iter_map`, `iter_filter`, etc. are generic
   functions over `I: Iter[T]`. Sema's `std_iter_adapter_fn` recognizes
   `iter_<name>` in four stdlib files and exposes them at step 2 of pipeline
   resolution and on `.` calls. Under the standing principle above, that
   compiler-recognized list is a sign of missing general machinery, tracked to
   deletion in Phase 2 below.

---

## 2. What this proposal specifies

### Part A (Language ruling): User-defined sequence stages in `|>`

Today, `|>` resolves a stage in three steps (§9.6, D142, D266):

1. A method of the piped value's own type (including D21 place-preserving `mut fn`).
2. A method of the iterator returned by the value's canonical observing `.iter()`
   (which currently includes `std`'s `iter_*` adapters via `std_iter_adapter_fn`),
   inserting `.iter()` implicitly.
3. An ordinary free function taking the piped value directly as its first
   argument.

#### Phase 1 (this ruling): Enable user-defined sequence stages (Step 4)

Normative words proposed for §9.6 (exact wording for blessing):

> When ordinary pipeline resolution cannot apply a free function because the
> piped value does not satisfy its first parameter's iterator constraint,
> resolution is attempted with the value's canonical observing iterator. The
> resulting call must satisfy all ordinary type, ownership and applicability
> requirements. Ambiguity is an error.

Guardrails on Step 4:
- **Applies only in `|>`**, never in ordinary call syntax `f(xs, a)`.
- **Tried only when the failure is specifically that the piped value does not
  satisfy the free function's first-parameter `Iter` constraint.** It must
  never become a general retry of a failed call with a different receiver.
- **No accidental coercion:** a free function that already accepts the sequence
  directly (`fn f(xs: &List[i32])` or `fn f[T](xs: T)`) resolves at step 3 and
  never triggers step 4.
- **Ownership, ephemerality, escape, and single-evaluation rules** are exactly
  those of the spelled `xs.iter() |> f(...)` call, reusing Sema's single
  `resolve_implicit_iter_for_mode` / `pipeline_implicit_iter` machinery with
  nothing new in MIR or codegen.

**What Phase 1 does *not* yet retire (no false claim of parity):**
Phase 1 enables user-defined sequence stages; it does **not** retire
`std_iter_adapter_fn`. Until Phase 2 lands, `std`'s stages still resolve at
step 2 while a user's equivalent free function resolves at step 4. The plain
consequence is that ordinary authors cannot yet declare Step 2 iterator stages
callable with both `.` and `|>`.

#### Phase 2 (approved objective, amended in #3747): Delete `std_iter_adapter_fn` via `extend[T] Iter[T]:`

Give ordinary library authors the exact same mechanism `std` uses — constrained
trait extensions (`extend[T] Iter[T]:`, §9.5 / §11.4) — and delete
`std_iter_adapter_fn` from Sema.
- **Scope:** Move stdlib's iterator stages into ordinary `extend[T] Iter[T]:`
  blocks resolved at §9.6 Step 2 for both `.` and `|>` (with §18.2 scope-tier
  precedence so a user's local or explicitly imported `extend[T] Iter[T]:`
  method outranks prelude). A free function still loses to an applicable method
  (Step 1 or Step 2), just as it does at Step 1; a user who wants Step 2
  precedence and dot-call syntax declares the stage in `extend[T] Iter[T]:`.
- **Acceptance condition:** Tests proving that every existing pipeline and
  method call resolves to the exact same target before and after
  `std_iter_adapter_fn` is deleted.

---

### Part B (Two compiler bugs in bare `|>` stages — fix directly, no ruling)

1. **Bare bracketed `collect[C]` without `()`:**
   `xs |> map(it * 2) |> collect[List]` crashes in MIR (`MirLower.with:6267`)
   because `check_pipeline`'s `NK_INDEX` arm drops `syms.collect` (`ret4 = 0`)
   instead of sharing the `collect_bracket_target_sym` path used by `NK_CALL`
   (`collect[List]()`).
   - Fix: share one helper so `|> collect[List]` and `|> collect[List]()` have
     identical behavior.

2. **Bare local closure / function-typed variable in stage position:**
   `let dbl = (x: i32) => x * 2; 21 |> dbl` evaluates to `fn(i32) -> i32`
   instead of invoking `dbl(21)` (`i32`), because `check_pipeline` only fills
   top-level `fn_value_ident_sigs` entries.
   - Fix: route bare callable stages through **ordinary callable resolution and
     argument checking** (the same call-checking path used by `callee(lhs)`),
     never a second pipeline-specific call path.

---

### Part C (Approved stdlib naming rule & stage requirements)

#### Complete stdlib audit: every in-place collection method vs every iterator stage

Auditing every `pub mut fn` across `lib/std/collections.with`,
`lib/std/collections/*.with`, `lib/std/algorithms.with`, and `lib/std/random.with`
against every `pub fn iter_*` across `lib/std/traits.with`,
`lib/std/collections.with`, `lib/std/algorithms.with`, and `lib/std/string.with`:

**Shared roots (only four in the entire stdlib — all reordering operations):**

| In-place (`mut fn`, returns `()`) | Sequence stage (`Iter`, returns new sequence) | Where the in-place method lives |
|---|---|---|
| `sort` | `sorted` (exists) | `List.sort` (`std.algorithms`), `LinkedList.sort` |
| `sort_by` | `sorted_by` (exists) | `List.sort_by` (`std.algorithms`) |
| `reverse` | `reversed` (to add) | `List.reverse` (`std.algorithms`), `LinkedList.reverse` |
| `shuffle` | `shuffled` (to add) | `List.shuffle` (`lib/std/random.with`) |

**No shared root in either direction:**
- **In-place only (plain verbs):** `push`, `push_back`, `push_front`, `pop`,
  `pop_back`, `pop_front`, `insert`, `remove`, `clear`, `replace`, `set`,
  `flip`, `set_all`, `resize`, `update`, `increment`, `decrement`, `drain`,
  `split_at_mut`, `next`, `peek`.
- **Sequence stage only (plain verbs / nouns):** `map`, `filter`, `filter_map`,
  `flat_map`, `flatten`, `take`, `skip`, `take_while`, `skip_while`, `step_by`,
  `zip`, `zip_with`, `chain`, `enumerate`, `fold`, `reduce`, `scan`, `count`,
  `sum`, `product`, `min`, `max`, `min_by`, `max_by`, `any`, `all`, `none`,
  `find`, `position`, `for_each`, `collect`, `partition`, `unzip`, `chunks`,
  `windows`, `dedup`, `unique`, `intersperse`, `peekable`, `group_by`.
- **Watchpoint (`dedup`):** `dedup` is the only verb-form sequence stage that
  could plausibly gain an in-place twin later; `:seq-overlap-check` in the gate
  blocks any ungranted collision mechanically.

#### Approved library naming rule

> 1. **When an operation exists both in-place on a collection and as a sequence
>    stage, the imperative verb mutates in place (`sort`, `sort_by`, `reverse`,
>    `shuffle`) and the participle produces a new sequence (`sorted`,
>    `sorted_by`, `reversed`, `shuffled`).**
> 2. **When an operation exists only one way, it takes the plain verb (`map`,
>    `filter`, `take`, `dedup`, `push`, `insert`, `remove`).**
> 3. **A stage that does not mutate consumes only an owned iterator (never
>    implicitly consuming a collection, even a temporary — D273 Stage C). The
>    promise is that it never changes a collection it only observes; when its
>    observing result produces an owned `List[T]` (`T: Copy`), the compiler may
>    reuse a dying uniquely owned temporary's buffer in place as a
>    semantics-preserving MIR optimization.**
> 4. **`:seq-overlap-check` enforces the safety half mechanically:** no
>    collection method and iterator stage may share a name unless they agree.

#### Randomness and test repeatability for `shuffled`

In `lib/std/random.with`, `impl[T] List[T]` already defines `pub mut fn shuffle()`
(placed in `std.random` rather than `std.algorithms` so sorting stays free of
the RNG and its `Atomic[i64]` sync state). It draws from `std.random`'s
process-global `Atomic[i64]` xorshift64 PRNG, which auto-seeds on first draw
from the runtime's cryptographic random source (`with_fill_random`, falling back
to `with_clock_nanos`).

`shuffled` follows the exact same contract:
- **Where it lives and gets randomness:** Defined in `lib/std/random.with`
  (keeping `std.algorithms` free of RNG/sync state); collects the sequence into
  a `List` (with MIR reusing a uniquely owned temporary `Copy`-element buffer
  when dead) and runs Fisher–Yates drawing from `std.random`'s PRNG
  (`std.random.range`), identical to `List.shuffle()`.
- **How tests make it repeatable:** Call `std.random.seed(value)` before the
  pipeline (the same mechanism `List.shuffle()` already documents and uses in
  `lib/std/random.with:36, 126`), asserting both exact permutation determinism
  for a fixed seed and the permutation invariant (same multiset of elements) on
  unseeded draws.

#### Requirement: zero-extra-copy temporary buffer reuse in `sorted` and `reversed`

This is a **requirement with a test**, not a remark:
- When `sorted`, `sorted_by`, `sorted_with`, `reversed`, or `shuffled` observes
  a uniquely owned temporary `List[T]` whose element type is `Copy` (e.g. from
  an upstream stage like `lines |> counts |> sorted |> reversed` or
  `make_list() |> sorted`), MIR reuses that dying buffer in place rather than
  allocating a second element buffer. Non-`Copy` temporary lists are never
  implicitly consumed (D273 Stage C, D174); callers spell `.into_iter()` or
  use in-place `sort_by`/`reverse`/`shuffle`.
- When it receives a borrowed / observed collection (`let xs = [3, 1, 2]; let ys = xs |> sorted`), `xs` is never modified.
- **Required test:** A behavior/debug-allocator test verifying (a) `xs` is
  unchanged when observed, and (b) chaining `make_list() |> sorted |> reversed`
  (or `counts |> sorted |> reversed`) performs zero extra element-buffer
  allocation on the uniquely owned temporary (verified via buffer pointer
  identity or debug-allocator allocation count).

---

## 3. Required tests (all shown failing before their fixes)

1. **Bare `collect[List]` without `()` (Part B1):**
   `xs |> map(it * 2) |> collect[List]` equals `xs |> map(it * 2) |> collect[List]()`.
2. **Bare local closure / fn-value stage (Part B2):**
   `let dbl = (x: i32) => x * 2; 21 |> dbl == 42`, plus capturing closure,
   type error on incompatible argument (using ordinary callable diagnostics),
   and non-callable local variable refused cleanly.
3. **User-defined `Iter`-bounded pipeline stage (Part A):**
   Piping a `List`, `HashSet`, slice `[]T`, fixed array `[T; N]`, range `0..n`,
   and a concrete `Iter` into a user-defined `fn stage[T, I: Iter[T]](xs: I, ...)`;
   side-effect receiver evaluated once; escaping an iterator returned by a user
   stage rejected identically to spelled `xs.iter() |> stage(...)`; ambiguity
   error when applicable.
4. **Library privilege characterization (item 8):**
   A user-defined stage and the equivalent library stage have the same
   applicability, inference, ownership, and execution behavior — except for the
   Phase 1 step-2 vs step-4 resolution difference (a user's own `count` or
   `sorted` for a `List` still loses to the library's until Phase 2), which the
   test explicitly names and asserts.
5. **No accidental coercion (item 9):**
   A free function that accepts the sequence directly (`fn takes_list(xs: &List[i32]) -> i64`)
   keeps receiving the `List` directly; implicit iteration never changes a call
   that was already valid.
6. **Non-iterator failure does not retry (item 2):**
   A free function whose first parameter fails for a non-`Iter` reason (e.g.
   `fn needs_i32(x: i32)` piped a `List[i32]`) reports the ordinary type error
   and never retries with `.iter()`.
7. **`reversed` and `shuffled` (Part C):**
   - `xs |> reversed` and `lines |> sorted |> reversed` leave observed `xs`
     unchanged.
   - `std.random.seed(42)` makes `xs |> shuffled` deterministic and repeatable;
     unseeded `xs |> shuffled` preserves the multiset of elements.
   - Temporary-buffer reuse test proving `sorted` and `reversed` reuse a
     uniquely owned temporary buffer without copying.

---

## 4. Two deliberately separated follow-up briefs (neither blocks v0.17)

### Follow-up 1 (Resolved — D272 + D179 Amendment 2): D139 and the `_views` twins

Resolved by D272 (`Materialized[T]` and componentwise D139 carrier conversion,
PR #3800/#3801, which deleted all 32 `_views` twins) and D179 Amendment 2
(extending unannotated `let`/`var` detachment through `Option`, `Result`, and
fixed-arity tuples for plain-bits and `str` leaves, §3.8).

### Follow-up 2 (Closed — Option 1, D21 stands as written): D21 named-binding mutation in `|>`

Ruled Option 1 by Eric (see D21 Note, 2026-12-03,
`docs/meetings/2026-07-22-D21-unit-returning-mutator-pipelines-thread-the-receiver-place.md`):
D21 stays as written, closed. Under D267's naming rule, imperative verbs
(`sort`, `reverse`, `shuffle`) mutate the receiver place in place while
participles (`sorted`, `reversed`, `shuffled`) return a fresh collection
without mutating an observed source.

---

## 5. Mission fit

Evaluated against `docs/mission.md`:

- **Law 1 — The compiler never asks for what it already knows.**
  *Test: does this make the programmer state something the compiler can establish,
  or something with no consequence?*
  - Bare `|>` stages omit empty `()` that carry no information (Bugs B1/B2
    remove the last holdouts).
  - Step 4 removes `.iter()` before a user-written `Iter`-constrained pipeline
    stage when the sequence has one canonical observing `.iter()`.

- **Law 3 — One owner per fact.**
  *Test: if deleting this downstream code could change which programs are
  accepted, the boundary is wrong.*
  - Step 4 reuses Sema's single `resolve_implicit_iter_for_mode` /
    `pipeline_implicit_iter` path with zero MIR/codegen additions; Part B2 uses
    ordinary callable checking; Phase 2 deletes Sema's special
    `std_iter_adapter_fn` lookup.

- **Law 5 — Observing is not owning; transport is not duplication.**
  *Test: does this operation create an owner the type system does not know about?*
  - No. Step 4 inserts only the canonical observing `.iter()`, with identical
    ownership, ephemerality, and escape rules to `xs.iter() |> f(...)`. Part C's
    naming rule keeps non-mutating stages free of side effects on observed
    collections while allowing explicit consumption of owned iterators and
    semantics-preserving MIR reuse of uniquely owned temporary `Copy`-element
    storage.

- **Law 9 — Delete the old route once the better one exists.**
  *Test: is this route still the unique way to say something, or a habit?*
  - Refuses duplicate `sort`/`sorted` names on iterators, formalizes the
    imperative/participle boundary, and commits Phase 2 to deleting
    `std_iter_adapter_fn`.

- **Law 10 — The mission is tested, not described.**
  *Test: what program would fail if this rule were quietly lost? If there is
  none, write it before the rule lands.*
  - Every rule in §2 has an explicit required test in §3 (including temporary
    buffer reuse, library-privilege characterization, and no-accidental-coercion).

- **Law 13 — Meaning belongs to the compiler; presentation belongs to the formatter.**
  *Test: does this change what the program means, or only how it looks? If only
  how it looks, the compiler has no opinion and `with fmt` owns it.*
  - Both `xs.map(f)` (D266) and `xs |> map(f)` remain valid; the compiler stays
    neutral on style while docs and one-liners teach `|>` as the idiomatic habit.
