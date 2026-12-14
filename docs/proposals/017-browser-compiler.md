# v0.17 — The browser compiler

**Edit FizzBuzz on withlang.org, disconnect the network and run the edit.** Then replace the whole program with one the compiler has never seen. The visitor's browser checks the source, generates executable WebAssembly and runs it. Download saves the exact source on screen.

The homepage ships as static files. The browser hosts two different Wasm programs. One is the With compiler. The other is the visitor's freshly compiled program. Each Run starts the visitor's program with fresh state. This path can ship independently of persistent sessions.

## What works today

The release compiler can build a With program for `wasm32`. Its generated host accepts module bytes, arguments, input, files and output callbacks. It supplies WASI preview 1 over an in-memory filesystem in a browser. The bootstrap compiler (`with1.wasm`, D270) checks With source and emits C. The native compiler uses LLVM and a WebAssembly linker. The browser needs a path from the checked program to final Wasm bytes that runs entirely on the device.

### Feasibility observations, 12 December 2026

The probe used With v0.16.1 on Apple silicon, the checked-in bootstrap module, the generated browser host and headless Chromium. It loaded local files. These are individual observations with an in-memory input, before worker and network measurements.

| Experiment | Observed result |
|---|---|
| Load the bootstrap compiler | 13,973,531 bytes on disk, about 3.7 MB compressed with gzip. This measures the bootstrap module alone. |
| Check a FizzBuzz edit changing the second divisor to 7 | Chromium returned success. A sample invocation took 450 ms including Wasm instantiation. |
| Replace that divisor with an undefined name | Chromium returned failure and located `missing` at line 2, column 23. |
| Ask the bootstrap compiler to build the edited file directly for `wasm32` | The driver required `--emit-c`. The module has a C backend. |
| Ask it to emit C for the same source | Chromium and Node both reported that the initializer of `PCRE2_ERROR_HEAP_FAILED` had no place in Sema's initialization order. A small program without the prelude emitted C under Node. |
| Run WebAssembly built separately by the installed compiler | Chromium produced all 100 lines of the edited result, byte-identical to the same module under Node. Line 15 was `Fizz` and line 21 was `FizzBuzz`. |

The initial check needed interfaces for the prelude's imported modules. The probe supplied the Wasm runtime interface and existing `mlib`, `pcre2` and `stc` interfaces together through `--rt-interface` (310,224 bytes). This is a probe of interface loading. A release registers each interface with its own bundle identity and validates it against the matching target objects. The C emission failure needs an independent reproduction with that registration before assigning its cause.

The outstanding proof is to generate the executable that produced those 100 lines inside the browser. The verification below keeps the producer and the execution results distinguishable.

## 1. Prove the compiler path

Use a separate browser build entry in the compiler repository. Keep the bootstrap recovery entry and its reproducibility contract intact. Expose the ordinary parser, resolver, Sema, ownership checks and MIR for the browser target. Reuse the existing Wasm host. The compiler returns diagnostics and a binary output buffer. A file-based backend needs a way to take the output bytes from its private filesystem before releasing that filesystem.

Start with a minimal single-file program, then FizzBuzz with the full prelude. Exercise a string, an early return with cleanup, and a library call that needs a linked target object. Run the same cases through each viable route.

| Route | First question to settle | Evidence required |
|---|---|---|
| Existing LLVM backend hosted in Wasm | Can a build containing just the required target, compiler passes and linker emit and link the object within the browser's memory and download budgets? | Invoke code generation and the linker in process. Measure the complete distribution and the first and second builds. |
| C emission followed by Wasm-hosted C compilation | Can the ordinary prelude emit correct C with target interfaces, and can the shipped headers, C frontend and linker produce the same result? | Reproduce and resolve the initializer failure. Include all C toolchain inputs in the measurements. |
| Direct MIR to WebAssembly | Can a small emitter consume the established layouts, call ABI and cleanup edges and link the existing Wasm runtime? | Demonstrate branches, a function call, a drop and a real runtime import. Count the additional backend code and tests required for language coverage. |

Investigate reuse of the production backend first. Its path already covers the language. Record the first concrete blocker for any route that cannot complete the experiment. A direct emitter is worth adopting if the measurements justify maintaining another code generator. Each route consumes the same checked meanings and lifetime decisions. An unavailable operation produces a diagnostic.

**Selection gate.** Compare correctness, target coverage, compressed bytes, peak memory, first compilation, repeat compilation and maintenance cost. Separate the compiler, backend, linker, runtime and library contributions. Record device, OS, browser, toolchain revision, cache state and input. Report the median and slowest of ten measured runs for each repeated experiment. The measurements decide the backend.

Use an initial goal of 10 MB transferred for the FizzBuzz toolchain, two seconds from ready assets to first result, 200 ms from a subsequent edit to its result and 150 ms for a warm diagnostic. Report time from page load to first result separately. These are proposed performance goals. The first benchmark establishes realistic budgets for desktop and phone.

