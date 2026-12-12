# 15. Strings

### 15.1 String Types

**There are two string types you need to know:**

| Type | What it is | When to use |
|------|-----------|-------------|
| `str` | Owned, heap-allocated, UTF-8 string | Storing strings, struct fields, return values |
| `&str` | Borrowed view into a string | Function parameters, read-only access |

That's it. `str` for owning, `&str` for borrowing. Everything else
is an implementation detail or FFI-specific.

**UTF-8 invariant (D274):** Every `str` and `&str` holds valid UTF-8
(RFC 3629: no overlong encodings, no UTF-16 surrogates U+D800–U+DFFF, no code
points above U+10FFFF, no truncated or stray continuation bytes). Safe With
code cannot construct an invalid-UTF-8 `str` or `&str`. Operations that produce
a `str` from valid text (literals, f-strings, `++`, `join`, `collect[str]()`
over `str`/`&str` via `impl FromIter[str] for str`, §13.2b) preserve the
invariant without runtime re-validation; `str` does **not** implement
`FromIter[u8]` or `FromIter[u32]`. Operations that enter `str` from arbitrary
bytes (`[]u8`, `List[u8]`, `CStr`, foreign C strings) spell the encoding
boundary explicitly:

- `str.from_utf8(bytes: []u8) -> Result[str, Utf8Error]` validates RFC 3629
  UTF-8 and copies into an owned `str`, or returns `Err(.InvalidAt(offset))`
  naming the first ill-formed byte.
- `str.from_utf8_view(bytes: []u8) -> Result[&str, Utf8Error] from bytes`
  validates RFC 3629 UTF-8 and returns a zero-copy `&str` view tied to
  `bytes`, or `Err(.InvalidAt(offset))`.
- `str.from_utf8_lossy(bytes: []u8) -> str` explicitly replaces each
  ill-formed sequence with U+FFFD into an owned `str`.
- `StringBuilder` and `FixedString[N]` preserve UTF-8 inductively through
  `push_str(s: &str)`, `push_char(cp: u32)` (UTF-8-encodes a Unicode scalar
  `0..=0x10FFFF` excluding surrogates `0xD800..=0xDFFF`, panicking on
  non-scalars; on `FixedString[N]`, returns `false` without partial writes when
  capacity would be exceeded), and `try_push_char(cp: u32) -> bool` (returns
  `false` without mutating on non-scalar values, or on overflow for
  `FixedString[N]`), so `StringBuilder.to_str() -> str` and
  `FixedString.as_view() -> &str` remain infallible without re-validation.
- Raw byte buffers without a UTF-8 guarantee use `List[u8]` / `[]u8`.

```
type User { name: str, email: str }    // owned strings in structs
fn greet(name: &str): print(f"Hello, {name}")  // borrowed for reading
fn get_name -> str: "Alice"            // return owned string
```

**String literals** (`"hello"`) are `str` by default (owned). The
compiler is smart about this — when it can prove the string is only
read (never stored, never returned, never mutated), it may optimize
away the allocation and use a static reference internally.
You don't think about this. You write strings, the compiler does the
right thing:

```
let greeting = "hello"       // str — just a string
let user = User { name: "Alice", email: "a@b.com" }  // str fields
```

**When you explicitly want a borrowed view** (e.g., for performance
in a tight loop over slices), annotate it:

```
let view: &str = "hello"     // &str — static reference, no allocation
fn greet(name: &str): ...   // parameter context: callers can pass &str
```

**Advanced types** (you rarely need these directly):

| Type | What it is |
|------|-----------|
| `String` | Same as `str` — `str` is an alias for `String` |
| `StrView` | Same as `&str` — `&str` is an alias for `StrView` |
| `CStr` | NUL-terminated C string view (FFI only) |
| `CString` | Owned NUL-terminated C string (FFI only) |

### 15.2 Conversions

