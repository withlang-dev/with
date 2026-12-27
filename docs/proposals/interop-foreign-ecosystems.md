# Foreign ecosystems

**Proposal.** A With programmer who needs to read an image should be
able to install OpenCV, import it and read the image. With takes care of
the C++ build. The same experience should extend to libraries that need
an interpreter and to packages that run in the browser.

| Install | Import | Where the library comes from |
| --- | --- | --- |
| `with get geometry` | `use geometry` | With registry |
| `with get c.sqlite3` | `use c.sqlite3` | Conan, C interface |
| `with get rs.regex` | `use rs.regex` | crates.io |
| `with get cpp.opencv` | `use cpp.opencv` | Conan, C++ interface |
| `with get py.numpy` | `use py.numpy` | PyPI |
| `with get js.d3` | `use js.d3` | npm |

After the import the programmer calls functions, passes values, handles
errors and releases resources in With. No application bindings, build
file edits, linker flags, interpreter setup or `unsafe` blocks. The
same rules apply when a library author publishes a With package that
uses one of these dependencies internally.

**One contract language, many generators.** At installation, `with get`
generates and checks a [With Contract Language (WCL)](../spec/031_contract-language.md)
contract for each foreign library. The contract applied to the library's
declarations gives the programmer the With interface. An ordinary `use`
reads the installed result.

