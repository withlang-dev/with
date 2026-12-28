# D296 — In a session a change invalidates code, never data: earlier code is stopped when it runs, and a rerun is not refused for it

**Laws:** 3, 4, 11, 14 (`docs/mission.md`).

**Date:** 2026-12-27. **Status:** ruled by Eric; the exception to D285
below is proposed and awaits his blessing with the words of §29.15. Amends
D286 and D291, replaces D287.

## The question

D286 rejected a cell whose move, retype or mutability change "invalidates a
live dependent". To apply it the engine had to prove which earlier code could
still run and what it touches. Later cells keep changing that answer, and
stored functions, trait objects, destructors, generators and tasks do not say
what they touch. Each fix to the proof exposed more holes in it.

## The rulings

In Eric's words:

1. "rerunning an edited cell should not be refused."
2. "redefinition reaching old values: if we reach a condition impossible to
   resolve, we should error and advise the user to rerun invalidated cells"
3. On certainty at compile time for leftover old code: "give a runtime error
   and advise the user to rerun invalidated cells"
4. "when user changes something, the cells states are disposable - they can be
   invalidated and we need to tell [the] user to rerun them."
5. "if a cell outputs data, and the user isn't unhappy with that data, he need
   not rerun the cell, ever, even if its state is invalidated. the other cells
   will just refer to the data the user is happy with."
6. "for jupyter kernel design issues - .reference/ipykernel is what you should
   read."

He then approved the plan that applies them, with one exception to ruling 1:
moving a value, or changing it in place, while a paused task or generator uses
it is an error naming the task or generator.

## What follows

- A session binding is a checked slot. It knows whether it has a value, what
  is using it, and which cell last changed it. Safety rests on the slot. The
  search through earlier code only finds the cells to name in the message.
- Replacing a value that a paused task or generator uses gives new code the
  new value at once. The earlier value is destroyed when that use ends.
- Across cells the compiler trusts a declared signature and nothing else it
  learned about the other cell's code (Law 4 as amended by D295).
- Using a session binding from another OS thread is an error for now.
- A plain script is checked whole and keeps its compile-time errors.

## What the others do

- ipykernel (`.reference/ipykernel`, `8767fb9`): a cell runs against one
  namespace (`ipykernel/ipkernel.py:98-108`, `374-512`). Its source tracks no
  stale cells; the IPython shell is a separate package and was not read. An
  error is a reply with a name, a message and a traceback
  (`ipykernel/ipkernel.py:473-481`), and queued cells are aborted unless the
  request was silent or turned that off (`ipykernel/kernelbase.py:925`). A task
  keeps running into later cells (`tests/test_kernel.py:296`).
- Python: a replaced object lives while something still uses it, and an
  exception raised in a destructor is reported and does not propagate.

## Mission fit

- Law 4. *What happens if this inference is wrong?* Before, a bad read. Now a
  message that names too few cells.
- Law 11. *Is this needed to keep a guarantee, or does it only protect the
  programmer from themselves?* The refusal kept memory safety only when the
  search was complete. The slot keeps it without the search.
- Law 14. *What can the caller observe, rely on, or still do before and after?
  For every difference, where did the program authorize it?* A replaced
  resource can close later than the replacement. The program authorized it by
  starting the task that is still using it, and §29.15 says so.
- Law 3. *Do two stages work this out, or does a stage decide something it
  doesn't own?* The checker no longer predicts the drop points MIR owns.

## What it changes

- D286: the clause "rejected before publication"; when a replaced value is
  destroyed; and the script guarantee, which now allows a compile-time refusal.
- D285, §10.10 (proposed): a stop under this ruling, in a destructor or `defer` that runs
  during unwinding, unwinds to the end of that destructor or `defer`, is
  reported, and the outer unwinding continues. Every other second panic still
  terminates the kernel.
- D287: no search for a blocking function decides a move.
- D291, ruling 7: a suspended task no longer blocks a rebinding of what it
  uses. The rest stands.

## Reopen if

A use of a session binding cannot be checked when it runs. It goes to Eric; no
special case is added for it.