| From | To | How |
|------|----|-----|
| `str` | `&str` | auto-borrow or `.as_view()` |
| `&str` | `str` | `.to_owned()` (allocates) |
| `"literal"` | `str` | direct (default) |
| `"literal"` | `&str` | when type context is `&str`, zero-cost static ref |
| `str` | `CString` | `.to_cstring()` (appends NUL) |
| `CString` | `CStr` | `.as_cstr()` |
| `CStr` | `CString` | `.to_owned()` (allocates raw NUL-terminated copy) |
| `CStr` | `[]u8` | `.as_bytes()` (borrows bytes before NUL) |
| `CStr` | `Result[&str, Utf8Error]` | `.to_str()` (validates UTF-8) |
| `CStr` | `str` | `.to_str_lossy()` (replaces ill-formed UTF-8 with `U+FFFD`) |
| `str` / `&str` | `[]u8` | implicit at `[]u8` demand (§3.8), `s as []u8`, or `.as_bytes()` (infallible zero-copy view) |
| `[]u8` | `Result[str, Utf8Error]` | `str.from_utf8(bytes)` (validates UTF-8, owned; `bytes as str` is a compile error, D204) |
| `[]u8` | `Result[&str, Utf8Error]` | `str.from_utf8_view(bytes)` (validates UTF-8, zero-copy) |
| `[]u8` | `str` | `str.from_utf8_lossy(bytes)` (replaces ill-formed UTF-8 with `U+FFFD`) |

### 15.3 String Literals

String literals like `"hello"` default to owned `str`. You never
need a type annotation to use a string:

```
// These all just work — no annotations needed
let name = "Alice"
let config = ServerConfig { host: "localhost", port: 8080 }
fn get_name -> str: "Alice"

fn register(name: str): ...
register("Alice")                                          // just works

// Passing to fn(&str) auto-borrows (no allocation):
fn greet(name: &str): print(f"hello {name}")
greet("world")                               // OK: str auto-borrows to &str

// Explicit &str for zero-cost static reference:
let view: &str = "hello"                     // no allocation, static memory
```

**How it works:** Type context decides the storage class
deterministically.

- In `&str` context, the literal is a zero-cost static reference.
  This guarantee is unconditional.
- In owned `str` context, the literal produces an owned `str` and may
  allocate. The compiler may elide the allocation when the owned value
  is observably equivalent to a static immutable string, but elision
  is an optimization, never a guarantee — code that requires zero
  allocation must use `&str` context.

Performance-sensitive code that requires zero allocation should use an
explicit `&str` annotation or pass to an `&str` parameter for guaranteed
zero-cost static storage.

When the type context is `&str` (function parameter, explicit
annotation), the literal is a zero-cost static reference with no
allocation. This guarantee is unconditional — it does not depend
on optimizer analysis.

```
let s = "hello"        // s: str (owned — the default)
let s: &str = "hello"  // s: &str (static reference, no allocation)
```

**F-string literals** (`f"user {id}"`) always produce `str`
(owned) because they must allocate to build the result. Plain
string literals (`"hello"`) do not support interpolation.

**C-string literals:** `c"hello"` produces a `&CStr` — a compile-
time reference to a NUL-terminated string in static memory. The NUL
byte is appended automatically by the compiler; the user does not
write `\0`:

```
// c"hello" is &CStr pointing to static "hello\0"
puts(c"hello".ptr)     // .ptr gives *const u8

// For dynamic C strings, use CString:
let name = CString.new("Alice")   // heap-allocates with NUL
puts(name.as_cstr().ptr)
```

`c"..."` does not support string interpolation. For dynamic C
strings, construct a `CString` from an owned `str`.

