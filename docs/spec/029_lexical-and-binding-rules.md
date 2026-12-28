# 29. Additional Lexical and Binding Rules (Wave Language Rules)

### 29.1 Numeric separators

Numeric literals permit `_` separators for readability:

- Decimal: `1_000_000`
- Hex: `0xFF_AA_22`
- Binary: `0b1111_0000`
- Float: `3.141_592_653`

Separators are ignored for numeric value parsing.

Type suffixes, when present, begin after the numeric portion of the
literal ends. The suffix itself does not contain separators:

- Valid: `1_000u64`, `0xFF_FFu32`, `3.25f32`
- Invalid: `1_000_u64`, `0xFF_FF_u32`

The suffix is matched greedily from the closed set of numeric suffixes
defined in §4.2.1.

### 29.2 Trailing commas

Trailing commas are **permitted but never required** in list-like grammar positions, including:

- Function parameter lists and argument lists
- Type parameter and type argument lists
- Record/struct field lists
- Tuple/array literal element lists
- Match arms and import/use lists

Inside matched `()`, `[]`, and `{}`, list-like grammar positions treat optional
newlines like separator whitespace. This means multiline parameter lists,
argument lists, tuple literals, array literals, struct literals, indexing, and
type/generic lists are legal as long as the delimiters are balanced.

This rule applies to the delimited list itself, not to nested block bodies.
Newlines that start a block after `:` or `=>` retain their normal significance.

### 29.3 Raw string literals

Raw string forms are supported:

- `r"..."`  
- `r#"..."#`  
- `r##"..."##` (and higher `#` counts)

Raw strings disable escape and interpolation parsing in the lexer/parser path; delimiter matching uses the same `#` count.

### 29.4 Triple-quoted multiline strings

`"""..."""` literals:

- May start with an optional newline immediately after the opening delimiter.
- May end with a trailing newline immediately before the closing delimiter.
- Are dedented by common leading indentation across non-empty lines.

### 29.5 Byte literals

`b'X'` and escaped forms (for example `b'\x41'`) are accepted.

Bootstrap lowering treats character and byte literals as integer literal values during AST construction; type-checking follows normal integer coercion rules.

### 29.5a Labels

A `LABEL` token is a single quote followed immediately by an identifier,
with no whitespace between the quote and the identifier:

```
'outer
'search
'L0
```

The identifier part follows the ordinary identifier spelling rules:
it starts with a letter or underscore and may contain letters,
digits, and underscores. Labels are syntactically distinct from
ordinary identifiers because of the leading quote and live in a
separate namespace. That namespace is shared by label declarations
and the target operands of `goto`, `break`, and `continue`.

Single-quoted character literals are also valid syntax. A character
literal is a single quote, followed by one character or escape
sequence, followed by a closing single quote:

```
'a'
'@'
'\n'
```

Lexer priority for apostrophe-related tokens is:

1. Byte literals such as `b'X'` or `b'\n'`.
2. Closed character literals such as `'a'`, `'@'`, or `'\n'`.
3. Labels such as `'outer`, `'L0`, or `'scan`.

A label has no closing quote. A character literal must have a closing
quote. Inside string literals, apostrophe is ordinary string content
and never starts a label or character literal.

### 29.6 Unused bindings

`_` is an explicit discard binding. It is legal in binding positions (for example `let _ = expr`, parameter bindings, pattern bindings) and does not introduce a usable name.

`_` binds nothing, so a value bound to it is dropped where it is bound. A `let _ = x` that names a non-`Copy` value moves it, as naming one does everywhere, and drops it at that statement: a later use of `x` is a use of a moved value. `let _ = x` is the visible way to say "drop this now".

### 29.7 String escape parity

String literal processing (`"..."`, `f"..."`, `"""..."""`) validates that the
resulting byte sequence is well-formed UTF-8 and supports:

- Standard escapes: `\\`, `\"`, `\n`, `\r`, `\t`
- Null byte: `\0`
- ASCII hex escape: `\xNN` (`0x00` through `0x7F`); `\x80` through `\xFF` is a
  compile-time error in `str` literals (use `\u{...}` for Unicode scalar
  values, `[0x80u8, ...]` for raw byte sequences, or `c"..."` for raw C bytes)
