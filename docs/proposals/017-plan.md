# With v0.17.0 roadmap

Nov 27, 2026 · @Eric

The goal of v0.17.0 is to make With useful throughout a working day. A developer can explore data in a notebook, try an idea in the terminal, run a cell in the editor and turn the result into a native program.

**The next shared dependency is the session engine.** It keeps With code and bindings alive between inputs. The Jupyter kernel, REPL, notebook application and fast one-liners share it. Editor work, library work and query development can proceed alongside it.

## Release tracks

| Track | What ships |
|---|---|
| Test foundations | Native and compile-time evaluation checked against each other, plus reproducible builds of a sample of user programs |
| Interactive | Persistent sessions, time-travel debugging, a Jupyter kernel, `with repl`, `with notebook` for `.with`, `.ipynb` and `.wnb`, and fast shell one-liners |
| Editors | `with lsp`, `with fmt`, in-place project archive editing and eight first-party editor integrations, with interactive `// %%` cells in VS Code and other capable editors |
| Toolchain | Cached execution of With scripts, projects and portable archives |
| Language | Product loops, enum iteration, structural types and typed JSON |
| Standard library | Math, `from` queries over collections, JSON and SQL, jq and SQLite |
| Packages | Portable With project archives (`.with.zip`) and a first-party SQL Server driver using the same query interface as SQLite |

## Progress

The language track is complete. Product loops and enum iteration landed under D279, iteration through `Values` under D280, and structural types and typed JSON under D284.

## Milestones

| Milestone | Work | Evidence |
|---|---|---|
| 1. Foundations | Establish the two test lanes first. Build the session engine with execution recording, in-memory queries, shared editor analysis and grammars. | Two independent kernels run concurrently and recover independently. Queries agree with hand-written pipelines. The language server passes protocol tests. |
| 2. Interactive use | Bring up the Jupyter kernel, headless notebook execution, REPL and one-liners. Connect editors and time-travel controls. | The kernel passes interoperability tests on all five platforms. A developer steps backward through a loop, inspects earlier values and resumes execution from an earlier stop. |
| 3. Applications and data | Deliver the notebook application, rich results, the full editor set, math, JSON queries and SQL providers. | A notebook loads data, queries it and displays a table. Equivalent queries agree across providers. Each integration passes its user scenarios. |
| 4. Release | Publish editor integrations, kernel installation, example notebooks, guides and platform results. | The examples run in CI and each advertised workflow passes on the platforms it claims. |

## Release decisions

- Measure the cost of shipping SQLite as a prebuilt bundle before deciding its inclusion.
- Complete the independent TLS review before claiming production SQL Server support.
- Verify SDK support for LLDB to settle the release target for compiled-program debugging.

## Release criteria

Each feature has a guide for a new With user and a passing end-to-end scenario on each supported platform. Failures explain what happened and how to proceed. Developers can install the kernel and find their editor integration through the channels they normally use.
