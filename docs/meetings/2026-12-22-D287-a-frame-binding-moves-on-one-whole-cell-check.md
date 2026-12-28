# D287 — A frame binding is moved on one check of the whole cell

- **Date:** 2026-12-22
- **Status:** Delegated under D237 (mission-settled). Eric asked what the
  mission says and said "make it so" to the answer the same day. He vetoes
  by revert.
- **Replaced by D296** (2026-12-27): no search for a blocking function
  decides a move.
- **Follows from:** D286 (a session's top-level bindings are frame locals
  with ordinary move rules; a move that invalidates a live dependent is
  rejected before publication). No normative words change: this is how
  §29.15's rule is applied.

## Decision

A cell's statements may move a binding an earlier cell made. Whether a
function that uses the binding blocks the move is decided once, for the cell
as a whole: after the cell's declarations take effect, does any function
that can still be called use the binding? If none does, the move is legal.

So a cell may declare a function again, without the use, and move the
binding that function used, in the same cell. Two cells are not required.

A function "can still be called" until a later declaration of its name
supersedes it. A cell's own statements are entered once and never block.

## Why

- **Law 1.** The cell already spells both the new declaration and the
  move. Requiring them in separate cells asks the programmer for something
  with no consequence.
- **Law 11.** A two-cell requirement keeps no guarantee the single check
  does not already keep.
- **Law 5.** The check itself is the guarantee: no function is left able
  to read a value that has been moved.
- **Law 14.** The cell's own text authorizes both effects.

## Not yet covered

The check sees a function's own uses of a binding. A stored function value
and a suspended task that reach the binding are not tracked yet, and neither
is a function that calls the one that uses it and was compiled against the
old body. Until they are, those must be treated as blockers when the
tracking lands, not as permitted.

## Implementation

`Sema.session_settle_moves` and `Sema.session_capture_blocker`;
`test/internals_compiler/cases/session_frame_moves.with` (run by
`test/internals_compiler/session_suite_c_test.with`).