## 2. Package one release

The compiler release produces a versioned browser distribution. Its manifest names the compiler revision, host interface version, target, ABI, files, byte lengths, digests and entry points. The distribution includes the compiler, code generation and linking components, generated browser host, runtime, prelude, library interfaces and required target objects.

The packager consumes the verified prebuilt Wasm bundles for the selected examples. A missing or incompatible bundle fails packaging with its name, pin, target and expected identity. The remedy is to supply the matching published artifact. Packaging leaves corpus source and pins untouched.

Keep the initial download small by loading additional library assets when an example needs them. The page reports **Ready offline** only when every required asset for that example has been verified and loaded. An offline edit requiring an uncached library names the missing asset and preserves the edit. An online visitor can explicitly load additional published libraries. Source, diagnostics, program input and output stay on the visitor's device.

## 3. Compile and run an edit

| Operation | Contract |
|---|---|
| Initialize | Load one verified release. Reuse compiled Wasm modules and immutable library inputs across edits. |
| Check | Analyze the current UTF-8 source for `wasm32`. Return diagnostics with severity, message, source ranges and related locations. |
| Compile | Capture a revision and its inputs. Produce a complete executable module or a failure identifying the phase and diagnostics. |
| Run | Instantiate the successful build in a fresh execution worker. Supply declared input and files. Capture stdout, stderr and termination independently. |
| Stop | Terminate the active worker even during compilation or an infinite loop. Keep the source, mark partial output and allow another run immediately. |

The page owns a monotonically increasing request ID and document revision. Each response carries both. Editing marks the preceding result stale. Starting a run supersedes an earlier request. Only a successful build for the requested revision can start execution. The UI converts byte ranges to editor positions at the boundary, including after non-ASCII text.

The compiler worker and execution worker have separate memory, filesystem and lifetime. Each compiler invocation has private scratch files. The compiler can read the pinned release inputs. The program receives only declared example files and a new writable memory filesystem. Project discovery ends at that root. The host validates imports before instantiation and supplies a fixed set of capabilities. Compilation, including compile-time evaluation, has the same restrictions on host access as the program.

The release declares numeric limits for input size, linear memory, file storage, elapsed time and captured output for each phase. The page enforces timeouts outside the workers. The loader checks memory limits before instantiation. Exceeding a limit reports the phase, limit and observed condition. Output is rendered as text. The page requires a visitor action to run code. Worker failure, program panic, diagnostic, cancellation and normal exit remain distinguishable.

## 4. Integrate with withlang.org

The compiler repository owns the distribution, example sources and expected results. The website repository owns the editor, responsive layout and Pages deployment.

1. Develop against the matching distribution served by a local static HTTP server. Keep the landing page readable while assets load. Start with a single editable FizzBuzz program in the hero and move the existing spiral recording to the graphics walkthrough.
2. Adapt the current example tabs to reuse one editor and output view. Add syntax highlighting, Run, Stop, Reset, Download source and clickable diagnostics. Preserve drafts while switching examples. Use stable URLs for published examples.
3. Pin the compiler release and distribution digest in the site repository. The Pages workflow stages the site and verified distribution together, retaining the custom domain, assets and installer routes. Publish under versioned asset paths. A failed fetch, digest mismatch or failed smoke test stops deployment.
4. Test the staged artifact over HTTP, then smoke-test the deployed URLs. Verify that the actual host serves the Wasm and example bytes for the pinned release. Keep the previous verified site artifact available for rollback.

## 5. Release evidence

1. Load with an empty browser cache. Wait for readiness, disconnect the network and choose a fresh input. Edit the divisor and verify the new result. Replace the entire source with a new program and verify its output. Retain the source digest and the emitted module digest with each test result.
2. Introduce a type error, verify the highlighted range and recover. Repeat with a Unicode prefix and a deliberately stale reply. A failed compilation runs zero guest instructions.
3. Exercise Stop during a build, an infinite loop, a trap, excessive output, a missing asset and an exhausted memory limit. Verify a subsequent successful run and clean files. Test the browser's host boundary during compile-time and runtime execution.
4. Run all ten examples and their edits in Chromium, Firefox and WebKit. Compare contractual output, diagnostics and exit status against the release compiler targeting `wasm32`. Run the downloaded sources natively and compare target-independent results. Record both cold and warm costs.
5. Publish only after the production page passes the independent offline edit. Preserve the interaction on a phone and with a keyboard. Measure first-time use separately from automated browser checks.

## v0.18

Extend the browser host to graphics and SQLite. Add semantic explanations, interactive debugging, shareable edited projects and direct handoff to With Notebook. These features build on the compiler, revision handling and distribution established in v0.17.