**String literal escapes and UTF-8 validation (§29.7):** String literals
(`"..."`, `f"..."`, `"""..."""`, `r"..."`) are validated as well-formed UTF-8
at compile time. `\x00` through `\x7F` (ASCII) and Unicode scalar escapes
`\u{H...}` (1–6 hex digits, excluding surrogates and values above `U+10FFFF`)
are accepted; `\x80` through `\xFF` is a compile-time error in `str` literals
(use `\u{...}`, a byte array `[0x80u8, ...]`, or `c"..."`). C-string literals
(`c"..."`) accept both `\x00`–`\xFF` raw bytes and `\u{H...}`.

`CStr` makes no UTF-8 claim. Its conversions to With text are explicit:
`to_str()` validates UTF-8 and returns `Result[&str, Utf8Error]`, and
`to_str_lossy()` repairs ill-formed sequences into an owned `str`. `to_owned()`
copies the NUL-terminated bytes into an owned `CString` without claiming UTF-8,
and `as_bytes()` views the bytes before the NUL as `[]u8`. No `CStr` becomes a
`str` silently. (An owned validated `str` is `cstr.to_str()?.to_owned()`.)

### 15.4 Formatted String Interpolation (F-Strings)

F-strings are the sole formatting mechanism in With. There is no
`printf`, no `format()` function, no format-string varargs. `print`
takes `str`. `f"..."` returns `str`. One way to format.

```
let s = f"elapsed: {secs:.3}s"
print(s)
print(f"count: {n}, flag: {flag}")
```

An f-string is a string literal prefixed with `f` containing
interpolation holes delimited by `{}`. Each hole contains an
expression and an optional format specification separated by `:`.
An f-string evaluates to `str`.

```
f"literal {expr} literal {expr:spec} literal"
```

The expression may be any With expression: variable, field access,
method call, arithmetic, index, function call. The format spec
controls how the value is rendered as text.

Literal `{` and `}` characters are written as `{{` and `}}`:

```
f"set = {{{val}}}"    // "set = {42}"
```

Plain string literals (`"hello"`) do not support interpolation.
F-strings may not be nested.

**Semantics:**

- Each `{expr}` is type-checked at compile time.
- Non-`str` expressions are converted to `str` by the built-in
  formatting functions, or, for a type with an `impl Display`, by that
  impl's `to_str` — `{p}` is what `print(p)` prints (D193).
- `++` concatenates sequences (§15.4.9); it does not format. Use
  f-strings to format values into strings.
- F-strings always produce owned `str` (they allocate).

#### 15.4.1 Format Specification Grammar

```
spec := [[fill]align][sign]['#']['0'][width]['.' precision][mode]
```

All fields are optional. Omitting the entire spec (`{expr}` with
no colon) uses the type's default display.

| Field | Syntax | Description |
|-------|--------|-------------|
| fill | any single byte except `{` `}` | Padding character (default: space) |
| align | `<` left, `>` right, `^` center | Alignment within width |
| sign | `+` always show sign, `-` negative only (default) | Sign display for numbers |
| `#` | literal `#` | Alternate form: `0x`/`0b`/`0o` prefix |
| `0` | literal `0` | Zero-pad shorthand (equivalent to `0>` fill+align) |
| width | positive integer | Minimum field width |
| precision | `.` followed by non-negative integer | Decimal places (floats) or max chars (strings) |
| mode | single letter | Rendering mode (see below) |

The fill character is only recognized when followed immediately by
an align character (`<`, `>`, `^`). Otherwise the character is
parsed as a later field. This matches Python's rule.

#### 15.4.2 Modes

| Mode | Valid types | Meaning | Example |
|------|------------|---------|---------|
| `d` | integers | Decimal (default for integers) | `42` |
| `x` | integers | Lowercase hexadecimal | `2a` |
| `X` | integers | Uppercase hexadecimal | `2A` |
| `b` | integers | Binary | `101010` |
| `o` | integers | Octal | `52` |
| `f` | floats | Fixed-point | `3.140000` |
| `e` | floats | Scientific notation | `3.14e+00` |
| `g` | floats | C general format, six significant digits by default | `3.14` |
| `s` | strings | String (default for strings) | `hello` |
| `?` | any type | Debug representation | `Point { x: 1, y: 2 }` |

