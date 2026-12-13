# v0.17 executable cache

**`with run` performs the same build operation as `with build`, then executes the resulting program.** Both commands share one compilation pipeline, one artifact store and one set of freshness and invalidation rules. For the same executable target, inputs and build settings, either command can reuse the other’s work. The build operation decides which steps are necessary. The launcher starts the program once after a successful build and never starts it after a failed build.

Running a With program twice with unchanged build inputs compiles it once and executes it twice. The second invocation reads today's arguments, input and data. A program that appends a line to a file appends another line.

## User experience

```text
with run hello.with.zip
with hello.with.zip
with run hello.with
with hello.with
with run sales
```

Each pair of long and short forms selects the same entry, build settings and executable. The last command selects the project in the `sales/` directory. Inside a project, `with run` selects its executable and `with run :target` selects a named executable. The CLI resolves bare subcommands as usual.

The first invocation builds a missing executable. On a verified hit the launcher starts the executable directly or restores it and its required companion files to the locations the project expects. A hit performs zero compiler and linker invocations for the fresh executable. The program starts with fresh state on every launch. Ordinary stdout, stderr, arguments, working directory, signals and exit status follow the same contract on both paths.

For example, a sales report reads `assets/quarter.csv` at runtime. Replacing the CSV in an archive changes the next report immediately and reuses the executable. If the report instead embeds the CSV at compile time, changing the CSV rebuilds it. A README edit follows exactly the same rule.

## Build on existing work

The project runner already selects a target from `build.with`, checks freshness and can restore artifacts from the per-user build store. Today the source-file runner builds a binary in a temporary directory and removes it after execution. A one-liner similarly discards its executable.

Use the build store’s content fingerprints, effect records, root mapping, publication and verification for all three paths. The driver resolves the request. The build graph or compiler reports the inputs it actually consumed. The launcher restores the verified result and runs it. A stored executable belongs to the inputs and the producing tools (D50). A checkout, Git commit, ZIP filename and editor tab have no part in that identity.

| Invocation | Unit of reuse |
|---|---|
| Source file or project with an ordinary source entry | The entry compilation, link and required runtime companions |
| Project with a build recipe | Each eligible node of the selected graph, including generated inputs and the final executable |
| Portable project | The same units as its extracted project, with project-relative names |
| One-liner | The expanded With program and its compile options. The session engine can reuse compiled code under its own artifact kind. Each invocation gets a fresh frame and new runtime input. |

A build that must run an action on every invocation still runs that action. Its dependents use the content of its outputs. A byte-identical generated file permits reuse downstream. Existing package and standard-library bundle identities remain authoritative. Looking up an executable never starts a corpus migration or rebuild.

## Finding a hit before compilation

1. Resolve the entry or target and effective build settings. Validate an archive and resolve its project boundary and locked dependencies before looking up runnable code. A dependency error is reported even when an older executable exists.
2. Use the entry’s logical path and content, target and configuration to find candidate input records. An archive digest can accelerate this lookup. Equivalent archive layouts and directory projects can find the same records after a rename, repack or move.
3. Revalidate each candidate against the current inputs using the existing dependency and effect checks. Recheck discovery results as well as opened files. For example, adding a nearer module can change which file an import denotes even when the old module is unchanged.
4. A complete matching record identifies an artifact. Verify its content and companions before launch. On a miss, build from the current snapshot, collect the complete record, and publish only after confirming the inputs remained stable. A concurrent edit causes a fresh check or a diagnostic naming the changed input.
5. Launch once. A program failure returns its status. A later invocation can still use the successfully built executable.

A record includes every fact that affects the artifact. The key uses a versioned, unambiguous encoding with typed, length-delimited fields, stable ordering for sets and preserved order for ordered arguments.

| Input | Identity |
|---|---|
| Program | Entry or target, logical source paths, contents of transitive imports, generated files, included headers, embedded data and module resolution results |
| Project | Effective manifest settings, selected dependency pins and verified artifacts, relevant recipe and action inputs, ordered libraries and link options |
| Producer | Producing compiler, generator and linker identities, runtime, SDK, standard-library interfaces and linked objects actually used |
| Target | OS, architecture, ABI, applicable CPU features and target settings |
| Options | Optimization, debug information, allocator, prelude, runtime selection, release mode and other effective code generation settings |
| Observed build inputs | Recorded environment reads, file existence probes, directory listings, compile-time reads and other tracked effects |

