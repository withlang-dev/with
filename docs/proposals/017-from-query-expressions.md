# `from` Query Expressions

**Status:** Proposal, not started; part of v0.17 (`017-plan.md`, the standard library track). Checked on v0.16.1: `from xs | where …` is a parse error.
**Revision:** 2026-12-10. Replaces the April 2026 text, which dispatched on two built-in backends, returned `null` for every mistake and had no in-memory part. That text is in this file's history.

## What is ruled

Eric, 2026-12-10. These are directions; the specification's words are still to be written and blessed.

1. **In memory first, behind a provider interface.** A backend is a type that implements an interface in the standard library. The compiler knows no backend by name (`017-plan.md`).
2. **`.field` names the element's field in every `from`.** A second source is named: `join o in orders on …`.
3. **`from` over a sequence is sugar for the existing pipeline stages.** `--expand` shows the pipeline. It has no semantics of its own.
4. **No `$` anywhere.** A column or field is always `.name`. A bare name is always a With local and is always passed as a bound parameter, never spliced into query text.
5. **Follow jq over `Json`.** A missing key is null; a wrong kind of value is an error; a typed source has no null. The error surfaces as a `Result`.
6. **A typed source is lazy; a `Json` source returns one `Json`.**
7. **Rows are records where the shape is known** (`017-structural-types.md`).
8. **One `Json`:** the public enum of `std.json`, with `Int`, `Float` and `BigInt`. An integer a double cannot represent survives a query that only passes it along, and a query that would change it fails loudly.

Everything else below is proposal, and the parts that go beyond the rulings are marked.

## The form

```with
from SOURCE | CLAUSE | CLAUSE …
```

`from` is an expression. The source is any With expression. Each clause is a keyword and its operands. Inside a clause:

- `.name` is a field of the current element.
- A bare name is a With local.
- A name bound by the query (`o` in `join o in orders`) is that source's element, and `o.name` is its field.

```with
let adults = from users | where .age >= min_age | order by .age | select { name: .name, age: .age }
```

Multi-line form: each clause on its own line, beginning with `|`.

## Over a sequence: sugar for the pipeline

The first thing built. `from` over anything iterable is rewritten to the stages that exist, and `with --expand` prints the rewrite.

| Clause | Becomes |
|---|---|
| `where COND` | `filter(it => COND)` |
| `select EXPR` | `map(it => EXPR)` |
| `order by KEY` | a stable sort by `KEY`; `desc` reverses it |
| `group by KEY` | grouping by `KEY`; each group has `.key` and its elements |
| `take N`, `skip N` | `take(N)`, `skip(N)` |
| `distinct` | `unique()` |
| `join o in OTHER on COND` | the pairs for which `COND` holds; `.name` is still the first source's field and `o.name` the second's |
| `count`, `sum EXPR`, `min EXPR`, `max EXPR`, `mean EXPR` | the reduction of that name |

In every row `.name` is `it.name`. The result is the lazy iterator the pipeline gives; a query over a local collection borrows it, so the result is a view, and `collect` gives an owned one (ruling 6).

Because it is only sugar, three things follow and need no rule of their own: the element type is whatever the sequence yields, a misspelled field is the ordinary "no field" error, and performance is the pipeline's.

A differential test compares each query with its hand-written pipeline.

## `.field` and the enum shorthand

With already writes an enum variant with a leading dot where an enum type is demanded (`.Active`). The two are separated by one rule:

> In a clause, `.name` is the element's field when the element has a field of that name. Otherwise it is the variant shorthand, under the usual condition that an enum type is demanded there.

```with
from tasks | where .status == .Active
```

`.status` is a field. `.Active` is not a field of a task, the left side demands a `Status`, so it is the variant. When an element has a field with the same name as a variant that could be meant, the field wins and the variant is written in full, `Status.Active`; the compiler says so in a note the first time, since nothing else would.

## Typed sources: rows are records

A table is a With value, declared with the shape of its rows:

```with
let users  = db.table[{ id: i64, name: str, age: i64 }]("users")
let orders = db.table[{ id: i64, user_id: i64, total: f64 }]("orders")

let big = from users
    | join o in orders on .id == o.user_id
    | where o.total > min_total
    | select { name: .name, total: o.total }
```

The result is a lazy sequence of `{ name: str, total: f64 }`. `min_total` is a local and becomes a bound parameter. A field the shape does not have is a compile error. Nothing is read from a database while the program is compiled: the shape is the program's statement, checked against the database when the query runs, where a mismatch is an error naming the column.

A table declared without a shape, `db.table("users")`, yields the provider's untyped row, read with `row.str("name")` as today.

