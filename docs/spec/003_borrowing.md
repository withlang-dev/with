# 3. References and Borrowing

### 3.1 Reference Types

```
&T          shared (read-only) borrow
```

With has a single reference type: `&T`. There is no `&mut T` in safe
code. Mutation in place is a parameter mode, not a type: a `mut`
receiver or a `mut` parameter (§3.8a) grants the callee exclusive
access to the caller's place for the duration of the call. Mutation is
otherwise expressed through owned values, `with` scoped access, and
`IndexPlace` projections.

For unsafe FFI, raw pointers (`*const T`, `*mut T`) and address-of
(`&raw mut x`) provide mutable pointer semantics (§19).

A view of a constant (`&-1`, `&CONST`) is a view of an immutable static,
materialized once at the demanded type, with static lifetime; it is never a
temporary, so `opt ?? &-1` cannot dangle. A mutable view of a constant is an
error (D127).

### 3.2 Aliasing Rule

Active shared borrows (`&T`) of a place are invalidated when that
place is mutated. Mutation occurs through:

- Assignment to the place (`x = value`)
- Calling a `mut self` method on the place (`x.push(v)`), or passing
  the place to a `mut` parameter (§3.8a)
- Mutation through `with` scoped access or `IndexPlace` projection

Enforced at compile time via view-liveness analysis.

A `mut` receiver or `mut` parameter is **exclusive** for the duration
of the call: no other argument of the same call may retain access to
its place — a reference to it or one of its fields, an iterator or view
over it, a shared-representation value (`str`, slice) read from its
fields, or the same place passed to a second parameter of either mode.
Arguments to `mut` parameters naming structurally disjoint fields
(§3.6) are not the same place. Exclusivity begins at call activation
(§3.2a). Within a package, a `mut` call mutates the field paths the
callee's body writes (§3.6, D178); across packages it mutates the whole
place.

A closure passed in the same call may not capture a view of any place
that overlaps a `mut` receiver or `mut` argument, for reading or writing;
a callee that brackets work on it passes it to the closure
(`x.scope((s) => …)`) (D218).

### 3.2a Access Activation

A call proceeds in four steps:

1. Every argument expression is evaluated, left to right. A `mut`
   argument's place is not moved or copied by this step.
2. Each `mut` receiver or `mut` argument place is resolved. A place
   containing an index projection is resolved before step 1 begins.
   Any other place (a variable, a field path, or an auto-deref through
   an owning pointer, §3.7) is resolved after step 1 ends.
3. The exclusivity rules of §3.2 are checked against what step 1
   produced.
4. Exclusive access is activated and the callee is entered.

An argument's evaluation may therefore mutate a place that a `mut`
receiver or argument of the same call names, provided its result
retains no access to that place when the call begins:

```
pool.add_node(pool.make_node(kind))   // make_node runs, then add_node
state.child.update(state.reset())
// the reset happens first; the child updated is the one that exists afterward
```

An argument mutates a place if it assigns to it, calls a `mut` method on
it, or passes it to a `mut` parameter, directly or through any call in
the argument's expression, as determined from declared modes. An
argument that mutates a container read by an index projection of the
same call's `mut` place is an error naming both.

### 3.3 Second-Class Restriction

References are **ephemeral** (Section 5). They may appear as:

- Function parameters
- Local variable bindings
- Arguments to non-escaping closures
- Return values from functions (with ephemeral propagation; see 3.4)

References may NOT appear as:

- Struct or enum fields
- Elements of heap containers
- Captures of escaping closures
- Global or static storage

This restriction eliminates lifetime annotations entirely.

### 3.4 Returning References

A function may return a reference or a type containing a reference
(e.g., `Option[&T]`). The returned value is ephemeral: the caller may
bind it to a local and use it, but may not store it in a struct, place
it in a container, capture it in an escaping closure, or return it from
a function whose return type is not itself ephemeral.

A function whose declared return type is or contains an ephemeral type
is permitted. Both `fn foo -> StrView` and `fn bar -> Option[StrView]`
are legal. Any function that calls such a function and returns its
result must also have an ephemeral return type. This forms a chain:
ephemerality propagates upward through callers until a function
consumes the ephemeral value (by copying data out, converting to
owned, etc.) rather than returning it.

