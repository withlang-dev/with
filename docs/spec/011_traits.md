# 11. Traits

### 11.1 Definition and Implementation

```
trait Show:
    fn show(self: &Self) -> str

impl Show for Point:
    fn show(self: &Point) -> str: f"({self.x}, {self.y})"
```

**The impl's signature is the trait's (D140).** A method in an impl of a
trait may omit its parameter and return types; they are the trait's
declaration, instantiated for the impl (`Self` is the impl type). If
written, they must match it. `impl One for f64: fn one(): 1.0` is complete
under `trait One: fn one() -> Self`; `impl Scale for P: fn scale(k):
self.v * k` takes `k: i32` from `trait Scale: fn scale(self: &Self, k:
i32) -> i32`. A parameter of a function that is not a trait impl's method
always writes its type.

### 11.2 Generic Bounds

A parameter can have one shape bound (§4.3e), by itself or joined with
trait bounds using `+` in any order, inline or in a `where` clause.
`T: { name: str }` accepts a record with at least that visible field
of that exact type. All required fields belong to the same shape bound.
A bound does not narrow, consume or reorder its argument.

A trait bound requires the concrete type to implement the trait. A
shape bound requires the concrete type to supply the specified fields.
Both requirements are checked at instantiation, even for members the
body never uses. For a named type parameter, neither bound limits the
body to those members.
The body is checked with the concrete type and may use its other
visible fields and methods. An operation unavailable on that type
is an error in that instantiation.

Each parameter written `p: &{ name: str }` or `mut p: { name: str }`
introduces a separate implicit type parameter. The function is compiled
for each actual record type. As with `p: { name: str }` by value, only
the fields named in the shape are available through the parameter.
Access to any other field or method of the caller's record is an error
at the declaration, even if the function is never called. The diagnostic
suggests naming the type parameter, for example `[T: { name: str }]`
with `p: &T` or `mut p: T`.

Ordinary generic interface and trait-object rules apply. A function
value requires a concrete instantiation from its expected type. Its
generic body travels in the interface across packages. No such generic
function can be exported to C.

Generic type parameters may omit bounds entirely. Unbounded generics
are checked when they are instantiated with concrete types:

```
fn double[T](x: T): x + x
```

If `double(5)` is instantiated, the compiler checks that `i32`
supports `+`. If `double("hi")` is instantiated and the concrete
type does not support the required operator or method, the compiler
emits an error naming the concrete type, the unsupported operation,
and the instantiation:

```
error: unsupported operator '+' for type 'str' in instantiation of 'double__str'
```

An uninstantiated generic body is never compiled. Operations that
depend on a concrete type are checked only at instantiation. Checks
that depend on the declaration alone still apply.

Explicit bounds remain available as optional contracts:

```
fn debug[T: Show + Clone](x: &T):
    print(f"{x.show()} and {x.clone().show()}")
```

Explicit bounds can clarify the public API contract and give callers
more specific diagnostics. They are optional when the body already
makes the requirement clear.

### 11.2a `where` Clauses

Trait bounds may also be specified with `where` clauses, placed after the
function signature, type definition, or impl header:

```
fn display[T](x: T) where T: Printable:
    print(x.to_string())

fn multi[T](x: T) where T: Show, T: Clone:
    print(f"{x.show()} and {x.clone().show()}")
```

`where` clauses are equivalent to inline bounds (`T: Trait` in the generic
parameter list) when present, but neither form is required. Generic
functions and types may omit both inline bounds and `where` clauses
and rely on instantiation-time checking instead. When bounds are
written, `where` clauses scale better when there are many constraints:

```
fn merge[A, B, C](a: A, b: B) -> C
    where A: Serialize, B: Serialize, C: Deserialize + Default:
    ...
```

`where` clauses may appear on functions, type declarations, `impl` blocks, and
`extend` blocks:

```
type Wrapper[T] where T: Eq { inner: T }

impl Showable for Pair where Pair: Describable:
    fn show(self: &Self) -> str: self.describe()

extend[T] Iter[T]:
    move fn sum() -> Materialized[T] where Materialized[T]: Default: ...
```

Each `where` constraint's subject is a type parameter `T` in scope, a concrete
type in scope (such as `where Pair: Describable`), or the built-in unary type
operator `Materialized[T]` (§3.8b) applied to a type parameter `T` in scope,
and its right-hand side names one or more known traits (joined by `+`,
introducing no new type parameters). Parameterized trait bounds — whether
written inline (`C: Trait[Args...]`) or in a `where` clause (`where C:
Trait[Args...]`), including on a method's own type parameter inside a generic
`impl` or `extend` block — may use any type expression formed from types and
type parameters in scope and `Materialized[...]` as trait arguments (for
example, `C: MyFromIter[Materialized[T]]`). Unknown types, type parameters, or
traits in either the subject or any trait argument produce compile errors. All
inline and `where` bounds — including `where Materialized[T]: Trait` and all
substituted trait arguments of parameterized trait bounds — are checked eagerly
at every call or instantiation site after substituting type parameters and
evaluating `Materialized[...]`, never by trait name alone and never deferred to
body monomorphization.

### 11.2b Explicit Type Arguments at Calls and Bare-Constructor Completion

A call to a generic function, method, or pipeline stage (`f[A...](...)`,
`x.m[A...](...)`, `x |> m[A...](...)`, or `x |> m[A...]`) may supply explicit
type arguments for the callee's **result-only type parameters** — those type
parameters declared on the function or method that are not determined by the
receiver, the value arguments, or their trait bounds — matched positionally in
declaration order:

```
fn convert[T, C: FromVal[T]](x: T) -> C:
    C.wrap(x)

fn into_coll[T, I: Iter[T], C: MyFromIter[T]](src: I) -> C:
    C.my_from_iter(src)

let a = convert[Boxed[i32]](42i32)              // T = i32, C = Boxed[i32]
let b = into_coll[Ring[i32]](xs.into_iter())    // T = i32, I = ListIntoIter[i32], C = Ring[i32]
let c = world |> query[Position, Velocity]()    // binds both result-only parameters
```