- Unicode scalar escape: `\u{H...}` (1 to 6 hexadecimal digits naming a Unicode
  scalar value, `0x0000`–`0xD7FF` or `0xE000`–`0x10FFFF`)

C-string literals (`c"..."`) make no UTF-8 claim (§15.3) and accept any two-digit
hex byte `\xNN` (`0x00` through `0xFF`) in addition to standard escapes and
`\u{H...}`.

### 29.8 No-shadowing

Shadowing is disallowed for local bindings. Rebinding an existing visible name emits a diagnostic (for example, `shadowing is not allowed for 'x'`).

**Consuming-rebind exception:** a new binding may reuse a visible
local name when its initializer consumes that binding — i.e. the old
binding's last use is inside the initializer expression:

```
let x = read_input()
let x = parse(x)?        // OK: old x is consumed by the initializer
```

This removes the naming ceremony of pure narrowing chains (`s`,
`s2`, `trimmed`) without permitting shadowing at a distance: if the
old binding would still be live after the new declaration, the rebind
is still an error.

A parameter is a local binding of its function, so the exception applies
to it (D220). When the initializer reads a value that has no destructor,
the read ends the old binding as a move would: it is unusable from that
point on, in every scope and on every later loop iteration. The rebind is
refused while a view of the old binding is live.

**A local shadows a module-scope function, without fallback (D173).** A
local binding may take the name of a module-scope function; within its scope
the name resolves to the local, for every use. Name resolution first, type
checking second: a call of a local that is not callable is an error at the
call site, inside an interpolation as outside it, and never resolves to the
function the local shadows.

```
fn first() -> i32: 2
fn main:
    let first = [1, 2]
    print(first())       // error: 'first' is not callable
```

**Interactive rebinding (D286).** In an interactive session (§29.15), a later submission may replace a top-level binding by a fresh declaration. The initializer sees the previous binding, and the new generation becomes visible after successful initialization. Each individual `let` remains immutable. Within a single submission, and in all ordinary scripts, §29.8 and §29.15 (D184, D220) apply unchanged: two declarations present together in the same source are checked together (for example, `let a = 10` followed by `let a = 30` is a duplicate, while the consuming rebind `let a = a + 20` remains legal).

### 29.8a A declaration without a value

A declaration may state a type and give no value: `var total: i64`. What
the variable holds depends on the type alone (D293).

**Zero is a value of the type.** The variable holds zero. Zero is a value of:

- an integer, a float and `bool`;
- a raw pointer, whose zero is null, and `Option[T]`, whose zero is `None`;
- an enum that declares a variant with discriminant 0;
- `str` and `List[T]`, whose zero is empty;
- an array or a tuple whose every element type has zero as a value;
- a record whose every field type has zero as a value, that has no `Drop`
  implementation and no raw-pointer field;
- a C record (declared by `c_import` or `@[repr(C)]`) that
  `T.zeroed()` accepts (§16.2b.3, D101).

```
var total: i64          // 0
var words: List[str]    // empty
words.push("a")
total += 1
```

**Zero is not a value of the type.** The variable has no value until it is
assigned. This is every other type: a `Box`, a map or a set, a function
value, a reference, a record with a destructor, a record that holds a raw
pointer. Until then:

- a read is an error, and so is an assignment to one of its fields. The
  variable has a value at a point only when every path to that point assigns
  it;
- the first assignment destroys nothing, because there is nothing there;
- at the end of its scope it is destroyed only if it was assigned.

```
type Guard { id: i64 }
impl Drop for Guard:
    move fn drop(): print(f"drop {id}")

fn main:
    var held: Box[Guard]
    var guard: Guard
    print(held.id)              // error: `held` has no value here
    guard = Guard { id: 4 }     // no destructor runs for the old `guard`
    print(guard.id)             // 4; `drop 4` at the end of main
```

**A global needs a value.** Every function can read a global (§9.1c), so no
function can be shown to run after its first assignment. A global whose type
does not have zero as a value is declared with a value. In a script (§29.15)
a top-level binding declared without one is assigned by a top-level
statement before any statement that reaches a function using it.