```
fn first(xs: &List[i32]) -> Option[&i32]:
    if xs.is_empty(): None else: Some(&xs[0])

fn caller(xs: &List[i32]):
    let r = first(xs)        // OK: ephemeral local binding
    match r:
        Some(v) => print(v) // OK: local use
        None    => ()

// OK: returns an ephemeral view into user
fn get_name(user: &User) -> StrView: &user.name

// OK: chains ephemeral through caller
fn non_empty_name(user: &User) -> Option[StrView]:
    let s: StrView = get_name(user)
    if s.is_empty(): None else: Some(s)

// OK: consumes ephemeral, returns owned (chain ends here)
fn get_name_owned(user: &User) -> str:
    get_name(user)
```

When a function returns an ephemeral value and accepts multiple
potential origin parameters, the returned value is tracked as
borrowing from the set of parameters the body may actually derive it
from. Within one compilation this origin set is inferred from the
function body and enforced at the call site.

Across a separate-compilation boundary (a bundle interface, §18.5c) there
is no body, and the origin is the declaration's: the receiver if the
function has one, otherwise the single reference parameter. A declaration
with more than one candidate origin and no stated origin cannot cross the
boundary; the bundle build rejects it. When an API genuinely needs to
state its origin, the source language will provide an explicit spelling
(conceptually `-> &T from a`); that spelling is a language feature for
authors, never an interface-only annotation.

Carrying a view through `Option`, `Result`, a tuple, pattern projection,
or another transparent value carrier does not erase its origin.
Construction, projection, elimination, and control-flow joins preserve
the origins of every view that can flow into the resulting value. The
complete normative rule is §21.1, Rule 10.

### 3.5 Borrow Scope: Non-Lexical Lifetimes

A borrow is active from the point it is created until its **last use**,
not until the end of the enclosing block.

```
var x = 5
let r = &x
print(r)       // last use of r; borrow ends here
x = 10           // OK: no active borrow
```

### 3.6 Disjoint Field Access

The compiler guarantees that simultaneous access to structurally
disjoint fields is permitted, at any nesting depth.

```
world.physics.positions[i] = new_pos    // mutates one field
let v = &world.physics.velocities       // borrows a different field — OK
```

Disjointness is defined over **static field paths**. Two paths are
disjoint if they diverge at any field access.

**Array/slice index disjointness is NOT guaranteed at compile time.**
Use `get_disjoint(i, j)` for safe simultaneous element access.

**A call's footprint (D178).** Within a package, a `mut fn` call on a
place, or a `mut` argument, mutates the static field paths of that place
the callee's body writes: the paths it assigns to, a field path's `mut`
call extended by that callee's footprint, and the callee's own footprint
for a `mut` call on the place itself. An assignment to the place, a write
through `unsafe` or a raw pointer, a call through a trait object or a
callable value, a `move`, or a callee outside the package mutates the
whole place. An index projection ends a path at the indexed field; an
auto-deref through an owning pointer field continues it. A view of a path
disjoint from every path in the footprint survives the call; a write to a
path conflicts with a view of any prefix or extension of it. The
footprint is inferred from the body and never spelled; across packages
the declared mode is the contract and the call mutates the whole place.

```
mut fn step():
    self.physics.positions.push(p)     // footprint: physics.positions
let v = &world.physics.velocities      // disjoint path
world.step()                           // OK within the package
```

**Disjoint capture in closures:** Closures capture only the
specific fields they access, not the enclosing struct as a whole.
This is critical for parallel data-oriented code:

```
// Each closure captures disjoint fields of `world`
scope s =>
    s.spawn(() => run_physics(world.transforms, world.velocities))
    s.spawn(() => run_render(world.transforms, world.sprites))
// OK: both closures access non-overlapping field paths.
// No conflict — the captures are disjoint.
```

