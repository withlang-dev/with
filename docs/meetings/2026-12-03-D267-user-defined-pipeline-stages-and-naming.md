# D267 — User-defined iterator pipeline stages (§9.6 Step 4) and sequence-stage naming

**Date:** 2026-12-03
**Status:** Ruled by Eric (extends D142; Phase 2 tracked in #3747)
**Laws:** 1, 3, 5, 9, 10, 13 (`docs/mission.md`)

## Standing Principle

> There should be nothing the standard library can express that an ordinary
> library author cannot express with the same language mechanisms. Where the
> compiler recognizes a list of library functions, treat it as a sign of a
> missing general feature and report it.

## Decision

### 1. §9.6 Step 4 — User-defined `Iter`-constrained pipeline stages (normative words, Eric's)

> When ordinary pipeline resolution cannot apply a free function because the
> piped value does not satisfy its first parameter's iterator constraint,
> resolution is attempted with the value's canonical observing iterator. The
> resulting call must satisfy all ordinary type, ownership and applicability
> requirements. Ambiguity is an error.

Guardrails:
- Applies only in `|>`, never in ordinary call syntax `f(xs, a)`.
- Attempted only when the piped value fails the free function's first-parameter
  iterator constraint; never a general retry of a failed call with a different
  receiver.
- A free function that already accepts the sequence directly keeps receiving
  the sequence (no accidental coercion).
- Phase 2 (#3747, amended): an ordinary library author gets the exact same
  mechanism `std` uses — a constrained trait extension (`extend[T] Iter[T]:`,
  §9.5 / §11.4) — resolved at §9.6 Step 2 for both `.` and `|>` (with §18.2
  scope-tier precedence so a local or explicitly imported extension outranks
  prelude). A free function still loses to a method, as it does at Step 1.

### 2. Library naming rule for collection mutators vs sequence stages

1. When an operation exists both in-place on a collection and as a sequence
   stage, the imperative verb mutates in place (`sort`, `sort_by`, `reverse`,
   `shuffle`) and the participle produces a new sequence (`sorted`,
   `sorted_by`, `reversed`, `shuffled`).
2. When an operation exists only one way, it takes the plain verb (`map`,
   `filter`, `take`, `dedup`, `push`, `insert`, `remove`).
3. A stage that does not mutate consumes only an owned iterator (never
   implicitly consuming a collection, even a temporary — D273 Stage C). The
   promise is that it never changes a collection it only observes; when its
   observing result produces an owned `List[T]` (`T: Copy` via `Materialized`),
   the compiler may reuse a dying uniquely owned temporary's buffer in place as
   a semantics-preserving MIR optimization without changing type checking.
4. `:seq-overlap-check` enforces the safety half mechanically.
5. For `Copy`-element lists (where observing iteration yields an owned
   `List[T]` via `Materialized`), `sorted`, `sorted_by`, `sorted_with`,
   `reversed`, and `shuffled` reuse a uniquely owned temporary `List` buffer in
   place via MIR optimization without allocating an extra element buffer.

## Why

- **Laws 1 and 5:** When a sequence has one canonical observing `.iter()` and a
  pipeline stage requires `Iter`, writing `.iter()` states a step the program
  has already determined; observing iteration creates no second owner.
- **Laws 3 and 9:** Step 4 reuses Sema's single `resolve_implicit_iter_for_mode`
  / `pipeline_implicit_iter` path with nothing new in MIR or codegen, and
  Phase 2 (#3747) deletes Sema's special `std_iter_adapter_fn` lookup.
- **No silent-mutation cliff:** Giving streams `sort`/`reverse` would collide
  with `List.sort`/`List.reverse` (mutating in place under D21) and break
  D266's overlap invariant. Keeping imperative verbs for in-place mutators and
  participles for pure sequence stages avoids both hazards.

## What other languages do

- **F# / OCaml / Elm:** Bare `x |> f` pipelines over ordinary generic sequence
  functions (`Seq.*`) that any user can author.
- **Elixir:** First-argument `|>` pipelines over the `Enumerable` protocol.
- **Swift:** Imperative `sort()` / `reverse()` mutate in place; participle
  `sorted()` / `reversed()` return new sequences; single-mode ops (`map`,
  `filter`) keep plain verbs.
- **Rust:** `.iter()` + dot-chains; custom stages require private extension
  traits.

## Follow-ups (separate briefs, not blocking)

- **#3747 (Phase 2, amended):** Delete `std_iter_adapter_fn` and move stdlib
  iterator stages into ordinary `extend[T] Iter[T]:` blocks (§9.5, §11.4) so
  `std` and ordinary library authors share the exact same Step 2 mechanism for
  both `.` and `|>`, with tests proving identical resolution before and after.
- **D139 and `_views` twins (high priority):** Unify value-type `Iter[&T]` vs
  `Iter[T]` for user generic stages without conflating `T` and `&T` for
  resources (D111).
- **D21 named-binding mutation:** Quote D21's own text and reasons before
  deciding whether `let ys = xs |> sort` should mutate a named binding.

## What would reopen this

- If Phase 2 (#3747) shows that constrained trait extensions (`extend[T]
  Iter[T]:`) cannot preserve existing `.` and `|>` call resolution cleanly.
- If a concrete ambiguity case in free-function resolution requires refining
  Step 4's precedence or diagnostic rules.

## Amendment (2026-12-06, D273 — Stage C / C.1)

**Amends §1 Guardrail 1 ("Applies only in `|>`, never in ordinary call syntax `f(xs, a)`") and §9.6 Step 4:** Under Stage C (D273, §13.5, §9.6), observing iteration via `(&arg).into_iter()` is no longer restricted to the piped value of `|>` or to Sema's hardcoded list (`zip`, `chain`, `zip_with`). It now applies uniformly to **any `Iter`-constrained generic parameter position of any call** — free functions (`merge(xs, ys)`), inherent/trait methods, constrained trait extensions (`extend[T] Iter[T]: move fn interleave[R: Iter[T]](other: R)`), and pipelines (`xs |> stage(ys)`) — whenever direct call applicability fails and the argument's shared view `&Arg` implements `IntoIter`. Parameters without an `Iter` bound (including `IntoIter`-bounded parameters such as `await_all` or `drain`) are unaffected, and consuming `impl IntoIter for Self` is never selected implicitly. See `2026-12-06-D273-into-iter-and-observing-iteration.md`.