**Raw storage.** In `unsafe` code, `&raw mut x` of a variable that has no
value hands its storage to the code that holds the pointer. From that
expression on the variable counts as assigned, and that code answers for
having written a value before anything reads it (§19). Outside `unsafe` the
expression is a read, and an error.

*Status (D293): normative (v7.112); implemented.*

### 29.9 Pipeline-first guidance

Because rebinding/shadowing is disallowed, stepwise transformations should use pipelines (`|>`) and scoped `with` bindings instead of repeated `let name = ...` rebinding.

### 29.10 `todo` and `unreachable`

`todo()` and `unreachable()` are divergence-oriented builtins with type `Never`.

- They accept zero arguments or one `str`-compatible message argument.
- Their type is `Never`, which is compatible in value position with any expected type.
- They are treated as diverging control-flow points for typing and reachability analysis.

### 29.11 Reserved Keywords

The following keywords are reserved and cannot be used as
identifiers. This list is normative and matches the implementation's
lexer keyword table:

```
and       as        asm       async     await     break
comptime  const     continue  copy      defer     do
else      enum      errdefer  extern    false     fn
for       goto      if        impl      in        it
let       loop      match     move      mut       no_suspend
not       null      or        pub       return    select
trait     true      type      unsafe    use       var
while     with      yield
```

Ten more words are **contextual**: each is a keyword only where its
construct can begin, and an ordinary identifier everywhere else:

```
c_import  dyn       ephemeral extend    gen
global    module    opaque    union     where
```

Notes:

- `then` is not a reserved keyword and is not an `if` body
  introducer.
- `newaxis` and `implicit` are **contextual**: they have special
  meaning only in index lists (§11.7) and parameter declarations
  (§9.1a) respectively, and remain usable as ordinary identifiers
  elsewhere.
- `error` is **contextual**: before a name it opens an error
  declaration (§10.8) or states a contract's error type (§31 / §16.2b.4),
  and it remains usable as an ordinary identifier elsewhere.
- The contextual declaration words: two names side by side are
  never an expression, so the position decides:
  - `gen` before `fn` or a word that modifies one (`gen mut fn`);
  - `where` and `dyn` before a name;
  - `extend` before a name, or before type parameters and a name;
  - `global` before a name or `var`;
  - `module` at the start of a line, before a name;
  - `contract`, `facts`, and `convention` at the start of a declaration,
    before a name (§31, D263);
  - `opaque`, `union` and `ephemeral` in a `type` or `enum`
    declaration, after the type's name, its type parameters or its `=`;
  - `c_import` between `use` and `(`.
- `else if` is a two-token keyword pair (§9.1), not a single
  keyword.
- `spawn` is not reserved: it has no construct in §14.
- A reserved word may name a record field: in a declaration, literal
  or pattern a `:` after the word decides, and after `.` or in
  `offsetof[T](field)` the member position decides; imported C fields
  keep their C names (D239).

*Status (D235, D239): implemented.*

### 29.12 Error Codes

| Code | Description |
|------|-------------|
| E0901 | Non-local control flow (`return`, `break`, `continue`, `goto`, `?`) inside `defer`/`errdefer` |
| E0951 | Nested implicit `it` is ambiguous — use explicit `param => expr` for inner closure |
| E0952 | `it` used in context expecting N != 1 parameters |
| E0953 | `it` is a reserved keyword and cannot be used as an identifier |
| E1101 | Orphan rule violation: impl requires a local trait or local type |
| E1102 | Duplicate implementation of trait for type |
| E1201 | Overlapping trait implementations |

### 29.13 Block Body Syntax

Most constructs that introduce a statement or expression body support
three interchangeable body forms. The choice is purely stylistic; all
three produce identical AST and compiled output. The three-form rule
applies to `fn`, `while`, `for`, `loop`, `with`, `defer`, `errdefer`,
`comptime`, labeled blocks, and any future block-introducing
construct unless that construct states a narrower syntax. A match arm
takes the same three forms after its own introducer, `=>` (§9.7): inline,
indented, or braced.