Without disjoint closure capture, the above code would fail because
both closures would capture `world` as a whole, creating conflicting
borrows. With disjoint capture, the compiler sees that the two
closures access non-overlapping field paths and permits the code.

### 3.7 Auto-Dereferencing

The compiler automatically follows references, boxes, and smart
pointers to find fields and methods. You never write `(*x).field`:

```
let u: Box[User] = Box.new(User { name: "Alice" })
let name = u.name           // auto-derefs Box → User → .name

let r: &User = &alice
let name = r.name           // auto-derefs &User → .name

let rr: &&User = &&alice
let name = rr.name          // follows multiple layers automatically
```

Auto-deref applies to `&T`, `Box[T]`, `Arc[T]`, `Rc[T]`, and any
type implementing the `Deref` trait. The compiler inserts as many
dereferences as needed to reach the target field or method.
For method calls, each deref step matches by `self`-parameter type
(exact `self: R_k`, then auto-ref `self: &R_k`, then `self: &mut R_k`)
before dereferencing further (§11.4), so a `move fn` on `&T` and a non-move
`fn` on `T` both match `R_0 = &T` before auto-ref or further auto-deref.

**Raw pointers:** Auto-deref also applies to `*const T` and
`*mut T`. When `p` has type `*mut Sha256`, `p.state[0]` is
equivalent to `(*p).state[0]`. The dereference is still unsafe —
the access must be inside an `unsafe` block or `unsafe fn`.

```
unsafe fn compress(ctx: *mut Sha256):
    let a = ctx.state[0]        // auto-deref: (*ctx).state[0]
    ctx.buf[3] = 0x80           // auto-deref: (*ctx).buf[3] = 0x80
```

**The vibe:** "I don't care how many layers of indirection there
are, just give me the `.name` field."

### 3.8 Auto-Referencing

When a function takes `&T` and you pass an owned `T`, the compiler
automatically borrows it:

```
fn print_user(u: &User): print(u.name)

let alice = User { name: "Alice" }
print_user(alice)           // compiler inserts &alice automatically
```

This also works for method calls: `alice.greet()` works when
`greet` takes `self: &Self`.

**Restriction:** Auto-referencing only creates shared borrows
(`&T`). Mutation in place uses a `mut` receiver or a `mut` parameter
(§3.8a):

```
extend User:
    mut fn update():
        self.name = "Bob"

var alice = User { name: "Alice" }
alice.update()              // mutates in place via mut self receiver
```

**The parameter's declared type states the mode.** A `&T` parameter
borrows: auto-ref erases the sigil at the call site, and the caller's
binding remains valid afterward. A plain `T` parameter consumes: the
argument is moved into the callee (copied, for `Copy` types), and the
caller's binding is invalidated. No call-site annotation is ever
required for either mode — a plain call `f(x)` is always legal and
means whatever the signature says. A `mut T` parameter mutates in
place: the argument must be a mutable place, and the caller's binding
remains valid afterward. `move x`, `copy x`, `mut x` and `&x` remain
available as explicit spellings of intent. `mut x` at a call site is
valid only where the parameter is `mut`; it never grants a mode the
signature does not.

```with
take(alice)        // signature take(a: User): consumes alice
peek(alice)        // signature peek(a: &User): borrows alice
take(move alice)   // explicit spelling of the same consume
dup(copy xs)       // duplicate via Copy or Clone instead of consuming
```

**A parameter's mode is what the callee does with it (D110).** If the
callee stores the argument, ownership transfers. If it only reads it, the
argument is observed. This is a reading of the function, not a design
choice. `get`, `contains`, `remove` take their key as a probe and observe
it. `insert` stores its key and takes it. `increment`/`decrement` observe
the probe and take their own copy of the key only on the insert path.
Builtin container methods have declared signatures
(`fn remove(key: &K) -> Option[V]`), and every stage reads the mode from
them; a builtin has no second ownership system.

The mode is declared exactly once, in the signature — the boundary
where §4.6 already requires explicitness — and never at call sites.
A function that only reads a by-value parameter, or returns a view
derived from one, should take `&T` instead; when the compiler can see
this mistake (for example, a view of a consumed parameter escaping
through the return value), it emits a directed suggestion naming the
parameter and the `&T` fix.

