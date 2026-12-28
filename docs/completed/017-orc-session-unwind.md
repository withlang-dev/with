# ORC JIT materialization and structured session unwinding

**Implementation specification · v0.17 Stage 1 · [D285](../meetings/2026-12-13-D285-session-unwinding.md) · 2026-12-13**

**Status.** Eric ruled A and B1 with guardrails in D285, including recoverable normal-exit `Drop`/`defer` panics, pinned-SDK Windows SEH provider verification, and the Law 14 interrupt-checkpoint resource-safety invariant. Software implementation and executable `GATE-A-4` proofs (`A4-01`–`A4-12`, real compiled With cells at `-O1` and `-O2`, versioned case inventory, and in-process ORC `WITH_ORC_AGREEMENT=1`) are implemented and verified on `darwin_aarch64` (ad-hoc signed), `linux_x86_64`, and `windows_x86_64`. Hardware/signing items remaining for release sign-off: release-signed macOS Hardened Runtime (`com.apple.security.cs.allow-jit`), native `linux_aarch64`, and native `windows_aarch64`.

## 1. Scope and invariants

This is the implementation contract for the compiler, runtime, ORC bridge, bundle producer and battery. Normative language rules live in [§10.10](../spec/010_errors.md#1010-structured-session-unwinding), [§14.7 and §14.9](../spec/014_concurrency.md), and [§18.5c](../toolchain/bundles-and-interfaces.md#session-admission). Rule IDs come from [017-jupyter-engine.md](017-jupyter-engine.md). The [decision briefs](017-orc-session-unwind-briefs.md) record the alternatives weighed. [TT-030](../proposals/017-time-travel.md) applies from the first submission.

**Acceptance example.** A cell first writes a persistent value, then moves a file into a separately compiled With helper that arms two `defer`s and fails a list bounds check inside `rt_core`. The helper and caller discharge their live cleanup obligations in reverse order: the file closes once, the unwritten result and moved source receive no drop, and the next submission sees the completed write and a ready session. If instead a required export cannot be admitted, even the first write must be absent.

| Invariant | Authority | Observable result |
|---|---|---|
| Prepare all units before publishing any | Session executor, §3 | A failed link runs no user code. Publication commits once. Execution never implicitly replays. |
| Executable code and unwind data live together | Target provider, §4 | Every traversable PC has a live registration while any stack, callback or checkpoint can reach it. |
| One cleanup plan for every exit | MIR, §5 | Normal return, error return, cancellation, panic (including normal-exit `Drop`/`defer` panic), and interrupt share ownership facts and preserve distinct predicates. |
| One logical unwind per stack at a time | Runtime, §6.1 | `cleanup_depth`, `unwind_active` and `containment_depth` are tracked independently. Native EH ends before stack switches or `async scope` joins. Panic while `unwind_active` is immediately terminal. |
| Resource-safe interrupt checkpoints | MIR & std/rt, §§5.1, 6.1 | Every newly introduced interrupt checkpoint preserves resource safety (Law 14). Acquisition and cleanup arming are indivisible with respect to interrupt delivery. |
| Admit bundles by per-entry evidence | Session linker, §§6.2–6.4 | Contained panic stops at panic entry. Returned status translates to a recoverable With panic after boundary closure. Rejected artifacts are named before publication. |
| No implicit changes to AOT binaries | Compiler driver | No source exception syntax, change to `Result`, new application annotation, changed parameter mode, or session poll in unrelated AOT code. |

## 2. Codebase integration sites

Baseline survey against With `d82f2cbdd` and pinned LLVM 22.1.6 SDKs:

| Component | Current state | Required change |
|---|---|---|
| [MirLower.with](../../src/MirLower.with) (`terminate_with_span`, `call_may_cancel_return`, `emit_cancelled_return_unwritten`, `lower_single_await`) & [MirCore.with](../../src/MirCore.with) | Cancellation checks exist only on `may_suspend` paths; cleanup emission is coupled to cancelled-return terminators. | Separate failure/unwind successors from `may_suspend`. Factor one shared MIR cleanup planner. Emit exceptional successors from ordinary normal-exit cleanup blocks (`Drop`/`defer`/replacement drops) so a first panic there discharges remaining obligations. Verify interrupt-checkpoint safety in MIR. |
| [CodegenDispatch.with](../../src/CodegenDispatch.with) (`emit_runtime_panic_value`) & [CodegenVector.with](../../src/CodegenVector.with) | Backend can emit panics ending in `unreachable` directly inside MIR operations. | Require a MIR cleanup-state ID at every potentially raising site, including generated helpers. |
| [rt_core.with](../../rt/rt_core.with) (`with_vec_get_ptr_es`) | Runtime bounds checks call `with_panic_ref`; allocator corruption is fatal. | Include session runtime in unwind participation; keep corrupt-allocator paths terminal. |
| [panic_runtime.with](../../rt/panic_runtime.with) & [fiber_runtime.with](../../rt/fiber_runtime.with) | `with_panic_ref` exits 134 or switches out of a fiber without running destructors. | Route all recoverable panics through the session panic-entry guard (`§6.1`); catch on child stacks before fiber capture; convey outcomes across joins as owned values. |
| [LlvmBridge.with](../../src/compiler/LlvmBridge.with) | No ORC bindings; no `invoke`/`landingpad`/`cleanuppad`/`catchpad` builders; file-oriented object emission. | Add LLVM ORC C API bindings, checked `invoke`/EH/funclet operand-bundle builders, and in-memory object emission (`LLVMTargetMachineEmitToMemoryBuffer`). |
| [TargetSpec.with](../../src/TargetSpec.with) & [LldDriver.with](../../src/compiler/LldDriver.with) | `windows_x86_64` uses `x86_64-w64-windows-gnu`; `windows_aarch64` uses `aarch64-pc-windows-msvc`. | Preserve both triples; emit table-based SEH (`__C_specific_handler` from the pinned Windows SDK) through one entryless-PE ORC materializer on both architectures. |
| [regex.with](../../lib/std/regex.with) (`regex_match_spans_at`) | Frees `match_data` and `gcontext` only after the `spans.push` loop. | Wrap acquisition in a dedicated lexical scope with two immediately armed `defer`s so allocation panics and loop-back-edge interrupts release both handles before status translation. |

## 3. ORC ownership and publication

### 3.1 One executor, one catalog

The kernel main thread owns one LLJIT and one logical session. Protocol/Control/heartbeat threads may enqueue work, set targeted cancellation tokens, and read immutable published snapshots, but never mutate dispatch, owners, or JIT lifetimes. All LLVM calls go through the C API linked statically from the pinned LLVM 22.1.6 SDK—no host LLVM, handwritten C++ shim, or process-wide symbol search (`DynamicLibrarySearchGenerator::GetForCurrentProcess` is forbidden).

Use eager native object emission via `LLVMTargetMachineEmitToMemoryBuffer`. Disable lazy compilation at user call sites so link/resolution failures always occur before execution begins.

| Record (v1) | Owner and key fields |
|---|---|
| Target capability | Platform layer: triple, data layout, CPU/features, SDK/compiler generation, opt level, signing mode, provider, unwinder/registration strategy, probe verdicts. |
| Candidate | Compiler: base catalog revision, immutable submission/source ID, declaration delta, slot plan, units, dependency/pin reservations, memory charge, diagnostics. |
| Unit | ORC bridge: monotonic unit ID, target key, namespace lease, trackers, exports/ABIs, import edges, mapped ranges, native handles, unwind/debug registrations, pin reasons, state. |
| Execution | Runtime: session/submission/attempt/task/stack/root IDs, `cleanup_depth`, `unwind_active`, `containment_depth`, boundary chain, logical failure record, delivery epoch, active version pins. |
| Published snapshot | Session executor: immutable catalog, declaration generations, dispatch targets, slot metadata, version graph, event head. |

### 3.2 Candidate transaction

1. **Prepare.** Assign a never-reused `submission_id`, freeze source, and analyze against one catalog revision. Reject invalid dependencies, ownership, ABI, target, artifact, or budget before publication.
2. **Plan imports.** Enumerate undefined references, explicit roots, relocations, weak definitions, and initializers across all objects. Resolve per `JIT-004` (explicit session imports → locked packages → approved runtime/std symbols; ties are hard errors). Apply §6.2 bundle admission to every reached bundle entry (including init, drop glue, callbacks, and retained dispatch targets) and fix required containment adapters in the link plan.
3. **Isolate.** Lease a clean bare JITDylib (`LLVMOrcExecutionSessionCreateBareJITDylib`). Namespace symbols by session, unit, and version. Install resolved external addresses via `LLVMOrcAbsoluteSymbols` only in that lease. Bind replaceable calls to stable dispatch stubs.
4. **Materialize.** On JITLink targets, use `LLVMOrcJITDylibCreateResourceTracker` and `LLVMOrcLLJITAddObjectFileWithRT`. On Windows, use the custom PE materializer (§4.2) honoring the same unit contract.
5. **Force readiness.** Lookup every required export, initializer, drop thunk, and cross-unit dependency via `LLVMOrcExecutionSessionLookup` against the candidate namespace and require Ready.
6. **Validate.** Confirm relocation completion, RX permissions, icache coherence, live unwind and debug registrations, complete pins, and final budget reconciliation (`RUN-010`). Reject unstageable constructor-bearing native DSOs before publication.
7. **Publish once.** Recheck base revision and commit with one non-failing snapshot swap (no allocations, foreign calls, or user destructors).
8. **Execute once.** Enter the synthesized cell root. Each successful initializer commits its slot at the statement's replacement point.

**Abort before publication.** Cancel/finish pending materializations, remove candidate debug hooks and explicit trackers, clear the lease (`LLVMOrcJITDylibClear`), finish provider cleanup, and release pins in reverse dependency order. The prior catalog, slots, dispatch, task queue, and user effects remain untouched. An unprovable removal or dangling registration is terminal.

### 3.3 Retirement

On replacement, bar new direct entrants to the old body. Acquire its execution pin before entering it and release the pin in a surviving caller/trampoline after the last normal return or unwind step that can inspect the old PC (never free code in its own epilogue or landing pad). Retain retired units while any pin remains (active frames, suspended stacks, closures, version-specific drop glue, callbacks, debugger reads, unwind walks, checkpoints); reclaim at the first quiescent executor point by removing debug mappings, unregistering unwind data, and releasing executable pages. Enforce `RUN-010`'s 512 MiB `jit-bytes` budget against actual page-rounded mapped ranges.

## 4. Platform materialization

Select the provider by output target and probe it in a disposable child of the actual kernel executable under its shipped signing profile. Never silently fall back to weaker permissions or another loader.

| Target | Triple | Required provider | Required proof |
|---|---|---|---|
| `darwin_aarch64` | `aarch64-apple-darwin` | LLJIT + JITLink | Release-signed binary with effective `com.apple.security.cs.allow-jit`, `MAP_JIT` / write protection, icache sync, compact unwind or registered DWARF FDEs, LSDA, debug map lookup. |
| `linux_x86_64` | `x86_64-unknown-linux-gnu` | LLJIT + JITLink | Writable staging → RX text, RO constants/EH, NX mutable data, multiple FDEs registered and removed with the actual linked unwinder. |
| `linux_aarch64` | `aarch64-unknown-linux-gnu` | LLJIT + JITLink | Same ELF proof plus AArch64 icache coherence across publish/retire/reuse cycles. |
| `windows_x86_64` | `x86_64-w64-windows-gnu` | Embedded-`lld` entryless PE | Table-based SEH (`__C_specific_handler` from pinned Windows SDK, zero unintended VC++ redistributable imports), verified PE import directory, resolved unwind handler reference, filtered catch + cleanup on main and fiber stacks, clean `FreeLibrary` unload. |
| `windows_aarch64` | `aarch64-pc-windows-msvc` | Embedded-`lld` entryless PE | Same PE provider, packed and full ARM64 unwind encodings, `__C_specific_handler` resolution and PE import check, filtered catch + cleanup on main and fiber stacks, clean unload. |

### 4.1 Mach-O and ELF

Create the JITLink layer explicitly (`LLVMOrcCreateObjectLinkingLayerWithInProcessMemoryManager`). Verify the registration owner in LLVM 22.1.6's `LLJIT.cpp` and `RegisterEHFrames.cpp` so frames are registered once with the exact unwinder handling `_Unwind_RaiseException` and unregistered on tracker removal while bytes remain mapped. On Darwin, ad hoc signing earns no release verdict; verify `com.apple.security.cs.allow-jit` and JITLink's actual allocator under Hardened Runtime. On Linux, test multiple functions per object and never resolve an unwinder from a host toolchain.

### 4.2 Windows x64 and ARM64 through one PE materializer

In LLVM 22.1.6, COFF JITLink supports only AMD64 and `RuntimeDyldCOFFAArch64::registerEHFrames` is a no-op. Both Windows architectures therefore share one custom ORC materializer (`LLVMOrcCreateCustomMaterializationUnit` + `LLVMOrcJITDylibDefine`):

1. Link an entryless DLL (`/DLL`, `/NOENTRY`, zero entry-point RVA, empty TLS callback list, no RWX sections) for the exact target triple using [LldDriver.with](../../src/compiler/LldDriver.with).
2. Resolve `__C_specific_handler` from a verified import library in the pinned Windows SDK (never assuming an installed Visual C++ redistributable). Inspect the final PE import directory and reject any unintended runtime dependency.
3. Resolve With edges through typed local thunks and a non-executable import table populated from the checked link plan before publication; emit direct intra-unit calls.
4. Load from a private absolute path via restricted `LoadLibraryExW`, verify image base, exports, permissions, and `RtlLookupFunctionEntry` (including that the handler reference in emitted unwind data resolves properly). Do not call `RtlAddFunctionTable` on OS-loaded PE images.
5. Report `NotifyResolved` then `NotifyEmitted` only after validation passes. At quiescent retirement, clear ORC definitions, release debug hooks, call `FreeLibrary`, confirm the mapping is gone, and remove private files.

## 5. The compiler contract

### 5.1 What MIR records

Sema supplies call identity, parameter modes, captures, effects, and foreign boundary facts. Keep `may_suspend` distinct from session-exit reachability. Replaceable session definitions cannot inherit a `nounwind` guarantee from their current body.

MIR records a cleanup-state ID at every operation that can transfer control (calls, checked arithmetic, indexing, unwrap, panic, conversions, recoverable allocation helpers, loop/entry polls, await, drop glue, closures, trait dispatch, runtime intrinsics) **and at every ordinary cleanup action (`Drop`, `defer`, replacement drop) executed on normal scope exit**. Split operations that fail midway at each ownership transition. Disarm each cleanup obligation *before* entering its action so a panic inside a normal-exit `Drop`/`defer` continues with the remaining obligations and never repeats the failed action.

**Interrupt-checkpoint safety (Law 14).** Before codegen emits any cooperative interrupt poll (including loop back-edges, function entries, and post-call sites), MIR must establish that the checkpoint is resource-safe: no manually managed native resource or partially acquired handle may be unguarded at the poll site, and the transition between successful acquisition and arming its cleanup must be indivisible with respect to interrupt delivery.

| Failure point | Required ownership disposition |
|---|---|
| Evaluating a later argument | Earlier owned temporaries stay on caller's plan; unperformed moves do not disarm sources. |
| Immediately after consuming transfer | Caller source is vacant; callee parameters are armed before its first poll. |
| Inside callee writing indirect/`sret` result | Callee owns initialized subobjects until commit; caller result is unwritten on failure. |
| After normal return | Arm the complete result before the next poll or throwing helper. |
| Partial aggregate initialization | Drop only constructed fields in reverse order; never run whole-value `Drop` on uninitialized storage. |
| `x = f(x)` / replacement drop | Prior move vacates old slot; new slot commits only when complete; a first panic while dropping the replaced value unwinds remaining live obligations cleanly. |
| Normal-exit `Drop` or `defer` | Disarm the entered action before calling it; on a first panic, unwind remaining live obligations without repeating the failed action. |
| Cleanup during active unwind | Disarm before entry; any panic while `unwind_active` is immediately fatal (`EXE-005`). Respect D72 (live zero) and D82 (vacated field does not disarm enclosing destructor). |

Validate both normal and exceptional successors before LLVM emission: one disposition per initialized owner on every path, no borrow outliving its source, no result use on failure, no double-consume, and no missing cleanup-state ID at any escaping instruction.

### 5.2 What LLVM emits

Keep `FnAbi` authoritative across declarations, calls, invokes, thunks, and returns. Use `invoke` wherever a local cleanup action or handler is required—including ordinary normal-exit cleanup calls (`Drop`, `defer`, replacement drops) whose exceptional successor continues to the remaining cleanup plan. Only proved non-escaping operations may carry `nounwind`.

- **Darwin and Linux (Itanium EH):** Use a With-owned personality and private exception class. Phase 1 checks class, active record, stack, and target boundary and matches only the owning With handler. Cleanup pads run the MIR plan and `resume`. Only the selected handler takes the payload and calls `_Unwind_DeleteException` once. No user code, allocation, or formatting inside the personality.
- **Windows x64 & ARM64 (SEH):** Emit table-based SEH with `__C_specific_handler`, a private noncontinuable `RaiseException` code, and an exact Phase 1 filter checking code, argument count, and active root/fiber/epoch so foreign exceptions, AVs, and stack overflows are never caught. Use `cleanuppad`/`cleanupret` and `catchswitch`/`catchpad`/`catchret` with `funclet` operand bundles.

## 6. Runtime and admission

### 6.1 Runtime, stacks, interrupts, and panic entry

Maintain a per-stack session execution context saved/restored across every fiber switch. It holds a root cookie, boundary chain, owned error payload, delivery epoch, active version pins, and **three independent state fields**:

| Field | Purpose |
|---|---|
| `cleanup_depth` | Counts active cleanup regions (`Drop`, `defer`, replacement cleanup, cancellation cleanup) to suppress cooperative interrupt delivery during fragile cleanup operations. A nonzero `cleanup_depth` alone **never** triggers double-panic termination. |
| `unwind_active` | True whenever structured logical unwinding is in progress on this path (panic unwind, delivered interrupt unwind, cancellation unwind, or resumed cleanup across a suspending `async scope` join). Remains true through suspending joins even while native EH depth is zero. |
| `containment_depth` | Counts active Tier C non-propagating engine boundaries in the dynamic chain (inherited by callbacks and re-entry). |

All recoverable panic sources converge on the shared guard at `with_panic_ref` before rendering, allocating, capturing a fiber failure, or entering a native unwinder:

| Priority at panic entry | Required transition |
|---|---|
| 1. Kernel already poisoned, invalid owner state, or corrupt runtime | Stop immediately (`RUN-009`). No scheduler, allocation, formatting, unwinder, or user code. |
| 2. `unwind_active == true` (panic during an existing logical unwind, including cancellation/interruption unwind or suspending join cleanup) | Double panic. Atomically poison and terminate immediately before any second native raise. |
| 3. `containment_depth > 0` (active Tier C boundary in dynamic chain, including callbacks and re-entry) | Contained panic (`RUN-011`). Poison and terminate immediately before any native raise or callback catch. |
| 4. Live participating root (`unwind_active == false`, `containment_depth == 0`) — covers ordinary execution and first panics during normal-exit `Drop`/`defer`/replacement drops | Set `unwind_active = true`, claim logical failure record, copy payload into owned storage, and begin native EH on this stack. |
| 5. Ordinary non-session code | Retain existing AOT behavior. Session code with a lost root terminates. |

**Interrupt delivery.** Control, Ctrl-C, and deadlines record a request for `(session, submission, epoch)` and wake waits. Checkpoints poll at MIR-verified safe points (runnable With entry after handoff, verified loop back-edges, suspend/resume, post-native return after arming, statement stops). Suppress delivery while `cleanup_depth > 0`, `unwind_active == true`, `containment_depth > 0`, or inside an indivisible acquisition→arming region; retain the pending request until the next safe checkpoint. Once unwinding starts, preserve its original reason.

**Suspending cleanup of an `async scope` (`ASY-005`).**
1. When the next cleanup action can suspend, MIR places a handler in the scope-owning frame with dependent locals, guards, and pins still live.
2. Transfer the payload to the logical failure record, finish the native catch, release the native exception envelope, and exit the landing pad/funclet (native EH depth returns to zero, while `unwind_active` remains `true`).
3. Cancel and join all tracked children (allowing park/resume). Keep borrowed referents alive until the last borrower finishes. Consume each child outcome once; normal child cancellation does not erase the parent's failure.
4. Discharge remaining local obligations; any panic here sees `unwind_active == true` and poisons immediately.
5. If an outer frame must continue unwinding, a private compiler-generated continuation starts a fresh native EH segment outside the completed handler's range carrying the same logical failure ID. Never switch fibers or park inside native EH.

### 6.2 Four-tier bundle admission

Verify base artifact integrity, target, interface, ABI, and imports first. Then classify each reached entry of a verified artifact by the first applicable tier:

| Tier | Required evidence | Action |
|---|---|---|
| **A · compatible cleanup proof** | Verified cleanup plan + compatible EH convention covering every escaping path, with live registrations before publication | Participate in ordinary native unwind. |
| **B · proven `nounwind`** | Proof that no failure can escape through any reachable path (imports, checks, callbacks, indirect edges, checkpoints) | Execute normally; reconcile ownership before delivering pending interrupts. |
| **C · contracted containment** | Native engine with a documented status channel for **every** supported failure, explicit terminal internal-failure terms, and mechanical §6.4 enforcement | Call through recorded adapter. Panic inside is terminal (`containment_depth > 0`); returned status is ordinary data until translated after closure. |
| **D · insufficient evidence** | No qualifying proof or enforceable contract | Reject entire candidate before publication, naming artifact, digest, export, target, dependency path, and failed check. |

LLVM `nounwind` attributes, symbol names, ABI matches, or unwind-section presence alone never grant Tier A or B. No `.wo` bundle is reclassified as C, and D282 prohibits rebuilding the corpus fleet.

### 6.3 Capability manifest

Extend `write_bundle_manifest` ([Compilation.with](../../src/compiler/Compilation.with)) and preserve the block in `run_wo_bundle_build_action` ([wo.with](../../build/wo.with)) and [EmbeddedBundles.with](../../src/compiler/EmbeddedBundles.with) without altering `.wi` semantics or corpus keys.

- `session-proof-version 1`
- `session-proof <entry-hex>\t<cleanup|nounwind|unproved>\t<itanium-v1|seh-v1|none>\t<dep-sha256>\t<proof-sha256|->` (ascending entry key order)
- `session-requires <entry-hex>\t<edge-key>\t<dep-kind>\t<contract-sha256>`
- `session-proof-sha <sha256>` (length-prefixed canonical digest over version, target, ABI, object/interface/fingerprint fields, and all proof/requirement rows)

Accept positive proofs only from verified producer provenance or independent trusted verification bound to exact object/interface digests and dependencies. Legacy manifests without a capability block grant no proof (evaluate C, then D; keep store read-only).

### 6.4 Mechanical containment and foreign callbacks

1. **Before entry:** Prove every panic path, callback, re-entry, and worker is covered; route all edges through the approved adapter; reject unguarded escapes under Tier D.
2. **Enter:** Push a containment boundary record (`containment_depth += 1`), block interrupt delivery, and propagate the marker into any callback trampoline before its first With instruction.
3. **While active:** Panic-entry guard (§6.1) terminates immediately on `containment_depth > 0` before any native raise or callback catch.
4. **Return:** Capture status/ownership, drain in-flight callbacks, pop only the matching boundary record (out-of-order pop poisons), and release pins from surviving code.
5. **After closure:** Release temporary native resources (e.g., via immediately armed lexical `defer`s in `regex_match_spans_at`) and translate documented error statuses into ordinary recoverable With panics.

For real C outside Tier C, pin an exact-ABI trampoline, never suspend a fiber with C frames on its stack, catch inside the callback root, and propagate through a contract-defined error return; never unwind through C frames or invent a sentinel.

### 6.5 Recording (`TT-030`)

Establish immutable submission, logical function, code version, invocation, owner, task, stack, event, parent, and branch identities from the first candidate. Record interrupt request vs. delivery, completed transfers, cleanup begin/end, join outcome transfer, retirement, and poison without allocating/formatting inside the unwinder.

## 7. GATE-A-4 executable proof

**Open.** Every row below runs natively at both `-O1` and release optimization in a hermetic battery. Synthetic-only IR, section inspection, ad hoc macOS signing, and cross-compiled-only results earn no pass.

### 7.1 Native matrix

| Target | Provider-specific native evidence | `-O1` | Release (`-O2`) |
|---|---|---|---|
| `darwin_aarch64` | Release-signed kernel with effective `com.apple.security.cs.allow-jit`, LLJIT/JITLink, protected writes, icache sync, unwind registration/removal, missing-entitlement child rejection | Pass (ad-hoc; release signing pending) | Pass (ad-hoc; release signing pending) |
| `linux_x86_64` | LLJIT/JITLink, RX text / NX data, multiple FDEs visible to linked unwinder and cleanly removed | Pass | Pass |
| `linux_aarch64` | Same ELF evidence + AArch64 icache coherence across publish/retire/reuse | Open (no native host) | Open (no native host) |
| `windows_x86_64` | `x86_64-w64-windows-gnu`, embedded-`lld` entryless PE, verified `__C_specific_handler` SDK provider, clean PE import directory (no unintended VC++ redistributable), resolved unwind handler reference, filtered catch + cleanup on main and fiber stacks, clean unload | Pass | Pass |
| `windows_aarch64` | `aarch64-pc-windows-msvc`, same PE provider + ARM64 packed/full unwind encodings, verified `__C_specific_handler` + PE imports + resolved unwind handler, filtered catch + cleanup on main and fiber stacks, clean unload | Open (no native host) | Open (no native host) |

### 7.2 Executable cases

| Case | Stimulus | Required observations |
|---|---|---|
| **A4-01 · materialize** | Resolve archive member, publish two units, call across trackers, retire and reuse symbol; hold/release version pin. | Expected value runs; unwind/debug registrations precede entry, outlive active frames, disappear on retirement; counts return to baseline. |
| **A4-02 · abort candidate** | Declaration + write followed by unresolved symbol, ambiguous import, denied mapping, or failed registration. | Named diagnostic; zero writes, constructors, tasks, slots, dispatch updates, or orphaned registrations; prior snapshot intact. |
| **A4-03 · real With cleanup** | Real `impl Drop` + two `defer`s in separately compiled helper; trigger runtime list bounds, overflow, unwrap, and explicit panic on main and fiber stacks. | Exact ordered trace (completed write → defer 2 → defer 1 → inner drop → file close → outer drop → root error); moved source, unwritten result, and `errdefer` emit nothing; next cell works. |
| **A4-04 · ownership edges & normal-exit cleanup panic** | Fail during later arg eval, after transfer before `sret` commit, during partial init, conditional move (D72/D82), **and first panic from `Drop`, `defer`, and replacement drop during normal scope exit**. | Exactly one drop per live obligation; entered failing destructor/defer is not repeated; remaining live obligations discharge cleanly; next cell works. |
| **A4-05 · delivery & checkpoint safety** | Request interrupt in tight loop, parked wait, statement stop, protected native call, stale post-completion, and during `regex_match_spans_at` span-copy loop. | Request vs. delivery distinct; no delivery during `cleanup_depth > 0`, `containment_depth > 0`, or indivisible acquisition→arming; zero leaked native handles; waits wake; next cell unaffected. |
| **A4-06 · suspending scope** | Panic and interrupt separately in parent whose tracked child borrows a local; force real park at join; nested scopes, child panic, sibling cancellation. | Native EH depth reaches 0 *before* cancel/park/resume; `unwind_active` stays true; borrower joins before referent drops; single logical failure ID; persistent task stays pending. |
| **A4-07 · double panic** | Trigger panic in `Drop` and `defer` while `unwind_active == true` (panic unwind, interrupt unwind, cancellation unwind, and resumed cleanup after suspending join). | Poison at panic entry; zero additional native raises; no remaining cleanup sentinel; nonzero exit; restart has fresh identity with no replay. |
| **A4-08 · proof production** | Fresh synthetic bundles with `cleanup`, `nounwind`, and `unproved` entries (including mixed bundle). | Deterministic manifest bytes; Tier A unwinds cleanly; Tier B executes normally; unproved takes C or D; existing ABI/interface/import checks run. |
| **A4-09 · containment** | Contracted engine panic directly, in callback, through nested re-entry, and with outer boundary still active. | Panic-entry guard poisons immediately; zero native raises for that panic; no callback catch or later user code. |
| **A4-10 · status return** | Normal match, [behav_regex_engine_error_is_loud.with](../../test/behavior/behav_regex_engine_error_is_loud.with), and synthetic Tier C error status. | Boundary closes and native handles free before facade panic; `RuntimePanic` recovers cleanly; next cell works. |
| **A4-11 · reject** | Legacy missing proof, changed dependency, unknown schema, duplicate/partial/tampered rows, missing Tier C prerequisite, unwind-tables-only object. | Tier D names artifact and failed check before any effect; store hashes unchanged; verified legacy object meeting C is admitted. |
| **A4-12 · lifetime & isolation** | Non-contained C callback status handoff, terminal crash, foreign exception/wrong epoch, retirement with parked stack/closure/debugger/callback/checkpoint pin, budget rejection. | Foreign exceptions never become With panics; every pin blocks reclamation until released; second kernel stays healthy. |

### 7.3 Verdict contract

Maintain a versioned case inventory keyed by case/variant, kernel/runtime digests, compiler/SDK identity, target, optimization, signing profile, and provider. Record expected vs. observed ordered actions, failure ID, native depth/raise counts, owner/allocation balance, pin/mapping counts, PE import audit (on Windows), exit reason, and subsequent-cell or restart result. All five targets at `-O1` and release are conjunctive. `GATE-A-5` additionally requires [TestAgreement](017-test-foundations.md) with zero loss of evaluator coverage.
