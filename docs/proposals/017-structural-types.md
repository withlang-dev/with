# Anonymous Records and Structural Types

**Status:** Proposal, not started; part of v0.17 (`017-plan.md`, the language track).
**Revision:** 2026-12-10. Replaces the text written against specification v6.6. The design was revised in discussion between Eric and his reviewers that day; this copy is the maintained one.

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
9. A mismatch between a shape and a declared type says which is which, and `impl` on an alias of a shape says to remove the `=`.
10. A shape's layout is by alignment and then by name. A shape has no C layout.
11. Reading typed JSON returns a `Result`.

12. The brace table below: a record needs a colon or a comma; a brace holding one bare name is a block; the one-name form stays valid in a pattern.
13. A shape may be written as a generic bound, `[T: { name: str }]`. A shape behind a reference in a parameter is shorthand for it with an unnamed type parameter.
14. Duplicate keys in a JSON object: the last one wins; `from_json_strict` reports a duplicate as an error with its path.
15. An integer too large for `i64` is preserved on read, never rounded and never rejected. `Json` has a variant holding the exact digits. Reading it into a typed field reads the digits into the target type exactly, or is an error. Arithmetic on the preserved form is an error, not a conversion.
16. A declared type serializes in declaration order. A shape serializes in field-name order, not in layout order.
17. The existing accessors change with the new path: none panics on the content of a document. A wrong kind is an error and a missing key is null.
18. `std.json`'s owned value is the public enum with `Int(i64)` and `Float(f64)` and the variant of ruling 15: a deliberate exception to the sourcing rule (D37).

The first phase does not wait on rulings 14 to 18.

**For Eric: two facts found while writing the specification's words.**

- **`type UserId = distinct i64` exists** (§4.5) and makes a new type with `=`. The rule "`=` names a type that already exists; braces without `=` make a new one" is therefore true of every alias except this one, where the word `distinct` is what makes the new type. The words below say it that way. `type Meters = distinct { v: f64 }` would then be a declared-like type over a shape; whether that is allowed is not ruled.
- **`{ base with field: value }` exists** (§4.3, record update). It is a third thing a brace opens in an expression today, beside a body and a block. It does not collide with the ruled table, because its second token is `with`, and it is added to the table as a row. It also works on a shape with no new rule.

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
5. **Typed JSON**: `to_json` and `from_json` for any type whose parts can be serialized.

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

The `=` means what it means everywhere else: the name on the left stands for the thing on the right. Braces without `=` mean a new thing is being made.

### What identity is for

The difference between the two forms is whether the type has an identity of its own. Four things require one, so they require the declared form:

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

- `impl` or a custom `Drop` on an alias of a shape: "`Coord` is an alias for a shape and cannot have this; remove the `=` to declare a type."
- A declared type given where a different declared type is expected, when their fields match: the message says both are declared types, that declared types do not convert, and names the alias form for data that should be interchangeable.

## Anonymous record literals

### Syntax

A record literal is a brace-delimited list of fields. A field is `identifier: expression`, or a bare identifier standing for `identifier: identifier`, as declared types already allow. A trailing comma is allowed. Literals nest.

```with
let user = { name: "Alice", age: 30 }
let p = { x, y }
```

A brace holding one bare name and nothing else is a block, not a one-field record (see the brace table). That record is written `{ x: x }`.

### The type of a literal

A literal has the shape made of its field names and the types of its values.

```with
let a = { x: 1.0, y: 2.0 }     // { x: f64, y: f64 }
let b = { y: 4.0, x: 3.0 }     // the same type: field order does not matter
let c = { x: 1.0, z: 2.0 }     // a different type: different field names
```

Two shapes are the same type exactly when they have the same field names with the same field types.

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

This is a literal typed by what is expected, as `[]`, a number literal and a variant shorthand already are. It is not a conversion between types. A variable of type `Login` still cannot be passed as a `Password`, and a type with private fields still cannot be built outside its module. `Point { x: 3.0, y: 4.0 }` remains valid.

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

Shapes destructure and match like other records. In a pattern a brace can only open a record, so the one-name form is allowed there: `let { x } = point` binds `x`. The rule that a record needs a `:` or a `,` is about expressions, where `{ x }` already means a block.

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

