# 13. Iteration and Collection Operations

### 13.1 Iterators Over Borrowed Data Are Ephemeral

Iterators holding references to collections are ephemeral. They can be
used in pipelines within scope but not stored, returned, or captured by
escaping closures.

**What this means in practice:** You cannot return an *opaque* lazy
iterator that borrows from its inputs (e.g., `-> dyn Iter[StrView]`
or `-> dyn Iter[StrView]`). However, you CAN return a *concrete
ephemeral struct* that implements `Iter`:

```
// IMPOSSIBLE: opaque return type hides the ephemerality
fn find_matches(text: &str, pat: &str) -> dyn Iter[&str]

// POSSIBLE: concrete ephemeral struct — caller inherits restriction
type MatchIter ephemeral { text: &str, pat: &str, pos: isize }
impl Iter[&str] for MatchIter: ...

fn find_matches(text: &str, pat: &str) -> MatchIter:
    MatchIter { text, pat, pos: 0 }
// Caller's binding is ephemeral — cannot store, must use in this scope
```

The concrete ephemeral struct approach works because the caller can
see the type is ephemeral and inherits the restriction (Rule 8,
§22.1). The opaque approach fails because trait objects erase the
ephemerality, preventing the caller from knowing the restriction.

**Additional workarounds (when concrete ephemeral structs are too verbose):**

```
// 1. Collect into owned container (small allocation cost)
fn find_matches(text: &str, pat: &str) -> List[str]:
    text.split(pat) |> collect[List]()

// 2. Generator (lazy, zero-copy, no allocation; the caller's `for`
//    body sees each view while the generator runs, §13.4)
gen fn find_matches(text: &str, pat: &str) -> &str:
    for segment in text.split(pat):
        yield segment

// 3. Process inline (no function boundary)
let results = text.split(pat)
    |> filter(s => s.len() > 0)
    |> collect[List]()
```

This trade-off is fundamental to With's design. Rust allows returning
borrowing iterators at the cost of lifetime annotations on every struct
and function in the chain. With eliminates those annotations at the
cost of occasional allocation or ownership transfer at function
boundaries. For most code, the ergonomic difference is small. For
zero-copy parsing pipelines, it is real.

### 13.2 The Iterator Trait

```
trait Iter[T]:
    fn next(mut self: Self) -> Option[T]
```

**One-implementation rule:** A type may implement `Iter[T]` for
**at most one `T`**. This ensures that `for x in expr:` always has
unambiguous type inference — the compiler knows exactly what type
`x` is without annotation:

```
// OK: List[i32]'s iterator yields &i32
for x in my_list:
    print(x)           // x: &i32, unambiguous

// ERROR: conflicting Iter implementations
impl Iter[u8] for MyBuffer: ...
impl Iter[str] for MyBuffer: ...      // REJECTED: MyBuffer already implements Iter[u8]
```

A type that genuinely needs to yield different element types should provide
named methods returning different iterator types (e.g., `.bytes() -> ByteIter`,
`.lines() -> LineIter`).

### 13.2a The `IntoIter` Trait

```
pub trait IntoIter[T]:
    type Iter: Iter[T]
    move fn into_iter() -> Self.Iter

impl[T, I: Iter[T]] IntoIter[T] for I:
    type Iter = I
    move fn into_iter() -> I: self
```

**One-implementation rule:** Analogous to `Iter[T]` (§13.2), a given exact
`Self` type may implement `IntoIter[T]` for **at most one `T`** (and
therefore at most one `Self.Iter`). Consequently, a constraint
`C: IntoIter[U]` uniquely determines both `U` and `C.Iter` without
annotation.

Because a collection `Coll[T]` and its shared view `&Coll[T]` are **distinct
`Self` types** (§11.4), a collection cleanly provides both consuming and
observing iteration through one trait:

- `impl[T] IntoIter[T] for Coll[T]` (`type Iter = CollIntoIter[T]`) consumes
  the collection and yields owned `T` elements.
- `impl[T] IntoIter[&T] for &Coll[T]` (`type Iter = CollIter[T]`) observes
  the collection through a shared view and yields `&T` views (ephemeral,
  originating in the viewed collection).

Every `Iter[T]` automatically satisfies `IntoIter[T]` via the blanket
implementation above.

**`.iter()` is an optional convenience convention:** Implementing `IntoIter`
for `&MyColl` alone enables `for`, `|>`, sequence method calls (D266),
`Iter`-constrained arguments (§13.5), `flatten`, `flat_map`, and explicit
`(&coll).into_iter()`. Standard-library collections also provide the 1-line
inherent convenience method `pub fn iter() -> CollIter[T]: self.into_iter()`;
user collections may follow the same convention when they want `.iter()` as a
shorthand, without compiler magic.

**Built-in sequences and exclusions:**

- Built-in sequences — slices `[]T`, fixed arrays `[T; N]`, and steppable
  ranges `Range[T]` / `RangeInclusive[T]` for `T: One + Ord` — participate in
  the same observing iteration protocol (yielding `&T` for slices and fixed
  arrays, and `T` for ranges). User-defined collections need zero compiler
  registration: implementing `IntoIter` for `&MyColl` enables all observing
  iteration forms.
- **Exclusions:** `str` and `String` do not implement `IntoIter` (code points
  vs bytes vs lines must be spelled: `.chars()`, `.bytes()`, `.lines()`).
  Mutable traversal (`iter_place()`), push generators (`Gen[T]`, §13.4),
  `Option[T]`/`Result[T, E]` carriers (§13.6a), and channel receivers
  (`Receiver[T]`, §14) remain outside `IntoIter`.

### 13.2b `FromIter[T]` and `collect`

```
pub trait FromIter[T]:
    fn from_gen[G: Gen[T]](g: G) -> Self
    fn from_iter[I: Iter[T]](iter: I) -> Self:
        let wrapped: __IterAsGen[T, I] = __IterAsGen { inner: iter }
        Self.from_gen(wrapped)
```

`FromIter[T]` is the single, user-extensible, push-first protocol for building
a collection or target type from either a push generator (`Gen[T]`, §13.4) or
a pull iterator (`Iter[T]`, §13.2) of `T` elements (D274). Any library or
application type may implement `FromIter[T]` without compiler registration by
supplying `from_gen` alone, and immediately participates in `collect` (§13.3,
§13.4), direct `Target.from_gen(...)`, and direct `Target.from_iter(...)` calls
with zero fiber allocation. The pull-to-push bridge `__IterAsGen[T, I]` is
package-private to `std.traits`; with closure CoW uniqueness propagation and
inlining at `-O1`, `from_iter`'s default forwarding matches a hand-written
`next()` loop, so none of the six standard library implementations override
`from_iter`.

**Multiple implementations permitted:** Unlike `Iter[T]` (§13.2) and
`IntoIter[T]` (§13.2a), a type may implement `FromIter[T]` for more than one
element type `T` (subject to ordinary coherence, §11.4), provided any
bare-constructor completion at a call site still resolves uniquely (§11.2b).

**Direct `from_iter` and `from_gen` preserve exact element types:** Calling
`Target.from_iter(iter)` or `Target.from_gen(g)` directly does **not**
materialize views in Phase 1 — it passes the sequence's exact element type `T`
unchanged. When a concrete target fixes an owned element type
(`List[i32].from_iter(xs)`), §13.5 element adaptation adapts `Iter[&i32]` to
`Iter[i32]` in Phase 2 while still observing `xs`:

```
let xs: List[i32] = [1, 2, 3]
let views = List.from_iter(xs)              // Phase 1: observes xs -> List[&i32]; xs stays usable
let owned = List[i32].from_iter(xs)         // Phase 2: observes xs & adapts -> List[i32]; xs stays usable
let moved = List.from_iter(xs.into_iter())  // consumes xs -> List[i32]
// returning `views` from the function is rejected: ephemeral value borrowing `xs` (§22.1)
```

**`collect` is a symmetric 1-line prelude trait extension on both `Iter[T]` and `Gen[T]`:**

```
extend[T] Iter[T]:
    pub move fn collect[C: FromIter[Materialized[T]]]() -> C:
        C.from_iter(self)

extend[T] Gen[T]:
    pub move fn collect[C: FromIter[Materialized[T]]]() -> C:
        C.from_gen(self)
```

Element materialization (`&Copy -> Copy`, preserving `&Resource` views) flows
through §13.5's general iterator/generator element adaptation — requiring no
`MaterializingIter` or `MaterializingGen` wrapper, no compiler magic, and no
hardcoded list of target collections. Both `Iter[T]` and `Gen[T]` obey
identical rules (dot calls and `|>` pipelines, with no `std.generators` import
required):

