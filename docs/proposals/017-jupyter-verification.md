# Jupyter implementation verification for PR #4026

## Acceptance scope

On 2026-12-18 Eric limited implementation and validation for this PR to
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

The browser test uses Chromium and WebDriver with an installed kernel.
Check the Lab kernel ID, the PID printed by both cells and the second
result. The independent libzmq tests fetch their dependency with
`with get`. The GUI test uses raylib's software memory backend and
compares the Linux task ID with the kernel PID while its window is open.

The pinned-seed gate records each Jupyter action separately under
`out/test-graph/jupyter-gates/`. The endurance watchdog checks progress
in addition to the final resource bounds. The battery also runs UAT and
the remaining compiler checks. Use `tools/verdict.with` and the battery
status file to determine the outcome.