`unsafe` is the deliberate exception: `unsafe:` is always a newline
block, `unsafe { ... }` is the inline block expression form, and
`unsafe *p` / `unsafe p[i]` is the narrow raw-access prefix form.

`if`/`else if`/`else` support all three forms. They do not support a
separate `then` expression shorthand; see §9.1 for the full `if` syntax.

**Form 1 — Inline colon.** A colon immediately followed by content
on the same line.

```
fn add(a: i32, b: i32) -> i32: a + b
if ready: launch()
for x in xs: total = total + x
defer: f.close()
```

The body is a single block item. The inline body ends at the first
top-level newline. Newlines inside balanced delimiters (parentheses,
brackets, braces) do not terminate the inline body.

**Form 2 — Indented colon.** The colon ends the line; the body is
the indented block on subsequent lines.

```
fn main:
    let x = 5
    print(x)

while running:
    tick()
    render()
```

The body ends when indentation returns to or below the introducing
construct's level. A colon at end of line with nothing following
(no indented block) is a syntax error.

**Form 3 — Braced.** Curly braces follow the construct's header
directly, with no intervening colon.

```
fn add(a: i32, b: i32) -> i32 { a + b }
fn main {
    let x = 5
    print(x)
}
while running { tick(); render() }
```

Whitespace inside braces is insignificant. Statements are separated
by newlines or semicolons. Empty brace body `{}` is legal (returns
`Unit`).

**After a construct's header, a body introducer is required.** For all
constructs, including `if`, `else if`, and `else`, the introducer must be
`:` or `{`; omitting it is a parse error. A match arm's introducer is
`=>`, not `:` (§9.7); the three forms above then follow it. The one
further exception is the `else` of `let ... else` (§9.7), which may
instead take a single diverging expression on the same line. `then` is
not a body introducer.

**Illegal combinations:**

- Colon-then-brace: `fn f: { body }` — the `{ }` is parsed as an
  inline body expression (e.g. a record literal), not a braced body.
  This is valid only if `{ body }` is a meaningful expression.
- No introducer: `while cond\n    body` — parse error; `:` or `{`
  is required after the condition.

**Labeled bodies:**

Labels are statement prefixes (§13.5a). A label may prefix any
statement, either on the same line or on its own line immediately
before the statement it labels. A label has no trailing colon of its
own; when the labeled statement is a block, loop, or other body form,
that construct still supplies its normal body introducer:

```
'outer while running:
    tick()

'outer while running { tick() }

'scan for item in list:
    process(item)

'scan for item in list { process(item) }

'early:
    maybe_exit()

'early { maybe_exit() }

'done return
```

For labeled `while` and `for`, the loop still has its own body
introducer. For colon-form labeled blocks, the colon after the label
is the block-body introducer. Labels on non-body statements, such as
`'done return`, do not introduce a block.

**Applies uniformly to all block-introducers:**

```
// Functions
fn greet: print("hello")
fn greet { print("hello") }

// Conditionals
if x > 0:
    handle_positive()
if x > 0 { handle_positive() }

// Loops
while running:
    tick()
while running { tick() }

for item in list:
    process(item)
for item in list { process(item) }

// Match (block form)
match shape:
    Circle(r) => pi * r * r
    _ => 0.0
match shape {
    Circle(r) => pi * r * r,
    _ => 0.0,
}

// Type definitions
type Point { x: f64, y: f64 }

// Trait definitions
trait Drawable:
    fn draw(self: &Self)
trait Drawable {
    fn draw(self: &Self)
}
```

**Semicolons as statement separators:**

The semicolon (`;`) is a statement separator, not a terminator.
It may be used anywhere a newline separates statements:

```
let x = 1; let y = 2; print(x + y)
fn add(a: i32, b: i32) -> i32 { a + b; }   // trailing ; is legal (ignored)
```

Consecutive semicolons and mixed semicolons/newlines collapse to a
single separator, just as consecutive newlines do:

```
let x = 1;; let y = 2      // same as: let x = 1; let y = 2
let a = 1;
let b = 2                   // semicolon + newline = one separator
```

`with fmt` normalizes semicolons to newlines — semicolons never
appear in formatted output.

