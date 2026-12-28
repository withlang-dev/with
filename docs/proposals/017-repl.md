# v0.17 interactive terminal

`with repl` keeps one compilation session alive. Each accepted entry runs once. A long session should cost the time of compiling and running the next entry without replaying earlier side effects.

## Terminal behaviour

- The session parser decides whether an entry is complete and whether it is a declaration or a statement. This replaces the replay loop in `run_repl_unit` and the heuristics in `repl_line_is_decl` and `repl_unclosed_delims`.
- Completion and highlighting see the current input, earlier bindings and the project’s modules. History persists in the user’s With data directory. Project discovery and dependency resolution follow the kernel.
- Results use the plain-text representation from `Present`, with the automatic `Display` and `Debug` fallback. Diagnostics refer to entry numbers, including the earlier move when an entry uses a moved value.
- The REPL shares `%get`, `%remove`, `%deps`, `%reset`, `%time`, `%who`, `%type` and `%help` with the kernel. `%type` inspects an expression without evaluating it.
- During debugging, `%timeline` shows recorded stops. `%back` and `%forward` browse history. The prompt shows **History** with the selected event. `%live` returns to the original stop. `%resume` runs from the selected stop on a new branch, including any file or network operations the program reaches again.

## Kernel commands

The engine dispatches `%get`, `%reset`, `%who` and `%help`. The remaining commands are specified here. The clauses below were moved here unchanged from the earlier Jupyter engine proposal, which is now the engine's [architecture and implementation document](../completed/017-jupyter-engine.md). They keep their original rule IDs.

**SEM-002 — Command grammar.** After leading whitespace, a submission beginning with `%` is one command. Names are case-sensitive. A command consumes its whole submission. Here `ws` is one or more spaces or tabs. The source operand is the remaining With source, including newlines.

```text
command = "%get" ws arguments | "%remove" ws package
        | "%deps" | "%reset" | "%who" | "%help"
        | "%time" ws source | "%type" ws expression
        | "%timeline" | "%back" [ws event] | "%forward" [ws event]
        | "%live" | "%resume"
event   = one or more decimal digits
```

Package arguments use whitespace-separated words, with single or double quotes for literal spans and a backslash to quote the next character outside single quotes. The dispatcher passes the resulting argument vector directly to the package command. `package` is one word. Trailing whitespace is ignored. Bad quoting, missing operands, surplus operands and unknown names produce a usage diagnostic before effects. `%type` parses exactly one expression. `%time` runs one ordinary submission once. A command occupies a submission of its own.

**SEM-003 — Command execution.** The kernel accepts SEM-002 commands directly in Jupyter submissions, including those sent by JupyterLab. The REPL and frontends with a command input use the same dispatcher. Ordinary With parsing and script checking retain their existing grammar.

`%get` passes the argument vector unchanged to `with get` in the RUN-004 project. It preserves pins, offline behaviour and header-versus-package handling. Changes apply to future import resolution. `%remove` checks dependencies and leaves pinned native code loaded. `%deps` lists project dependencies. With no project, a package edit reports the missing `with.toml` and suggests `with init` before any write or fetch.

`%who` shows name, static type, live/moved/uninitialized state, generation and provenance. `%type` checks its expression without evaluating it. `%time SOURCE` executes exactly once, showing compilation and execution time separately. `%reset` follows OWN-006. The command table generates `%help`.

`%timeline` lists retained events and their branches. `%back` and `%forward` select the preceding or following retained submission boundary for inspection, or the specified event in that direction. An ambiguous branch requires an event number. `%live` selects the original live stop. `%resume` is **Resume Here**. It executes forward from the selected stop on a new branch. These commands are also available to the REPL.

## Between a script and a session

`with repl tool.with` runs the script once and continues interactively with its surviving bindings. The script is one submission. A view local to that submission has ended when the prompt appears.

`%save session.with` writes successful inputs in execution order as a runnable script. Failed entries and terminal commands stay out of the source. The acceptance test compares the resulting state of a deterministic session with a fresh run of the saved file. If a session cannot be expressed as a script, the command identifies the offending entry.

## Line editing

The terminal needs history, completion, multiline editing and highlighting on macOS, Linux and Windows. A reusable library lets other With programs offer the same experience. The candidates are isocline through the corpus process and an implementation in With. The original recommendation favours isocline for its cross-platform completion and highlighting callbacks. Windows console support is a requirement for the choice.

## Acceptance

A pseudo-terminal UAT on each advertised platform enters a multiline function, observes a side effect once, triggers a move error, calls a C library after `%get`, interrupts a loop and runs another entry. It then saves a reproducible session and executes the file with `with run`. A second scenario starts from an existing script.

Measure startup and per-entry latency in fresh and long-running sessions. Establish release targets from those measurements and gate regressions against them.
