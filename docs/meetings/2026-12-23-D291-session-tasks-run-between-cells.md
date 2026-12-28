# D291 — A task started in a cell keeps running between cells; the session is its scope

Ruled by Eric, 2026-12-23. The last sentence of ruling 7 is amended by D296: a
suspended task no longer blocks a rebinding of what it uses. Moving that value
or changing it in place is a run-time error while the task uses it.

## The question

`docs/proposals/017-jupyter.md` §3.5 said "Fibers advance only while a cell
runs. A task left pending makes no progress between cells." That rule came
from the old engine, where fibers ran only inside a cell's call. §7 of the
same document also left open which version of a redefined function a
suspended task calls when it resumes.

## What the others do

- ipykernel (`.reference/ipykernel`, `8767fb9`): tasks run on the event loop
  between cells, and what a task prints goes to the cell that started it
  (`tests/test_kernel.py`, `test_print_to_correct_cell_from_asyncio`).
  A call inside a resumed coroutine looks its target up by name when the
  call runs, so it reaches the newest definition.
- Julia: tasks run between REPL inputs.
- evcxr: no session-level async runtime; the user builds one in a cell and
  blocks on it.

## What the spec says

§14.2: calling an `async fn` spawns a fiber that runs. §14.7 says when a
task may be detached or stored. Nothing in §14 ties a task's progress to a
cell.

## The rulings

1. A task started in a cell keeps running after the cell ends. While the
   kernel waits for the next request it drives the scheduler on the
   kernel's own thread.
2. Which tasks may outlive a cell is decided by §14.7 as written: a task
   kept in a top-level binding lives in the frame, and a statement-position
   task detaches when it passes the must-observe and detach-safety checks.
   A task that borrows a cell's local cannot outlive the cell.
3. The session is the tasks' scope. Reset, restart and shutdown cancel every
   live task and join it before the frame is released.
4. What a background task prints goes to the cell that started it.
5. A panic in a background task is contained under the same unwind root a
   cell gets and is reported as an error on the cell that started it. D285's
   rules for a double panic and for poisoning are unchanged.
6. An interrupt that arrives while no cell is running cancels the task that
   is running at that moment, through the existing checkpoints.
7. A task that resumes after a function was redefined calls the new version.
   A frame already inside the old version finishes it (D286). A suspended
   task blocks a rebinding of what it uses, as a using function does.

## Mission fit

- Law 14. *What can the caller observe, rely on, or still do before and
  after? For every difference, where did the program authorize it?* Under
  the old rule the user observes a started task that stalls until an
  unrelated cell runs. The program said "start this" and authorized no
  pause.
- Law 7. *Did I make the success condition true by doing the work, or by
  redefining it?* Async in a cell with tasks frozen between cells redefines
  "works". Driving the scheduler is the work.
- Law 4. *What happens if this inference is wrong?* Nothing is inferred:
  which tasks outlive a cell comes from §14.7's proof, and a task that fails
  it is a compile error.
- Law 11. *Is this needed to keep a guarantee, or does it only protect the
  programmer from themselves?* Freezing tasks keeps no guarantee; driving
  them on one thread between requests is already free of races.
- Law 9. *Is this route still the unique way to say something, or a habit?*
  The freeze was a habit of the old engine.

The session is the program kept alive and a cell is a module added to it.
The time between cells is that program waiting for input, and a compiled
With program that awaits input lets its other tasks run.

## Performance

A kernel with no pending task blocks in its poll as before. Work a task
does between cells is no longer paid inside the next cell. Tasks run on the
kernel thread and only between requests, so they never run during a cell's
compilation, a commit, or an inspection of the frame.

## Not examined

What `fiber_worker_count` above 1 does inside a session. A session runs one
worker until that is examined.
