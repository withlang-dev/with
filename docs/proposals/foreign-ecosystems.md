# Foreign ecosystems

**Proposal.** A With programmer who needs to read an image should be
able to install OpenCV, import it and read the image. With takes care of
the C++ build. The same experience should extend to libraries that need
an interpreter and to packages that run in the browser.

| Install | Import | Where the library comes from |
| --- | --- | --- |
| `with get geometry` | `use geometry` | With registry |
| `with get c.sqlite3` | `use c.sqlite3` | Conan, C interface |
| `with get r.regex` | `use r.regex` | crates.io |
| `with get cpp.opencv` | `use cpp.opencv` | Conan, C++ interface |
| `with get py.numpy` | `use py.numpy` | PyPI |
| `with get js.d3` | `use js.d3` | npm |

After the import the programmer calls functions, passes values, handles
errors and releases resources in With. No application bindings, build
file edits, linker flags, interpreter setup or `unsafe` blocks. The
same rules apply when a library author publishes a With package that
uses one of these dependencies internally.

This extends [Packages and Rust interoperability](packages-and-rust-interop.md).
That proposal owns the package model, With binaries, C contracts and
Rust compilation. This one asks what else we should support, what each
ecosystem brings into a program and how to tell when the experience works.

**Status.** The table is the target. Today the C installer works and
`use contracts.sqlite3` exposes the modeled API. Reading a header
[as C++](../spec/016_ffi.md) reaches declarations with C linkage. The
[Rust experiments](packages-and-rust-interop.md#what-works-today) used
hand-matched declarations. The additional providers and their spellings
below are proposals. None of the acceptance programs below has passed
through those providers yet.

## What should feel the same?

When a With library and a foreign library have the same contract, apply
[the same caller test](packages-and-rust-interop.md#the-same-caller).
Change the import. Leave the rest of the file alone.

When two libraries give an operation the same name, try an input
on which they disagree.

A scientist wants the peak reading in a native With notebook.

```with
use py.numpy as np

fn main:
    let readings: List[f64] = [2.0, 5.0, 3.0]
    let peak = np.max(readings).unwrap()
    assert(peak == 5.0)
```

A browser application wants the peak for a chart.

```with
use js.d3

fn main:
    let readings: List[f64] = [2.0, 5.0, 3.0]
    let peak = d3.max(readings).unwrap()
    assert(peak == Some(5.0))
```

For these calls on a list of floats, the proposed result types are
`Result[f64, PythonError]` and `Result[Option[f64], JsError]`. The table
shows the results before `unwrap`. The caller chooses what to do with
a failed call.

| Readings | [NumPy max](https://numpy.org/doc/stable/reference/generated/numpy.max.html) | [D3 max](https://d3js.org/d3-array/summarize#max) |
| --- | --- | --- |
| 2, 5, 3 | `Ok(5.0)` | `Ok(Some(5.0))` |
| No readings | `Err` carrying Python's `ValueError` | `Ok(None)` |
| 2, NaN, 3 | `Ok(NaN)` | `Ok(Some(3.0))` |

NumPy propagates NaN. D3 ignores it and returns `undefined` if nothing
is comparable. Here `undefined` has one meaning and can become `None`.
An exception thrown by JavaScript is still an `Err`. Choosing the library
is how the programmer chose those behaviors. With must preserve them.

## Which ecosystems earn a place?

Start with the libraries a programmer would otherwise have to leave With
to use. The order below is a recommendation based on the work each
ecosystem unlocks. Actual demand is still an open question.

| Ecosystem | What someone comes for | First evidence to require |
| --- | --- | --- |
| C | SQLite, codecs, operating system libraries | A safe resource API over the installed binary |
| Rust | Regex, parsers, data structures and systems libraries | A new With type passed through a Rust generic offline |
| C++ | OpenCV, geometry, simulation and existing native SDKs | A class, a template and a view over someone else's storage |
| Python | NumPy, scientific computing, machine learning and notebooks | A real wheel with native extensions on a machine without Python |
| JavaScript and TypeScript | D3, visualization and the browser's application ecosystem | A browser bundle calling npm code and receiving a callback in With |

**C++ is the next native investigation.** It can reuse Conan and the
header work. It tests whether we can carry the C experience through
classes, overloaded calls and shared storage. **Python is the first
hosted investigation.** NumPy forces us to solve distribution and array
ownership together. **Start JavaScript in the browser.** The target
already supplies the execution engine, and D3 gives a visible result.

Keep the [100% Cargo compatibility goal](packages-and-rust-interop.md#cargo-package-coverage).
Measure coverage independently for each ecosystem. For example, a
browser chart exercises npm library consumption. It tells us nothing
about npm command-line tools, native add-ons or Node services.

## What a provider supplies

A prefix chooses where and how to resolve a package. It doesn't dictate
how every call executes. `c.` and `cpp.` can select two interfaces to
one Conan package. A Python package can load a native extension. A Rust
crate can publish a C API as well as a Rust library.

| How a call runs | What With needs | What runs with the application |
| --- | --- | --- |
| Compiled With or Rust library | Installed interfaces, code and the information required to compile new instances | Native code and its linked dependencies |
| Native C or C++ interface | Declarations, verified contracts, target ABI and any required generated code | The native library and its runtime dependencies |
| Hosted object or function | Module identity, checked operations, value conversions and rules for the host | The selected interpreter or the target's existing host |

Keep these choices inside the provider. There is one `use`, one module
lookup and one set of With ownership rules. No `r_import`, `cpp_import`
or `py_import`. A programmer who chooses `py.numpy` authorizes a Python
dependency for that target. A programmer who chooses `r.regex` gets the
selected crate even if another regex implementation is already linked.

### Names and identity

Follow the [package naming rules](packages-and-rust-interop.md#one-package-name).
`with get` prints the exact import. Versions stay in the manifest and
lock. A local alias such as `np` changes only how this file spells a name.

Keep the registry name, selected entry point and With path separately.
For example, `with get py.pillow` would give `use py.pillow`, while the
[Python import package is `PIL`](https://packaging.python.org/en/latest/discussions/distribution-package-vs-import-package/).
For `with get js.@observablehq/plot` preserve the npm scope and propose
`use js.observablehq.plot`. Never infer a registry dependency by reversing
a normalized spelling. Reject a collision before changing the project.
If a distribution supplies several modules, expose the public choices
under its root. A transitive installation grants no application import.

Resolve each ecosystem's roots together under its own dependency rules.
Preserve distinct instances where the resolver requires them. A type
re-exported by two modules keeps the defining instance's identity.
Objects in two interpreters can have identical class names and still
belong to different interpreters.

Check the combined application as well. Two interfaces to one compatible
Conan binary share it. If a wheel and a native dependency bring conflicting
copies of a library into one process, show both dependency paths and the
conflict. Never merge them on the strength of a filename or pass an
object allocated by one to the other's destructor.

### From a package to a call

The provider gives the compiler a module with declarations, the evidence
behind each operation and the files required to link or run it. Keep
host-specific representations private to that provider. Sema checks the
ordinary With call and selects any conversion. MIR schedules borrows,
transfers and cleanup. Code generation uses `FnAbi` for every native
call, including a call into an interpreter.

This works in both directions. A With resource can implement an imported
Rust trait. A With closure can handle a browser event. In each case
the provider must establish how the foreign code can use the With value
and when it is finished with it. Matching method names alone proves
neither.

## Five tests of the design

### C. A statement keeps its database alive

Install SQLite, write `use c.sqlite3` and run the
[combined program](packages-and-rust-interop.md#packages-and-rust-interoperability)
with `geometry` and `r.regex`. Observe finalization before close, including
on an error path. Reject a statement that would outlive its database.
Require [contract evidence](../spec/031_contract-language.md) for those
relationships. A header can tell us which pointer a function accepts.
It cannot tell us how long the library keeps it.

### Rust. The consumer invents a type

Apply [D294](../meetings/2026-12-27-D294-independent-rust-consumers.md)
in full. After installation, remove access to Cargo, rustc, Rust compiler
libraries and the crate sources. Define a new resource in With, implement
an imported Rust trait for it and pass it to a previously uninstantiated
generic. Check the result, the associated type and destruction on every
exit. The [three Rust feasibility tests](packages-and-rust-interop.md#rust-feasibility-tests)
remain the measure of success. Generating a downstream Rust crate to
answer the new call would fail this test.

### C++. Who owns the pixels?

```with
use cpp.opencv as cv

fn main:
    let image = cv.imread("tile.png", cv.IMREAD_GRAYSCALE).unwrap()
    assert(not image.empty())
```

The proposed binding catches a thrown C++ exception at the boundary.
[An unreadable image](https://docs.opencv.org/4.x/d4/da8/group__imgcodecs.html)
ordinarily returns an empty matrix. Run both paths and distinguish them.
The example assumes a checked, infallible projection for `empty`.

Then take a rectangular view of the [matrix](https://docs.opencv.org/4.x/d3/d63/classcv_1_1Mat.html).
Two objects with the same C++ type demand different lifetime checks.

* With OpenCV-owned, reference-counted pixels, destroy the original
  matrix header and read the view. Its own header keeps the pixels alive.
* With a matrix over a borrowed With buffer, reject returning the view
  beyond the buffer's lifetime. Keep the restriction across a C++ header
  copy. An explicit deep copy can have an independent lifetime.

The first implementation should investigate the SDK's Clang facilities
for C++ declarations, overload resolution and template instantiation.
[Swift's C++ importer](https://www.swift.org/documentation/cxx-interop/)
is a useful precedent. Pin the target ABI, compiler configuration,
standard library, headers and definitions used by the binary. Check
ownership, invalidation and retention separately from the C++ types.

Require a template specialization chosen by the With caller after
installation. Compare overload choice and results with a C++ caller.
Exercise a move-only value, a failing constructor and cleanup after an
exception. Permit compiler-generated native helpers for construction,
calls and exception handling. No exception may unwind through a With
frame. Repeat with the host compiler removed. This last step measures
what the SDK would have to supply.

### Python. Ship the environment with the program

A native application using `py.numpy` carries a locked
[embedded CPython](https://docs.python.org/3/extending/embedding.html),
its standard library, the resolved distributions and the native libraries
their extensions need. Match [wheel compatibility tags](https://packaging.python.org/en/latest/specifications/platform-compatibility-tags/)
against the **target** interpreter, ABI and platform. Run the readings
test on a clean machine with no Python installation. Repeat with a
different version in the user's site directory. The answer and the
loaded files must be identical.

A Python object keeps a reference in the interpreter that owns it.
Arrange access and release under that interpreter's thread and locking
rules. Dropping the With handle releases its reference. Where the object
also represents a closeable resource, require a contract for closing it
at scope exit. Waiting for garbage collection cannot satisfy that contract.

Compare two paths through NumPy.

* A list of numbers passed to a read-only reduction may be converted
  to a temporary array if no mutation, retention or identity is observable.
* A slice returned from an array can share storage. Preserve its owner,
  element type, shape, strides, device and write permissions. Keep a
  strided slice live past the original handle, check a mutation through
  it and reject a conflicting With borrow. Never implement a mutable
  view by copying values out and writing them back later.

Use the [With array design](future-std-array.md) and
[NumPy's DLPack support](https://numpy.org/doc/stable/reference/generated/numpy.from_dlpack.html)
to test sharing where their guarantees agree. A read-only exchange
cannot implement a writable view. An explicit copy remains useful.

### JavaScript and TypeScript. Make a chart respond

Bundle [D3](https://d3js.org/getting-started) and the With program
for the [browser host](017-browser-compiler.md). Run the readings test
offline. Draw a bar for each reading, register a With click handler and
check that a click delivers the right datum. Remove the listener, release
the captured With resource and verify that another click cannot reach it.

The browser runs the JavaScript and With runs as WebAssembly. Resolve
the npm entry point under the selected target's [export conditions](https://nodejs.org/api/packages.html#conditional-exports).
A package requiring Node's filesystem needs a suitable host. Report that
requirement in a browser build, including the dependency that introduced
it. Selecting a browser dependency never starts a local Node service.

[TypeScript declaration files](https://www.typescriptlang.org/docs/handbook/2/type-declarations.html)
describe the JavaScript API. Use the same `js.` provider. If the selected
package ships TypeScript source, record its compilation as a build input.
Exercise a missing property, a thrown value and a rejected promise.
Preserve the distinction between `null` and `undefined` whenever the
API distinguishes them. Reject a lossy integer conversion to a JavaScript
`Number` unless the programmer has requested that conversion.

## What every provider has to prove

**A signature is a starting point.** For each operation record where
the compiler learned its types, ownership, valid representations, lifetime
relationships, thread restrictions, error behavior and cleanup. Use the
producer's semantics, a checked contract or a proof. A Python `.pyi`
or TypeScript `.d.ts` file can guide lookup. It cannot guarantee that a
runtime result has the advertised shape or that a callee releases a
callback before returning.

Validate a dynamic result before constructing a typed With value.
For an unknown but safely retainable object, keep an opaque handle and
offer checked operations. If the requested call would lend a pointer to
code of unknown retention, reject that call and name the missing fact.
An unsupported export remains visible with its diagnostic. No lookup
through to a same-named standard library function.

**One value has one history.** A borrowed carrier keeps its storage.
An owned one may transfer its live parts into a With value under a
defined conversion. A callback the library retains needs an owner until
the last possible invocation. Test cancellation during a callback,
re-entry and teardown with a call in flight. If a host can run the
callback on another thread, check every capture against that fact.

## The test that crosses three ecosystems

Build a With test package `tiles` that obtains a
grayscale region from OpenCV and computes its maximum with NumPy. The
consumer writes only `with get tiles` and `use tiles`. Use an image with
a bright border outside the region so a mistaken contiguous read gives
the wrong answer. Check the result, strides and last release against
the original libraries. Ship Python and OpenCV transitively and show
the consumer why both are present. Reject a browser build if this graph
has no compatible browser artifacts. Never send the pixels to a server
as an implicit way to run the call.

## When code runs

Extend the [installation and restore rules](packages-and-rust-interop.md#installation-and-restore)
to hosted packages. The project has one lock. It retains each provider's
resolution, the selected entry points, target requirements, contracts,
runtime companions and build inputs.

| Operation | Work it authorizes |
| --- | --- |
| `with get` | Resolve, download and verify. List the resulting runtime dependencies and why they are needed. |
| Authorized package build | Execute the identified build steps under the user's trust policy. Check transitive recipes, Python build backends and npm lifecycle scripts too. |
| `use`, completion, checking or opening a notebook | Read installed declarations. No network, install hooks, Python imports or JavaScript module evaluation. |
| Compile a caller | Check calls, supply demanded specializations and assemble the selected target's code and runtime files. |
| Run | Initialize the required modules under the host's normal rules and execute the program. Surface initialization failures through the documented error path. |

Keep package acquisition separate from permission to run host code.
An offline resolver cannot constrain a build script. Apply the same
distinction if preparing dependency metadata would execute package code.
For a [notebook](017-notebook.md), the kernel target determines which
packages can run. Opening the notebook in a browser gives its native
kernel no access to the page's JavaScript objects.

Honor [binary and source pins](packages-and-rust-interop.md#binary-and-source-pins).
Restore a binary installation offline from verified artifacts, including
the interpreter, extensions or browser assets it needs. Source restoration
also requires the locked sources, target and build tools, inputs and
authorization. Remove one extension and confirm that restore names it,
shows the dependency path and leaves the previous installation usable.

Keep [ordinary native builds](../mission.md) independent of these hosts.
Build a With-only program on a clean machine and inspect its files and
loaded libraries. Adding an unrelated Python application to the same
machine must change neither. The user's package operation can use host
tools under [D171](../meetings/2026-10-28-D171-a-uat-scenario-uses-only-dependencies-with-get-provides-cleanly.md).
The compiler, SDK, runtime and standard library gain no such dependency.

## What else should we pull in?

Choose the next provider by the library it would unlock. Several source
languages can share a registry or a runtime. Some libraries can already
publish everything their callers need through a C interface.

| Candidate | Reason to reach for it | Experiment that would justify a provider |
| --- | --- | --- |
| Objective-C and Swift | Apple frameworks and Swift packages | Call a framework, retain an object and deliver a completion on the required executor. Separate platform SDK lookup from Swift Package Manager resolution. |
| Java and Kotlin | Maven libraries and Android APIs | Use one JVM library from both languages, propagate an exception and release a retained callback. Check Android separately. |
| C# and other .NET languages | NuGet and existing business libraries | Consume a generic collection and an asynchronous operation, then dispose a resource deterministically. |
| Go | Existing services' client libraries | Use a Go module with a callback and prove how the Go runtime, scheduler and pointer rules coexist with With. |
| Zig | Native libraries and compile-time specialization | Compare a published C interface with a call that needs a new compile-time argument. |
| Fortran | Scientific solvers and numerical libraries | Pass a strided array to a solver and verify mutation, storage order and the required numerical runtime. |

Don't reserve prefixes for these yet. Bring one real package, its
ordinary upstream caller, the desired With caller and a case that breaks
a naive binding. Run both callers on the same inputs. Compare the
answers, errors, effects and resource lifetimes. Record the targets and
package roles exercised before making a coverage claim.

## Using a library and migrating it

`with get py.numpy` should run the installed NumPy. A
[Python migration](pre-1.0-with-migrate-python-spec.md) can translate
the application around that call and keep the library dependency.
A migration stub cannot count as a working import. Replacing the
dependency with a With implementation is a separate choice.

That distinction matters for the standard library. A scientist can
choose NumPy for one application. Putting the same dependency inside
`std` would give ordinary With programs a Python runtime they never
chose. A candidate for `std` still has to build with our own sources
and SDK and run on the operating system alone.
