## Unreleased

### Iteration & `IntoIter[T]` (D273, §13.2a, §13.5, §9.6)

- **`IntoIter[T]` with associated `type Iter: Iter[T]` and blanket `Iter => IntoIter`:** `std.traits.IntoIter[T]` unifies consuming (`impl IntoIter[T] for Coll[T]`) and observing (`impl IntoIter[&T] for &Coll[T]`) iteration across all 17 standard collections and any user collection with zero compiler registration.
- **General `Iter`-constrained argument observation (amends D267):** Observing iteration via `(&arg).into_iter()` now applies to any `Iter`-constrained generic parameter of any call (free functions, inherent/trait/extension methods, and pipelines) without hardcoded library names; consuming `IntoIter` is never selected implicitly.
- **Uniform `for` plain-bits element binding (§13.5):** Observing `for` loops over `HashSet`, `BTreeMap`, `BTreeSet`, borrowed `&List`, and user collections yielding `&T` now bind plain-bits elements (`Copy` with no drop glue and carrying no view) by value (matching `List` and `HashMap`), while keeping `&str` and `&Resource` as views. Dereferencing a plain-bits `for` binding (`*x`) emits a targeted diagnostic suggesting removing `*`.

### Pre-1.0 Breaking Change — `fn iter()`-Only User Collections

Prior to this release, implicit iteration (`for`, `|>`, D266 method calls, and `Iter`-constrained arguments) discovered a user collection's observing iterator by duck-typed method-name lookup for `fn iter() -> It`. Implicit observing iteration is now uniformly trait-driven through `impl IntoIter for &Self` (§13.2a, §13.5), with no hidden `.iter()` fallback.

External pre-1.0 code that defines a custom collection with `fn iter()` but without `impl IntoIter for &MyColl` will fail to compile at implicit-iteration sites with a copy-pasteable 3-line fix:

```
error: cannot iterate over `MyBag[i32]`: `&MyBag[i32]` does not implement `IntoIter` (§13.2a, §13.5)
 --> src/main.with:24:14
24 |     for x in bag:
   |              ^^^
  = note: `MyBag[i32]` defines `fn iter() -> MyBagIter[i32]` (yielding `Iter[&i32]`), but implicit iteration uses `impl IntoIter for &Self` rather than looking up a method named `.iter()`
  = help: add an observing `IntoIter` implementation for `&MyBag`:
          impl[T] IntoIter[&T] for &MyBag[T]:
              type Iter = MyBagIter[T]
              move fn into_iter() -> MyBagIter[T]: self.iter()
```

Paste the 3-line `impl IntoIter` block (forwarding to `self.iter()`) beside your existing `impl MyBag`; no changes to `fn iter()` itself are required.