**Contextual Copy materialization (D22).** A shared reference `&T` remains
`&T` during inference and exact-type propagation, including an unannotated
binding, an inferred return, pattern projection, and closure capture. `Copy`
does not silently erase reference identity.

A binding names what's there; an annotation demands what it says: an
unannotated `let` binds the view unchanged, while a typed binding is an
owned-value demand (D22 §6.2, D27). This is uniform across field
projections and collection element access.

**A binding from a place (D144).** A binding from a place of a plain-bits
type (integers, floats, `bool`, pointers, plain structs of those) takes the
value: `let i = self.idx` snapshots the `isize`, and `self.idx += 1` after
it is fine. Any other binding from a place observes it, in a `let` and in
a pattern alike: `match self.current: Some(c) => c.push(9)` observes the
`List` in place, so the push lands in the field. A mutating call through
an observing binding writes the place when the subject's root is mutable
(`mut self`, a `var`) and is refused when it is not; a copy is spelled. The
binding is a view of the place, so writing the place while it is live is
refused like any other conflict with a live view. A plain-bits payload
(`Some(n)` on an `Option[isize]`) takes the value; bindings are immutable
unless declared `var`, so a write to it is refused rather than lost. This
is D44's traversal rule stated once for every binding. The rule is about
the binding, not the spelling of its value: an unannotated binding whose
value is a view of plain bits takes the value wherever the view came from
— a join of places (`if c: self.a else: self.b`), a lookup's payload
(`m.get(k).unwrap()`), an iterator's `next().unwrap()`, a `&i32`
parameter rebound. Only a written `&x` keeps the view.

**Unannotated value bindings (D179, amends D144).** An unannotated `let` or
`var` binding — simple (`let x = e`, `var x = e`) or destructuring
(`let (a, b) = e`, `var (a, b) = e`, `let Some(v) = e else ...`) — whose
initializer denotes a place, produces a view, or produces a built-in
structural carrier (`Option`, `Result`, or a fixed-arity tuple) containing
views detaches each leaf view whose viewed type is plain-bits or `str` and
carries no view (not a slice, raw pointer, trait object, ephemeral value such
as a `Borrowed<R>[Origin]` (§31), or a struct or payload holding one). For
`str`, this uses its ordinary O(1), reference-counted copy semantics (§2,
D111).

The leaf test is plain-bits or `str` carrying no view — so `List`, resources,
multi-field drop structs, and view-carrying types remain views under an
unannotated binding, unlike componentwise D139's broader `Copy` test at an
independently established owned demand. Only `Option`, `Result`, and
fixed-arity tuples are looked into (recursively across nested built-in
carriers); containers, slices, fixed arrays, and user-defined nominal structs
and enums are never traversed, keeping detachment cost bounded by the static
shape of the type with no runtime collection traversal and no heap allocation.

In a mixed carrier, each component is decided independently:
`Option[(&i32, &File)]` becomes `Option[(i32, &File)]` and still borrows its
source through `&File`; `(&str, &List[i32])` becomes `(str, &List[i32])` and
still observes the list. A view of a carrier holding a non-detachable type
(such as `&(i32, File)`, `&Option[File]`, or `&(i32, List[i32])`) stays a
single view and never partially copies or moves out of the borrow.
Componentwise detachment gives no permission to move an owned resource out of
a borrowed place, to consume an existing carrier, or to create another owner.

The rule covers `let` and `var` bindings (including `let ... else`), whose
scope is the rest of the block; bindings scoped to an arm (`match`, `if let`)
are not covered, and closure captures and inferred function returns likewise
keep the reference type (§9.7; `for` loop variables are governed by §13 and
are unaffected). An explicit view annotation (`let r: Option[&i32] = ...`,
`let (a, b): (&i32, &i32) = ...`) or a view written directly in the
initializer or in a carrier's construction (`&x`, a cast to `&T`,
`let x = Some(&value)`, `let pair = (&a, &b)`) keeps those components as views
and locks their sources as usual. Whether a component was written as a view is
decided from the syntax of the initializer, including nested constructors and
both branches of a conditional; it does not track where a view came from
through calls or earlier bindings.