When every type parameter of the callee is determined by the call's operands
(for example, `id[i32](42)` on `fn id[T](x: T) -> T`), explicit type arguments
are rejected: With infers operand-determined type parameters without ceremony.
Supplying the wrong number of explicit type arguments for the callee's
result-only type parameters is a compile error. Individual APIs may also forbid
explicit type arguments where the language provides another canonical spelling
(notably `str.parse`, §15.5).

**Bare-constructor completion:** In an explicit type argument at a call (free
call, method call, or pipeline stage), the caller may name a generic type
constructor `Target` without its type arguments (for example, `convert[Boxed](42)`,
`into_coll[Ring](xs)`, `xs.to[Ring]()`, or `xs |> collect[List]()`) whenever
the corresponding type parameter `P` carries a parameterized trait bound
`P: Trait[Args...]` (inline or in a `where` clause):

1. **Bind operands first:** All operand-determined type parameters (from the
   receiver, value arguments, and their trait bounds) and any concrete explicit
   type arguments at the same call are bound first, and every `Materialized[...]`
   expression inside `P`'s trait bounds is evaluated.
2. **Unify all `impl`s of the trait for that type:** Under coherence (§11.4),
   the compiler searches **all impls of `Trait` for `Target`** across the
   program (not merely those in import scope, so adding or removing a `use`
   never changes which type a call completes to) whose target type is an
   instantiation of `Target` (`Target[U_1, ..., U_m]`, concrete or generic) and
   unifies each `impl` header's `Trait[ImplArgs...]` against the substituted
   `Trait[Args...]`. If `P` carries multiple parameterized trait bounds, the
   selected `impl`s must agree on `Target`'s type arguments.
3. **Unique complete solution:** Exactly one matching `impl` header is required,
   and it must determine every non-defaulted type parameter of `Target` (any
   trailing defaulted type parameter not fixed by the `impl` header takes its
   declared default).
4. **Eager bound checking:** The completed concrete type `Target[T_1, ..., T_m]`
   is substituted for `P`, and every inline and `where` bound on the matched
   `impl` as well as on the callee is checked eagerly at the call site.

```
extend[T] Iter[T]:
    pub move fn to[C: MyFromIter[Materialized[T]]]() -> C: ...

let boxed = convert[Boxed](42i32)  // Boxed completed to Boxed[i32] via impl[T] FromVal[T] for Boxed[T]
let ring = xs.to[Ring]()           // Ring completed to Ring[i32] via impl[E] MyFromIter[E] for Ring[E]
let views = into_coll[Ring](xs)    // Ring completed to Ring[&i32] via impl[E] MyFromIter[E] for Ring[E]
```

**Where bare-constructor completion is NOT permitted:** Bare generic type
constructors without type arguments are permitted **only** in explicit type
arguments at a call (above) and in collection-literal binding annotations
(`let w: List = [1, 2, 3]`, §4.3c rule 1). They are rejected in every other
type position: general `let`/`var`/`const`/`global` type annotations, struct
and enum field declarations, function and method parameter and return
signatures, `impl` and `extend` headers, `as` casts, and nested inside another
type argument (`f[Option[List]]()`).

**Failure cases:** All four failure modes are rejected eagerly at the call site:

1. **`P` carries no parameterized trait bound** (for example, `fn make[C]() -> C`
   called as `make[List]()`):
   ```
   error: cannot complete bare generic type constructor 'List' for type parameter 'C': 'C' has no parameterized trait bound to determine its type arguments
     = help: specify full type arguments (e.g. 'List[T]') or constrain 'C' with a parameterized trait bound
   ```
2. **No matching `impl` header** (for example, `convert[PairBox](42i32)` where
   `PairBox` implements `FromVal[(K, V)]`, not `FromVal[i32]`):
   ```
   error: cannot complete bare generic type constructor 'PairBox' for bound 'C: FromVal[i32]': no matching 'impl FromVal[i32] for PairBox[...]' found
     = note: available implementation: impl[K, V] FromVal[(K, V)] for PairBox[K, V]
   ```
3. **Multiple matching `impl` headers (ambiguous completion)** (for example,
   `impl Convert[i32] for Wrap[i32]` and `impl Convert[i32] for Wrap[f64]` both
   match `Convert[i32]`):
   ```
   error: ambiguous bare generic type constructor 'Wrap' for bound 'C: Convert[i32]': multiple matching implementations found
     = note: candidate 1: impl Convert[i32] for Wrap[i32]
     = note: candidate 2: impl Convert[i32] for Wrap[f64]
     = help: specify full type arguments explicitly (e.g. 'Wrap[i32]')
   ```
4. **Unconstrained type parameter on `Target`** (for example,
   `impl[T, Tag] FromVal[T] for TaggedBox[T, Tag]` leaves `Tag` undetermined
   when unified against `FromVal[i32]`):
   ```
   error: cannot complete bare generic type constructor 'TaggedBox' for bound 'C: FromVal[i32]': type parameter 'Tag' is not determined by 'impl[T, Tag] FromVal[T] for TaggedBox[T, Tag]'
     = help: specify full type arguments explicitly (e.g. 'TaggedBox[...]')
   ```

### 11.3 Static Dispatch by Default

Trait calls are monomorphized. Dynamic dispatch via explicit `dyn Trait`.

**Object safety:** A trait can be used as `dyn Trait` only if all
its methods are **object-safe**. A method is object-safe if:

1. It uses an explicit object-safe receiver mode: `self: &Self` or
   `mut self: Self`, OR
2. It uses `move self: Self` and the trait specifies `Self: Sized` —
   but `dyn Trait` is unsized, so consuming receiver methods are
   excluded from the vtable.

```
trait Drawable:
    fn draw(self: &Self)        // OK: &Self, object-safe
    fn name(self: &Self) -> str // OK: &Self, object-safe

trait Consumable:
    fn consume(move self: Self) // consuming receiver: NOT object-safe

let d: &dyn Drawable = &circle    // OK: all methods are object-safe
let c: &dyn Consumable = &item    // ERROR: consume() takes self by value
```