Where a tuple rule and this document disagree, the tuple rule wins and the document is wrong.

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

**Only fields the caller can see count.** A declared type satisfies a shape through its fields that are visible where the conversion is written. A `User` whose `name` is private satisfies `{ name: str }` inside its own module and is refused outside it, with a message that says the field exists and is private.

**By value.** The callee's shape is built from the named fields. When those fields are values, building it only reads the source, and the source stays usable. When a record is consumed, its other fields are dropped as for any consumed value. The cost is the copy of the named fields; it is fixed by the type and involves no allocation.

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

A shape bound combines with trait bounds by `+`, in any order, and a parameter has at most one shape bound: `[T: { name: str } + Display]`. Two shapes are written as one, `{ name: str, age: i64 }`. Inside the function `T` has exactly the fields the bound names and the methods the trait bounds give; a field the record has and the bound does not name is not visible. A `where` clause accepts the same form.

**A consequence.** Adding a field to a returned shape does not break callers that name only the fields they use. Removing or renaming a field does.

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

None of this is true of tuples today: `extend (f64, f64):` and `impl Trait for (f64, f64)` do not parse, and `extend` on an alias loses its methods. Ruling 7 makes it true for tuples and shapes together; the alias defect is fixed on its own, before this.

## Representation

A shape compiles to a plain record on the stack. Its fields are laid out by alignment, largest first, and by name within one alignment, so two shapes with the same fields share a layout whatever order the source wrote them in and small fields waste no padding. There is no boxing and no runtime type information.

A shape has no C layout and cannot cross a C boundary. A program that needs a particular field order declares a type.

## Empty braces

`{}` in expression position is an empty block. There is no empty shape. The empty map remains `[:]`. A marker with no data is a declared type.

## Braces: what opens what (ruling 12)

Today a brace opens a body, a block, or a record update (`{ base with x: 1 }`). This proposal adds the record literal and the shape type. Maps are written in square brackets, so they are not in this table.

**The rule.** After a header that takes a body, a brace opens the body. In a position where a type is written, it opens a shape. Anywhere else an expression may start, the tokens after `{` decide: an identifier followed by `:` or `,` opens a record; anything else opens a block.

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
| Any of the above, not starting `identifier` then `:` or `,` | `let n = { let a = f(); a + 1 }`, `x => { x }` | A block |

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
fn to_json[T: Serialize](value: T) -> str
fn to_json_pretty[T: Serialize](value: T, indent: i64) -> str
fn from_json[T: Deserialize](input: &str) -> Result[T, JsonError]
fn from_json_strict[T: Deserialize](input: &str) -> Result[T, JsonError]
```

The target of `from_json` is given by the expected type or by an explicit type argument (§11.2b).

```with
let cfg: Config = from_json(text)?
let user = from_json[{ name: str, email: str }](body)?
```

### What changes in `std.json`

`Serialize` and `Deserialize` exist. `Deserialize` is `fn deserialize(input: JsonView) -> Self`: it cannot fail, so today a wrong kind of value, a missing field and a malformed document each panic. For `from_json` to return a `Result` (ruling 11) the trait's method returns one, and the existing implementations change with it. The panicking accessors on `JsonView` (`as_i64`, `as_str`, `field`) are a separate question, listed at the end.

### What can be serialized

- Integers, floats, `bool`, `str`.
- `Option[T]`: `null` when absent.
- `List[T]`: an array.
- `HashMap[str, V]`: an object.
- A shape, or a declared type, whose fields can all be serialized: an object.
- `Json` itself.

A type with a field that cannot be serialized is a compile error at the call.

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

A declared type writes its fields in declaration order. A shape writes them in field-name order, which is not its layout order (ruling 16). So the output of a shape does not depend on how the compiler laid it out, and the output of a declared type is what its author wrote.

### Unknown shapes: `Json` (ruling 18)

```with
enum Json:
    Null
    Bool(bool)
    Int(i64)
    Float(f64)
    BigInt(str)
    String(str)
    Array(List[Json])
    Object(HashMap[str, Json])
