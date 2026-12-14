# v0.17 — The With showcase

**What would you like to make?** A visitor can start with a seven-line program, a data question, an animation or a complete game. Each example offers a working result, the source that produced it and a change worth trying.

The same programs appear on the homepage, in the README, in the examples directory and in the release checks. A visitor who downloads an example gets the program they just saw.

## One gallery, several ways in

The homepage opens on a live example. **Explore examples** opens a gallery organized by task. Each entry shows the result first, a short title, a question and the available actions. A programmer can link directly to any published example.

| Action | What happens |
|---|---|
| **Run here** | The browser compiles the visible source locally with the With compiler running in WebAssembly and executes the resulting module. |
| **Download source** | Save the exact edited file. For a native project, inspect its contents and download the complete published archive. |
| **Run locally** | Show the release, supported platforms, download, required facilities and exact commands for the example. |

Actions appear when the published example supports them. A native graphics example opens with a captured frame and a local launch command. A live browser example opens in the editor, ready to run. A recorded result carries its release, platform and input alongside the capture. The visitor can tell at a glance what just ran on their machine.

## What ships

### Ten programs to run on the homepage

These examples run in the browser and as ordinary With files. They use the same source in both places. Each opens at the smallest useful experiment.

| Question | Program | What to try | Visible result |
|---|---|---|---|
| Can a whole decision feed one function? | `fizzbuzz.with` | Change the second divisor from 5 to 7. | The first combined answer moves from 15 to 21. |
| How small is a program? | `hello.with` | Replace the greeting with your name. | A single statement runs as a complete program. |
| Which requests are slow? | `slow.with` | Raise the threshold from 250 to 500 ms. Add a reading equal to the limit. | The report keeps 850 and the new 500 in each of the three block forms. |
| Can a function infer its result? | `square.with` | Change the call from `square(7)` to `square(12)`. | The result changes from 49 to 144. The expression body supplies the return type. |
| Which readings pass? | `readings.with` | In a comprehension over 1 through 5, change the parity test from even to odd. | Squaring the selected readings gives 1, 9 and 25 in order. |
| What happens when a choice is missing? | `signal.with` | Add a fourth traffic signal to the enum. Follow the diagnostic and add its match arm. | The diagnostic identifies the missing case. Iteration over the enum prints the new instruction too. |
| How many configurations did I actually test? | `test-matrix.with` | Change the billing choices in the loop header from both choices to annual only. | Two regions, three plans and two choices give twelve visits. The edit gives six. |
| Can I publish an account without its secret? | `structural-types.with` | Add `print(user.name)` after the call to `publish(user)`. | The program prints Ada again. The local token assertion still passes. The published JSON contains only `id` and `name`. |
| Can two different records use one function? | `greeting.with` | Pass a third record with a `name` field to a function taking `&{ name: str }`. | Each record supplies its own name. Renaming the field points to the unmet requirement. |
| Who releases the resource? | `scope.with` | Take the early return while a resource with a visible destructor is in scope. | Both paths print exactly one release message. |

The JSON example also passes a number beyond binary64 precision through a reader and writer. Adding `print(to_json(value).unwrap())` below the last assertion reveals all the digits of `9007199254740993.125`. The result panel displays the actual serialized text.

**Three ways to write a block.** The slow-request example presents the same conditional with an inline body, an indented body and braces. Choosing a form edits the source. All three compile and produce the same report. A visitor can mix forms in the same file and inspect the ordinary With source after every edit.

### Grow one program on the desktop

The downloadable report starts a separate local walkthrough. The programmer uses the installed compiler from this point forward. At each step the page states exactly what changed.

1. **Ask a question.** Run the small report in the browser. Save the edited `slow.with`. Run it with `with run slow.with`.
2. **Try another input.** Open `with notebook slow.with`. Run the data cell and the report cell. Edit the report and run just that cell. Save, open the file in an editor and run the same `// %%` cells there.
3. **Make it useful on a file.** Supply a small log of request times and the shell command that reads it. Show the complete ordinary With program produced by `--expand`. Run that expansion against the same bytes and compare the selected readings. Show the change from literal data to file input as a source diff.
4. **Keep the investigation.** Provide a `.wnb` with the data attached, the report, a table and an explanation of the threshold. Changing an input marks the affected results. Restart and Run All produces the current report from a clean session.
5. **Send a tool.** Package the file-reading version, sample input and tests as `slow.with.zip`. The recipient can inspect the project, run it with a different input and unpack it to make a change. The original archive stays intact.