Physical paths are remapped to stable logical paths where the compiler can preserve source semantics. A path observed by user code at build time is itself an input. A build that embeds an unremappable scratch path, observes untracked state or requires a fresh effect follows the ordinary build path for that step. Reuse requires evidence that it is sound.

Runtime arguments, stdin, runtime environment and runtime-only assets go to the current invocation. If a build step reads one of these values, its observation enters that step’s record. One-liner options that change the generated program enter its identity. File operands consumed as data remain runtime inputs.

## Storage and failure behaviour

The existing per-user build store owns the entries and their retention. `WITH_BUILD_CACHE_DIR` selects the store and `WITH_BUILD_CACHE_DIR=none` disables shared reuse and publication. Ordinary project-local freshness checks still apply. The store keeps compiler artifacts separate from the project, archive and runtime working files.

Only the local build machinery publishes executable entries. A project cannot supply a cache record or claim a hit by including a binary in its archive. Use private staging, verify expected paths, lengths and digests, and atomically publish a complete entry. Concurrent callers coordinate per key, recheck after waiting and launch independently. In-use entries remain available through launch and while required by the running program. Each run has its own writable files.

A corrupt or incomplete entry is diagnosed, discarded and rebuilt from verified inputs. A failed build never launches an earlier binary. A failed cache write reports the problem and can still run the successfully built private binary. Store cleanup uses the existing retention policy. A lookup only examines plausible candidates for the requested program.

A warm invocation reproduces applicable compiler warnings with locations mapped to the current document. Cache diagnostics use the existing build trace facility and stay separate from program output. A trace identifies the selected entry, hit, changed input or reason for rebuilding, without printing private input values.

## Delivery and verification

Start by measuring the existing standalone runner and project runner on the same tiny program. Add reusable source-entry builds to the existing store, then make directory, archive and editor launches use that path. Exercise a project with its own graph before migrating the examples. Apply the same input tracking to one-liners as the session engine adopts them.

Measure cold and warm launch latency separately, including archive validation and working directory preparation. Count compilation, linking, action execution and program launches independently. A warm speedup alone cannot demonstrate a cache hit. Run the following cases on macOS, Linux and Windows.

1. Run a tiny script twice, then repeat with an archive. Alternate long and short forms. Expect one build per distinct program, two launches and two observable writes. Change arguments, stdin and exit code on the second invocation.
2. Rename and recompress an archive, edit its README and replace a runtime asset. Verify reuse and new runtime data. Repeat with an embedded asset and expect recompilation.
3. Change a transitive source while preserving its size and modification time. Add a nearer import, change a generated header, a pin, a linked object, an observed environment variable and a compiler option independently. Check each invalidation against a fresh build.
4. Exercise a custom recipe, an always-run step with stable output, an untracked compile-time input and a library with no runnable target. Check diagnostics, action counts and compiler counts.
5. Remove a required dependency, corrupt an entry, interrupt publication and introduce a compile error after a successful run. Verify that stale code never executes. Race two first launches and run cleanup during execution.
6. Run the same one-liner over two files. Confirm reuse with fresh counters and distinct input. Change the expansion and verify a miss. Compare warm and cold warnings, traces, debugger source paths and exit status.
7. Reopen an edited archive in an editor. Verify that the saved project, a dirty snapshot and a later external replacement each run the intended revision, including on a cache hit.
8. **Build and run share the same result.** Start with an empty store and clean outputs. Run `with build` followed by `with run` for the same executable and settings. The build compiles and links without launching the program. The run performs zero additional compiler or linker invocations and launches the program exactly once. Repeat from a clean start in reverse order. The final build reuses the executable, materializes the requested output and leaves the launch count at one. Cover a standalone source file, a project with a build recipe and a portable archive. Change a transitive input between commands and verify that both orders rebuild the affected work.
