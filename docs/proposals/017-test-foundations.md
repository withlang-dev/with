# v0.17 test foundations

Two battery lanes establish a baseline before persistent sessions and query expressions arrive. The first checks whether execution paths agree with the program’s contract and with each other. The second checks whether the compiler produces identical objects on independent builds. Both use existing With behavior tests and consume installed library bundles unchanged. Neither lane migrates or rebuilds a library corpus.

## Evaluator agreement

The release compiler runs each eligible case through native code and the existing compile-time evaluator. The test harness owns discovery, directive parsing, target selection, input preparation and comparison. Each execution path takes the same case and returns its observed output and termination. When the JIT is available, it joins the comparison through this same interface, starting each case in a fresh session.

The suite follows the existing `behavior-tests` discovery rule, `test/behavior/*.with`. The December 12 review found 2,636 top-level files. The actual inventory comes from discovery on each run. The six focused tests in `test/comptime_diff` continue to exercise explicit compile-time calls and their native counterparts.

### Restricted evaluator execution

The harness starts a test-only mode of the evaluator at the same entry point used by `with test`. This includes the runner’s synthesized entry for named tests. Ordinary compile-time expressions in the program still obey §17.1 and D104. For example, a test program can print its answer while a `comptime fn` that calls `print` still receives the existing diagnostic.

| Operation | Test execution |
|---|---|
| Language operations | Evaluate the original program using the existing interpreter. |
| Standard output and error | Capture each stream separately, keeping compiler and harness messages separate from program output. |
| Arguments, input and environment | Supply identical controlled inputs to each path. Each execution starts with fresh state. |
| Assertion, panic and exit | Record the program’s termination kind, status and diagnostic. An interpreter crash is a harness failure even if its process status happens to match an expected panic. |
| Operations requiring unavailable facilities | Report the required capability and call site. Examples include fibers, native FFI and raw system calls. |

Only the harness supplies these runtime operations. The evaluator receives no build or tool capabilities, ambient host access or permission to execute unsupported code natively. Failures and exhausted evaluation budgets identify the case and operation.

### Coverage and review

The unit of comparison is the execution selected by the test runner. Its identity includes the repository-relative fixture path, the selected test name when run individually and the target. File-wide expectations retain the runner’s whole-file execution. Each named test run separately retains its own result.

1. Classify each discovered case using the existing directives. Check-only tests and expected compiler diagnostics stay in their original lanes. Apply existing platform restrictions and report those cases separately.
2. Require agreement for every applicable executable case unless a reviewed reason in the inventory (`test/foundations/agreement.tsv`) or fixture identifies the unsupported capability and affected execution path. Recording exclusions in the inventory avoids editing behavior fixtures while keeping every native test in force. New executable tests run in agreement by default without touching the inventory.
3. Review the initial coverage and exclusion inventory. The compile-time evaluator covers the pure-language subset locked by case identity; native-only facilities (`.wo` bundle bodies without AST, C FFI, fibers, compiler subprocesses, ambient host I/O) remain reviewed exclusions on the evaluator path and join full-suite comparison through the same interface when the ORC JIT arrives. Compare subsequent runs by case identity, target and execution path. **A previously covered case can lose coverage only through explicit review.** Report newly unsupported cases separately. A removed or renamed case must be accounted for, and gaining coverage elsewhere cannot cancel a loss.
4. A missing reason, unreviewed exclusion, unexpected refusal, crash, timeout, missing result or disagreement fails the lane. The runner never writes exclusions. A new test that needs a reviewed native capability may increase the count while preserving all existing coverage.

Report discovered files, runnable cases, compiler-only cases, platform restrictions and reviewed exclusions. For each path report eligible cases, fresh comparisons, reused passing comparisons and failures. A green run accounts for every eligible case exactly once.

### Verdict

Each execution independently satisfies the original test directives. Then compare the paths with each other on stdout, exit status, termination kind and deterministic contractual stderr. Preserve the runner’s exact-line and fragment checks. Where a contract deliberately permits variable output, compare the specified observations and identify them in the report. A program expected to panic must reach the expected program failure. Compilation and harness failures remain distinct.