```
let s = parts[0]                      // a str; parts.push(...) after it is fine
let name = self.pool_resolve(sym)     // a str, from a `&str` result
let first = words.first()             // Option[str]; words.push(...) after it is fine
let (k, v) = map.first().unwrap()     // (i32, str), from (&i32, &str)
let hit = xss |> find(p)              // Option[&List[...]] (List stays observing)
let kept: Option[&str] = words.first()// explicit view annotation keeps Option[&str]
let kept2 = Some(&value)              // written `&` in construction keeps Option[&i32]
let xs = groups[0]                    // observes the List (D144)
let v = &parts[0]                     // a view, by request
```

When `T: Copy`, an expression of type `&T` may satisfy an independently
established owned-value demand. The compiler copies the pointee, then applies
ordinary value coercions. Thus an `&i32` may satisfy an owned `i32` or `i64`
demand. The rule applies at every reference layer: a view is `Copy`, so a
`&&i32` satisfies the same demand by reading through both layers (D139; an
iterator that yields `&T` hands a predicate `&&i64`, and `it % 2 == 1`
reads the `i64`). The produced value is independent of the reference's
origin; the source reference remains borrowed if it is used again.

```
// Example (D139 with T := &U): a view is Copy, so `&&U` satisfies a `&U`
// demand for values and resources alike; the copied `&U` keeps the original
// view's origin, grants no mutable access, and lives no longer than it.
fn is_long(s: &str) -> bool: s.len() > 3
let kept = words.iter().filter(is_long(it)).count()   // it: &&str meets &str
let kept2 = words.iter().filter(is_long).count()      // fn(&str) -> bool adapts to fn(&&str) -> bool (§12.4)
```

A known callable may also satisfy an independently established callable
demand whose parameter types differ by D139 (§12.4), and an iterator or
generator may likewise satisfy an independently established `Iter[To]` or
`Gen[To]` bound whose element type differs by D139 or `Materialized[T]`
(§13.5).

A `str` or `&str` also satisfies a demanded read-only byte slice `[]u8` (such as a `[]u8` parameter), supplying a read-only view of its UTF-8 bytes and length with the string's borrow origin; the reverse conversion from `[]u8` to `str` never applies implicitly (§15.6).

An owned-value demand is established independently by:

1. an explicit binding, assignment, cast, field, element, or declared return
   type;
2. a resolved by-value parameter, constructor component, or receiver;
3. a resolved operator operand or result type; or
4. the join rule below.

Inference alone does not create an owned demand. Outside unannotated `let`
and `var` bindings governed by D179 above, arm-scoped pattern bindings
(`match`, `if let`), closure captures, and inferred function returns (§9.1)
preserve the reference type (and `let x = view` preserves it whenever D179
does not detach the viewed type; `for` loop variables are governed by §13).

**Componentwise conversion of built-in structural carriers.** Whenever an
independently established demand asks for `Option[U]`, `Result[U, F]`, or
a fixed-arity tuple `(U_1, ..., U_k)` and an expression has the matching
built-in carrier `Option[A]`, `Result[A, E]`, or `(A_1, ..., A_k)`, the
conversion succeeds if every component `A_i` satisfies `U_i` by D139
(recursively across nested built-in carriers). Every component conversion
is bounded by the static shape of the type, with no traversal of a runtime
collection and no heap allocation; owned resource components move under
ordinary move rules and borrowed resource components retain their view
origins. This applies only between two known carrier types; it never
applies to an unannotated binding: an unannotated `let`/`var` binding is
governed solely by D179's narrower plain-bits-or-`str` leaf rule above, never
by componentwise D139's `Copy` rule (so `let x = xss.first()` on
`List[List[str]]` keeps `Option[&List[str]]`, whereas `let x: Option[List[str]] = xss.first()`
or a callee returning `Option[Materialized[T]]` materializes the `Copy`
container).