#### 15.4.3 Integer Formatting

Default (no spec): decimal with no padding.

```
f"{42}"          // "42"
f"{-7}"          // "-7"
```

Hex, binary, octal:

```
f"{255:x}"       // "ff"
f"{255:X}"       // "FF"
f"{255:#x}"      // "0xff"
f"{7:b}"         // "111"
f"{7:#b}"        // "0b111"
f"{63:o}"        // "77"
```

Width and zero-padding:

```
f"{42:8}"        // "      42"  (right-aligned by default)
f"{42:08}"       // "00000042"  (zero-pad)
f"{42:<8}"       // "42      "  (left-aligned)
f"{42:^8}"       // "   42   "  (centered)
f"{42:_>8}"      // "______42"  (custom fill)
```

Sign:

```
f"{42:+}"        // "+42"
f"{-42:+}"       // "-42"
```

Precision on integers is a compile-time error.

#### 15.4.4 Float Formatting

Default (no spec): C `printf("%g")` general format, with six significant
digits. Round to the requested significant precision first. If the rounded
scientific exponent is at least -4 and less than the precision, use fixed
notation; otherwise use scientific notation. Remove trailing fractional
zeros and an unnecessary decimal point. Default display is not a round-trip
serialization format. With uses a decimal point independent of locale.

For explicit `g`, precision specifies significant digits; omitted precision
is six and zero precision means one, as in C. When precision is specified
without a mode letter, the mode defaults to `f` (fixed-point).

```
f"{3.14}"          // "3.14"
f"{3.14159:.2}"    // "3.14"       (precision → fixed-point)
f"{3.14159:.2f}"   // "3.14"       (explicit fixed)
f"{3.14159:.2e}"   // "3.14e+00"   (scientific)
f"{3.14:+.2}"      // "+3.14"
```

Integer modes on floats are compile-time errors.

#### 15.4.5 String Formatting

Default (no spec): the string itself, unmodified.

```
let s = "hello"
let t = "hi"
let w = "hello world"
f"{s}"        // "hello"
f"{t:>10}"    // "        hi"  (right-align)
f"{t:<10}"    // "hi        "  (left-align, default)
f"{w:.5}"     // "hello"       (truncation)
```

Numeric modes on strings are compile-time errors.

#### 15.4.6 Boolean Formatting

Default: `true` or `false`. Only `?` mode and width/alignment
are valid. All other modes are compile-time errors.

#### 15.4.7 Debug Mode `:?`

Available for every type in the table below, every type composed of them,
and every type with an `impl Debug`. A value with no Debug form — a function
value, a closure, `dyn Trait`, a range, a `va_list` — is a compile error
under `:?` naming its type; it is never printed as a placeholder. Prints a
structural representation:

| Type | Debug output |
|------|-------------|
| integer | Same as default: `42` |
| float | Same as default: `3.14` |
| str | Quoted and escaped: `"a\"b"`, `"café"` |
| bool | `true` / `false` |
| struct | `TypeName { field: value, field: value }` |
| enum | `Variant`, or `Variant(payload, payload)` |
| `Option[T]` / `Result[T, E]` | `Some(value)` / `None`, `Ok(value)` / `Err(error)` |
| `List[T]`, array, slice | `[elem, elem]` |
| `HashMap[K, V]` | `{key: value, key: value}`, entries ordered by the Debug text of their keys |
| `BTreeMap[K, V]` | `{key: value, key: value}`, in key order |
| `HashSet[T]` | `{elem, elem}`, elements ordered by their Debug text |
| `Box[T]`, `Rc[T]`, `Arc[T]` | The value they hold, formatted with `:?`: `Box.new(5)` is `5` |
| raw pointer (`*const T`, `*mut T`) | Its address in hexadecimal: `0x16f3a2b40` |

