# v0.17 test foundations

Two battery lanes protect the front end as it gains persistent sessions and query expressions. They use behavior tests written in With. Neither lane migrates or rebuilds a library corpus.

## Evaluator agreement

The compile-time evaluator and native compiler implement the same language. Run each eligible behavior program once through each path with the same input. Compare standard output and exit status for each file. A failure identifies the file and shows both results.

The December 10 baseline counted 2,579 behavior programs and six dedicated differential tests. The lane discovers the current suite so new tests participate automatically.

Some programs require facilities the evaluator cannot provide, such as fibers or raw system calls. The first pass identifies those cases for review. Each exclusion requires a reason in the affected test. A difference between two successful executions is a defect. A crash or unexpected compilation failure also fails the lane. None qualifies as a reason to exclude a file.

The battery reports the eligible, compared and excluded counts. Every eligible program must be compared. Once the initial exclusions have been reviewed, the exclusion count may only fall.

## Determinism beyond self-hosting

The bootstrap fixpoint checks the compiler compiling itself. This lane checks other inputs. Compile a fixed sample of behavior programs twice, with identical inputs and settings and a fresh compilation each time. Each pass must produce its own object. A cache hit on the first pass’s object would invalidate the comparison.

Compare the two objects byte for byte. A mismatch fails the battery and identifies the input, target and pair of objects for reproduction. An absent object or failed compilation also fails the lane.

## Acceptance

Both lanes run in the battery. Exercise the reporting paths with a deliberately different output, exit status and object in isolated test fixtures. Verify that the lane catches each difference, identifies its input and leaves the exclusions unchanged.