A view that cannot outlive its statement is the exception (D174): an
unannotated binding or function return whose inferred view would refer to a
statement temporary requires an owned result. If the viewed type supports
`Copy`, the compiler materializes an independent owned copy before the
temporary is destroyed. Otherwise, the program is rejected. An explicitly
declared `&T` remains a request for a view and does not trigger this
conversion. So `let p = args()[1]` binds the `str`, and `fn first():
names()[0]` returns it. Method and overload resolution first
preserve reference identity and apply ordinary auto-dereferencing; contextual Copy
materialization may satisfy an already-selected by-value receiver but does not
change receiver dispatch or ABI.

At an `if`, `match`, `??`, array-literal, or equivalent multi-expression type
join:

1. If all reaching expressions have the same type, that type is preserved.
2. If an enclosing expected type or any reaching expression independently
   establishes an owned result type `J`, the join result is `J`. Every
   compatible `&T` expression is contextually materialized when `T: Copy`,
   then ordinarily coerced to `J`. A single owned expression is sufficient,
   and arm order does not affect the result.
3. If all reaching expressions are compatible shared references, the result
   remains a shared reference and carries the union of their possible origins.
4. An owned temporary is never implicitly borrowed merely to force a
   reference result.
5. A reference to a non-`Copy` value cannot satisfy an owned demand;
   producing an independent value requires an explicit owning operation such
   as `clone`.

Whether a join moves a binding it names is §2.2 (D298).

Removing or changing the last owned expression may cause an inferred join to
preserve `&T` instead. This is an ordinary inferred-type change, but it changes
view-origin obligations. An explicit surrounding result type pins the join
across such edits. When a later diagnostic depends on whether a join preserved
views or materialized owned values, the diagnostic must identify the
expression that established the owned join and every relevant arm that was
materialized. Clean builds do not emit coercion notes.

```
let count: &i32 = counts.get("api").unwrap()   // the view, kept by its annotation
let snapshot = counts.get("api").unwrap()      // independent i32 (D144: plain bits)
let port = counts.get("port") ?? 8080           // i32: owned arm anchors join

let selected = match source:
    .Api      => counts.get("api").unwrap()      // &i32 -> i32
    .Worker   => counts.get("worker").unwrap()   // &i32 -> i32
    .Queue    => counts.get("queue").unwrap()    // &i32 -> i32
    .Fallback => counts.get("fallback").unwrap() // &i32 -> i32
    .Computed => compute_count()                  // i32 anchors the join
// selected: i32

// Pin the intended result if later arm edits must not change it:
let stable_count: i32 = match source:
    .Api      => counts.get("api").unwrap()
    .Worker   => counts.get("worker").unwrap()
    .Queue    => counts.get("queue").unwrap()
    .Fallback => counts.get("fallback").unwrap()
    .Computed => compute_count()
```

Raw pointers do not participate. Dereferencing a raw pointer still requires
`unsafe` (§19). This rule generalizes the former call-site-only Copy read. It
does not introduce an ambient reference-to-value inference coercion.

**The vibe:** "The function just wants to look at the data. I
shouldn't have to manually type `&`."

### 3.8a Mutable Parameters

A parameter declared `mut p: T` receives exclusive, in-place access to
the caller's argument for the duration of the call. Ownership does not
transfer: on return the caller's place holds the value as the callee
left it.

```
fn add_node(mut pool: AstPool, node: Node) -> NodeId:
    pool.nodes.push(node)
    pool.nodes.len() - 1

var pool = AstPool.new()
let id = add_node(pool, leaf)      // pool is mutated in place
```

- The argument must be a mutable place: a `var` binding, a field or
  `IndexPlace` projection of one, or a `mut` parameter or receiver of
  the enclosing function. Passing a `let` binding, a constant, a
  temporary or a value reached through `&T` is an error.
- The parameter is a mode, not a type. It cannot be stored in a field
  or container, returned, or captured by an escaping closure. It may be
  passed on to another `mut` parameter or used as a `mut` receiver.
