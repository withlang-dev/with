# With v0.17.0 roadmap

Nov 27, 2026 · @Eric

The goal of v0.17.0 is to make With useful throughout a working day. A developer can explore data in a notebook, try an idea in the terminal, run a cell in the editor and turn the result into a native program.

## Progress

The language track is complete. Product loops and enum iteration landed under D279, iteration through `Values` under D280, and structural types and typed JSON under D284.

**Start with the test foundations. Then build the session engine and time-travel debugger together.** The tests establish a baseline for compiler correctness before we introduce persistent state. The engine keeps code and bindings alive between inputs and serves the Jupyter kernel, REPL, notebook application and fast one-liners.

## Implementation order

Use this priority order when choosing the next piece of work. Independent work can proceed in parallel.

| Priority | Initiative | What ships |
|---|---|---|
| 1 | Test foundations | Compare compile-time and native results. Verify reproducible builds of a sample of user programs. |
| 2 | Jupyter engine and time-travel debugging | Build recording into the session engine from the first JIT compilation. Support stepping backward, inspecting earlier values and resuming from an earlier stop. |
| 3 | Executable cache | Share one build operation and one set of freshness rules between `with build` and `with run`. |
| 4 | Portable project archives | Distribute, build, run and test complete projects as `.with.zip` files. |
| 5 | REPL | Run `with repl` on the persistent session engine. |
| 6 | Concise one-liners | Run short With programs from the shell with fast startup and show the expanded program with `--expand`. |
| 7 | Notebook | Run `.with`, `.ipynb` and `.wnb` notebooks headlessly or in the browser with `with notebook`. |
| 8 | Formatter | Verify `with fmt` and integrate range formatting and format-on-save. |
| 9 | Editor support | Ship `with lsp` and eight first-party integrations, with in-place archive editing and interactive `// %%` cells in VS Code and other capable editors. |
| 10 | `from` query expressions | Start with in-memory collections and establish the shared query provider interface. |
| 11 | SQLite | Implement the first SQL provider. |
| 12 | SQL Server | Ship a first-party driver package and verify shared queries against SQLite. |
| 13 | jq | Query JSON through `from` while preserving With's JSON number semantics. |
| 14 | Standard-library math | Expand `std.math`. |

### Coordination

- Editor analysis, grammars, in-memory queries and math can start alongside the session engine. One-liners and queries share the same `--expand` facility.
- Once the query interface settles, jq can proceed alongside the SQL providers. SQLite supplies the reference results for SQL Server.
- When the JIT is ready, consider adding it to the compile-time and native comparison. Reuse verification results for unchanged inputs where possible. Each determinism check still needs two independent compilations.

## Milestones

| Milestone | Evidence |
|---|---|
| Foundations | Both test lanes pass. Two independent kernels run concurrently and recover independently. A developer steps backward through a loop, inspects earlier values and resumes from an earlier stop. |
| Interactive use | The kernel passes interoperability tests on all five platforms. A developer builds and runs an unchanged archive with one compilation, uses the REPL and one-liners, and runs a notebook headlessly and in the browser. |
| Editors and data | The language server passes protocol tests. Each integration passes its user scenarios. In-memory queries agree with hand-written pipelines. Equivalent queries agree across providers. A notebook loads data, queries it and displays a table. |
| Release | Editor integrations, kernel installation, example notebooks, guides and platform results are published. The examples run in CI and each advertised workflow passes on the platforms it claims. |

## Release decisions

- Measure the cost of shipping SQLite as a prebuilt bundle before deciding its inclusion.
- Complete the independent TLS review before claiming production SQL Server support.
- Verify SDK support for LLDB to settle the release target for compiled-program debugging.

## Release criteria

Each feature has a guide for a new With user and a passing end-to-end scenario on each supported platform. Failures explain what happened and how to proceed. Developers can install the kernel and find their editor integration through the channels they normally use.
