# Packages and Rust interoperability

**Proposal.** A package has the same name at installation and at the point
of use. The programmer chooses the library. With finds its public interface,
checks the calls and links the binary.

**After the import, a Rust library feels like a With library.** With
reads the crate's `.rlib`, presents its public API as With declarations
and implements the producer's native Rust ABI.

**[With is the downstream compiler](../meetings/2026-12-27-D294-independent-rust-consumers.md).**
Cargo and rustc can produce the libraries. Once a compatible graph is
installed, With alone compiles a new caller, even when it needs a Rust
generic instantiation for a type defined in that With program.

**The goal is 100% Cargo package compatibility.** A programmer should
be able to pick any package, run `with get rs.<package>` and use what
it provides. With-defined types participate in Rust generics from
the [first specialization test](#c-compile-a-new-instance-from-rust-mir).
The [coverage criteria](#cargo-package-coverage) describe what still
has to work before we can claim that goal.

```sh
with get geometry
with get rs.regex
with get c.sqlite3
```

```with
use geometry
use rs.regex
use c.sqlite3

fn main:
    let db = Database.open(":memory:").unwrap()
    let row = db.prepare("SELECT 4, 5").unwrap()
    let status = row.step().unwrap()
    assert(status == SQLITE_ROW)
    let size = area(row.column_int(0), row.column_int(1))
    let pattern = Regex.new("^box[0-9]+$").unwrap()
    assert(size == 20)
    assert(pattern.is_match(f"box{size}"))
    assert(not pattern.is_match("box"))
```

This is the acceptance program. `geometry` is a With test package that
exports `area(width: i32, height: i32)`. SQLite supplies the dimensions.
Rust's [`regex`](https://docs.rs/regex/latest/regex/struct.Regex.html)
checks the label. On leaving scope the program drops the Rust regex,
finalizes the statement and closes the database, in that order.

All three imports are ordinary `use` declarations. No special import
syntax, build file edit, application binding, link flag or `unsafe`
block is required. The programmer chooses the package. With handles
header discovery, Rust enum layout and the call that frees a compiled
pattern.

## The same caller

Change just the import below from `use rs.regex` to `use patterns`,
where `patterns` is a With library offering the same operations.
The rest of the file should stay byte for byte the same.

```with
use rs.regex

fn accepts(pattern: &str, text: &str) -> Result[bool, Error]:
    let re = Regex.new(pattern)?
    Ok(re.is_match(text))
```

The caller gets an ordinary `Result[bool, Error]`. An invalid pattern
propagates the library's typed error through `?`. A valid pattern that
misses returns `Ok(false)`. The regex is released on scope exit. The
caller can pass the result to any With function accepting that type.

This function ran against a With fixture backed by `std.regex`.
It passed a match, a miss and an invalid pattern, including when a
generic With function took and returned each result unchanged. The
[native Rust experiments](#direct-calls-to-rust) exercised the other
side with hand-matched declarations. Running this exact caller against
the crate through `use rs.regex` is an acceptance test for the importer.
The two libraries can have different pattern languages and distinct
error types. Only the calling idioms are shared.

### How Rust idioms appear in With

Build the With declarations once for the installed graph. Name
resolution, type inference, ownership checks, completion and signature
help all read those declarations. A call needs no Rust lifetime, explicit borrow,
type conversion or cleanup just because the library was written in
Rust. A programmer looking up `is_match` should see
`fn is_match(haystack: &str) -> bool` and the crate's documentation.

| Rust declaration or idiom | With surface | What With preserves |
| --- | --- | --- |
| Associated function `Regex::new` | `Regex.new(pattern)` | The selected type and function, including fallibility. |
| `&self`, `&mut self`, `self` | `fn`, `mut fn`, `move fn` | Shared access, exclusive access to the receiver's place, or consumption. All use ordinary method calls. |
| `&T`, `&mut T`, `T` parameters | `x: &T`, `mut x: T`, `x: T` | Borrow duration, exclusivity and transfer. A loan retained in a result must remain expressible. |
| `&str` and `&[u8]` | Borrowed text and byte slices | The original storage and byte length, including embedded zeros. |
| `Option<T>` and `Result<T, E>` | `Option[T]` and `Result[T, E]` | Ordinary patterns, `?`, `??` and `unwrap` preserve ownership and origins when extracting a payload. |
| `get` returning `Option<&V>` | `Option[&V]` | Lookup lends. The caller can request `.copied()` or `.cloned()` under the usual bounds. |
| Generic functions and trait methods | Inference, `[T]` when needed and ordinary method lookup | The concrete implementation selected by the bounds. Ambiguity needs a choice. |
| An iterator with a compatible item and borrowing contract | `for item in items` | Whether iteration lends or consumes, each item's lifetime and cleanup on early exit. |
| A resource with Rust drop glue | A With resource | Moves transfer responsibility. Scope exit, early return and error propagation release it once. |

Recognize Rust's standard types and traits by their resolved definitions.
A crate can define its own `Result`, `Iterator` or `get`. The name grants
no behavior. Preserve public re-exports and the identity of their types.
Use the ordinary With rules for qualification when names collide.

For example, an `&self` method can change a counter through
[interior mutability](https://doc.rust-lang.org/std/cell/index.html).
The caller lends the receiver. It may observe a different count on
the next call. Keep the state opaque and preserve that effect. A
shared receiver alone justifies neither a pure method nor a read-only
LLVM memory attribute. Reject a projection that would let a With
borrow observe storage Rust can invalidate during the loan.

Map an idiom only when its guarantees survive. For example, a borrowed
Rust string can point straight into a With string. An owned Rust
`String` or `Vec<T>` carries allocation and destruction obligations.
Expose With value or collection semantics only where the importer can
preserve ownership, identity and observable mutation. Otherwise keep
the distinct owning type and its methods. Never insert a clone to
make a loan outlive its owner or convert a Rust panic into an error.

The same rule applies to diagnostics. Using a consumed receiver should
point to the move and the later use. Returning a match into local text
should identify that text. Rust symbol names, layout and compiler
revision belong in the package report. A failure to import an item
should name the public item and the missing guarantee.

## Cargo package coverage

Measure two things separately. Can With obtain and install the selected
package? Can a With program use every operation that a corresponding
Rust consumer can use on that build? Downloading an archive while
omitting a trait, macro or generic method fails the second test.

Resolve the [Cargo targets](https://doc.rust-lang.org/cargo/reference/cargo-targets.html)
of each requested package. Preserve all applicable roles when a package
provides several.

| What the package supplies | What counts as use |
| --- | --- |
| A library | Import its public interface. Exercise functions, types, trait implementations, generic code, constants and public re-exports in With. |
| A command | Install the named executable and let a With build or program run it with ordinary process semantics. A command-only package needs no invented function API. |
| Exported macros, derives or attributes | Make them usable at With compile time. Test the expansion and resulting declarations in a With caller. Loading the macro binary alone does not count. |
| Build dependencies, scripts or native libraries | Build the correct host and target components under the user's trust policy. Carry generated inputs and ordered native link requirements into the installed graph. |

Macros expanded while producing a library are already reflected in
that build. Invoking a macro exported to a new caller is additional
work. With must supply the expected token, expansion and name-resolution
semantics, including the producer-specific host interface for
[procedural macros](https://doc.rust-lang.org/reference/procedural-macros.html).
Only an authorized expansion may run host code. Merely importing the
module never does. This capability still needs its own demonstration.

Track coverage by package, version, features, host, target and producer.
Use a matching Cargo build and Rust consumer as the reference. For
each registry snapshot, publish the total package count, installation
results and verified uses for each target. Keep untested cases in
the totals. A package passes only when all its applicable roles pass.
Report failures of the upstream build separately from With failures.
Never count a skip, an unsupported producer or an omitted unsafe
precondition as a success. A passing sample demonstrates that sample.
Only complete coverage warrants a 100% claim.

## What works today

The following are observations from With 0.16.1 on macOS arm64.

* **With to With.** The [shapes fixture](../../test/package_bundle/lib/shapes.with)
  was compiled once. With the library source out of reach, the consumers
  ran with `--link-bundle`. Ordinary calls and a generic calling a private
  helper worked. The compiler still rejected a returned view that could
  outlive its local origin. The interface carried both possible origins.
* **A Rust crate that publishes a C API.** Cargo built [`rure` 0.2.5](https://docs.rs/crate/rure/0.2.5/source/Cargo.toml).
  Its published header and the resulting static library worked through
  `c_import` with hand-supplied package metadata and a small With contract.
  A match, a miss and a named capture returned the expected answers.
  LLDB stopped once in `rure_free`, called by With's generated drop.
  A With module exposed the constructor through an ordinary `use`. One
  executable called both this library and the compiled shapes package.
* **An ordinary crate.** Building `regex` 1.12.3 as a `cdylib` produced
  zero exported symbols. That measured the library's foreign exports.
  The `.rlib` contained native code for the constructor. A downstream
  compilation supplied the inline method and cleanup. With called all
  three directly on builds from three versions of rustc.

With 0.16.1 has no Rust package provider. The With registry
is still unavailable. The C provider already installs a package and
exposes its modeled API through `use contracts.sqlite3`.

## One package name

| Request and import | Source | What the compiler consumes |
| --- | --- | --- |
| `geometry` | With package registry | Verified With interface, manifest and object |
| `rs.regex` | crates.io | The crate's `.rlib`, embedded or separate metadata, dependencies and target runtime artifacts |
| `c.sqlite3` | Conan Center | Installed headers, checked contract and native link inputs |

The prefix selects the provider and names its
[contract library](interop-foreign-ecosystems.md#one-contract-library-per-ecosystem).
Rust uses `rs`, matching the `.rs` source extension and leaving `r`
available for the R language. Native With packages remain unprefixed.
The version belongs in the dependency declaration and the lock.
`with get rs.regex@1.12.3` still gives `use rs.regex`.
An import reads the project's resolved dependencies.
It never searches a registry or runs a package build script.

Keep the exact registry name in the lock. Where a published name needs
an identifier spelling, apply [§18.1](../spec/018_modules.md) to its
package segment. For example, `with get rs.unicode-width` prints the import
`use rs.unicode_width`. Reject two direct dependencies that would claim
the same import path before changing the project. A transitive dependency
does not acquire a public name in the application.

Resolve a declared package root once for the whole project. A local
module and an installed package claiming the same path are two possible
meanings. Diagnose the conflict with both locations before either can
silently replace the other. Existing local paths such as `rs.tools` keep
working in projects without that package. Neither `rs` nor `c` becomes a
keyword.

Once a module is found, [§18.2](../spec/018_modules.md) applies unchanged.
Every import supplies a namespace. The last explicit import wins for a
bare name, and a local declaration wins over both. In the opening
program, the explicit import supplies `Regex` ahead of the standard
library fallback. A program using both engines can distinguish them with
`use rs.regex as rust_regex`. If the importer cannot present the Rust
type, a use of that type must report why. Keep the unavailable name in
the module so lookup cannot fall through to `std.regex.Regex`.

### C packages

Make `use c.sqlite3` resolve to the checked package module. It brings
`Database`, `Statement`, `SQLITE_ROW` and the other public declarations
into scope together. Importing a package requires no knowledge of where
With stores contracts.

Keep `use c_import("sqlite3.h")` for code that explicitly names a
header. [§16.2b.15](../spec/016_ffi.md) already gives the header and
the contract the same declarations when the header resolves inside
that installation. The new package path preserves that identity.
Keep the resolved-file check, the project's contract overrides, the
[proof and provenance rules](../spec/031_contract-language.md) and
`with contract report c.sqlite3`. A different header with the same
basename gets none of SQLite's facts. A raw pointer operation still
needs a contract or a proof to become safe.

Migrate existing fetched-package imports from `contracts.X` to `c.X`.
Resolve the old import before offering the edit. Leave independent
project modules and contract files alone. During the transition both
spellings denote one module, one set of types and one link input. Move
the specification, examples and contract programs together under the
spelling change. Retire the old fetched-package spelling after migration.

## Calling a With binary

A With package bundle consists of three files. The existing
[`.wo` design](../toolchain/wo_bundles.md) calls the set a bundle.

| Artifact | Consumer |
| --- | --- |
| `.wi` | The resolver and type checker read public declarations, effects, borrow origins and the bodies required for instantiation or compile-time evaluation. |
| `.o` | The linker takes compiled functions, private callees and storage from the producer. |
| `.manifest` | The loader checks the target, ABI, interface fingerprint, imported contracts and initialization dependencies. |

Use the [package bundle implementation](../completed/package-bundles.md)
for both locally built and published artifacts. A published package
index binds each target's three files to their digests and the same
source revision. Verify them together before admitting any declaration.
Use relocatable package identities, initialize each dependency once
before its dependents and link ordinary functions with With's own ABI.
A consumer instantiating a generic can call a private helper in the
object without gaining source-level access to it.

A compatible published bundle lets a second project call the library
with zero producer compilations. Where a release offers source alone,
`with get` builds and caches its bundle and reports what it built.
A corrupt or incompatible pinned bundle is an error. Name the package,
target and failed check. Never relabel it as C or silently replace the
pinned bytes.

[Decision D235](../meetings/2026-11-25-D235-rulings-on-the-briefs-of-2026-11-25.md#3401)
requires a package to distribute its source. When `build.with` reads a
dependency's source, With verifies its hash against the bundle. Ordinary
callers can use the binary directly while that rule stands. Distributing
a library without source would require revisiting D235.

## Direct calls to Rust

`with get rs.regex` means the requested `regex` crate. It must exercise
`Regex::new` and `Regex::is_match` from that crate. Silently fetching
`rure` would change the API. For example, `rure_compile_must` aborts on
an invalid pattern where `Regex::new` returns an error.

Prefer a **direct call** to the selected Rust implementation. It can
live in the original archive or in an object With generates from the
crate's serialized Rust MIR. The experiments used rustc to supply
missing code. The importer takes over that work. A call that requires
a [compiler-generated helper](#4-supply-the-code-a-caller-needs) must
preserve the same public operation and guarantees. Neither case needs
a C export or a binding written by the application.

### What the binaries showed

| Test on macOS arm64 | Observed result |
| --- | --- |
| [`unicode-ident` 1.0.24](https://docs.rs/unicode-ident/1.0.24/unicode_ident/), ordinary `.rlib` | Two native `char -> bool` functions linked directly. All 12 checks passed, including a digit, a combining mark, lambda and an emoji. |
| [`memchr` 2.7.6](https://docs.rs/memchr/2.7.6/memchr/fn.memchr.html), `u8` and a borrowed byte slice returning `Option<usize>` | All five checks passed, including byte index zero, absence, empty input, embedded zero and a byte following a multibyte character. |
| `regex` 1.12.3, constructor, match and destruction | With called binaries from rustc 1.95.0, 1.97.1 and 1.98.0. Each build needed its own symbol bindings. A 1.98.0 consumer refused the 1.97.1 archive with [E0514](https://doc.rust-lang.org/stable/error_codes/E0514.html). |
| `regex` 1.12.3, borrowed match, rustc 1.97.1 | After dropping the regex, `Match::as_str` still returned the original haystack pointer plus three bytes, with length four, for `λλ` in `boxλλ-tail`. With rejected a view escaping a local haystack. |

The probes used With's `@[link_name]` and low-level extern declarations
to match particular machine calls. They contained handwritten storage,
validity checks and ownership rules. The borrowed result used an explicit
`from text` origin and projected a checked slice of the original input.
This demonstrates that With can enforce the origin once supplied. It
does not demonstrate automatic extraction of Rust lifetimes.

### Where the code lives

The ordinary `regex` build emitted `Regex::new`. The `#[inline]`
`Regex::is_match` had no definition in the archive. Compiling the
published crate's own [regression tests](https://docs.rs/crate/regex/1.12.3/source/tests/regression.rs)
as a downstream consumer produced both the method and the destructor
for the concrete result. This is how a crate can offer a public method
without shipping a callable symbol for it. [Rust monomorphization](https://rustc-dev-guide.rust-lang.org/backend/monomorph.html)
also places code for concrete generic uses in consumers.

For the ordinary 1.97.1 build, LLDB counted three constructor calls,
five `is_match` calls and three drops of `Result<Regex, Error>`.
Two drops reached the regex destructor and one reached the error
destructor after the invalid pattern `(`. The program exited successfully.
The separate borrow test also reached `find` twice, once for each arm
of the option.

[`-C link-dead-code=yes`](https://doc.rust-lang.org/rustc/codegen-options/index.html#link-dead-code)
made the inline method available in the producer on this build. The
archive grew from about 1.2 to 3.8 MiB and still lacked the required
result destructor. Asking for the code the caller needs is preferable
to retaining every function. A production import must work for a crate
whose archive contains no tests.

### Why matching a C signature fails

For `memchr`, rustc received the byte, a pointer and a length and
returned two words. Compare that call with the code With emits for
an extern returning a two-word C record. These are observations of
the compiler outputs for this signature.

| Target | Rust return | With C record return | Verification |
| --- | --- | --- | --- |
| macOS arm64 | `{i64, i64}` | `[2 x i64]` | Different IR types. Machine call ran successfully. |
| Linux x86-64 GNU | `{i64, i64}` | `{i64, i64}` | Cross-compiled IR only. |
| Windows x86-64 GNU | `{i64, i64}` | Hidden result pointer (`sret`) | Cross-compiled IR and Rust assembly only. |

On Windows the Rust assembly puts the tag in `RAX` and the index,
when present, in `RDX`. With's [C aggregate rule](../../src/FnAbi.with)
puts a destination pointer in the first argument position for this
record. That shifts every argument.

Even the successful macOS `regex` call exposed a difference. Rust
defined `is_match` with a `zeroext i1` return. The handwritten With
declaration produced a plain `i1` call. The executable passed all five
checks with separately compiled objects. That result gives us no
guarantee under cross-language optimization. The importer must preserve
rustc's return attributes as well as the register assignments.

### Reproducing the regex experiment

1. Use the published `regex` 1.12.3 source and its Cargo lock. The crate
   archive SHA-256 was `e10754a14b9137dd7b1e3e5b0493cc9171fdd105e0ab477f51b72e7f3ac0e276`.
   Use rustc 1.97.1 (`8bab26f4f`), target `aarch64-apple-darwin`,
   one codegen unit, optimization level 1, debug info 2 and
   `panic=abort` for the Cargo release libraries.
2. Run `cargo rustc --locked --release --lib --crate-type rlib,staticlib -- --emit=llvm-ir,link --print=native-static-libs`.
   Inspect the `.rlib` members and the matching LLVM definitions. For
   the other two compiler versions and the extended borrow test, add
   `-C link-dead-code=yes` to the final crate.
3. Compile `tests/regression.rs` with the same rustc, `--edition 2021`,
   `--test`, `--extern regex=<rlib>`, `-L dependency=<release/deps>`,
   the `unicode` and `unicode-perl` feature cfgs, `--emit=llvm-ir,obj`,
   `-C opt-level=1 -C codegen-units=1 -C debuginfo=2 -C no-prepopulate-passes`.
   Only the object is needed. The test harness uses its own unwind
   settings. These runs exercised ordinary returns and typed errors,
   never a panic crossing a frame.
4. In a copy of that object, use the SDK's `llvm-objcopy` to localize
   the test `main` and globalize the specific local result drop and,
   where needed, the inline method. Remove the duplicate crate code
   member from a copy of the static archive with `llvm-ar`. The copy
   supplies dependencies and runtime support. The constructor must
   come from the `.rlib`. Link those three inputs with `--link-object`.
5. Bind the exact names found in the IR. Inspect the caller's `with ir`
   and the callee definitions before executing. Break on each entry,
   including the two variant drops. Symbol visibility changes and
   reading debug layouts were laboratory techniques. Neither establishes
   a public API or provides a production compatibility guarantee.

## Rust feasibility tests

The [experiments](#direct-calls-to-rust) reached native entry points
with handwritten declarations. Rustc generated the downstream code.
Three tests separate what those runs demonstrated from what With
must do independently. Run them before taking on the full `regex`
implementation.

### A. Recover the interface

**Can With derive the interface without being told the answers?**
Build a With prototype that reads the locked archives, metadata and
target description and emits a report of the declarations it would
give Sema. Run it without Rust sources, debug info, LLVM IR, rustc
or handwritten signatures. Run the matching rustc separately as a
reference and compare the answers. The header probe and manual calls
above do not pass this test.

Rust defines the semantics. The supported rustc revision defines how
that build records them and lowers calls. With implements the rules.
For every reported fact, cite the metadata record or the rule and
inputs used to derive it. Mark any remaining need for a contract or
proof explicitly.

| Read from the crate graph | Derive for the concrete use |
| --- | --- |
| Resolved definitions, signatures, bound lifetimes and outlives predicates | Receiver and parameter modes, legal loans and all possible origins of returned views |
| Generic parameters, bounds, implementation records and associated types | Applicable implementations and substitutions, including whether a value can cross threads or be shared (`Send`, `Sync`) |
| Field types, representation options and target layout | Alignment, field and payload offsets, discriminants, niches and which bytes are initialized in each variant |
| Destructors, field types, marker traits and pinning contracts | Copy and move permissions, address stability once pinned, which fields need cleanup and the exact drop instance |

For example, a field can require destruction even when its enclosing
type declares no destructor. A type without `Unpin` can move before
it is [pinned](https://doc.rust-lang.org/std/pin/index.html). Keep the
pinning obligation on the value for the required lifetime. Derive
thread permissions for the actual type arguments. An unresolved
obligation never grants permission.

A valid bit pattern does not establish a private type's invariants.
Keep construction and mutation behind checked operations. A symbol,
debug record or LLVM attribute cannot establish ownership, retention,
thread safety or the origin of a view. If the signature permits two
origins, retain both when With can express them. Otherwise reject
the affected operation.

| Input | Required result |
| --- | --- |
| `unicode-ident` | Recover both public predicates, distinguish a Rust `char` from an unrestricted integer and reject an invalid scalar. |
| `memchr` | Recover the borrowed byte slice and `Option<usize>`. Distinguish `Some(0)` from `None` without reading the inactive index. |
| `regex` | Recover the constructor's two owned outcomes, the shared receiver, the haystack loan through `Option<Match>` and cleanup for both outcomes. |

Compare normalized signatures, layouts and trait answers with the
producer. For loans and moves, compare pairs of callers the reference
compiler accepts and rejects. For example, a caller may drop the regex
before reading the match, but it cannot return a match borrowed from
a local haystack. Record the lifetime in `find` that accounts for both
answers. Include a shared receiver that mutates internal state,
a non-transferable type, a pinned value and a type that needs only
field drops. Remove one required fact and check that
the diagnostic names it while unrelated items remain usable. Matching
physical calls alone cannot establish a safe interface.

### B. Call code already in the archive

Generate calls to `unicode-ident` and `memchr` from A's declarations.
No handwritten externs, layout hints or link names are inputs. Run
the [same checks](#what-the-binaries-showed) on macOS, Linux and
Windows. Compare the call descriptors with a separately compiled Rust
caller. On Windows x86-64 verify the register pair return and reject
a descriptor with a C-style hidden return pointer before execution.

### C. Compile a new instance from Rust MIR

**The first test requires a type that exists only in With.** Build
a Rust fixture called `operations`. It exports a non-generic function
with an object definition, `identity<T>`, a trait `Measure` with an
associated type `Output` and a shared method `reading`, and a generic
`measure<T>` bounded by that trait. The generic owns its argument
in a private `Guard<T>`, calls `reading` and returns the output and
the size of `T`. Compute the size in an inline constant that depends
on the concrete type. Pass that size through an inline function
calling a private helper.

```with
use rs.operations

type Point { x: i32, y: i32 }
type Ticket { number: i32 }

impl Measure for Ticket:
    type Output = i32
    fn reading(): self.number

impl Drop for Ticket:
    move fn drop(): print("released")

fn main:
    let p = identity(Point { x: 3, y: 4 })
    let ticket = identity(Ticket { number: p.x + p.y })
    let (value, width) = measure(ticket)
    assert(value == 7)
    assert(width == Ticket.size())
```

Here `Point`, `Ticket`, the implementation of the imported trait and
the destructor all belong to the With program. The library could not
have compiled those specializations in advance. The caller has passed
against a With implementation of `operations` with only the import
changed, printing `released` once. The Rust run must do the same.

For a control, build a second Rust fixture, `tokens`, against the
same `operations` archive. It defines `Token`, implements the trait
for it, and provides a constructor and
an observable drop counter. It never calls `measure`. No producer
builds `measure<Token>` or the cleanup for `Guard<Token>`.

1. Inspect the producer instance lists and archive objects. Require the
   non-generic definition and the serialized bodies that the test uses.
   Reject a fixture if a requested specialization already exists or if
   optimization removed the private call or folded away the dependent
   constant. Absence of a public symbol alone proves too little.
2. Give a clean consumer only With, its SDK and the verified target
   graph, including metadata, dependencies and runtime objects. Exclude
   producer tools, source trees, downstream objects and specialization
   caches. Compile the caller above, the Rust `Token` control and a
   call to the non-generic function.
3. Trace the non-generic call to the archive. For `measure<Ticket>`,
   show that With resolved `Output` to `i32`, called the With method,
   instantiated the inline body, reached the private helper, evaluated
   the constant for the target and generated the missing cleanup for
   `Guard<Ticket>`. The helper stays private to application code.
4. Compare the `Token` result, size and drop count with an isolated
   rustc-built caller. Compare `Ticket` with the native With caller.
   Repeat with a differently sized With type and a nontrivial field
   drop. Neither reference build contributes objects to the With run.
5. Withhold a required body or constant from the test reader. Require
   a diagnostic tracing the missing fact to the caller and no compiler
   fallback. A second use of the same instance must share its code.

Milestone C remains open. The existing `regex` experiment used a
rustc-built consumer object to supply precisely this missing code.

## How With imports a Rust crate

Port the relevant parts of rustc to With for supported producer
revisions. Keep the compiler and its bootstrap self-hosted.

| Phase | Owner and result |
| --- | --- |
| Installation | `with get` resolves the graph, obtains the libraries, validates their metadata and publishes declarations. Only this phase may need Cargo or rustc. |
| Semantic analysis | With resolves imports locally. Sema checks each use and records the demanded concrete items and types, with their origins and obligations. |
| Code preparation | With processes those requests together. It resolves instances, computes layouts and call descriptors, locates definitions and prepares missing bodies and cleanup. |

An instance can demand other instances. Follow these dependencies to
a fixed point, sharing work for identical requests and allowing a
recursive reference to an already known instance. Before codegen,
every reachable call and drop must have a checked descriptor and
an implementation. Diagnose an unsatisfied or unbounded chain with
the requesting call and the steps that led to it. Name lookup,
completion and specialization never run package code or invoke Cargo.

### 1. Select the reader and load the graph

Rust's [native ABI](https://doc.rust-lang.org/reference/items/external-blocks.html#abi)
provides no stability guarantee. Pin the full producer identity,
target and relevant build settings. Start with rustc 1.97.1
(`8bab26f4f`), the build used in the ordinary `regex` experiment.
The [metadata format](https://rustc-dev-guide.rust-lang.org/backend/libs-and-metadata.html)
number alone is insufficient. The reference revisions `8bab26f4f`
and `5a8cd237d` both write version 10, yet the latter adds
`canonical_symbols` to `CrateRoot` and changes the metadata tables.
Reject an unknown producer before decoding revision-specific records.

Select one compatibility module for the exact supported producer.
It decodes metadata and serialized MIR into a common Rust model of
definitions, types, predicates and bodies. It also supplies the
revision's rules for layout, trait selection, constant evaluation,
symbol names and call classification. Keep version checks inside
that module. Sema, MIR and `FnAbi` consume the resulting facts through
one interface. If a producer fact cannot be represented, reject the
affected use instead of discarding it during normalization.

Admit a new revision only after the [three feasibility tests](#rust-feasibility-tests)
and the [differential suite](#5-link-and-verify-the-graph) pass for
each claimed target. Include the module revision in the cache key.

Read the [`.rlib` archive](https://doc.rust-lang.org/reference/linkage.html#link.rlib).
Extract the metadata from `lib.rmeta` and distinguish Rust object
members from bundled native objects. If the metadata is a stub, find
the full `.rmeta` in the installed graph. In the 1.97.1 macOS arm64
sysroot a With probe found a 116-byte stub in `memchr` and a
1,180,904-byte companion with the same producer, target and crate
hash. Verify the pair before following any table offsets. Resolve
transitive dependencies by crate identity and hash, including the
matching target libraries. A lone archive can be incomplete.

### 2. Publish a With module

Record the registry package name and the [library target name](https://doc.rust-lang.org/cargo/reference/cargo-targets.html#library)
separately. An import selects the package. Its library target identifies
the crate to load. Neither spelling determines the identity of a type.

For a named Rust type, resolve aliases and re-exports to the defining
crate instance and declaration. Use that identity with the normalized
type and const arguments. Keep lifetime substitutions and their
constraints through checking even when two uses share machine code.
Resolve crate-local indices against the verified graph before comparing
definitions. A process-local index or a matching layout is insufficient.

If two crates re-export the same dependency's `Token`, one can return
it and the other can consume it directly. If they resolve to different
versions defining separate `Token` types, reject the call and show
both dependency paths. A lock change must invalidate any cached
specialization whose defining instance changed.

Read the resolved public paths, re-exports, signatures, types, bounds,
implementations and lifetime relationships from the installed build.
Keep the original definition behind every alias. An exported machine
symbol grants no source-level visibility. A private helper may be
needed to compile a public generic without becoming callable by name.

Apply the [idiom mappings](#how-rust-idioms-appear-in-with) to these
declarations. For example, `Regex::find<'h>(&self, &'h str)` returns
`Option<Match<'h>>`. The With declaration records the result's origin
as `from haystack`. Carry it through the option, pattern binding and
subsequent method calls. Sema checks the same origin it would read
from a With interface. A Rust `unsafe` precondition needs a proof or
contract before the operation can be offered as safe.

#### Which types can instantiate a Rust generic?

Rust generics accept With-defined types whenever they meet the
generic's requirements. For `identity<T>` a sized With record can move in and
out unchanged without a Rust counterpart. A bound such as
`T: Measure` additionally requires an implementation of that exact
trait. Apply the same rules to inferred and explicit arguments.

| With argument | How With specializes the Rust body |
| --- | --- |
| Imported Rust type | Use its original resolved identity and substitutions. Check all bounds. |
| Directly compatible primitive | Use its defined Rust counterpart after checking width, signedness and valid values. |
| With record or enum | Preserve its With definition and substitutions. Supply its verified layout, validity, initialization, move and field-drop rules to the Rust instantiation. |
| With resource | Keep its identity. Moves transfer cleanup. Rust drop glue invokes the With destructor exactly once on the paths that drop the value. |
| Tuple | Specialize each component. Preserve the tuple's representation when carried as an opaque `T`. Map individual fields when the signature requires a Rust tuple. |
| With `str` | Preserve With string semantics for `T`. A demanded Rust `&str` borrows UTF-8 storage. Neither use implicitly transfers a Rust `String` allocation. |
| A borrowed value | Keep the original place, exclusivity and lifetime. Prove every outlives bound, including `'static` when required. |

Give a With-defined argument its own identity in the common type
model. Include that identity, its interface and layout fingerprints,
and the selected implementations in the specialization key. Equal
layouts do not make two types interchangeable. Generate the Rust
layout of enclosing types such as `Guard<Ticket>` using those facts.
Only expose niches and validity guarantees With can prove. Where a
Rust entry must call a With method or destructor, generate a typed
entry with the required ABI and the same ownership and panic checks.

Resolve trait obligations across the installed Rust graph and the
With program. Import the actual trait so ordinary With `impl` syntax
can implement it for a local type. Check associated types, method
modes, supertraits, blanket implementations, negative implementations
and the coherence rules of [With](../spec/011_traits.md#114-coherence-orphan-rules)
and [Rust](https://doc.rust-lang.org/reference/items/implementations.html#trait-implementation-coherence).
Use an existing implementation when it applies. Preserve sealing and
any additional contract required by an unsafe trait. A same-named
With trait supplies no Rust implementation by itself.

Prove `Copy`, `Send`, `Sync` and `Unpin` under the Rust rules for the
concrete type. In particular, a With value copy that increments a
reference count cannot authorize Rust to duplicate the bits freely.
Reject an unsatisfied obligation at the call and name the missing
guarantee. If Rust permits the use and With still lacks the machinery
to implement it, count that as a compatibility gap.

### 3. Compute the native call

The crate supplies typed signatures and representation inputs. With
computes layout for the concrete types, then the Rust calling convention
and the LLVM attributes. There is no per-call requirement for emitted
LLVM IR, debug info or a compiler query to rustc. The following are the
porting points under `compiler/` at [the first producer revision](https://github.com/rust-lang/rust/tree/8bab26f4f68e0e26f0bb7960be334d5b520ea452/compiler).

| Responsibility | Reference implementation |
| --- | --- |
| Archive members and metadata | `rustc_codegen_ssa/src/back/{metadata,rmeta_link}.rs`, `rustc_metadata/src/rmeta/{mod,decoder}.rs` |
| Field offsets, variants, niches and validity | `rustc_ty_utils/src/layout.rs`, `rustc_abi/src/layout.rs` |
| Definition identity, auto traits and field drops | `rustc_span/src/def_id.rs`, `rustc_next_trait_solver/src/solve/trait_goals.rs`, `rustc_ty_utils/src/needs_drop.rs` |
| Instance signature and pass modes | `rustc_ty_utils/src/abi.rs`, `rustc_target/src/callconv/mod.rs` and its target modules |
| Physical LLVM types and attributes | `rustc_codegen_llvm/src/{abi,type_of}.rs` |
| Instance resolution, symbol names and reachability | `rustc_ty_utils/src/instance.rs`, `rustc_symbol_mangling/src/lib.rs`, `rustc_monomorphize/src/collector.rs` |
| Available bodies, constant evaluation and cleanup | `rustc_metadata/src/rmeta/encoder.rs` (`should_encode_mir`), `rustc_const_eval/src/const_eval/eval_queries.rs`, `rustc_mir_transform/src/shim.rs` (`build_drop_shim`) |

Record the following facts once for each build, item, call and value.

| Record | Information required |
| --- | --- |
| Build | Crate identity and digest, resolved graph, full rustc identity and sysroot, host, target and data layout, features, codegen options, panic strategy and artifact digests |
| Item | Public path, resolved instance, concrete type arguments, symbol, defining object, receiver, input and output modes, lifetimes, effects and provenance |
| Call | Calling convention, hidden arguments, physical parameter order, splitting and casts, extensions, register or memory return, alignment, ABI attributes and unwind behavior |
| Value | Defining type, current representation, size, alignment, validity, initialization, variant encoding, payload offsets, owner, origins, moves, pinning, thread permissions and drop instance |

Extend [With's `FnAbi`](../../src/FnAbi.with) with a Rust convention
and enough information to express each checked call. A slice can occupy
two physical arguments, a zero-sized value can occupy none and a return
can add an argument. Preserve the source-level effect in all three
cases. Both declarations and calls consume that one descriptor
([D6](../meetings/2026-07-06-D6-fnabi-is-the-single-abi-source-of-truth-compute-once-both.md)).
Support Rust's direct, pair, cast, indirect and ignored modes. For
`memchr` on Windows x86-64, the Rust classifier chooses a pair for
the return. The C aggregate classifier would insert an extra argument.
Reject a target, attribute or backend that cannot express the descriptor.

### 4. Supply the code a caller needs

Resolve the concrete item, type arguments and required trait
implementations. Reuse a matching definition in the locked graph.
When the producer expects downstream code generation, With reads
the serialized Rust MIR for that definition, substitutes the concrete
arguments and follows the calls and constants the body needs.
The first producer stores executable bodies in `optimized_mir`
and bodies for compile-time evaluation in `mir_for_ctfe`. Evaluate
dependent constants with the concrete substitutions and target
layout. Record both kinds of dependencies. Lower the supported
operations into With's compiler, preserving Rust place
projections, moves, initialization and cleanup edges. Cache each
instance under its definition, arguments and build identity.

With may reuse producer-generated specializations, ABI shims and drop
glue, or generate them itself. It may also generate a checked projection
of a payload or a helper that enforces an established loan. For example,
a helper can check a returned byte range against the known owner before
forming a view. An address in range cannot prove which owner keeps it
alive. Sema must already have established that relationship. Every
helper follows the same move and drop plan as the call. Record its
purpose and defining object in the package report.

In the ordinary `regex` example, link `Regex::new` from its archive,
compile the missing `is_match` body and generate cleanup for the
concrete result. No upstream test object participates. This is the
part of the experiment that remains to be implemented independently.

Only selected bodies are available as [cross-crate MIR](https://rustc-dev-guide.rust-lang.org/backend/libs-and-metadata.html).
A requested item needs either a compatible definition or everything
required to generate one. Report the first missing body, unsupported
operation or unresolved bound at the use that needs it. Never invoke
rustc to rescue a failed import. The archive need not contain enough
information to reconstruct the crate's source. Translating a whole
library into maintainable With source is a separate capability.

### 5. Link and verify the graph

With links the selected objects and generated instances with the
matching allocator, panic runtime, standard library and native
dependencies. Preserve native link order and verify the defining crate
and symbol for every reference. Never search for a similar demangled
name. Diagnose missing runtime objects before invoking the linker.

Use rustc as a reference in compatibility tests. For every supported
producer and target, compare the layouts, calls and attributes emitted
by the two compilers against the same fixtures. Run both callers and
compare values, moves, both arms of each result and cleanup counts.
Repeat before admitting a new producer revision. Installation verifies
the declarations and artifact digests without invoking library entry
points. Keep cross-language LTO disabled. Matching IR signatures still
leave aliasing, pointer provenance, initialization, unwind assumptions
and optimizer attributes to verify before enabling it.

## Foreign values in With

**A Rust value retains its representation and identity until a defined
conversion produces a With value.** The spelling presented to the
programmer does not authorize a bitcast. Track the representation of
each place separately from the type used for With method lookup.

| Value | Representation at the boundary |
| --- | --- |
| A compatible scalar or borrowed view | Pass directly when layout, validity, alignment and the loan agree. Validate narrower domains such as Rust `char` before entry. |
| An owned `Option`, `Result` or tuple | Transfer the live fields into the destination representation when ownership permits. Apply the reverse conversion for an owned Rust argument. |
| A shared or exclusive borrow of one of those values | Retain the original storage, encoding and loan. Read or update through a checked projection of that place. |
| A foreign resource such as `Regex` | Preserve the Rust payload, allocator and drop operation inside the With owner. Move it only when permitted. A stable handle can move while pinned storage stays in place. |

### Borrowing a result

The difference between `Result<T, E>` and `&mut Result<T, E>` is
observable. The first transfers a value. The second lends the caller's
place. With may inspect a shared `&Result<T, E>` in place and lend the
active payload for at most the original loan. It may not move the
payload out of that borrow.

An exclusive loan permits a checked update in the original encoding.
For example, replacing `Ok` with `Err` must respect outstanding
payload loans, release or transfer the old payload exactly once and
leave the new payload owned by the original place. No implicit
copy-in/copy-out is allowed, in either direction. If a callee needs
a native place of a different layout and cannot operate directly on
the borrowed storage, reject that call.

For owned values the compiler may elide a conversion by projecting
in place when it preserves the same identity, moves, loans and drop
order. This optimization introduces no additional ownership rules.

### A regex from construction to drop

| Rust operation | With sees | Obligation |
| --- | --- | --- |
| `Regex::new(&str) -> Result<Regex, Error>` | `Regex.new(pattern)` returning a typed `Result` | Construct one owner for the active variant. Preserve the Rust error on failure. |
| `Regex::is_match(&self, &str) -> bool` | `pattern.is_match(text)` | Borrow the pattern and text for the call. A second call remains legal. |
| Drop of the compiled regex | Ordinary scope exit, including early return | Invoke the exact Rust drop instance once, including any fields whose type needs cleanup. |
| `Regex::find<'h>(&self, &'h str) -> Option<Match<'h>>` | `fn find(haystack: &str) -> Option[Match] from haystack` | The match borrows the haystack. Reject an escaping match even if the pattern lives forever. |

Pass text as bytes and a length. Preserve embedded zeros and use a valid
empty slice for the empty string. [With strings are UTF-8](../spec/015_strings.md).
A byte buffer needs its own validity check before it can become text.

The measured macOS arm64 `Regex::new` returned indirectly into 32 bytes
aligned to eight. On the 1.97.1 build a zero first word selected `Err`
with its payload eight bytes into the result. `Ok` occupied the whole
record. The compiled Rust drop code tested exactly that distinction.
Writing a tag into the Rust storage would corrupt it. The measured
`memchr` return used a tag and an index meaningful only for `Some`.

In [`accepts`](#the-same-caller), `?` can inspect the Rust result in
place. On success, move the regex to `re`. On failure, move the error
into the outgoing With result. Read only the active variant. Transfer
its cleanup obligation exactly once. If neither payload moves, drop
the original Rust result in place.

Now pass the constructor's result through a With generic compiled to
take `Result[T, E]` by value. Materialize the With result before the
call, retaining the Rust type and cleanup of its payload. The same
rule lets a With collection hold a regex. Growing the collection must
preserve every live loan and pinned address. Reject any conversion
that cannot do so. Sema decides the transfer, MIR schedules the moves
and drops, and codegen reads the single `FnAbi` for each call.

## Panics and unsupported calls

For new Rust source builds, the target libraries default to
[`panic = "abort"`](https://doc.rust-lang.org/cargo/reference/profiles.html#panic).
Show that choice during resolution and record it in the lock,
artifact identity and report. A panic
terminates the process. Even an internal
[`catch_unwind`](https://doc.rust-lang.org/std/panic/fn.catch_unwind.html)
cannot recover it. If a requested profile or library contract requires
unwinding, report the conflict before building. Never silently switch
an existing lock to abort.

Prebuilt libraries retain their actual behavior. Require evidence
that unwinding cannot cross the boundary in either direction, including
through a callback, a generated helper or a destructor. A compatible
entry can be used even if another entry can unwind. Reject an
unverified call or an incompatible runtime graph. A panic cannot
become `Err`, `None` or a failed match. Interactive recovery also
requires the existing
[bundle admission checks](../toolchain/bundles-and-interfaces.md#session-admission).

Report unsupported items individually in `with contract report rs.regex`
and at a call that needs one. If an importer cannot prove where a
match borrows from, the following diagnostic leaves `is_match` usable.

```text
error: rs.regex.Regex.find returns a borrowed match
       the importer could not verify which argument owns the matched text
```

Install an executable-only package as a command. If the requested
target is incompatible or unusable, fail installation before updating
the project. Never emit a stub or ask the application to add `unsafe`.

## Crates that publish a C API

`with get rs.rure` selects a different package. Take its header, exports
and [`staticlib` or `cdylib`](https://doc.rust-lang.org/reference/linkage.html)
from the same version, target and feature selection. Use the existing
C ABI machinery for those declared C entries.

For `rs.rure@0.2.5`, supply a reviewed registry contract scoped to that
package, build and C surface. Cite the published
[`src/rure.rs`](https://docs.rs/crate/rure/0.2.5/source/src/rure.rs)
for the owner returned by a successful `rure_compile`, the borrow in
`rure_is_match`, the release in `rure_free` and the separate captures
allocation and release. Cite [`src/error.rs`](https://docs.rs/crate/rure/0.2.5/source/src/error.rs)
for error ownership. Report those claims with
[`registry` provenance](../spec/031_contract-language.md#316-what-a-clause-is).
The header establishes the declarations. It cannot by itself prove
what a Rust implementation owns or retains. Without the applicable
claim or proof, withhold the affected safe operation.

## Installation and restore

Keep [`with.toml` and `.with/lock.json`](../toolchain/package-management.md)
as the project's dependency declaration and lock. A possible resolution
of the opening example is shown below. The versions are illustrative.

```toml
[deps]
geometry = "1.0.0"
"rs.regex" = "1.12.3"
"c.sqlite3" = "3.51.0"
```

Quote literal provider keys when writing the manifest.
[TOML dotted keys](https://toml.io/en/v1.0.0#keys) otherwise create
nested tables. Update the reader and writer together. The
[current reader](../../src/compiler/ProjectConfig.with) recognizes
unquoted `c.sqlite3`. Continue reading that legacy spelling as the
same dependency. Reject duplicates after normalization and preserve
manual tables such as `[deps.c.custom_lib]`. The import stays
`use c.sqlite3`.

### Resolving and building

* **Resolve.** Keep the provider in every dependency key, including
  the contract lookup. A C package and a Rust crate of the same name
  may have unrelated versions, facts and native symbols. When fetching
  crates.io sources, resolve the Rust roots together using
  [Cargo metadata](https://doc.rust-lang.org/cargo/commands/cargo-metadata.html).
  Preserve package and library target names, registry identities,
  exact versions, checksums, dependency edges and the
  [resolved features](https://doc.rust-lang.org/cargo/reference/features.html).
  Record the Cargo lock data inside the With lock so a fresh checkout
  can reconstruct the build with `--locked`. Keep requested features
  and defaults separate from the effective selection.
* **Authorize host code.** Permission to resolve and download a package
  grants no permission to execute its code. Before a source build,
  identify the [build scripts](https://doc.rust-lang.org/cargo/reference/build-scripts.html)
  and [procedural macros](https://doc.rust-lang.org/reference/procedural-macros.html)
  in the graph, including transitive ones. Apply the user's local trust
  policy to the exact inputs. If permission is missing, stop before
  execution and name the package and dependency path. A lock from
  another checkout conveys identity, never permission. Recheck when
  the inputs change. Cargo's offline mode does not sandbox host code.
* **Build.** Under [D171](../meetings/2026-10-28-D171-a-uat-scenario-uses-only-dependencies-with-get-provides-cleanly.md),
  the user's package operation may invoke Cargo and rustc to produce
  libraries from crates.io sources. A verified binary graph can skip
  that step entirely. Name a missing producer tool or target and the
  package requiring it. The compiler bootstrap, runtime, SDK and standard
  library acquire no Rust dependency. Keep host tools distinct from
  target libraries, including their respective panic settings.
* **Install.** Collect [Cargo's emitted artifacts](https://doc.rust-lang.org/cargo/reference/external-tools.html)
  and the ordered native link requirements, including repeated libraries,
  frameworks and any runtime companions. Check them against the other
  providers. If both a Rust dependency and `c.sqlite3` supply SQLite,
  verify a shared library identity or reject the conflict with both
  dependency paths. Link order cannot choose the owner of a symbol.
* **Reuse.** Key artifacts by the inputs that produced them, including
  the locked graph, source digests, target, features, toolchain, profile,
  panic strategy, relevant build inputs, importer version and contract
  facts. Where a build script's inputs cannot be bounded, withhold
  cross-project reuse of that build. A verified hit needs no network
  or producer invocation.
* **Commit.** Stage the interface, binaries and report, validate them
  together, then publish the manifest and lock as one recoverable update.
  Failure leaves the previous project usable. Bare `with get` restores
  exact pins. `with update` changes the requested resolution.
  `with remove` retains anything still needed by another dependency.

### Binary and source pins

The lock states what has to match for each dependency.

* **A binary pin** identifies the exact artifact set by digest.
  Verify the bytes of the objects, metadata and runtime companions
  together. A different build of the same version cannot replace them.
* **A source pin** identifies the source digests, resolved graph,
  toolchain, target, features, profile and build inputs. Restore those
  inputs exactly. Record the resulting artifact digests for integrity
  and cache identity. Require identical output bytes only where a
  reproducible build has been established and the lock requires it.

For example, a changed archive timestamp can change a digest without
changing the source pin. Verify the new output as a unit, recheck the
ABI and dependency identities, and invalidate affected caches. A
different crate hash can still make a rebuilt dependency incompatible
with a binary-pinned parent. Report both pins and preserve the prior
installation. Never relax a binary pin to a source pin on restore.

### Offline restore

Start from the manifest and lock. Check the target, digests, importer
and contract versions before changing the installed graph.

| Available locally | What restore requires |
| --- | --- |
| All pinned binaries | The With toolchain and target SDK, verified With bundles, Rust archives and any separate metadata, Rust runtime and transitive target objects, native libraries, required headers, contracts and link records. No producer invocation. |
| A source build recorded in the lock | The locked sources and dependency metadata, including build inputs and host dependencies, the pinned producer tools and targets, the applicable native tools and permission for any host code. Use [Cargo `--frozen`](https://doc.rust-lang.org/cargo/commands/cargo-build.html#manifest-options) for the Rust build. |

If `build.with` reads a With dependency's source, its verified source
must also be available under D235. For each missing artifact, report
its dependency path and the exact input needed. Restore each entry
under its original pin. Failure leaves the previous installation intact.

### Integration points

The package manager owns resolution. The importer receives a package
identity, a module, its evidence and its link inputs. Generalize the
current C-specific paths in [the CLI](../../src/main.with),
[project configuration](../../src/compiler/ProjectConfig.with),
[lock restore](../../src/compiler/LockFile.with) and
[module resolution](../../src/Resolve.with) around that result. The
[With bundle cache](../../src/compiler/PackageBundles.with) keeps its
native compatibility checks. Rust objects remain foreign code.

## Order of work and acceptance

1. **Package resolution and C imports.** Run the existing SQLite program
   through `use c.sqlite3` alone. Exercise constants, callbacks, an error
   and a statement borrowing its database. Repeat with the installed
   header in the same program. Require one type identity, one destructor
   per resource and identical diagnostics on a bad borrow. Check a local
   header of the same name and a project contract override separately.
2. **With distribution.** Serve the test package from a fixture registry.
   Fetch it into two empty projects, remove the producer tree from the
   importer's search path and count producer invocations. Run an ordinary
   call and a generic call and reject the escaping view. Change one byte
   in each artifact in turn, then change the target and an imported ABI.
   Refuse every mismatch. Separately exercise D235 from `build.with`.
   A public registry still needs a publication and trust policy.
3. **Extract Rust semantics.** Pass [milestone A](#a-recover-the-interface)
   before generating native calls. Import both embedded
   metadata and a stub with its separate `.rmeta`. Reject a swapped
   companion, missing dependency, incompatible target and unknown
   producer sharing the same metadata version. Pass a type between two
   re-exports of the same definition. Repeat with incompatible versions
   and require a diagnostic showing both paths. Check a library whose
   package and crate names differ.
4. **Native Rust calls and specialization.** Pass
   [milestone B](#b-call-code-already-in-the-archive) and
   [milestone C](#c-compile-a-new-instance-from-rust-mir). Round-trip
   a With record, resource, string and tuple through Rust generics.
   Reject a lookalike trait, overlapping implementations and a `Copy`
   bound on a resource. Confirm that two equally sized With types use
   their own trait methods and cleanup.
5. **The same caller.** Run [`accepts`](#the-same-caller) against the
   With fixture and the actual `regex` crate, changing only the import.
   Pass the result through a With generic. Move a successful payload
   into a collection and grow it. Propagate the error on failure.
   Compare results and drop counts against a Rust caller. Compile the
   opening program with the Rust tools and source unavailable. Verify
   the constructor comes from the archive and With supplies the missing
   method and cleanup. Test an invalid pattern, empty input, non-ASCII
   text and an embedded zero. Reject a stale descriptor and an item
   enabled only for docs.
6. **Rust with an existing C API.** From an empty project, run
   `with get rs.rure@0.2.5` and `use rs.rure`. Reproduce the match, miss,
   capture and single drop using the cited registry contract with no
   application bindings. Check early return and a failed constructor.
   Remove the ownership claim and require a diagnostic at the affected
   operation even when the header remains installed.
7. **Restore and portability.** Round-trip quoted keys, legacy keys and
   manual tables. Restore a mixed lock offline with binaries alone.
   Repeat with a locked source build. Change only the archive timestamp
   and check the different outcomes under source and binary pins.
   Change one locked input and require a mismatch. Withhold permission
   for a transitive build script and verify it never runs. Remove a required
   input and verify no network access or changes to the installation.
   Exercise an update, a failed update and removal.
   Change a Cargo feature and verify the affected interface and link
   inputs change together. Check macOS, Linux and Windows targets,
   including a host build script during cross-compilation. Verify a
   missing target or native library is diagnosed before publication.
   Keep host-Cargo integration tests separate from the self-hosting
   build and D171's tool-free release scenarios.
8. **Check ownership in both languages.** Repeat the caller comparison
   with a borrowed match. Drop the pattern and read the match, then
   try to let the match escape its haystack. Require the same accepted
   program and the same origin error. Change a borrowed `Result` from
   `Ok` to `Err` under an exclusive loan. Check the original address,
   immediate visibility and drop counts. Reject moving from a shared
   loan, replacing a still-borrowed payload and lending a converted
   temporary. Test iteration with an early exit. Require
   positive and negative tests for trait objects, retained callbacks
   and async cancellation before exposing each as safe.
9. **Check panic behavior.** Run an aborting target library in a child
   process and verify the recorded strategy and terminal behavior.
   Reject a conflicting source profile and an unverified prebuilt
   unwind through a callback or drop. Confirm that a typed error still
   returns normally and releases its resources.
10. **Account for every Cargo package role.** Exercise a command-only
    package, a package with several targets, a macro used by the caller
    and a transitive host dependency. Run the [coverage checks](#cargo-package-coverage)
    for each. Report every unresolved case, including a package that
    installs successfully but cannot perform a requested operation.

The first complete demonstration is the opening program built in a
fresh project and rebuilt from its lock in a second one. Inspect the
binary and the package report as well as the output. They must account
for the With object, the requested Rust crate and the selected SQLite
library, with no application glue.