**This goes beyond the rulings in one way:** the April text wrote `from db | select name, age | from users`, with the table named by a second `from` inside the query. Here the table is the source. It follows from ruling 4: a bare `users` must be a With local, so it is one.

## What a provider is

A provider is a type that implements the query interface in `std.query`. It receives the query as a value (the clauses, with each `.field`, each bound name and each captured local distinguished) and returns the result. The in-memory provider is the pipeline above. A SQL provider turns the value into text with numbered parameters and the locals as their values.

SQLite and SQL Server are both built in v0.17 so the interface is designed against two dialects: `LIMIT` and `TOP`, `?1` and `@p1`, their type mappings, and how each reports an error.

The compiler knows the interface and nothing else. It does not know SQL.

## Constructs brought for a ruling

Ruling 4 asked for any construct that cannot be written with "`.name` is a column, a bare name is a local". These are the ones:

1. **Functions inside a query.** `count`, `sum` and the rest are clause keywords above. A call such as `lower(.name)` in a `where` is a bare name that is neither a column nor a local value: it is a function. Proposed: a function call in a clause is a With function. The in-memory provider calls it; a SQL provider translates the ones its interface lists (`lower`, `upper`, `length`, `abs`, `coalesce`, …) and refuses any other at compile time, naming it.
2. **Writes.** `insert`, `update` and `delete` are not queries. Proposed: they are methods on a table that take a record and a condition written as a clause, and are designed after the read path: `users.insert({ name: n, age: a })`.
3. **Raw text.** A query the clauses cannot express is still available as the provider's own call with parameters, `db.query("…", args)`, as today. It is the escape hatch and it is not `from`.
4. **Subqueries.** A `from` expression is a value, so one can appear as a source or inside `where .id in (from …)`. A SQL provider must then recognise a nested query over its own database. Proposed for after the first version.

## `Json` as a source

`Json` is `std.json`'s enum (`017-structural-types.md`, ruling 18 there). Its provider follows jq's conventions and returns one `Json` (ruling 6):

```with
let names = from data | .users | where .age > 30 | .name
```

Over `Json`, a clause may be a bare path (`.users`, `.address.city`, `.items[0]`), and a path applied to an array applies to each element.

**Null and errors (ruling 5).**

| Situation | Result |
|---|---|
| A key the object does not have | null |
| An index past the end of an array | null |
| A field of null | null |
| A field of a number, a string or a boolean | an error |
| An index into an object, a key into an array | an error |
| Arithmetic or comparison between kinds jq does not define | an error |

The whole query's value is a `Result[Json, QueryError]`; the error names the path and the kinds. Typed sources have no null and no such error: a wrong field is a compile error.

**In a one-liner** the value of the body is its output, and the rule for a `Result` there is the one a script already has: `Ok` prints the value, `Err` prints the message to standard error and exits non-zero. So `with -e 'from stdin.json() | .users | .name'` either prints the names or says which path failed. `??` supplies a default where one is wanted.

**Integers (ruling 8).** jq's numbers are doubles. Two things make the condition true:

- **Passing along.** The `Json` provider is built on the jq corpus with its number-literal preservation (jq keeps a number's original text beside the double when it is built with decNumber, and writes that text back when the number was not changed). `Json.Int` and `Json.BigInt` enter jq as literals and come back as the same digits. This makes decNumber part of the v0.17 jq migration, not a later option as the plan says.
- **Changing.** An arithmetic or comparison operator applied to a number whose digits a double cannot represent exactly is an error naming the value, raised in the facade's overlay of jq's arithmetic, before jq rounds it.

Tested with an id above 2^53 and with one above the `i64` range: each is passed through `from data | .items | where .kind == "a" | .id` unchanged, and each is refused by `.id + 1`.

## What `from` is not

- **Not an ORM.** No object mapping, no schema migration, no model classes.
- **Not a second way to write a pipeline with its own behaviour.** Over a sequence it is the pipeline.
- **Not SQL in the compiler.** A provider writes the SQL.
- **Not a build-time database client.** Shapes are declared, not fetched.

## Order of work

1. The front end: parse the clauses, resolve `.field`, bound names and locals, type-check against the element.
2. The in-memory provider as the pipeline rewrite, `--expand`, and the differential tests.
3. The provider interface in `std.query`, extracted from what step 2 needed.
4. Records as rows (waits on structural types, phase 1).
5. The SQLite provider, then SQL Server through the same interface.
6. `Json` as a source, with the jq migration and its integer handling.

YAML and TOML readers, which the April text included, are not part of v0.17.
