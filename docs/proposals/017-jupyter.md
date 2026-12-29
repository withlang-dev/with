# With's Jupyter kernel

**Status.** Rewritten 2026-12-28 and held against [the mission](../mission.md) the same day ([Mission fit](#mission-fit)). The kernel and its engine were taken out of the compiler that day ([D300](../meetings/2026-12-28-D300-the-session-engine-leaves-the-compiler.md)), so no row below is built, and "main" below means main as it was before that. The [specification changes](#changes-to-the-specification) still need Eric's approval. This replaces the engine plan. That text is kept as the record of what was built, in [017-jupyter-engine.md](../completed/017-jupyter-engine.md). Tests and decisions that cite a section of this file (§3.2, §6A.6 and so on) mean that record.

**Platform.** macOS on Apple silicon until every row below works. Linux and Windows come after.

## What it is

The kernel is the program that runs a notebook's cells. It has no screen and no keys. Jupyter sends it requests, such as "run this cell", "complete this" and "interrupt", and it sends messages back.

ipykernel is the kernel Python users have (`.reference/ipykernel`). With's kernel answers the same requests with the same messages, so what works by habit in a Python notebook works in a With one. The code in the cells is With. Where this document is silent, do what ipykernel does.

## What has to pass

ipykernel's own tests, with With code in the cells.

Three of its test files talk to a running kernel the way Jupyter does: `tests/test_kernel.py`, `tests/test_message_spec.py` and `tests/test_async.py`. They hold 57 tests. 42 apply to With, and the other 15 are [left out](#left-out), by name. Where a test expects a Python name, such as `ZeroDivisionError`, With's own name counts. Where it starts a Python process, the cell starts a program.

On 2026-12-28 main passes 31 of the 42: 11 of 18, 18 of 22 and 2 of 2.

So the messages are mostly right. What is missing is mostly what Python does for ipykernel: `repr` of any value, names looked up when the code runs, and tracebacks. ipykernel has few tests for those, because Python doesn't get them wrong.

These 34 rows fail on main. **The work is done when this table is empty.** The 11 tests that fail are named in it.

| | ipykernel | In With | Must answer | Main today |
|---|---|---|---|---|
| 1 | every cell runs as `__main__` | `fn main: print("hi")` | an error: write the statements in the cell | runs it, and `main()` in the next cell never returns |
| 2 | the value's `repr`, `displayhook.py:88` | `"Ada"` | `"Ada"` | `Ada` |
| 3 | same | `[3, 1, 2]`, and `display([3, 1, 2])` | `[3, 1, 2]` both times | both refused |
| 4 | same | `["pear": 3, "fig": 7]` | `{"fig": 7, "pear": 3}` | refused |
| 5 | same | `(1, "two")` | `(1, "two")` | refused |
| 6 | IPython stops at 1,000 items, `pretty.py:118` | `[k for k in 0..5000]`, then `print` of it | the first 1,000, then `...`; `print` gives all 5,000 | both refused |
| 7 | as row 2 | `half`, a function | `fn(i32) -> i32` | refused |
| 8 | same | `command("/bin/echo")`, a library type with private fields | `Command { .. }` | refused |
| 9 | none; §29.15 rules it | a value whose own `to_str` adds 1 to `shown` | its type and the reason, and `shown` is still 0 | prints it, and `shown` is 1 |
| 10 | Python's `print` | `print([3, 1, 2])`, and `print` of a record | the same text as `:?` | refused |
| 11 | the user's names are a dictionary of their own, `ipkernel.py:98` | `let a = 5`<br>`let ranked = [3, 1, 2] \|> sorted`<br>`ranked[0]` | `1` | refused: library code trips over `a` |
| 12 | same | `let lines = "one two".split(" ")`<br>next cell: `print(f"{lines:?}")` | `["one", "two"]` | the kernel dies |
| 13 | a name is looked up there when the code runs | run the cell that defines `type Person` again, unchanged, then call a function that takes a `Person` | the same as before | refused: "expects &Person, actual type: &Person" |
| 14 | same | add a field to `type Address`, run its cell and the unchanged cell of `type Person { name: str, home: Address }`, then call `street_of` from an earlier cell: with a new person, and with `ada`, made before | the new person's street; for `ada`, an error that names the cell to run again | refuses the new person, and runs the old code for `ada` |
| 15 | same | `let data = [1, 2, 3]`<br>`fn size_of_data() -> isize: data.len()`<br>next cell: `let data = ["x", "y"]`<br>next: `size_of_data()` | `2` | the new `data` is refused |
| 16 | same | `fn half(x: i32) -> i32: x / 2`<br>next cell: `fn half_of_ten() -> i32: half(10)`<br>next: `fn half(x: i32, up: i32) -> i32: (x + up) / 2`<br>next: `half_of_ten()` | an error: `half` takes two arguments now, and the cell of `half_of_ten` is the one to change | runs the old `half` |
| 17 | same | `let other = held`, which moves it, though an earlier function uses `held`<br>next cell: call that function | the first cell runs; the call is an error that names it and the cells to run again | the first cell is refused |
| 18 | same | `let first = people[0]`<br>next cell: `first.name`<br>next: `people.push(bob)`<br>next: `first.name` | `"Ada"`; after the push, an error that names its cell and the cell to run again | refused both times: `first` ended with its cell |
| 19 | a task runs on into later cells, `test_kernel.py:296` | `let part = data[0..3]` in a task that is paused<br>next cell: 5,000 pushes onto `data` | an error that names the task, and `data` as it was | the task reads freed memory: `1769430879` where there was a `1` |
| 20 | the traceback, `zmqshell.py:691` | `third([1, 2])`, which reads past the end | [the lines that failed](#errors-rows-20-to-23) | blames the call, shows no code |
| 21 | same | `fs.read_file("/no/such/file")?` | the error itself, `Os(2, "/no/such/file")`, at its line | "runtime panic unwound cleanly" |
| 22 | `NameError` names the name | `nosuchname` | an error that names it and shows its line, with a mark under it | "undefined variable", without the name or the code |
| 23 | `test_execute_error` | `1 / (a - a)` | the error, and nothing before it | the same text on stderr, then the error |
| 24 | `test_print_to_correct_cell_from_thread` | a thread that prints | its text, in the running cell | its text belongs to no cell |
| 25 | `test_raw_input` | `read_line("prompt> ")` | an input request with that prompt | `read_line` takes no prompt |
| 26 | an interrupt is Ctrl-C's signal, `kernelbase.py:1097` | `time.sleep_secs(5)`, `run(["/bin/sleep", "8"])`, and `net.tcp_accept` with nobody calling, each interrupted | the cell ends with an error at once | the first two run to their end, the third never ends, and the user is told to restart the kernel |
| 27 | `test_shutdown_subprocesses`, `test_subprocess_print`, `test_subprocess_noprint`, `test_subprocess_error` | `spawn(["/bin/sleep", "60"])`, then shutdown; five programs started with `spawn` | the sleep ends with the kernel; each program's text comes once, and one that fails does no harm | a cell can't call `spawn`: it fails to link |
| 28 | IPython completes what a value has, `ipkernel.py:514` | complete `people[0].` | `name`, `age` | every name in the session |
| 29 | and every name the cell could use | complete `sor` | `sorted` | nothing |
| 30 | `test_oinfo_found`, `test_oinfo_detail` | inspect a `Person`, and the function `older` | the type or signature, its `///` text, and its source when asked for | no `///` text, no source of a function, and the engine's own numbers |
| 31 | `test_is_complete` in `test_kernel.py` | is `let a = [1,` with `2,` below it complete? | no, and the next line needs no spaces | no, and four spaces |
| 32 | `language_info`, `ipkernel.py:209` | `kernel_info` | an editor mode Jupyter has | none |
| 33 | `test_connect_request` | `connect` | the kernel's ports | refused |
| 34 | IPython's `%pip` | `%get c.sqlite3` in a folder with no project | installed, and the next cell can use it | refused: "run `with init`" |

**How it is checked.** A With program starts the kernel the way Jupyter does, sends each request and compares the messages that come back, as ipykernel's tests do. It never calls the engine from inside. **The table is a contract**, like a UAT scenario: only Eric changes what a row must answer. When it is empty, Eric runs the same cells in JupyterLab. That is the last test.

## The rules

### A cell is an implicit main (row 1)

Eric ruled this on 2026-12-28 ([D299](../meetings/2026-12-28-D299-a-cell-is-always-an-implicit-main.md)). The statements in a cell are the program, in order. `fn main` in a cell is an error, and there is no `main` to call.

### Values (rows 2 to 10)

ipykernel shows a cell's last value as its `repr`, laid out by IPython. With's `repr` is `:?`. Today the checker picks one of seven ways to show a value and refuses whatever is left (`session_shown`, `src/SemaCheck.with:27398`), and one of our own tests requires a list to be refused.

- A cell's last value is shown with `:?`. A type with an `impl Display` and no `impl Debug` is shown by that display, as today. `display(x)` shows the same, anywhere in a cell.
- A value that `:?` can't print, such as a function or a range, shows its type. So does one whose own printing code would change something (§29.15), with the reason. No last value is refused.
- A type that draws itself also sends its picture or HTML, and a list of records its table, as today.
- A long list, map, set or table stops after 1,000 items with `...`, as in IPython. `print` and f-strings never stop short.
- `print(x)` and `f"{x}"` work for every value `:?` can print. A type with no display of its own prints that way, and nothing else about the type changes.
- Unless the user writes `:?`, the private fields of a `pub` type are shown as `..` (D283).

### Names (rows 11 to 19)

ipykernel keeps the user's names in one dictionary, apart from every library's, and Python looks a name up when the code runs. So nothing goes out of date, nothing is refused, and a library never sees the user's `a`.

With compiles a function once, against what its names meant then. D296 already rules that a changed cell always runs, that a change never takes a value away, and that the error names the cells to run again. None of it is built yet. These rules add the rest.

- Library code is compiled with only its own module's names in view. Today six of 120 common variable names break it: `a`, `b`, `left`, `right`, `idx` and `lines`.
- A function or type run again unchanged is the same one, as long as the names in it still mean the same things. Spaces, comments, and a colon in place of braces don't count as changes.
- When the type of a name changes, or a function or type does, the functions of other cells that use it are compiled again from their own text. So they use what the names mean now.
- A function that no longer fits is an error when it is called, and not before. A value made earlier keeps its type, and a closure can't be compiled again, so for those the error says which cell to run again.
- A name for part of something, such as `let first = people[0]`, works in later cells until a cell changes, moves or replaces what it looks at. Using it after that is an error that names that cell and the cell to run again. Python would keep the old person alive. With can't do that without giving it a second owner.

One thing Python allows stays an error, as D296 rules: moving a value, or changing it in place, while code that hasn't finished is looking at it, such as a paused task. That code would read freed memory, and on main it does (row 19).

### Errors (rows 20 to 23)

ipykernel sends an error's name, message and traceback. With sends the name and the message a second time in place of the traceback (`src/compiler/JupyterKernel.with:525`).

- The traceback is laid out like Python's:

```text
RuntimePanic                              Traceback (most recent call last)
Cell In[12], line 1
----> 1 third([1, 2])

Cell In[11], line 3, in third(items)
      1 fn third(items: &List[isize]) -> isize:
      2     let at = 2
----> 3     items[at]

RuntimePanic: index out of bounds
```

- Every check the compiler adds knows its line: a bad index, a division by zero, an overflow. Today only `panic` and `unwrap` do. This holds in scripts too.
- An `Err` that reaches the top of a cell through `?` ends the cell with that error. The kernel goes on.
- A cell that doesn't compile shows the line with a mark under the place, and none of the cell runs.
- An unknown name is named.
- An error is sent once. Its text does not go to stderr as well.

### Output and input (rows 24 and 25)

- What a thread prints belongs to the cell that is running then, or to the last one if none is.
- `read_line` takes an optional prompt, as Python's `input` does. A script prints it first. The kernel sends it with the input request.

### Interrupt and shutdown (rows 26 and 27)

ipykernel passes an interrupt on as the signal Ctrl-C sends, so a sleep or a wait ends at once.

- An interrupt ends a sleep, and a wait for input, the network or another program, as it ends a loop. Python's one exception is ours too: a long call inside a C library can't be interrupted until it returns.
- `spawn` works in a cell as it does in a program. Shutdown lets go of every value the cells hold, and a `Child` that is let go ends its program (`lib/std/process.with:177`). ipykernel hunts its children down instead (`kernelbase.py:1621`).

### Complete, inspect and the rest (rows 28 to 34)

- After a dot, completion gives the fields and methods of the value before it. Elsewhere it gives every name the cell could use: the session's, the library's and the language's.
- Inspecting a function or a method gives its signature and `///` text, and its source when more detail is asked for, for the library too. A variable gives its type, its value and the `///` text of its type. The engine's own numbers are not shown.
- `is_complete` asks for four more spaces only after a line that opens a block.
- `kernel_info` names Rust's editor mode. Jupyter already has it, and it knows `fn`, `let`, `match` and `//`.
- `connect` answers with the ports, as ipykernel does (`kernelbase.py:1039`).
- `%get` in a folder with no project writes a `with.toml` beside the notebook and says so. It adds nothing else that `with init` would: no source files, no tests, no git repository.

## Changes to the specification

The ruling's words are already in §29.15. The ones below are proposals. They need Eric's approval, and each lands with the step that needs it. Together they amend D55, D193, D286 and D296.

**§9.1, versioned calls.** The sentence that begins "Redefining a function with a changed signature" becomes:

> Redefining a function with a changed signature, or a type with a changed definition, replaces it for earlier functions as well, which are compiled again as §29.15 specifies. A function, type, trait or `impl` is the same declaration when it is submitted again with only its presentation changed (layout, comments, or a choice between equivalent forms) and its names mean the same things.

**§10.2, `?` in main.** Added after the sentence that ends "no backtrace is printed (D190)":

> In an interactive session the process does not exit and nothing is written to stderr: the submission ends with that error, which the client shows with its line, and the session goes on.

**§29.15, changes and earlier code.** The sentence that begins "When the type has changed, when the binding has no value", and the one after it, become:

> When the type has changed, a function or method declared in an earlier submission is compiled again from its own source and uses the new value. The same happens when a function it uses has a changed signature, or a type it uses a changed definition. If it no longer compiles, calling it panics. A stored function value keeps the earlier version, and a value that still has the earlier type keeps that type's methods. Such a version, like other earlier code that cannot be compiled again, such as a closure, panics before it uses something whose type has changed. So does any earlier code that uses a binding that has no value, or assigns to a binding that is now immutable. The message names what changed, any submission that changed it, and the submission(s) to run again.

**§29.15, interactive sessions.** The sentence that begins "Cell-top-level views are lexical" becomes:

> A view bound at the top level of a submission, alone or inside another value, may be used by later submissions until the value it looks at is changed in place, moved or replaced. A use after that is an error: at compile time when one submission shows both, and otherwise a panic. The message names the submission that made the change and the one to run again. While the view is live in code that has not finished, the change itself is the error (Values in use, D296).

The sentence that begins "The converse is false" gets another example, because this rule removes its old one:

> The converse is false: a script may use a function declared below the statement that calls it, while a submission sees only what was submitted before it.

**§15.4, how a value becomes text.** Added after the sentence that ends "`{p}` is what `print(p)` prints (D193)":

> A type with neither is displayed as its `:?` form (§15.4.7) if it has one. In that text, at every depth, the fields of a `pub` type that are not `pub` themselves are shown as `..`. A `T: Display` bound still asks for an `impl Display`.

**§18.2, `print` and `eprint`.** The entry's first sentence becomes the one below, and in its second "a `Display` type" becomes "a type":

> `print`, `eprint` — `print[T](v: &T)`: prints what `f"{v}"` gives, for every type an f-string displays (§15.4); `&str` is one instance.

The error in §15.4.8 for a struct with no `impl Display` goes. Seven tests in `test/compile_errors` expect a refusal that goes, and change with it. `print` of a value with no `:?` form, such as a function, is still an error, reported at the call.

## Mission fit

The Laws that decide something here, each with its own test.

- **Law 1.** *Does this make the programmer state something the compiler can establish, or something with no consequence?* Today it does, four times: `fn main` around statements that already are the program, `:?` on a value with only one text form, running a cell again just so that the compiler reads the same text again, and binding `first` again in every cell. All four go.
- **Laws 3 and 9.** *Do two stages work this out, or does a stage decide something it doesn't own?* *Is this route still the unique way to say something, or a habit?* One rule says how a value becomes text, for the last value, `print` and f-strings. The seven ways the checker has today go.
- **Law 4.** *What happens if this inference is wrong?* A read of freed memory, as in row 19. Whether `first` may still be used depends on cells that don't exist yet, so nothing is inferred. It is checked when the use arrives.
- **Law 5.** *Does this operation create an owner the type system does not know about?* No. `first` looks at `people`, which stays the only owner. That is why With can't keep the old person alive, as Python does.
- **Law 6.** *Is the programmer promising something to a reader who cannot see the body? Then spell it. Otherwise never.* A cell promises nothing to a reader elsewhere, so its functions may be compiled again. What a function declares still binds its callers: a call that no longer fits is an error, and a `T: Display` bound still asks for an `impl Display`.
- **Law 7.** *Did I make the success condition true by doing the work, or by redefining it?* The 42 tests are ipykernel's, not ours. A value that isn't printed says why.
- **Law 10.** *What program would fail if this rule were quietly lost? If there is none, write it before the rule lands.* Every rule has a row, or gets a test of its own before it is built.
- **Law 11.** *Is this needed to keep a guarantee, or does it only protect the programmer from themselves?* Refusing to show a list, to print a record or to accept a new `data` keeps no guarantee. Refusing to change what unfinished code looks at keeps memory safe, so that one stays.
- **Law 13.** *Does this change what the program means, or only how it looks? If only how it looks, the compiler has no opinion and `with fmt` owns it.* A type run again with other spaces or comments, or a colon for its braces, only looks different. So it is the same type.
- **Law 14.** *What can the caller observe, rely on, or still do before and after? For every difference, where did the program authorize it?* Printing a type shows no private field and doesn't give it an `impl Display`, so no program that compiles today stops compiling. A list that is cut says so, and `print` cuts nothing. An `Err` ends its cell and no other cell's values. `%get` writes the one file it needs.

Law 8 holds as it is: the tests are a With program and need nothing installed. Laws 2 and 12 decide nothing here.

## What stays

The engine on main stays. It keeps the compiler alive between cells and turns each cell into native code, and it passes those 31 tests. Nothing here asks for a new engine or a new design for this one. A small cell takes about 0.2 seconds today. The suite times one, and no step may make it slower.

## Left out

- **15 of the 57 tests.** Python and IPython themselves: `test_sys_path`, `test_sys_path_profile_dir`, `test_smoke_faulthandler`, `test_help_output`, `test_matplotlib_inline_on_import`, `test_context_vars`, `test_parent_header_and_ident`, `test_print_to_correct_cell_from_child_thread`, `test_save_history`, `test_single_payload`. Windows paths: `test_unc_paths`. The debugger: `test_interrupt_during_pdb_set_trace`. Widgets: `test_async_cell_waiting_for_comm_reply`. Subshells: `test_subshell`. Cells sent on the control channel: `test_sequential_control_messages`. Inside the 42, three things are left out too: the cases that call `get_ipython()`, the line that asks for subshells, and the program that is started to outlive the kernel, which `spawn` can't do.
- **ipykernel's other test files.** They test its Python code from the inside, or embedding, the debugger, subshells and GUI loops.
- **Anything on the screen.** Keys, buttons, colours and menus belong to the page the user types in: Jupyter's, or [With's own notebook](017-notebook.md).
- **Python's syntax.** `print(a, b)`, `len(xs)` and `d["k"]` stay errors, as they are in any With program.
- **Decimals.** D68 stands: `1234567.89` is shown as `1.23457e+06`, where Python shows every digit. Law 14 is newer than D68 and says precision may not be dropped silently. Whether that changes D68 is a question for Eric, and nothing here waits for it.
- **IPython's extras:** `!ls`, `name?`, `_`, `%timeit`.
- **With's other plans:** [time travel](017-time-travel.md), the [debugger](017-debugger.md), [kernel limits](017-kernel-operations.md) and the [terminal](017-repl.md).
- **Faster cells.**
- **The engine repair plan** and the two drafts that carry it (#4049, #4058). A piece of them is used only if a row needs it.

## Order of work

| Step | Rows | Rows left |
|---|---|---|
| 1. Put the 42 tests and the 34 rows in the test suite | none | 34 |
| 2. A cell is an implicit main, and library code never sees the notebook's names | 1, 11, 12 | 31 |
| 3. Every value can be shown | 2 to 10 | 22 |
| 4. An error shows the line that failed, once | 20 to 23 | 18 |
| 5. A changed cell reaches earlier code | 13 to 17 | 13 |
| 6. A name for part of something lasts, and what unfinished code looks at can't change | 18, 19 | 11 |
| 7. Threads, interrupts and child programs | 24, 26, 27 | 8 |
| 8. Complete, inspect and is-complete | 28 to 31 | 4 |
| 9. The prompt, the editor mode, `connect` and `%get` | 25, 32, 33, 34 | 0 |

- Step 1 lists the rows that fail today. The suite fails when a listed row passes, or when any other one fails.
- A step is merged before the next one starts, and it removes what it replaces.
- A step gets one attempt. If its rows don't work after that, the work stops and Eric decides what happens next.
- Only what a row needs gets fixed. A rule above that no row reaches, such as the line of a bad index in a script, gets its own test in the step that builds it, written first and seen to fail.
- Any other bug found on the way is filed. For this work that replaces "fixed, not filed", so the list can't grow.
- The number of rows left on main is the only progress report.
