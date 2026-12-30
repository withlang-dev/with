# With v0.18 — Blood-inspired features and architecture

This proposal covers **Priorities 2–8**. [Priority 1 in v0.17](017-blood-p1.md) defines property and differential testing, native shrinking and strict replay. The priority numbers and the nine approved rulings stay the same across both releases. R3 spans both releases. Here it extends the v0.17 test runner with deterministic scheduling, virtual time and simulated host failures.

**Status.** Proposal (v0.18 split, Revision 4 — incorporating Eric's R1–R9 rulings/amendments), 2026-12-29. Grounded in primary-source audits of `.reference/blood` (commit `6dd66d615`) and With (commit `985fe6de7`), [`docs/spec/`](../spec/README.md), [`docs/mission.md`](../mission.md), [`docs/meetings/README.md`](../meetings/README.md), and With's existing proposals ([`incremental-compilation.md`](incremental-compilation.md), [`017-executable-cache.md`](017-executable-cache.md), [`interop-packages-and-rust-interop.md`](interop-packages-and-rust-interop.md), [`interop-foreign-ecosystems.md`](interop-foreign-ecosystems.md), [`interop-deterministic-contract-generation.md`](interop-deterministic-contract-generation.md)).

**Normative note.** Exact normative wording for each affected specification section (§3.2, §7, §9, §14.3, §16, §29.14, §31.10) will be drafted and brought to Eric for blessing before editing `docs/spec/`.

---

## 1. Goals and scope

### 1.1 Defining Objective: Automatic Interop + Automatic Migration + Automatic Verification

The single highest-leverage opportunity from studying Blood is uniting **three of With's core ambitions into one closed loop**:

1. **Automatic interoperability** (`with get c.*` / `rs.*`, bidirectional WCL contracts, direct native calls and slice exports).
2. **Automatic migration** (translating or re-implementing foreign libraries cleanly in With).
3. **Automatic differential verification** (`std.verify.compare`, unified choice `Tape`, native ShortLex shrinking, strict `wt1_` replay, and deterministic simulation).

A developer installs a Rust crate or C library (`with get rs.regex` or `with get c.sqlite3`), calls it through its checked WCL interface and writes or migrates a With implementation. `std.verify.compare` generates inputs for both implementations. When they disagree, With shrinks the failing input and emits a replay token (`wt1_...`). The token lets the developer rerun the same case after a fix. With reports whether the discrepancy recurs and identifies any uncontrolled effects (§4.1). The same approach compares the LLVM and C backends, warm and cold builds, and WCL interfaces with their upstream APIs.

### 1.2 Philosophical Split Between Blood and With

Blood and With independently converge on a remarkable set of engineering pillars: self-hosting native compilers, no garbage collector, no lifetime annotations, borrow-origin inference, structured concurrency, content-addressed build discipline, and one-owner-per-fact compiler invariants. Where they diverge is **who carries the complexity**:

- **Blood** gives the programmer explicit controls almost everywhere (`needs { ... }` on every function, `provide { ... }` at roots and exports, manual `defer close(move h)`, `Vec.new_linear`, `from { ... }`, 15,994 `.clone()` calls in non-test `compiler/` + `pkg/`, and fully-qualified names with no imports).
- **With** holds that every character the program has already determined is a compiler failure if the programmer still writes it ([Law 1](../mission.md)), while refusing any implicit work that silently alters a guarantee ([Law 14](../mission.md)).

Therefore, we do **not** copy Blood's surface syntax into With. Doing so would duplicate constructs With already owns (`with` scopes, `Result` + `error ... from ...` + `?`, automatic scoped `Drop`, `with.toml`, WCL, D178 field-sensitive mutation footprints, D82 field vacate) and violate [Law 9](../mission.md) and [D277](../meetings/README.md). Instead, this proposal translates Blood's proven mechanisms into idiomatic, low-ceremony With — explicitly separating demonstrated capabilities from design targets, honoring binary `.wo` package boundaries, preserving existing `with` semantics, and closing gaps in Blood's own implementation (such as VM-only shrinking and virtual-time fibers).

### 1.3 Adoption Matrix

| Priority | Area | Blood mechanism | With design | Ruling | Governing Laws / Decisions |
|---:|---|---|---|---|---|
| **2** | **Replaceable services & binary-package specialization** | `service` / `layer` / `needs` / `provide`, 100% static monomorphization (`CanonInstKey`), multi-service shared layers, topological LIFO teardown | `service` + `impl Service for T` + **deliberate** `with Fs = MemFs.new():` syntax (preserving §7.3 Form 3); inferred internally, `uses` on `pub` boundaries only (absent `uses` = no ambient services); rules for `Drop`/callbacks/traits/`fn`; `.wi` bodies for `uses`-bearing `pub fn`s (preserving generic/`comptime` `.wi` bodies) | **R1** (§2) | Laws 1, 3, 6, 9, 14; §7.3, §7.3a, §9.1a, D39, D87, D227, D277 |
| **3** | **Deterministic native simulation & crash-consistency testing** | `Tasks.Deterministic` + `SimClock` (VM-only), `SimDisk`/`SimNet`, `pkg/kv/crash_tests.blood` power-loss prefix checks | Native `with std.sim.deterministic():` in With's single fiber scheduler (§14.3 Invariant 3), 5-source nondeterminism taxonomy, honest `Proof.Sampled`/`Bounded` vs. exhaustive `Proof.Proved` distinction, systematic crash-consistency suite over `with get`/`with update`/cache/`.wo`/DB | **R3** (§4.1–§4.2) | Laws 3, 7, 10, 14; §14.3 Invariant 3, D195 |
| **4** | **Dependency capabilities & authority auditing** | `package.blood` `caps`, default-deny external deps, exit-3 gate, `update --dry-run` authority diffs | Deliberate capability authorization with **automatic** transitive graph/provenance bookkeeping (no hand-maintained `via` lists in `with.toml`); isolate abstract `uses Fs` (`MemFs`, `host_reach == 0`) from real `LiveFs`; fail-closed `with get` and `with update` authority-delta gates (exit 3); `with caps` | **R2** (§3) | Laws 1, 4, 6, 7, 12; D51, D171, D263, D294 |
| **5** | **Incremental dependency tracking, cache drift & native verdicts** | `Presence = Absent \| Present`, candidate buckets, foreign-form firewall, `verdict_env_drift_tests.blood`, 5-tier cone-keyed verdicts, `--reaching` | Fold into [`incremental-compilation.md`](incremental-compilation.md); span-aware presentation invalidation (respecting `src()`); lexer-based env-var drift test; target/backend-keyed native verdicts + `--reaching` | Internal (§6) | Laws 3, 7, 10, 13; D49, D50, D65 |
| **6** | **Executable contracts & verified MIR optimization** | `requires` / `ensures` (`.reference/blood/std/bytes/ops.blood:581`), totality checks, contract-change invalidation (`cutoff_tests.blood:448`), zero-SMT `compiler/prove/`, `VerifiedUnit` | Opt-in `requires` / `ensures` using With's `it` / `=>` syntax, shared contract model with WCL, caller/callee blame rules, proof-or-enforcement optimizer gate, deterministic MIR prover, `VerifiedUnit` codegen gate | **R4** (§5) | Laws 1, 3, 4, 6, 7, 10, 11; §31, D65, D86, D295 |
| **7** | **Model checking, temporal liveness & linearizability** | `pkg/verify`: BFS, symmetry, Tarjan liveness, refinement, Wing–Gong linearizability, `ReachTracker`, `SwarmMask`, `verify.breaks` | Pure-With `std.verify` library (zero compiler magic) with unified `Proof[A]` lattice and fail-first mutation gates | Library (§4.3) | Law 10 |
| **8** | **Direct slice exports, bidirectional WCL, single-call disjoint `mut`, `@[repr(C, nopad)]`, `dbg`, lints** | `@export` slices + `tramp_disjoint`, `@repr(C, nopad)`, `check_heap_args`, `test_quality`/`cache_key` lints, `blood.find`, `dbg`, `BLOOD_PERF_WARN` | Direct `[]T` on `@[c_export]` with expanded `(ptr, len)` ABI spec (**R7**); WCL governing exports (**R9**); single-call disjoint borrowing preserving ABI aliasing (**R8**); `@[repr(C, nopad)]` (**R5**); `dbg(expr)` with configurable lints (**R6**); Blood `words` WCL fixture; lints, `with find`/`rewrite`, telemetry | **R5–R9** (§7) | Laws 1, 4, 5, 6, 7, 10, 11, 12; §3.2, §16, §31, D51, D82, D178 |
| — | **Linear manual disposal, affine `str`, `fails` rows, `provide`, no imports, unseeded `Map`, VM-only concurrency, must-refill vacate** | Core Blood defaults | **Explicitly rejected** with primary-source evidence | **Reject** (§8) | Laws 1, 4, 5, 8, 9, 11, 14; D82, D110, D111 |

---

## 2. Compile-Time Replaceable Services (`service` + `with S = expr:` + `uses`) — R1

### 2.1 What Blood Proved — and Where Blood Hurts

Blood's `service` / `layer` / `provide` mechanism (`.reference/blood/compiler/check/service.blood`, `compiler/link/inst_cfg.blood:1084-1146`) demonstrates that dependency injection, mock filesystems, deterministic clocks, network fault injection, and middleware stacking require **no heap trait objects, no vtables, and no thread-local globals**. Blood lowers every `provide` stack by 100% static monomorphization (`CanonInstKey`, `compiler/link/instances.blood:7-34`), passing stateful layer storage as read-only hidden `Binder.View` parameters.

Blood's own codebase also shows five ergonomic costs we must not import:
1. **Pervasive `needs` ceremony:** Every private helper in a call chain must manually declare `needs { std.sys.Fs, std.sys.Clock }`.
2. **Boilerplate `provide` at roots and exports:** `pkg/bsqlite/cabi/abi.blood:60-143` repeats `provide { std.sys.SystemFs }` across ~12 `@export` wrappers, and `compiler/dev/worker.blood:45, 92` wraps single `Env.var`/`fflush` calls in `provide`.
3. **Rigid layer step syntax:** Layer `let`/`defer` steps forbid nested calls and arbitrary expressions (`compiler/check/service/layer.blood:177-189`), forcing tiny wrapper constructors.
4. **No `mut` capture & manual `Shared<Mutex<T>>` / `defer` teardown** (`compiler/check/service.blood:83-89`, `layer.blood:8-34`).
5. **No generic services/ops** (`compiler/syntax/parse/item.blood:1095-1097`) and a split `layer B = { ... }` / `bundle B = { ... }` spelling (`item.blood:1099-1100`).

### 2.2 Preserving Existing `with` Semantics (Why Auto-Activation Violates Law 14)

With's [`with` specification](../spec/007_with-scoped-access.md) already defines five syntactic forms:
- Form 1: `with guard as name:` (guarded access)
- Form 2: `with expr as mut name:` (builder returning `name`)
- Form 3: `with expr as name:` (plain scoped immutable binding: `{ let name = expr; body }`, [§7.3](../spec/007_with-scoped-access.md#73-form-3-scoped-binding))
- Form 3a: `with label(expr):` (type-driven implicit context for `implicit &T` parameters, where `label` is descriptive, [§7.3a](../spec/007_with-scoped-access.md#73a-form-3a-implicit-context))
- Form 4: `{ expr with field: val }` (record update)

**Critical guardrail (Law 14):** Service substitution must **never** be triggered automatically by ordinary Form 3 (`with expr as name:`). If a caller writes `with make_helper() as h:` expecting a plain scoped binding, and a later library update adds `impl Fs for Helper:`, auto-activation would silently redirect every filesystem call inside the block without the caller ever asking for it — a direct violation of [Law 14](../mission.md).

Service substitution therefore uses its own **deliberate syntactic form** within `with` (`with Service = expr:`), completely disjoint from Form 3 (`with expr as name:`) and Form 3a (`with label(expr):`), while introducing no second scoping keyword like `provide` ([Law 9](../mission.md)).

### 2.3 Approved With Syntax

#### 1. Declaring a Service

A `service` declares a compile-time ambient capability interface. An optional `default` names its live host provider (wired automatically at `main`, scripts, and tests unless overridden):

```with
pub service Fs default LiveFs:
    fn read_bytes(path: &str) -> Result[List[u8], IoError]
    fn write_bytes(path: &str, data: []u8) -> Result[Unit, IoError]
    fn file_exists(path: &str) -> bool
    fn sync(path: &str) -> Result[Unit, IoError]
```

- Follows With's colon/brace equivalence ([§29.13](../spec/029_lexical-and-binding-rules.md), [Law 13](../mission.md)).
- Operations that establish guarantees (such as durability in `sync`) carry **no** silent no-op default body — a filesystem must never promise durability it has not established ([Law 4](../mission.md), [Law 7](../mission.md)).
- `pub shareable service` requires implementing providers to be `Sync` — verified at the `impl` site so providers can cross `scope` / `async scope` tasks cleanly (matching Blood `layer_shareable_refused`, `compiler/check/service.blood:604-639`).
- Callers invoke operations via `Fs.read_bytes(path)` (or standard facades like `std.fs.read_file(path)` that delegate to `Fs`).

#### 2. Implementing a Service, Wrapping Middleware, and Bundles

Providers are ordinary With `type`s with normal constructors and automatic deterministic `Drop` — no special `layer` declaration syntax or `LayerStep` restrictions:

```with
pub type MemFs {
    inner: Mutex[MemFsState],
}

impl MemFs:
    pub fn new() -> MemFs:
        MemFs { inner: Mutex.new(MemFsState.empty()) }

impl Fs for MemFs:
    fn read_bytes(path: &str) -> Result[List[u8], IoError]:
        with inner.lock() as state:
            state.read(path)
    fn write_bytes(path: &str, data: []u8) -> Result[Unit, IoError]:
        with inner.lock() as mut state:
            state.write(path, data)
    fn file_exists(path: &str) -> bool:
        with inner.lock() as state:
            state.files.contains(path)
    fn sync(path: &str) -> Result[Unit, IoError]:
        with inner.lock() as mut state:
            state.sync(path)
```

A **wrapping middleware** declares `uses Service` and forwards all unoverridden operations with `..` (adopted from Blood `LayerRoute.Forward`, `compiler/ir/sig.blood:543`):

```with
pub type PrefixFs {
    root: str,
}

impl Fs for PrefixFs uses Fs:
    fn read_bytes(path: &str) -> Result[List[u8], IoError]:
        Fs.read_bytes(f"{root}/{path}")
    fn write_bytes(path: &str, data: []u8) -> Result[Unit, IoError]:
        Fs.write_bytes(f"{root}/{path}", data)
    ..    // delegates `file_exists`, `sync`, and any other Fs ops to the outer Fs
```

A **`bundle`** names a reusable group of services (one spelling, eliminating Blood's `layer` vs. `bundle` split):

```with
pub bundle SimHost = (Fs, Clock, Random, Net, Env, Stdio)
```

#### 3. Deliberate Scoped Substitution (`with Service = expr:`)

```with
// Ordinary code: zero annotations, zero ceremony
fn page_size() -> u64:
    let text = fs.read_file("page_size.txt") ?? ""
    text.trim().parse() ?? 25

// Entry point: `LiveFs` is wired automatically from `service Fs default LiveFs`
fn main:
    print(page_size())

// 1. Anonymous substitution (no local handle needed)
@[test]
fn reads_page_size_from_memfs():
    with Fs = MemFs.new(), Clock = SimClock.at(0):
        fs.write_file("page_size.txt", "50\n")?
        assert_eq(page_size(), 50)
    // MemFs and SimClock drop deterministically in LIFO order here

// 2. Substitution + local control handle (`as name`)
@[test]
fn advances_virtual_clock():
    with Clock = SimClock.at(1000) as clock:
        assert_eq(time.now_ns(), 1000)
        clock.advance(5.secs())
        assert_eq(time.now_ns(), 5_000_001_000)

// 3. One shared provider instance answering multiple services
@[test]
fn shared_instance_across_two_services():
    with (Fs, VolumeControl) = SimFs.new() as sim:
        fs.write_file("wal", "ok")?
        sim.power_loss()
        // Both Fs and VolumeControl observe the exact same SimFs instance!

// Compare: two independent instances (deliberately spelled as two bindings):
//     with Fs = MemFs.new(), BackupFs = MemFs.new():

// 4. Stacking wrapping middleware over a base provider
@[test]
fn stacks_middleware():
    with Fs = MemFs.new(), Fs = PrefixFs { root: "/app" }:
        fs.write_file("cfg.toml", "k = 1")?
        assert(fs.file_exists("/app/cfg.toml"))

// 5. Substituting a bundle in one clause
@[test]
fn runs_in_sim_host():
    with SimHost = SimHost.new() as host:
        ...
```

**Syntax dispatch summary ([§7.5](../spec/007_with-scoped-access.md#75-dispatch-rule)):**
- `with expr as name:` -> **always** Form 1 (guarded) or Form 3 (plain binding); **never** activates a service.
- `with label(expr):` -> **always** Form 3a (`implicit &T` context value); unchanged.
- `with Service = expr [as name]:`, `with (S1, S2) = expr [as name]:`, `with Bundle = expr [as name]:` -> **always** deliberate service substitution; the left-hand side must resolve to a `service` or `bundle` (compile error otherwise, matching Blood `provide_pin_tests.blood:21-33`).

### 2.4 Provider Lifecycle, Identity, Teardown, and Boundary Interaction Rules

Grounded in Blood's provider tests (`layer_multi_tests.blood:1-46`, `layer_state_tests.blood:130-185, 998`, `provide_wiring_tests.blood:35-41`, `compiler/own/sig/provider_cycle.blood`, `compiler/query/close/provider_cycle_tests.blood`) and amended per R1:

1. **Initialization order & partial-init failure:** Items in one `with` header are topologically ordered by their `uses` dependencies (within independent items, left-to-right). If constructing provider `k` fails via `?` (or panics), every already-constructed provider `0..k-1` drops in **reverse LIFO order** before propagating the error.
2. **Dependency cycles:** Static cycles among providers or recursive delegating `with` cycles are **refused at compile time**.
3. **Duplicate providers:** Binding the same service twice in one `with` header is a **compile error** unless the later provider is a wrapping middleware (`impl S for W uses S`), in which case it layers deterministically over the earlier one.
4. **Provider identity (shared vs. independent):**
   - `with (A, B) = expr:` evaluates `expr` **once** and routes both `A` and `B` to that single provider instance (dropping it once at scope exit).
   - `with A = expr1, B = expr2:` constructs **two independent instances** (even if `expr1` and `expr2` have the same type) and drops both in LIFO order.
   - Inside a `bundle`, a diamond dependency on one underlying provider deduplicates to a single shared instance (`layer_state_tests.blood:998`).
5. **Observation & mutability:** Inside a `with` scope, providers are passed to callees as read-only `&Provider` (preserving [D87](../meetings/README.md)); a bound control handle `as name` observes `&Provider` and cannot be moved out or captured `mut` (mirroring `provide_wiring_tests.blood:35-41`). Stateful providers mutate internally through `Mutex` / `Atomic` / `Interior`.
6. **Closures, function values, callbacks, trait dispatch, and destructors (R1):**
   - **Non-escaping closures:** Closures passed to higher-order functions (`iter.map(...)`) capture active services lexically. A closure capturing any ambient service **cannot escape** the `with` block that supplies that service. Closures crossing `scope` / `async scope` may capture only `shareable` (`Sync`) services.
   - **Function values (`fn(A) -> B`):** A plain function type `fn(A) -> B` has **no ambient service requirements**; a function declaring `uses S` cannot coerce to plain `fn(A) -> B`, preventing indirect calls from smuggling hidden services. (If first-class service-carrying function values are ever needed, they must spell `fn(A) -> B uses S` explicitly.)
   - **Trait methods, generics & `dyn Trait`:** An `impl Trait for T` may require at most the services declared on the corresponding trait method. Unannotated traits (such as `Display`, `Eq`, `Hash`) cannot silently use ambient services behind generic bounds or `dyn Trait` dispatch.
   - **Foreign callbacks and `@[c_export]`.** A foreign entry has no hidden provider argument. Resolve services against bindings established inside the entry or their defaults. A callback invoked by C inside `with Fs = MemFs.new():` does not inherit that binding, even when C calls back immediately on the same thread. Check the resulting host access against the implementing package's grants and the application ceiling (§3.3). Permission to link a library or expose a callback symbol grants no filesystem access.
   - **Destructors (`Drop`):** `impl Drop for T` is service-free by default — resource handles (such as `File` or `MemFsFile`) carry their own close handle so `Drop` runs universally everywhere (including inside `dyn Trait`, globals, and across threads). If a future `Drop` impl is permitted to declare `uses S`, every drop point of `T` must inherit `uses S`, and `T` cannot be stored in globals or erased into an unannotated `dyn Trait`.
7. **Destructors and cooperative cancellation.** Providers drop in reverse construction order on normal completion, `?`, `return`, `break`, `continue` ([§7.7](../spec/007_with-scoped-access.md#77-control-flow-inside-with-blocks)) and cooperative cancellation. Inside `async scope`, every child task spawned inside the `with` scope unwinds and joins before provider teardown.

### 2.5 The Law 6 Rule: Inferred Internally, Spelled Only on `pub` Package Boundaries

- **Private functions, script helpers, closures, `main`, and tests:** **Never write `uses`.** Sema infers the exact transitive set of services each body reaches (just as With infers `may_suspend`, [D195](../meetings/README.md), and internal `comptime`, [D104](../meetings/README.md)).
- **`pub fn` exported from a package:** Follows [Law 6](../mission.md) (*"is the programmer promising something to a reader who cannot see the body? Then spell it. Otherwise never"*) — identical to With's existing rule for `writes` ([D39](../meetings/README.md)) and `pub comptime fn` ([D227](../meetings/README.md)):
  ```with
  pub fn load_config(path: &str) -> Result[Config, Error] uses Fs, Env:
      ...

  // Absent `uses` on a `pub fn` means no ambient service requirements
  // (the function may still mutate `mut` parameters or declared `writes` globals):
  pub fn parse_config(text: &str) -> Result[Config, Error]:
      ...
  ```
  If a `pub fn` reaches a service not listed in its `uses` clause, Sema fails with the exact call chain.

### 2.6 Interacting Cleanly with Binary With Packages (`.wo` = `.wi` + `.o` + `.manifest`)

With's binary package design ([`interop-packages-and-rust-interop.md#calling-a-with-binary`](interop-packages-and-rust-interop.md#calling-a-with-binary), [`wo_bundles.md`](../toolchain/wo_bundles.md), [`package-bundles.md`](../completed/package-bundles.md)) promises that consumers link published `.wo` bundles directly without rebuilding producers from source. That design works seamlessly with static service specialization:

| `.wo` artifact | Role for `pub fn f(...) uses S` |
|---|---|
| **`.o`** | Contains the precompiled default-provider (`Live*`) specialization of `f`, **plus** all compiled service-free private helper functions and static data. Any consumer calling `f` under default host services links straight against `.o` with **zero re-instantiation and zero producer rebuild**. |
| **`.wi`** | Preserves all existing instantiable bodies for **generic** and **`comptime`** declarations, and additionally carries the instantiable MIR body closure for `f` and only those private transitive callees of `f` that themselves reach a service in `uses`. Non-generic, non-`comptime`, service-free private callees stay in `.o` and are called directly by symbol. Non-generic, non-`comptime` `pub fn`s with no `uses` emit **zero** bodies into `.wi`. |
| **`.manifest`** | Records the service interface digests, default provider identities, and capability requirements verified alongside `.wi` and `.o`. |

When a consumer writes `with Fs = MemFs.new(): load_config("a.toml")` against a precompiled `.wo` package, the consumer's compiler instantiates `load_config` from `.wi` keyed by the concrete provider tuple `(MemFs,)` (mirroring Blood's `CanonInstKey`, `compiler/link/instances.blood:7-34`), linking any service-free private helpers directly from the producer's `.o`.

- **Mandatory acceptance test:** Build and install a precompiled `.wo` package exposing `pub fn load_config(path: &str) -> Result[Config, Error] uses Fs:` (calling a private `uses Fs` helper and a private service-free parser helper). In a separate consumer project with **no producer source rebuild**, run once under default `LiveFs` (verifying direct link to `.o`) and once under a consumer-defined `MemFs` unknown to the producer (verifying instantiation from `.wi` + direct call to the service-free private helper in `.o`).

---

## 3. Package & Dependency Capabilities (`with.toml`, `with get`, `with update`, `with caps`) — R2

### 3.1 Separating Three Orthogonal Concerns

| Mechanism | Question answered | Owner | Enforcement |
|---|---|---|---|
| **WCL** ([§31](../spec/031_contract-language.md)) | What ownership, lifetime, nullability, and domain guarantees does this foreign call uphold? | Contract / proof / registry | Static + checked runtime contract traps |
| **Services (`uses`)** (§2) | Which ambient interfaces can this function reach? | Sema (inferred inside pkg; spelled on `pub` boundary) | Static monomorphization + concrete-provider `host_reach` |
| **Package Capabilities** (§3) | Which real **host** authorities is this dependency (and its transitive subgraph) authorized to exercise? | Programmer authorization + automatic graph bookkeeping | Fail-closed install/update gates + compile-time ceiling |

### 3.2 Deliberate Authorization, Automatic Bookkeeping (R2)

Programmers must **never** hand-maintain brittle transitive `via = ["a", "b", "c"]` dependency chains in `with.toml` ([Law 1](../mission.md)). Instead:

- **The programmer authorizes the authority** — scoped per dependency in `with.toml` (or confirmed through `with get` / `with update` approval), never as a global wildcard that would let an unrelated package silently acquire permissions.
- **With automates the bookkeeping** — resolving the dependency graph, generating and maintaining the exact transitive `via` provenance records in `.with/lock.json`, explaining *why* every permission is needed in `with caps` and `with update --dry-run`, and failing closed whenever a graph change asks for unapproved authority.

```toml
[package]
name = "myapp"
version = "0.1.0"

[capabilities]
# Optional ceiling for this package.
# Root package: omitted = all 7 host capabilities (never ffi/unsafe without opt-in).
# External dependency: omitted = [] (default-deny).
allow = ["fs", "net", "clock"]
test_allow = ["env", "process"]

[deps]
# Programmer authorizes host authorities per dependency; With tracks exact transitive
# `via` chains and explanations automatically in `.with/lock.json` and `with caps`.
http = { version = "1.2", capabilities = ["net", "clock", "fs"] }
json_schema = "0.4"                                    # zero host capabilities
config_parser = { version = "0.8", capabilities = [] }  # uses Fs through MemFs
"rs.regex" = { version = "1.12.3", capabilities = [], allow_ffi = true }
"c.sqlite3" = { version = "3.51.0", capabilities = ["fs", "clock"], allow_ffi = true }
```

### 3.3 Capability Vocabulary, Service-vs-Host Isolation, and Soundness Rules

1. **Seven host capabilities** (omitting Blood's unused `.Db`, `.reference/blood/compiler/ir/sig.blood:419`): `fs` (with derived `tls_roots`), `net`, `process` (with derived `signals`), `env`, `stdio`, `clock`, `random`.
2. **Boundary authorities** (never in `allow = [...]`; granted separately):
   - `allow_ffi = true`: authorizes linking/calling native foreign code (`c.*`, `rs.*`, `cpp.*`, `extern fn`).
   - `allow_callbacks = ["sym"]`: exact allowlist of `@[c_export]` symbols an external package may expose to foreign code (Blood `compiler/drive_core/workspace/native_link.blood:617-628`).
   - `allow_unsafe = true`: external With packages cannot contain `unsafe` unless the root explicitly grants it.
3. **Distinguishing abstract `uses Fs` from real host `LiveFs` (R2):**
   - `pub fn load() uses Fs:` requires a provider. The declaration alone establishes neither host access nor isolation. Sema computes `host_reach` through the concrete provider, its delegates and every reachable callee, including indirect calls and cleanup (Blood `compiler/own/sig/summary.blood:812-855`).
   - The same installed `config_parser` package can run `load()` under `MemFs` with `capabilities = []` when the entire call has zero host reach. Selecting `LiveFs`, even through a wrapper or an implicit default, requires `fs` for `config_parser`. A grant to the caller alone is insufficient.
   - Check each exported entry and callback independently (§2.4), including entries reachable only from foreign code. A callback that reads a file through the default `LiveFs` still requires `fs` when its registering caller uses `MemFs`. A callback that establishes its own `MemFs` and reaches no other host operation needs no host capability.
4. **Default-deny & lock integrity:**
   - External dependencies default to `[]`; their own `test_allow` and internal grants cannot widen the application's policy.
   - **Locks record identity and provenance, never permission** ([`interop-foreign-ecosystems.md`](interop-foreign-ecosystems.md)): `.with/lock.json` records each package's required capabilities, resolved transitive `via` chains, native inputs, and WCL hashes; authorization lives solely in root `with.toml` and local trust policy.
5. **Honesty about native FFI (Law 4 & Law 7):** For With packages, host capability ceilings and `MemFs` isolation are **soundly enforced at compile time**. For native foreign code (`allow_ffi = true`), machine code runs in-process with OS privileges. With never markets `allow_ffi` as an OS sandbox; it makes native trust boundaries explicit, auditable, and paired with WCL contracts and symbol allowlists.

### 3.4 Fail-Closed `with get`, `with update` Authority Deltas, and `with caps`

**When With checks authority.** Follow the [package execution rules](interop-foreign-ecosystems.md#when-code-runs). Each decision has its own inputs.

| Phase | What With checks | Example |
|---|---|---|
| Resolve and install (`with get`, `with update`) | Check unconditional requirements of the resolved graph, including native code, unsafe code, callback symbols, WCL assumptions, and any host provider a dependency binds unconditionally (for example, `http` calling `LiveFs` internally without exposing `uses Fs` to the consumer). Record consumer-parameterized `uses` requirements as conditional. | Installing `config_parser` with `pub fn load() uses Fs` succeeds without an `fs` grant; an unused `LiveFs` specialization in its bundle grants nothing and requires no permission by itself. Installing `http` when its own code unconditionally reaches `LiveFs` requires an `fs` grant immediately. |
| Before running build code | Check local authorization for the exact host hooks and inputs, including transitive build steps. Repeat when the inputs change. | A package build script needs separate approval even when the application may use the filesystem. Building the package grants no runtime access. |
| Compile the consumer | Check the host operations reachable in each selected specialization and foreign entry against current policy. Apply the same check when reusing a compiled object or a cached build. | Changing only the caller from `MemFs` to `LiveFs` produces a compile error naming `config_parser.load`, the provider path and the missing `fs` grant. No reinstall is needed. |

An unresolved provider requirement stays conditional until the consumer selects a provider. If With cannot establish the required authority for selected code, compilation fails. Neither `use` nor a cache hit may approve a permission or run a package hook.

- **Installation refusal (exit code `3`).** When an installation requirement or build step lacks approval, `with get` exits `3` without writing files or executing unapproved code. It shows the dependency path, the missing permission, relevant WCL evidence and the exact way to authorize it (Blood `compiler/drive/packages/cli/commit.blood:13`).
- **Fail-closed `with update` authority deltas (equal standing with `with get`):** Modeled on Blood's `compiler/drive/packages/cli_update_diff_tests.blood:41-100`. Whenever `with update` (or `with update --dry-run`) proposes advancing any direct or transitive package, it computes and displays a structured before/after authority diff covering:
  - Added and removed host capabilities (`+net`, `-fs`) with the exact introducing package and `via` chain.
  - Changes to `allow_ffi`, `allow_callbacks`, and `allow_unsafe`.
  - Newly added or modified host build hooks (`build.with`, foreign build scripts).
  - Newly introduced native libraries, link inputs, or system frameworks.
  - Expanded WCL assumptions (e.g., new `override` clauses, provenance downgrade from `proof` to `override`, or new callback/retention clauses).
  If a required approval is missing from the root policy or local build policy, `with update` exits `3` with the same guarantees as `with get`. A dry run never executes package code. Identify any facts that require an authorized build and check them before activation.
- **`with caps [--json]`** reports each package and its dependency paths, build permissions, conditional service requirements, host grants, FFI, unsafe and callback permissions, and WCL provenance. For a compiled consumer, also show which providers were selected and which host operations they reach. Before selection, report the requirement as conditional.

---

## 4. Deterministic simulation, crash recovery and model checking

### 4.1 Native deterministic simulation

The scheduler and simulated host share the [v0.17 choice tape and strict replay rules](017-blood-p1.md#strict-replay). Record the scheduling and host protocol versions whenever those components participate. Replay must reject a change in the meaning of a draw even if its value still fits.

Blood's deterministic fibers (`Tasks.Deterministic` + `SimClock`) work only inside its BIR VM interpreter, while native runs silently inline fibers and return `0` from `fiber_now()` (`.reference/blood/docs/guide/concurrency.md:5-6`). With's spec ([§14.3 Invariant 3](../spec/014_concurrency.md)) forbids pluggable executor traits (*"There is exactly one fiber scheduler. It is part of the standard library. It is not a trait. It cannot be replaced."*).

With resolves both cleanly by building deterministic mode directly into its **single native fiber scheduler** (`rt/fiber_runtime.with`):

```with
use std.sim
use std.time
use std.testing.*

@[prop(trials: 100)]
fn cancel_timeout_and_handoff_under_sim():
    with sim.deterministic():
        let (tx, rx) = chan[i32](1)
        let started = time.now_ns()
        async scope s =>
            let producer = s.track(async:
                time.sleep(5.secs()).await
                tx.send(42)
            )
            let winner = select await:
                v = rx.recv() => v
                _ = time.timeout(10.secs()) => None
            assert_eq(winner, Some(42))
            producer.await
        assert_eq(time.now_ns() - started, 5.secs().ns)
```

The producer waits at `.await` before sending. Starting the sleep task alone would let the producer send immediately. The receiver wins at five virtual seconds, cancels the ten-second timeout and leaves the clock at five seconds.

The test harness enters `sim.deterministic()` before starting other fibers. Entry with active fibers panics. The single scheduler uses one worker and draws ready-queue choices, fair `select await` ties and timer ties from the active `Tape`. Biased selection keeps its specified source order. Time advances to the earliest deadline only when no fiber is runnable. With no runnable fiber, timer or pending simulated event, report a deterministic deadlock with each parked fiber's stack trace.

#### What the harness controls

Use stable logical task and event identities when recording the alternatives for each choice. Distinguish two replay mismatches:
- **Harness or generator `Drift` (hard error):** A changed generator fingerprint, a changed scheduler/host protocol version, or a different choice/alternative ordering under unchanged code under test (for example, reversing two ready tasks without changing draw widths) fails loudly as `Drift`.
- **Post-fix execution divergence:** Because the code under test drives scheduler and simulated-host choices during simulation, fixing a concurrency bug in the code under test can legitimately alter control flow (such as removing a `yield` or changing task wake order). Report the exact choice index where execution diverged from the recorded schedule and that the original failure did not recur — without misclassifying a valid fix as harness `Drift`, and without claiming the fix is proved across all schedules.

| Source of nondeterminism | Controlled by `Tape` / `wt1_`? | Rule |
|---|---|---|
| **1. Generated test inputs** | Yes | Drawn directly from `Tape` |
| **2. Fiber scheduler decisions** | Yes (inside `with sim.deterministic():`) | Drawn from the same `Tape` |
| **3. Simulated host events** (`SimFs`, `SimNet`, `SimClock`, `SimRandom`) | Yes (when substituted via `with`) | Fault injection, packet order, virtual time draw from `Tape` |
| **4. Application-owned PRNGs** (`std.rand.Rng.seeded(...)`) | **Never hijacked** | The test harness never interferes with local/application-owned RNGs (matching Blood's `std/rand.blood:10-44` separation); only ambient `std.rand.Random` service calls are redirected when the test explicitly substitutes `SimRandom` |
| **5. Uncontrolled external effects** (live OS I/O, threads, FFI, ASLR addresses) | **No** | Never claimed reproducible; `HostEffectful` tests are excluded from deterministic verdict caching |

#### What simulation establishes (R3)

With can reproduce explored executions when the harness controls all relevant inputs. Report the deadlocks, cancellation bugs and recovery violations found on those schedules. Successful simulation yields `Proof.Sampled` or `Proof.Bounded`. Only exhaustive exploration of a defined finite model (§4.3) can return `Proof.Proved` for deadlock freedom within that model.

Concurrent subsystems also require parallel stress and linearizability tests on real threads. A single worker cannot exercise weak memory ordering, OS preemption or races between cores.

### 4.2 Systematic Crash-Consistency Testing

Blood's `std.sim.SimDisk` / `SimFs` (`.reference/blood/std/sim/fs.blood:16-26, 2561`) models two-tier volatile vs. durable storage, `fsync` and parent-directory sync barriers, `ENOSPC`/`EIO`/`EINTR`, short writes, `ordered_volatile`, and 512-byte `subsector_tear`, and its KV crash suite (`.reference/blood/pkg/kv/crash_tests.blood:1-90`) cuts power at successive operations across `commit`, `flush`, `compact`, `blob_gc`, and `manifest_roll` — reopening after each cut and proving the recovered state matches a valid committed prefix of a reference model.

With adopts this same `SimDisk` / `SimFs` / `SimNet` simulation stack **and requires crash-consistency acceptance tests against With's own storage and toolchain infrastructure**:

| Interrupted operation (power loss at any write/rename/sync boundary) | Required recovered state |
|---|---|
| **`with get`** | Exact previous installation or complete verified new installation (never a partial or half-linked dependency) |
| **`with update`** | Consistent dependency graph, cache state, and `.with/lock.json` |
| **Compiler cache publication** (`BuildGraphCache`, incremental store) | Exact previous cache state or complete new entry (zero torn or corrupt artifacts) |
| **`.wo` bundle publication** | Atomic matching triad (`.wi`, `.o`, `.manifest` from one verified revision) |
| **Database / KV / WAL transactions** (std & user libraries) | Valid committed prefix matching the reference model (zero lost committed writes, zero torn transactions) |

- **Negative self-test mandate ([Law 10](../mission.md)):** Every crash-consistency suite must include a deliberate negative test (e.g., dropping one required `fsync` or directory sync, inspired by Blood's trap self-tests in `tools/bsqlite-trust/README.md:62-66`) verifying that the harness catches the missing barrier and fails loudly.

### 4.3 Pure-With `std.verify`: Model Checking, Temporal Liveness, Linearizability & Reachability

Extend the [v0.17 comparison library](017-blood-p1.md#differential-testing) (`Proof.Sampled`, `Violated`, `Unknown`) with exhaustive `Proved`, `Bounded`, model checking, temporal liveness, linearizability and reachability milestones (`verify.sometimes` wired into `--fuzz`), following Blood's `pkg/verify`. The model and its drivers are ordinary With library code.

```with
use std.verify.*

trait Model[S, A]:
    fn init(self: &Self, mut out: List[S])
    fn actions(self: &Self, state: &S, mut out: List[A])
    fn step(self: &Self, state: &S, action: &A) -> Option[S]
    fn check(self: &Self, state: &S, mut broken: List[FailureId]): ()

enum Proof[A]:
    Proved(stats: ProofStats)
    Bounded(states: usize, edges: usize, depth: usize, reason: StopReason)
    Sampled(accepted: usize, rejected: usize)
    Violated(id: FailureId, detail: str, witness: Witness[A], secondary: List[FailureId])
    Unknown(reason: UnknownReason, detail: str)
```

Five capabilities under one honest `Proof[A]` lattice:
1. **Exhaustive BFS + Symmetry Reduction (`trait Symmetric[S]`):** Explores finite state spaces with shortest-path `Witness.Trace`, returning `Proof.Proved` only when the full reachable state space of the model is exhausted.
2. **Temporal Liveness under Fairness (`trait Temporal[S, A, P, K]`):** `Eventually` (`<>P`), `AlwaysEventually` (`[]<>P`), `EventuallyAlways` (`<>[]P`), `LeadsTo` (`P ~> Q`) under `Weak`/`Strong` fairness via iterative Tarjan SCC search returning minimal `Witness.Lasso { stem, cycle }`.
3. **Conformance & Stuttering Refinement (`trait Sut[S, A]`, `trait Snapshot[Snap]`):** Verifies a real With implementation against its abstract `Model`.
4. **Linearizability (`spec.linearizable(calls)`):** Wing–Gong search with Lowe's memo over concurrent `Call` histories (including indeterminate calls), shrinking, and `wt1_` replay.
5. **Antithesis Reachability (`ReachTracker`), Groce Swarm Testing (`SwarmMask`), and Fail-First Mutation Gates (`verify.breaks`):** `reach.expect(.Sometimes, "compaction_triggered")` refuses vacuous green runs; `verify.assert_all_break([...])` proves planted mutants fail with the exact expected `FailureId` ([Law 10](../mission.md)).

---

## 5. Executable Preconditions, Postconditions, and Verified MIR Optimization — R4

### 5.1 What Blood Demonstrates

Blood supports executable `requires` / `ensures` contracts directly on functions, including throughout its standard library (`.reference/blood/std/bytes/ops.blood:581`):

```blood
pub fn std.bytes.find_byte(buf: [u8], from: u64, to: u64, needle: u8) -> u64
    requires from <= to && to <= buf.len
    ensures { r => r >= from && r <= to }
```

Blood enforces contract purity (`compiler/check/contracts/requires.blood`), refines scalar domains (`compiler/check/contracts/refine.blood`), verifies totality/termination (`compiler/check/cfg_passes/totality.blood`), integrates contracts into its deterministic zero-SMT prover (`compiler/prove/`), and tracks contract changes in its incremental query graph — demonstrated by `compiler/query/session/cutoff_tests.blood:448-475`, where tightening `fn leaf(x: u64) -> u64 requires x > 1` to `requires x > 3` immediately wakes and statically rejects `fn caller() -> u64 { leaf(3) }` with `ContractViolationStatic` without publishing the broken state.

With already has `require` / `check` ([D86](../meetings/README.md)), WCL foreign contracts ([§31](../spec/031_contract-language.md)), and the MIR validation pipeline. Connecting them under **one common contract model** lets With functions and foreign APIs share guarantees across package and FFI boundaries.

### 5.2 Approved With Syntax and Semantics (R4)

Uses With's existing implicit `it` (and explicit `r => ...` when nesting `it`, per [§9.3.1](../spec/009_functions.md#931-implicit-it-parameter)):

```with
pub fn find_byte(buf: []u8, from: usize, to: usize, needle: u8) -> usize
    requires from <= to and to <= buf.len()
    ensures it >= from and it <= to:
    ...
```

**Eight governing rules (R4, balancing Laws 1, 3, 4, 6, 7, and 11):**

1. **Common contract model shared with WCL:** `requires` and `ensures` are part of the same unified contract model as WCL ([§31](../spec/031_contract-language.md)) — sharing runtime failure formatting, `.wi` serialization, and MIR prover facts across both native With boundaries and foreign boundaries (pairing directly with **R9**).
2. **Infer from visible implementations internally:** Within a package, the MIR prover propagates interval and relational facts (`from <= it <= to`, `idx < buf.len()`) directly from visible function bodies — programmers never need to annotate private helpers just to remove bounds checks ([Law 1](../mission.md), [Law 6](../mission.md)).
3. **Declare guarantees that must survive package boundaries:** `requires` and `ensures` on `pub fn` are part of the function's `.wi` interface contract ([Law 6](../mission.md)).
4. **Pure and terminating predicates:** Contract expressions must be pure (no ambient services, no mutation, read-only intrinsics only) and terminating (totality-checked, matching Blood `totality.blood:55-64`).
5. **Explicit blame rules:**
   - **Failed preconditions (`requires`) identify the caller** (reporting the call site and the violated clause).
   - **Failed postconditions (`ensures`) identify the implementation** (reporting the returning function, return site, and violated clause).
6. **Runtime fallback & strict optimizer soundness:** Contracts are **strictly opt-in** and never force callers into mandatory proof ceremony ([Law 1](../mission.md), [Law 11](../mission.md)):
   - If the prover **proves** a predicate holds -> zero runtime check emitted.
   - If the prover **disproves** a predicate statically (e.g., `leaf(3)` against `requires x > 3`) -> compile-time error (`ContractViolationStatic`).
   - If the prover **cannot decide** statically -> With emits a checked runtime assertion (`check` / trap) automatically ([Law 4](../mission.md), [Law 7](../mission.md)).
   - **Optimizer gate:** A postcondition (`ensures`) becomes available to downstream callers and the MIR optimizer **only after static proof or runtime enforcement on every applicable return path** of the implementation.
7. **Incremental invalidation of dependent proofs:** `requires` and `ensures` clauses are part of a declaration's `Signature` facet. Changing a contract wakes every dependent caller, re-runs static discharge, and refuses to publish if any caller is now statically disproved (matching Blood `cutoff_tests.blood:448-475`).
8. **Zero-SMT deterministic prover + unforgeable `VerifiedUnit` codegen gate:**
   - **Prover (`compiler/prove/` architecture):** Closed integer intervals + checked `i64` difference-constraint graphs (Bellman–Ford / SPFA) + bounded boolean reasoning (`MAX_BOOL_STEPS = 512`). Strictly deterministic with zero external SMT solver and zero wall-clock timeouts — preserving With's `stage2 == stage3` fixpoint invariant ([Law 8](../mission.md)). Verified against a standalone zero-search witness replay oracle ([Law 10](../mission.md)).
   - **`VerifiedUnit` token (`compiler/emit/direct/bucket.blood:153-191`):** `Codegen` and `CCodegen` accept only a `VerifiedUnit` minted by `MirValidate` + the prover, making it a compile-time error in the compiler itself to bypass MIR verification ([Law 3](../mission.md), [Law 7](../mission.md)).

---

## 6. Incremental Compiler Architecture, Cache Soundness & Native Verdict Caching

With already has a solid three-stage plan in [`incremental-compilation.md`](incremental-compilation.md) and [`017-executable-cache.md`](017-executable-cache.md). Blood's `compiler/query/` and `compiler/drive/test_run/` contribute **six concrete upgrades** — with two critical adaptations for With's native execution model and observable source locations.

### 6.1 First-Class Negative / Absent Dependencies

In Blood (`pkg/core/query.blood:23-26`, `compiler/query/recorder.blood:142-190`), every query observation records:

```with
enum Presence:
    Absent
    Present(digest: Digest256)

type QueryRead {
    selector: Selector,
    seen: Presence,
}
```

Whenever name resolution, method lookup, trait-impl search, or WCL progressive name shortening ([`interop-deterministic-contract-generation.md`](interop-deterministic-contract-generation.md)) succeeds **because a competing declaration does not exist**, recording `Presence.Absent` makes that absence an exact invalidation edge. Adding `image_width` later triggers `Absent -> Present` and wakes only the consumers that relied on its absence.

### 6.2 Semantic Candidate Buckets

Index methods and trait impls into sorted candidate buckets keyed by `(TargetType, TraitOrMethodName)` (`InputKind.Candidates`, `compiler/store_v2/model.blood:271-308`) instead of depending on whole-module declaration lists. Adding `impl Display for Foo` dirties only `Foo`'s bucket and wakes zero callers of `Bar`.

### 6.3 Foreign-Form Firewall & Span-Aware Presentation Invalidation

- **Foreign-form firewall (`compiler/query/recorder.blood:96-109`):** Checking body B can **never** read body A's AST — only A's settled interface facets (`Signature`, `Contracts`, `Layout`, `Fields`, `Writes`, `Uses`, `MaySuspend`), making [Law 6](../mission.md) mechanical inside Sema.
- **Span-aware presentation invalidation (respecting `src()` and debug info):**
  - With's [`src()` intrinsic](../spec/017_metaprogramming.md#L497) (`src/Sema.with:5300`, `src/Codegen.with:502`), panic/assert source locations, and `-g` debug info make line numbers **observable program inputs**. Adding a single comment line above `src()` changes its runtime output from line 15 to line 16.
  - Split each declaration into `(interface_stem, canonical_body_stem, span_table, doc_sidecar)`:
    - **Doc comments (`///`):** Stored in `doc_sidecar`; editing them never dirties signature-only callers or codegen.
    - **Formatting, whitespace, and non-doc comments:** Change only `span_table`. Bodies that do **not** observe source spans skip re-checking and codegen completely. Bodies that **do** observe source spans record an explicit `QueryRead` on their `span_table` and recompile cleanly when their observed lines move.
- **Canonical zero-alloc sorted cache keys (`pkg/core/cache.blood:131-212`):** Sort `QueryRead`s deterministically by selector bytes, fail loudly (`Inconsistent`) on contradictory reads in one wave, and reject non-canonical keys on decode.

### 6.4 SCC Fixed-Point Rings & Unique-Minimum Early Cutoff

Same-SCC cyclic dependencies (D89/D93 numeric demands, `may_suspend`, internal `uses`) iterate to fixed point in `memo.peers` (failing loudly on non-convergence, never publishing partial state). On small edits, evaluate the unique minimal dirty SCC node first and propagate only along output facets whose digest actually changed (`compiler/query/wave/selection_cutoff.blood`).

### 6.5 Mechanical Detection of Missing Cache Inputs (Lexer-Based Env-Var Drift Test)

Adopt Blood's env-var drift test (`.reference/blood/compiler/drive/env_knobs.blood:1-80`, `compiler/drive/test_run/verdict_env_drift_tests.blood:1-120`):
- Maintain one sorted registry table (`src/compiler/EnvKnobs.with`) classifying every compiler and runtime environment variable into four categories: `Compilation`, `Execution`, `Diagnostics`, `Presentation`.
- Add a compiler test lane that lexes all non-test `src/`, `rt/`, `lib/`, and `build/` sources using With's own `Lexer` (`src/Lexer.with`), decodes string literals and interpolated strings, and **fails the test lane** if any `WITH_*` or host environment-variable lookup is unclassified, if an unlisted dynamic prefix builds env names, or if a stale table entry is no longer referenced.

### 6.6 Native Test Verdict Caching & `--reaching` Selection

With's existing verdict store (`src/BuildGraphCache.with:490-615`, [D50](../meetings/README.md)) currently hashes whole `src/` and `lib/` trees, invalidating all verdicts on any edit. Blood's verdict system (`compiler/drive/test_run/verdicts.blood:1-80`, `native_verdict_tests.blood:1-100`, `compiler/query/close/test_schema.blood:14-60`) gives us per-test cone-keyed verdicts and `--reaching` selection — with one crucial native-execution correction:

- **Why native verdicts are never target-independent:** Blood caches `Pure` tests target-independently only because its BIR VM executes them portably. **With executes native machine code.** A passing ARM64 native run cannot prove that the x86-64 backend generated valid instructions, even for a mathematically pure function.
- **Sound With verdict key design:**
  1. Retain the **5-tier static classification** derived from Sema's `uses` + concrete `host_reach`: `Pure` (no ambient services, no globals/IO, no target layout reads), `TargetPure` (reads `sizeof`/target ABI), `Sandboxed` (only in-memory/sim providers, `host_reach == 0`), `RunDependent` / `HostEffectful` (real OS services, live FFI, or uncontrolled host I/O — **never cached**).
  2. **Target-independent caching applies *only* to pure comptime-evaluator runs** (if/when executed in the target-independent `ComptimeEval` engine).
  3. **Every native test verdict** keys on: per-test **transitive dependency cone digest** (all reached defs, runtime roots, ABI, and native link/C-header inputs, refusing caching on uninspectable objects or C init sections as in Blood `verdicts.blood:60-72`, `native_verdict_tests.blood:55-95`), **target triple, backend (LLVM vs. C), compiler image fingerprint, runtime generation, optimization/codegen flags**, and every `Compilation` / `Execution` env var from the §6.5 drift-checked registry.
  4. **Never cache failures; revoke on non-pass:** `PartialReplay` replays cached passing verdicts while executing invalidated or effectful tests; non-default runs (`--fuzz`, `--seed`, `--replay`, `--failed`) open the store `RevokeOnly` so any failure immediately revokes stale entries (`verdicts.blood:35-46`).
  5. **`with test --reaching [--all-reaching]`:** Runs sibling tests plus 1-hop reverse-closure tests from the dependency graph (capped at 500 unless `--all-reaching`).

### 6.7 Incremental Differential Fuzzer & Deliberate Deferral

- **`tools/diff_fuzz.with --incremental --bisect`:** Generates multi-step edit histories, asserts warm incremental builds match cold builds byte-for-byte (via `std.verify.compare`), shrinks failing edit chains with `ddmin`, and bisects which cache layer diverged.
- **Deliberately deferred:** Blood's custom ARM64/x64 dev backend and `MAP_JIT` binary patcher (`compiler/asm/`, `compiler/dev_arm64/`). As [`incremental-compilation.md`](incremental-compilation.md) §2 measured, linking in With is ~0.15 s; Stage 1–3 query caching removes >85% of rebuild time without maintaining a second native code generator.

---

## 7. Direct Slice Exports, Bidirectional WCL, Single-Call Disjoint Borrowing, and Tooling Gems — R5–R9

### 7.1 Direct Slice Exports (`R7`), Bidirectional WCL (`R9`), and Blood `words` Fixture

1. **Direct slice parameters on `@[c_export]` (R7):**
   Currently `validate_c_export_signature` (`src/SemaCheck.with:6904-6914`) rejects `[]T` (`TY_SLICE`). Under **R7**, With directly supports slices on `@[c_export]`:
   ```with
   @[c_export("count_words")]
   fn count_words(text: []u8) -> usize:
       ...
   ```
   A dedicated ABI specification will define:
   - The expanded `(const T* ptr, size_t len)` / `(T* ptr, size_t len)` C ABI (and exact mutability / `const` rules),
   - Generated `--emit-header` declarations matching that ABI verbatim,
   - Target-specific entry validation (adopted from Blood `compiler/llvm/ffi/trampoline.blood:192-360`): accept `(null, 0)` as empty; trap `(null, n > 0)`; check `len * sizeof[T]()` overflow and `ptr + bytes` address-space wrap; validate incoming `bool` and `@[repr(C)]` enum discriminant tags; check pairwise buffer disjointness (`tramp_disjoint`) whenever two C-supplied buffers cross `@[c_export]` and at least one is mutable (`noalias`),
   - **Honest C-caller responsibility ([Law 4](../mission.md)):** the compiler validates every representable entry condition (null, overflow, wrap, tags, pairwise overlap), while C callers remain responsible for supplying accessible memory of the declared extent.
2. **WCL for exported functions (R9):**
   Currently [§31.10](../spec/031_contract-language.md#3110-verification) resolves contract `c_name` references strictly against imported functions. Under **R9**, WCL is extended to govern `@[c_export]` functions as well — allowing With to describe both sides of a foreign boundary with one contract language (covering raw `(ptr, len)` `buffer` clauses, disjointness, nullability, ownership transfer, and unifying cleanly with R4 `requires`/`ensures` and R7 slice exports). On the C-import side, WCL also statically rejects With callers passing aliasing mutable buffers to foreign parameters declared disjoint (Blood `foreign_noalias_pairs`, `compiler/check/foreign/bridge.blood:304-315`).
3. **Expanded Blood `words` WCL Acceptance Fixture** (`.reference/blood/examples/c-host/words.blood:1-74`, `README.md:1-39`):
   Build Blood's small multi-threaded `words` library as a permanent WCL acceptance corpus covering all exported behaviors plus Blood's documented trap/cleanup rules:

   | Exported call | Required WCL & safe-wrapper behavior |
   |---|---|
   | `words_count("")` | Successful `0` (distinguished from trap) |
   | `words_average("")` | Division-by-zero trap returning `0`, detected via immediate same-thread `blood_last_trap_code()` |
   | `words_average("a bbb")` | Successful `2` |
   | `words_tidy(text, out)` with insufficient `out` buffer | Returns full needed byte count (`tidied.len()`), cleanly distinguished from bytes actually initialized in `out` (`min(out.len(), needed)`) |
   | `words_each(text, visit, context)` | Borrowed C callback + user `context` pointer; callback may re-enter the library, and any trap inside the callback must be read before returning because outer normal return resets the trap code to `0` |

   Crucially, `examples/c-host/README.md:30-35` documents that a Blood trap **skips `defer` cleanup** (leaking call-scoped memory) and that **any subsequent call on the same thread overwrites** the thread-local trap state. WCL must model immediate post-call trap inspection, intervening-call prohibition, output-vs-needed length separation, and the trap-leak caveat before exposing a safe With wrapper.

### 7.2 `@[repr(C, nopad)]` (R5)

Adopted from Blood (`skills/blood/examples/idioms.blood:62-68`):

```with
@[repr(C, nopad)]
type Vertex {
    pos: [f32; 3],
    color: u32,
}
```

Preserves natural C alignment (unlike `@[repr(packed)]`, [§16.4](../spec/016_ffi.md)) while refusing compilation if the layout introduces **interior padding**, **trailing padding**, or **padding within nested aggregates** ([Law 4](../mission.md), [Law 7](../mission.md)).

### 7.3 Single-Call Disjoint Borrowing — Conditionally Approved (R8, Preserving D178 & D82)

With's ownership model already provides:
- **[D178](../meetings/README.md)** (`2026-10-31-D178-per-field-mutation-footprints-at-full-depth.md`): per-field mutation footprints at arbitrary depth within a package (holding a view of `g.name` while a helper mutates `g.score` is already accepted; mutating a parent of the viewed field is already rejected).
- **[D82](../meetings/README.md)** (`2026-10-01-D82-a-drop-runs-after-an-explicit-field-vacate-the-field-is-its-empty-value.md`): explicit field vacate and refill where a vacated field holds its valid empty value and the destructor still runs on drop — **deliberately preserved** (rejecting Blood's must-refill-before-return rule).

However, [§3.2](../spec/003_borrowing.md#32-aliasing-rule) currently enforces same-call exclusivity across the whole place, rejecting `update_score(mut g, &g.name)` even when `update_score`'s D178 footprint only mutates `g.score`. Under **R8** (inspired by Blood's `check_heap_args`, `.reference/blood/compiler/own/check/calls.blood:40-64`):

| Pattern | Before R8 | Under R8 |
|---|---|---|
| Hold view `let n = &g.name` across helper mutating `g.score` | Accepted (D178) | Unchanged |
| Mutate parent of viewed field | Rejected (D178) | Unchanged |
| Explicit field vacate + later refill (empty value if not refilled) | Supported (D82) | Unchanged |
| **Pass `mut g` alongside `&g.name` in the same call** (`update_score(mut g, &g.name)`) | Rejected (§3.2) | **Accepted within a package** when (1) the compiler establishes that sibling argument `reads`/`writes` are strictly disjoint from the `mut` parameter's D178 `writes`, **and** (2) codegen preserves corresponding ABI aliasing guarantees (never emitting whole-aggregate LLVM `noalias` covering bytes observed through a sibling argument). Whole-object `f(mut g, &g)` remains rejected; cross-package `pub fn` calls remain whole-object conservative per [Law 6](../mission.md). |

### 7.4 Semantic Lints (Test Quality & Cache-Key Soundness)

Adopted from Blood (`compiler/lint/rules/{test_quality,cache_key,silent_catch}.blood`) into `with check` / `with analyze`:
- **Test-quality lints:** `assertless-test` (follows same-file helpers via reverse BFS), `conditional-assert` (branch or possibly-empty loop skips all assertions), and `sleep-in-test` (wall-clock `time.sleep` in a `@[test]` outside `with std.sim.deterministic():`).
- **Compiler cache-key soundness lints (for `src/` and `build/`):** Mechanically enforce [D49](../meetings/README.md) / [D50](../meetings/README.md) — flag hashing unsorted collections, unframed string concatenation in hash builders, truncated digests (`< 32` bytes), duplicate domain tags, and optional fields hashed without an `else` discriminator (`CacheKeySilentSomePack`).
- **Opt-in `[lint]` rules:** `wildcard-enum-match`, `remove-front-in-loop`, `blocking-sleep-in-task`, and release/publish `dbg` diagnostics (opt-in/configurable per [Law 11](../mission.md)).

### 7.5 Typed AST Find/Replace (`with find` / `with rewrite`)

Modeled on Blood's `compiler/find/pattern.blood` and `compiler/rewrite/{pass,migration}.blood`: `with find '$x.push($y)'` matches typed expression patterns against Sema-resolved symbol IDs rather than regexes, and declarative `Migration` passes power version upgrades and mechanical codebase refactors.

### 7.6 Diagnostic Polish, `dbg(expr)` (R6), and Self-Telemetry

- **Compact / agent-friendly diagnostics:** When stdout/stderr is non-TTY (or `--format=compact`), omit decorative blank caret rails while keeping exact `file:line:col` and upstream callee-error pointers instead of cascading noise (Blood `compiler/diag/render/fault.blood:10-58`).
- **`dbg(expr)` (R6):**
  ```with
  let result = dbg(calculate(input))
  ```
  Evaluates `expr` **once**, prints its source text, file/line, and formatted value to stderr, and **preserves ownership and borrowing semantics** (including borrow origins for views). Release-build and package-publication warnings for `dbg` are **configurable lints** rather than a hardcoded compile error in external dependencies ([Law 11](../mission.md)).
- **Compiler self-perf alarms (`WITH_PERF_WARN=1`):** Emits a single-line warning when unaccounted phase wall time exceeds 25% (>1 s) or when a build-cache layer experiences unexpected bypasses (Blood `compiler/diag/perf_alarms.blood:1-194`).

---

## 8. Blood Features Explicitly Rejected (and Why)

| Blood feature | Evidence in `.reference/blood` | Why With rejects it |
|---|---|---|
| **Manual linear resource disposal** (`defer close_quiet(move fd)`, `Vec.new_linear`, 5 `Shared.release*` variants) | `compiler/dev/worker.blood:180-224`, `pkg/grpc/reactor_server.blood:809-858`, `pkg/bsqlite/session/control.blood:257-259` | Violates With's core identity ("a resource lives in its scope and is released when the scope ends") and [Laws 1, 5, 14](../mission.md). |
| **Affine `str` & explicit `.clone()` everywhere** | 15,994 `.clone()` calls in non-test `compiler/` + `pkg/`; `get`/`get_view`/`get_cloned`/`get_view_str` split (`docs/guide/traps.md:26-38`) | Violates [Law 1](../mission.md) and [D111](../meetings/README.md) (`str` is a value). |
| **Mandatory `needs { ... }` everywhere + `provide { SystemFs }` at roots/exports** | `pkg/bsqlite/cabi/abi.blood:60-143`, `compiler/dev/worker.blood:45, 92` | Violates [Law 1](../mission.md) and [Law 6](../mission.md): private bodies infer services; `main` defaults to live host services. |
| **Manual transitive `Grant { via: [...] }` bookkeeping in manifest** | `compiler/drive/packages/cli_update_diff_tests.blood:60` | Violates [Law 1](../mission.md) and R2: programmers authorize authority; With automates transitive graph bookkeeping. |
| **Separate `provide` keyword** | `compiler/syntax/parse/expr.blood:413-424` | Violates [Law 9](../mission.md): With uses deliberate `with Service = expr:` within `with`. |
| **Auto-activating services on `with expr as name:`** | *(Rejected design from Revision 1)* | Violates [Law 14](../mission.md): silently changes meaning of existing §7.3 Form 3 bindings if a type later implements a service. |
| **Typed `fails { E1, E2 }` effect rows** | `docs/guide/effects.md:5-54` | Violates [Law 9](../mission.md): With already owns `Result[T, E]`, `error E from A, B`, `?`, `??`, `errdefer`. |
| **No imports (fully-qualified paths everywhere)** | `docs/guide/traps.md:41` | Violates [Law 1](../mission.md). |
| **Pluggable `Tasks` executor trait & VM-only deterministic fibers / shrinking** | `docs/guide/concurrency.md:5-6`, `compiler/runner/selected_test_exec.blood:222, 946` | Violates [§14.3 Invariant 3](../spec/014_concurrency.md) and fractures native vs. VM test semantics. |
| **Target-independent caching of native test verdicts** | `compiler/drive/test_run/verdicts.blood` (sound in Blood only because `Pure` runs on its BIR VM) | Unsound for native codegen: an ARM64 pass cannot prove x86-64 machine code is correct ([Law 7](../mission.md)). |
| **Must-refill vacated field before return** | `docs/features/ownership-spec.md:83-87` | Conflicts with [D82](../meetings/README.md) (With's vacated fields intentionally hold valid empty values and still run `Drop`). |
| **Hardcoded compile error for `dbg(expr)` in external deps** | `skills/blood/references/language.md:83` | Conflicts with [Law 11](../mission.md) and R6 (a dependency can call `eprint`; use configurable lints instead). |
| **Mutable-by-default `let` & unseeded `Map`** | `docs/blood-defaults.md:22-30`, `pkg/bsqlite/README.md:40` (all-zero SipKey!) | Violates With's `let`/`var` guardrail and safety-by-default ([Law 4](../mission.md)). |
| **Zero-sentinel C-export trap return** | `pkg/bsqlite/cabi/abi.blood:21-22` (`BSQLITE_OK = 1, BSQLITE_TRAP = 0`) | Distorts C APIs; describe error protocols in WCL instead. |
| **Borrow-by-default parameters & `from { ... }` lender clauses** | `pkg/core/query.blood:43`, `compiler/check/cfg_passes/totality.blood:25-29` | Violates [D110](../meetings/README.md) and reintroduces lifetime-style annotations. |
| **Host system Clang & 56–71 KB shell scripts** | `README.md:54, 152`, `tools/ci-select-compiler-tests.sh` | Violates [Law 8](../mission.md) and [D171](../meetings/README.md). |

---

## 9. Mission Fit (`docs/mission.md`, Laws 1–14)

Every governing Law's *Test* question from [`docs/mission.md`](../mission.md) is quoted verbatim and answered below:

- **Law 1** — *Test: does this make the programmer state something the compiler can establish, or something with no consequence?*
  Internal `uses` inference, default live host wiring at `main`, automatic transitive capability provenance bookkeeping, internal MIR range/relational inference, `@[derive(Arbitrary)]`, direct `[]T` on `@[c_export]`, and single-call disjoint borrowing ask for zero redundant annotations. Only genuine choices (substituting `with Fs = MemFs.new():`, authorizing host dependency capabilities, spelling `pub` package `uses`/`requires`/`ensures` contracts) are spelled.
- **Law 3** — *Test: do two stages work this out, or does a stage decide something it doesn't own?*
  Sema owns service inference, concrete-provider `host_reach`, contract checking, and query facts; MIR owns lowering, deterministic proofs, and `VerifiedUnit` minting; Codegen accepts only `VerifiedUnit`, monomorphized calls, and exact aliasing metadata from Sema/MIR. The foreign-form firewall and `VerifiedUnit` make single-ownership mechanical.
- **Law 4** — *Test: what happens if this inference is wrong?*
  Service inference only widens requirements; default-deny external capabilities and `Presence.Absent` tracking fail closed; `Fs.sync` carries no silent no-op default; unproved `requires`/`ensures` fall back to runtime checks and postconditions feed optimization only after proof or enforcement on every return path; `tramp_disjoint` and slice entry checks trap rather than permitting UB while stating C-caller memory responsibility honestly; native `allow_ffi` is honestly declared non-sandboxed.
- **Law 5** — *Test: does this operation create an owner the type system does not know about?*
  No. Ambient services are always observed (`&Provider`, [D87](../meetings/README.md)); providers remain owned by their `with` scope and drop deterministically in LIFO order; `dbg(expr)` preserves single ownership and borrow origins; single-call disjoint borrowing preserves exclusive mutation over mutated fields and ABI aliasing guarantees; [D82](../meetings/README.md) vacate semantics remain intact.
- **Law 6** — *Test: is the programmer promising something to a reader who cannot see the body? Then spell it. Otherwise never.*
  Directly governs `uses`, `requires`/`ensures`, and single-call disjoint borrowing: all three are inferred freely inside a package, while only explicit public promises (`uses`, `requires`, `ensures`) cross `.wi` package boundaries.
- **Law 7** — *Test: did I make the success condition true by doing the work, or by redefining it?*
  Native shrinking and native virtual-time fibers eliminate VM-only loopholes; deterministic simulation reports `Proof.Sampled`/`Bounded` rather than falsely claiming universal deadlock freedom; `StrictReplay` refuses `Drift`; native verdicts always key on target/backend/compiler/runtime; `AllRejected` and `ReachTracker.expect(.Sometimes, ...)` block vacuous passes; negative self-tests prove crash-consistency harnesses fail on missing `fsync`s; `VerifiedUnit` blocks unverified IR.
- **Law 8** — *Test: does carrying this remove an environmental dependency from an ordinary build, or does it just add a tool?*
  `std.sim`, `std.verify`, `Tape` shrinking, zero-SMT MIR prover, lexer env-drift test, and `with caps` are pure self-hosted With with zero external SMT solver or host-tool dependency.
- **Law 9** — *Test: is this route still the unique way to say something, or a habit?*
  Extends `with` (`with S = expr:`) rather than adding `provide`; extends `@[test]` rather than adding a `prop` keyword; uses `it`/`=>` in `ensures`; unifies `requires`/`ensures` and exports with WCL; keeps `Result` + `?` rather than `fails` rows; keeps the single native fiber scheduler rather than adding executor traits.
- **Law 10** — *Test: what program would fail if this rule were quietly lost? If there is none, write it before the rule lands.*
  Directly enforced by `std.verify.compare`, `verify.breaks` fail-first mutation gates, `ReachTracker`, negative crash-consistency self-tests, the lexer-based env-var drift test, `assertless-test`/`conditional-assert`/cache-key lints, and `--incremental --bisect` differential fuzzing.
- **Law 11** — *Test: is this needed to keep a guarantee, or does it only protect the programmer from themselves?*
  Host capability ceilings, `tramp_disjoint`, `@[repr(C, nopad)]`, `StrictReplay` drift checks, and `VerifiedUnit` defend real safety/ABI/soundness guarantees; `requires`/`ensures` are strictly opt-in with runtime fallback; `dbg(expr)` release/publish diagnostics and style/perf rules are configurable lints.
- **Law 12** — *(The programmer has the last word on what the compiler cannot see.)*
  Root `with.toml` authorizations for host capabilities, `allow_ffi`, `allow_callbacks`, and `allow_unsafe` record explicit human authorization, surface every delta on `with update`, and pair with bidirectional WCL contracts across foreign boundaries.
- **Law 13** — *Test: does this change what the program means, or only how it looks? If only how it looks, the compiler has no opinion and `with fmt` owns it.*
  All new declarations follow colon/brace equivalence; span-aware presentation invalidation skips recompiling bodies that do not observe source locations while honestly recompiling those that call `src()` or emit debug spans.
- **Law 14** — *Test: What can the caller observe, rely on, or still do before and after? For every difference, where did the program authorize it?*
  Ordinary `with expr as name:` bindings remain untouched and never activate services; ordinary programs compile to direct `Live*` host calls with zero observable change; substitution occurs only at an explicit `with S = expr:`; deterministic scheduling occurs only inside `with std.sim.deterministic():`; application-owned PRNGs are never hijacked; dependency authority changes only when the programmer authorizes them.

*(Law 2 introduces no new demand-propagation mechanism here.)*

---

## 10. Rulings Summary (R1–R9)

All nine rulings below reflect Eric's approved directions and amendments on 2026-12-29. Exact normative specification wording for each affected spec section will be brought for blessing before editing `docs/spec/`.

| ID | Topic | Status | Key Amendments / Conditions | Spec sections affected |
|---|---|---|---|---|
| **R1** | Replaceable `service`s (`with S = expr:`) + `uses` + `.wo`/`.wi` | **Approved with amendments** | Absent `uses` = no ambient service requirements (not "pure"); cover `Drop`, callbacks, trait dispatch, and `fn` values; preserve generic/`comptime` `.wi` bodies; no silent no-op default on `Fs.sync`. | §7.3, §7.5, §9.1a, §18.5 |
| **R2** | Dependency capabilities + `with get`/`with update` gates + `with caps` | **Approved with amendments** | Deliberate authorization with **automatic** transitive graph/provenance bookkeeping (no hand-maintained `via` lists in `with.toml`); isolate abstract `uses Fs` against `MemFs` (`host_reach == 0`) from real host `LiveFs`. | `with.toml`, CLI |
| **R3** | Stabilized test attrs, `@[prop]`, `@[budget]`, `expect`, `std.verify.compare`, native `sim.deterministic()` | **Approved** | Differential testing, shrinking, and strict replay are Milestone 1; deterministic simulation reports `Proof.Sampled`/`Bounded` (reproducibility for explored executions), reserving `Proof.Proved` for exhaustive finite-model verification. | §14.3, §29.14 |
| **R4** | Executable `requires` / `ensures` contracts + MIR prover | **Approved with amendments** | Idiomatic `ensures it >= from and it <= to` (with `=>` when naming); failed `requires` blames caller; failed `ensures` blames implementation; postcondition enters optimizer only after proof or runtime enforcement on every return path; shared contract model with WCL. | §9, §31 |
| **R5** | `@[repr(C, nopad)]` | **Approved** | Checks interior padding, trailing padding, and padding within nested aggregates while preserving natural C alignment. | §16.4 |
| **R6** | `dbg(expr)` | **Approved (modified)** | Evaluates once, prints source + value, preserves ownership & borrow origins; release and publication diagnostics are configurable lints (no hardcoded external-dep compile error, per Law 11). | Prelude, lints |
| **R7** | Direct slice exports on `@[c_export]` | **Approved** | Support `[]T` directly on `@[c_export]` via a dedicated expanded `(ptr, len)` C ABI specification covering `--emit-header` and target-specific entry validation; C callers remain responsible for accessible memory of the declared extent. | §16.5 |
| **R8** | Single-call disjoint borrowing | **Approved conditionally** | Amend [§3.2](../spec/003_borrowing.md#32-aliasing-rule) within a package where the compiler establishes disjointness (D178) **and** preserves corresponding ABI aliasing guarantees (no unsound whole-aggregate LLVM `noalias`); preserve [D82](../meetings/README.md). | §3.2, §3.6 |
| **R9** | WCL for exported functions | **Approved** | Extend [§31.10](../spec/031_contract-language.md#3110-verification) so WCL governs exported functions as well as imports, unifying both sides of foreign boundaries under one contract language. | §31.10 |

---

## 11. Prioritized Implementation Roadmap

The v0.18 work follows [Priority 1 in v0.17](017-blood-p1.md#priority-1-implementation-and-acceptance). Each priority below includes its acceptance tests.

### Priority 2 — Replaceable Services & Binary-Package Specialization *(R1)*
1. Parser, Sema, and MIR monomorphization for `service`, `impl Service for T` (`..` forwarding), `bundle`, deliberate `with S = expr [as name]:` / `with (S1, S2) = expr:` syntax (leaving Form 3 `with expr as name:` untouched), internal inference, `pub` `uses` verification, and full provider lifecycle/identity/cycle/cancellation/`Drop`/callback/trait/`fn`-value rules (§2.4).
2. Extend `.wo` bundle emission/loading (`.wi` instantiable bodies for `uses`-bearing `pub fn`s and their `uses`-bearing private callees while preserving existing generic and `comptime` `.wi` bodies; `.o` direct compilation for default `Live*` and service-free private helpers).
3. Wrap `std.fs`, `std.time`, `std.rand`, `std.env`, `std.io`, `std.net`, and `std.process` over default `Live*` services and ship `MemFs`, `SimClock`, `SeededRandom`, `MemEnv`, `OverlayEnv`, `CaptureStdio`, `SimDisk`, and `SimNet`.
- **Verification:** Zero-overhead check (default `LiveFs` binary emits direct calls, zero vtables); Form 3 non-activation regression test; shared vs. independent provider identity & LIFO partial-init-failure tests; **precompiled `.wo` consumer test substituting unknown `MemFs` with zero producer source rebuild**.

### Priority 3 — Deterministic Native Simulation & Crash-Consistency Testing *(R3)*
1. Add deterministic single-worker dispatch + virtual monotonic clock inside `rt/fiber_runtime.with`, activated by `with std.sim.deterministic():`, wired to `Tape` for strict `wt1_` replay and instant deadlock diagnostics (reporting `Proof.Sampled`/`Bounded`).
2. Build crash-consistency acceptance suites over `SimDisk`/`SimFs` cutting power across successive operations for **`with get`**, **`with update`**, **compiler cache publication**, **`.wo` bundle publication**, and **DB/WAL transactions**, each paired with a negative self-test (dropped `fsync` must fail).
3. Pair deterministic concurrency suites with genuine multi-threaded parallel stress + linearizability tests.
- **Verification.** Replay the same controlled schedule on macOS, Linux and Windows. Check that the producer sends at five virtual seconds and the cancelled timeout never advances the clock. Require `Drift` after changing the scheduler version and, separately, after reversing two ready tasks with unchanged draw widths. Removing a required `fsync` must fail the recovery test. Changing the harness seed must leave an independent application PRNG untouched.

### Priority 4 — Dependency Capabilities, `with update` Authority Deltas & `with caps` *(R2)*
1. Parse dependency capability authorizations in `src/compiler/ProjectConfig.with`; extend `.with/lock.json` to automatically record resolved transitive `via` chains, justifications, native inputs, and WCL hashes.
2. Implement concrete-provider `host_reach` verification (allowing `uses Fs` packages instantiated exclusively with `MemFs` to run with `capabilities = []` while refusing ungranted `LiveFs` reach).
3. Add fail-closed exit-3 authority gates to both `with get` and `with update` (with `--dry-run` before/after authority diffs) and ship `with caps [--json]`.
- **Verification.** Exercise each decision independently.
  - Install `config_parser` with `capabilities = []` and compile a caller using `MemFs`. Change only the provider to `LiveFs`. Compilation must fail until `fs` is granted. Revoke the grant and repeat with a warm cache and the precompiled default specialization.
  - Allow the test library and its callback symbol. From inside `with Fs = MemFs.new():`, have C call back into a package without `fs`. Refuse a callback reaching the default `LiveFs` through a helper. Accept the same operation with a callback-local `MemFs`.
  - Grant runtime `fs` and withhold approval for a build hook. Require exit `3` before the hook runs. Exercise hidden `unsafe`, undeclared callbacks and unapproved capability, FFI and WCL changes on update. Verify the manifest, lock and active installation remain unchanged.

### Priority 5 — Incremental Dependency Tracking, Env-Var Drift Test & Native Verdict Caching *(extends `incremental-compilation.md`)*
1. Add `Presence.Absent` tracking, semantic candidate buckets, foreign-form firewall, span-aware presentation invalidation (respecting `src()` and `-g`), and SCC early cutoff to Stage 3 Sema queries.
2. Implement `src/compiler/EnvKnobs.with` and the lexer-based env-var drift test lane scanning non-test `src/`, `rt/`, `lib/`, `build/`.
3. Upgrade `BuildGraphCache.with` verdict caching to 5-tier static classification + per-test cone digests keyed on target, backend, compiler, runtime, optimization settings, native inputs, and classified env vars + `PartialReplay` + `with test --reaching`.
4. Add `tools/diff_fuzz.with --incremental --bisect` comparing warm incremental builds against cold compiles.
- **Verification:** Comment edit above `src()` updates line output while unrelated span-independent bodies skip codegen; adding an unclassified `WITH_FOO` read fails the drift test; warm vs. cold byte-identical builds across diff-fuzzed edit histories.

### Priority 6 — Executable Contracts (`requires`/`ensures`), Zero-SMT Prover & `VerifiedUnit` *(R4)*
1. Parse, typecheck, and totality-check `requires` / `ensures` (with `it`/`=>` syntax and unified WCL contract model) and serialize `pub` contracts into `.wi` interfaces.
2. Implement deterministic zero-SMT MIR prover (intervals + checked `i64` difference-constraint SSSP + bounded boolean solver) with standalone witness replay oracle; elide proved checks, statically reject disproved calls, emit caller-blaming `requires` / callee-blaming `ensures` runtime checks for undecided predicates, and expose postconditions to optimization strictly after proof or runtime enforcement on every return path.
3. Gate `Codegen` and `CCodegen` on an unforgeable `VerifiedUnit` token minted by `MirValidate` + the prover.
- **Verification:** Incremental contract-tightening test (tightening `requires x > 1` to `x > 3` wakes and rejects caller without publishing); bounds-check elimination audit on `find_byte`; caller vs. callee blame tests; witness oracle verifying every eliminated check.

### Priority 7 — Model Checking, Temporal Liveness & Linearizability (`std.verify`) *(pure library)*
1. Extend `std.verify` with `Model`, `Symmetric`, `Temporal`, `Sut`, `Snapshot`, `Proof`, exhaustive BFS, symmetry reduction, iterative Tarjan SCC liveness, Wing–Gong linearizability, `ReachTracker`, `SwarmMask` and `verify.breaks`.
- **Verification:** `std.verify` self-verified with `verify.breaks` mutation gates proving every checker catches planted protocol bugs and distinguishing `Proof.Proved` from `Proof.Bounded`/`Sampled`.

### Priority 8 — Direct Slice Exports, Bidirectional WCL, Single-Call Disjoint `mut`, `@[repr(C, nopad)]`, `dbg`, Lints & Diagnostics *(R5–R9)*
1. Author the expanded `(ptr, len)` C ABI specification for `[]T` on `@[c_export]` (**R7**), implement `--emit-header` + entry validation (`tramp_disjoint`, null/overflow/wrap/tag checks), extend WCL verification to exported functions (**R9**), add static WCL caller noalias checks, and land the Blood `examples/c-host/words.blood` WCL acceptance fixture.
2. Implement single-call disjoint borrowing (**R8**, extending D178 while preserving D82 and ABI `noalias` soundness).
3. Implement `@[repr(C, nopad)]` (**R5**, interior + trailing + nested padding), `dbg(expr)` (**R6**, single evaluation + ownership/borrow preservation + configurable lints), test-quality and cache-key soundness lints, `with find` / `with rewrite`, compact diagnostics, and `WITH_PERF_WARN=1`.
- **Verification:** Direct `[]u8` `@[c_export]` + overlapping C-caller `tramp_disjoint` trap harness; Blood `words` WCL fixture; ABI `noalias` audit + fail-first fixtures for R8; interior/trailing/nested padding fixtures for R5; borrow-origin & single-eval fixtures for R6.
