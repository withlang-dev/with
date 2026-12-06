# 12. Closures and Escaping

A closure may state its result type as a function does: `(x: i32) -> str
=> f"{x}"`. The annotation is checked like a declared return type — the body
must produce that type — and it is never dropped.

### 12.1 Non-Escaping Closures

A closure is **non-escaping** if passed directly as an argument to a
function that consumes it synchronously. Non-escaping closures may
capture ephemeral values.

### 12.2 Escaping Closures

A closure is **escaping** if stored, returned, or sent to another
thread. Escaping closures may NOT capture ephemeral values.

### 12.3 Precise Rules (v1.0)

A closure is non-escaping if and only if it appears as a **direct
argument to a function call**. All other closures are escaping.

Specifically, the following are all **escaping** in v1.0:

```
let f = x => x + 1           // bound to a named variable: escaping
let closures = [x => x]  // stored in a container: escaping
return x => x + 1            // returned from function: escaping
some_struct.callback = x => x // stored in a field: escaping
```

The following are **non-escaping**:

```
items.for_each(x => print(x))      // direct argument: non-escaping
items |> filter(x => x > 0)          // direct argument: non-escaping
with lock.read() as data:           // with block body: non-escaping
    data.iter() |> map(x => x + 1)   // direct argument: non-escaping
```

This is deliberately conservative. A closure bound to a named local
variable is treated as escaping even if analysis could prove it never
escapes the scope. This avoids complex escape analysis in v1.0 and
can be relaxed in future versions.

### 12.4 Capture Semantics and Effects

Closure captures are **by place**. Unlike function parameters
(§3.8), whose mode is declared in the signature, a closure body sits
lexically next to the variables it captures — by-place capture stays
visible to the reader, so no signature is needed:

- Captures are by place regardless of whether the type is `Copy`; a
  read through a capture of a `Copy` value copies it. The closure
  observes, mutates or consumes the original place according to its
  body.
- `move () =>` transfers ownership, which for a `Copy` value is a copy.

Closure bodies receive inferred effect summaries over their captures.
Invoking a closure is checked exactly like invoking a function: if a
closure consumes, mutates, returns, or returns a view derived from a
capture, those effects apply to the originating captured place. A
capture is therefore one of three kinds of view of its place — read,
mutate, or consume. A closure that consumes a capture is a consuming
view: it may be invoked once, and that invocation moves the captured
place; if it is never invoked, the place remains owned and is dropped
by its own scope.

A non-`move` closure holds a view of each captured place while it is
alive, under the ordinary exclusivity rules (§5): mutating a place in
the enclosing scope while a closure holding a read capture of it is
alive is an error. A snapshot is spelled `move () =>`.

A `move () =>` closure owns its environment: it is an ordinary value that
may be returned, stored, or sent across a channel when every capture
is `Send`. A non-`move` closure is a view of its frame (§12.2) and may
not be returned.

**The callable type.** A callable value has type `fn(A) -> R` whether
it is a function, a non-`move` closure, or a `move () =>` closure. There
is no second closure type and no trait split. The compiler tracks
which kind a value is, as it tracks `may_suspend` (§14): a non-`move`
closure is ephemeral (§5); a `move () =>` closure owns its environment
and drops it, so a struct holding one has `Drop` and cannot be `Copy`;
a consuming closure may be invoked once.

- `fn(A) -> R` is not `Copy`, including for a bare function: `let g =
  f` moves `f`. Calling through a binding or a field observes it and
  does not move. `.clone()` is free for a bare function or a non-`move`
  closure and requires every capture `Clone` for a `move () =>` closure.
  A use of a moved callable is diagnosed with `.clone()` and
  calling through the original as the fix-its.
- A consuming closure may only be handed to a callee that invokes it
  at most once. Within one compilation the compiler proves this from
  the callee's body. Across a bundle boundary (§3.4) a consuming
  closure may be passed only to a parameter declared `once`
  (`f: once fn(A) -> R`). The compiler rejects a body that may invoke
  a `once` parameter more than once, and the bundle interface records
  the annotation. Within one compilation `once` is permitted and
  checked but never required.
- A non-`move` closure passed as an argument is ephemeral in the callee
  (Rule 8, §22.1): it may be invoked and passed on, and may not be
  stored, returned, or captured by a `move () =>` closure.
- A call through `fn(A) -> R` is an indirect call through the pair.
  When a closure literal reaches a parameter within one compilation,
  the compiler specializes the callee and the call is direct. Only a
  captureless closure coerces to an `extern "C"` function pointer
  (§14.19): C receives the code pointer alone.