Semicolons inside `[…]` retain their existing meaning (array fill
and for-comprehension monadic chaining) and are not affected by
this rule.

**Style and presentation (Law 13):** All three body forms and any line
width are semantically equivalent to the compiler, which enforces no
style or line-length rules. Hand-written code typically uses colon form;
generated code (code generators, derive macros, comptime expansions)
should use brace form to avoid indentation-sensitivity issues.

**`with fmt` (presentation only; Law 13):**

- `with fmt` (default): preserves the author's chosen block delimiter
  form (colon or brace). Line width is not enforced by the compiler.
  `with fmt` defaults to 100 columns and is configurable. A block body
  holding a single plain expression with no comments is folded onto the
  header line when the folded line fits within the configured width, and
  an inline single-expression body that exceeds the configured width is
  unfolded into a multi-line body. The width is configured with
  `--max-width N` or `max_width` under `[fmt]` in `with.toml` (CLI
  overrides `with.toml`).
- `with fmt --prefer-brace`: converts inline colon to inline brace.
  `fn f: expr` becomes `fn f { expr }`. Multi-line colon becomes
  multi-line brace. Lossless.
- `with fmt --prefer-colon`: converts inline brace to inline colon
  when the body is a single expression. Multi-statement braced
  bodies convert to multi-line colon form. Lossless.

### 29.14 Attribute Index

All `@[...]` attributes, with their owning sections. This list is
normative for the *user-facing* set; an attribute not listed here and
not marked internal is invalid.

| Attribute | Section | Purpose |
|-----------|---------|---------|
| `@[derive(...)]` | §11.8 | Generate trait implementations |
| `@[must_use]` | §9.7, §14.7 | Match-exhaustiveness obligation |
| `@[tailrec]` | §9.2 | Guaranteed tail-call elimination |
| `@[inline]` / `@[noinline]` | §9.2 | Inlining hints |
| `@[sealed]` | §11.6 | Closed trait implementor set |
| `@[flags]` | §4.4a | Power-of-two enum auto-increment |
| `@[specified]` | §4.4a | Require explicit discriminants |
| `@[bitpacked]` | §4.3b | Bit-level struct packing |
| `@[repr(C)]` / `@[repr(packed)]` | §16.4 | Layout control |
| `@[align(N)]` | §16.4 | Custom alignment |
| `@[c_export("name")]` | §16.5 | Export a C ABI symbol |
| `@[link_name("symbol")]` | §16.3 | Foreign symbol name for an extern function |
| `@[effect(...)]` | §16.3d | Declared effect contracts (bodiless decls) |
| `@[no_await_guard]` | §7.9 | Guard must not live across suspension |
| `@[suspends]` | §14.3 | Calling the method may suspend the current fiber (D195) |
| `@[no_alloc]` | §20 | Reject hidden/ambient allocation in the function body |
| `@[iter_of_self]` | §13.2 | Iterator borrows the receiver |
| `@[ffi_stack]` | §14.19 | Reserved: OS-stack execution (roadmap) |
| `@[panic_handler]` / `@[entry]` / `@[no_main]` / `@[global_allocator]` | §18.7 | Freestanding-mode hooks |
| `@[target("arch")]` | §16.13 | Architecture-guarded items |
| `@[import_module("ns")]` | §16.3 | WebAssembly import namespace of an extern function (wasm32 only) |

**Implementation-internal (unstable):** `@[bench]`, `@[test]`,
`@[before]`, `@[after]`, `@[stack_size]`, `@[callconv]`,
`@[compiler_hook]`, `@[packed]`, `@[weak]`, `@[threadlocal]`. These exist for compiler,
test harness, migrator/runtime, and stdlib development, may change or
vanish without notice, and are not part of the language. The
type-position operator `@TypeOf(expr)` (compile-time type of an
expression) is likewise implementation-internal and unstable.

---

### 29.15 Scripts: top-level statements