Steps that introduce data or source changes supply the edited program and input together. A changed threshold stays visible in the comparison. The visitor can also start any step from its published example.

### Work with real libraries

| Task | Example | What the visitor can establish |
|---|---|---|
| Draw the first frame | `spiral.with.zip` | Run a real raylib program. Change the radius, rebuild and see the new image. Inspect the C import behind a drawing call. |
| Use a database and a local C library | `c-interop.with.zip` | Query SQLite, call the included tally library and follow an owned handle through success and an early return. |
| Send work between tasks | `channels.with.zip` | Follow one value through the pipeline and inspect the result when the input ends. |
| Write a service | `service.with.zip` | Start the service, make the documented request, change a response and run its package tests. |
| See a complete application | `nebula.with.zip` | Watch a short capture, run the game and open the source responsible for one visible effect. |

Each project offers a short path from the visible behaviour to the responsible source. The raylib entry links directly to the expression controlling the radius. The SQLite entry links to the owning declaration and the return that triggers cleanup. Readers can continue into the complete surrounding project.

The raylib page distinguishes setting up a new project from running the supplied one. Its from-scratch route includes the step that writes the drawing program. Its one-file route begins with the complete archive. Both routes are exercised exactly as presented.

### Move backward through a running program in the local debugger

The debugger demonstration sums three readings in a loop and appends the total to a file in a temporary project. Stop after the append, inspect the previous iteration and return to the live stop. The file still contains one line. Step back before the append and choose **Resume Here**. The second execution writes a second line.

The timeline highlights the two occurrences of the same statement, their branches and the binding values at each stop. The example makes the difference between inspecting history and running code again observable in the file itself.

## Publishing examples

**One source per program.** A standalone example lives in `examples/` as readable `.with` source. A project with several files lives there as a single `.with.zip`, with its entry, manifest, lock, local dependencies, assets and tests. The archive is inspectable and editable in place. A notebook with retained outputs or attachments uses `.wnb`. The notebook and command-line versions share source wherever they perform the same work.

The release process takes the example inventory and produces a versioned gallery index. Each entry has a stable name, task, source digest, entry point, available actions, target results, inputs, expected observations and the suggested edit. Source excerpts come from the published bytes. Screenshots, output and download links identify the same release. A change to an example invalidates its derived material.

The current homepage and README direct readers to examples compatible with the published compiler. A versioned URL keeps an earlier example paired with its compiler. If a required asset is unavailable, the page identifies it and keeps the source available. A version switch offers to save edited text first.

### What qualifies for Run here

The compiler, target runtime, library interfaces and prebuilt objects for each browser example come from one verified release. The visitor can edit the program freely within the browser's supported facilities. A fresh compilation uses the actual buffer, including edits outside the suggested exercise. A compiler rejection displays its source location. Code requiring a native facility gets a local launch path.

Every browser example passes the same test in three environments. A native run, the terminal compiler targeting `wasm32`, and the compiler running inside the browser agree on the published result and the result after the suggested edit. The browser run also succeeds after disconnecting the network with the required assets loaded. A test chooses a fresh input after disconnection and verifies its effect on the result.

### Comparisons a reader can reproduce

When an example compares With to another tool, publish the complete commands, versions, inputs and expected output. Use the ordinary idiom of each tool. Verify equivalent results before comparing the number of steps, source length or performance. Time compilation, startup and execution separately. Report the machine, target, settings, repetitions and cache state. A visitor can download the inputs and repeat the comparison.

## Release evidence

1. Run every advertised command with the published toolchain in a clean directory. Include all source creation, package acquisition and asset steps. Verify outputs, errors and exit status. Preserve the existing example checks, package tests and platform scenarios.
2. Compile and run each live example in the browser. Apply its suggested edit, a different valid edit and a deliberate syntax error. Follow the diagnostic, fix the source, download it and verify the exact edited bytes run locally.
3. Exercise the response-time report across the editor, notebook and terminal. Compare explicit output for the same inputs. Test the threshold boundary, an empty result and repeated values. Check scripts and expanded commands independently.
4. Inspect, check, run and test the portable projects from the archives. Run an unchanged project twice and verify two executions with one build. Edit a dependency and verify the changed result. Compare the original downloads byte for byte after the run.
5. Render the raylib example and check its pixels. Test both database exits. Verify the documented service response, game launch and debugger append counts. Keep the commands and captures alongside the platform results for the release.
6. Give a new visitor a goal and let them choose an example. Observe whether they find the relevant line, make a change, predict its effect and take away a working copy. Use their wrong turns to improve the program, its presentation or the tool itself.