- `fn(A) -> R` has no equality (`==`, `!=`), ordering (`<`, `<=`, `>`,
  `>=`), or `Key` (§11.7). A With callable value may be a bare function
  thunk, a frame-borrowing closure, a heap-owning `move` closure, or an
  adapted forwarding callable, so it has no stable identity to compare or
  hash. An `extern "C" fn` pointer is a single C code pointer and retains
  pointer equality and `Key`.

**Callable parameter adaptation.** A known callable value of type
`fn(P_1, ..., P_n) -> R` satisfies an independently established known
callable demand `fn(Q_1, ..., Q_n) -> R` when every parameter position `i`
either matches identically (`Q_i == P_i`) or converts from `Q_i` to `P_i`
by D139 (§3.8):

- **Reference peeling (`&&U` → `&U`, and nested `&...&U` → `&U`):**
  permitted for values and non-`Copy` resources alike. Peeling copies
  nothing; the callee receives the inner view with the caller's origin.
- **Owned-parameter copy (`&U` → `U`, and nested `&...&U` → `U`):**
  permitted only when `U: Copy` and the callee declared an owned parameter
  `P_i = U`. Copying a non-`Copy` resource (`&File` → `File`) is rejected.
  For `Copy` types such as `str`, this performs the ordinary `Copy`
  operation (`str`'s O(1) hold increment, D111) because the callee demanded
  ownership.

The rule is uniform across every callable value by its type — named
functions, method values, and closure variables, inside and outside
generics — and is subject to the following boundaries:

- **Known types on both sides (Law 2, phase two).** Both the callable's
  type and the demanded callable type must already be known. The demanded
  callable type may be established by any other argument or by the
  context, regardless of argument order (for example, a generic function
  whose callable parameter comes before the parameter that fixes `T`).
  Adaptation never binds an unknown, never rebinds a generic type
  parameter, and never drives type inference: an unconstrained generic
  call `apply(is_long)` against `fn apply[A](f: fn(A) -> bool)` binds
  `A = &str` directly.
- **Identical return type.** Return types must be identical; there is no
  return-type adaptation.
- **No mutable parameters or mutable views.** Neither `P_i` nor `Q_i` at
  an adapted position may be a `mut` parameter mode (`fn(mut T) -> R`,
  §3.8a) or a mutable view (`&mut`, excluded from safe With per §3.1).
- **Semantic reference.** An adapted callable has the exact semantics of
  the equivalent ordinary With forwarding closure —
  `(x_1: Q_1, ..., x_n: Q_n) => f(x_1, ..., x_n)` in non-escaping
  positions, and `move (x_1: Q_1, ..., x_n: Q_n) => f(x_1, ..., x_n)` where
  ownership of `f` transfers into an escaping adapted callable. The
  compiler may optimize the representation (for example, to a direct ABI
  thunk or specialized call), but never gives it weaker rules:
  - It preserves capture ownership, borrow origins, mutation permissions,
    effects, `may_suspend`, and escape restrictions (§12.1–§12.4).
  - It never creates a second owner of a move-only closure: adapting an
    owned closure into an escaping demand moves it, invalidating the
    original binding.
  - It never extends the lifetime of a captured view: an ephemeral
    (non-`move`) callable cannot be adapted into an escaping position.
  - It must not introduce a heap allocation that the equivalent ordinary
    forwarding closure would not require: bare functions, method values,
    and non-escaping closure variables allocate nothing; only an escaping
    adapted closure variable may allocate an environment.

```with
fn is_long(s: &str) -> bool: s.len() > 3
let kept = words.iter().filter(is_long).count()         // fn(&str) -> bool meets fn(&&str) -> bool
let empties = words.iter().filter(str.is_empty).count() // method value adapts the same way

let min = 3
let pred: fn(&str) -> bool = (s: &str) => s.len() > min
let long_count = words.iter().filter(pred).count()      // non-escaping closure variable, zero heap alloc
```

```with
let xs = List.new()
let f = () => xs.push(1)   // capture effect on xs: {write}
f()                     // mutates xs

var n = 42
let g = () => n += 1       // n is captured by place: {write}
g()                     // n is 43

let k = 42
let s = move () => k + 1   // move: s holds its own copy of k
let m = s()             // k unchanged, m is 43

let owned = open_conn()
let h = move () => owned.fd
// owned is invalid after closure creation; h owns it

let conn = open_conn()
let c = () => take(conn)   // consuming view of conn
c()                     // moves conn; a second c() is an error
```

---
