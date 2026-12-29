# With v0.17.0 — Luxury Lifestyle

Nov 27, 2026 · @Eric

The first program a visitor sees on withlang.org is theirs to change. With compiles and runs their edits in the browser before they install anything. They can take the same source to the terminal, explore it in a notebook, run a cell in the editor and turn it into a native program.

## Progress

The language track is complete. Product loops and enum iteration landed under D279, iteration through `Values` under D280, and structural types and typed JSON under D284.

Test foundations are complete (#3941): object-pair determinism and ratcheted compile-time vs. native evaluator agreement are in place.

**The session engine was taken out of the compiler on 2026-12-28 ([D300](../meetings/2026-12-28-D300-the-session-engine-leaves-the-compiler.md)).** It kept code and bindings alive between inputs and served the Jupyter kernel, `with repl`, `with notebook` and one-liners. When that work starts again, the kernel comes first, before any user interface ([017-jupyter.md](017-jupyter.md)). The debugger, time-travel debugging and kernel operations follow it as separate initiatives. What was built is recorded in [017-jupyter-engine.md](../completed/017-jupyter-engine.md). One-liners are built as ordinary programs, and the finished program is kept for the next run.

## Implementation order

Use this priority order when choosing the next piece of work. Independent work can proceed in parallel.

| Priority | Initiative | What ships |
|---|---|---|
| 1 | Test foundations (**Complete**, #3941) | Compare compile-time and native results. Verify reproducible builds of a sample of user programs. |
| 2 | Jupyter kernel | Answer what ipykernel answers, checked by ipykernel's own tests with With code in the cells ([017-jupyter.md](017-jupyter.md)). |
| 2a | Debugger | Breakpoints, stepping and variables in a running session ([017-debugger.md](017-debugger.md)). |
| 2b | Time-travel debugging | Step backward, inspect earlier values and resume from an earlier stop ([017-time-travel.md](017-time-travel.md)). |
| 2c | Kernel operations | Resource ceilings, metrics, endurance and several kernels under one manager ([017-kernel-operations.md](017-kernel-operations.md)). |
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

### Interactive homepage

Can start immediately and ship independently of the persistent session engine.

| Order | Initiative | What ships |
|---|---|---|
| 1 | Browser compiler | Compile and run edited With source locally in a browser. Keep working offline after the release assets load. |
| 2 | First impressions | Open with editable FizzBuzz, syntax highlighting, compiler diagnostics and a way to take the edited source home. |
| 3 | Showcase | Offer ten interactive examples, including the three interchangeable block forms. Give each a change to try and a result the visitor can verify. |

### Coordination

- Editor analysis, grammars, in-memory queries and math can start alongside the session engine. One-liners and queries share the same `--expand` facility.
- Once the query interface settles, jq can proceed alongside the SQL providers. SQLite supplies the reference results for SQL Server.
- When the JIT is ready, consider adding it to the compile-time and native comparison. Reuse verification results for unchanged inputs where possible. Each determinism check still needs two independent compilations.

## Milestones

| Milestone | Evidence |
|---|---|
| Browser compilation | After disconnecting the network, a visitor enters a new program, runs it, introduces an error, follows the diagnostic and runs the corrected version. |
| First fifteen minutes | A newcomer independently changes a working example, solves a small task, discovers three conveniences and downloads a working program. |
| Foundations | Both test lanes pass. Two independent kernels run concurrently and recover independently. A developer steps backward through a loop, inspects earlier values and resumes from an earlier stop. |
| Interactive use | The kernel passes interoperability tests on all five platforms. A developer builds and runs an unchanged archive with one compilation, uses the REPL and one-liners, and runs a notebook headlessly and in the browser. |
| Editors and data | The language server passes protocol tests. Each integration passes its user scenarios. In-memory queries agree with hand-written pipelines. Equivalent queries agree across providers. A notebook loads data, queries it and displays a table. |
| Release | Editor integrations, kernel installation, example notebooks, guides and platform results are published. The examples run in CI and each advertised workflow passes on the platforms it claims. |

## Release decisions

- Select the browser backend on evidence from the same programs, including download size, compilation time, memory use and agreement with the release compiler.
- Measure the cost of shipping SQLite as a prebuilt bundle before deciding its inclusion.
- Complete the independent TLS review before claiming production SQL Server support.
- Verify SDK support for LLDB to settle the release target for compiled-program debugging.

## Release criteria

Each feature has a guide for a new With user and a passing end-to-end scenario on each supported platform. Failures explain what happened and how to proceed. Developers can install the kernel and find their editor integration through the channels they normally use.

The published homepage passes its exercises in Chromium, Firefox and WebKit. An edited download produces the same explicit output locally. A first-time use trial records where newcomers succeed independently and where they need help.

## Next release

v0.18 expands the browser experience with interactive graphics, SQLite, compiler explanations, debugging, shareable projects and direct handoff to With Notebook.
