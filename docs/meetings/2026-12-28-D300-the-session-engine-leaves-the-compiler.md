# D300 — The session engine, the Jupyter kernel, `with repl` and `with notebook` leave the compiler, and one-liners are ordinary programs

**Date:** 2026-12-28. **Status:** ruled by Eric.

## The ruling

> delete kernel (we have failed)
>
> delete `with repl` (I never authorized its creation - it is planned in
> docs/proposals/017-repl.md NOT docs/proposals/017-jupyter.md)
>
> delete `with notebook` (I never authorized its creation - it is planned in
> docs/proposals/017-notebook.md NOT docs/proposals/017-jupyter.md)
>
> delete std.notebook

> remove `with test --orc-agreement` anything ORC related is jupyter

> -e, -n, -p are for one-liners

> it was always my intent to build the kernel engine first before implemeting
> any UI

## What leaves

- The commands `with kernel`, `with repl` (also the older one from June),
  `with notebook` and `with test --orc-agreement`, and the lane
  `orc-agreement-full`.
- `std.notebook` and the internal module `std.internal.zmtp`.
- The engine under them: the ORC session, cells, stack unwinding through With
  frames, the admission of bundles into a session, and the parts of the
  compiler and the runtime that only a session reached.
- Their tests, acceptance scenarios, fixtures and examples.

A change made for the engine that also serves an ordinary program stays. So do
the library additions the ruling does not name: non-blocking sockets and the
poller in `std.net`, the byte interface of `std.crypto.hmac`, and child
programs in `std.process`.

## One-liners

`with -e`, `-n` and `-p` ran inside the engine since 2026-12-18. They are
built as ordinary native programs again (§18.5b). The finished program is kept
in the user's cache, and the same one-liner run again starts it. It is kept
only when nothing but its own text, the compiler, the options, the project's
`with.toml` and the SDK the environment names shaped it. One that imports a
module outside the standard library, reads a file while it is compiled, links
a library or gives any message is built every time, so a second run never
shows old code and never loses a message (Law 14). Files and `--` arguments
reach it as its own arguments, as with `with run`.

## What follows

- The specification's words on interactive sessions stand: §10.10, §29.15, the
  session paragraphs of §9.1, §9.1c and §9.3a, and §18.5c (D285, D286, D291,
  D296, D299). Nothing implements them now, and their status notes say so.
- The proposals stand. When this work starts again, the kernel comes first
  ([017-jupyter.md](../proposals/017-jupyter.md)). The terminal
  ([017-repl.md](../proposals/017-repl.md)) and the notebook application
  ([017-notebook.md](../proposals/017-notebook.md)) come after it, each on its
  own word from Eric.
- The record of what was built is
  [017-jupyter-engine.md](../completed/017-jupyter-engine.md), and git keeps the
  code: the last commit of main that holds it is `2a5268666`.
- A bundle built while the engine existed may carry `session-proof` rows in its
  manifest. Nothing reads them, and they do not make it stale (D282).