- **Bare generic constructor (`collect[List]()`, `collect[HashSet]()`,
  `collect[HashMap]()`, `collect[Ring]()`):** Completed by the general
  bare-constructor completion rule (§11.2b) from `C: FromIter[Materialized[T]]`,
  with all `impl` bounds (`Key`, `Ord`, etc.) checked eagerly at the call site.
- **Concrete target (`collect[List[i32]]()`, `collect[HashMap[str, i64]]()`,
  `collect[str]()`, `collect[String]()`, `collect[Ring[i32]]()`):** Checked in
  full against `C: FromIter[Materialized[T]]` — including all concrete type
  arguments of `C` — eagerly at the call site.
- **Bare `collect()` (demand-driven, no silent default — D274):** When no
  explicit type argument is written (`seq.collect()`, `seq |> collect()`,
  `seq |> collect`), `C` is inferred solely from an independently established
  expected type on the call's result (`let s: HashSet[str] = xs |> collect()`,
  `let xs: List[i64] = fibonacci() |> take(10) |> collect()`). When no expected
  type determines `C`, bare `collect()` is a compile error on **both**
  iterators and generators — it never silently defaults to `List`. Because
  `collect()` is explicitly spelled, this is consistent with D44 (§13.3): a
  typed binding alone still never collects (`let ks: List[K] = m.keys()`
  remains a type error).
- **Push-generator guarantees preserved:** Collecting a `Gen[T]` runs directly
  through `each` (never `pull()`), allocates no fiber stack, works in
  `no_runtime` builds, propagates may-suspend effects for generators whose body
  `.await`s (§14.3), materializes `Copy` views of a generator's own locals
  (e.g., `labels(3) |> collect[List]()` produces owned `List[str]`), and
  preserves full view-origin escape checking for non-`Copy` resource views.

**Standard library `FromIter` implementations (all push-first via `from_gen` only):**

| Target type | Implementation | Bounds / notes |
|-------------|----------------|----------------|
| `List[T]` | `impl[T] FromIter[T] for List[T]` | Preserves element order |
| `HashSet[T]` | `impl[T: Key] FromIter[T] for HashSet[T]` | Insertion order; duplicate elements keep first position |
| `BTreeSet[T]` | `impl[T: Ord] FromIter[T] for BTreeSet[T]` | Ascending `Ord` order |
| `HashMap[K, V]` | `impl[K: Key, V] FromIter[(K, V)] for HashMap[K, V]` | Insertion order; later duplicate keys overwrite value in place |
| `BTreeMap[K, V]` | `impl[K: Ord, V] FromIter[(K, V)] for BTreeMap[K, V]` | Ascending `Ord` key order; later duplicate keys overwrite value |
| `str` (`String`) | `impl FromIter[str] for str` | Joins valid UTF-8 strings in order (`String` is an alias for `str`, §15.1); `str` does **not** implement `FromIter[u8]` or `FromIter[u32]` |

**Collecting into `str` and byte buffers:** `str` guarantees valid RFC 3629
UTF-8 (§15.1), so it implements `FromIter[str]` only. Collecting raw `u8`
bytes or `u32` code points directly into `str` or `String` is a compile-time
error: collect raw bytes into `List[u8]` (`collect[List]()`) and decode
explicitly with `str.from_utf8(bytes)` (`Result[str, Utf8Error]`),
`str.from_utf8_view(bytes)` (`Result[&str, Utf8Error]`), or
`str.from_utf8_lossy(bytes)` (`str`), or build via `StringBuilder.push_char`.

**User collections:** Any user type implements `from_gen` once and gets
`collect[MyColl]()`, `collect[MyColl[T]]()`, demand-typed `collect()`,
`MyColl.from_iter(...)`, and `MyColl.from_gen(...)` automatically for both
iterators and push generators:

```
type Ring[T] { items: List[T] }

impl[T] FromIter[T] for Ring[T]:
    fn from_gen[G: Gen[T]](g: G) -> Ring[T]:
        var out: List[T] = []
        for x in g:
            out.push(x)
        Ring { items: out }

let r1 = [1, 2, 3] |> map(it * 2) |> collect[Ring]()       // Ring[isize] (pull Iter)
let r2: Ring[i32] = [1i32, 2i32] |> collect()              // Ring[i32] (demand-typed Iter)
let r3 = fibonacci() |> take(5) |> collect[Ring]()         // Ring[i64] (zero-fiber push Gen)
let r4: Ring[i64] = fibonacci() |> take(5) |> collect()    // Ring[i64] (demand-typed Gen)
```

**Iterators just work — for every library, not just the stdlib.**
The mechanism is the `@[iter_of_self]` attribute on an
iterator-returning method: it declares that the returned iterator
borrows the *receiver* (the underlying collection), not the iterator
struct itself. The registered borrow on the receiver is shared, lives
as long as the iterator, and is the origin of any references the
iterator's `next()` yields. The stdlib applies it to `List.iter()`,
`HashMap.iter()`, and the other collection iterators; any library may
apply it to its own iterator constructors (tensor views, ECS queries,
dataset readers). Future versions may infer this property from the
constructor body; the semantics are normative either way. This means
normal iteration patterns work naturally:

```
let iter = names.iter()
let a = iter.next()   // borrows from names, not iter
let b = iter.next()   // OK — iter is not locked by a
process(a, b)         // both references live simultaneously
```

`for` loops, `.zip()`, `.peekable()`, `.windows()` — all work as
you'd expect. A custom iterator constructor without `@[iter_of_self]`
falls back to conservative borrowing (the iterator value itself is
treated as holding the borrow), which is safe but may reject patterns
the attribute would allow.

### 13.3 Collection Operations (Standard Library)

The collection surface is one integrated design at three altitudes:
literals (§4.3c) when the elements are known, comprehensions (§13.6)
when iteration has a shape, and these pipeline operations for
everything else. The operation set is deliberately lodash-grade —
grouping, chunking, deduplication, and partitioning are standard
vocabulary, not exotica — and everything funnels through the same
`collect[C]` targets the literals and comprehensions use.

**Transformations** (lazy, produce iterators):

