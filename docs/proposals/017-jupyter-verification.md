# Jupyter implementation verification for proposal 017

## Acceptance scope

On 2026-12-18 Eric limited implementation and validation for proposal 017 to
the current Linux x86-64 host. The merge decision uses the complete
Linux evidence, including the pinned-seed battery. Integration and
validation on other hosts are separate work. This scope applies to the
platform clauses of ENG-004, JIT-008, GATE-A-4 and M8. It adds no support
claim for any other platform and changes no language or protocol rule.

## Reading the evidence

The [interface map](017-jupyter-interfaces.md) identifies the producers,
consumer paths and fixtures for revision 1. It describes the diagnostic
record shared by Shell and IOPub.

The [original inventory](017-jupyter-baseline.tsv) describes the starting
revision. Keep its observations separate from the current run. Each
requirement and gate has a source line in the [proposal](017-jupyter.md).
Only count a run after its process exits successfully. This matters for
the session tests because destructor and fiber cleanup run after the
final cell returns.

Run kernel tests with a stage 2 or release compiler. The bootstrap
compiler may lack the socket and exception runtime exports. Confirm that
`kernel status` reports the authenticated handshake, native unwind and
debugger source maps. The installation scenarios use temporary prefixes.

The full native comparison runs `test --orc-agreement test/behavior`.
Compare the runnable selector count with the fresh ORC count, including
native-capability cases. The independent evaluator comparison runs
`test --agreement test/behavior` and has its own exclusion inventory.
Both successful comparisons print a digest covering the applicable paths,
selector names, platform predicates and native capability assignments.
The audit checks that the digests match. Each test pool checks the
ordered case verdicts before recording a fresh file pass.

The browser test uses Chromium and WebDriver with an installed kernel.
The first two cells must use the same Linux process. The next two try
to mutate the score before a malformed interpolation and a pasted smart
quote. Both must fail on line 2. The correction must display the original
PID and `東京 84`, proving both failed submissions left the score at 42.
Then replace the active cell in the browser. Check that the editor contains
the pasted text and that execution points to the smart quote at line 2,
column 7. Replace the text again, complete `scor` with Tab and check the
PID, the printed text and the value 42 under the new result prompt.
Restart through Lab, check the warning and retained outputs, and verify that the old
process exited. A new PID must appear on explicit execution. The new
session must have lost the old bindings. The independent libzmq tests fetch their dependency with
`with get`. The GUI test uses raylib's software memory backend and
compares the Linux task ID with the kernel PID while its window is open.

Three notebook scenarios check what happens to a fetched dependency.
`jupyter_sqlite_removal` opens an in-memory database, prepares a query
and reads 42. The helper repeats the query after removal and again after
reinstallation, alongside a fresh import. `jupyter_grouped_imports`
checks that a project module imported in the same group stays visible.
`jupyter_remove_required` refuses removal of libsodium while ZeroMQ
requires it, checks both declarations and removes them in dependency order.

The pinned-seed gate records each Jupyter action separately under
`out/test-graph/jupyter-gates/`. The endurance watchdog checks progress
in addition to the final resource bounds. The battery also runs UAT and
the remaining compiler checks. Use `tools/verdict.with` and the battery
status file to determine the outcome.

## Checking edit recovery and the audit

`jupyter_edit_matrix` runs 65 inputs in separate notebook processes and
compares exit status, complete stdout and the expected diagnostic. It
includes two-, three- and four-byte characters inside and outside string
literals, names with a valid prefix, multiple cells and incomplete holes.
A compilation failure must preserve earlier cells' output while preventing
effects from earlier statements of the rejected cell.

`jupyter_command_clients` checks correction in a running REPL and a
nonzero exit for uncorrected input. The notebook cases distinguish a real
cell separator from an inline comment or a line in a multiline literal.
Leading blank lines count toward the reported error location.

`jupyter_debug_session` uses an independent client to resume inside the
second of two calls. It checks the file contents `48` before the fork,
`488` after resuming and `4888` after a second fork from the same event.
Each new branch must name the selected parent. Choosing among the three
children must produce no new write. A separate sequence in the same
kernel checks cursor ranges and every complete Unicode prefix of an edit,
including a buffer ending immediately after an escape introducer.