A parameter cannot take a bare `dyn Trait` by value. Use `&dyn Trait` to
borrow an object or `Box[dyn Trait]` to transfer ownership. Typed downcast
patterns over borrowed trait objects are defined in §9.7.

**Consuming `self` behind `Box`:** To call a consuming method through
a trait object, wrap it in `Box[dyn Trait]`. The compiler generates
a shim that moves the value out of the box (which has a known
pointer size):

```
trait Builder:
    fn build(move self: Self) -> Config // consuming receiver
    fn preview(self: &Self) -> str     // by-reference

// Box[dyn Builder] can call build() via a generated shim:
let b: Box[dyn Builder] = Box.new(MyBuilder { ... })
let cfg = b.build()    // moves value out of box, calls build
```

Traits with generic methods (where the generic is not `Self`) are
not object-safe, because the vtable cannot contain entries for all
possible monomorphizations.

### 11.4 Coherence (Orphan Rules)

Shapes and tuples are non-nominal even through aliases. Either may
be extended under the ordinary import and ambiguity rules or implement
a trait in that trait's defining package. Implementations belong to the
underlying type. Aliases grant no independent implementation, locality,
inherent methods or custom `Drop`. When an operation requires a nominal
type, the diagnostic for a shape alias suggests removing the `=` to
declare a record.

A trait implementation `impl ... Trait for Target` is permitted only if
`Trait` is defined in the current package or `Target` is local to the current
package (`E1101`). This ensures global coherence across packages.

**Trait implementations for view types (`&T`):** A trait may be implemented
for a shared view type `&T` (for example, `impl[T] IntoIter[&T] for &List[T]`
or `impl[T] IntoIter[&T] for &MyBag[T]`). `impl Drop` for any view type `&T`
is forbidden (`E1201` — a view owns nothing and is always `Copy`). Inherent
`impl &T:` blocks are not permitted: non-move `fn` methods declared on `T`
already take `self: &T`, and view-specific implementations are written as
`impl Trait for &T` or `extend` blocks.

**Orphan rule for nominal, generic, and view targets (`E1101`):**