- Exclusivity and activation follow §3.2 and §3.2a.
- A receiver `mut fn` is the same mode on the first parameter.
- A function type states the mode: `fn(mut T) -> R` is the type of a
  function whose parameter is `mut`. It is a different type from
  `fn(T) -> R`, and neither converts to the other. A call through a value
  of this type follows the same rules as a direct call. A C function
  pointer type has no `mut` parameter (D218).

### 3.8b Materialized Types (`Materialized[T]`)

`Materialized[T]` is a built-in type operator. It names the type `T`
becomes when every view of a `Copy` value in it is replaced by the value.
Views of resources stay single views, and no container is looked into.

**Type operator, not a conversion.** `Materialized[T]` only computes a
type; naming it performs no runtime work by itself. Separately, an
independently established demand for `Materialized[T]` (for example, a
declared return type `-> List[Materialized[T]]`, a parameter or binding
annotation, or a container element demand) permits the corresponding D139
conversion (§3.8), including componentwise conversion of built-in
structural carriers (§3.8). Inference alone never triggers materialization
(Law 2).

**Closed four-clause definition.** For any type `T`, `Materialized[T]` is
defined by the following closed structural recursion on `T` alone:

1. **View of a `Copy` type:** For `&U` (and nested `&...&U` with one or
   more leading `&` layers where `U` is not a reference) with `U: Copy`,
   `Materialized[&...&U] = Materialized[U]`. For non-carrier `Copy` types
   (`i32`, `str`, `Point`, and D120 `Copy` containers such as `List[str]`
   or `List[&str]`), Clause 4 yields `U` directly (`&str` → `str`,
   `&&i32` → `i32`, `&List[str]` → `List[str]` as a single counted buffer
   retain with no element traversal); for a `Copy` built-in carrier
   (`&(&i32, &str)`, `&Option[&i32]`), recursing into `U` ensures strict
   idempotency.
2. **View of a non-`Copy` type (resource):** For `&Res` (and nested
   `&...&Res` with one or more leading `&` layers where `Res` is not a
   reference) with `Res` not `Copy`, `Materialized[&...&Res] = &Res` — a
   single shared view (`&File` → `&File`, `&&File` → `&File`,
   `&List[File]` → `&List[File]`). Nested views peel, but a view of a
   resource never becomes an owned resource.
3. **Built-in structural carriers:** `Option`, `Result`, and fixed-arity
   tuples recurse on their component types:
   - `Materialized[Option[A]] = Option[Materialized[A]]`
   - `Materialized[Result[A, E]] = Result[Materialized[A], Materialized[E]]`
   - `Materialized[(A_1, ..., A_k)] = (Materialized[A_1], ..., Materialized[A_k])`
