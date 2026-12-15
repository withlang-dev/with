# With Jupyter Engine
## Architecture, semantics, protocols, debugging and verification

**Status** — The distinction between document source and session replacement is settled. [D285](../meetings/2026-12-13-D285-session-unwinding.md) settles structured session unwinding and bundle admission (v7.109). [D286](../meetings/2026-12-14-D286-interactive-session-semantics.md) blesses the remaining interactive language clauses in §2.1 (v7.110). [GATE-A-4](../completed/017-orc-session-unwind.md#7-gate-a-4-executable-proof) software implementation is complete and verified on `darwin_aarch64`, `linux_x86_64`, and `windows_x86_64` (remaining hardware/release-signing checks tracked in #3992). Implementation is tracked in #3994–#4001.

**Baseline** — With `5c34a825e` (December 12, 2026), language specification v7.108.

The kernel owns a single execution session. Its public contracts are the Jupyter protocol, the kernel CLI, the With declarations in §8 and the observable behaviour below. Rule IDs identify conformance cases. MUST indicates a requirement, SHOULD a default and MAY an option.

---

## 1. Product contract and architectural boundary

**ENG-001 — Mission.** A Jupyter frontend MUST be able to submit independent With cells to one persistent native-code session; retain owned values, types, functions, imports, and scheduler state between executions; interact with native C libraries; receive precise protocol-compatible outputs and diagnostics; interrupt supported running computations; and inspect the session's submission history and debugger state. Executing cell N MUST NOT reexecute earlier cells implicitly.

**ENG-002 — One engine.** Each kernel runs a single `SessionEngine`. Frontends own documents, cell boundaries and file operations. The adapter owns the wire protocol, message routing and installation. The engine owns parsing, resolution, ownership checks, compilation, ORC materialization, scheduling, persistent bindings, diagnostics and inspection.

**ENG-003 — One session per process.** A kernel process creates exactly one session in its lifetime. A manager starts one kernel per independent interactive session. Several clients may attach to the same kernel and share that session. Restart ends the old process and launches a new one with a fresh identity. The manager retains the document and reports lost state. Execution resumes on an explicit request.

**ENG-004 — Supported platforms.** The acceptance matrix includes macOS arm64, Linux, and Windows on the architectures distributed as supported. Every claimed platform MUST pass hermetic battery checks (native JIT, structured session unwind, networking, pure-With protocol, and `libzmq` fetched via `with get`) and `uat/` interoperability checks (real JupyterLab, SQLite, and raylib); unsupported OS/ABI combinations fail with a named, actionable diagnostic. A platform cannot be advertised solely because a build succeeds.

**ENG-005 — Separation of concerns.** No notebook cell logic belongs in the ZMTP transport. No Jupyter message framing belongs in the compiler. No language semantics may depend on a particular GUI frontend, notebook location, or editor cell ID.

### 1.1 Required modules and dependencies

```text
JupyterLab / notebook frontend
             |
     Jupyter Protocol 5.5
             |
      Kernel protocol host
      /        |         \
  ZMTP/I-O  Semantic      Display + debugger/DAP adapter
             requests               |
                \                 /
                  SessionEngine
            /       |        \
      Frontend/   Ownership/   Scheduler + session-frame store
      compiler    source map          |
            \        |              /
                LLVM ORC JIT
             /       |       \
        With runtime  C/Clang  Native libraries
                  |
       Submission & version ledger (TT-030)
```

**ENG-006 — Dependency inventory at the baseline.** Each row separates existing pieces from the work the kernel requires.

| Area | Available on main | Kernel work |
|---|---|---|
| Compiler and runtime | Parser, Sema, MIR, LLVM code generation, C imports, scheduler and drop machinery. The REPL in `src/main.with` rebuilds accumulated source. | Persistent catalog and slots, LLVM ORC bridge, version dispatch, native unwind through JIT frames, cooperative interrupt checkpoints, source maps and pause points |
| Networking | `std.net` has loopback listen, TCP connect, timeouts, byte-slice send and `List[u8]` receive. Empty receive conflates outcomes. | Distinct EOF/error/readiness results, wakeable polling, multipart framing and pure-With ZMTP |
| Authentication and encoding | SHA-256 and internal incremental HMAC-SHA256 in `std.crypto`, a public HMAC known-answer test, and `std.encoding.base64` | A byte-oriented frame signing API, fixed-length digest comparison and authenticated Jupyter envelopes |
| JSON | D284 `std.json` supplies `Json` including `Exact`, typed readers and fallible writers. | Typed protocol records, extension-field preservation, limits and wire fixtures |
| Presentation | `std.traits.Display.to_str`, `Debug.debug_str`, structural records and field reflection | `Present`, MIME output routing and read-only previews |
| Integration | Existing CLI, diagnostic and test infrastructure | Kernel entry points, discovery and installation, DAP adapter, With client and interoperability suite |

**ENG-007 — Clients.** The kernel, `with repl`, `with notebook` and one-liners share the engine. Editor integrations use the same analysis and submit interactive cells through the kernel. `%get` is a strict 1:1 passthrough to `with get`.

## 2. Decisions and normative language clauses

### 2.1 Specification placement

1. **Persistent locals — ruled in v7.110 ([D286](../meetings/2026-12-14-D286-interactive-session-semantics.md)), [§29.15](../spec/029_lexical-and-binding-rules.md#2915-scripts-top-level-statements) and [§9.1c](../spec/009_functions.md#91c-global-declarations).** An interactive submission executes in a persistent frame. Its top-level bindings are locals with ordinary move, initialization and destruction rules. Imported module globals retain D52. A helper captures a frame local under D184 and OWN-005.
2. **Structured unwind — ruled in v7.109.** [§10.10](../spec/010_errors.md#1010-structured-session-unwinding) governs native unwinding within a participating With stack, including normal-exit `Drop`/`defer` panics and terminal double-panic behavior. Cooperative checkpoints deliver interrupts where MIR proves checkpoint safety. One MIR cleanup plan preserves completed effects and destroys live temporaries in reverse order. §§14.7 and 14.9 govern cancellation and joins. [§18.5c](../toolchain/bundles-and-interfaces.md#session-admission) governs bundle admission.
3. **Interactive rebinding — ruled in v7.110 ([D286](../meetings/2026-12-14-D286-interactive-session-semantics.md)), [§29.8](../spec/029_lexical-and-binding-rules.md#298-no-shadowing) and [§29.15](../spec/029_lexical-and-binding-rules.md#2915-scripts-top-level-statements).** A later submission may replace a top-level binding by a fresh declaration. The initializer sees the previous binding. The new generation becomes visible after successful initialization. Each individual `let` is immutable. Within a submission, ordinary §29.8 applies. Script bindings keep §29.8 and §29.15 (D184, D220) unchanged.
4. **Versioned calls — ruled in v7.110 ([D286](../meetings/2026-12-14-D286-interactive-session-semantics.md)), [§9.1](../spec/009_functions.md#91-functions) and [§9.3a](../spec/009_functions.md#93a-methods-as-values).** Calls and stored safe function values crossing a replaceable session boundary follow same-ABI replacements. An active frame finishes its original version. A changed signature creates a new binding for subsequent compilation and preserves pinned callers of the earlier signature (DEF-003).

**Document and session.** Editing a declaration and submitting it again replaces a session definition. Two declarations present together in the source are checked together. For example, `let a = 10` followed by `let a = 30` is a duplicate in a script, even across a cell marker. The consuming rebind `let a = a + 20` remains legal under §29.8. Ordinary scripts retain ordinary function resolution. Versioned dispatch belongs to the session.

**One-way script guarantee.** For a With script that passes **Restart and Run All**, ordinary `with run` on the same program with the same project, inputs and environment produces the same explicit output and effects. Automatic presentation of a final expression belongs to the interactive client. It must preserve the script’s observable effects, including evaluation count, writes and resource lifetimes. The converse is false. A script may hold a view across a marker while OWN-004 ends the view at a submission boundary. Both contexts support top-level `.await`.

### 2.2 Architecture decisions

| ID | Decision | Governing laws and tests |
|---|---|---|
| DEC-01 | Compile/link errors have zero user-visible execution effect. A runtime panic or interrupt unwinds cleanly via structured session unwinding and does **not** roll back completed effects. | **Law 7** (*"did I make the success condition true by doing the work, or by redefining it?"*): Arbitrary in-process native side effects cannot be transacted; promising fake rollback would fabricate a guarantee. **Law 5** (*"does this operation create an owner the type system does not know about?"*): Preserving completed moves/drops keeps ownership tracking truthful. |
| DEC-02 | Top-level session bindings are **session-frame locals** (not module globals, preserving D52 intact for module globals), and top-level `let`/`var` rebinding is by name, not by notebook-file cell ID. | **Law 5** (*"does this operation create an owner the type system does not know about?"*): Modeling cell bindings as session-frame locals preserves exact single-owner move/drop rules without breaking D52 for module globals. **Law 1** (*"does this make the programmer state something the compiler can establish, or something with no consequence?"*): Notebook JSON cell IDs are unstable frontend metadata, never language identity. |
| DEC-03 | Incompatible type redefinition is rejected while live values or ABI dependents exist; never silently drop transitive session bindings. | **Law 5** (*"does this operation create an owner the type system does not know about?"*): Silently dropping or reinterpreting live values violates ownership and type-representation safety. **Law 7** (*"did I make the success condition true by doing the work, or by redefining it?"*): Failing with the exact dependency chain beats destructive workarounds. |
| DEC-04 | Same-ABI function replacement uses stable versioned dispatch at `-O1` and release optimization; stored safe function values follow the replacement. `std` and package bundles stay direct-called unless redefined in the session. Changing a function's signature is a **redefinition** replacing the name in session scope (no overload sets); live/earlier callers keep their pinned old version and the kernel reports which earlier functions still call the old signature. | **Law 3** (*"if deleting this downstream code could change which programs are accepted, the boundary is wrong."*): Sema owns the versioned declaration/indirection contract; codegen materializes it identically across optimization levels without inventing overload resolution. **Law 6** (*"is the programmer promising something to a reader who cannot see the body? Then spell it. Otherwise never."*): The signature remains the ABI contract; changing it replaces the binding rather than silently overloading. |
| DEC-05 | D285 uses native EH on each participating stack and one MIR cleanup plan. A first panic during normal scope exit (including in `Drop` or `defer`) unwinds normally; a panic while unwinding is already in progress, a panic inside containment, loss of trustworthy ownership state, and a C crash end the kernel. | **Law 9** (*"is this route still the unique way to say something, or a habit?"*) One cleanup path handles With frames. **Law 7** (*"did I make the success condition true by doing the work, or by redefining it?"*) Process termination exposes the loss of native state. |
| DEC-06 | The persistent session compiler is versioned; compilation and introspection operate on coherent immutable snapshots. | **Law 3** (*"if deleting this downstream code could change which programs are accepted, the boundary is wrong."*): Single-owner immutable snapshots keep Sema, MIR, codegen, and read-only inspection consistent without re-deriving facts. |
| DEC-07 | Each session has its own kernel process. The manager replaces a failed process. | **Law 4** (*"what happens if this inference is wrong?"*) Sharing a process could couple globals and misroute captured output. **Law 14** (*"What can the caller observe, rely on, or still do before and after? For every difference, where did the program authorize it?"*) Restart targets one session. Other kernels continue. External effects already performed remain observable. |
| DEC-08 | Superseded JIT code uses **pin-counted retention**: retain while any active stack frame, closure, or C callback pins it, and reclaim once pins drop to zero. | **Law 5** (*"does this operation create an owner the type system does not know about?"*): Pin counts track every live reference so reachable code is never freed prematurely and unreferenced code is never leaked by default (mission: leaking is a defect). |
| DEC-09 | v0.17 records dynamic statement visits, restores execution state for reverse stepping and supports live execution from an earlier stop. | **Law 7** (*"did I make the success condition true by doing the work, or by redefining it?"*) Restored values and continued execution prove a real rewind. **Law 14** (*"What can the caller observe, rely on, or still do before and after? For every difference, where did the program authorize it?"*) Inspection reads history. Resume Here authorizes the program to run again, including its external effects. |
| DEC-10 | `%get` remains explicit and is defined as a strict 1:1 passthrough to `with get` (handling version pins, offline safety, and header-vs-package name mismatches). | **Law 1** (*"does this make the programmer state something the compiler can establish, or something with no consequence?"*): Package source, version pin, and network fetch are real choices with consequences, so spelling `%get` is a guardrail, not ceremony. **Law 9** (*"is this route still the unique way to say something, or a habit?"*): Strict 1:1 passthrough guarantees one package model, never a second one. |
| DEC-11 | `Present` provides an automatic `text/plain` fallback from `Display` (and `Debug` otherwise) so users never have to implement two traits. | **Law 1** (*"does this make the programmer state something the compiler can establish, or something with no consequence?"*): If a type already implements `Display` or `Debug`, the compiler already knows how to render `text/plain`. **Law 9** (*"is this route still the unique way to say something, or a habit?"*): Reuses `std.traits.Display` rather than duplicating plain-text formatting. |
| DEC-12 | `with kernel install`, `with kernel install --check`, and `with kernel status` are Python-free. Conformance splits cleanly under D171: hermetic With-native wire/protocol tests (plus `libzmq` fetched via `with get`, never host-installed) run in the **battery**; real Python/JupyterLab interoperability tests run in **`uat/`**. | **Law 8** (*"does carrying this remove an environmental dependency from an ordinary build, or does it just add a tool?"*): Keeps the compiler battery 100% hermetic and free of host Python or host-installed `libzmq`, while `uat/` validates real external frontends (D171). **Law 10** (*"what program would fail if this rule were quietly lost? If there is none, write it before the rule lands."*): Both battery tests and `uat/` scenarios fail loudly if wire protocol or frontend interop regresses. |
| DEC-13 | Protocol 5.5 features are advertised only if implemented and exercised end-to-end; all JIT/redefinition conformance runs at `-O1` and release optimization (never `-O0`). | **Law 7** (*"did I make the success condition true by doing the work, or by redefining it?"*): No `-O0` to go green, and never advertise unimplemented debugger, comm, or subshell capabilities. |

**ENG-008 — Change control.** A decision change MUST update: this normative text, the session API schema, associated golden test fixtures, affected UAT, and downstream consumers in the same change set or a coordinated versioned transition. Independent agents MUST NOT silently redefine these choices.

## 3. Terminology, state, identities, and lifecycle

**SES-001 — Session.** The process owns one `session_id`, compiler catalog, C import state, project root, session frame, scheduler, source ledger, JIT trackers, execution counter, output router and diagnostic history. A manager identifies replies by kernel instance and request. Late replies from a replaced kernel cannot enter its successor.

**SES-002 — Submission.** A submission is one complete source string delivered for evaluation. In Jupyter it comes from an `execute_request`. Its internal `submission_id` is unique and independent of notebook cell IDs or execution counters. The source is immutable after acceptance and is retained for source maps and debugging until no debugger/history references remain.

**SES-003 — Execution count.** The Jupyter prompt counter increments exactly for executed requests that store history, following the protocol's `store_history` rules; `silent=true` forces `store_history=false`. Failures of counted requests still receive their count. A `submission_id`, Jupyter execution count, and notebook-file `cell.id` are three different identifiers. No state rebinding may depend on equality of these identifiers.

**SES-004 — Binding identity.** `(session_id, logical_name, generation)` identifies a persistent session-frame local binding version. The public name resolves to the latest valid generation. `let` is immutable within ordinary program execution but may be explicitly replaced by a subsequent top-level declaration; `var` permits in-place mutation under existing language rules. Moved/uninitialized and dropped states are tracked without inventing sentinel values. Ordinary module globals declared inside imported modules remain subject to D52 (never moved out).

**SES-005 — Declaration identity.** A function's ABI identity includes resolved parameters, return type, calling convention, ABI attributes, generics/specialization, and compiler-required layout details. A nominal type identity includes its definition version, even if a new version happens to have the same field layout. Trait/impl changes have versioned dependent catalogs.

**SES-006 — Source location.** Every diagnostic references `submission_id`, optional Jupyter execution number, original source line/column, compiler phase, and ownership provenance. User-facing cross-cell diagnostics say e.g. `value moved in cell [2], line 1` or `view ended with cell [2]`, not raw synthesized function names.

**SES-007 — Session states.** Startup leads to ready. Executing may pause and resume. A healthy execution finishes ready. Closing drains resources and exits. Poisoning is terminal and leads directly to process exit (RUN-009).

**SES-008 — Single writer.** Compiler publication, session-frame local mutations, scheduler advancement, and cell execution have one serialized session executor. At most one With cell body is running in the process-main-thread executor at a time. Network/heartbeat/control threads MAY collect, authenticate, queue, and service read-only requests but MUST NOT mutate user-owned values directly.

### 3.1 Submission lifecycle and atomicity

**EXE-001** Each source submission follows:

```text
received → queued → parse → resolve/check → lower → materialize
      → publish declarations → execute statements → finalize output
```

The compiler MUST check against one coherent snapshot of the currently published catalog together with candidate declarations from the submission. Materialization may allocate *unpublished* JIT resources. Before publication, failure MUST release candidate resources and leave all user-visible compiler/session state unchanged, apart from diagnostic/history records.

**EXE-002 — Compile-phase failure.** If parsing, resolution, ownership validation, code generation, native-symbol resolution, or JIT materialization fails, the submission executes **no user statements**, publishes no declarations or slots, and schedules no user tasks. A cache may change internally, but not observable source semantics.

**EXE-003 — Publish and execute.** Once the complete submission has compiled and linked, declarations are published together. Executable top-level statements then run **in source order**, exactly once. Successful earlier statements remain effective if a later statement fails. There is no cell-wide runtime rollback guarantee.

**EXE-004 — Error recovery.** A supported With panic, checked runtime error, or cooperative interruption triggers **structured session unwinding** through current With frames; drops owned live stack values in reverse construction order; releases cell-local views; records a structured error; and returns to `ready` **only** if owner tracking and runtime invariants remain consistent. Already-completed moves, mutations, drops, file/network writes, and native side effects remain.

**EXE-005 — Double panic and ownership loss.** A first panic during normal scope exit—including from `Drop`, `defer`, or a replacement drop—begins structured session unwinding, disarms the entered action so it is never repeated, and discharges remaining live ownership obligations. A panic raised while structured unwinding is already in progress (including cancellation unwinding, interruption unwinding, or cleanup suspended to join child tasks), or any loss of trustworthy ownership state, poisons and terminates the kernel immediately at panic entry before a nested unwind can begin. Follow RUN-009 without further user code.

**EXE-006 — Statement failure ordering.** A failing initializer does not publish its incomplete new slot. However, side effects or moves it already performed on existing values remain, consistently with ordinary runtime failure. A succeeding initializer may replace an old value only after the new value is fully constructed and the replacement point is reached.

### 3.2 Session-frame locals, moves, and views

**OWN-001** Top-level `let`/`var` declarations in a session introduce persistent **session-frame local** slots (not module globals; D52 remains intact for module globals). Read/move/assign/drop follow the same ownership rules as equivalent function-local operations. The session preserves ownership and move provenance between submissions.

**OWN-002 — Rebinding.** A repeated top-level name is an explicit rebind of that *name*. It does not implicitly erase other bindings that appeared in the same notebook editor cell previously. An initializer is evaluated to a temporary owned result; then the slot replacement and old-value drop occur exactly once under the language's drop semantics. If a rebind requires changing a slot's static type while compiled dependents exist, reject with the complete known dependency chain rather than reinterpret old code.

**OWN-003 — Rebind corner cases.** For `x = f(x)` and similar self-referential initializers, reads of an existing live `x` use its current value and obey its existing ownership rules. A move of `x` may leave the old slot empty before `f` finishes. If `f` fails, that move is **not** reversed. No old value may be dropped twice. This rule takes precedence over any informal expectation that failed rebinds always preserve the previous value.

**OWN-004 — Views.** Cell-top-level views are lexical to the submission. They MUST NOT escape to session-frame locals, closures, or persistent tasks unless an existing language rule proves an independently owned representation. Later access produces a precise `view ended with cell [N]` diagnostic. The script top level counts as one submission for this purpose.

**OWN-005 — Static dependencies on captured bindings.** A helper that names a frame local observes it or mutates a mutable binding. It cannot consume it (D184). Sema records the slot, settled type, required access and source location of each capture, including transitive calls. It checks the proposed catalog before publication. A live dependency includes a published function or any still-callable version retained by a caller, stored handle, suspended task, live frame or callback.

- A move, retype, or change of mutability that invalidates a required access is a compile error. This includes a move inside a replacement initializer. The diagnostic names the binding, the offending operation and a path to each blocking function with submission and line. The entire submission fails before effects.
- A compatible replacement preserves the logical slot. Future calls see its new generation. Ordinary conflicting views still block replacement. Replacing the last dependent function removes its edge once every retained version using the slot has retired.
- A newly published helper can reference a slot initialized later in that submission. Sema rejects calls or escapes before definite initialization. After a failed initializer the next compilation sees the slot’s actual state. A helper whose prerequisites were left uninitialized stays unavailable until they are established. No published callable may outlive a required slot’s validity.
- Sema rechecks affected callers when replacing a body adds capture requirements. A change that would invalidate a callable or suspended use is rejected with its dependency path. The JIT consumes the checked slot accesses. Ownership errors are compile diagnostics.

**OWN-006 — Drops and reset.** Normal rebinding drops the previous live value in the named slot exactly once. A healthy `%reset` drains tasks, retires definitions, drops locals and clears interactive bindings and history in the same session. The project manifest and native process state persist. Restart replaces the entire kernel process.

### 3.3 Functions and type redefinition

**DEF-001 — Same-ABI function.** Redefining an identical fully resolved function identity creates an immutable implementation version and updates one stable dispatch entry atomically. Future calls through safe With handles—including stored function values and old compiled callers—use the latest body. An active frame finishes on the body it entered.

**DEF-002 — Stable boundary.** Calls crossing replaceable session-defined function boundaries MUST use indirection. Cross-version inlining or devirtualization is forbidden where it would change the above semantics at `-O1` or release optimization. Internal helpers within one immutable version MAY be optimized freely, and `std` / package bundles remain direct-called unless explicitly redefined in the session.

**DEF-003 — Changed signature (redefinition, no overloading).** With does not have ad-hoc function overloading. Defining a function with the same name and a differing signature is a **redefinition** that replaces the name in session scope for all subsequent submissions. Live and earlier compiled callers keep their pinned old version (with its original ABI); they are not silently retargeted to the incompatible signature. On publication, the kernel MUST report which earlier functions still call the old signature so the user can see stale call sites explicitly.

**DEF-004 — Escaped function pointers.** Safe With function values are stable versioned handles. A raw C function pointer requires an exact-ABI trampoline or explicit unsafe pinning. Registered callbacks cannot be revoked or rebound in a way that leaves C with a dangling pointer. Never propagate a With panic through an unsupported C ABI frame.

**DEF-005 — Type redefinition.** A new `type` declaration creates a new nominal version. Before publishing, analyze live transitive dependents, including containers, closures, active frames, suspended tasks, registered callback contexts, exported native handles, and ABI-bound function values. If incompatible live dependents exist, **reject** and show root bindings plus paths. Do not automatically destroy user data.

**DEF-006 — Stale code.** If no live/ABI blockers exist, publish the new type and mark older dependent compiled code as stale. A stale invocation fails with a targeted version error, not a reinterpretation of bytes. Traits/impls must invalidate dependent caches, and changes with live ABI-incompatible dispatch state are rejected. `const` replacement creates a new version; older compiled code retains captured constant values.

**DEF-007 — Completeness of dependency tracking.** If a dependency cannot be proven absent because opaque native code may retain an address or callback, conservatively block unsafe replacement or pin the old version through a deliberately unsafe API. Missing dependence information MUST NOT be interpreted as no dependency.

### 3.4 Tasks and top-level await

**ASY-001** A submission using top-level `.await` lowers to an async cell and is driven to completion by the With fiber scheduler. Owned persistent `Task` values may survive between submissions. The scheduler runs With user code only while a cell is executing or an explicitly defined debug/control operation is driving it; no invisible background advancement of With fibers between cells.

**ASY-002** Task ownership, cancellation, and drop follow the core language's contracts. Interrupting the active async cell cancels/unwinds its *active execution context*; independently owned persistent tasks remain pending unless explicitly consumed or canceled. No suspended task may retain a view into a completed cell.

**ASY-003** The scheduler MUST be fair among runnable fibers and avoid unbounded starvation, but external event readiness and OS timing are not deterministic. A cell awaiting input or I/O MUST remain interruptible at its With suspension point even if a native blocking call itself cannot be interrupted.

**ASY-004** Main-thread code MUST NOT synchronously wait on a control/I/O worker whose completion requires the main-thread executor. Such cycles are diagnosed as unsupported deadlock-risk conditions, not silently blocked.

**ASY-005 — Suspending cleanup.** End native EH on the owning stack before cancelling or joining tracked children during `async scope` cleanup. Preserve the owned reason, `unwind_active`, remaining MIR actions, live referents and pins through suspension. Join every child before releasing its borrowed referents. Resume the same logical failure once. A child transfers an owned outcome after ending its own unwind. No switch occurs inside a landing pad, funclet or unwinder.


## 4. Persistent LLVM ORC JIT and native-code lifecycle

**JIT-001 — Persistent context.** A session uses one persistent logical compiler and an ORC execution context for all its submissions. Declarations join the session's versioned catalog; executable top-level statements become uniquely named synthesized cell functions that run once. Separate sessions MUST NOT share mutable compilation state, symbol catalogs, or session-frame locals.

**JIT-002 — Version bookkeeping.** Each materialized compilation unit has a unique version ID, ORC resource tracker, symbol/export list, imported-native dependency set, debug registrations, executable bytes, explicit pin count and pin reasons, and state (`candidate`, `published`, `retired`, `retained`). Publication is all-or-nothing at the catalog boundary.

**JIT-003 — Pin-counted reclamation.** Superseded JIT code uses **pin-counted retention**: a compilation unit MUST be retained while any active stack frame, task continuation, closure, safe function handle, C callback trampoline, or active debugger reference pins it, and MUST be reclaimed promptly once its pin count drops to zero. Code MUST NOT be retained indefinitely by default once unpinned. Retention MUST be observable, have configurable memory limits, and fail with a named resource-limit error rather than crash or silently evict pinned code.

**JIT-004 — Native resolution.** Resolve symbols in deterministic order: explicitly imported session bindings → explicit locked package dependencies → With runtime/standard symbols. Ambiguity at the same priority is a hard link error. Do not accidentally import symbols from an unrelated module merely because they are already loaded in the process.

**JIT-005 — Archives/frameworks.** ORC MUST resolve dynamic shared libraries, static archives, platform frameworks, relocation requirements, and transitive dependencies through explicit target/lockfile metadata. Error messages identify the missing symbol, object/library, target, and import that required it. UATs MUST exercise `sqlite3` and `raylib`, including static archives and macOS frameworks as applicable.

**JIT-006 — C bridge.** The kernel owns its Clang parser, C migration state, header paths and `contract` / `facts` registrations for its lifetime. Imports use the session’s project root and locked target. The persistent process can reuse its own parsed headers.

**JIT-007 — Native-library lifetime.** A native library or callback remains pinned while live values, code, tasks, and registered callbacks depend on it. If a C API cannot unregister a callback safely, keep the corresponding code and trampoline pinned until kernel-process exit, report it, and prevent unsafe hot-replacement.

**JIT-008 — Platform JIT validity.** Use LLVM ORC LLJIT/JITLink on macOS and Linux. Require the release-signed macOS arm64 kernel with effective `com.apple.security.cs.allow-jit`. Windows x64 (`x86_64-w64-windows-gnu`) and ARM64 (`aarch64-pc-windows-msvc`) share one custom ORC materializer using embedded `lld` to link an entryless PE image with table-based SEH (`__C_specific_handler` resolved from the pinned Windows SDK). Windows owns mapping, unwind registration and unload. Exercise executable-memory permissions, code signing, allocator protections, relocation, write/execute transitions, unwind and debug registration and retirement. `with kernel status` must show actionable capability failures.

**JIT-009 — Structured session unwinding.** Native EH reaches one MIR cleanup plan for supported panic (including a first panic during normal-exit `Drop`/`defer`) and delivered interruption within each participating With stack. MIR must establish that every emitted interrupt checkpoint preserves resource safety. Exercise real synchronous and async panic, interrupt and cancellation through ORC-created frames. Apply EXE-005 and ASY-005. A foreign crash terminates the process (RUN-007).

**JIT-010 — Optimized debugging.** Generate native source mappings and target-correct debugging metadata; on DWARF platforms this includes line tables, location lists where required, inlining ranges, and usable call-frame info for backtraces and debugger inspection. Optimized-away variables MUST be reported unavailable, not fabricated. Debug metadata is a source interpretation layer, not a reverse-execution recorder.

**JIT-011 — Teardown ordering.** Stop accepting submissions → request cancellation and drain supported tasks → deactivate exported callbacks/trampolines → drop live session-frame locals safely → release debug pins → reclaim unpinned JIT versions → unload native libraries only where safe → close session. If teardown cannot meet these invariants, report retained pinned resources and request full process exit.

**JIT-012 — Observability.** Engine metrics MUST include live/pinned/retired code bytes, pin counts and pin reasons per version, code versions per symbol, count/reasons of pinned callbacks, unresolved imports, compilation/materialization time, and per-session frame/heap use. A long-running session cannot accumulate unbounded resources without showing usage and enforcing configured ceilings.

**JIT-013 — Bundle admission.** Before publication, verify each reached With bundle entry under [D285's four tiers](../completed/017-orc-session-unwind.md#62-four-tier-bundle-admission). Compatible cleanup proof permits unwinding. Proven `nounwind` permits normal execution. A contracted native engine may run under containment only with a documented status channel for every supported failure, explicit terminal internal-failure terms and an enforceable non-propagating boundary. Otherwise reject the whole candidate and name the incompatible artifact. New `.wo` manifests carry explicit cleanup-proof or `nounwind` capability metadata, recording unproved entries explicitly. No heuristic inspection of unwind tables, reclassification as C or corpus fleet rebuild.

## 5. Main-thread executor, isolation, cancellation, and failure classes

**RUN-001 — Execution threading.** User cells and With fibers run on the kernel’s main thread. Network, Control and heartbeat threads remain responsive. Requests from clients sharing this kernel are serialized in accepted order. Independent kernels execute concurrently.

**RUN-002 — Consistent read-only inspection.** Completion/inspection/history/debug reads MUST use an immutable published snapshot or a main-thread safe point. No frontend request may dereference mutable JIT-owned memory concurrently without synchronization and ownership validation.

**RUN-003 — Process boundary.** Each kernel owns its address space, C globals, descriptors, output pipes, working directory, loaded libraries, scheduler and cancellation state. The manager gives each process its own control and capture channels. Files, databases and other external resources can still be shared.

**RUN-004 — Working directory.** At launch the manager supplies an absolute working directory. An embedded project has its own private directory and a hard discovery boundary there. Otherwise the kernel discovers the nearest enclosing `with.toml` starting at the supplied directory, defaulting to its startup directory for a standalone launch. A session without a manifest can execute standalone source. The kernel retains the resolved project context for imports and package operations independently of subsequent native changes to the working directory.

**RUN-005 — Cancellation token.** Cancellation is keyed by session ID and active submission. Instrument With function entry, loop back-edges, and fiber suspend/resume points in **session-compiled** code. Control-channel `interrupt_request` sets the token promptly, even while a cell is executing. Do not silently add equivalent checks to unrelated noninteractive binaries.

**RUN-006 — Interrupt semantics.** The kernel acknowledges that an interrupt was **requested**, not that execution necessarily stopped. It becomes effective when With code reaches a checkpoint and triggers structured session unwinding. Blocking native C calls and foreign deadlocks are not guaranteed interruptible. Stdin waits and With scheduler waits must be woken cooperatively.

**RUN-007 — Foreign failure.** Supported With unwind stops at the foreign ABI boundary. A crash or abort ends the kernel. A native call still blocked after the interrupt grace period produces `UninterruptibleNativeCall` on Control. The frontend offers a process restart. The manager can terminate a stuck process independently of its main thread, waits for exit and starts a fresh kernel. It reports lost bindings and retains earlier outputs. Other kernels remain usable.

**RUN-008 — Captured bytes.** The kernel captures descriptors 1 and 2 once, drains them independently and emits ordered IOPub streams. It flushes controlled writes before idle. Late native writes with no provable parent are published as unparented kernel output. A background thread may outlive its originating request even in a single session.

Each stream retains an incomplete UTF-8 suffix across reads. Valid spans are emitted exactly. On malformed input or a truncated sequence at EOF, flush the valid prefix and report the stream, absolute byte offset and offending bytes as uppercase hex in an ASCII diagnostic. Continue at the next valid span. For bytes `41 FF 42` the visible sequence is `A`, a diagnostic naming byte 1 and `FF`, then `B`. Capture honours D276 by keeping arbitrary bytes out of `str`. Backpressure leaves Control and heartbeat responsive.

**RUN-009 — Poisoning.** On failure of an ownership or unwind invariant, stop dispatch, attempt a bounded `PoisonedSession` notification on the control path, then exit nonzero. Further user code, including destructors, cannot safely run. The manager treats unexpected exit as kernel loss even when no final message arrives.

**RUN-010 — Operational defaults.** Each ceiling applies to one kernel. Repeated `--limit NAME=VALUE` options configure distinct names. Sizes are integer bytes, counts are integers and durations are integer milliseconds. MiB and GiB below denote powers of two. Values are positive except that zero disables the execution deadline.

| Name | Default | Enforcement |
|---|---:|---|
| `compiler-bytes` | 2 GiB | Compiler allocations including unpublished candidates |
| `runtime-bytes` | 2 GiB | Managed runtime allocations including the session heap |
| `jit-bytes` | 512 MiB | Resident generated code and data including retired pins |
| `heap-bytes` | 1 GiB | Live managed session heap within the runtime budget |
| `tasks` | 1,024 | Live tasks including suspended tasks |
| `frame-bytes`, `message-bytes`, `frames` | 64 MiB, 128 MiB, 256 | Each inbound frame, complete multipart message and frame count respectively |
| `output-bytes`, `queue-bytes` | 8 MiB, 16 MiB | Per submission and pending output per kernel respectively |
| `history-entries`, `history-bytes` | 1,000, 64 MiB | Evict oldest unpinned history first. Charge pinned source against compiler memory. |
| `recording-bytes`, `recording-events`, `recording-ms` | 256 MiB, 100,000, 1,800,000 | Retain complete reconstructible intervals, preserving the selected stop. |
| `checkpoint-events` | 1,024 | Maximum interval between recording baselines in statement events |
| `execution-ms` | 0 | Cooperative deadline for active execution, excluding debugger pauses |
| `interrupt-grace-ms` | 2,000 | Delay before reporting an outstanding native call |
| `shutdown-ms` | 5,000 | Manager’s graceful shutdown deadline before forced exit |

Exhaustion reports `ResourceLimit` with the name, current use, requested amount and effective bound. OS allocation failure is distinct. Reject an over-budget candidate before publication. Preserve live pins. Output overflow produces a bounded truncation notice with reserved capacity. Deadlines request cooperative cancellation. Native allocations outside the managed allocators require separate OS accounting.

**RUN-011 — Contained panic.** Check for any active JIT-013 containment boundary (`containment_depth > 0`) at panic entry, including callbacks, re-entry and nested calls. Poison and terminate immediately under RUN-009 before any native raise or fiber capture. A closer handler cannot override containment. After the last relevant boundary closes normally, a panic raised by the With caller, including translation of a returned status, follows EXE-004. Reject any activation whose coverage cannot be proved.

## 6. `std.net` substrate and pure-With ZMTP 3.0

This layer is required for the Jupyter kernel but is intentionally reusable independently of Jupyter.

**NET-001** Socket send/receive APIs operate on byte slices and return actual transferred lengths. Never assume UTF-8 or NUL termination. Explicitly distinguish EOF, partial read/write, timeout, interruption, closed socket, and OS errors.

**NET-002** A multi-socket readiness poller supports read/write/hangup/error, monotonic deadlines, a wakeup channel for shutdown/interrupt, and handles POSIX `EINTR`/Windows equivalents. Close while polling must not cause an FD-reuse use-after-close. Busy spinning is prohibited.

**NET-003** A buffered multi-part framing layer MUST handle partial reads/writes, oversized lengths, malformed frame flags, peer disconnection, slow peers, and bounded memory use independently of Jupyter message content.

**ZMQ-001** The internal pure-With `std.internal.zmtp` implements the required **ZMTP 3.0 NULL** greeting, mechanism negotiation, READY metadata, framing, and routing for Jupyter's Shell/Control/Stdin ROUTER sockets, IOPub XPUB socket, and heartbeat REP behavior over local TCP. No `libzmq` or C++ runtime is required by the kernel.

**ZMQ-002** Application messages MUST NOT be accepted or published before the respective peer finishes the ZMTP handshake. Bad peers are disconnected without poisoning other peers or stopping the kernel. Correctly preserve DEALER identities and multi-client ROUTER envelopes.

**ZMQ-003** XPUB subscribe/unsubscribe frames MUST be consumed and represented as subscription state. Initial status publication SHOULD account for subscribers already connected, but startup MUST NOT block indefinitely awaiting subscribers. A late subscriber can obtain kernel state using protocol requests; the transport must not fabricate historical IOPub events.

**ZMQ-004** Hermetic **battery** conformance MUST exercise both the pure-With protocol test client and an independent real `libzmq` peer fetched via `with get` (never a host-installed library). Test fragmented frames, multipart routes, disconnection, subscriptions, authentication-frame boundaries, duplicate client identities where applicable, and backpressure.

## 7. Jupyter Protocol 5.5 kernel adapter

**JUP-001 — Version contract.** The kernel implements Jupyter Messaging Protocol **5.5**. The `kernel_info_reply` reports implementation `with`, the compiler version and supported features. Its `language_info` gives the name `with`, language version, MIME type `text/x-with`, file extension `.with` and Pygments lexer `with`. Help links lead to the specification and guide. Message-type conformance, network transport and Jupyter envelope serialization and verification have independent tests.

**JUP-002 — Connection security.** Read and validate the Jupyter connection file **before** listening. The baseline supports `transport=tcp`, `ip=127.0.0.1`, five distinct valid ports, `signature_scheme=hmac-sha256`, and an explicit key. Unsupported transport, non-loopback binding, malformed ports, or unknown signature scheme MUST fail with actionable errors. An empty signing key is allowed only on loopback and triggers a visible warning; it is never described as authenticated.

**JUP-003 — Connection-file handling.** Keys and full authenticated request bodies MUST NOT appear in logs, crash reports, or `with kernel status` output. File permissions and bind failures are checked. Binding multiple sockets is all-or-nothing: on partial startup failure, close previously bound sockets, report the failure, and exit without a half-working kernel.

**JUP-004 — Wire envelope.** Encode/decode `identity frames → <IDS|MSG> → signature → header → parent_header → metadata → content → optional binary buffers`. HMAC-SHA256 covers the **exact serialized byte frames** of the four JSON header/content objects in order. Verify before JSON parsing/executing instructions. Reject invalid signature length, malformed frame count, JSON errors, or unsigned messages (except a deliberately configured empty key) without disclosing secrets.

**JUP-005 — Integrity and bounds.** Compare fixed-length HMAC digests in constant time. Enforce RUN-010 wire bounds before allocation. An invalid envelope releases its buffers and disconnects the offending peer. Other clients remain connected.

**JUP-006 — Channels.** Shell, Control, Stdin, IOPub, and heartbeat have separate queues and correct routing. IOPub events retain the corresponding `parent_header`; Shell replies go only to the requesting frontend. Stdin requests route to the frontend associated with the active execution; a reply from the wrong identity is rejected. Heartbeat remains responsive independent of compiler or user-code progress.

**JUP-007 — Lifecycle.** At startup publish `status: starting` according to protocol behavior, then service requests and publish correct `busy`/`idle` around handled requests. For a normal execution publish `busy`, `execute_input` when applicable, interleaved stream/display/error outputs, `execute_reply`, then `idle` with correct parent linkage. Flush ordered cell output before publishing `idle` to the extent it is controlled; late native asynchronous output is explicitly best-effort.

**JUP-008 — `execute_request`.** Accept and honor `code`, `silent`, `store_history`, `user_expressions`, `allow_stdin`, and `stop_on_error`. `silent=true` suppresses ordinary execution IOPub output and forces no history storage. History count advances only where protocol says it advances. `user_expressions` are evaluated after successful code execution under normal safety/effect rules; errors are recorded individually per expression. They are **not** presumed side-effect-free merely because the field is called an expression.

**JUP-009 — Queue errors.** When `stop_on_error` is true and an execution errors, abort the relevant pending execution queue according to the protocol, return explicit aborted/error replies as required, and keep heartbeat/control/shutdown functional. Never silently discard a queued request. The exact queue draining policy MUST be fixture-tested with two frontends so one frontend's error cannot arbitrarily destroy unrelated client state.

**JUP-010 — State reporting.** `kernel_info_request/reply` work on Shell and Control as applicable, including actual `protocol_version`, With `language_info`, banner, and `supported_features`. Do not advertise comms, debugger, subshells, or completion modes that are not backed by passing tests. `comm_info_request` returns a valid empty `comms` object while widget comm traffic is unsupported.

**JUP-011 — Read-only semantic services.** `complete_request`, `inspect_request`, `is_complete_request`, and `history_request` use the session compiler's read-only semantic/history services. They MUST NOT execute user code or advance fibers. `is_complete` uses the parser, not bracket-counting heuristics. Completion cursor offsets use Unicode code-point indexing as Jupyter requires, not byte offsets; translated LSP offsets are not part of this kernel's protocol contract.

**JUP-012 — Interrupt and shutdown.** Control acknowledges an interrupt request promptly. The kernel replies to `shutdown_request` with the requested restart flag, then completes teardown and exits. For restart the manager launches a new process and requires a new handshake. A crashed or hung process follows RUN-007.

**JUP-013 — Stdin.** Route a With `read_line()`-like operation to `input_request`/`input_reply` on the Stdin channel. When `allow_stdin=false`, fail immediately with a meaningful error; do not fall back to reading kernel terminal stdin. Interrupt and shutdown must unblock a pending frontend input request.

**JUP-014 — Multi-client behavior.** Multiple frontends share one kernel session. Submissions are linearized in the main-thread executor's accepted order. Replies preserve requester identity. Completion and inspection are snapshot-consistent. Clients must not assume notebook page order and must not receive another client's private Shell/Stdin reply.

**JUP-015 — Protocol test split (D171 / Law 8).** Conformance is cleanly separated into two tiers:
1. **Battery.** The pure-With client and an independent `libzmq` peer fetched via `with get` exercise startup, authentication, display, cancellation, routing and shutdown.
2. **UAT.** Real JupyterLab and Python clients drive the production kernel binary.

**JUP-016 — JSON codec.** Sign outgoing UTF-8 frames only after `std.json.to_json` succeeds. Verify the incoming wire bytes before decoding. Use `from_json` on typed headers and message records, and `Json` for open-ended metadata and MIME values. Preserve unknown keys where the protocol carries them forward. Validate required fields, kinds and ranges explicitly. Integer fields reject decimal tokens. Preserve `Exact` values in dynamic data. A malformed frame or serialization error identifies the message part and field and ends the request without publishing a partial envelope.


## 8. Results, rich display, source introspection, and kernel commands

### 8.1 Display contract

**DSP-001 — Presentation interface.** The proposed `std.notebook` surface uses these declarations.

```with
use std.collections.HashMap
use std.json.Json

pub type MimeBundle = HashMap[str, Json]

pub trait Present:
    fn present(self: &Self) -> MimeBundle
```

The public function signature is `pub fn display[T: Present](value: &T) -> Unit`. Its implementation obtains the bundle once and publishes one `display_data` on the current request. A presentation error takes the cell’s structured error path. A user implementation supplies rich entries. In its absence the compiler supplies a plain presentation for a type implementing `Display` or `Debug`, preferring `Display.to_str` to `Debug.debug_str`. An explicit bundle missing `text/plain` receives the same fallback. If neither is available, the implementation must include `text/plain` or receive a display error.

Text, Markdown, HTML, SVG and base64-encoded PNG use `Json.String` under `text/plain`, `text/markdown`, `text/html`, `image/svg+xml` and `image/png` respectively. `application/json` carries a `Json` value directly.

**DSP-002 — Implicit result.** The last top-level item after parsing must be an expression with a value other than `Unit` or the diverging type. Blank lines and comments leave that choice intact. A declaration, assignment, loop, explicit `display` call or failed evaluation produces no implicit result. Sema determines the expression’s type before presentation. A non-silent request evaluates it once and emits one `execute_result` with that request’s count. A place is observed, a temporary lives through presentation and then drops. A missing presentation names the result type at the expression. Explicit streams and displays keep their order. A silent request evaluates the program with display output suppressed.

**DSP-003 — Inspection.** Inspection uses a closed compiler-provided formatter over an immutable snapshot or a paused frame. Its permitted operations are reading initialized scalar values, bounded UTF-8 text, active variant tags and visible fields by compiler layout. It may traverse known sequence elements using recorded bounds. Depth is limited to 4, collections to 32 entries and a preview to 4 KiB of UTF-8 with visible truncation. For other values return type, location and availability. Raw pointers stay opaque. Moved, inaccessible, dropped and optimized-out values carry their status. The formatter cannot call user code, trait methods, getters or arbitrary pointer dereferences. User presentation runs only on an execution path.

**DSP-004 — Tables.** A list of records, including structural shapes (§4.3e), can present a table using visible fields in reflection order. Shape columns follow byte-wise name order. A custom `Present` implementation takes priority. Escape HTML, retain plain text and show the first 100 rows within the output budget with a truncation notice and total count.

**DSP-005 — Binary and content types.** Binary `image/png` uses the Jupyter-compatible representation; other MIME entries follow protocol JSON serialization rules. Reject malformed MIME values, excessive payloads, and invalid markup inputs as explicit display errors rather than sending plausible but corrupt output. Do not silently accept arbitrary HTML injection from untrusted external data without the documented escaping/sanitization policy; explicitly user-authored trusted HTML remains a deliberate action.

**DSP-006 — Output queues.** Keep output ordering per submission. Output backpressure cannot stall heartbeat or authentication; cap queues, report truncation to the user, and keep compiler diagnostics intact where feasible. A cell's failure MUST NOT suppress its already completed output without telling the user.

### 8.2 Semantic analysis and kernel magic commands

**SEM-001** The compiler exposes a consistent read-only semantic snapshot supporting symbol lookup, type inspection, ownership/move provenance, completion, signature/hover information, expression completeness, and source-mapped diagnostics. This is a dependency of the kernel's Jupyter completion/inspection and debugger interfaces, **not** a mandate to build an entire language-server/editor ecosystem.

**SEM-002 — Command grammar.** After leading whitespace, a submission beginning with `%` is one command. Names are case-sensitive. A command consumes its whole submission. Here `ws` is one or more spaces or tabs. The source operand is the remaining With source, including newlines.

```text
command = "%get" ws arguments | "%remove" ws package
        | "%deps" | "%reset" | "%who" | "%help"
        | "%time" ws source | "%type" ws expression
        | "%timeline" | "%back" [ws event] | "%forward" [ws event]
        | "%live" | "%resume"
event   = one or more decimal digits
```

Package arguments use whitespace-separated words, with single or double quotes for literal spans and a backslash to quote the next character outside single quotes. The dispatcher passes the resulting argument vector directly to the package command. `package` is one word. Trailing whitespace is ignored. Bad quoting, missing operands, surplus operands and unknown names produce a usage diagnostic before effects. `%type` parses exactly one expression. `%time` runs one ordinary submission once. A command occupies a submission of its own.

**SEM-003 — Command execution.** The kernel accepts SEM-002 commands directly in Jupyter submissions, including those sent by JupyterLab. The REPL and frontends with a command input use the same dispatcher. Ordinary With parsing and script checking retain their existing grammar.

`%get` passes the argument vector unchanged to `with get` in the RUN-004 project. It preserves pins, offline behaviour and header-versus-package handling. Changes apply to future import resolution. `%remove` checks dependencies and leaves pinned native code loaded. `%deps` lists project dependencies. With no project, a package edit reports the missing `with.toml` and suggests `with init` before any write or fetch.

`%who` shows name, static type, live/moved/uninitialized state, generation and provenance. `%type` checks its expression without evaluating it. `%time SOURCE` executes exactly once, showing compilation and execution time separately. `%reset` follows OWN-006. The command table generates `%help`.

`%timeline` lists retained events and their branches. `%back` and `%forward` select the preceding or following retained submission boundary for inspection, or the specified event in that direction. An ambiguous branch requires an event number. `%live` selects the original live stop. `%resume` is **Resume Here**. It executes forward from the selected stop on a new branch. These commands are also available to the REPL.

**SEM-004 — Source history.** Store submission source, execution order, result class, error summary, and metadata for Jupyter `history_request` and debugger source mapping. History source is not a replayable native-memory snapshot. History retention is bounded and configurable. Non-persisted (`store_history=false`) Jupyter submissions still require ephemeral source maps while executing, but are not silently appended to the public input-history collection.

## 9. Debugger integration and source-level stepping

**DBG-001 — Live and recorded debugging.** The kernel supports forward and reverse source debugging. Debugger metadata (DWARF/PDB or equivalent) maps each frame to its compiled version and submitted source (§10). Recorded continuations and state changes supply the earlier execution state.

**DBG-002 — Required debugger.** v0.17 implements Jupyter `debug_request` and `debug_reply` on Control and `debug_event` on IOPub. It supports `debugInfo`, `dumpCell`, DAP initialization, attachment, breakpoint configuration, pause, continue, stepping, threads, stack traces, scopes, variables and disconnect. The release gate requires the compatibility suite and `debugger` in `kernel_info_reply.supported_features`.

**DBG-003 — Immutable source identities.** Every submission has a canonical immutable virtual source identity and source text. Where a debugger requires actual files, mirror exact source bytes in a secure kernel-owned temp directory with stable versioned paths, user-only permissions, and cleanup policy. A new submission or edited cell MUST NOT overwrite the source corresponding to an earlier compiled code version. The Jupyter `dumpCell` mapping must be deterministic for identical source bytes within the session without implying that edited content is the same execution.

**DBG-004 — Statement checkpoints.** The compiler assigns an executable statement ID before optimization and emits a debugger poll before its first effect, using the interrupt checkpoint machinery. Loop back-edges and function entries retain their cancellation checks. The compiler preserves statement order and inline call-site identities at both optimization levels. Breakpoints bind to the first executable statement on the requested line of the specified source version. A line with no such statement returns an unverified breakpoint and a reason. The poll compares the active breakpoint set and step plan with the statement, invocation depth and fiber. Each visit has a new event ID, including repeated visits to the same line.

**DBG-005 — Pause and step.** A matching poll parks the main executor before the statement and emits `stopped`. Control and heartbeat remain responsive. A restricted control loop serves inspection and resume operations. Step In stops at the next dynamic statement, Next at the next statement in the same invocation or its caller, and Step Out at the first caller statement after return. Continue skips the current stop once. An interrupt wakes the pause loop for cancellation. Execution inside a foreign call reaches the next With poll on return. The compiler and runtime implement these stops directly. `debugInfo` reconstructs installed breakpoints and paused state after reconnect.

**DBG-006 — Stack and variable truthfulness.** Source mapping uses statement boundaries, actual compilation versions, inline frame info, live owner states, and target-native debug information. If a value has been moved, dropped, optimized out, or made inaccessible by the runtime, report that exact status rather than inventing a historical value. A debug print must not accidentally call an unsafe formatter or perform arbitrary user side effects.

**DBG-007 — Recorded execution.** Debug mode records dynamic statement visits, state changes, call depth, source and code versions, ownership transitions and scheduler choices. Step Back restores the previous recorded stop. Reverse Continue finds the preceding recorded breakpoint. The DAP capability `supportsStepBack` covers both requests and is true for a recording target that can restore execution state. An unavailable range produces a specific boundary diagnostic. An ordinary editor history cursor is separate from this execution stop.

## 10. Recorded execution and code lifetime

**TT-030 — Architectural invariants.** From the first JIT publication, the engine preserves monotonic event IDs, parent and branch relationships, and the following identities.
1. **Immutable `submission_id`s** and immutable submission source text (`SES-002`, `DBG-003`) that are never overwritten by later edits or re-executions.
2. **Versioned code identities and explicit pin counts** (`JIT-002`, `JIT-003`) for every compiled unit, native callback trampoline and debug mapping.
3. **Explicit ownership/move provenance** (`SES-004`, `SES-006`) tying binding generations and moves to the `submission_id` that performed them.

A checkpoint pins the source, code and metadata required to reconstruct its event. A historical inspection leaves live state and the external world alone. **Resume Here** forks a live branch at the selected stop. From that point onward the program can perform external actions again, including writing the same file. The debugger reports the selected event and mode.

## 11. Kernel installation and diagnostics

**OPS-001 — Kernel CLI.** `with kernel install` writes a discoverable `kernel.json` and logos directly. Its `argv` contains the absolute path to `with` followed by `kernel`, `-f` and `{connection_file}`. The kernelspec sets `language=with`, a display name and `interrupt_mode=message` on every supported OS. Installation works on a machine with With alone.

```text
with kernel -f CONNECTION_FILE [--limit NAME=VALUE]...
with kernel install [--check] [--prefix DIRECTORY | --sys-prefix]
with kernel status
```

The connection file is required for a launch. Limits use RUN-010. Installation defaults to the user directory. `--check` reads the selected installation. Status probes a temporary kernel process and waits for its exit. Usage errors, repeated names, invalid limits and incompatible flags exit 2. Startup, installation and probe failures exit 1 with a diagnostic. Successful commands exit 0. A kernel terminating after poison exits nonzero.

**OPS-002 — Installation paths.** Default to the current user's standard Jupyter data path, respecting documented environment overrides. `--prefix` and `--sys-prefix` are mutually exclusive; `--sys-prefix` must resolve to an explicitly known prefix and fail helpfully otherwise. `with kernel install --check` verifies actual kernelspec discoverability, path validity, and executable correctness without modifying files. Reinstalling With preserves unrelated kernelspecs.

**OPS-003 — Kernel status.** `with kernel status` (alongside `with kernel install --check`) reports kernel discovery paths, stale paths, native dependencies, transport bind capability, JIT executable-memory and structured-unwind readiness, source/debug registration availability, and whether an authenticated localhost kernel handshake succeeds. It MUST NOT print connection secrets.

**OPS-004 — Headless protocol driver and UAT split.** Ship a pure-With Jupyter protocol client and a `with get`-fetched `libzmq` peer for the hermetic **battery**, plus real Python/JupyterLab interoperability scenarios in **`uat/`**. Both tiers use the same production kernel binary; no separate interpreter, mock compiler, or replay of earlier cells.

**OPS-006 — Security posture.** The default kernel is local-only, authenticated by the connection-file key, and should be run with user-level OS privileges. This is not a hostile multi-tenant sandbox. Do not claim that `127.0.0.1`, HMAC, or in-process JIT contains malicious code supplied by an authenticated local user.

## 12. Verification gates (engineering dependencies, not release milestones)

These gates define **architectural readiness**, not dates or separate releases. Independent work may proceed in parallel when it consumes stable interfaces; merging a dependent feature requires its prerequisite gate to be green. Every gate executes on each platform the kernel claims to support, respecting the **battery** (hermetic) vs **`uat/`** (external frontend) boundary from D171.

### Gate A — Persistent native-session vertical slice (battery)

**GATE-A-1:** Compile, materialize, and execute a cell through ORC; publish one top-level session-frame local; execute another cell using it without replay. Assert source-specific diagnostics.  
**GATE-A-2:** Import a C header through a session-scoped compiler (`contract` / `facts`), call one real native function from JIT code, and resolve a static/archive symbol.  
**GATE-A-3:** Start a minimal actual Jupyter Protocol 5.5 handshake, execute one With cell, and observe proper Shell/IOPub/Control behavior through the pure-With client.  
**GATE-A-4:** Required **before closing Stage 1 or widening session semantics**. Run the [executable proof matrix](../completed/017-orc-session-unwind.md#7-gate-a-4-executable-proof) natively at `-O1` and release optimization on **macOS arm64, Linux x86-64 and AArch64, Windows x64 (`x86_64-w64-windows-gnu`) and ARM64 (`aarch64-pc-windows-msvc`)**. All of the following are required on their production paths.

- Prove actual JIT execution, relocation, write/execute protection, registration and reclamation. Require macOS release signing with effective `com.apple.security.cs.allow-jit`, Linux LLJIT/JITLink and the shared embedded-`lld` entryless PE path on both Windows architectures (including verifying `__C_specific_handler` resolution from the pinned SDK, clean PE imports with no unintended VC++ redistributable dependency, resolved handler references in unwind data, and real filtered catch/cleanup on main and fiber stacks).
- Observe real With `Drop` and `defer` order across distinct JIT units on main and fiber stacks, including recoverable first panics from `Drop`, `defer` and replacement drops during normal scope exit. Prove exactly-once release, completed effects, no leaks and a healthy next cell after supported panic or cooperative interrupt.
- Force `async scope` cleanup to suspend. Show native EH ended **before** cancelling and joining children, then show the last borrower joined before its referent dropped. Prove child panic propagation and ordinary task cancellation separately.
- Cause double panic from `Drop` and `defer` while unwinding (including during cancellation unwinding and resumed cleanup after a suspending join). Prove immediate poison, no nested unwind, no further user actions and nonzero termination.
- Exercise all four bundle tiers, new capability emission and validation, unchanged legacy artifacts, callback and re-entry panic before any native raise, recoverable status translation after return, resource-safe interrupt checkpoints and named rejection with zero publication.

Missing, skipped, synthetic-only, ad hoc signed or cross-compiled-only evidence keeps this gate open. A refusal of a required normal operation cannot earn a pass here or in GATE-A-5.

**GATE-A-5:** Plug the ORC JIT execution path into the `TestAgreement` harness ([017-test-foundations.md](../completed/017-test-foundations.md)), starting each case in a fresh session and comparing native and JIT outcomes across `test/behavior/*.with` — including the native-capability cases (`.wo` bundle bodies, C FFI, fibers, subprocesses, ambient host I/O) excluded on the pure-evaluator path in `test/foundations/agreement.tsv` — with independent per-path verdict evidence and zero loss of existing evaluator coverage.

### Gate B — Ownership, versions, and recovery (battery)

**GATE-B-1:** Move a session-frame local in cell 2 and attempt to read it in cell 3. Reject with original-cell provenance. Rebind afterward and verify the new owner is live. Verify ordinary module globals still obey D52 (cannot be moved out).  
**GATE-B-2:** Create a top-level view, then try to access it later. Reject with `view ended with cell [N]`.  
**GATE-B-3:** Compile failure with declarations plus top-level side effects must execute nothing and publish nothing.  
**GATE-B-4:** A runtime panic after session-frame local mutation and file output must unwind cleanly via structured session unwinding while preserving already completed effects.  
**GATE-B-5:** Successful same-name rebind drops the previous owned value once, does not erase unrelated names; failed initializer with an earlier move does not fabricate a restored old value.  
**GATE-B-6:** Same-ABI function replacement changes calls originating in previously compiled cells at **`-O1` and release optimization** (never `-O0`); saved safe function handles observe the new body; active frames finish their entered version; `std` and package bundles remain direct-called unless redefined in the session.  
**GATE-B-7:** Redefining a function with a changed signature replaces the name in session scope for new callers (no overload sets); earlier compiled callers keep their pinned old version, and the kernel reports which earlier functions still call the old signature.  
**GATE-B-8:** Type redefinition with `List[Old]`, maps, captured closures, suspended task, or native callback that depends on `Old` is rejected with concrete blocker paths; unrelated values are not dropped.  
**GATE-B-9:** Persistent async task advances only during a deliberate cell-run/scheduler drive. An async-cell panic and interrupt unwind cleanly via structured session unwinding without orphan references.  
**GATE-B-10:** A first panic in `Drop` or `defer` during normal scope exit unwinds remaining obligations and keeps the kernel ready. A panic while unwinding is already in progress (double panic) poisons the kernel; verify nonzero exit, a fresh identity on restart and no replay.

**GATE-B-11:** Publish a helper capturing a resource. A later move or incompatible rebind fails before any earlier side effect in the candidate. Check the named dependency through a retained old caller. Release the last dependency and repeat the move successfully. A compatible rebind is visible through the helper.

**GATE-B-12:** Submit `let a = 10` and `let a = 30` separately and observe `30`. Check the same declarations together as a script and expect the §29.8 diagnostic. Repeat with a consuming rebind and verify success in both contexts. Check a view across two submissions against the same statements in one script.

### Gate C — Transport and multi-client protocol (battery + `uat/`)

**GATE-C-1:** In the **battery**, the pure-With client and a `with get`-fetched `libzmq` peer connect through authenticated ZMTP 3.0 on all five channels (testing XPUB subscribe/unsubscribe, ROUTER identities, and repeated connect/disconnect). In **`uat/`**, real JupyterLab connects and executes cells through the same kernel binary.  
**GATE-C-2:** Verify exact-frame HMAC; reject invalid signature, malformed JSON, oversized multipart messages, malformed greeting, and wrong Stdin identity without executing code.  
**GATE-C-3:** Execute success/error/interrupt with correct `busy → messages → reply → idle`, count/history semantics, parent headers, and targeted client replies.  
**GATE-C-4:** `silent`, `store_history`, `allow_stdin`, `stop_on_error`, and `user_expressions` each have positive and adversarial fixtures; two clients submit queued commands and continue to receive correctly routed replies.  
**GATE-C-5:** Main-thread execution of a GUI-sensitive native function coexists with Control/heartbeat responsiveness; C `printf` appears in IOPub `stream` output.  
**GATE-C-6:** Start two kernels with different process and session IDs. Run the same imports and conflicting bindings. Interrupt, crash and replace one while the other continues to execute and capture its own output. Exercise a native call that needs manager termination. Verify a fresh session, preserved frontend document and zero replay.

**GATE-C-7:** Split a UTF-8 scalar across reads, then inject malformed bytes and a truncated final sequence. Verify exact output, byte offsets and separate stderr/stdout decoder states. Exercise wire limits, HMAC over the original bytes and `Json.Exact` in metadata.

### Gate D — Inspector, display, and debugger (battery)

**GATE-D-1:** Completion, inspect, and completeness checks never execute a user statement, advance a task, or consume/move a session-frame local. Unicode cursor positions are correct.  
**GATE-D-2:** `Present` emits correct MIME bundles and automatically falls back to `Display` (and `Debug` otherwise) for `text/plain`; HTML table output is escaped/truncated safely; panics in a user-authored renderer unwind honestly as cell errors.  
**GATE-D-3:** Source maps remain accurate after repeated cell edits and function replacement; older JIT code still maps to its own immutable `submission_id` source version (`TT-030`).  
**GATE-D-4:** A paused debugger can inspect a moved/optimized-out variable without fabricating a value; Control channel remains responsive. `debugger` is advertised only when the Jupyter debugger protocol tests pass.  
**GATE-D-5:** At both optimization levels, stop twice at one line in a loop, step back to the earlier iteration and inspect its earlier locals. Reverse Continue reaches a prior breakpoint. Resume on a new branch and verify the resulting program state, including an explicit second file write. Check capability negotiation, expiration and boundary diagnostics.

**GATE-D-6:** Test command grammar, every default and limit override, zero and duplicate limits, last-expression classification and a user formatter with a visible side effect. Inspection invokes it zero times. Explicit presentation invokes it once.

**GATE-D-7:** Send commands directly through Jupyter. Time an increment once and inspect the expression type without incrementing. Launch in nested projects and verify that a package operation targets the nearest manifest. Repeat without a project and check the initialization diagnostic, zero writes and zero fetches.

### Gate E — Pin-counted reclamation and submission identity (battery)

**GATE-E-1:** Three sequential cells (`var x = 10`, `x += 5`, `x *= 2`) yield distinct immutable `submission_id` entries (`TT-030`) with accurate source text and provenance.  
**GATE-E-2:** Superseded JIT code remains pinned while an active frame, closure, or C callback holds a pin, and is reclaimed automatically once all pins drop to zero (`JIT-003`).  
**GATE-E-3:** Pin metrics accurately report live, pinned, and retired code bytes and pin reasons; session reset and teardown release pins in `JIT-011` order.

### Gate F — Installation, UAT, and endurance (battery + `uat/`)

**GATE-F-1:** `with kernel install`, `with kernel install --check`, and `with kernel status` work on clean target systems without requiring Python in the With kernel installation itself (battery); real JupyterLab discovers and launches the installed kernelspec (`uat/`).  
**GATE-F-2 (`uat/`):** Real notebooks covering ownership, prior-cell function replacement, `%get` passthrough, native SQLite, native raylib, rich display, async cells, interrupts, and source/debugger maps execute successfully through production paths.  
**GATE-F-3 (battery):** A soak test executes thousands of submissions, redefinitions, asynchronous tasks, compile failures, and runtime errors. Memory use, pin-counted JIT code bytes, descriptor counts, and compilation latency remain bounded (proving unpinned superseded code is reclaimed) or fail visibly at configured limits.  
**GATE-F-4 (battery):** The shutdown path does not leave owned live handles dangling or leak debug/JIT registrations. When a native library prevents unloading, the kernel records and reports that limitation honestly.

### 12.1 Adversarial scenario matrix

| Scenario | Required outcome | Rules |
|---|---|---|
| Re-execute edited cell that removed `b` | `b` remains unless explicitly removed; rebinding of `a` affects only `a` | SES-004, OWN-002 |
| New initializer moves old `a`, then panics | Prior move remains; structured unwind runs drops; no double-drop or fake rollback | EXE-004, EXE-006, OWN-003 |
| Move a module global inside a cell | Rejected per D52; only session-frame locals may be moved out | SES-004, OWN-001 |
| Compile error follows proposed `fn` declaration | Candidate function not published | EXE-002 |
| Runtime panic follows successfully published `fn` | Function remains published, prior side effects remain | EXE-003, EXE-004 |
| Old stored safe `fn` value after same-ABI replacement | Calls latest same-ABI body at `-O1` and release | DEF-001, DEF-002, DEF-004 |
| Redefine `fn` with different signature | Replaces name in session scope; old callers keep pinned old version; kernel reports stale callers | DEF-003 |
| Redefine `T` while `Task[List[T]]` is live | Block redefinition with dependency path | DEF-005 |
| Superseded JIT code after all pins drop | Reclaimed automatically; memory does not grow unboundedly | JIT-003 |
| Interrupt during pure With infinite loop | Cooperative structured unwind and ready session, if no poison | RUN-005, RUN-006, JIT-009 |
| Interrupt inside uncooperative C call | Request acknowledged; completion not falsely guaranteed | RUN-006, RUN-007 |
| First panic in `Drop` or `defer` on normal scope exit | Disarms entered action, unwinds remaining live obligations cleanly, kernel returns to `ready` | EXE-004, EXE-005 |
| Panic in `Drop` or `defer` while unwinding (or during suspending join) | No second native raise or remaining cleanup. Kernel exits nonzero | EXE-005, RUN-009 |
| Panic with a tracked child still borrowing | Native unwind ends, cancel and join may suspend, referent drops after join | ASY-005, JIT-009 |
| Callback re-enters With under a contained engine | Panic is terminal before EH, including behind a nearer handler | JIT-013, RUN-011 |
| Engine returns documented failure to With | After boundary closure, facade panic releases live owners and session recovers | JIT-013, EXE-004 |
| Required bundle lacks proof and enforceable containment | Named artifact diagnostic, no publication or user effects | JIT-013, EXE-002 |
| Frontend reconnects while source version is retired | Debug mapping still resolves correct original `submission_id` | JIT-003, DBG-003, TT-030 |
| DAP `stepBack` after a repeated loop line | Prior execution instance, stack and values are restored | DBG-007, TT-030 |
| Two frontends issue Shell requests, one requests input | Stdin and Shell replies go only to rightful requester | JUP-006, JUP-014 |
| Invalid HMAC and valid request arrive together | Invalid request never executes; valid connection remains functional | JUP-004, JUP-005 |

## 13. Interface ownership and conformance

The IDs above identify the contracts. Each gate exercises its producer and consumer against the same versioned fixtures.

| Contract | Primary owner | Consumers | Stability gate |
|---|---|---|---|
| Session lifecycle, submission (`TT-030`), and state snapshot API | Session engine | Jupyter host, CLI adapters, debugger | Gate A |
| Session-frame local slot, move-state, provenance, destructor API | Compiler/runtime | JIT, inspector, debugger | Gate B |
| Definition version/dispatch and pin-counted resource API | Compiler/ORC | Runtime, debugger, `contract` / `facts` | Gate B |
| MIR cleanup, native session unwind, cancellation checkpoints and scheduler API | Compiler/runtime | Jupyter Control, debugger, async cells | GATE-A-4, Gates B/C |
| Bundle capability manifest, admission and panic-entry guard | Bundle producer, session linker and runtime | ORC and native adapters | GATE-A-4 and GATE-A-5 |
| Native import and callback ABI contract | C/Clang bridge | ORC, `contract` / `facts` | Gates A/B |
| Socket/poller and multipart framing contract | `std.net`/ZMTP | Jupyter wire host | Gate C |
| Jupyter message serialization/validation fixtures | Kernel protocol | Kernel host, battery clients, `uat/` JupyterLab | Gate C |
| `Present` MIME (with `Display`/`Debug` fallback) and readonly-inspection contract | Runtime/semantic API | Jupyter display/inspect, debugger | Gate D |
| Platform JIT/permissions/status manifest | Platform integration | ORC, `with kernel status`, native callbacks | Gates A/F |

**AGT-001 — Single source of truth.** Every owner publishes a versioned API description, normative error taxonomy, and executable positive/negative fixtures. Agents must reference the contract version they implement. No parallel team redefines language behavior privately to make tests pass.

**AGT-002 — Failure taxonomy.** Standard error kinds MUST distinguish `CompileError`, `LinkError`, `OwnershipError`, `RuntimePanic`, `Interrupted`, `UninterruptibleNativeCall`, `UnsupportedFeature`, `StaleVersion`, `ResourceLimit`, `ProtocolError`, `SecurityError`, and `PoisonedSession`. Error text can be human-friendly; the kind and structured provenance must be stable for tests.

**AGT-003 — Source of truth for tests.** Unit tests supplement, but never replace, hermetic battery conformance tests and user-facing `with uat` real-frontend scenarios. Every semantic contract has at least one passing and one adversarial test. Platform-dependent omissions must be explicit, not silently skipped while claiming support.

**AGT-004 — Integration cadence.** Agents can work concurrently on independently versioned modules. Main branch integration MUST continuously run the vertical Jupyter lane and relevant ownership/protocol tests; downstream changes may not bypass a failing foundation gate with mocked assumptions.

**AGT-005 — Law 7.** Unsupported operations fail loudly and state the precise missing capability or reason. No fallback may produce plausible but incorrect state, protocol output, debugger variable, or safety guarantee.

## 14. Conformance examples

Each With block is a separate complete script for `with check`. The interactive tests submit the parts separated by `// %%`. Comments after the marker describe the next action.

### 14.1 Stateful execution

```with
var x = 10
// %%
x += 5
// %%
x *= 2
print(x)
```

Three submissions produce `30` and three distinct submission IDs. Step Back across the multiplication shows `15` in the earlier state.

### 14.2 Capturing a binding

```with
var count = 0
fn bump(): count = count + 1
// %%
bump()
print(count)
```

The second submission prints `1`. In a separate interactive request, attempting to retype `count` as `str` names `bump` as the blocking capture. A whole-script consuming rebind also has a positive case.

```with
let a = 10
let b = 20
let a = a + 20
print(a + b)
```

This prints `50`. The interactive test additionally replaces the third declaration in a later submission with `let a = 30`. The unrelated `b` remains `20`.

### 14.3 Failure ordering

```with
var count = 0
// %%
fn helper(n: i64) -> i64:
    n + 1
count = helper(1)
panic("stop")
```

The interactive panic leaves `count` at `2` and `helper` published. The compile-error variant replaces the panic with `print(missing)`. The diagnostic names an undefined variable, `count` stays zero and the candidate helper remains unpublished.

### 14.4 Function replacement

```with
fn compute(x: i64) -> i64:
    x + 1

fn caller() -> i64:
    compute(41)

print(caller())
```

The first request prints `42`. Submit the following block in the same session.

```with
fn compute(x: i64) -> i64:
    x + 10
```

Calling the existing `caller()` now yields `51`. A frame that entered the original version finishes there. Repeat with a stored handle, then change the signature and check the pinned old caller under DEF-003.


## 15. Source basis and standards boundaries

**User-provided inputs, preserved as design sources:**

1. *v0.17.0 Lifestyle Enablement Release: Plan*, dated 2026-11-27, measured against commit `94195e2` (persistent ORC session, Jupyter kernel, net primitives, core rich display, cross-platform UAT).
2. *With v0.17.0 — Normative Specification Addendum* (previous broad companion document; this spec extracts and supersedes its Jupyter-engine contracts).
3. *Mission & Architecture Audit Rulings* (2026-11-27) cover session-frame locals preserving D52, structured session unwinding, pin-counted JIT retention, the hermetic battery and `uat/` split (D171), `contract` / `facts` (D202), one function per name, automatic `Display`/`Debug` fallback through `Present`, `%get` passthrough, kernel status and installation checks, `-O1` and release testing, and submission identity under `TT-030`.

**External specifications to follow at implementation time:**

- Jupyter Messaging Protocol / `jupyter_client` message details: <https://jupyter-client.readthedocs.io/en/stable/messaging.html>
- Jupyter debugger protocol: <https://jupyter.org/enhancement-proposals/jupyter-debugger-protocol/>
- Kernelspec format and interrupt mode: <https://github.com/jupyter/jupyter_client/blob/main/docs/kernels.rst>
- JupyterLab services execute options: <https://jupyter.org/services/interfaces/kernelmessage.iexecuteoptions.html>
- ZeroMQ ZMTP 3.0 protocol specifications (use published normative wire rules, not assumptions from libzmq behavior)
- LLVM ORC, target-specific debug metadata, and platform JIT entitlement documentation (use matching LLVM/OS versions)
- Microsoft Debug Adapter Protocol and Jupyter's documented debugger extensions (advertise only implemented requests)

If these external standards and an illustrative description here conflict on message format, **the external wire standard wins**; update this document and fixtures accordingly. This exception does **not** permit changing With's ownership or runtime contracts without explicit architectural approval.

---

**Release criteria.** A real notebook frontend starts a dedicated With kernel and runs native cells once per request. It preserves ownership across submissions, calls modeled C libraries, displays rich results with automatic plain text, provides semantic feedback, interrupts execution and recovers from supported panics. The developer can step forward and backward, inspect earlier bindings and resume on a new branch. The kernel reclaims unpinned JIT code and shuts down cleanly. The battery and frontend UAT pass on every advertised platform.
