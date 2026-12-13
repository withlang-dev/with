# v0.17 interactive terminal

`with repl` keeps one compilation session alive. Each accepted entry runs once. A long session should cost the time of compiling and running the next entry without replaying earlier side effects.

## Terminal behaviour

- The session parser decides whether an entry is complete and whether it is a declaration or a statement. This replaces the replay loop in `run_repl_unit` and the heuristics in `repl_line_is_decl` and `repl_unclosed_delims`.
- Completion and highlighting see the current input, earlier bindings and the project’s modules. History persists in the user’s With data directory. Project discovery and dependency resolution follow the kernel.
- Results use the plain-text representation from `Present`, with the automatic `Display` and `Debug` fallback. Diagnostics refer to entry numbers, including the earlier move when an entry uses a moved value.
- The REPL shares `%get`, `%remove`, `%deps`, `%reset`, `%time`, `%who`, `%type` and `%help` with the kernel. `%type` inspects an expression without evaluating it.
- During debugging, `%timeline` shows recorded stops. `%back` and `%forward` browse history. The prompt shows **History** with the selected event. `%live` returns to the original stop. `%resume` runs from the selected stop on a new branch, including any file or network operations the program reaches again.

## Between a script and a session

`with repl tool.with` runs the script once and continues interactively with its surviving bindings. The script is one submission. A view local to that submission has ended when the prompt appears.

`%save session.with` writes successful inputs in execution order as a runnable script. Failed entries and terminal commands stay out of the source. The acceptance test compares the resulting state of a deterministic session with a fresh run of the saved file. If a session cannot be expressed as a script, the command identifies the offending entry.

## Line editing

The terminal needs history, completion, multiline editing and highlighting on macOS, Linux and Windows. A reusable library lets other With programs offer the same experience. The candidates are isocline through the corpus process and an implementation in With. The original recommendation favours isocline for its cross-platform completion and highlighting callbacks. Windows console support is a requirement for the choice.

## Acceptance

A pseudo-terminal UAT on each advertised platform enters a multiline function, observes a side effect once, triggers a move error, calls a C library after `%get`, interrupts a loop and runs another entry. It then saves a reproducible session and executes the file with `with run`. A second scenario starts from an existing script.

Measure startup and per-entry latency in fresh and long-running sessions. Establish release targets from those measurements and gate regressions against them.
