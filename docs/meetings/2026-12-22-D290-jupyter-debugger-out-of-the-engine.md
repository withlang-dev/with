# D290 — The debugger and time travel are not part of the Jupyter engine

Ruled by Eric, 2026-12-22.

## The question

`jupyter-gates` could not pass on macOS. One of its gates,
`__jupyter-gate-d2`, tests the debugger and time travel, and its check
JIT-010 failed there. The engine is being rebuilt on the session compiler
(`docs/proposals/017-jupyter.md`); the debugger and time travel were built
on the engine it replaces and are outside the engine's scope.

## The rulings

1. `__jupyter-gate-d2` leaves `jupyter-gates`. Its check JIT-010, which
   matched the printed DWARF or CodeView of a cell's object for the native
   locations of three loop locals, is deleted: it tested what the optimizer
   emits on one target, not what a user observes. The rest of the gate runs
   in its own lane, `jupyter-debugger-gate`, which no battery depends on.
2. The debugger and time-travel code is removed from main when the old
   engine is deleted. It is not repaired and not carried onto the session
   compiler. If it is wanted again it gets its own proposal, built on the
   finished engine.
3. The old engine is deleted once the session compiler is behind the engine
   API. The two do not live side by side.
4. Tests of the engine belong in `test/`, driving the kernel as a notebook
   does and checking what the user observes. They are not compiled into the
   compiler.

## What followed in the same change

The `jupyter-conformance` audit (Linux x86_64 only) read 166 requirement
headings out of `docs/proposals/017-jupyter.md`. That document became the
engine's architecture document in #4030 and no longer has them, so the
audit reported "proposal inventory incomplete (0 requirements including 0
gates)" and could not pass. It is removed, with
`tools/jupyter_conformance.with`, `tools/jupyter/requirements.with`,
`test/foundations/jupyter-conformance.tsv` and the battery's use of the
index. Step 2 of the document's implementation order asked for this.
