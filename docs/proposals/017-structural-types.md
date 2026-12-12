# Anonymous Records and Structural Types

**Status** — v0.17 language track. Layer 0 is on main. The [implementation stack](https://github.com/withlang-dev/with/pull/3918) includes the draft specification words, contract programs, compiler and library changes and a [runnable example](../../examples/structural-types.with). Review of the words and final verification are pending.
**Revision** — 2026-12-11. This revision incorporates Eric's six modifications below. The original observations describe the released compiler.

**Checked on v0.16.1 (2026-12-10), by running:**

- None of this is implemented. A brace literal with no type name is a parse error.
- `struct` is not a keyword. `type Name { … }` is nominal: two types with the same fields are refused for each other.
- `type Id = i64` is a transparent alias. There are 751 aliases of this form in the standard library and the compiler.
- Tuples are the only structural type that holds several values.
- Braces open a body or a block and nothing else. The map literal is `["a": 1]` and the map comprehension is `[k: v for k in …]`.
- Field shorthand works on declared types: `P { x, y }`.
- `extend i64:` adds a method. `extend Id:` on an alias is accepted and the method is then missing (a bug). `extend (f64, f64):` and `impl Trait for (f64, f64)` are parse errors.
- A recursive alias, `type Node = (i64, Option[Box[Node]])`, crashes the compiler (a bug).
- Reading JSON today panics on a wrong kind of value, a missing field and a malformed document. An integer above 2^53 is read back exactly.

## What is ruled and what is proposed

**Ruled (Eric, 2026-12-10).** These are directions. The specification's words are still to be written and blessed. Rulings 1 and 2 are Eric's own. The rest he ruled in one sentence, "I bless the points on which you both agree", meaning his reviewers and the agent who checked the design against the compiler. Rulings 3, 4 and 5 were put to him by name. Rulings 6, 8, 9, 10 and 11 were agreed in that discussion and fall under the sentence. Ruling 7 was confirmed, and rulings 12 to 18 made, in his rulings of the same day.

1. There is no `struct` keyword.
2. `type Point = { x: f64, y: f64 }` is legal. It is the alias form that exists, pointed at a shape. `type Point { … }` keeps its nominal meaning.
3. A brace literal builds a declared type when one is expected.
4. A shape behind a reference in a parameter is an implicit generic.
5. A field of a literal that nothing has constrained takes its type from the binding's uses, as D93 rules for collection literals.
6. Width applies at every site that demands a type and never inside a container.
7. A shape or a tuple may implement a trait its author owns and may be extended; both are made true for tuples and shapes together.
8. A recursive alias is refused. A declared type is how a recursive record is written.
9. A mismatch between a shape and a declared type says which is which. An implementation requiring its own identity on a shape alias suggests removing the `=`. A local trait can be implemented on the underlying shape (ruling 7).
10. A shape's layout is by alignment and then by name. A shape has no C layout.
11. Reading typed JSON returns a `Result`.

12. The brace table below: a record needs a colon or a comma; a brace holding one bare name is a block; the one-name form stays valid in a pattern.
13. A shape may be written as a generic bound, `[T: { name: str }]`. A shape behind a reference in a parameter is shorthand for it with an unnamed type parameter.
14. Duplicate keys in a JSON object: the last one wins; `from_json_strict` reports a duplicate as an error with its path.
15. An integer outside `i64` is preserved exactly. Reading into a typed field must be exact or fail. Modification 6 extends the same protection to decimals.
16. A declared type serializes in declaration order. A shape serializes in field-name order, not in layout order.
17. The existing accessors change with the new path: none panics on the content of a document. A wrong kind is an error and a missing key is null.
18. `std.json`'s owned value is the public enum with `Int(i64)` and `Float(f64)` and the variant of ruling 15: a deliberate exception to the sourcing rule (D37).

The first phase does not wait on rulings 14 to 18.

### Modifications ruled by Eric, 2026-12-11

1. A distinct shape takes a demanded literal directly. Existing values cross its boundary explicitly (§4.5, D153).
2. Width may copy values or transfer all resources. It never destroys a resource. The table under *Width* gives the refusal cases.
3. Byte-wise name order governs logical operations. Layout and initializer evaluation each have their own order. Patterns name fields.
4. The declaration controls automatic JSON permissions, independently in each direction. Resources and custom destructors exclude automatic conversion.
5. Both writers observe and can fail. Both traits propagate errors. A validated opaque type protects the exact-number variant.
6. Preserve number value and kind, including negative zero. Hold any number that would lose precision exactly. Measure the reader cost.

Law 14 (D283) applies to every conversion, including construction of `Json.Exact(ExactNumber)` by a caller.

## Summary

This proposal lets a program write structured data inline, without declaring a type first:

```with
let user = { name: "Alice", age: 30 }
```

The value is statically typed. Its type is a **shape**: a record identified by its field names and field types, not by a declared name.

The proposal adds:

1. **Anonymous record literals**, `{ name: "Alice", age: 30 }`.
2. **Shapes as types**, usable anywhere a type is written, including function signatures.
3. **Width**: a record with more fields can be given where a shape with fewer is expected.
4. **Derived traits** for shapes, by the rule tuples already follow.
5. **Typed JSON** through independent permissions to write and read.

It adds no keyword. `type` keeps both meanings it has today.

## Motivation

The most visible gap in everyday With is creating structured data. Every record must be declared and named before it is used, even when it is built once and consumed on the next line. A JavaScript programmer writes:

```javascript
const server = {
    host: "localhost",
    port: 8080,
    tls: { enabled: true, cert_path: "/etc/cert.pem" },
};
```

Today the same thing in With needs two type declarations before any logic. The field names and the types of the values are all in the literal.

```with
let server = {
    host: "localhost",
    port: 8080,
    tls: { enabled: true, cert_path: "/etc/cert.pem" },
}
```

### Goals

- Structured data can be written inline.
- The result is an ordinary static type. A misspelled field is a compile error.
- No boxing, no heap allocation, no runtime type information.
- JSON reads and writes typed values without boilerplate.

### Non-goals

- Adding or removing fields at run time.
- Implicit conversion between two declared types with the same fields.
- Keys that are not identifiers. Those belong in a `HashMap[str, V]`.

## The model: one keyword, two forms, and identity

With has one keyword for record types, and it stays that way.

```with
type Point { x: f64, y: f64 }      // declares a new type
type Coord = { x: f64, y: f64 }    // names a type that already exists
```

**`type Point { … }` declares a type.** This is today's meaning, unchanged. `Point` has its own identity. Another type with the same fields is a different type.

**`type Coord = { … }` is an alias.** This is today's alias form, the one in `type Id = i64`. The right side is a type that already exists, here a shape. `Coord` and `{ x: f64, y: f64 }` are the same type, and two aliases of the same shape are the same type.

**`type Meters = distinct { v: f64 }` creates an identity.** The word `distinct` is the exception to transparent aliasing. The underlying type may also be a shape alias. Ownership, destruction and representation follow §4.5. Width cannot remove the wrapper, and two wrappers never convert implicitly.

```with
type Dimensions = { v: f64 }
type Meters = distinct Dimensions
let literal: Meters = { v: 1.0 }
let shape: Dimensions = { v: 1.0 }
let measured = shape as Meters
let plain = measured as Dimensions
```

The literal has no prior identity. A binding already typed as `Dimensions` needs the cast, even where `Meters` is demanded.

### What identity is for

An ordinary alias introduces no identity. The declared form supplies one and can keep fields private. A distinct wrapper also supplies an identity, retaining its underlying representation and destructor.

| Needs a declared type | Why |
|---|---|
| Private fields and invariants | If anyone may write the fields, nothing can promise what they contain. `str` could not promise valid UTF-8. |
| A custom `Drop` | A destructor attached to a shape would attach to every record with those fields. |
| Implementing a trait the author does not own | Two packages could implement it differently for the same shape, and nothing could choose. |
| Staying distinct from a look-alike | `UserId` and `OrderId` have the same fields and must not mix. |

Everything else a shape can do. It can have extension methods, it can implement a trait in that trait's own package, and it can hold resources in its fields. See *Methods and traits*.

Recursion is the one further limit, and it is a choice, not a necessity: a recursive alias is refused (ruling 8). A list node is a declared type.

### Choosing

> Write a shape when the data is just its fields.
> Declare a type when the name means something the fields do not say.

```with
type Password { hash: str, salt: str }
type Login    { hash: str, salt: str }

fn authenticate(p: Password) -> Result[Session, AuthError]: …

let login = Login { hash: h, salt: s }
authenticate(login)      // error: Login is not Password
```

### Two diagnostics the split depends on

One character separates the two forms, so the messages carry the weight.

- An inherent `impl Coord`, custom `Drop` or foreign trait requiring a local type on a shape alias says “`Coord` is an alias for a shape. Remove the `=` to declare a type.” An `impl LocalTrait for Coord` applies to every alias of the shape. A second such implementation conflicts.
- A declared type given where a different declared type is expected, when their fields match: the message says both are declared types, that declared types do not convert, and names the alias form for data that should be interchangeable.

## Anonymous record literals

### Syntax

A record literal is a brace-delimited list of fields. A field is `identifier: expression`, or a bare identifier standing for `identifier: identifier`, as declared types already allow. A trailing comma is allowed. Literals nest.

```with
let user = { name: "Alice", age: 30 }
let p = { x, y }
```

A brace holding one bare name is a block. A one-field record is written `{ x, }` or `{ x: x }`.

### The type of a literal

A literal has the shape made of its field names and the types of its values.

```with
let a = { x: 1.0, y: 2.0 }     // { x: f64, y: f64 }
let b = { y: 4.0, x: 3.0 }     // the same type: field order does not matter
let c = { x: 1.0, z: 2.0 }     // a different type: different field names
```

Two shapes are the same type exactly when they have the same field names with the same field types. A repeated name is an error. Evaluate each initializer once in written order, including initializers for extra fields at a width site.

**A field nothing has constrained (ruling 5).** A number literal has no width of its own. The field's type comes from how the binding is used, as a collection literal's element type does under D93:

```with
fn older(u: { name: str, age: i64 }) -> bool: u.age > 40

let u = { name: "Alice", age: 30 }
older(u)                 // age is i64, from this use
```

Two uses that disagree are an error at the second, naming both. A field no use constrains takes the default an unconstrained literal already has. This is one rule for literals, not a second rule for records.

### A literal takes a declared type from context (ruling 3)

When a declared type is expected, a brace literal builds that type. The name does not need repeating.

```with
type Point { x: f64, y: f64 }

fn distance(p: Point) -> f64: …

distance({ x: 3.0, y: 4.0 })          // builds a Point
let origin: Point = { x: 0.0, y: 0.0 }
```

This is literal typing under Law 2, including a distinct shape demand (modification 1). A variable of type `Login` still cannot be passed as a `Password`, and private fields cannot be supplied outside their package. `Point { x: 3.0, y: 4.0 }` remains valid.

### Shapes in signatures

A shape can be written directly as a parameter or return type.

```with
fn greet(u: { name: str }) -> str: f"hello {u.name}"

greet({ name: "Alice" })

fn fetch_user(id: i64) -> Result[{ name: str, email: str }, HttpError]: …
```

### Field access and mutation

Fields are read with a dot. Mutation follows the existing rules for any record: a `var` binding may assign to a field, a `let` binding may not.

```with
var user = { name: "Alice", age: 30 }
user.age = 31
print(user.nmae)     // error: no field 'nmae' on { name: str, age: … }
```

### Patterns

Shape patterns name fields. Positional destructuring is refused. In a pattern `let { x } = point` binds `x`. The colon or comma rule applies only to expressions, where `{ x }` is a block.

```with
let { x, y } = get_point()
let { name, .. } = user

match pt:
    { x: 0.0, y: 0.0 } => "origin"
    { x, y: 0.0 }      => f"on the x axis at {x}"
    _                  => "elsewhere"
```

### All fields are required

A literal for a shape must give every field. Where a declared type gives defaults for its fields, a literal typed by that declared type may omit them.

## A shape is a tuple with named fields

With already has one structural type that holds several values: the tuple. A shape is defined as the same thing with names in place of positions. Shapes then inherit rules that exist and are tested:

- **Derived traits.** A shape gets what a tuple of the same component types gets under D95 and D96: equality, use as a key, and the observing traits its parts have. This document does not restate the list, so it cannot drift from the tuple rule.
- **Values and resources.** A shape whose fields are all values is a value (D120). A shape with a resource field owns that resource and drops it when the shape is dropped.
- **Views.** The componentwise rules for tuples apply to shapes: demand conversion (§3.8, D139), unannotated bindings (D179) and `Materialized[T]` (§3.8b). A `{ name: &str, file: &File }` behaves as `(&str, &File)` does.
- **Coherence.** A shape is non-nominal for the orphan rule (§11.4), as a tuple is.

For the componentwise rules, use the sequence of fields in ascending byte-wise field-name order. This order governs identity, comparison, hashing, reflection, formatting, serialization and destruction. It is independent of locale, layout and initializer order. Only tuples support positional destructuring.

## Width

A record with more fields may be given where a shape with fewer is expected. The source may be an anonymous record or a declared type.

```with
fn print_name(u: { name: str }): print(u.name)

print_name({ name: "Alice" })
print_name({ name: "Bob", age: 30 })

type User { name: str, age: i64, email: str }
print_name(user)                       // a User has a name
```

**Where it applies (ruling 6).** At every site that demands a type and is given a value: an argument, an annotated binding, a return, a field initializer. A wider value written into a narrower field is width like any other, and works by building the field's shape:

```with
type Line { start: { x: f64, y: f64 }, label: str }

let p = { x: 1.0, y: 2.0, z: 3.0 }
let l = Line { start: p, label: "a" }     // start is built from p's x and y
```

**Where it does not: inside another type.** Width converts a value at a demand site. It never makes one type equal to another. A `List[{ name: str, age: i64 }]` is not a `List[{ name: str }]`, and an `Option` or a tuple component is not narrowed either. The same holds for a record whose field has a wider type: `{ start: { x: f64, y: f64, z: f64 } }` is not a `{ start: { x: f64, y: f64 } }`. This is what "no depth" means: the outer record's own fields are matched by name, and each field's type must then be the same type.

**Only fields the caller can see count.** A declared type satisfies a shape through fields visible where the conversion is written. A private `name` is accessible within its package (D100). Outside it the diagnostic says the field exists and is private. All fields count in ownership checks, including hidden ones.

**By value (modification 2, revised 2026-12-12).** Observation is legal for borrowed records and records with a custom destructor. A borrowed source, a conflicting live view or a source with its own custom destructor rules out the consuming case alone.

| Selected fields | Unselected fields | Effect |
|---|---|---|
| All values | Any | Observe the source and copy the selected values. The source stays usable. |
| Include a resource | All values, possibly none | Consume the source whole. Transfer each selected field once and drop the unselected values. |
| Include a resource | Include a resource or a field with a custom destructor | Refuse and show an explicit destructure. |

Width never destroys a resource. Whole decomposition follows §2.2. There is no implicit field move. For a source `pair` owning two files, a call demanding only `input` should show the caller how to retain control of `output`:

```with
let { input, output } = pair
consume({ input, })
finish(output)
```

**Through a reference (ruling 4).** `fn f(u: &{ name: str })` cannot be satisfied by copying, and a wider record does not have the narrower one's layout. A shape behind a reference in a parameter is therefore an implicit generic bound: the function is compiled once for each record type it is called with, reads the field where that type keeps it, and costs nothing at run time. What follows from that, and has to be said in the specification:

- **Function values.** Such a function has no single address. Used as a value, it is instantiated at the record type the expected function type names, as any generic function is; with no record type known there, it is refused.
- **Across packages.** Its body crosses a package boundary the way a generic function's does, in the interface.
- **Exported to C.** Refused: a foreign caller has no record type to instantiate it with.
- **Trait methods.** It follows the rule for a generic method, including where that rule excludes a method from `dyn`.
- **Code size.** One copy per record type it is called with. Passing the narrowed shape by value is the way to share one.

**A `mut` parameter of shape type** is compiled the same way, for the same reason: a copy would lose what the callee writes.

**A reference anywhere else.** A binding, a field or a return type of `&{ name: str }` cannot be generic. It needs a record of exactly that shape; a wider one is refused, and the message names the by-value form.

**The bound, written out (ruling 13).** Ruling 6 stops width at a container: a `List[User]` is not a `List[{ name: str }]`. "Print every user's name" is one of the first things someone will write, and the implicit generic is already the mechanism that answers it. The bound can be written:

```with
fn print_names[T: { name: str }](users: &List[T]):
    for u in users: print(u.name)
```

`T: { name: str }` reads "any record with at least a `name: str`". A shape behind a reference in a parameter is then defined as shorthand for this, with a type parameter the programmer did not have to name. The earlier text deferred this as bounded structural generics; ruling 4 needs the mechanism, so the two are one feature.

A shape bound combines with trait bounds by `+`, in any order, and a parameter has at most one shape bound: `[T: { name: str } + Display]`. Two shapes are written as one, `{ name: str, age: i64 }`. A `where` clause accepts the same form. As with a trait bound, the bound states a requirement on the argument. Each instantiation checks the body against the concrete type, including its other visible fields and methods.

**A consequence.** Adding a field preserves a call only where the width and ownership rules still hold. An exact reference, an invariant container and an ABI contract give no such guarantee.

## Methods and traits

A shape has no home package, and that decides what can be attached to it.

- **Extension methods: yes.** Under §11.4 an `extend` block may extend any type and is scoped by import. That includes a shape, a tuple, or an alias of either. Two extensions of the same shape that collide follow the ordinary ambiguity rule.
- **A trait the author owns: yes.** The orphan rule allows an impl where the trait is local, as for any non-nominal type.
- **A trait the author does not own: no.** Declare a type.
- **`Drop` and private fields: no.** Declare a type.

```with
type Coord = { x: f64, y: f64 }

extend Coord:
    fn length() -> f64: sqrt(self.x * self.x + self.y * self.y)
```

Layer 0 fixed aliases of targets that already carry methods. The current diagnostic on a tuple alias remains until layer 6 adds tuple and shape targets together.

## Representation

A shape has ordinary inline record representation. Lay out fields by decreasing alignment, breaking ties by ascending byte-wise name. Equal shapes share a layout on a given target. Layout never determines logical order. There is no boxing or runtime type information.

A shape has no C layout and cannot cross a C boundary. A program that needs a particular field order declares a type.

## Empty braces

`{}` in expression position is an empty block. There is no empty shape. The empty map remains `[:]`. A marker with no data is a declared type.

## Braces: what opens what (ruling 12)

Today a brace opens a body, a block, or a record update (`{ base with x: 1 }`). This proposal adds the record literal and the shape type. Maps are written in square brackets, so they are not in this table.

**The rule.** Honor body, pattern and type positions first. At an expression start recognize record update (§4.3) before the block fallback. An identifier followed by `:` or `,` opens a record. Otherwise the brace opens a block.

| Position | Example | Opens |
|---|---|---|
| After a `fn` signature | `fn origin() -> Point { … }` | The body |
| After `if`, `while`, `for`, `match`, `else` and their conditions, and after `unsafe` | `if ready { go() }` | The body |
| A type position | `fn f(u: { name: str })` | A shape |
| After `=` | `let u = { name: n }` | A record |
| After `return`, as an argument, in a list | `send({ id: 1 })` | A record |
| After `=>` in a match arm or a lambda | `x => { name: x.name }` | A record |
| After `:` of a colon-form body | `fn origin(): { x: 0.0, y: 0.0 }` | A record |
| Inside an f-string interpolation | `f"{ { x: 1 }.x }"` | A record, inside the interpolation's own braces |
| An expression followed by `with` | `{ p with x: 3.0 }` | A record update (§4.3), as today |
| Remaining expression starts | `let n = { let a = f(); a + 1 }`, `x => { x }` | A block |

No other existing code changes meaning. A loop or block label is written with a tick (`'outer:`), so it cannot be read as a field. In the tree on 2026-12-10, a brace holding one bare name appears after a header, after `unsafe`, and as field shorthand on a declared type (`Tok { n }`, 59 times), and in no other position.

**The ambiguous rows, and what each does.**

- **A record at the start of a condition.** `if { ready: true }.ready { … }` reads the first brace as the body. It is refused with: "a record literal cannot begin a condition; put it in parentheses".
- **A brace body whose first statement looks like a field.** `fn origin() -> Point { x: 0.0, y: 0.0 }` is a body, and `x: 0.0` is not a statement. It is refused with: "this brace opens the function's body; to return a record write `{ { x: 0.0, y: 0.0 } }` or use the colon form".
- **A brace holding one bare name.** `{ x }` is a block that yields `x`, as it is today. `x => { x }` and `Some(v) => { v }` compile now and keep their meaning; read as one-field records they would change silently, and a type error would not always catch it. This is the one place where field shorthand does not apply: a record needs a `:` or a `,`.
- **A lambda returning a record.** `x => { name: x.name }` is a record. This is the row where JavaScript reads a block; here the token rule applies as everywhere else.

## JSON

Typed JSON is the first practical use of shapes, because a shape maps directly onto a JSON object.

### Functions

```with
fn to_json[T: Serialize](value: &T) -> Result[str, JsonError]
fn to_json_pretty[T: Serialize](value: &T, indent: i64) -> Result[str, JsonError]
fn from_json[T: Deserialize](input: &str) -> Result[T, JsonError]
fn from_json_strict[T: Deserialize](input: &str) -> Result[T, JsonError]
```

The target of `from_json` is given by the expected type or by an explicit type argument (§11.2b).

```with
let cfg: Config = from_json(text)?
let user = from_json[{ name: str, email: str }](body)?
```

### What changes in `std.json`

Both traits become fallible. Migrate the existing implementations, generated derives and callers together. Existing derive annotations continue to work. Propagate errors from nested calls with their paths.

```with
// Serialize implementation
fn serialize(out: JsonWriter) -> Result[JsonWriter, JsonError]
// Deserialize implementation
fn deserialize(input: JsonView) -> Result[Self, JsonError]
```

### What can be serialized

- Integers, floats, `bool`, `str`.
- `Option[T]`: `null` when absent.
- `List[T]`: an array.
- `HashMap[str, V]`: an object.
- An eligible record or shape becomes an object.
- `Json` itself.

**Permissions by declaration (modification 4).** Apply the following independently to `Serialize` and `Deserialize`. All parts must support the requested direction for automatic conversion. A missing permission is a compile error at the demand.

| Declaration | Automatic conversion |
|---|---|
| Shape | Yes |
| Record without `pub` | Yes |
| `pub` record with every field `pub` | Yes |
| `pub` record with any private field | Only the defining package can opt in by derive or implementation |
| Resource type or type with its own destructor | Never automatic, regardless of the rows above |

The declaration gives the same answer in every calling package. An explicit implementation controls its direction. Permission to write grants no permission to construct. Preserve the D114 diagnostic for target-width integers.

### Field names

Field names are the JSON keys. A declared type may rename a field with an attribute; a shape cannot carry attributes.

```with
type User:
    @[json(name = "firstName")]
    first_name: str
```

### Reading

- A required field that is absent is an error.
- An `Option` field that is absent is `None`.
- Extra fields are ignored; `from_json_strict` reports them.
- A key that appears twice takes its last value; `from_json_strict` reports the duplicate, with its path (ruling 14).
- An integer is read as an integer. A value that does not fit the target type is an error, never a rounding. An integer too large for `i64` is read exactly into a wider target (`u64`, `i128`, a big integer) when the field is one (ruling 15).
- A typed float target requires an exactly representable value for an integer token. A decimal rounds directly to the target width, ties to even. Underflow retains the sign of zero. Overflow and an inexact integer report the field's path. See the [typed reads ruling](017-structural-types/typed-reads.md).
- No conversion between strings and numbers is ever performed.
- `null` is `None` for an `Option` and an error otherwise.

### Errors

```with
enum JsonError:
    Syntax(message: str, offset: i64)
    TypeMismatch(expected: str, got: str, path: str)
    MissingField(field: str, path: str)
    InvalidValue(message: str, path: str)
```

`path` is a JSON Pointer such as `/user/name`.

### Writing

A declared type writes its fields in declaration order. A shape uses ascending byte-wise field-name order. Both writers observe the input. Both return an error with the offending path for non-finite floats, including those in `Json.Float`, and propagate custom serializer errors. Neither substitutes null nor returns partial text.

### Unknown shapes: `Json` (ruling 18)

```with
enum Json:
    Null
    Bool(bool)
    Int(i64)
    Float(f64)
    Exact(ExactNumber)
    String(str)
    Array(List[Json])
    Object(HashMap[str, Json])
```

This is `std.json`'s one owned value, and a deliberate exception to the rule that the library's engines are migrated (D37): a value type this small must be matchable, typed JSON derives against it, and a program that only reads JSON should link no query engine.

- The integer token `-0` becomes `Exact`. Both writers emit `-0` to keep its sign and integer spelling. Every other integer fitting `i64` becomes `Int`, including `0`. Integers outside that range go directly to `Exact`, including powers of two.
- A fraction or exponent marks a decimal. A decimal with at most 17 significant digits becomes `Float` when the nearest binary64 is finite and reproduces the decimal value at the token's own precision. This includes `0.1`, `0.10000000000000001`, `1.00` and `1e0`. Both writers preserve negative zero and use a fraction or exponent to keep the kind.
- All other decimals become `Exact`, including `1.0000000000000001`, `1e400` and `1e-4000`. No number is silently rounded. The writer preserves value and kind, not insignificant zeros.
- Across numeric kinds values compare unequal, including `Int(1)` and `Float(1.0)`. Within `Exact`, normalize by mathematical value. For example `10e399` and `1.00e400` compare and hash equally. Normalize coefficient and exponent without expanding enormous powers of ten or truncating the exponent. Arithmetic on `Exact` is an error.
- A map iterates in insertion order (D96), so an object keeps the order its keys were read in. A duplicate key keeps its first position and its last value.

**Constructing an exact number.** `ExactNumber` has one private `str` field.
`ExactNumber.new(text: &str) -> Result[ExactNumber, JsonError]` validates the entire RFC 8259 number token and applies the reader's classification. It accepts exactly the tokens that read as `Json.Exact`. There is no unchecked public constructor or mutable text access. Equality uses normalized values, while the stored spelling must preserve the kind on a round trip.

| Token | Reader | `ExactNumber.new` |
|---|---|---|
| `0`, `42` | `Int` | Error |
| `-0` | `Exact`, written as `-0` | Success |
| `-0.0`, `-0e0` | `Float` with negative sign | Error |
| `0.1`, `1.00`, `1e0` | `Float` | Error |
| `9223372036854775808`, `1.0000000000000001`, `1e400` | `Exact` | Success |
| `01`, `+1`, `1.`, `1e`, `NaN` | Error | Error |

For example, `100000000000000000000` is an integer outside `i64`.
Writing it as `1e20` would preserve the mathematical value but change
the kind from `Exact` to `Float`. Both writers must keep the integer form.

**Reader cost.** The [integrated reader measurement](017-structural-types/README.md#layer-7-integrated-reader) found a median increase of 4 ns per number on short decimals and 115 ns on a document with a quarter of the tokens at 16 or 17 significant digits. The four review cases cost 174 ns extra per number. The report includes the extreme-exponent case and the original baseline.

**Queries.** The decNumber pass-through and refusal before inexact arithmetic or comparison are specified in [the query proposal](017-from-query-expressions.md). The same exact variant carries the widened domain. There is no second owned JSON type.

`Json` may be a field of an otherwise typed record, for example a known envelope with an unknown payload.

```with
type Response = { status: i64, headers: HashMap[str, str], body: Json }
```

### The accessors that exist (ruling 17)

`JsonView.as_i64`, `as_str`, `as_bool`, `as_f64` and `field` panic today on a wrong kind of value or a missing key. They change with the typed path: a wrong kind is an error, a missing key is null, and nothing panics on what a document contains. The tree has 6 calls of the `as_` accessors and 27 of `field`, in 11 files (counted 2026-12-10), so the change is small.

## Examples

### Configuration

```with
type Config = {
    server: { host: str, port: i64, tls: { enabled: bool, cert_path: Option[str] } },
    logging: { level: str, targets: List[str] },
}

fn load_config(path: &str) -> Result[Config, ConfigError]:
    let text = fs.read_file(path)?
    from_json[Config](text).map_err(ConfigError.InvalidJson)
```

### A payload built inline

```with
let payload = {
    user: { name: "Alice", age: 30 },
    action: "create",
    metadata: { source: "web", retries: 3 },
}
send(to_json(payload)?)
```

### A boundary that must hold

```with
type Password     { hash: str, salt: str }
type SessionToken { token: str, expires_at: i64 }
```

## Mission fit

**Law 14.** *Test: What can the caller observe, rely on, or still do before and after? For every difference, where did the program authorize it?* A literal acquires the demanded identity. An existing value keeps its own until explicitly cast. Selecting one file gives no authority to close another. A private field of a public record needs its author's permission to cross the JSON boundary. Storage choices preserve numeric value and kind.

**Law 1.** *Test: does this make the programmer state something the compiler can establish, or something with no consequence?* Today a record used once needs a declared name, and the name has no consequence: nothing else refers to it. The literal already holds the field names and the values' types. The alias form states a name only when the programmer wants one.

**Law 2.** *Test: is this "the compiler figures X out from context" written as an instance of this law, with both guardrails and the order?* Three things here are demand propagation and nothing else. A brace literal demanded as a declared type builds it: a demand binding what the expression leaves open, with exactly one way to do it. A field's width comes from the binding's uses, as D93 already rules. Width is a conversion between two known types at a demand site, which is why it never reaches inside a container and never guides inference.

**Law 9.** *Test: is this route still the unique way to say something, or a habit?* A `struct` keyword would be a second spelling of what `type Name { … }` says. A second rule for record literals beside D93 would be a second route for one question. `Point { x: 1.0 }` beside `{ x: 1.0 }` under a demand is the one place two spellings remain; the first is the only spelling where nothing is demanded, so it is not a habit.

**Law 7.** *Test: did I make the success condition true by doing the work, or by redefining it?* A shape behind a reference is compiled per record type. Reading JSON reports a wrong kind of value and an integer that does not fit. Only a decimal read into a declared float target authorizes rounding to that width.

**Law 11.** *Test: is this needed to keep a guarantee, or does it only protect the programmer from themselves?* Declared types do not convert to each other. That is needed for a guarantee: a type with an invariant or a resource must not be forged from its fields. For plain data the protection would only be from oneself, and the alias form is how the programmer says so.

## Rejected alternatives

- **A `struct` keyword.** A second keyword for what `type Name { … }` already says.
- **Making `type Name { … }` structural.** It would silently make every existing type interchangeable with its look-alikes.
- **`HashMap[str, Any]` as the literal's type.** Boxes every value and moves typos to run time.
- **Each literal a distinct nominal type.** A literal could then never cross a function boundary.
- **Implicit conversion between declared types with the same fields.** Unnecessary once a shape can be named with an alias, and it would remove the protection `UserId` and `OrderId` have by default.
- **Parenthesised named tuples, `(name: "Alice", age: 30)`.** Avoids the brace table, and gives up the syntax every JSON reader already knows.

## Implementation outline

| Layer | Work |
|---|---|
| 0 | Alias methods and recursive alias rejection landed in `8a3324681`. The three regression programs pass on the main tree. |
| 1 | Specification words and [contract programs](017-structural-types/README.md). |
| 2 | Canonical shape types across modules, layout, reflection and tuple derivation. |
| 3 | Literals, demand, brace diagnostics, patterns, mutation, updates and formatting. |
| 4 | Width, borrowing, whole decomposition and destruction. |
| 5 | Shape bounds, implicit generics, cross-package interfaces, function values, C and trait restrictions. |
| 6 | Extensions and trait implementations for shapes and tuples together. |
| 7 | Owned JSON, reader, accessors and the exact-number check. Repeat the layer 1 cost measurement on the integrated reader. |
| 8 | Derives, permissions, fallible traits and implementations, writing, strict reading and error paths. |
| 9 | Integration, guides, examples and the battery. |