- For a nominal or generic-instance target (`Foo`, `Foo[T]`), the target is
  local iff its outermost nominal type constructor (`Foo`) is defined in the
  current package. Type arguments do not confer locality (`List[LocalType]`
  is foreign outside `List`'s package).
- For a view target (`&T`, including generic views such as `&List[T]` or
  `&Map[K, V]` and nested views such as `&&T` or `&Option[T]`), peel all
  leading `&` layers to obtain the viewed type and take its outermost nominal
  type constructor (the **underlying nominal type**: `List` for `&List[T]`,
  `Map` for `&Map[K, V]`, `T` for `&&T`, `Option` for `&Option[T]`). The
  view target is local iff that underlying nominal type is defined in the
  current package. Thus every library author may implement a foreign trait
  (such as `IntoIter`) for `&MyType` or `&MyColl[T]` in `MyType`/`MyColl`'s
  defining package, while `impl ForeignTrait for &Option[MyType]` is rejected
  (`E1101`) because `Option` is foreign.
- A blanket implementation whose peeled target is a bare type parameter —
  whether `impl[T] Trait for T` or a blanket view impl `impl[T] Trait for &T`
  (or `&&T`) — has no local nominal type and is permitted **only in `Trait`'s
  defining package** (`E1101` otherwise).
- Built-in non-nominal types (primitives, tuples, arrays, slices, functions)
  have no local nominal type outside the standard library.

**Method resolution by `self`-parameter type (including view receivers):**
For a method call `v.m(...)` whose receiver has type `R`, form the deref
chain `R_0 = R`, `R_1 = *R_0`, `R_2 = *R_1`, … (§3.7). At each deref step
`R_k` (starting from `R_0 = R`), method lookup matches candidates by their
`self`-parameter type in order before advancing to `R_{k+1}`:

1. **Exact `self: R_k`** (zero auto-ref, zero auto-deref): matches any
   `move fn m()` declared for `R_k` (trait impl or extension on `R_k`) and,
   when `R_k = &U`, any non-move `fn m()` declared on `U` (whose `self`
   parameter is `&U = R_k`; similarly `mut fn m()` on `U` for a mutable
   receiver place). In particular, when `R_k = &&T` (as inside
   `fn clone_out[V: Clone](value: &V) -> V: value.clone()` instantiated with
   `V = &File`), `&T`'s built-in `Clone` implementation (`fn clone(self: &&T)
   -> &T`) has exact `self: &&T` and matches here at Step 1, returning `&T`.
2. **Auto-ref `self: &R_k`**: matches **only** non-move `fn m()` declared for
   `R_k`, with two explicit exclusions:
   - Dot-method syntax at Step 2 does **not** reach `&T`'s built-in `Clone`
     implementation by auto-ref. Built-in `Clone` on `&T` satisfies generic
     `V: Clone` bounds (`fn clone_out[V: Clone](value: &V) -> V: value.clone()`
     works for both `V = List[str]` and `V = &File`), while calling `f.clone()`
     on a concrete `f: &File` where `File` is not `Clone` remains a compile
     error — never silently returning another view where the programmer asked
     for a copy.
   - A `move fn m()` declared for `&R_k` is **not** reached by auto-ref from an
     owned receiver `R_k`: calling `bag.into_iter()` on an owned `bag` whose
     type has only a view impl (`impl IntoIter for &MyBag`) is a compile error
     naming `(&bag).into_iter()`, never a silent observation.
3. **Auto-mut-ref `self: &mut R_k`**: matches any `mut fn m()` declared for
   `R_k` when the receiver is a mutable place.

When multiple candidates match at the same step with the same `self` type
(for example, a non-move `fn m()` on `T` and a `move fn m()` on `&T`, both
having exact `self: &T`), they rank by the ordinary precedence rules below:
an inherent method of `T` wins over any trait impl or extension; a trait impl
method wins over any external extension; two trait impls of equal rank are a
**compile-time ambiguity error** disambiguated by `Trait.m(v)` (D169); and
two extensions follow §18.2 scope-tier precedence. Consequently, on
`r: &List[str]`, `r.clone()` resolves to `List[str].clone` (`self: &List[str]`,
Step 1) returning `List[str]`; on `f: &File` (where `File` is not `Clone`),
`f.clone()` is a compile error (Step 2 excludes built-in `Clone for &T`), while
`clone_out(&f)` inside `fn clone_out[V: Clone](value: &V) -> V` resolves
`value.clone()` on `&&File` at Step 1 returning `&File`; on `r: &List[str]`,
`r.into_iter()` resolves to `(&List[str]).into_iter` (`move fn`,
`self: &List[str]`, Step 1) returning `ListIter[str]` rather than dereferencing
to `List[str].into_iter` (`self: List[str]`, `R_1`); and on an owned `bag: MyBag`
with only `impl IntoIter for &MyBag`, `bag.into_iter()` is a compile error
naming `(&bag).into_iter()`.

**Built-in forwarded traits for `&T` participate in coherence:** The standard
observing traits automatically forwarded through shared views `&T` (§11.7) —
together with `&T`'s built-in `Copy` and `Clone` implementations —
participate in coherence as blanket implementations belonging to
`std.traits`. Any explicit `impl` of those traits for any view type `&T`
(concrete, generic, or blanket, in any package) overlaps the built-in
implementation and is rejected as a coherence error (`E1201`).

**General overlap checking across packages (`E1201`):** No two
implementations of the same trait may overlap anywhere in a program. Overlap
checking runs across all packages in the program (including `std` and the
built-in forwarded view implementations) and checks **all pairwise
combinations** of:

1. concrete impls (`impl Trait for Foo`, `impl Trait for List[i32]`),
2. generic-instance impls (`impl[T] Trait for List[T]`),
3. view impls (`impl Trait for &Foo`, `impl[T] Trait for &List[T]`,
   `impl[T] Trait for &&Foo`, `impl[T] Trait for &T`), and
4. blanket impls (`impl[T: Bound] Trait for T`).

Two implementations of the same trait are disjoint only when their target
types (and, for parameterized traits, trait arguments) cannot unify — for
example, `List[T]` and `&List[T]` are disjoint because a nominal type never
unifies with a view type — or when the target of one is a concrete/nominal
(or view-of-nominal) type whose closed set of trait implementations under
the orphan rule provably excludes a required bound of the other (for example,
`impl[T] IntoIter[&T] for &MyColl[T]` is disjoint from `impl[T, I: Iter[T]]
IntoIter[T] for I` because `&MyColl[T]` does not implement `Iter`, and no
downstream package may add `impl Iter for &MyColl[T]`).

**No specialization, no negative trait bounds, no impl priorities.** Any pair
of implementations that cannot be shown disjoint under the rules above is
rejected with `E1201`. In particular, two blanket implementations whose
target types unify (such as `for I` and `for &C`, which unify at `I = &C`)
overlap and are rejected even when they carry different positive trait
bounds.

**Extension block coherence:** `extend` blocks (§9.5) follow similar
rules to prevent method conflicts across packages:

- You may `extend` any concrete type or any trait in scope (`extend[T]
  Iter[T]:`) with new methods; orphan rules do not restrict `extend` blocks
  because extensions are lexically scoped by import and do not establish trait
  conformance. In an extension of a trait, `Self` denotes the concrete
  implementing type at each call site (§9.5); because `Self` is unknown behind
  an erased trait object, an extension method of a trait cannot be called on
  `dyn Trait`.
- Inherent methods of a concrete type (methods in `impl Type:` or in an `extend
  Type:` declared in `Type`'s own module) and the type's own trait `impl`
  methods **always win** over every external extension — both concrete-type
  extensions and trait extensions (`extend[..] Trait[..]:`). Extension methods
  **never shadow** inherent methods.
- Extension methods are resolved strictly by scope: only extensions declared in
  the current module, explicitly imported modules (`use`), or the active prelude
  are candidates. Ambient standard-library fallback (§18.2 tier 5) never brings
  extension methods into scope (for example, `std.random`'s `shuffled` on
  `Iter[T]` requires `use std.random`).
- Among visible extensions matching a receiver type (whether extending the
  concrete type or a trait it implements), precedence follows the scope tiers of
  §18.2: **current module > explicit `use` imports > prelude**. Adding a new
  extension method to the prelude therefore never breaks or rebinds an existing
  local or explicitly imported extension of the same name.
- If two or more visible extensions in the **same** winning tier provide the
  same method name for a receiver (for example, two explicitly imported packages
  `use slug` and `use url` both extending `str` or `Iter[T]` with `tag`, or two
  same-tier trait extensions on traits the receiver implements), calling that
  method is a **compile error** (ambiguous). The caller disambiguates using
  qualified call syntax: `pkg_a.method_name(value, ...)` (or the module's
  self-name, §18.1, or `std.mod.method_name(value, ...)` for a shadowed prelude
  extension).

```
// In package `slug`:
extend str:
    fn to_slug(self: &Self) -> str: ...

// In package `url`:
extend str:
    fn to_slug(self: &Self) -> str: ...

// In user code:
use slug
use url
let s = "hello"
s.to_slug()               // ERROR: ambiguous — slug.to_slug or url.to_slug?
slug.to_slug(&s)          // OK: fully qualified
```

**Trait-qualified calls.** When two traits of equal rank give a type a
method of one name, a bare call of it is a **compile error** (ambiguous).
The caller names the trait the way it names an extension's package:
`Trait.method(args)`. An instance method takes its receiver as the first
argument, passed as the method's receiver mode states. A static method
takes `Self` from the type its use demands; a call with no such demand is
a compile error.

```
trait Unit1:
    fn one() -> Self
trait Unit2:
    fn one() -> Self
impl Unit1 for f64:
    fn one(): 1.0
impl Unit2 for f64:
    fn one(): 2.0

f64.one()                  // ERROR: ambiguous — Unit1.one or Unit2.one?
let a: f64 = Unit1.one()   // OK: Self is f64, from the use
print(Unit1.one())         // ERROR: nothing demands Self
Name1.name(p)              // OK: the receiver is the first argument
```

### 11.5 Async Methods in Traits

Async methods in traits are permitted and require no special rules.

```
trait DataSource:
    async fn fetch(self: &Self, id: i32) -> Result[Data, Error]
```

Because `async fn fetch(...) -> T` is equivalent to
`fn fetch(...) -> Task[T]`, the trait signature is simply a method
returning `Task[T]`. No boxing, no GATs, no special async trait
machinery.

**Trait objects with async methods:**

```
let svc: &dyn DataSource = &remote_db
let task = svc.fetch(42)     // dynamic dispatch, returns Task[Data]
let data = task.await
```

This works because:

1. `Task[T]` is a concrete, fixed-size type (an opaque handle).
2. The vtable entry for `fetch` returns `Task[T]` like any other
   return value.
3. No boxing of the return value is needed — `Task[T]` is already
   a handle to a heap-allocated fiber.

**Formal rule:** Async methods are methods returning `Task[T]`. No
special trait rules, object safety constraints, or dynamic dispatch
restrictions apply beyond those that apply to any method returning a
concrete type.

### 11.6 Feature Scope (v1.0)

Supported: generic type parameters, optional bounds, multiple bounds,
default methods (including generic default methods), async methods in traits,
parameterized trait bounds and `where` clauses (including unary
`where Materialized[T]: Trait` and `Materialized[T]` inside trait bound
arguments, checked eagerly with all substituted trait arguments at
call/instantiation sites), explicit result-only call type arguments with
bare-constructor completion (§11.2b), constrained trait extensions
(`extend[T] Trait[T]:`), blanket impls, associated types (with bounds and
single-hop projections), view-type impls, sealed traits.

Not supported in v1.0: multi-hop associated type projections (`T.A.B`),
associated type equality constraints (`T: Trait[Assoc = U]`), `dyn Trait`
over traits with unconstrained associated types, arbitrary compound type
expressions on the left-hand side of `where` clauses (beyond bare `T`,
concrete types, and unary `Materialized[T]`), higher-kinded types, lifetime
parameters on traits, specialization, negative trait bounds, impl priorities.

**Associated types:** Traits may declare associated types with optional
trait bounds (including parameterized trait bounds such as `type Iter: Iter[T]`)
and optional defaults (`type Item = i32`). Every `impl` of the trait
(concrete, generic, or blanket) must bind every required associated type, and
the bound type must satisfy every declared bound on that associated type.
Missing required associated types and bound violations are compile errors.

```
trait IntoIter[T]:
    type Iter: Iter[T]
    move fn into_iter() -> Self.Iter

impl[T] IntoIter[T] for List[T]:
    type Iter = ListIntoIter[T]
    move fn into_iter() -> ListIntoIter[T]: ListIntoIter { list: self }
```

**Associated type projections (single-hop):**

- `Self.Assoc` is permitted in trait method signatures, default method bodies,
  and impl method signatures and bodies; it resolves to the impl's binding for
  `Assoc`.
- `T.Assoc` is permitted for any generic type parameter `T` constrained by a
  trait declaring `Assoc` (via an inline bound or `where` clause), in generic
  function signatures and bodies, generic `impl` headers and bodies, and
  generic `type` and `enum` field declarations:

```
pub type Flattened[C, U, I] where C: IntoIter[U], I: Iter[C] {
    inner: I,
    pending: Option[C.Iter],
}
```

- If `T` is constrained by two distinct traits in scope that both declare an
  associated type named `Assoc`, bare `T.Assoc` is ambiguous and rejected.
- **One owner per fact (D65, Law 3):** Semantic analysis owns associated-type
  binding lookup, bound checking, and projection normalization. Every concrete
  instantiation records Sema's resolved types; MIR lowering and codegen
  consume those resolved types directly and never re-derive a projection or
  substitute a placeholder/default type.

**Sealed traits:** The `@[sealed]` attribute restricts a trait so that only
the defining module can implement it:

```
@[sealed]
trait Node:
    fn eval(self: &Self) -> i32

impl Node for Literal: ...    // OK: same module
impl Node for BinOp: ...      // OK: same module
// impl Node for External: ... // ERROR: cannot implement sealed trait
```

Sealed traits guarantee a closed set of implementors, enabling optimizations
and exhaustive reasoning. Implementors outside the defining module produce
a compile error.

**Blanket impls:** A blanket impl provides a trait implementation for all types
satisfying a bound:

```
impl[T: Display] Printable for T:
    fn print(self: &Self): print(self.display())
```

Blanket impls are subject to the orphan rule (`E1101`) and general
cross-package overlap checking (`E1201`) against all other impls (§11.4),
with no specialization, negative trait bounds, or priorities.

### 11.7 Syntax Traits

Certain traits, when implemented, unlock participation in language
syntax. This is a deliberate design pattern: library types opt into
language constructs by implementing a known trait. The set of syntax
traits is **fixed and closed** — users cannot define new syntax hooks.
Arithmetic operators are the main exception: they use fixed method names
on the concrete type (`add`, `sub`, `mul`, `div`, `matmul`, `neg`).
Comparison is one primitive per family: `Eq.eq(self: &Self, other: &Self)
-> bool` backs `==` and `!=`, and `Ord.cmp(self: &Self, other: &Self) ->
i32` backs `<`, `<=`, `>`, and `>=` (negative, zero, or positive as the
receiver orders before, with, or after `other`). A type may additionally
define the fixed-name methods `ne`, `lt`, `le`, `gt`, `ge` as overrides;
when present, the override is selected for its operator. Both operands are
observed, never consumed: `a < b` compares the values `a` and `b` name,
whether they are owned or views, and a view of a type with neither
primitive is a compile error, never an address comparison — only raw
pointers order by address (§16). The prelude traits `Add`, `Sub`, `Mul`,
`Div`, `MatMul`, `Neg`, `Eq`, and `Ord` remain available for explicit
bounds and documentation, but an unbounded generic does not need to name
them.

**Forwarded observing traits on `&T`:** The five observing traits **`Eq`,
`Ord`, `Key`, `Display`, and `Debug`** (and no other traits) are
automatically forwarded through shared views `&T` to the pointee `T` (so `&T`
satisfies them iff `T` does, preserving value equality, ordering, hashing,
and formatting). This single list is owned in one place in Sema (Law 3, D65),
and these five forwarded implementations participate in coherence (§11.4,
`E1201`).

| Trait | Unlocks | Syntax |
|-------|---------|--------|
| `Iter[T]` | `for` loops | `for x in expr:` |
| `IntoIter[T]` | Implicit & explicit iteration | `for x in expr:`, `|>`, `expr.adapter(...)`, `Iter`-constrained arguments, `expr.into_iter()` |
| `Contains[T]` | Membership test | `x in collection`, `x not in collection` |
| `IndexGet[I, O]` | Subscript read | `expr[index]` |
| `IndexPlace[I, O]` | Subscript read/write (place) | `expr[index] = val` |
| `MultiIndex[O]` | Generalized subscript read | `expr[i, j]`, `expr[1:4, :, ...]` |
| `MultiIndexMut[V]` | Generalized subscript write | `expr[i, j] = val`, `expr[:, 0] = val` |
| `Try[T, E]` | `?` operator | `expr?` |
| `Drop` | Destructor | automatic at scope exit |

**Element access observes; `remove` transfers (D27).** A subscript read
`xs[i]` on a collection denotes the element *place*: reading it yields a
view (`&T`) of collection-owned storage, and writing through it (when the
base place is mutable) mutates the element via `IndexPlace`, including
receiver chains such as `xs[i].tags.push(v)`. A positional collection
has one spelling for element access, `xs[i]`; it has no positional `get`
(D71). Out-of-range positional access panics — for positional access,
absence is a bug, not a value, so no `Option` appears. (Keyed maps differ:
absence is normal there, so `get` returns `Option[&V]` per D22.) The
ownership-transfer operation is `remove(i) -> T`. `first()` and `last()`
(§13.3, D117) do return an `Option`: "is there a first element?" has a
normal answer of no, while an out-of-range index is a bug. That is the
distinction this rule draws, and why Rust keeps `first()` beside `[0]`.

An element view follows the contextual rules of §3.8 and D22: when
`T: Copy`, an owned-value demand materializes an independent copy; when
`T` is not `Copy`, an owned demand is rejected (D22 §13.6) — borrow the
element, clone it, or remove it from the collection. These semantics are
uniform across `List`, fixed arrays, slices, and user types implementing
`IndexGet`/`IndexPlace`.

**Examples:**

```
// A matrix type that supports m[(row, col)] syntax
type Matrix { data: List[f64], rows: usize, cols: usize }

impl IndexGet[(usize, usize), &f64] for Matrix:
    fn get(self: &Self, (r, c): (usize, usize)) -> &f64:
        &self.data[r * self.cols + c]

let m = Matrix.new(3, 3)
let val = m[(1, 2)]    // calls Matrix.get
```

**Generalized indexing:**

The `[]` syntax also supports comma-separated multi-dimensional
indices, slice notation, ellipsis, and `newaxis`:

```
let pixel = image[10, 20, 0]
let rows = image[2:5, :]
let flipped = image[::-1]
let channel0 = image[..., 0]
let batched = image[newaxis, :]
image[2:5, :] = 0.0
```

The compiler evaluates each component left-to-right and lowers the
list into a standard sequence of `IndexSpec` values with four forms:
scalar, slice, ellipsis, and new-axis insertion. `...` may appear at
most once in a single index list. The meaning of those specs is owned
by the receiving type's `MultiIndex` / `MultiIndexMut`
implementation. Standard library tensor and array-view types interpret
negative scalar indices and slice bounds relative to the end of the
indexed dimension.

The standard library exposes `IndexSpec` as the carrier for those
components:

```
IndexSpec.Scalar(expr)
IndexSpec.Slice(start?, stop?, step?)
IndexSpec.Ellipsis
IndexSpec.NewAxis
```

```
// A parser result that supports ? propagation
enum ParseResult[T]:
    ParseOk(T, remaining: str)
    ParseErr(msg: str, pos: usize)

impl[T] Try[T, ParseError] for ParseResult[T]:
    move fn branch() -> ControlFlow[ParseError, T]:
        match self:
            ParseOk(v, _) => ControlFlow.Continue(v)
            ParseErr(m, p) => ControlFlow.Break(ParseError { msg: m, pos: p })
    fn from_break(err: ParseError) -> Self:
        ParseErr(err.msg, err.pos)

// Now ? works naturally in parser combinators:
fn parse_pair(input: &str) -> ParseResult[(Expr, Expr)]:
    let left = parse_expr(input)?
    let right = parse_expr(left.remaining)?
    ParseOk((left.value, right.value), right.remaining)
```

**Design constraints:**

1. The set of syntax traits is defined by the language. Users cannot
   add new syntax hooks.
2. Resolution is always static. No implicit conversions, no fallback
   chains, no dynamic dispatch (unless the user explicitly writes
   `dyn Trait`).
3. The compiler knows at compile time exactly which trait
   implementation or concrete method resolution controls each
   syntactic form.
4. Pattern matching extensibility (Scala-style `unapply`) is **not
   included** in v1.0. It introduces hidden runtime behavior into
   match resolution and conflicts with exhaustiveness checking. This
   may be revisited in a future version.

**Arithmetic and comparison operator methods:**

Arithmetic operators use fixed method names on the concrete type:

| Operator | Method |
|----------|--------|
| `+` | `add` |
| `-` | `sub` |
| `*` | `mul` |
| `/` | `div` |
| `@` | `matmul` |
| unary `-` | `neg` |

Comparison operators derive from one primitive per family; a fixed-name
method, when defined, overrides the derivation for its operator:

| Operator | Derived from | Override |
|----------|--------------|----------|
| `==` | `eq(&other)` | — |
| `!=` | `not eq(&other)` | `ne` |
| `<` | `cmp(&other) < 0` | `lt` |
| `<=` | `cmp(&other) <= 0` | `le` |
| `>` | `cmp(&other) > 0` | `gt` |
| `>=` | `cmp(&other) >= 0` | `ge` |

```
trait Eq:
    fn eq(self: &Self, other: &Self) -> bool

trait Ord:
    fn cmp(self: &Self, other: &Self) -> i32
```

**Keys (D96).** A type is a *key*, a `HashMap` key or a `HashSet` element,
when its `==` is structural and no part of it is a float: the integers,
`bool`, `str`, raw pointers (`*const T`, `*mut T`, and `extern "C" fn`),
and tuples, fixed arrays, `List`, `Option`, `Result`, `Box` and declared
types whose parts are keys. Every key implements `Key`, which is the bound
a generic container states (`K: Key`). A float part is refused as a key;
the error names `std`'s `TotalF64`, a float with a total order. A With
callable type (`fn(A) -> R`, §12.4) has no equality, ordering, or `Key`
(neither directly nor as a part of a composite key). The map owns its keys
and nothing else can mutate one while it is inside, so a `List` is as good
a key as an integer.

`std.TotalF64` (and `TotalF32`) wraps a float as a key. Its `==` is
numeric with two changes: every NaN equals every NaN, and `-0.0` equals
`0.0`. Its order is the float order with NaN above every number.
`TotalF64(x)` wraps, and `.value` unwraps.

A key is hashed by the compiler, structurally and consistently with `==`,
with a hash seeded once per process from the runtime's randomness
capability. No program writes a hash. The seed is the default for every
key type; a map or set whose keys are integer IDs the program itself
minted — a counter's output, which nothing outside the process chooses —
may name the unseeded hasher where it is declared, as a type argument:
`HashMap[K, V, Minted]`, `HashSet[T, Minted]` (D196). `Minted` is a
multiply-mix, never the identity; it is refused over a key that is not an
integer, and the choice never follows the key's type, since a key the
program received (parsed, read from a socket) is the case the seed exists
for. Iteration order is insertion order whatever the hasher, so the choice
changes no output. A type whose equality is about one
part of its value states that part once, as its key projection:

```
impl Key for Tag:
    fn key(): self.name.to_lower()
```

`key` observes its receiver and returns a key, of the type its body gives.
For a type with a projection, `a == b` is `a.key() == b.key()` and its hash
is its key's, so the two cannot disagree; such a type does not also declare
`eq`. A type that declares its own `eq` and no projection is not a key:
using it as one is an error that suggests `key()`. A container a library
writes over a generic key hashes it with `std.hash.hash_of(key: &K) -> u64`,
the hash the standard maps use.

The prelude also defines optional traits with matching names and
signatures for the arithmetic operators, for explicit bounds and
documentation:

```
trait Add[Rhs, Output]:
    fn add(self: Self, rhs: Rhs) -> Output

trait Sub[Rhs, Output]:
    fn sub(self: Self, rhs: Rhs) -> Output
trait Mul[Rhs, Output]:
    fn mul(self: Self, rhs: Rhs) -> Output
trait Div[Rhs, Output]:
    fn div(self: Self, rhs: Rhs) -> Output
trait MatMul[Rhs, Output]:
    fn matmul(self: Self, rhs: Rhs) -> Output
trait Neg[Output]:
    fn neg(self: Self) -> Output

enum ControlFlow[B, C]:
    Continue(C)
    Break(B)

trait Try[T, E]:
    fn branch(move self: Self) -> ControlFlow[E, T]
    fn from_break(value: E) -> Self
```

**The `Contains` trait:**

```
trait Contains[T]:
    fn contains(self: &Self, value: &T) -> bool
```

`x in collection` desugars to `collection.contains(&x)`.
`x not in collection` desugars to `not collection.contains(&x)`.

Standard library implementations:

| Type | `Contains[T]` for | Semantics |
|------|-------------------|-----------|
| `[T; N]` (array) | `T` where `T: Eq` | Linear scan |
| `[]T` (slice) | `T` where `T: Eq` | Linear scan |
| `List[T]` | `T` where `T: Eq` | Linear scan |
| `HashSet[T]` | `T` where `T: Key` | O(1) lookup |
| `HashMap[K, V]` | `K` where `K: Key` | Key existence |
| `BTreeSet[T]` | `T` where `T: Ord` | O(log n) lookup |
| `BTreeMap[K, V]` | `K` where `K: Ord` | Key existence |
| `Range[T]` (`a..b`) | `T` where `T: Ord` | `a <= x and x < b` |
| `RangeInclusive[T]` (`a..=b`) | `T` where `T: Ord` | `a <= x and x <= b` |
| `str` | `str` | Substring search |
| `str` | `char` | Character search |
| `String` | `str` | Substring search |
| `String` | `char` | Character search |

Maps test **key** containment, not value. This is consistent with
`for (k, v) in map` iterating keys. To test value containment:
`value in map.values()`.

User types can implement `Contains`:

```
type Whitelist { allowed: HashSet[str] }

impl Contains[str] for Whitelist:
    fn contains(self: &Self, value: &str) -> bool:
        value in self.allowed

if user.name in whitelist:
    grant_access()
```

**Operator desugaring:** For user-defined types, an operator method
serves only its own side: resolution selects the implementation whose
`Self` is the left operand type and whose right-hand-side parameter
matches the right operand type. A method is never run with the
operands swapped — a plain `fn sub(self, rhs: f64)` on `V` defines
`V - f64` and says nothing about `f64 - V`. The other order is the
left operand's operator, so it is written on the left operand's type;
a scalar's is an extension method (§9.5), as in Scala (D167):

```
extend f64:
    fn mul(self: &Self, v: &V) -> V: V { x: *self * v.x }

let w = 2.0 * v    // f64's mul: Self is the left operand
```

A primitive's operator methods answer only beside an operand of a
user-defined type; two primitives use the builtin operator. When both
orders exist as distinct implementations, each serves its own
expression; there is no ambiguity.

The one exception is `==` and `!=`: `Eq` is symmetric by contract,
so when the left operand's type provides no applicable `eq`, the
right operand type's implementation answers, called with the
operands exchanged. If both sides provide distinct applicable `eq`
implementations, the expression is ambiguous and rejected.

The selected operation desugars to a method call with
auto-referencing:

```
a + b      →  Add.add(&a, &b)
a @ b      →  MatMul.matmul(&a, &b)
-a         →  Neg.neg(&a)
a == b     →  Eq.eq(&a, &b)         // or Eq.eq(&b, &a) when only b's type defines eq
```

**Operator traits should take `&Self`, not `Self`.** If `add` takes
`Self` by value, then `a + b` moves both operands and `a + b + c`
fails because `a` was consumed. With auto-referencing, the pattern
is:

```
impl Vector:
    fn add(self: &Self, rhs: &Self) -> Self:
        Vector { x: self.x + rhs.x, y: self.y + rhs.y }

let d = a + b + c   // works: a, b, c are borrowed, not moved
```

For primitive types (`i32`, `f64`, etc.), operators are built-in
and do not go through trait dispatch.

### 11.8 Derive

`@[derive(...)]` generates trait implementations based on a type's
structure. The following traits may be derived:

| Trait | Condition | Behavior |
|-------|-----------|----------|
| `Copy` | Explicit opt-in only; all fields are `Copy`, no `Drop` | Bitwise copy |
| `Clone` | All fields are `Clone` | Field-by-field clone |
| `Default` | All fields are `Default` | Field-by-field default |
| `Eq` | All fields are `Eq` | Field-by-field equality |
| `Ord` | All fields are `Ord` | Lexicographic comparison; an enum's variants in declaration order, then their payloads |
| `Debug` | Always | "{TypeName} { field: value, ... }" |
| `Display` | Always (enums) | Variant name as string |

```
@[derive(Eq, Debug, Clone)]
type Point { x: f64, y: f64 }

@[derive(Eq, Debug)]
enum Role { Admin | Member | Guest }
```

**`@[derive(all)]`** derives every eligible trait the type
qualifies for:

```
@[derive(all)]
type Color { r: u8, g: u8, b: u8, a: u8 }
// Derives: Clone, Default, Eq, Ord, Debug
// (Copy is not derived: a struct of values is already a value, §4.3 D120)

@[derive(all)]
type User { name: str, email: str, age: i32 }
// Derives: Clone, Default, Eq, Debug
// (Copy is not derived: a struct of values is already a value, §4.3 D120)
// (NOT Ord — not all fields implement Ord by default)
```

Aggregate types (`type`, anonymous records, and `enum`) are
**non-`Copy` by default**, even when all fields are `Copy`.
`Copy` is part of the type's API surface and must be opted into
explicitly with `impl Copy for T` or equivalent declaration syntax
such as `type Pair: Copy { ... }`.

`@[derive(all)]` is conservative — it only derives traits where all
fields satisfy the trait's requirements, and it never implicitly opts
an aggregate type into `Copy`. If a field is added that doesn't
implement `Eq`, the type silently loses its derived `Eq`. This is by
design — no compile error, because `@[derive(all)]` means "whatever
you can."

For explicit control, list traits individually. `@[derive(Eq, Ord)]`
will produce a compile error if a field doesn't implement `Eq` or
`Ord`. `Hash` is not derived: a key is hashed by the compiler (§11.7).

**Structural types.** A tuple, a fixed array `[T; N]`, `Option[T]` and
`Result[T, E]` implement `Clone`, `Eq`, `Ord` and `Debug` when every element
type does, with the behavior `@[derive]` gives a declared type of the same
shape: element by element, in order; they are keys when every element type
is. A clone that panics partway
through drops the elements already cloned.

`@[derive(...)]` is implemented via comptime (§17.3). User-defined
derive targets (e.g., `@[derive(Serialize)]`) are supported through
comptime functions.

**`@[derive(Builder)]`** generates a builder struct with chaining
methods for every field. This eliminates the most common source of
builder boilerplate:

```
@[derive(Builder)]
type DatabaseConfig {
    host: str,
    port: i32 = 5432,
    max_connections: i32 = 10,
    timeout: Duration = Duration.secs(30),
    ssl: bool = false,
}

// Generates:
// type DatabaseConfigBuilder {
//     host: Option[str], port: Option[i32], ...
// }
// impl DatabaseConfigBuilder:
//     fn host(self: Self, val: str) -> Self: ...
//     fn port(self: Self, val: i32) -> Self: ...
//     fn build(self: Self) -> Result[DatabaseConfig, BuilderError]: ...
// impl DatabaseConfig:
//     fn builder -> DatabaseConfigBuilder: ...

// Usage:
let config = DatabaseConfig.builder()
    .host("localhost")
    .port(5433)
    .ssl(true)
    .build()?
```

Fields with default values are optional in the builder. Fields
without defaults are required — `.build()` returns an error if they
aren't set. This is checked at compile time when all `.field()`
calls are visible.

### 11.9 Debug Formatting (`:?`)

The `:?` format specifier in f-strings produces a programmer-facing
structural representation of a value. See §15.4.7 for full details.

```
type Point { x: i32, y: i32 }

let p = Point { x: 1, y: 2 }
print(f"{p:?}")    // prints "Point { x: 1, y: 2 }"
```

Debug formatting is generated inline by the compiler at compile time,
without runtime reflection. A type with an explicit `impl Debug` is
formatted by its `debug_str`, at top level and nested alike; every other
type uses the generated form (§15.4.7). For primitives, `:?` produces the
same output as default display, except that strings are quoted and
escaped.

---