`jupyter_execute_requests` sends malformed input to completeness,
completion, inspection and execution in one live kernel. Editor requests
must preserve the history. The debugger must return the same source
bytes before and after an execution error. Each rejection
must give the original position. A heartbeat and a corrected cell check
that the original process and bindings survive. A file and a counter
detect execution of a prefix inside an invalid interpolation. The checks
also cover commands and independent expression results. The client checks
the same function replacement and file append on both sides of publication.
Compile errors preserve the previous function and file. A runtime panic
leaves the new function callable and exactly the first append visible.

Run `with run tools/jupyter_conformance.with out` after the battery.
Read each tab-separated result as evidence for the named observation.
The requirement IDs describe where that observation applies. A single
row cannot establish every clause of a requirement. The gate writes a
`.exit` file after each child finishes, containing the report name, exit
code and report digest. A missing or inconsistent receipt, contradictory
result, incomplete UAT run or missing observation fails the audit.
Preserve these records with the corresponding reports.

## Checking cleanup evidence

The native A4 lane includes 20 subprocess cases, ten at each optimization
level. The conformance audit checks every receipt. Run
`with run tools/jupyter_conformance.with --self-test` to exercise the
rejections for missing, repeated and inconsistent observations.

Each `trace` or `child` record has six fields. They give the action
sequence, native raise count, native exception depth, logical unwind flag,
fiber cancelled-return flag and logical failure ID. The action digits
identify the child starting (1), the child finishing cleanup while its
borrow is live (2), the parent cleanup (3), an interrupt request (4) and
the final owner dropping (9).

* A4-06 drives two nested scopes. Panic and interrupt have separate
  cases. The two child cleanups precede the parent cleanup and the
  owner's destructor. Native exception depth is zero during the joins.
  Propagation through resumed cleanup and the awaiting caller keeps one
  logical failure ID. The next cell returns 42.
* A4-07 tests both a destructor and a defer under panic, interruption,
  cancellation and resumed cleanup. The expected exit is 134. A
  repeated action, a second native raise or a subsequent owner drop
  fails the case even if the process exits with that status.

## Checking memory diagnostics on Linux

The D2 test evicts a 65,542-byte cell from public history with one stop
still retained. It reads the original source file and measures compiler
bytes before registration, while pinned, and after the last stop expires.
The audit requires both the charge and the refund at each optimization
level. The source file must also disappear.

The D1 tests continue a session after a managed allocation limit.
The process allocator cannot recover from a refused mapping. It writes
its terminal diagnostic directly to the launcher's saved stderr. A
process limit exits with 125. An OS allocation failure exits with 99.
Run `jupyter_allocator_failure` with the stage 2 compiler so that the
process itself uses the runtime built from this tree.

To test the OS refusal without exhausting the host, trace a standalone
`notebook` run with `strace -qq -e trace=mmap`. Use a cell that prints
the length of `"g".repeat(33700913)`. Identify the first 33,700,944-byte
mapping in that process and repeat with
`-e inject=mmap:error=ENOMEM:when=N` at that call. Verify the injected
mapping size in the second trace, the requested bytes on the launcher's
stderr and exit 99. The mapping ordinal depends on the build.

## Running Chromium on Linux under the battery

The build limits its address space to 64 GiB by default. Chromium on
this host reserves a larger virtual address range for its Oilpan heap.
When it inherits the build limit it reports a crashed tab on navigation.
The same strict scenario can use an independent ChromeDriver through
its `CHROMEDRIVER` setting. The build, kernel and Lab server keep their
original limits.

1. Build the launch helper with
   `with build tools/jupyter_webdriver.with -O1 -o out/bin/jupyter-webdriver`.
2. Create an empty private directory for this run. Set
   `WITH_WEBDRIVER_DIR` to its absolute path in two terminals.
3. In the first terminal run
   `out/bin/jupyter-webdriver serve /snap/bin/chromium.chromedriver`
   using the absolute path to the installed driver. Wait for the
   `ready` file in the private directory.
4. In the second terminal set `CHROMEDRIVER` to the absolute path of
   `out/bin/jupyter-webdriver`. Run the normal pinned-seed battery.

The helper accepts one port number. It starts the installed driver
on that port and returns its exit status. The UAT still issues all
WebDriver requests directly, checks the Lab kernel ID and both cell
outputs, and shuts down the driver. The helper records driver output
in the private directory. Use a new directory for each run.
