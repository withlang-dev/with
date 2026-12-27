# Packages and Rust interoperability

**Proposal.** A package has the same name at installation and at the point
of use. The programmer chooses the library. With finds its public interface,
checks the calls and links the binary.

```sh
with get geometry
with get r.regex
with get c.sqlite3
```

```with
use geometry
use r.regex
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

All three imports are ordinary `use` declarations. There is no
`r_import`, build file edit, application binding, link flag or `unsafe`
block. The application knows which package it chose. It need not know
whether that package ships a header, how a Rust enum is laid out or which
function frees a compiled pattern.

## What works today

Three experiments on macOS arm64 with With 0.16.1 and rustc 1.97.1
separate the working pieces from the proposed ones.

* **With to With.** The [shapes fixture](../../test/package_bundle/lib/shapes.with)
  was compiled once. With the library source out of reach, the consumers
  ran with `--link-bundle`. Ordinary calls and a generic calling a private
  helper worked. The compiler still rejected a returned view that could
  outlive its local origin. The interface carried both possible origins.
* **With to a Rust binary.** Cargo built [`rure` 0.2.5](https://docs.rs/crate/rure/0.2.5/source/Cargo.toml).
  Its published header and the resulting static library worked through
  `c_import` with hand-supplied package metadata and a small With contract.
  A match, a miss and a named capture returned the expected answers.
  LLDB stopped once in `rure_free`, called by With's generated drop.
  A With module exposing the constructor made `use r.rure` work. One
  executable called both this library and the compiled shapes package.
* **With to an ordinary Rust crate.** Building `regex` 1.12.3 as a
  `cdylib` produced zero exported symbols. The same inspection found 33
  on `rure`. A choice of output format cannot supply a foreign interface.
  `rure` is a separate package with its own API and failure behavior.

Today `with get r.rure@0.2.5` rejects the package name. The With registry
is still unavailable. The C provider already installs a package and
exposes its modeled API through `use contracts.sqlite3`.

## One package name

| Request and import | Source | What the compiler consumes |
| --- | --- | --- |
| `geometry` | With package registry | Verified With interface, manifest and object |
| `r.regex` | crates.io | Checked With declarations and the native library built for those declarations |
| `c.sqlite3` | Conan Center | Installed headers, checked contract and native link inputs |

The prefix selects the provider. The version belongs in the dependency
declaration and the lock. `with get r.regex@1.12.3` still gives
`use r.regex`. An import reads the project's resolved dependencies.
It never searches a registry or runs a package build script.

Keep the exact registry name in the lock. Where a published name needs
an identifier spelling, apply [§18.1](../spec/018_modules.md) to its
package segment. For example, `with get r.unicode-width` prints the import
`use r.unicode_width`. Reject two direct dependencies that would claim
the same import path before changing the project. A transitive dependency
does not acquire a public name in the application.

Resolve a declared package root once for the whole project. A local
module and an installed package claiming the same path are two possible
meanings. Diagnose the conflict with both locations before either can
silently replace the other. Existing local paths such as `r.tools` keep
working in projects without that package. Neither `r` nor `c` becomes a
keyword.

Once a module is found, [§18.2](../spec/018_modules.md) applies unchanged.
Every import supplies a namespace. The last explicit import wins for a
bare name, and a local declaration wins over both. In the opening
program, the explicit import supplies `Regex` ahead of the standard
library fallback. A program using both engines can distinguish them with
`use r.regex as rust_regex`. If the importer cannot present the Rust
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

## Calling a Rust binary

The Rust provider has two jobs. Cargo resolves and builds the crate.
The importer establishes which calls With can make and what each call
promises. Successful compilation of the crate answers only the first
question.

### A crate with a foreign interface

A crate such as `rure` publishes an interface for other languages.
Take the header, exported symbols and [`staticlib` or `cdylib`](https://doc.rust-lang.org/reference/linkage.html)
from the same version, target and feature selection. Check the declared
entry points against the linked artifact. Feed the declarations through
the existing C ABI machinery and apply package contracts and cited
registry facts. Record which facts came from which source.

For example, the `rure` contract pairs the compiled pattern with
`rure_free` and lends it to `rure_is_match`. The header alone cannot
prove either relationship. Running the C proof engine over a header
cannot establish what a Rust implementation stores, frees or runs on
another thread. Preserve the distinction between evidence and proof
in [§31.8.5](../spec/031_contract-language.md).

### A crate with a Rust interface

`with get r.regex` means the requested `regex` crate. It must exercise
`Regex::new` and `Regex::is_match` from that crate. Silently fetching
`rure` would change the API. For example, `rure_compile_must` aborts on
an invalid pattern where `Regex::new` returns an error.

Rust gives its [native calling convention](https://doc.rust-lang.org/reference/items/external-blocks.html#abi)
no stability guarantee. Its [library metadata](https://rustc-dev-guide.rust-lang.org/backend/libs-and-metadata.html)
belongs to rustc. A symbol table cannot tell With how to instantiate a
generic or which input a result borrows. Keep rustc responsible for both
sides of each native Rust call.

1. **Resolve the crate as built.** Use [Cargo metadata](https://doc.rust-lang.org/cargo/commands/cargo-metadata.html)
   for package identities, targets, dependencies and features. The public
   items also depend on conditional compilation, re-exports and macro
   expansion. Discover candidates from compiler-produced information
   for that configuration. Cargo metadata alone has no function signatures.
2. **Check the public API.** Prototype discovery with version-matched
   [rustdoc JSON](https://doc.rust-lang.org/rustdoc/unstable-features.html#json).
   Its format is experimental and documentation can see a different
   configuration. Have rustc check each selected path, receiver, lifetime
   and concrete signature as a downstream user of the actual library.
   Check that the call is legal in safe Rust. An `unsafe fn` needs
   independent evidence for its preconditions. A documentation-only
   item grants nothing. Establish a supported
   toolchain and repeatable extraction test before promising automatic
   coverage of ordinary crates.
3. **Compile the boundary.** A generator written in With produces a
   Rust adapter as temporary input to the user's Cargo build. The adapter
   calls the crate and exports a small, versioned C ABI. It keeps Rust
   values in Rust storage. With generates the matching checked module
   and contract from the same description. Neither the compiler nor the
   application maintains a per-crate shim.
4. **Link the result.** Build the project's Rust adapters together so
   they share one resolved graph and one Rust runtime in the final static
   library. Record the exact exports and native link requirements.
   A normal executable calls the linked code in process. It needs no
   Rust compiler, Cargo process or interpreter at run time.

An existing compatible Rust library can supply the Rust side of the
adapter through the matching rustc. Arbitrary `.rlib` files cannot be
handed directly to the With linker. Calling the native Rust ABI from
With codegen without an adapter would require a separate demonstration
of agreement on layouts, call lowering, instantiation, destruction and
unwinding for each supported toolchain. Keep that question independent
of the package syntax.

### What crosses the boundary

Start with the two operations in the acceptance program. They exercise
a fallible constructor, an owned resource, a borrowed receiver, borrowed
UTF-8 input, a scalar result and destruction.

| Rust operation | With sees | Obligation |
| --- | --- | --- |
| `Regex::new(&str) -> Result<Regex, Error>` | `Regex.new(pattern)` returning a typed `Result` | Construct one owner for the active variant. Preserve the Rust error on failure. |
| `Regex::is_match(&self, &str) -> bool` | `pattern.is_match(text)` | Borrow the pattern and text for the call. A second call remains legal. |
| Drop of the compiled regex | Ordinary scope exit, including early return | Invoke the matching Rust destructor exactly once, in the library that owns the allocation. |
| `Regex::find<'h>(&self, &'h str) -> Option<Match<'h>>` | A later coverage test for a borrowed result | The match borrows the haystack. Reject an escaping match even if the pattern lives forever. |