```

This is `std.json`'s one owned value, and a deliberate exception to the rule that the library's engines are migrated (D37): a value type this small must be matchable, typed JSON derives against it, and a program that only reads JSON should link no query engine.

- `Int` keeps a 64-bit integer exactly as written, which today's reader already does.
- `BigInt` holds the exact digits of an integer outside the `i64` range (ruling 15). The name is proposed: it says what the value is, and when `std.math` gains its big integer the payload can become that type. Arithmetic on it is an error; reading it into a typed field parses the digits into that field's type.
- `1` is an `Int` and `1.0` is a `Float`, and each is written back as it was read.
- A map iterates in insertion order (D96), so an object keeps the order its keys were read in. A duplicate key keeps its first position and its last value.

`Json` may be a field of an otherwise typed record, which is the common case: the envelope is known and the payload is not.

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
send(to_json(payload))
```

### A boundary that must hold

```with
type Password     { hash: str, salt: str }
type SessionToken { token: str, expires_at: i64 }
```

## Mission fit

**Law 1.** *Test: does this make the programmer state something the compiler can establish, or something with no consequence?* Today a record used once needs a declared name, and the name has no consequence: nothing else refers to it. The literal already holds the field names and the values' types. The alias form states a name only when the programmer wants one.

**Law 2.** *Test: is this "the compiler figures X out from context" written as an instance of this law, with both guardrails and the order?* Three things here are demand propagation and nothing else. A brace literal demanded as a declared type builds it: a demand binding what the expression leaves open, with exactly one way to do it. A field's width comes from the binding's uses, as D93 already rules. Width is a conversion between two known types at a demand site, which is why it never reaches inside a container and never guides inference.

**Law 9.** *Test: is this route still the unique way to say something, or a habit?* A `struct` keyword would be a second spelling of what `type Name { … }` says. A second rule for record literals beside D93 would be a second route for one question. `Point { x: 1.0 }` beside `{ x: 1.0 }` under a demand is the one place two spellings remain; the first is the only spelling where nothing is demanded, so it is not a habit.

**Law 7.** *Test: did I make the success condition true by doing the work, or by redefining it?* A shape behind a reference is compiled per record type, not refused and not silently copied. Reading JSON reports a wrong kind of value and an integer that does not fit; it never rounds and never invents a value.

**Law 11.** *Test: is this needed to keep a guarantee, or does it only protect the programmer from themselves?* Declared types do not convert to each other. That is needed for a guarantee: a type with an invariant or a resource must not be forged from its fields. For plain data the protection would only be from oneself, and the alias form is how the programmer says so.

## Rejected alternatives

- **A `struct` keyword.** A second keyword for what `type Name { … }` already says.
- **Making `type Name { … }` structural.** It would silently make every existing type interchangeable with its look-alikes.
- **`HashMap[str, Any]` as the literal's type.** Boxes every value and moves typos to run time.
- **Each literal a distinct nominal type.** A literal could then never cross a function boundary.
- **Implicit conversion between declared types with the same fields.** Unnecessary once a shape can be named with an alias, and it would remove the protection `UserId` and `OrderId` have by default.
- **Parenthesised named tuples, `(name: "Alice", age: 30)`.** Avoids the brace table, and gives up the syntax every JSON reader already knows.

## Implementation outline

**Before either phase.** Two defects in today's compiler: `extend` on an alias loses its methods, and a recursive alias crashes the compiler. Both are fixed on their own.

**Phase 1, shapes.**

- Parser: the record literal, the shape type, patterns, the brace table and its four diagnostics; `extend` and `impl` on a tuple or a shape.
- Types: a shape kind, interned across modules by its canonical field order; recursive aliases refused.
- Sema: literal typing, including by an expected declared type and by the binding's uses; width at demand sites; field access; the two diagnostics of the model.
- Generics: a shape behind a reference as an implicit bound, with the function-value, package-boundary and C-export rules above.
- Derivation by the tuple rule.
- MIR and codegen: a shape lowers as a record with the layout above.

**Phase 2, JSON.** The `Json` value, reader and writer. `Deserialize` returning a `Result`, with its existing implementations. Derived `Serialize` and `Deserialize` for shapes and declared types. The four entry points. Errors with paths. The rename attribute.

## Open questions

1. **`type Meters = distinct { v: f64 }`.** Whether a distinct type may wrap a shape. See the note for Eric above.
2. **How an integer survives jq.** Ruled as a condition, with the mechanism to be stated: `017-from-query-expressions.md`.