```
f"{42:?}"        // "42"
f"{name:?}"      // "\"hi\""   (name = "hi")
f"{point:?}"     // "Point { x: 1, y: 2 }"
```

Debug is recursive: every struct field, enum payload, and collection
element is formatted with `:?`, so a value formats the same at every
depth. A type with an explicit `impl Debug` is formatted by its
`debug_str` at every depth; every other type uses the compiler-generated
form. `:?` needs no derive: `@[derive(Debug)]` provides the `Debug` trait,
for code that names it as a bound. A `str` is quoted and escaped: `"` as
`\"`, `\` as `\\`, and the control characters U+0000–U+001F and U+007F as
`\n`, `\t`, `\r`, `\0`, or `\xHH`; every other character, including
printable non-ASCII, appears as itself.

#### 15.4.8 Compile-Time Validation

All invalid type/mode combinations produce clear compile-time
errors:

| | `d` | `x/X/b/o` | `f/e/g` | `s` | `?` |
|---|---|---|---|---|---|
| **integer** | ✓ | ✓ | error | error | ✓ |
| **float** | error | error | ✓ | error | ✓ |
| **str** | error | error | error | ✓ | ✓ |
| **bool** | error | error | error | error | ✓ |
| **struct** | error | error | error | error | ✓ |

Using `{some_struct}` without `:?` is a compile-time error unless the
type has an `impl Display`, which then formats it (D193):

```
f"{player}"      // error: struct type Player has no default
                 //   display: give it an `impl Display`, or use :? for debug
impl Display for Player:
    fn to_str() -> str: f"{self.name} (level {self.level})"
f"{player}"      // "Ada (level 3)", as print(player) prints
f"{player:>20}"  // the display text, padded
```

#### 15.4.9 Concatenation (`++`, `++=`)

`a ++ b` concatenates two sequences into a new value: two `str` give a
`str`; any two of a `List`, a slice, a fixed array or a list literal, with
the same element type, give a `List[T]` (a `[T; N+M]` where one is
demanded). Both operands are observed and left untouched; at an operand's
last use the compiler reuses its buffer, so `xs = xs ++ more` costs only
the append. Elements that are not `Copy` are moved, so such an operand
must be at its last use or spelled `move`; otherwise write `.clone()`.

`a ++= b` extends `a` in place, and `v ++= [x]` appends one element.
`push` remains the method for a single element.

```
let greeting = "hello" ++ " " ++ "world"  // "hello world"
let msg = f"count: {n}" ++ "!"            // f-string ++ str
let all = defaults ++ extras              // defaults, extras still usable
args ++= ["-v"]                           // extend in place
```

To include non-string values in a string, use f-strings:

```
// Correct:
let s = f"value: {x}"

// Error:
let s = "value: " ++ x    // error if x is not str
```

### 15.5 Values from Text

Text converts to a type that implements `Parse` with `as`:
`"42" as i32` is the `i32` the text spells. `text.parse()` is the
same conversion reporting failure as a value: it returns `Option[T]`,
where `T` is the type demanded of its result, and is `None` where the
cast panics. The two accept the same text and give the same value;
they differ only in what failure is.

```
let n = line as i32               // panics on bad text
let n: i32 = line.parse() ?? 0    // None on bad text
```

A type is not called with text and is not a pipeline stage:
`i32("42")` and `"42" |> i32` are errors that name `"42" as i32`.
No type argument is written on `parse`: `text.parse[i32]()` is an
error that names `text as i32` (explicitly excluded from §11.2b so
`as` remains the single explicit-target spelling for text conversion).

**The whole text is the value.** Nothing is trimmed and nothing is
left over: `" 42" as i32` and `"42abc" as i32` fail. A value the
type cannot hold fails: one out of range, or a negative one for an
unsigned type.

**Integers** are read in one of two ways.

- With no base, in the cast and in `parse()`, the text is With's
  integer notation (§4.2.1): an optional `+` or `-`, then decimal
  digits, or `0x`, `0o` or `0b` in either case and digits of that
  base. `_` may stand between two digits. There is no type suffix,
  and a leading zero does not mean octal: `"042" as i32` is 42.
- `text.parse(base: N)`, 2 through 36, reads an optional sign and
  digits of that base, the letters in either case standing for 10
  through 35, with `_` between digits as above. No prefix is read:
  `"0b1".parse(base: 16)` is 177, and `"0x1".parse(base: 16)` is
  `None`, since `x` is not a digit. The cast takes no base.

```
"0x2A" as i32                                // 42
"2A" as i32                                  // fails
let n: i32 = "2A".parse(base: 16).unwrap()   // 42
```

**Floating-point values** are decimal: an optional sign, digits with
an optional point, an optional exponent (`1e3`, `1E-3`). The result
is the nearest value of the type. `inf`, `infinity` and `nan`, in any
case, are `T.inf` and `T.nan` (§4.1a); a sign may stand before the
infinities. Finite text too large for the type fails: it does not
become infinity. `nan(...)`, hexadecimal floats and a base are not
accepted.

**A failed cast is a panic** naming the type, the text and where the
cast is. A value out of range says so:

```
panic: cannot parse i32 from "abc"
  at main.with:12:17