4. **All other types (unchanged):** Every other type evaluates to itself
   (`Materialized[U] = U`). Owned values, owned resources (`File`),
   containers (`List[A]`, `HashMap[K, V]`, `HashSet[A]`, `BTreeMap[K, V]`,
   `BTreeSet[A]`, `Box[A]`), slices (`[]A`), fixed arrays (`[A; N]`),
   callables, trait objects, raw pointers, and all user-defined structs
   and enums (such as a user's `Pair[A, B]`) are never traversed.

**Why this exact carrier set.** Clause 3 is closed over `Option`,
`Result`, and fixed-arity tuples because they are the built-in structural
carriers of the language's own grammar and core semantics — `?`
propagation (§10), `Option` value lifting (D103), tuple literal and
destructuring syntax (§4.3a, §9.7), and view-origin tracking (§3.4, §21.1
Rule 10). Inclusion is a property of the language's type system, not of
standard-library membership; collections, arrays, and user-defined nominal
types such as `Pair[A, B]` are outside this set and are never traversed.

**Conversion from any type `T`, including an unbound type parameter.**
A value of type `T` satisfies an independently established demand for
`Materialized[T]` for every `T` — including an unbound generic type
parameter `T` inside a generic body (so a generic function may write
`out.push(item)` where `item: T` and `out: List[Materialized[T]]`). At
each concrete instantiation, the conversion is:

- when `T` is `&...&U` with `U: Copy`: copies `U` through its view layers
  (a counted header retain for `str` or a D120 `Copy` container; ordinary
  value copy for plain bits), then converts `U` to `Materialized[U]` if
  `U` is a built-in carrier;
- when `T` is `&...&Res` with `Res` not `Copy`: peels any extra reference
  layers to a single `&Res` view, copying nothing and preserving the
  view's origin;
- when `T` is an owned resource `Res`: moves `Res` under ordinary move
  rules;
- when `T` is a built-in structural carrier (`Option`, `Result`, fixed-arity
  tuple): applies the componentwise D139 conversion (§3.8) to each
  component;
- otherwise: the value itself, unchanged.

**Properties and guarantees:**

- **Idempotent:** `Materialized[Materialized[T]] == Materialized[T]` for
  every type `T`.
- **General-purpose:** Usable in any generic signature, type alias, struct
  field, or type expression — not restricted to iteration.
- **Cost bound:** Converting `T` to `Materialized[T]` at an independently
  established demand performs work bounded by the static shape of the
  type, with no traversal of a runtime collection and no heap allocation.
- **Ordinary ownership, move, origin, and drop rules:** Owned resource
  components move under ordinary move rules (`(&i32, File)` → `(i32, File)`
  copies the `i32` and moves `File`); borrowed resource components remain
  borrowed with their original view origins (`(&str, &File)` →
  `(str, &File)` detaches `str` and preserves `&File`'s origin); a
  borrowed carrier holding a non-`Copy` resource stays a single view
  (`&(i32, File)` → `&(i32, File)` and `&Option[File]` → `&Option[File]`,
  never partially moving out of a borrow).

```with
// One generic definition, compiled once, works over owned values, value views, and resource views:
fn gather[T, I: Iter[T]](xs: I) -> List[Materialized[T]]:
    var out: List[Materialized[T]] = []
    for item in xs:
        out.push(item)          // T -> Materialized[T] inside generic body
    out

// gather(owned_strs.into_iter())  -> List[str]   (Iter[str]:   Materialized[str]   == str)
// gather(local_strs.iter())       -> List[str]   (Iter[&str]:  Materialized[&str]  == str)
// gather(files.iter())            -> List[&File] (Iter[&File]: Materialized[&File] == &File)

// Examples of static evaluation:
// Materialized[&str]             == str
// Materialized[&&i32]            == i32
// Materialized[&File]            == &File
// Materialized[&&File]           == &File
// Materialized[(&str, &i32)]     == (str, i32)
// Materialized[(&str, &File)]    == (str, &File)
// Materialized[(&i32, File)]     == (i32, File)
// Materialized[&(&i32, &str)]    == (i32, str)
// Materialized[Option[&str]]     == Option[str]
// Materialized[&Option[File]]    == &Option[File]
// Materialized[&List[str]]       == List[str]       // D120 Copy container: counted retain, no traversal
// Materialized[&List[&str]]      == List[&str]      // D120 Copy container: elements not traversed
// Materialized[&List[File]]      == &List[File]     // non-Copy container: stays single view
// Materialized[List[&str]]       == List[&str]      // containers are never traversed
// Materialized[Pair[&str, &i32]] == Pair[&str, &i32] // user structs are never traversed
```

### 3.9 Implicit Trait Object Coercion

When a function takes `&dyn Trait` and you pass `&T` where `T`
implements the trait, the compiler coerces automatically. No cast
needed — if it implements the trait, just pass it:

```
trait Logger:
    fn log(self: &Self, msg: &str)
type ConsoleLog {}
impl Logger for ConsoleLog:
    fn log(self: &Self, msg: &str): print(msg)

fn process(logger: &dyn Logger): logger.log("processing")

let my_log = ConsoleLog {}
process(&my_log)            // auto-coerces &ConsoleLog → &dyn Logger
```

This is the Go interface feel — structural satisfaction, implicit
coercion. The same applies to `Box[T]` → `Box[dyn Trait]`:

```
let logger: Box[dyn Logger] = Box.new(ConsoleLog {})  // auto-coerced
```

**The vibe:** "It implements the trait. Just take it."

---