| Operation | Description |
|-----------|-------------|
| `map(fn(T) -> U)` | Transform each element |
| `filter(fn(&T) -> bool)` | Keep matching elements |
| `filter_map(fn(T) -> Option[U])` | Transform + filter |
| `flat_map(fn(T) -> C)` (`C: IntoIter[U]`) | Map then flatten (observes `&Coll`, consumes owned `Coll` or `Iter`) |
| `flatten()` (`T: IntoIter[U]`) | Flatten nested iterables or iterators |
| `take(n)` | First n elements |
| `skip(n)` | Skip first n (D186; `drop` is the prelude's release form) |
| `take_while(fn(&T) -> bool)` | Take while predicate holds |
| `skip_while(fn(&T) -> bool)` | Skip while predicate holds |
| `zip(R: Iter[U])` | Pair with another iterator or observed sequence (`&Self: IntoIter`, never implicitly consumed; §13.5, D186) |
| `enumerate()` | Attach index |
| `chain(R: Iter[T])` | Concatenate with another iterator or observed sequence (`&Self: IntoIter`; §13.5, D186) |
| `peekable()` | Allow lookahead |
| `chunks(n)` | Fixed-size groups |
| `windows(n)` | Sliding window |
| `dedup()` | Remove consecutive duplicates |
| `unique()` | Remove all duplicates |
| `intersperse(sep)` | Insert separator |
| `scan(init, fn(S, T) -> (S, U))` | Stateful map |
| `step_by(n)` | Every nth element |
| `zip_with(R: Iter[U], fn(T, U) -> V)` | Zip and transform in one step (`&Self: IntoIter`; §13.5, D186) |

**Consumers** (eager, produce final value):

| Operation | Description |
|-----------|-------------|
| `collect[C]()` / `collect()` | Build any `C: FromIter[Materialized[T]]` (§13.2b); bare `collect()` requires an expected type (no silent `List` default, D274); concrete `C` is checked in full and bare generic constructors complete via §11.2b |
| `reduce(fn(T, T) -> T)` | Reduce with first element as initial |
| `fold(init, fn(U, T) -> U)` | Fold with explicit initial |
| `sum()` / `product()` | Arithmetic aggregation |
| `count()` | Count elements |
| `min()` / `max()` | Extremes |
| `min_by(fn(&T) -> K)` / `max_by(fn(&T) -> K)` | Extremes by key (`K: Ord`; `T` need not be `Ord`, D268) |
| `min_with(cmp)` / `max_with(cmp)` | Extremes by custom comparator `fn(&T, &T) -> i32` (D268) |
| `find(fn(&T) -> bool)` | First match |
| `position(fn(&T) -> bool)` | Index of first match |
| `any(pred)` / `all(pred)` / `none(pred)` | Boolean tests |
| `for_each(fn(T))` | Side effect per element |
| `join(sep)` | Join as string |
| `sorted()` / `sorted_by(fn(&T) -> K)` / `sorted_with(cmp)` | Collect and sort naturally, by key (`K: Ord`), or by comparator (D268) |
| `group_by(fn(&T) -> K)` | Group into buckets |
| `partition(fn(&T) -> bool)` | Split by predicate |
| `unzip()` | Separate pairs |

**Standalone iterator constructors** (not methods on existing iterators):

| Constructor | Description |
|-------------|-------------|
| `Iter.empty()` | Empty iterator |
| `Iter.once(value)` | Single element |
| `Iter.repeat(value)` | Infinite repetition |
| `Iter.unfold(init, fn(S) -> Option[(T, S)])` | Generate from state |
| `Iter.from_fn(fn() -> Option[T])` | Generate from closure |

**Examples:**
```
let total = numbers.iter() |> fold(0, (acc, x) => acc + x)

let words = lines.iter()
    |> flat_map(line => line.split(" "))
    |> collect[List]()

let (adults, minors) = people.iter()
    |> partition(p => p.age >= 18)

// zip_with: combine two iterators with a function
let distances = xs.iter()
    |> zip_with(ys, (x, y) => (x - y).abs())
    |> collect[List]()

// unfold: generate sequence from state
let powers_of_2 = Iter.unfold(1, n => Some((n, n * 2)))
    |> take(10) |> collect[List]()
// [1, 2, 4, 8, 16, 32, 64, 128, 256, 512]

let report = transactions.iter()
    |> filter(t => t.amount > 100.0)
    |> sorted_with((a, b) => b.date.cmp(a.date))
    |> take(10)
    |> map(t => f"{t.date}: ${t.amount}")
    |> join("\n")
```

**Sequence ends (D117).** On a `List`, a slice or a fixed array:

| Operation | Description |
|-----------|-------------|
| `first()` | `Option` of the first element |
| `last()` | `Option` of the last element |
| `rest()` | The elements after the first; empty for an empty sequence |
| `shape()` | The dimensions, outermost first (D119): a compile-time constant `[isize; k]` on a fixed array (`[2, 3]` for `[T; 2, 3]`); on a `List[[T; 3]]`, `[len, 3]`, the outer entry known at run time |

`xs.first()` and `xs.rest()` are the expression forms of `[first, ..rest]`
(§9.7), with its modes, selected by the receiver's syntax (§9.5, D117). On a
place, `first()` and `last()` give `Option[&T]` and `rest()` a `[]T` view. On
an owned receiver (a temporary, or `move xs`), `first()` and `last()` give
`Option[T]`, and `rest()` gives the owned remainder: for a `List`, a `List[T]`
sharing its buffer; for a fixed array, `[T; N-1]`. `rest()` is O(1) on a
place and on an owned `List`. Indexing an empty sequence (`xs[0]`) panics;
`first()` answers `None`.

**Lookup observes; removal transfers (D22).**

Every owning keyed map in the standard library, including `HashMap[K, V]`
and `BTreeMap[K, V]`, has one uniform lookup contract:

| Method | Signature | Ownership |
|--------|-----------|-----------|
| `get` | `(self: &Self, key: K) -> Option[&V]` | Borrows map-owned storage |
| `remove` | `(mut self: Self, key: K) -> Option[V]` | Transfers ownership out |

`get` returns `Option[&V]` for every `V`, including `Copy` values. Its return
type does not vary by generic instantiation. The returned view originates in
the map receiver, not in the transient key argument, and remains valid only
while that storage remains unmutated.

`remove` is the ownership-transfer operation. A successfully removed value is
independent of subsequent mutation or destruction of the map. A separately
named copying or cloning convenience may produce an owned value, but `get`
itself never changes return shape according to whether `V` implements `Copy`.

`List`, string, array, and slice indexing or lookup APIs are not
restandardized by D22. The general rules of §3.8, §9.7, §10, and §21.1 apply
to their existing signatures exactly as written. Any change to those
signatures is a separate ruling, provisionally identified as a D23 candidate.
`SlotMap.get` already has the uniform `Option[&T]` contract specified by §6.2
and therefore participates in D22 without an API change.

**Insertion order and a seeded hash (D96).** A `HashMap` or `HashSet`
iterates in insertion order: an entry keeps the position of its first
insertion, an insert of a key already present replaces its value in place,
and a removal leaves the rest in order. The order is the same run to run
and host to host, because it depends on the order of insertions, not on
hash values. The hash is seeded once per process from the runtime's
randomness capability: it protects a map whose keys an adversary chooses
from degrading to quadratic time, and is otherwise unobservable; a
deterministic replay records the seed as it records any random value.

**Traversal observes; consuming iteration transfers (D44).**

Every owning keyed map in the standard library, including `HashMap[K, V]`
and `BTreeMap[K, V]`, has one uniform traversal contract:

| Method | Signature | Yields | Ownership |
|--------|-----------|--------|-----------|
| `iter` | `(self: &Self) -> MapIter[K, V]` | `(&K, &V)` | Borrows map-owned storage |
| `keys` | `(self: &Self) -> MapKeys[K, V]` | `&K` | Borrows map-owned storage |
| `values` | `(self: &Self) -> MapValues[K, V]` | `&V` | Borrows map-owned storage |
| `into_iter` | `(move self: Self) -> MapIntoIter[K, V]` | `(K, V)` | Consumes the map |
| `into_keys` | `(move self: Self) -> MapIntoKeys[K, V]` | `K` | Consumes the map; values are dropped |
| `into_values` | `(move self: Self) -> MapIntoValues[K, V]` | `V` | Consumes the map; keys are dropped |
| `drain` | `(mut self: Self) -> MapDrain[K, V]` | `(K, V)` | Transfers every entry out; the map remains, empty |

The observing iterators are concrete ephemeral structs (§13.1): usable in the
scope that made them, not stored, and they do not outlive the map. Their
views originate in the map receiver and remain valid only while that storage
remains unmutated, exactly as for `get`. Their signatures do not vary by
generic instantiation: `keys` yields `&K` for every `K`, including `Copy`
keys, which materialize under an owned demand by §3.8 (`let n: i32 = v`).

No traversal produces a second owner of a key or a value (§2.3). An element
leaves the map's ownership only through `remove`, `drain`, or a consuming
iterator.

An independent collection is spelled where it is wanted, because it
allocates and requires `Clone`:

```
let names = ages.keys() |> map(it.clone()) |> collect[List]()   // List[str], owned
let sorted = ages.keys() |> collect[List]() |> sorted()          // ephemeral List of views (§22.1 rule 7)
```

A typed binding does not collect: `let ks: List[K] = m.keys()` is a type
error, not a request to clone. §3.8 materializes `Copy` because a copy is
free; it never turns an annotation into an allocation. When `collect()` is
explicitly spelled (`let ks: List[str] = m.keys().collect()`), the annotation
selects the `FromIter` target (§13.2b, D274) without violating this rule.

**HashMap convenience methods:**

Beyond the standard iterator operations, `HashMap` provides
ergonomic mutation methods:

```
// Entry API (Rust-style)
worker_counts.entry(id).or_insert(0)

// Convenience: update with default and transform
worker_counts.update(id, 0, n => n + 1)
// equivalent to: entry(id).or_insert(0); *entry += 1

// Convenience: increment/decrement
worker_counts.increment(id)       // .update(id, 0, n => n + 1)
worker_counts.decrement(id)       // .update(id, 0, n => n - 1)

// Convenience: append to collection values
event_log.append(user_id, event)  // .entry(id).or_insert(List.new()).push(event)
```

These methods cover the most common HashMap mutation patterns
without requiring the entry API's verbose ceremony.

### 13.4 Generators (`yield`)

A generator produces a sequence by calling `yield` once per element. It
is an ordinary function whose consumer decides what happens to each
element: a `for` loop over a generator runs its body at each `yield`,
inside the generator's call.

```
gen fn fibonacci -> i64:
    var a = 0
    var b = 1
    loop:
        yield a
        let next = a + b
        a = b
        b = next

let first_10 = fibonacci() |> take(10) |> collect[List]()

gen fn upto(count: i32) -> i32:
    for i in 0..count:
        yield i * 10

for v in upto(4):
    print(v)                 // 0, 10, 20, 30
```

**Declaration and call.** `gen fn f(params) -> T` declares a generator
whose elements have type `T`; the `-> T` names the element type, as
`async fn f -> T` names the task's result. Calling `f(args)` runs
nothing: it evaluates the arguments and returns a **generator value**
that holds them, of a compiler-generated type whose name is not
denotable. The body runs when the value is consumed. A generator value
is consumed once.

**`Gen[T]`.** Every generator value implements:

```
trait Gen[T]:
    move fn each(body: fn(T) -> bool)
```

`each` calls `body` once per element, in order, and stops as soon as
`body` returns `false`. `for x in g:` consumes `g` through `each`. The
ordered pipeline stages `map`, `filter`, `take`, and `collect` are provided
directly on `Gen[T]` in the prelude (`extend[T] Gen[T]:` in `std.traits`,
requiring no `use std.generators` import), so generator pipelines and
iterator pipelines coexist seamlessly in the same file. `collect` dispatches
through `FromIter[Materialized[T]]` (§13.2b), so `g |> collect[Target]()`,
`g.collect[Target]()`, and demand-typed `g |> collect()` work for every
standard or user-defined `FromIter` target directly over `each` with zero
fiber allocation, work in `no_runtime` builds, materialize local-view `Copy`
yields, propagate `.await` suspension effects, and reject undemanded bare
`collect()` (no silent `List` default). A stage that steps a sequence itself
(`zip`, `peekable`, a bare `next()`) takes an `Iter[T]` (see **Pulling**
below). Application code never writes `each`; implementing `Gen[T]` by hand
is library-maintainer work.

**`yield`.** `yield e` hands `e` to the consumer and continues after
the consumer's body has run. When the consumer has stopped — `break`,
`return`, `?`, a labeled `break`, or a stage such as `take` that has
what it needs — `yield` does not return: the generator leaves at that
`yield` as if by `return`, releasing its scopes in reverse order before
control reaches the consumer's continuation. A generator cannot observe
or ignore a stop. `yield` appears only directly in a `gen fn` body, not
in a `fn` or closure nested in it. `return` in a generator ends the
sequence and takes no value.

**The consumer's control flow.** In the body of `for x in g:`,
`break`, `continue`, `return`, `?`, labeled `break` and `continue`, and
`.await` mean what they mean in any `for` body. They belong to the
consumer; the compiler carries them across the generator's call.

**Views.** A generator may yield a view of its own locals or of what
its arguments view. The consumer's body runs while the generator's
frame is live, so the view is valid for that run of the body and is not
retained past it (§21.1); keeping an element is spelled `.clone()`.

```
gen fn nonempty(lines: &List[str]) -> &str:
    for line in lines:
        if line.len() > 0:
            yield line                    // a view into the argument

gen fn labels(count: i32) -> &str:
    var buf = ""
    for i in 0..count:
        buf = f"item-{i}"
        yield &buf                        // a view of the generator's own local
```

**Resources.** A generator's resources live in its scopes. Its owned
locals, `with` scopes, and `defer`s are released when it returns, runs
off its end, or leaves at a stopped `yield` — including when the
consumer breaks early. A generator value dropped without being consumed
never ran; it releases only its arguments.

**Pulling.** Code that must step a sequence itself — `zip`, a parser
asking a lexer for one token, a partly consumed sequence kept in a
struct — spells `g.pull()`, which returns an owned `Iter[T]` that runs
the generator on its own fiber (§14.18) and resumes it at each
`next()`. Dropping the pulled iterator before the end stops the
generator exactly as a consumer's `break` does. `pull()` is spelled
because it allocates a fiber stack; it is unavailable in `no_runtime`
builds. A generator that yields views of its own locals, or whose body
may suspend (§14.3), cannot be pulled, because `next()` returns an
element its caller keeps; such a `pull()` is a compile error naming the
`yield` or the suspension point.

**Storing and sending.** A generator value holds only its arguments.
It is ephemeral when an argument is a view (§5.5), and otherwise it can
be stored, returned, and sent to another thread when its arguments are
`Send`.

**Compilation model.** A generator compiles to an ordinary function
that takes the consumer's body as a function argument; each `yield` is
a call to it. There is no state struct, no scheduler, and no
allocation, and generators work in `no_runtime` builds. The body of a
generator is ordinary code: a `.await` in it suspends the consumer's
fiber, and the generator's may-suspend effect is the consuming loop's
(§14.3).

### 13.5 For-In Loops

```
for item in collection:
    process(item)

for (i, item) in collection.enumerate():
    print(f"{i}: {item}")
```

The binding position is a full pattern, not just an identifier:

```
for (key, value) in map:
    print(f"{key} = {value}")

for { name, age, .. } in users:
    print(f"{name}: {age}")

for Some(item) in optional_items:
    process(item)
```

**Implicit iteration:** When the expression after `in` implements
`Iter[T]` directly (or `Gen[T]` / `Receiver[T]`), it is used as-is.
Otherwise, if its shared view `&Self` (peeling excess `&` layers when the
expression is already a shared view `&...&S`, preserving view origin)
implements `IntoIter[T]`, the compiler iterates it by taking a shared view
and calling `IntoIter.into_iter()` on that view. Implicit iteration **never**
selects a consuming `impl IntoIter[T] for Self` on an owned collection — not
even when the expression is a temporary (preserving D33 and D266). Consuming
a collection always remains spelled (`.into_iter()`):

```
// These are equivalent:
for item in my_list:                // observes via (&my_list).into_iter()
for item in my_list.iter():         // explicit observing shorthand (also valid)
for item in (&my_list).into_iter(): // explicit trait spelling

// For place-based or consuming iteration, be explicit:
for item in my_list.iter_place():  // yields ListSlot handles for in-place mutation
for item in my_list.into_iter():   // consuming (moves elements)
```

`for pattern in expr: body` desugars to calling `next()` in a loop.
Observing through `&Self: IntoIter` means `for x in collection:` borrows the
collection immutably — the collection remains valid after the loop. A list's
observing iterator (`(&List[T]).Iter`) is `ListIter[T]`, an ephemeral view
of the list and a position whose `next()` yields `&T` through the element
place (§2.3: traversal observes); a `Copy` element reads through the view
wherever a value is demanded (§3.8, D139), so `map(it * 2)` and
`filter(it % 2 == 1)` see the value.

**`for` element binding rule:** Given an iterator yielding element type `E`:

- If `E` is an owned value (e.g., from `into_iter()` or a range), the loop
  pattern binds `E` directly.
- If `E` is a shared view `&U` (or a tuple of shared views such as `(&K, &V)`
  from a map iterator), each view component follows the plain-bits rule:
  when `U` is a plain-bits type (`Copy` with no drop glue and carrying no
  view — integers, floats, `bool`, plain-bits structs), the loop variable
  binds the value `U` directly (`for x in ints` binds `x: i32`; `for p in pts`
  binds `p: Pt`); when `U` needs drop (including `str`, collections, and
  `Drop`/resource types) or carries a view, the loop variable binds the
  shared view `&U` borrowing from the iterated collection (`for s in strs`
  binds `s: &str`; `for f in files` binds `f: &File`; `for (k, v) in map` on
  `HashMap[str, i32]` binds `k: &str`, `v: i32`).
- Note the deliberate contrast with `let` (§3.8): `let s = strs[0]` takes an
  owned `str` because a `let` binding outlives the statement and must not pin
  a borrow on `strs`, whereas a `for` loop binding is strictly
  iteration-scoped while the loop already holds a shared view of the
  collection; binding `s: &str` avoids per-iteration atomic retain/release
  traffic across every loop over strings or collections, while §3.8 (D139)
  still materializes owned `str` wherever an owned demand appears inside the
  loop body (`out.push(s)`, `let owned: str = s`).
- This rule applies uniformly to built-in sequences, all standard collections
  (including `HashSet`, `BTreeMap`, `BTreeSet`), borrowed collections
  (`for x in &ints`), and user collections implementing `IntoIter` on `&Self`.

**A pipeline iterates a sequence (D142).** The same rule applies to the left
of `|>`: when the stage is no method of the value (and the value does not
implement `Iter` directly), if its shared view `&Self` implements `IntoIter`
and the resulting observing iterator has an applicable method for the stage,
the pipeline iterates the value through `(&value).into_iter()` — the same
traversal at another altitude (`rest |> filter(it < pivot)` over a slice,
`xs |> map(it * 2)` over a `List`). Collecting views of value elements builds
a list of the values (D111, D139): a view of a value carries nothing but the
value, so `collect[List]()` over `rest`'s views is a `List[isize]`, never a
list of borrows into `rest`; views of resources stay views, since those have
identity. A range is a sequence too: `(0..n) |> map(it * 2)` iterates it
through its observing iterator (§4.7); `for i in 0..n` is the counter loop
it always was.

**Materializing iterator elements (`Materialized[T]`).** D142's policy is
not special to `collect`: any standard-library or user-written generic
iterator consumer states it with the built-in type operator
`Materialized[T]` (§3.8b). A consumer returning `List[Materialized[T]]`,
`Option[Materialized[T]]`, or a tuple of `Materialized[...]` detaches
views of `Copy` values (`&str` → `str`, `&i32` → `i32`, `(&str, &i32)` →
`(str, i32)`), keeps views of non-`Copy` resources borrowed (`&File` →
`&File`, `(&str, &File)` → `(str, &File)`), and moves owned resources
(`File` → `File`), in work bounded by the static shape of the type with no
traversal of a runtime collection and no heap allocation. A generic
consumer written with plain `-> List[T]` preserves the iterator's element
type `T` unchanged (so over `local.iter()` it produces `List[&str]`).

**A method call iterates a sequence (D266).** When a method call names no
method of a sequence and names an applicable method of the iterator its
shared view's `IntoIter.into_iter()` returns — whether an inherent method of
the concrete iterator type or an extension method in scope on the concrete
iterator type or on `Iter[T]` (§9.5, §11.4) — the call iterates, as `for` and
`|>` do. The result is the iterator method's result: nothing is implicitly
collected. A call that names one of the sequence's own methods never falls
back to the iterator. Consuming and mutable traversal of the underlying
sequence remain explicit — a temporary receives no different meaning from a
named binding. All ownership, ephemerality and escape rules are those of the
spelled `(&seq).into_iter()` call.

`xs.map(f)` is `(&xs).into_iter().map(f)`, and `List` still has no eager `map`,
`filter` or `fold`.

**`Iter`-constrained arguments never consume implicitly (D186, D33, D65):**
At any call (free function, inherent method, trait method, or extension
method — including `zip`, `chain`, `zip_with`, and any user-defined function
such as `extend[T] Iter[T]: move fn interleave[R: Iter[T]](other: R)` or
`fn merge[T, A: Iter[T], B: Iter[T]](a: A, b: B)`), when direct call
resolution does not apply and an argument `arg` is passed to a parameter
whose type is a generic parameter constrained by `Iter[E]` (`R: Iter[E]` or
`where R: Iter[E]`): if `arg` does not already implement `Iter` and its
shared view `&Arg` (peeling excess `&`, preserving origin) implements
`IntoIter[U]`, the compiler observes `arg` via `(&arg).into_iter()`. This
rule names no library functions, never fires on parameters without an `Iter`
bound, and **never** selects a consuming `impl IntoIter for Coll` — whether
`arg` is a named binding or a temporary. Passing an owned iterator
(`ys.into_iter()`, `other_iter`) passes it directly by value. Consequently:
- `xs |> zip(ys)` and `xs |> interleave(ys)` observe `ys` (yielding `&B`);
  `ys` remains valid.
- `xs |> zip(make_list())` observes the temporary for the statement (binding
  the resulting ephemeral iterator past the statement is rejected, §21.1).
- `xs |> zip(ys.into_iter())` consumes `ys` because `.into_iter()` is
  spelled, yielding owned `B`.
- `fs1.into_iter() |> chain(fs2)` for non-`Copy` resources (`List[File]`,
  `List[BTreeMap[K, V]]`) is rejected at the call site: `fs1.into_iter()`
  yields owned `File` while observed `fs2` yields `&File`, and `&File` cannot
  adapt to `File` (Law 5, Law 6). Write `fs1.into_iter() |> chain(fs2.into_iter())`
  to consume both, or `fs1 |> chain(fs2)` to observe both.

**Iterator and generator element adaptation (Law 2, phase two):** At any call
site (free function, inherent/trait/extension method, or pipeline) where an
argument implementing `Iter[From]` (directly or after `Iter`-parameter
observation above) or `Gen[From]` is passed to a generic parameter constrained
by `Iter[To]` or `Gen[To]` (`I: Iter[To]`, `where I: Iter[To]`,
`impl Iter[To]`, `G: Gen[To]`, `where G: Gen[To]`, or `impl Gen[To]`), if `To`
is **independently known** and `From != To`, the argument satisfies `Iter[To]`
or `Gen[To]` whenever `From` converts to `To` by §3.8 D139 — including
reference peeling (`&&U` → `&U` for values and resources alike), `Copy` view
materialization (`&...&U` → `U` when `U: Copy`, covering plain bits, `str`,
value structs, and D120 `Copy` collections such as `List[V]`, `HashMap[K, V]`,
`HashSet[V]`), and recursive componentwise conversion of built-in structural
carriers (`Option`, `Result`, fixed-arity tuples) — or whenever `To` is
`Materialized[From]` (§3.8b, including when `From` is an unbound generic type
parameter inside a generic body). When `From == To` after substitution, no
adapter wrapper is emitted (exact pass-through).

The rule is subject to the following boundaries:

- **Known target element type only (Law 2, phase two).** `To` must be
  independently established before `Iter`/`Gen`-bound inference — by the
  receiver (e.g., `extend[T] Iter[T]: move fn chain[R: Iter[T]]`, `C.from_iter`
  on `C: FromIter[E]`, `List[i32].from_iter(xs)`), a concrete explicit type
  argument, a concrete bound (`fn sum_all[I: Iter[i32]](src: I)`,
  `fn consume_gen[G: Gen[str]](g: G)`), a non-`Iter`/`Gen` parameter regardless
  of argument order (`fn push_all[T, I: Iter[T]](mut out: List[T], src: I)`),
  or `Materialized[T]` for an already-bound `T`. Adaptation never binds an
  unknown, never rebinds an already-bound type parameter, and never breaks ties
  between competing `Iter[T]` or `Gen[T]` arguments whose shared `T` is
  unbound:
  - `List.from_iter(xs)` (`xs: List[i32]`) binds `E = &i32` directly and
    returns ephemeral `List[&i32]`; `List[i32].from_iter(xs)` has known
    `E = i32`, observes `xs`, and returns owned `List[i32]`.
  - `xs |> chain(ys)` (`xs, ys: List[str]`) binds `T = &str` from `xs` and
    matches `ys` identically with zero adaptation and zero copies.
  - `xs.into_iter() |> chain(ys)` (`xs, ys: List[str]`) binds `T = str` from
    `xs.into_iter()`, observes `ys` as `Iter[&str]`, and adapts `ys` to
    `Iter[str]`, yielding owned `str` while keeping `ys` alive (borrowed
    ephemerally for the lifetime of the chained iterator).
  - `ys |> chain(xs.into_iter())` (`xs, ys: List[str]`) binds `T = &str` from
    `ys` and is **rejected** at the call site: an iterator yielding owned
    `str` cannot adapt to `Iter[&str]` (returning a view of a temporary
    yielded by `next()` would dangle), and Law 2 never rebinds the receiver's
    `T`. Write `ys.into_iter() |> chain(xs.into_iter())`, `ys |> chain(xs)`,
    or `(ys |> map(it)) |> chain(xs.into_iter())`.
  - `merge(xs.into_iter(), ys)` and `merge(ys, xs.into_iter())` against
    `fn merge[T, A: Iter[T], B: Iter[T]](a: A, b: B)` are both rejected
    symmetrically because neither argument independently establishes `T`.
- **Language-defined unnameable adapter type.** The adapted iterator or
  generator has a language-defined, unnameable type (like a closure's type)
  implementing only `Iter[To]` or `Gen[To]`, preserving §13.2 one-`Iter`-per-`Self`
  coherence. User-facing diagnostics and inferred-type prints format it as
  `impl Iter[To]` or `impl Gen[To]`, never an internal compiler type name. A
  generic function returning its bounded type parameter (`fn id_iter[I: Iter[str]](src: I) -> I`)
  returns the adapted type cleanly.
- **Composition and first-failed-step diagnostics.** Implicit `Iter`-parameter
  observation (above), element adaptation, and §11.2b bare-constructor
  completion compose in a single call in that order: observing `(&arg).into_iter()`
  runs first, element adaptation runs second, and bare-constructor completion
  runs third. When a multi-step call fails, the compiler reports the first step
  that failed (for example, a non-iterable value fails on `Iter`, a non-`Copy`
  `&Res` against `Iter[Res]` fails on element adaptation naming `.into_iter()`,
  and only when both succeed does an unsatisfied bare constructor fail on §11.2b).
- **Exact D139 / `Materialized` conversions only.** Numeric widenings
  (`Iter[i32]` → `Iter[i64]`, `Gen[i32]` → `Gen[i64]`), `Option` value lifting
  (`Iter[T]` → `Iter[Option[T]]`), `From` → `&From` borrowing, non-`Copy`
  resource materialization (`Iter[&File]` → `Iter[File]`), and `IntoIter[To]`
  bounds are outside this rule.
- **Zero-overhead, origin-preserving semantics.** An adapted iterator or
  generator wraps the inner value by value with zero heap allocation,
  converting each yielded element by §3.8 / §3.8b in `next()` or `each()`. It
  preserves the inner value's ephemerality and borrow origins (including
  partial-resource carriers such as `(&str, &File)` → `(str, &File)`).

**Nested ownership in `flatten` and `flat_map`:** `flatten()` and
`flat_map(f)` constrain the inner element type `C` directly by
`C: IntoIter[U]` and store `pending: Option[C.Iter]`. Ownership follows the
outer iterator's element type with no special cases:
- `groups |> flatten` iterates `groups` as `&List[File]`; `&List[File]`
  implements `IntoIter[&File]`, so `flatten` observes each inner list and
  yields `&File` (ephemeral, zero allocation, zero copy).
- `groups.into_iter() |> flatten` iterates `groups` as owned `List[File]`;
  `List[File]` implements `IntoIter[File]`, so `flatten` consumes each inner
  list via plain moves and yields owned `File`.
- `groups |> flat_map(g => g)` receives `g: &List[File]` and observes it
  (`&List[File]: IntoIter[&File]`, yields `&File`); `xs |> flat_map(x =>
  make_list(x))` receives an owned `List[U]` returned by `f` and consumes it
  (`List[U]: IntoIter[U]`, yields `U`).

For a keyed map, `for (k, v) in map:` observes through `(&map).into_iter()`
and binds `k` and `v` under the element binding rule above (`&K` / `&V`,
with plain-bits components bound by value). `for (k, v) in map.into_iter():`
consumes the map and binds owned `k: K`, `v: V`.

Pattern matching uses the same pattern language as `let` and `match`.
Irrefutable patterns bind every element. Refutable patterns are
allowed; elements that do not match are skipped and iteration
continues. Reference-pattern ergonomics (§9.7) apply here too, so
patterns over `.iter()` output usually bind references without
explicit `&`.

### 13.5a Labels, Labeled Break, and Continue


**A trailing labeled statement yields its tail value.** When a `'label:` statement is the last element of a block and its body ends in a value expression, that expression is the block's value (§29.13 composes with labels). A labeled block does not otherwise carry a value (there is no `break 'label value`); the value comes only from fall-through of its tail. (#640.)

Labels provide named control-flow targets within a function. A label
declaration is an identifier prefixed with a single quote:

```
'outer
'search
'L0
```

A label appears as the first token of a statement. It may precede any
statement: a block, a loop, a `let` or `var` binding, a `return`, an
expression statement, or another label. The label and the statement
it precedes are syntactically a single statement; the label does not
declare a new scope. A label may appear alone on a line and label the
next statement:

```
'top
if done:
    goto 'finish

'outer for row in grid:
    ...

'parse:
    ...

'finish return
```

A label has no trailing colon of its own. Labeled `while` and `for`
loops may use either colon-form or brace-form bodies; the body
introducer is the same `:` or `{ }` the loop would use without a
label. A labeled block uses a body directly after the label: `:` for
colon form or `{` for brace form.

Every label name must be unique within its function. The label
namespace is shared by `goto`, `break`, and `continue`, but is
separate from ordinary identifiers, types, and keywords. A variable
named `outer` and a label named `'outer` do not collide.

Labels are function-local control-flow targets. They are not visible
inside a nested `fn`, closure, `async:` block, or `gen fn` body.
`with` blocks are transparent for label scoping: a label declared
outside a `with` block remains visible inside the `with` body.

```
'outer for item in items:
    with item.acquire() as guard:
        if guard.is_done():
            break 'outer       // valid: with is label-transparent
```

The existing unlabeled forms are unchanged:

```
break       // exits the innermost enclosing loop
continue    // continues the innermost enclosing loop
```

`break` and `continue` also accept an optional label operand:

```
break 'outer       // exits the loop or block labeled 'outer
continue 'outer    // continues the loop labeled 'outer
```

Labeled `break` and `continue` are statements and have no value.
`break value` and `break 'label value` are valid when the targeted
construct is a `loop` (§13.5d), where they supply the loop's result
value. For `while`, `for`, `do`-`while`, and labeled blocks,
value-carrying break remains reserved for a future design and is
invalid in this version (those constructs can complete without
`break`, so they have no value to guarantee).

`break 'label` transfers control to the statement immediately after
the construct labeled `'label`. The target label must be declared on
a labeled `while`, labeled `for`, or labeled block that lexically
encloses the `break`.

`continue 'label` transfers control to the next iteration of the
loop labeled `'label`. For a `while` loop, this means the condition
check. For a `for` loop, this means the iterator-advance or
next-element step. For a `do`-`while` loop, this means the trailing
condition check (§13.5c). The target label must be declared on a
labeled `while`, `for`, or `do` that lexically encloses the
`continue`.

Labels on other statement forms are valid `goto` targets (§13.5b),
but they are not valid targets for `break` or `continue`.

Labeled blocks are statement-position only. They are not expressions,
and they do not produce a value. This is valid:

```
fn parse_header(input: []u8) -> Result[Header, str]:
    'parse:
        if input.len() < 4: break 'parse
        let magic = input[0..4]
        if magic != EXPECTED_MAGIC: break 'parse
        return Ok(read_header(input))
    Err("malformed header")
```

This is not valid:

```
let result = 'parse:          // ERROR: labeled block is not an expression
    ...
```

A label token that is not the first token of a statement is a syntax
error:

```
if cond: 'outer while true:    // ERROR: label must start a statement
    tick()
```

A labeled `break` or `continue` exits every intervening scope between
the statement and the target. Cleanup is the same as for ordinary
structured control flow, repeated across each exited scope in reverse
entry order:

- `defer` blocks run.
- `Drop` destructors for owned values run.
- `with` guards are released.

`errdefer` blocks do not run for labeled `break` or `continue`,
because these are normal control transfers, not error returns.

The compiler must diagnose at least these errors:

- Duplicate label name in the same function.
- Undefined label.
- `break` targeting a label that is not on an enclosing loop or block.
- `continue` targeting a label that is not on an enclosing loop.
- Label token not at the start of a statement.
- Label use across a nested function, closure, `async:`, or `gen fn`
  boundary.

A label that is not targeted by `goto`, `break`, or `continue`
produces an `unused-label` warning. Labels exist to name control-flow
targets; code that wants to name a construct purely for readability
should use a comment.

### 13.5b Goto Statement

`goto` transfers control unconditionally to a labeled statement
within the same function:

```
goto 'label
```

Conditional gotos are written by composition with `if`:

```
if cond: goto 'label
```

Example:

```
fn example:
    var i = 0
    'top
    if i >= 10:
        goto 'done
    process(i)
    i = i + 1
    goto 'top
    'done
    print("finished")
```

The compiler rejects any `goto` that violates these static
restrictions:

**Function-local.** The target label must be declared in the same
function as the `goto` statement. `goto` cannot cross function,
closure, `async:`, or `gen fn` boundaries.

**No entry into a block from outside.** The target label's enclosing
scope chain must be a prefix of the goto site's enclosing scope
chain. Equivalently, a `goto` may exit scopes, but it may not enter a
scope that is not already active at the goto site.

This forbids jumping from outside a loop into the loop body, jumping
from one branch of an `if` into the other branch, and jumping from
outside a `match` into one of its arms.

**No skipping of variable initialization.** A `goto` must not jump
over a binding declaration when that binding would be in scope at the
target. Otherwise the target scope could observe, drop, or assign over
a value that was never initialized.

When a `goto` exits one or more scopes, cleanup is identical to
falling out of those scopes normally or to an equivalent labeled
`break`:

- `defer` blocks run.
- `Drop` destructors for owned values run.
- `with` guards are released.

`errdefer` blocks do not run for `goto`, because `goto` is a normal
control transfer, not an error return.

A backward `goto` to a point before a local binding's declaration ends
that binding's current lifetime before the jump. Its cleanup runs
before control transfers, and the binding is initialized again if
execution later reaches its declaration.

The compiler must diagnose at least these errors:

- Undefined target label.
- Target label declared outside the current function.
- `goto` across a nested function, closure, `async:`, or `gen fn`
  boundary.
- `goto` that would enter a block from outside.
- `goto` that would skip variable initialization.

`with migrate` may emit `goto` when C source contains control flow
that cannot be expressed with structured constructs, such as an
irreducible control-flow graph. For reducible C, the migrator should
prefer structured With using `while`, `do`-`while` (§13.5c), `if`,
labeled `break`, and labeled `continue`. In particular, C
`do { ... } while (cond)` loops should be translated directly to
With `do: ... while cond`, preserving `continue`-to-condition
semantics. For irreducible C, each basic block may become a
labeled statement at function scope, and each control-flow edge may
become a `goto` or conditional `goto`.

Computed goto (`goto *ptr`) and non-local jumps such as
`setjmp`/`longjmp` are not supported. If `with migrate` encounters a
function that requires one of those patterns, it must emit a
diagnostic naming the function and source location, produce no
misleading placeholder translation, and exit non-zero.

### 13.5c `do`-`while` Loop

A `do`-`while` loop executes its body at least once, then repeats
while the trailing condition is true.

```
do_loop := 'do' body 'while' condition
```

The body uses the standard three forms:

```
// Indented colon
do:
    stmt1
    stmt2
while condition

// Braced
do {
    stmt1
    stmt2
} while condition

// Inline colon (single statement)
do: stmt
while condition
```

The `while` keyword following the body introduces the loop
condition. It is not a separate `while` loop — the parser
recognizes `while` at the same nesting level as `do` as the
loop's trailing condition, not as a new statement.

No colon or brace follows the trailing `while` — the condition
is a single expression terminated by a newline or the end of the
enclosing block.

**Semantics:**

1. The body executes unconditionally on the first iteration.
2. After each iteration, the condition is evaluated.
3. If the condition is true, the body executes again.
4. If the condition is false, the loop exits.

`break` exits the loop immediately.

`continue` jumps to the **condition check**, not to the top of
the body. This matches C semantics: any side-effects in the
condition expression are executed on every `continue`.

```
// Equivalent to C: do { ... continue; ... } while (*(++p))
var p = start
do:
    if should_skip:
        continue        // jumps to the while condition below
    process(p)
while { p = p + 1; unsafe *p != 0 }
```

**Labeled form:**

`do` loops may be labeled for use with `break` and `continue`:

```
'outer do:
    'inner do:
        if done: break 'outer
        if skip: continue 'inner
        process()
    while inner_condition
while outer_condition
```

**Type:**

A `do`-`while` loop is a statement. It does not produce a value.
Unlike `loop` (which can produce a value via `break expr`), a
`do`-`while` loop always evaluates to `Unit`.

**Condition with side-effects:**

The trailing condition may contain side-effects. When the
condition is a block expression (braced), all statements in the
block execute before the truthiness of the final expression
determines whether to continue looping:

```
do:
    process(current)
while { current = current.next; current != null }
```

This is the direct translation of C's:

```c
do {
    process(current);
} while ((current = current->next) != NULL);
```

When the condition is a simple expression, it is evaluated
normally:

```
do:
    attempt()
while retry_count > 0
```

**Desugaring:**

The compiler treats `do`-`while` as a primitive loop form, not
as syntactic sugar over `loop`. This ensures `continue` has the
correct target (the condition check, not the body top).

Conceptually, the semantics are equivalent to:

```
loop:
    body
    if not condition: break
```

except that `continue` anywhere in `body` jumps to the condition
evaluation, not to the top of `loop`. This distinction only
matters when the body contains `continue` statements.

**Interaction with `defer` and `errdefer`:**

`defer` statements inside the body execute at scope exit as
usual — either when the loop exits via `break`, when the
enclosing function returns, or at the end of a braced body on
each iteration.

`errdefer` follows the same scoping rules as in other loop
bodies.

**Examples:**

Retry loop:

```
var attempts = 0
do:
    attempts = attempts + 1
    let result = try_connect(host)
    if result.is_ok():
        return result
while attempts < max_retries
return Err(.MaxRetriesExceeded)
```

Processing a non-empty list:

```
var node = list.head
do:
    process(node.value)
    node = node.next
while node != null
```

Iterator with lookahead:

```
var p = start
do:
    let ch = unsafe *p
    if ch == delimiter: break
    buffer.push(ch)
while { p = p + 1; p < end }
```

C migration — PCRE2 list iteration:

C source:
```c
do {
    if (*list < new_start) {
        if (*list + 1 == new_start) { new_start--; continue; }
    } else if (*list > new_end) {
        if (*list - 1 == new_end) { new_end++; continue; }
    } else {
        continue;
    }
    result += 2;
    if (buffer != NULL) {
        buffer[0] = *list;
        buffer[1] = *list;
        buffer += 2;
    }
} while (*(++list) != NOTACHAR);
```

With translation:
```
do:
    if (unsafe *list) < new_start:
        if (unsafe *list) + 1 == new_start:
            new_start = new_start - 1
            continue
    else if (unsafe *list) > new_end:
        if (unsafe *list) - 1 == new_end:
            new_end = new_end + 1
            continue
    else:
        continue
    result = result + 2
    if buffer != null:
        unsafe buffer[0] = unsafe *list
        unsafe buffer[1] = unsafe *list
        buffer = buffer + 2
while { list = list + 1; (unsafe *list) != NOTACHAR }
```

No `goto` required. `continue` correctly jumps to the `while`
condition, which increments `list` and checks the terminator.

### 13.5d The `loop` Construct

`loop` is the infinite loop. It supports the three standard body
forms (§29.13) and may be labeled (§13.5a):

```
loop:
    tick()
    if done(): break

'outer loop { poll(); if quit(): break 'outer }
```

**`loop` is an expression.** `break expr` supplies its value; plain
`break` supplies `Unit`. The loop's type is the unified type of its
`break` values. A `loop` with no reachable `break` has type `Never`
and may appear anywhere a diverging expression is valid:

```
let session = loop:
    let attempt = try_connect(host)
    if attempt.is_ok():
        break attempt.unwrap()      // loop evaluates to Connection
    sleep(backoff()).await

fn serve -> Never:
    loop:
        accept_and_handle()         // no break: type is Never
```

`break 'label expr` targets a labeled `loop` the same way. All
`break` values within one loop must unify to a single type (plain
`break` contributes `Unit`); mixing valued and plain breaks where the
type is not `Unit` is a compile error. `continue` behaves as in other
loops. `while`, `for`, and `do`-`while` loops are statements and do
not produce values (§13.5a, §13.5c).

### 13.5e Product Clauses

A `for` header may list several clauses separated by commas. The loop runs
its body once for every combination:

```
for region in regions, tier in Tier:
    run_case(region, tier)
```

**Meaning.** `for p1 in e1, p2 in e2, …, pn in en: body` means the nested
loops `for p1 in e1: for p2 in e2: … for pn in en: body`, except for `break`
and `continue` below. Everything else follows from that expansion:

1. The first clause is the outermost loop; the last varies fastest.
2. A clause's iterable is evaluated each time the loop reaches that clause,
   so it may use the variables of earlier clauses.
3. Implicit iteration (§13.5) applies to each clause: a collection is
   observed, not consumed. A clause other than the first whose iterable
   consumes a binding from outside the loop is the error a move inside a
   loop is; the message names the clause and the binding.
4. A refutable pattern skips the elements of its own clause that do not
   match.
5. A clause's variables are in scope in later clauses and in the body.
   Names are distinct across clauses (§29.8).

**One loop.** A product loop is one loop. `break` leaves all of it.
`continue` goes to the next combination. A label names the whole loop. To
leave some dimensions and not others, the loops are written nested.

**Lowering.** The nested loops, with those control-flow targets. No
iterator, tuple or allocation is introduced.

### 13.6 Collection Comprehensions

Comprehensions build collections from iteration with filtering.
There is **one comprehension family, polymorphic over its target**
(the Scala lesson: don't invent a syntax per container). The first
clause fixes the carrier (D185): over a collection or a range the
element form builds sequences and sets and the `key: value` form builds
maps, the target selected by expected type — the same inference rule as
enum variant shorthand (§4.4) and numeric literals (§4.2.1) — with `List`
and `HashMap` as the defaults; over an `Option` or a `Result` the
comprehension produces an **`Option` or `Result` of the element, never a
`List` of one element** (§13.6a).

```
let squares = [x * x for x in 0..10]
// List[i32]: [0, 1, 4, 9, 16, 25, 36, 49, 64, 81]

let evens = [x for x in 0..100 if x % 2 == 0]
// List[i32]: [0, 2, 4, ..., 98]

let coords = [(x, y) for x in 0..3 for y in 0..3 if x != y]
// List[(i32, i32)]: [(0,1), (0,2), (1,0), (1,2), (2,0), (2,1)]

// Expected type selects any FromIter target — built-in or user-defined:
let words: HashSet[str] = [w.clone() for w in tokens]
let ordered: BTreeSet[i32] = [x for x in xs if x > 0]
let r: Ring[i32] = [x * 2 for x in xs]

// Map form: key-colon-value builds a map (HashMap by default)
let index = [w.clone(): i for (i, w) in vocab.enumerate()]
let sorted_index: BTreeMap[str, i32] = [w.clone(): i for (i, w) in vocab.enumerate()]
```

**Several clauses.** A comprehension takes product clauses (§13.5e). A
later clause is introduced by a comma or by a second `for`; the two mean
the same, a later clause may use an earlier clause's variables, and an
`if` applies to each combination. `with fmt` writes the comma.

```
let coords = [(x, y) for x in 0..3, y in 0..3 if x != y]
let tris   = [(x, y) for x in 0..4, y in 0..x]
```

An enum without payloads may be the iterable of a clause (§4.4b).

An element, key or value expression is an owned-value demand (§3.8,
D22): a view of a Copy type materializes; a view of any other type is
cloned explicitly (D45).

**Desugaring:**

```
[expr for x in iter if cond]
// →
iter |> filter(x => cond) |> map(x => expr) |> collect[C]()
// where C is the expected collection type, defaulting to List

[k_expr: v_expr for x in iter if cond]
// →
iter |> filter(x => cond) |> map(x => (k_expr, v_expr)) |> collect[M]()
// where M is the expected map type, defaulting to HashMap
```

Yes, this allocates. It's obvious from the syntax — you're building
a collection. This is the same philosophy as string interpolation:
the allocation is inherent to what you're asking for, and the syntax
makes it clear.

Comprehensions are pure sugar over the pipeline operations of §13.3
and `FromIter` (`C.from_gen(...)`, matching `collect[C]`) — the same
machinery, three altitudes: literals (§4.3c) for known elements,
comprehensions for shaped iteration, pipelines for everything else. For
lazy evaluation, use pipeline syntax with iterators directly. Element
comprehensions resolve the expected target type `C` against
`FromIter[Elem]` and map comprehensions resolve `C` against
`FromIter[(K, V)]` (with `Materialized` adaptation for views, D139).
When no outer target is demanded, element comprehensions default to
`List` and map comprehensions default to `HashMap` because the bracket
syntax already names the collection-literal family (§4.3c, D113),
unlike bare `collect()` (§13.2b, D274), which has no default target.
Any stdlib or user type implementing `FromIter` for the yielded element
or `(K, V)` pair is a valid target; if a demanded target type does not
implement `FromIter` for that element type, compilation fails with a
diagnostic naming `FromIter`.

For duplicate keys in a map comprehension, later elements win
(last-write semantics, matching repeated `insert`).

**Disambiguation with `in` operator:** In comprehensions, `for x in`
is always the iteration form (`Iter` trait). The `in` membership
operator (§9.9) may appear in the `if` filter clause:

```
[x for x in 0..100 if x in primes]  // for-in loop + membership test in filter
```

The parser resolves this structurally — `for PATTERN in EXPR` is
always iteration, `EXPR in EXPR` in the filter is always membership.

### 13.6a Option and Result Comprehensions

A bracket comprehension whose first clause iterates an `Option` or a
`Result` is a short-circuiting chain over that carrier (D185). Each
clause unwraps one successful value and binds it for the following
clauses, and the result is an `Option` or `Result` of the element, never
a `List` of one element:

```
let name = [profile.display_name for user in get_user(id) for profile in get_profile(user)]
// Option[str]

let data = [resp for conn in connect(host) for auth in conn.authenticate(token) for resp in auth.fetch(path)]
// Result[Response, Error]
```

The first clause determines the carrier family:

- `Option[T]` comprehensions unwrap `Some(...)` and short-circuit on
  `None`.
- `Result[T, E]` comprehensions unwrap `Ok(...)` and short-circuit on
  `Err(...)`.

The element expression is re-wrapped in `Some(...)` or `Ok(...)`. The
**statement form** is a `for` whose clauses are separated by `;` and
whose body runs only when every clause succeeds; it builds nothing, and
no bracket form says this:

```
for user in get_user(id); profile in get_profile(user):
    update_profile(profile)
```

Both are equivalent to nested `match` expressions over the relevant
success and failure constructors. The former `for … ; … : yield expr`
expression form is retired (D185, Law 9): it was a second spelling of the
bracket form.

Option comprehensions also support guard clauses:

```
let active_name = [profile.name for user in get_user(id) if user.is_active() for profile in get_profile(user)]
```

If the guard is false, the comprehension produces `None`. `Result`
comprehensions do not have an implicit guard-failure error value; use
an explicit `if`/`match` inside the comprehension body when guard
failure must choose an `Err`.

---

### 13.7 Query Expressions (`from`)

```
let adults = from users | where .age >= min_age | order by .age | select { name: .name }
```

`from SOURCE | CLAUSE | CLAUSE …` is an expression. The source is any
expression. Each clause is a keyword and its operands; a clause may begin a
new line with its `|`.

**Names inside a clause.**

1. `.name` is a field of the current element.
2. A name the query binds (`o` in `join o in orders on …`) is that source's
   element, and `o.name` is its field.
3. Any other bare name is a local of the enclosing code. A provider that
   sends the query elsewhere passes its value as a bound parameter. It is
   never written into the text of a query.

**`.name` and the variant shorthand.** Where the element has a field
`name`, `.name` is that field. Otherwise it is the enum-variant shorthand
(§4.4), under that rule's own condition that an enum type is demanded. In
`where .status == .Active`, `.status` is a field and `.Active` a variant.
Where a field and a variant that could be meant share a name, the field is
meant, the variant is written with its enum's name, and the compiler says
so in a note.

**Over a sequence, `from` is the pipeline.** A query whose source is
iterable is rewritten to the pipeline stages of §13.3, and `--expand`
prints the rewrite. It has no meaning of its own:

| Clause | Stage |
|---|---|
| `where C` | `filter(it => C)` |
| `select E` | `map(it => E)` |
| `order by K [desc]` | a stable sort by `K` |
| `group by K` | grouping by `K` |
| `take N`, `skip N` | `take(N)`, `skip(N)` |
| `distinct` | `unique()` |
| `join o in S on C` | the pairs of elements for which `C` holds |
| `count`, `sum E`, `min E`, `max E`, `mean E` | the reduction of that name |

In each row `.name` is `it.name`. The result is the lazy iterator the
pipeline yields; over a local collection it borrows that collection.

**Providers.** A source that is not iterable is a query source when its
type implements the query interface of `std.query`. The compiler gives the
provider the query as a value, with fields, bound names and captured locals
distinguished, and the query's type is the provider's result type. The
compiler knows no provider by name.

A source that declares the shape of its elements yields records of the
shape the query selects (§4.8b), lazily. A field the declared shape does
not have is a compile-time error. Nothing outside the program is read to
check a query.

**`Json`.** Over `std.json`'s `Json`, a clause may be a path (`.users`,
`.address.city`, `.items[0]`), a path applied to an array applies to each
element, and the query yields one `Json`:

| Situation | Result |
|---|---|
| A key an object does not have; an index past an array's end; a field of null | null |
| A field of a number, string or boolean; a key into an array; an index into an object | an error |

The query's type is `Result[Json, QueryError]`. An integer that a 64-bit
float cannot represent exactly is unchanged by a query that only passes it
along, and an operator that would change it is an error naming the value.