If the expected answer is `42`, native `43` and evaluator `43` fail together. If the program has no explicit expected value, a disagreement between paths still fails. The report shows the case, target, effective options, expectations, each path’s result and the first differing observation, with a command to reproduce it.

## Determinism beyond self-hosting

The bootstrap fixpoint checks the compiler compiling itself. This lane checks user programs on each supported host with the release compiler at `-O1` and `--emit-obj`. Each fresh check launches two independent compiler processes with the same source, dependencies, target, compiler and effective settings. Each writes a new object to its own empty output location.

| Check | Conditions |
|---|---|
| Repeatability | Compile twice from the same workspace with the same logical paths. |
| Reproducibility | Compile equivalent project trees in two distinct physical directories. Map each root to the same logical path with `WITH_FILE_PREFIX_MAP` (D50). Keep relative source paths and debug settings identical. |

Compare complete objects byte for byte, including debug information. Apply path mapping during compilation. Stripping or rewriting objects before comparison would conceal defects. A failed compilation, missing or empty object, reused object or byte difference fails the lane. Retain the failing pair and report the source, target, tool identity, commands, root mappings, sizes, hashes and first differing byte.

### Initial sample

The following fixed sample runs in the ordinary battery. Each name is a file under `test/behavior/`. Include its imported modules and declared inputs in both workspaces.

| Coverage | Fixtures |
|---|---|
| Arithmetic and conversions | `behav_arithmetic.with`, `behav_float_unsigned_cast.with` |
| Generics and trait dispatch | `behav_generic_method_mono.with`, `behav_dyn_ref_param_autoref_drops.with` |
| Ownership and cleanup | `behav_drop_enum_match.with` |
| Structural types and layout | `behav_d284_shape_materialized.with`, `behav_enum_generic_payload_layout.with` |
| Compile-time evaluation | `behav_comptime_enum_ops.with` |
| Collections and closures | `behav_hashmap_remove_option.with`, `behav_closure_capture.with` |
| Asynchronous execution | `behav_d189_tuple_await_any_arity.with` |
| Foreign ABI | `behav_2119_c_record_by_value_export.with` |
| Multiple modules | `behav_d284_shape_modules.with` |

Each new class of nondeterminism adds a permanent reproducer. A periodic broader sweep extends the search across behavior programs. Compiler determinism can cover programs that require native facilities at runtime.

## Evidence and cost

Reuse the existing per-file test verdict store. A passing verdict identifies the case, participating execution paths or determinism check, producing tools, harness and comparison rules, source and transitive inputs, target, options and controlled environment. A new execution path needs its own evidence. Failures always run again.

The behavior lane can supply a native result when it captured the required observations under the same conditions. A native pass flag alone cannot establish agreement. A complete cached comparison can satisfy an unchanged case. Every fresh determinism comparison bypasses object reuse on both sides and verifies that both compiler processes emitted their own objects. Report cold and incremental battery costs separately.

## Acceptance

Both lanes run in the battery. Isolated harness fixtures exercise the following cases without editing the behavior programs or their expectations.

1. A matching pair passes. Corrupt one stream, an exit code and a named test result separately. Make both paths return the same wrong answer. Verify each failure and its attribution.
2. Exercise a declared program panic, a harness crash with the same status, an unexpected refusal and a timeout. Only the expected program outcome satisfies the case. Verify that ordinary comptime restrictions remain intact.
3. Exchange one covered case for another while keeping the total constant. Verify that the lost identity is reported. Exercise a new unsupported case, a missing reason and a platform restriction. Compare the exclusion inventory before and after the run.
4. Exercise both object checks. Change a single byte, omit an output and supply a stale object. Each fails. Verify that correctly mapped roots compare equal and a leaked physical path is detected.
5. Run twice with unchanged inputs, then change an imported module, a compiler, a harness rule and an input independently. Check verdict reuse and invalidation. Count two genuine compilations for every fresh object pair, including when the artifact store is warm.
