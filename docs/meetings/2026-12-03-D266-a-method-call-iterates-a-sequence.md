# D266 — Implicit iteration applies to a method call, as it does to `for` and `|>`

**Laws:** 1, 5 (`docs/mission.md`).

**Date:** 2026-12-03. **Status:** ruled by Eric. Extends D142; amends one sentence of D168.

**Ruling (Eric's exact words — normative in §13.5):**

> When a method call names no method of a sequence and names an applicable
> method of the iterator its canonical observing `.iter()` returns — whether an
> inherent method of the concrete iterator type or an extension method in scope
> on the concrete iterator type or on `Iter[T]` (§9.5, §11.4) — the call
> iterates, as `for` and `|>` do. The result is the iterator method's result:
> nothing is implicitly collected. A call that names one of the sequence's own
> methods never falls back to the iterator. Consuming and mutable traversal of
> the underlying sequence remain explicit. All ownership, ephemerality and
> escape rules are those of the spelled iterator call.
>
> `xs.map(f)` is `xs.iter().map(f)`, and `List` still has no eager `map`,
> `filter` or `fold`.

**Why.**
- **Laws 1 and 5.** D142's own reason applies word for word: the call has one meaning, so `.iter()` is a character the program had determined; and `.iter()` observes.
- **§9.6 uniformity.** A pipeline stage resolves as a method of the piped value, so for an iterator's adapters `x |> f(a)` and `x.f(a)` are two spellings of one call. D142 made a sequence the one place they differ. This removes that exception; it does not add a spelling. Two qualifications from §9.6 remain distinct to `|>`: a pipeline stage can also fall through to a free function `f(x, a)` when no method applies, and D21's place-preserving mutators (`mut fn` returning `Unit`) continue carrying the receiver place.
- **D168's purpose stands in full.** One ownership system, no eager intrinsic, no second implementation of traversal. D168 weighed only eager alternatives that return a `List`; this is not one of them. D168's reopening condition is not met and this is not D168 reopening: it is a new ruling that amends one sentence of it (withdrawing "`xs.map(f)` is 'unknown method', and the diagnostic names the pipeline spelling").

**What the others do.**
- **Rust** requires `.iter().map(...)` explicitly on `Vec`/slices because of ownership modes (`iter`, `iter_mut`, `into_iter`), which is the ceremony Law 1 rejects when observing traversal is the single canonical default.
- **Kotlin / Scala / Swift** allow `xs.map(f)` directly on collections, but eagerly allocate a new collection by default (requiring `.asSequence()` / `.view` / `.lazy` for lazy pipelines). With keeps traversal lazy and zero-allocation by default, returning the iterator and requiring an explicit `.collect[List]()` only when materializing a `List`.
- **C# LINQ** resolves `IEnumerable<T>` extension methods directly on collections as lazy iterators (`xs.Select(f)` returns `IEnumerable<U>`, materialized via `.ToList()`).

**Qualifying types and overlap audit.**
- Applies only where `for` / `|>` insert a canonical observing `.iter()` (`[]T`, `Range[T]`/`RangeInclusive[T]` for `T: One + Ord`, `List`, `HashMap`, `HashSet`, `BTreeMap`, `BTreeSet`, `Deque`, `Queue`, `Stack`, `LinkedList`, `SortedList`, `BitSet`, `OrderedMap`, `OrderedSet`, `UnorderedMap`, `UnorderedSet`, `HashIndex`, `Trie`, and any user type declaring an observing `fn iter() -> I: Iter[E]` with no `next()`). Fixed arrays `[T; N]` are tracked separately as a D142 coverage gap (#3738).
- `List.enumerate()` was removed (redundant under D266).
- `BitSet.count()` was kept and aligned to return `i64` (matching `iter_count`), granted in the gate overlap allowlist (`build/seq-overlap-allowances.tsv`) as an `O(n/64)` popcount optimization of the same count.
- `HashIndex`'s private `unsafe fn find` was renamed to `find_slot` so a private helper never shadows `Iter.find` for external callers; the gate overlap check enforces this over both public and private methods of every qualifying sequence type.
- `sema_iter_adapter_name` was removed from Sema, and under #3747 (D267 Phase 2) `std_iter_adapter_fn` is retired in turn: stdlib iterator adapters are ordinary `extend[T] Iter[T]:` methods in scope (§9.5, §11.4), discovered through the same extension lookup any user package uses (D65).

**Reopens if** lazy method-call iteration causes widespread silent misuse that the iterator diagnostics (`index`, `.len()`, struct field storage, function return) fail to catch at compile time, or if a sequence type needs a distinct own-method meaning for an iterator adapter name that breaks existing code.

**Amended (2026-12-06, D273 — Stage C):** Reworded from canonical observing `.iter()` lookup to observing `impl IntoIter for &Self` (`(&seq).into_iter()`, §13.2a, §13.5). All 17 standard collections implement `IntoIter` on `&Coll`, and user collections implement `IntoIter` on `&MyColl` without requiring `.iter()`. Temporaries receive no different meaning from named bindings (never implicitly consuming). See `2026-12-06-D273-into-iter-and-observing-iteration.md`.
