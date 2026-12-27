# Packages and Rust interoperability

**Proposal.** A package has the same name at installation and at the point
of use. The programmer chooses the library. With finds its public interface,
checks the calls and links the binary.

**Direct Rust calls are feasible.** A With executable called
`regex::Regex::new`, `is_match` and `find` at their native Rust entry
points. This proposal makes that the path for ordinary crates. The
compiler needs the exact build's calling convention, the code rustc
would emit in a caller and the rules for using the returned value.
The [experiments below](#direct-calls-to-rust) obtained those by hand.
The feature automates them.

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
  A With module exposing the constructor made `use r.rure` work. One
  executable called both this library and the compiled shapes package.
* **An ordinary crate.** Building `regex` 1.12.3 as a `cdylib` produced
  zero exported symbols. That measured the library's foreign exports.
  The `.rlib` contained native code for the constructor. A downstream
  compilation supplied the inline method and cleanup. With called all
  three directly on builds from three versions of rustc.

Today `with get r.rure@0.2.5` rejects the package name. The With registry
is still unavailable. The C provider already installs a package and
exposes its modeled API through `use contracts.sqlite3`.

## One package name

| Request and import | Source | What the compiler consumes |
| --- | --- | --- |
| `geometry` | With package registry | Verified With interface, manifest and object |
| `r.regex` | crates.io | Checked declarations, Rust call and layout information, the crate and the required downstream code |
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

## Direct calls to Rust

`with get r.regex` means the requested `regex` crate. It must exercise
`Regex::new` and `Regex::is_match` from that crate. Silently fetching
`rure` would change the API. For example, `rure_compile_must` aborts on
an invalid pattern where `Regex::new` returns an error.

Here **direct** means that the call instruction in With targets the
Rust implementation. The function may live in the original archive or
in an object rustc would normally emit for a downstream crate. There is
no C entry point, argument-converting function or second process between
the caller and the callee. The application can run without Cargo or rustc.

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

## How With imports a Rust crate

Use **the matching rustc as the authority for each concrete Rust call**.
With owns the caller. Rust's [native ABI](https://doc.rust-lang.org/reference/items/external-blocks.html#abi)
provides no stability guarantee. Its [crate metadata](https://rustc-dev-guide.rust-lang.org/backend/libs-and-metadata.html)
belongs to a particular compiler. This gives us a usable unit of
compatibility, the actual crate build together with the downstream code
and interface produced against it.

### 1. Resolve names and check signatures

`with get` gives Cargo the Rust roots together and reads
[package and feature resolution](https://doc.rust-lang.org/cargo/commands/cargo-metadata.html).
Use compiler-resolved public paths after macro expansion, re-exports
and conditional compilation. [Rustdoc JSON](https://doc.rust-lang.org/rustdoc/unstable-features.html#json)
can enumerate candidates on a supported toolchain. Its experimental
format and documentation configuration make it insufficient to
authorize a call. Cargo metadata has no function signatures.

For each selected item have the matching rustc check the path as a
downstream user against the exact installed archive. Require the
receiver mode, concrete arguments, return type, lifetime relationships,
trait bounds and safety of the call. A function that requires
`unsafe` needs independent evidence for its preconditions. A private
function with a visible symbol stays private. Record an unavailable
item and the reason when any required fact is missing.

### 2. Ask rustc for the code a caller needs

Make one downstream compilation for the program's Rust graph. The With
package provider generates temporary compiler input identifying the
requested function items, type arguments, type layouts and
[`drop_in_place<T>`](https://doc.rust-lang.org/std/ptr/fn.drop_in_place.html)
instances. Taking typed function addresses forces rustc to resolve
concrete instances. Keep those references live through code generation.
Compare them with the actual call sites rustc emits for the requested
signatures. An address can designate a compiler shim, for example for
`#[track_caller]`. Bind only the entry whose ABI was checked.

The output is a set of symbol references, any code rustc had to
instantiate, and the evidence for importing it. The compiled With
program calls those entries directly. The temporary input contains no
application logic. It belongs to the user's package build, like the
crate it consumes. The generator, interface reader and compiler are
written in With.

Install the concrete surface at package resolution. A new generic
instantiation becomes known only once Sema has the application's type
arguments. Batch those demands in the user's build against the locked
graph, with network access disabled. Key each specialization by the
resolved item, concrete types and build identity. A cache hit requires
no rustc invocation. An ordinary import during name lookup executes
no package code.

This second compilation replaces the test object used in the experiment.
Its first acceptance test removes all upstream tests and examples, then
obtains the missing inline method and destructor for `regex`. Reject a
requested instance whose definition or cleanup is absent.

### 3. Record each call once

The compiler already has much of the information we need. In the Rust
reference tree, `compiler/rustc_public/src/mir/mono.rs` exposes
[`Instance::fn_abi`, `mangled_name` and `resolve_drop_in_place`](https://doc.rust-lang.org/nightly/nightly-rustc/rustc_public/mir/mono/struct.Instance.html).
The [pass modes](https://doc.rust-lang.org/nightly/nightly-rustc/rustc_public/abi/enum.PassMode.html)
include direct, pair, cast, indirect and ignored arguments. Some
attribute and cast details there are opaque. This is a compiler API,
with no promise that a stock Cargo command returns it.

Use [rustc's emitted IR](https://doc.rust-lang.org/rustc/command-line-arguments.html#--emit-specifies-the-types-of-output-files-to-generate)
for the physical calls. Read it structurally with the With SDK's LLVM.
Require a reader compatible with that producer. Compare the definition
and downstream call wherever both exist. An optimized-away call is
missing evidence. For layouts require compiler-supplied facts or a
checked projection that keeps the value opaque. Debug info and symbol
names alone cannot establish validity, ownership or a lifetime.

| Record | Information required |
| --- | --- |
| Build | Crate identity and digest, resolved graph, full rustc identity and sysroot, host, target and data layout, features, codegen options, panic strategy and artifact digests |
| Item | Public path, resolved instance, concrete type arguments, symbol, defining object, receiver, input and output modes, lifetimes, effects and provenance |
| Call | Calling convention, hidden arguments, physical parameter order, splitting and casts, extensions, register or memory return, alignment, ABI attributes and unwind behavior |
| Value | Size, alignment, valid representations, initialization state, variant encoding and payload offsets where observed, owner, borrow origins, permitted moves and exact drop instance |

Extend [With's `FnAbi`](../../src/FnAbi.with) with a Rust convention
and enough information to express each checked call. A slice can occupy
two physical arguments, a zero-sized value can occupy none and a return
can add an argument. Preserve the source-level effect in all three
cases. Both declarations and calls consume that one descriptor
([D6](../meetings/2026-07-06-D6-fnabi-is-the-single-abi-source-of-truth-compute-once-both.md)).
The C aggregate classifier never decides a Rust call. Reject a target,
attribute or backend that cannot express the descriptor.

### 4. Link the closure

Let rustc resolve one graph including the allocator, panic runtime,
standard library, native dependencies and required downstream instances.
Use the resulting object set or a single static archive carrying that
closure. Preserve native link order. An unrelated archive of the same
name cannot satisfy a recorded import. A prebuilt `.rlib` is usable
when the matching compiler accepts its metadata, its dependencies are
available and the same verification succeeds. Diagnose the missing
piece for a bare incompatible binary. Never search for a similar
demangled name.

Test each supported compiler and target with two callers, one built by
rustc and one by With, against the same fixture objects. Check values,
moves, both arms of each result and cleanup counts. Repeat after a
compiler upgrade. Installation verifies the descriptors and artifact
digests without invoking arbitrary library entry points. Keep
cross-language LTO disabled until the IR declarations themselves agree.

### What crosses the boundary

Start with the two operations in the acceptance program. They exercise
a fallible constructor, an owned resource, a borrowed receiver, borrowed
UTF-8 input, a scalar result and destruction.

| Rust operation | With sees | Obligation |
| --- | --- | --- |
| `Regex::new(&str) -> Result<Regex, Error>` | `Regex.new(pattern)` returning a typed `Result` | Construct one owner for the active variant. Preserve the Rust error on failure. |
| `Regex::is_match(&self, &str) -> bool` | `pattern.is_match(text)` | Borrow the pattern and text for the call. A second call remains legal. |
| Drop of the compiled regex | Ordinary scope exit, including early return | Invoke the exact Rust drop instance once, including any fields whose type needs cleanup. |
| `Regex::find<'h>(&self, &'h str) -> Option<Match<'h>>` | An optional match with its origin in the text argument | The match borrows the haystack. Reject an escaping match even if the pattern lives forever. |

Pass text as bytes and a length. Preserve embedded zeros and use a valid
empty slice for the empty string. [With strings are UTF-8](../spec/015_strings.md).
A byte buffer needs its own validity check before it can become text.

The measured macOS arm64 `Regex::new` returned indirectly into 32 bytes
aligned to eight. On the 1.97.1 build a zero first word selected `Err`
with its payload eight bytes into the result. `Ok` occupied the whole
record. The compiled Rust drop code tested exactly that distinction.
An explicit tag added by With would corrupt this layout. `memchr` used
a different representation, a tag followed by an index meaningful
only for `Some`.

Test the recorded discriminator before reading a payload. Never read
inactive bytes. Keep the Rust value in aligned storage while it is
owned there. If With moves out an active payload, disarm the original
drop and arm the new owner's drop exactly once. Otherwise drop the
original result in place. With never releases a Rust allocation
through its allocator.

A consuming method transfers its receiver once. A mutable borrow needs
exclusive access for its full duration. Keep resources with identity
opaque and preserve pinned addresses. Do not infer that a type may cross
threads, that a callback is synchronous or that a returned reference is
independent. Carry the checked facts into Sema. MIR schedules moves and
drops, and codegen uses the existing `FnAbi` for each foreign entry.

For the first direct calls require evidence that no unwind can enter
With, including through destructors and callbacks. An aborting build
retains its terminal behavior. Record it in the contract. Silently
changing an unwinding build to abort would change the program. Reject a
potentially unwinding call until its cleanup path is supported. A panic
cannot become `Err`, `None` or a failed match. Interactive recovery
additionally requires the existing
[bundle admission checks](../toolchain/bundles-and-interfaces.md#session-admission).

Report unsupported items individually in `with contract report r.regex`
and at a call that needs one. If an importer cannot prove where a
match borrows from, the following diagnostic leaves `is_match` usable.

```text
error: r.regex.Regex.find returns a borrowed match
       the importer could not verify which argument owns the matched text
```

If a package provides only an executable, the ABI is incompatible
or no library surface can be used, fail installation before updating
the project. Never emit a stub or ask the application to add `unsafe`.

### Crates that publish a C API

`with get r.rure` selects a different package. Take its header, exports
and [`staticlib` or `cdylib`](https://doc.rust-lang.org/reference/linkage.html)
from the same version, target and feature selection. Use the existing
C ABI machinery for those declared C entries. Package contracts or
cited facts establish that the pattern is lent to `rure_is_match` and
released by `rure_free`. The C proof engine cannot establish what a
Rust body does by reading its header. Preserve [§31.8.5](../spec/031_contract-language.md).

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
  panic strategy, relevant build inputs, importer version and contract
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
3. **Native Rust calls.** Link `unicode-ident` directly. Check a digit,
   a combining mark and an invalid Unicode scalar. Refuse the invalid
   scalar before entering Rust. Run `memchr` on all three hosts. Assert
   that the Windows call returns its pair in registers. Use a deliberate
   C-style hidden return pointer as a negative descriptor test and
   reject it before execution.
4. **Ordinary Rust.** Run the opening program against the actual
   `regex` crate without any C exports or upstream test objects. Verify
   the linked symbols and their defining objects. Test an invalid
   pattern, empty input, non-ASCII text and an embedded zero. Compare
   results and drop counts against a Rust caller. Exercise an aborting
   panic in a separate process and refuse an unverified unwind. Reject
   a stale descriptor and an item enabled only for docs. Repeat with
   a second Rust dependency sharing a transitive crate.
5. **Rust with an existing C API.** From an empty project, run
   `with get r.rure@0.2.5` and `use r.rure`. Reproduce the match, miss,
   capture and single drop without supplying project metadata or a
   contract. Check early return and a failed constructor. Remove the
   ownership evidence and require a diagnostic at the affected operation.
6. **Restore and portability.** Restore a mixed lock offline into a
   fresh project. Exercise an update, a failed update and removal.
   Change a Cargo feature and verify the affected interface and link
   inputs change together. Check macOS, Linux and Windows targets,
   including a host build script during cross-compilation. Verify a
   missing target or native library is diagnosed before publication.
   Keep host-Cargo integration tests separate from the self-hosting
   build and D171's tool-free release scenarios.
7. **Broaden the Rust surface by evidence.** Take borrowed matches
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
