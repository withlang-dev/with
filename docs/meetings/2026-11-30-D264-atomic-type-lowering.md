# D264 — C11 `_Atomic T` translates to `Atomic[T]` with atomic operations in `c_import` and `with migrate` (delegated; #955)

- **Date:** 2026-11-30
- **Status:** Delegated (D237 — settled by `docs/mission.md` Laws 4, 7, 10)
- **Issue:** #955

## Context

In C11, an `_Atomic`-qualified scalar object (`_Atomic int`, `_Atomic void *`, struct fields `_Atomic int refs;`) has atomic semantics on every read, write, increment/decrement, and compound assignment (C11 6.2.6.1, 6.5.16.2). Previously, `ClangBridge.with` stripped `_Atomic` and translated `_Atomic T` to plain `T`, so `c_import` exposed `_Atomic` struct fields as plain non-atomic fields and `with migrate` had to refuse bodies naming `_Atomic` objects outside `&x`.

## Decision

1. **Type translation (`ClangBridge.with`):** Translate C11 `_Atomic T` to `Atomic[T]` (`std.sync.Atomic[T]`, same size/alignment) for every integer, boolean, and pointer payload `T` that `Atomic[T]` supports; emit `__UNSUPPORTED:atomic_non_scalar` for non-scalar `_Atomic` aggregates so they fail loudly.
2. **Resource semantics (`CImport.with`):** Omit `impl Copy` on migrated/imported structs containing `Atomic[T]` fields (consistent with D120, where `Atomic[T]` is a resource).
3. **Migrator lowering (`CImport.with`, `CiMigrate.with`):**
   - Atomic-to-non-atomic rvalue loads lower to `.load(.SeqCst)`.
   - Plain assignments lower to `.store(val, .SeqCst)`.
   - `++`/`--` lower to `.fetch_add(1, .SeqCst)` / `.fetch_sub(1, .SeqCst)` (returning the old value for postfix and `old +% 1` / `old -% 1` for prefix).
   - Compound assignments `+=`, `-=`, `&=`, `|=`, `^=` lower to `.fetch_add` / `.fetch_sub` / `.fetch_and` / `.fetch_or` / `.fetch_xor` with `.SeqCst` (evaluating the RHS once); other compound assignments on `_Atomic` objects fail loudly.
   - Global and local `_Atomic T` initializers wrap values in `Atomic.new(...)`, and existing `__atomic_*` / `__c11_atomic_*` lowerings unwrap `Atomic[T]` when forming `*mut Atomic[T]`.
4. **Emit-C roundtrip (`CImport.with`, `CiPrint.with`):** Lower `_Alignof` / `alignof` / `__alignof__` in `CXK_UNARY_EXPR` to `alignof[T]()`, unblocking migration of `CCodegen`'s heap-closure allocation statement expressions.

## Mission fit

- **Law 4 (A fact is inferred only when being wrong cannot create unsafety):**
  - *Test: what happens if this inference is wrong?* Stripping `_Atomic` turned atomic memory accesses into data-racing non-atomic accesses in safe With code. Preserving `_Atomic T` as `Atomic[T]` with `.SeqCst` (C11's own default ordering for plain operators on `_Atomic` objects) strictly preserves C11's thread-safety guarantees.
- **Law 7 (Fail loudly or do the work; never produce a plausible wrong thing):**
  - *Test: did I make the success condition true by doing the work, or by redefining it?* Scalar `_Atomic T` now lowers faithfully to `Atomic[T]` operations, while non-scalar `_Atomic` aggregates and unsupported compound operators (`*=`, `/=`) continue to fail loudly.
- **Law 10 (The mission is tested, not described):**
  - *Test: what program would fail if this rule were quietly lost?* `test/behavior/behav_955_atomic_type_and_alignof.with` migrates, inspects (`Atomic[i32]`, `.load(.SeqCst)`, `.store(`, `.fetch_add(`, `alignof[cell]()`), compiles, and runs global, struct-field, and local `_Atomic` operations plus `_Alignof` inside a GNU statement expression; `test/behavior/behav_migrate_unexposed_operators.with` pins refusal of non-scalar `_Atomic` structs.