panic: cannot parse u8 from "300": overflow
  at main.with:13:17
```

Text too long to print whole is cut short in the message.

The integer and floating-point types implement `Parse`. A program's
type does by `impl Parse for T`.

### 15.6 Text from Raw Bytes

Raw bytes (`[]u8`, `[]mut u8`, `List[u8]`, `[u8; N]`) carry no UTF-8 guarantee
and do not convert with `as` (D204): `bytes as str` is a compile-time error
that names `str.from_utf8`, `str.from_utf8_view`, and `str.from_utf8_lossy`.
Decoding is always explicit:

- `str.from_utf8(bytes: []u8) -> Result[str, Utf8Error]` validates UTF-8 and
  returns an owned `str`, or `Err(.InvalidAt(offset))`.
- `str.from_utf8_view(bytes: []u8) -> Result[&str, Utf8Error]` validates UTF-8
  and borrows `bytes` as `&str` without copying.
- `str.from_utf8_lossy(bytes: []u8) -> str` replaces every ill-formed sequence
  with `U+FFFD` into an owned `str`.

### 15.7 Output Functions

Four output functions. `print` and `eprint` append a newline.
`write` and `ewrite` do not.

| Function | Target | Newline |
|----------|--------|---------|
| `print(s)` | stdout | Always |
| `eprint(s)` | stderr | Always |
| `write(s)` | stdout | Never |
| `ewrite(s)` | stderr | Never |

```
print("hello")               // stdout: hello\n
print(f"count: {n}")         // stdout: count: 42\n
eprint("warning: not found") // stderr: warning: not found\n
write("loading...")           // stdout: loading... (no newline)
write(f"\r{pct}%")           // overwrite current line
ewrite("progress: ")          // stderr, no newline
```

All four take a single `str` argument. Formatting is done via
f-strings, not via the output function itself. There are no format
arguments, no varargs, no separator or end parameters.

```
let name = "alice"
let score = 42
print(f"{name}: {score}")    // alice: 42\n