Pass text as bytes and a length. Preserve embedded zeros and use a valid
empty slice for the empty string. [With strings are UTF-8](../spec/015_strings.md).
A byte buffer needs its own validity check before it can become text.
Encode `Option` and `Result` with explicit tags and only the active
payload. Rust constructs and destroys its own values. With never copies
a Rust `Vec` layout or releases a Rust allocation through its allocator.

A consuming method transfers its receiver once. A mutable borrow needs
exclusive access for its full duration. Keep resources with identity
opaque and preserve pinned addresses. Do not infer that a type may cross
threads, that a callback is synchronous or that a returned reference is
independent. Carry the checked facts into Sema. MIR schedules moves and
drops, and codegen uses the existing `FnAbi` for each foreign entry.

Contain panics on the Rust side. For an unwinding build, translate a
caught panic to a distinct terminal failure after Rust cleanup. Preserve
an aborting build's behavior and report it in the contract. A panic
cannot become `Err`, `None` or a failed match. Never unwind across the
foreign frame. Interactive recovery additionally requires the existing
[bundle admission checks](../toolchain/bundles-and-interfaces.md#session-admission).

Report unsupported items individually in `with contract report r.regex`
and at a call that needs one. For example, before borrowed matches work,
the following diagnostic leaves `is_match` usable.

```text
error: r.regex.Regex.find returns a match that borrows its haystack
       this adapter cannot preserve the match's lifetime
```

If a package provides only an executable, the adapter is incompatible
or no library surface can be used, fail installation before updating
the project. Never emit a stub or ask the application to add `unsafe`.

## Installation and restore

Keep [`with.toml` and `.with/lock.json`](../toolchain/package-management.md)
as the project's dependency declaration and lock. A possible resolution
of the opening example is shown below. The versions are illustrative.

```toml
[deps]
geometry = "1.0.0"
r.regex = "1.12.3"
c.sqlite3 = "3.51.0"
```

* **Resolve.** Keep the provider in every dependency key, including
  the contract lookup. A C package and a Rust crate of the same name
  may have unrelated versions, facts and native symbols. Give Cargo
  the Rust roots together. Preserve registry
  identities, exact versions, checksums, dependency edges and the
  [resolved features](https://doc.rust-lang.org/cargo/reference/features.html).
  Two versions of a transitive crate may coexist. Their types remain
  distinct. Record the Cargo lock data inside the With lock so a fresh
  checkout can reconstruct the build with `--locked`. Keep requested
  features and defaults separate from the effective selection.
* **Build.** Under [D171](../meetings/2026-10-28-D171-a-uat-scenario-uses-only-dependencies-with-get-provides-cleanly.md),
  the user's package operation may invoke Cargo and rustc. Name a missing
  tool or target and the package requiring it. The compiler bootstrap,
  runtime, SDK and standard library acquire no Rust dependency. Make clear
  that [build scripts](https://doc.rust-lang.org/cargo/reference/build-scripts.html)
  and [procedural macros](https://doc.rust-lang.org/reference/procedural-macros.html)
  execute host code. Keep host tools distinct from target libraries.
* **Install.** Collect [Cargo's emitted artifacts](https://doc.rust-lang.org/cargo/reference/external-tools.html)
  and the ordered native link requirements, including repeated libraries,
  frameworks and any runtime companions. Check them against the other
  providers. If both a Rust dependency and `c.sqlite3` supply SQLite,
  verify a shared library identity or reject the conflict with both
  dependency paths. Link order cannot choose the owner of a symbol.
* **Reuse.** Key artifacts by the inputs that produced them, including
  the locked graph, source digests, target, features, toolchain, profile,
  panic strategy, relevant build inputs, adapter version and contract
  facts. Where a build script's inputs cannot be bounded, withhold
  cross-project reuse of that build. A verified hit needs no network
  or producer invocation.
* **Commit.** Stage the interface, binaries and report, validate them
  together, then publish the manifest and lock as one recoverable update.
  Failure leaves the previous project usable. Bare `with get` restores
  exact pins. `with update` changes the requested resolution.
  `with remove` retains anything still needed by another dependency.

The package manager owns resolution. The importer receives a package
identity, a module, its evidence and its link inputs. Generalize the
current C-specific paths in [the CLI](../../src/main.with),
[project configuration](../../src/compiler/ProjectConfig.with),
[lock restore](../../src/compiler/LockFile.with) and
[module resolution](../../src/Resolve.with) around that result. The
[With bundle cache](../../src/compiler/PackageBundles.with) keeps its
native compatibility checks. An adapter and its Rust dependencies
remain foreign code.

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
3. **Rust with an existing ABI.** From an empty project, run
   `with get r.rure@0.2.5` and `use r.rure`. Reproduce the match, miss,
   capture and single drop without supplying project metadata or a
   contract. Check early return and a failed constructor. Remove the
   ownership evidence and require a diagnostic at the affected operation.
4. **Ordinary Rust.** Run the opening program against the actual
   `regex` crate. Verify the linked package identity. Test an invalid
   pattern, empty input, non-ASCII text and an embedded zero. Compare
   results with the crate's own API. Exercise a panic in a separate
   process. Reject a stale adapter and an item enabled only for docs.
   Repeat with a second Rust dependency sharing a transitive crate.
5. **Restore and portability.** Restore a mixed lock offline into a
   fresh project. Exercise an update, a failed update and removal.
   Change a Cargo feature and verify the affected interface and link
   inputs change together. Check macOS, Linux and Windows targets,
   including a host build script during cross-compilation. Verify a
   missing target or native library is diagnosed before publication.
   Keep host-Cargo integration tests separate from the self-hosting
   build and D171's tool-free release scenarios.
6. **Broaden the Rust surface by evidence.** Take borrowed matches
   first. Keep the haystack alive and drop the pattern, then try the
   reverse. Only the first program may keep using its match. For
   generics, let rustc instantiate each demanded concrete signature
   and key it by its type arguments. Require the same positive and
   negative tests for trait objects, retained callbacks and async
   cancellation before exposing each as safe.

The first complete demonstration is the opening program built in a
fresh project and rebuilt from its lock in a second one. Inspect the
binary and the package report as well as the output. They must account
for the With object, the requested Rust crate and the selected SQLite
library, with no application glue.