A file with top-level statements and no `fn main` is a script: its
statements are the program and run top to bottom, beside the file's
`fn`s. A script's top-level `let` and `var` are locals of the implicit
main (D184): each is assigned where its statement stands, may hold a view,
and is typed by its uses in main up to its last top-level use (§4.3c). A
`fn` in the file that names one captures it, as a closure captures a
binding of its enclosing function: it observes or mutates the binding and
never consumes it; a helper that captures an ephemeral binding is
non-escaping, so it cannot be spawned, stored or returned. Main does not
move a top-level binding that a function in the file names. A helper's
parameters and locals shadow script bindings, the local winning for every
use (D173). A helper is checked against the settled type; a use in a helper
that would widen it is an error naming both sites. A read in a helper that
runs before the binding's statement has run is the uninitialized-access
error, reported at compile time where the call graph shows it. A file with
`fn main` has no top-level statements, and nothing here applies to it.

```
var count = 0
fn bump(): count = count + 1
bump()
print(count)            // 1
```

**Interactive sessions (D286).** An interactive submission executes in a persistent frame. It is always the body of an implicit main, and declaring `fn main` in one is an error (D299). Its top-level bindings are persistent session-frame locals with ordinary move, initialization, and destruction rules — not module globals (imported module globals retain §9.1c / D52). A helper captures a frame local under D184: it observes or mutates the binding and never consumes it. Cell-top-level views are lexical to their submission and end at the submission boundary. A later submission may replace a top-level binding by a fresh declaration (§29.8); editing a declaration and submitting it again replaces a session definition, whereas declarations present together in one source are checked together.

**Changes and earlier code (D296).** A submission is not refused when compiled because of what code from earlier submissions uses: it may move a binding that such code names, or replace it by a declaration of another type or mutability. A change invalidates code, never data: a value keeps its type and methods until it is moved or replaced, and no submission runs again by itself. Earlier code that names a replaced binding uses the new value when the type is unchanged. When the type has changed, when the binding has no value, or when the code assigns to a binding that is now immutable, that code panics before the use. The message names the binding, any submission that changed it, and the submission(s) to run again.

**Values in use (D296).** A value is in use while a view of it is live in code that has not finished. Moving a value or changing it in place while it is in use is an error: at compile time when one submission shows both the view and the change, and otherwise a panic before the change, whose message names the code that uses the value. A fresh declaration may replace a binding whose value a suspended task or generator uses, if its initializer does not move or change that value. The binding has the new value at once, and the earlier value is destroyed when that use ends; a reset ends it by stopping the task or generator. A session binding is used only on the session's own thread; a use on another thread panics. §10.10 specifies how the panics of this rule and the previous one are contained.

**One-way script guarantee.** For a With script that passes Restart and Run All, ordinary `with run` on the same program with the same project, inputs, and environment produces the same explicit output and effects, or refuses the program at compile time: a script is checked whole, so it can be refused for a use that a session would allow or would stop at run time. Automatic presentation of a final expression belongs to the interactive client and must preserve the script's observable effects, including evaluation count, writes, and resource lifetimes. The converse is false: a script may hold a view across a marker while an interactive submission ends views at the submission boundary. Both contexts support top-level `.await`.

*Status (D286): normative (v7.110); implemented on macOS in the session compiler, Linux and Windows open (#3994, #3995). Status (D296): normative (v7.113); not implemented: the session compiler still refuses a submission that moves or retypes a binding earlier code uses. Status (D297, main does not move a binding a function names): normative (v7.114); not yet implemented. Status (D299, a submission is always an implicit main): normative (v7.116); not yet implemented: a submission that holds only `fn main` runs it.*

### 29.16 Comments

A comment begins with `//` and ends at the end of its line. There is no block comment. `//` inside a string, character or regular-expression literal does not begin a comment. A comment that begins `///` is documentation: the `///` lines above a declaration, with only blank lines among them and between them and it, are together that declaration's documentation. A comment that begins `//!` is a directive read by a tool. Three other comments have a role: a comment in a `contract` or `convention` declaration is a citation (§31.3), `// %%` begins a notebook cell, and `// fmt:` directs the formatter. Every other comment is prose: no tool reads it, and removing it does not change the program.

*Status (D288): normative (v7.111); implemented. `with fmt --strip-comments` removes the comments that are prose.*