// Multiple values: use f-strings, not multiple arguments
print(f"{x} {y} {z}")       // not print(x, y, z)
```

**`println` and `eprintln` do not exist.** `print` and `eprint`
always append a newline. Use `write` when raw output without a
newline is needed.

**Design rationale:**
- The overwhelmingly common case is line-terminated output
- Forgetting a newline produces garbled terminal output; forgetting
  to suppress one is harmless
- The `ln` suffix is visual noise on nearly every print call
- F-strings handle all formatting — no need for `sep`/`end` parameters
- `write`/`ewrite` are the explicit opt-in for no-newline output
  (progress bars, prompts, terminal control)

### 15.8 Regular Expressions

Regular expressions are first-class language surface, not a
CLI-only feature. (The one-liner behavior in §18.5b.6 is this
section applied to generated entry sources.)

**Regex literals.** `/pattern/flags` is a literal of type `Regex`
(`std.regex`):

```
let r = /hello/i
r.is_match("HELLO")                  // true
let words = /\w+/g
```

Flags: `g` (global), `i` (case-insensitive), `m` (multi-line),
`s` (dot matches newline), `x` (extended), `U` (ungreedy). An unknown
flag is a compile-time error. `u` is retired and refused: it asked for
what every pattern now does.
The pattern syntax is owned by `std.regex` (a PCRE2-derived engine),
which also defines the `Regex`, `Match` and `Captures` API: `compile`,
`compile_flags`, `is_match`, `find`, `find_all`, `captures`, `replace`, ...

**A pattern matches characters (D278).** A `str` is UTF-8 (§15.1), so a
regular expression matches Unicode scalar values, never bytes. `.` and a
character class match one whole character. `\w`, `\d`, `\s`, `\b` and
case-insensitive matching follow Unicode; `(?a)` in a pattern restricts
them to ASCII. A match begins and ends on a character boundary, and so
does the step past an empty match. A start offset inside a character is a
panic, as it is for a slice. A match the engine abandons (a match or depth
limit) is a panic, never "no match".

**Match operators.** `=~` (matches) and `!~` (does not match) test a
`str` against a `Regex`:

```
if line =~ /error/: alert(line)
if line !~ /debug/: keep(line)
```

Both produce `bool`. They sit at precedence level 3 with `==`/`in`
(§9.9) and are non-associative. The right operand may be a regex
literal or any `Regex` value.

**Capture bindings.** When the condition of an `if` (or a clause of
a chained `if let`, §9.7) is a **direct positive** match whose right
side is a regex literal, the captures bind in the success branch:
`$0` (whole match), `$1`..`$N` (numbered groups), and `$name` (named
groups, declared `(?<name>...)`):

```
if line =~ /status=(\d+)/:
    print($1)                         // scoped to this branch

if line =~ /^\[(?<level>ERROR|WARN)\]\s+(?<msg>.*)$/:
    log(f"{$level}: {$msg}")
