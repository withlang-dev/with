# D299 — A notebook cell is always an implicit main, and `fn main` in a cell is an error

**Laws:** 1, 9 (`docs/mission.md`).

**Date:** 2026-12-28. **Status:** ruled by Eric for notebook cells. That it
holds in the terminal too is delegated (D237): one engine runs both.

## The ruling

> I'm ruling that implicit main is required in jupyter cells. fn main is an
> error.

## The words

For §29.15, in the paragraph on interactive sessions, about a submission:

> It is always the body of an implicit main, and declaring `fn main` in one is
> an error.

## Why

- A cell's statements already are the program, so `fn main:` around them is a
  second way to write the same thing. Law 9: *is this route still the unique
  way to say something, or a habit?* In a cell it is a habit from program
  files. Law 1: *does this make the programmer state something the compiler can
  establish, or something with no consequence?* The compiler already knows
  where a cell starts and ends.
- Python's kernel does the same: IPython runs every cell as `__main__`.
- On main, a cell that holds only `fn main` runs it the moment it is defined.
  `main()` in the next cell calls that cell itself and never returns, and the
  kernel has to be killed.

## What follows

- `main` is a name like any other in a session: until a cell binds it, it is
  unknown.
- `with repl` follows the rule too. A different rule there would be the second
  way to write the same thing that Law 9 removes.
- Program files don't change. A file has `fn main` or top-level statements, as
  before (§29.15). A file with `fn main` that is opened as a notebook reports
  this error when its cell runs.
- §10.2 ends the process when an `Err` reaches main through `?`. The sentence
  that keeps a session alive there is proposed in
  [017-jupyter.md](../proposals/017-jupyter.md#changes-to-the-specification).
