# D259 — Migrator lowering for `alloca`/`__builtin_alloca` and C11 `<stdatomic.h>` builtins (delegated; #955)

- **Date:** 2026-11-28
- **Status:** Delegated under D237 (mission-settled; no language surface added)
- **Issue:** #955

## Context

`with migrate` refused `__builtin_alloca` / `alloca` ("no structural lowering") and C11 `<stdatomic.h>` / `__c11_atomic_*` expressions (only GCC `__atomic_*` spellings were lowered in #3567). In particular, `:emit-c-roundtrip` stopped at `__builtin_alloca`, which With's own C backend (`CCodegen.closure_value_text`) emits intentionally for closures created inside loops so each iteration gets a distinct environment that lives until the enclosing function returns.

## Decision

1. **`alloca(n)` / `__builtin_alloca(n)` in `with migrate`:** Lower to a per-function arena (`let __ci_alloca = with_arena_new(4096)` + `defer: with_arena_free(__ci_alloca)` emitted once at function entry) with each `alloca(n)` call lowered to `with_arena_alloc_aligned(__ci_alloca, (n) as i64, 16)` cast to the C call's pointer type. No new language stack-allocation primitive is added.
2. **C11 `<stdatomic.h>` / `__c11_atomic_*` in `with migrate`:** Lower `__c11_atomic_{load,store,exchange,fetch_add,fetch_sub,fetch_and,fetch_or,fetch_xor,compare_exchange_strong,compare_exchange_weak,init,thread_fence}` (including `<stdatomic.h>` macros expanding to them via `with_ci_cursor_spelling_head`) onto `std.sync.Atomic[T]` and `std.sync.fence`, matching the existing GCC `__atomic_*` lowering.

## Mission Fit (D237)

- **`with` scope (Mission §1):** *"a resource lives in its scope and is released when the scope ends. Memory is the first resource, not an exception. Every allocation is owned from the moment it is made, and its owner's scope releases it."* A function-scoped `with_arena_new` + `defer: with_arena_free` matches C `alloca`'s exact lifetime (function invocation, surviving loop iterations and freed on every exit path) with zero leaks under `--debug-alloc`.
- **Law 7 (Fail loudly or do the work; never produce a plausible wrong thing):**
  - *Test: did I make the success condition true by doing the work, or by redefining it?* Lowering `alloca` to a single function-level local would silently alias distinct loop iterations and corrupt loop-created closures. Using a function-scoped bump arena preserves distinct addresses per dynamic call and automatic release on function exit, doing the exact work without adding an unsafe stack-allocation surface primitive.
- **Law 4 (A fact is inferred only when being wrong cannot create unsafety):**
  - *Test: what happens if this inference is wrong?* `<stdatomic.h>` macros explicitly spell the atomic operation and memory ordering; lowering them to `std.sync.Atomic[T]` preserves atomicity and ordering directly from the C AST rather than dropping them.
- **Law 10 (The mission is tested, not described):**
  - *Test: what program would fail if this rule were quietly lost?* Behavior tests migrate C programs using `__builtin_alloca` inside a loop (verified with `--debug-alloc` for `leak count=0` and distinct addresses across iterations) and `<stdatomic.h>` (`atomic_init`, `atomic_load`, `atomic_store`, `atomic_exchange`, `atomic_fetch_add`, `atomic_compare_exchange_strong`, `atomic_thread_fence`).