```

This is a refutable-binding condition form, like `if let`: the
bindings exist only where the match succeeded. The `$` sigil keeps
captures in their own namespace — they can never collide with the
no-shadowing rule (§29.8). `!~` and compound boolean conditions do
not create capture bindings (nest the logic when combining capture
use with other conditions). For everything else — iteration over
matches, replacement, splitting — use the `std.regex` API
explicitly.

---

### 15.9 Typed JSON

The text conversions of §15.5 extend to structured data through
`std.json`. Its readers convert JSON text to typed values and its
writers convert values to JSON text. All four operations are fallible.
The expected result type or an explicit type argument determines the
read target (§11.2b).

```with
fn to_json[T: Serialize](value: &T) -> Result[str, JsonError]
fn to_json_pretty[T: Serialize](value: &T, indent: i64) -> Result[str, JsonError]
fn from_json[T: Deserialize](input: &str) -> Result[T, JsonError]
fn from_json_strict[T: Deserialize](input: &str) -> Result[T, JsonError]
```

The following signatures are the observing method in a `Serialize`
implementation and the associated function in a `Deserialize` implementation.

```with
fn serialize(out: JsonWriter) -> Result[JsonWriter, JsonError]
fn deserialize(input: JsonView) -> Result[Self, JsonError]
```

**Permissions.** The declaration determines permission to read and
permission to write independently. An explicit implementation controls
its direction. Existing derives remain valid. Automatic conversion
requires every part to support
the direction. It applies to shapes, records without `pub` and public
records whose fields are all public. A public record with any private
field requires a derive or implementation in the defining package,
even for a call within that package. Resource types and types with a
custom destructor never receive automatic conversion. A missing permission
is a compile error. The target-width integer diagnostic still applies.

**Mapping.** Integers, finite floats, booleans and strings map to the
corresponding JSON primitives. Lists map to arrays and string-keyed maps
to objects in iteration order. Records map to objects using field names.
A declared field may override its key with `@[json(name = "key")]`.
Writers emit declared fields in declaration order and shape fields in
the order of §4.3e.
An absent option writes null. A missing optional field or explicit null
reads as `None`. Required fields must be present. Null requires an option
or the dynamic null value. Strings and numbers never implicitly convert.

The ordinary reader ignores surplus fields and retains the last value
of a repeated key at its first position. The strict reader reports
either condition as an error at that key. A syntax error includes
the byte offset of the malformed input.
Missing fields, wrong kinds and invalid values report the offending
JSON Pointer path, including through arrays and nested conversions.
In path components, `~` and `/` appear as `~0` and `~1`. View
accessors report a wrong kind as an error and a missing key as null.
Document contents never cause a panic. Both writers report non-finite
floats and propagate nested failures without returning partial text.

**Numbers.** The public owned `Json` value has `Null`, `Bool(bool)`,
`Int(i64)`, `Float(f64)`, `Exact(ExactNumber)`, `String(str)`,
`Array(List[Json])` and `Object(HashMap[str, Json])` variants.

1. An integer token has neither a fraction nor an exponent. The token
   `-0` becomes `Exact` and both writers emit it as `-0`. Every other
   integer token becomes `Int` if it fits in `i64` and `Exact` otherwise.
   Thus `0` is `Int(0)`.
2. A token with a fraction or exponent is a decimal. It becomes `Float`
   if it has at most 17 significant digits and its nearest binary64
   value is finite and reproduces the token's decimal value when
   written to that many significant digits. The count runs from the
   first nonzero digit through the last digit of the significand,
   including trailing zeros. The exponent contributes no digits.
   Decimal zero retains its sign. Thus `-0.0` and `-0e0` are negative
   `Float` zeros. Both `0.1` and `0.10000000000000001` become the same
   `Float`. All other decimals become `Exact`, including
   `1.0000000000000001` and `1.234567890123456789012345`.
   A decimal with more than 17 significant digits is `Exact` even
   when its value is exactly representable in binary64.
3. Writers preserve value, kind and negative zero. A float's spelling
   includes a fraction or exponent. Different kinds compare unequal.
   Within `Exact`, equal mathematical values normalize, compare and hash
   equally regardless of spelling. Arithmetic on that variant is an error.

**Typed numeric reads.** A typed read converts the original token
directly to the target type. An integer target requires an integer
token in range. A decimal is an error even when its value is integral.

For an `f32` or `f64` target, an integer token must be exactly
representable in that type. A decimal rounds to the nearest value of
the target type, with ties to even (§15.5). Extra digits are accepted.
Underflow preserves the sign of zero. Overflow to infinity is an error.
For instance, `16777217` is an error for `f32`, while `16777217.0`
rounds to `16777216`. A conversion error identifies the field or
element by its JSON Pointer path.

`ExactNumber` has one private `str` field. Its public constructor,
`ExactNumber.new(text: &str) -> Result[ExactNumber, JsonError]`, validates
the entire RFC 8259 number grammar. A minus is optional. The integer
part is a single zero or a nonzero digit followed by digits. An optional
decimal point requires at least one following digit. An optional `e` or
`E` takes an optional sign and at least one digit. Digits are ASCII.
No whitespace or other bytes are permitted.

The constructor applies the same classification as the reader. It
succeeds exactly for valid tokens the reader classifies as `Exact`.
For example, it accepts `-0` and `1e400` and returns an error for
`42`, `1.0` and `-0e0`. The reader accepts all five. No public
operation can invalidate the text or change its classification.
Both writers must emit a token that reads back with the same value
and kind, even when the caller constructed the number directly.