Adopt that architecture with the Rust work in
[Packages and Rust interoperability](interop-packages-and-rust-interop.md).
Python, C++ and JavaScript can follow in a later release. The
[`tiles` release test](#the-tiles-release-test) puts OpenCV and NumPy
behind a single With import.

**Status.** The table is the target. Today the C installer works and
`use contracts.sqlite3` exposes the modeled API. Reading a header
[as C++](../spec/016_ffi.md) reaches declarations with C linkage. The
[Rust experiments](interop-packages-and-rust-interop.md#what-works-today) used
hand-matched declarations. The additional providers and their spellings
below are proposals. None of the acceptance programs below has passed
through those providers yet.

## One contract library per ecosystem

Each foreign ecosystem has its own contract library. The prefix names
that library in both `with get` and `use`. Installing `rs.regex` adds
the generated `regex` module to the Rust contract library. With installs
only the requested packages and their dependencies. Native With packages
such as `geometry` keep their unprefixed names.

For fetched C packages, [`c` replaces `contracts`](interop-packages-and-rust-interop.md#c-packages).
Rust uses `rs`, matching the `.rs` source extension. That leaves `r`
available for a future R provider. C++, Python and JavaScript use `cpp`,
`py` and `js` respectively. Each provider brings its own generator and
reviewed facts. All share WCL, its verifier and its provenance rules.

## How a contract becomes the interface

Consider one line of the SQLite caller.

```with
let row = db.prepare("SELECT 4, 5").unwrap()
```

Where did the method, the result and the lifetime of `row` come from?
Here is an excerpt from the [SQLite registry facts](../../registry/c/sqlite3/facts.with).
The file also describes the database, its errors and its close operation.
The citations on the individual clauses are omitted here.

```with
    resource Statement wraps *mut sqlite3_stmt
        from sqlite3_prepare_v2(out param 3)
        drop sqlite3_finalize
        borrows param 0
        ok SQLITE_OK
        message sqlite3_errmsg
        thread creator
    fn sqlite3_prepare_v2
        rename prepare
        param nByte fixed -1
        param pzTail fixed null
        lend
```

The database is the receiver. The contract names the method, tells
SQLite to read to the end of the string and declines the unused tail
pointer. The output slot produces a `Statement`. The status determines success, the
statement depends on the database and its drop calls `sqlite3_finalize`.
The programmer supplies just the SQL.

[D263](../meetings/2026-11-29-D263-wcl-is-general-and-drops-the-c-prefix.md)
already gives WCL scope across languages. [Section 31.2](../spec/031_contract-language.md)
defines concrete subjects and checking rules for C imports today.
Generalize the [C installation process](../spec/016_ffi.md#162b15-contracts-for-fetched-packages)
by teaching each provider to identify its declarations and establish
the facts WCL needs. Keep one meaning for a borrow, a retained callback
or a transfer of ownership across all providers.

Each generator should recover the most idiomatic interface the evidence
supports. A producer and destroyer give a constructor and automatic
`Drop`. A pointer and its verified element count can become a slice.
A nullable result can become `Option` when absence has one meaning.
An iterator can use ordinary With iteration once the contract establishes
which values survive the next step. Naming a method is presentation.
Letting a value outlive its source requires a separate guarantee.

| Provider | What its generator reads | What the caller should see |
| --- | --- | --- |
| C | Headers, annotations, implementation proofs and reviewed facts | `db.prepare(sql)` produces a dependent statement with automatic cleanup |
| Rust | Compatible crate metadata, signatures, bounds, lifetimes and MIR | `Regex.new(pattern)?`, a method on the regex and a match borrowing the input text |
| Python | Distribution metadata, stubs, annotations, source and extension contracts | `np.max(readings)` with a checked scalar result |
| C++ | Clang declarations, overloads, template definitions, implementation evidence and contracts | A matrix value with methods, destruction and a view tied to its backing storage |
| JavaScript | Module exports, TypeScript declarations, source and host contracts | A callable `d3.max` and a listener that owns its With captures while registered |

### What installation establishes

1. **Identify the declarations.** Bind each operation to its defining
   package instance, target and declaration. A re-export or a local
   spelling cannot change the contract. Obtain the evidence without
   importing Python modules or evaluating JavaScript to discover names.
2. **Generate WCL.** Apply the [provenance and precedence rules](../spec/031_contract-language.md).
   Record who vouches for each fact. A producer guarantee applies to the
   admitted producer and artifact. A proof applies to the build it
   analyzed. Preserve the authorship of annotations, package claims,
   cited registry facts and explicitly adopted profiles.
3. **Check the result.** Verify that each clause applies to its subject
   and that every safe operation has the guarantees its presentation
   requires. Reject unresolved contradictions. For missing evidence,
   keep the strongest supported operation and report what is missing
   for the requested one. Preserve unavailable names so lookup cannot
   silently select a different library.
4. **Install once.** Publish the readable `contract.with`, its evidence
   report and the checked module together with the artifacts. Fingerprint
   the contract, evidence, generator version, producer, target and inputs
   in the lock. A verified cached or distributed result with the same
   inputs is reusable offline. Keep project overrides separate, attributed
   and checked against the pinned evidence. Include them in the effective
   interface fingerprint so a local override cannot change a shared cache.

**A generator cannot make a claim on the user's behalf.** Under
[§31.9](../spec/031_contract-language.md), even an empty `fn f` can
assert that a resource parameter is neither kept nor freed. Generating
one for every discovered function would quietly manufacture safety
guarantees. A name, documentation heuristic or AI suggestion may propose
a clause for review. It grants nothing on its own. Remove the only
evidence for a grant and verify that regeneration loses the capability,
names the missing fact and attributes no new claim to the application.

Regenerate twice from identical inputs and compare contracts and
fingerprints. Change one cited fact and check that the affected
interface and its consumers are rechecked. Import the installed package
with the generator unavailable. Completion, checking and compilation
must still work from the installed graph.

### What waits for a caller

Install a generic operation once with its parameters, constraints and
conditional obligations. The With caller may later introduce a type
that didn't exist at installation. Sema checks the concrete arguments
against those obligations and selects the conversion for the actual
call. The provider supplies the producer-specific facts and code needed
for that instance. This doesn't regenerate the package contract.

Keep Rust trait solving, layout and MIR compilation in the
[Rust importer](interop-packages-and-rust-interop.md#how-with-imports-a-rust-crate).
WCL can refer to the resolved declaration and its guarantees. Copying
the Rust trait system into WCL would leave two owners for each answer.
With MIR schedules transfers, borrows and cleanup. `FnAbi` remains the
authority for native calls, including calls into a hosted runtime.

## What should feel the same?

When a With library and a foreign library have the same contract, apply
[the same caller test](interop-packages-and-rust-interop.md#the-same-caller).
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

### Dynamic results in a statically typed program

| Evidence for this operation | With interface |
| --- | --- |
| Verified type and contract | An ordinary typed operation with the established guarantees |
| A declared result shape, such as a Python `.pyi` or TypeScript `.d.ts` entry | A typed operation that validates the returned value before constructing the With result |
| Unknown result type, safe to hold | An opaque `PyObject` or `JsValue` belonging to its host, with checked extraction |

In the readings examples, `PythonError` and `JsError` have distinct
variants for a foreign failure and a failed conversion. Test three
operations in each host.

* Raise an exception. Preserve the original foreign error and its context.
* Declare a floating-point result and return text. Report a conversion
  error naming the operation, expected type and observed type. Never
  construct an `f64` from that text.
* Return an unknown object without a declaration. Keep its handle and
  let the caller request a checked conversion.

An untrusted hint predicting the wrong type is an expected way for
conversion to fail. A violated trusted guarantee, such as a null result
from a producer contracted `nonnull`, follows the existing
[contract failure rules](../spec/031_contract-language.md). A runtime
type check cannot prove a native pointer safe or recover a loan already
violated. Where even the handle cannot be held safely, refuse the call.

## Which ecosystems earn a place?

Start with the libraries a programmer would otherwise have to leave With
to use. The order below is a recommendation based on the work each
ecosystem unlocks. Actual demand is still an open question.

| Ecosystem | What someone comes for | First evidence to require |
| --- | --- | --- |
| C | SQLite, codecs, operating system libraries | A safe resource API over the installed binary |
| Rust | Regex, parsers, data structures and systems libraries | A new With type passed through a Rust generic offline |
| Python | NumPy, scientific computing, machine learning and notebooks | A real wheel with native extensions on a machine without Python |
| C++ | OpenCV, geometry, simulation and existing native SDKs | A class, a template and a view over someone else's storage |
| JavaScript and TypeScript | D3, visualization and the browser's application ecosystem | A browser bundle calling npm code and receiving a callback in With |

**After Rust, start with Python.** A [With notebook](017-notebook.md)
that can use NumPy on a clean machine gives scientists a reason to try
With on their existing data. Follow with a SciPy operation and a pandas
table in the same kernel. Then bring in C++ through Conan and the SDK
to test shared storage across OpenCV and NumPy. Start JavaScript in the
browser, where the target already supplies the execution engine.

Keep the [100% Cargo compatibility goal](interop-packages-and-rust-interop.md#cargo-package-coverage).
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
lookup and one set of With ownership rules. A programmer who chooses
`py.numpy` authorizes a Python dependency for that target. A programmer
who chooses `rs.regex` gets the selected crate even if another regex
implementation is already linked.

### Names and identity

Follow the [package naming rules](interop-packages-and-rust-interop.md#one-package-name).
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

### One runtime graph per application

Resolve the interpreter, JavaScript host and native library requirements
of the whole application, including dependencies hidden behind With
packages. Record which packages share a runtime and which target supplies
it. Compatible requirements share an instance by default. Diagnose
incompatible requirements with both dependency paths unless the project
explicitly selects a supported isolation mechanism.

At run time enforce the owning instance on each handle, including after
a notebook kernel restarts. Verify that two packages sharing an interpreter
can exchange the same object. Reject a handle crossing into an isolated
interpreter or a replacement kernel before invoking any code on it.
Transporting a value by serialization requires a defined, requested
conversion.

Check the combined application as well. Two interfaces to one compatible
Conan binary share it. If a wheel and a native dependency bring conflicting
copies of a library into one process, show both dependency paths and the
conflict. Never merge them on the strength of a filename or pass an
object allocated by one to the other's destructor.

## Where WCL needs to grow

Start with the desired contract for each caller. Try the current
[clause vocabulary](../spec/031_contract-language.md) first. The table
identifies the facts to test, with existing clauses shown in code.
Only the SQLite example above has a C subject for every clause today.

| Caller | What carries over | What the exercise must establish |
| --- | --- | --- |
| SQLite `prepare` | `from`, `drop`, `borrows param`, `ok`, `rename` and fixed parameters | Recover the existing interface and provenance unchanged under `use c.sqlite3`. No new clause. |
| Rust `Regex` | Resource construction and destruction, `returns borrow … from param …` | Bind the clauses to Rust declarations, including a match whose origin is the haystack. Preserve the typed error and the producer's drop semantics. |
| Rust `measure[T]` | Consumption, borrowing and transfer of an owned result | Refer to a family of declarations. Check the trait and associated output for the caller's `T`, including a new With resource. |
| OpenCV region | `borrows param`, `preserves param` and invalidation | Carry the actual backing owner's lifetime through a header copy. Distinguish shared storage from an independent allocation. |
| NumPy slice and reduction | `buffer param … len param …` describes a flat input. `thread creator` restricts a resource. | Establish strided access, permission to borrow across aliases, interpreter identity and a checked result conversion. |
| D3 listener and hosted promise | `callback`, `retains` and `callback_thread` | Describe which event stops future calls, when in-flight use ends and whether cancellation can stop the operation. |
| `tiles` | Compose the contracts at each call | The consumer sees a With function. No special clause for a mixed-language package. |

First extend how WCL identifies a subject, including an overload or a
generic family. Reuse ordinary With types for typed errors, optional
values and asynchronous results. Add a general clause only where an
observable guarantee cannot be represented, such as the end of foreign
access after cancellation. Keep wheel selection, template compilation,
Rust layout and event-loop scheduling in their providers.

For each foreign operation, first write the reference contract by hand
using today's WCL. Record the first declaration or guarantee the checker
cannot express. Extend the subject or clause and run that case again.
Then compare the generator's output with the reference contract and
its expected With interface. Remove one piece of evidence and check the
weaker interface or the precise rejection. Reference contracts are
compiler tests. A package user never writes them.

## Five tests of the design

### C. A statement keeps its database alive

Install SQLite, write `use c.sqlite3` and run the
[combined program](interop-packages-and-rust-interop.md#packages-and-rust-interoperability)
with `geometry` and `rs.regex`. Observe finalization before close, including
on an error path. Reject a statement that would outlive its database.
Require [contract evidence](../spec/031_contract-language.md) for those
relationships. A header can tell us which pointer a function accepts.
It cannot tell us how long the library keeps it.

### Rust. The consumer invents a type

Generate the contract for `rs.regex` and compare it with the
[borrowed match experiment](interop-packages-and-rust-interop.md#what-the-binaries-showed).
Reading a match after dropping the regex must work. Returning a match
into local text must fail. Both results should follow from the same
origin in the contract.

Apply [D294](../meetings/2026-12-27-D294-independent-rust-consumers.md)
to the `rs.operations` fixture. After installation, remove access to
Cargo, rustc, Rust compiler libraries and the crate sources. Define a
new resource in With, implement an imported Rust trait for it and pass
it to a previously uninstantiated
generic. Check the result, the associated type and destruction on every
exit. The [three Rust feasibility tests](interop-packages-and-rust-interop.md#rust-feasibility-tests)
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

Use Clang facilities supplied by the With SDK for C++ declarations,
overload resolution and template instantiation. D294's choice to
implement Rust downstream compilation independently is specific to Rust.
[Swift's C++ importer](https://www.swift.org/documentation/cxx-interop/)
is a useful precedent. Pin the target ABI, compiler configuration,
standard library, headers and definitions used by the binary. Check
ownership, invalidation and retention separately from the C++ types.

Require a template specialization chosen by the With caller after
installation. Compare overload choice and results with a C++ caller.
Exercise a move-only value, a failing constructor and cleanup after an
exception. Permit compiler-generated native helpers for construction,
calls and exception handling. No exception may unwind through a With
frame. A clean machine with the With SDK and the installed package
must compile the new caller without a separately installed C++ toolchain.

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

## Guarantees shared by all providers

### Who else can touch the storage?

A reference count can keep pixels alive while a second matrix writes
them. Before lending a With view, establish the owner's lifetime, address
stability and permitted access for the entire loan, including through
foreign aliases, callbacks, other threads and the host itself. A shared
read needs protection from incompatible writes. An exclusive mutable
borrow also needs protection from other readers. The proof must cover
the bytes accessed, including overlaps through different strides.

An interpreter lock, a reference count or the absence of other With
references alone cannot establish exclusivity. Where the required access
cannot be established, keep an opaque owner and expose only operations
that can be checked safely. Apply the rule in both directions. With
cannot lend its own buffer to a foreign call of unknown retention.

Test a second writable NumPy alias invisible to With. Keep a valid
handle and refuse an exclusive With borrow even when the first handle
is its only apparent owner. Repeat with two OpenCV matrix headers and
with JavaScript views over the same buffer. Verify the positive case
when the provider can exclude conflicting access for the entire loan.

### What did the conversion cost?

| Conversion | Rule |
| --- | --- |
| Scalar or small value | Convert automatically when precision, validity, identity and ownership are preserved. |
| Compatible borrowed buffer | Share storage when all loan guarantees hold. Keep borrowed carriers in their original storage. |
| Owned carrier | Transfer the live components under a defined conversion, with one owner for each resource. |
| Whole collection | Allow an allocation and copy under a documented conversion rule when the caller cannot observe a change in semantics. |
| Mutable copy-in and copy-out | Never insert implicitly. Aliases and partial writes can make the difference observable. |
| Device or network transfer | Require an explicit operation that authorizes the transfer. |

The package's `with contract report` should show the available conversions
and their conditions. Extend `with analyze` to show the choice at each
call site, including allocations, copies and any runtime-dependent path.
For `np.max(readings)`, distinguish a temporary array of `n` elements
from a borrowed buffer. Test both against allocation and copy counts at
the boundary. Keep work internal to NumPy out of those counts.

### When is foreign work finished?

A synchronous call stays synchronous. A promise or compatible future
offers an awaitable typed result. Map rejection to a foreign error and
validate fulfillment before delivering the value. Never block the
browser event loop to make a promise look synchronous.

Follow [With task cancellation](../spec/014_concurrency.md) for the
waiter. Cancelling a wait does not prove the underlying operation
stopped. Invoke foreign cancellation only under a contract that defines
its effects. Even a successful request may need a later acknowledgement
before storage can be released. With cancellation remains a control
transfer, separate from the foreign operation's error result.

For a retained callback, identify the owner, allowed execution context,
unregistration operation and last possible use of its captures. Check
re-entry and thread access. Reject a borrowed capture that might expire
before that use. Test cancellation while a callback is running, then
deliver a late completion. No cancelled waiter resumes, no released
storage is touched and the last owner runs cleanup exactly once.

## The tiles release test

Require this test before claiming that foreign packages compose through
With libraries. Install the package with `with get tiles`. This is the
entire caller.

```with
use tiles

fn main:
    assert(tiles.interior_peak("tile.png").unwrap() == 9)
```

Build `tiles` as a With package. It reads an 8-bit grayscale image with
OpenCV, skips a one-pixel border and passes the interior to NumPy for
the maximum. Use the following pixels.

```text
255  255  255  255  255
255    2    5    3  255
255    7    1    9  255
255  255  255  255  255
```

The interior is two rows of three pixels. With a five-byte row stride,
reading six consecutive bytes from the first interior pixel would
return 255. Require the actual stride to survive a shared view, or
report an authorized conversion that packs the rows. Check the answer
and final release on both paths. Force a Python error and verify cleanup
again. The caller never sees a matrix, an interpreter or a foreign handle.

Install transitively on a clean machine, explain why OpenCV and Python
are present and repeat offline. Adding a direct compatible NumPy
dependency must reuse the interpreter. Reject a browser build when the
graph has no compatible browser artifacts. Never send the pixels to a
server as an implicit way to run the call.

## When code runs

Extend the [installation and restore rules](interop-packages-and-rust-interop.md#installation-and-restore)
to hosted packages. The project has one lock. It retains each provider's
resolution, the selected entry points, target requirements, contracts,
runtime companions and build inputs.

| Operation | Work it authorizes |
| --- | --- |
| `with get` | Resolve, download and verify. Generate and check WCL, install the interface and explain the runtime dependencies. |
| Authorized package build | Execute the identified build steps under the user's trust policy. Check transitive recipes, Python build backends and npm lifecycle scripts too. |
| `use`, completion, checking or opening a notebook | Read installed declarations. No regeneration, network, install hooks, Python imports or JavaScript module evaluation. |
| Compile a caller | Check calls, supply demanded specializations and assemble the selected target's code and runtime files. |
| Run | Initialize the required modules under the host's normal rules and execute the program. Surface initialization failures through the documented error path. |

Keep package acquisition separate from permission to run host code.
An offline resolver cannot constrain a build script. Apply the same
distinction if preparing dependency metadata would execute package code.
For a [notebook](017-notebook.md), the kernel target determines which
packages can run. Opening the notebook in a browser gives its native
kernel no access to the page's JavaScript objects.

Honor [binary and source pins](interop-packages-and-rust-interop.md#binary-and-source-pins).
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
| R | Statistics and visualization in With notebooks with [ggplot2](https://ggplot2.tidyverse.org/reference/geom_point.html) | Import `r.ggplot2` and plot a With table. Compare the category order, plotted points and warning for a missing measurement with the same plot in R. |
| Julia | Scientific computing and simulation with [DifferentialEquations.jl](https://docs.sciml.ai/DiffEqDocs/stable/getting_started/) | Import `jl.DifferentialEquations` and pass a With closure for `y′ = −y` with `y(0) = 1`. Check `y(1)` against `1/e` within the test tolerance and verify the closure stays alive through the last callback. |
| Objective-C and Swift | Apple frameworks and Swift packages | Call a framework, retain an object and deliver a completion on the required executor. Separate platform SDK lookup from Swift Package Manager resolution. |
| Java and Kotlin | Maven libraries and Android APIs | Use one JVM library from both languages, propagate an exception and release a retained callback. Check Android separately. |
| C# and other .NET languages | NuGet and existing business libraries | Consume a generic collection and an asynchronous operation, then dispose a resource deterministically. |
| Go | Existing services' client libraries | Use a Go module with a callback and prove how the Go runtime, scheduler and pointer rules coexist with With. |
| Zig | Native libraries and compile-time specialization | Compare a published C interface with a call that needs a new compile-time argument. |
| Fortran | Scientific solvers and numerical libraries | Pass a strided array to a solver and verify mutation, storage order and the required numerical runtime. |

The `r` and `jl` spellings illustrate possible imports. No candidate
prefix is reserved yet. Bring one real package, its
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
