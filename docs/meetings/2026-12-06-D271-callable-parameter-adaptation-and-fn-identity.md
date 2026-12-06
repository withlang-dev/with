# D271 — Callable parameter adaptation by D139 and forbidding `==`, `!=`, ordering, and `Key` on `fn(A) -> R`

**Date:** 2026-12-06
**Status:** Ruled (Eric)
**Extends:** D96 (`Key` / structural equality), D139 (contextual view peeling and `Copy` materialization)

## Decision

1. **Callable parameter adaptation (Brief A1, Candidate (b), §3.8, §12.4).**
   - A known callable value of type `fn(P_1, ..., P_n) -> R` satisfies an
     independently established known callable demand `fn(Q_1, ..., Q_n) -> R`
     when every parameter position `i` either matches identically (`Q_i == P_i`)
     or converts from `Q_i` to `P_i` by D139:
     - Reference peeling (`&&U` → `&U`, and nested `&...&U` → `&U`) for values
       and non-`Copy` resources alike (copies nothing, preserves origin).
     - Owned-parameter copy (`&U` → `U`, and nested `&...&U` → `U`) only when
       `U: Copy` and the callee declared an owned parameter `P_i = U` (rejecting
       `&File` → `File`).
   - Uniform across every callable value by its type — named functions, method
     values (`str.is_empty`), and closure variables, inside and outside
     generics — strictly in Law 2 phase two (both types known, regardless of
     argument order, never binding an unknown or rebinding a generic parameter).
   - Return types must be identical; neither `P_i` nor `Q_i` at an adapted
     position may be `mut` parameter mode (`fn(mut T) -> R`) or `&mut`.
   - Exact semantic reference is the equivalent ordinary With forwarding
     closure (`(x_1: Q_1, ..., x_n: Q_n) => f(x_1, ..., x_n)` when non-escaping,
     `move (x_1: Q_1, ..., x_n: Q_n) => f(x_1, ..., x_n)` when escaping):
     preserves capture ownership, borrow origins, effects, `may_suspend`, and
     escape restrictions, never makes a second owner, and introduces zero heap
     allocations for bare functions, method values, and non-escaping closure
     variables.

2. **With callable identity (Brief A1-Identity, §11.7, §12.4).**
   - With callable values (`fn(A) -> R`) have no equality (`==`, `!=`),
     ordering (`<`, `<=`, `>`, `>=`), or `Key` (neither directly nor inside
     composite aggregates/keys).
   - `extern "C" fn` pointers are single C code pointers and retain pointer
     equality (`==`, `!=`) and `Key` under D96.

## Context and reasoning

- **Why A1 is Candidate (b) rather than bare-function-only:** Law 1 removes the
  `(x) => f(x)` wrapper ceremony whenever two known callable signatures differ
  only by a forced D139 conversion; making the rule uniform over the type
  `fn(P_1, ..., P_n) -> R` treats named functions, method values, and closure
  variables identically under Law 2 phase two without introducing extra heap
  allocations for non-escaping cases.
- **Root cause of `f == f == false` on `TY_FN` (Law 7):** Empirical
  verification on `d0ad308e8` showed that
  `let a: fn(i32) -> i32 = f; let a2: fn(i32) -> i32 = f; a == a2` evaluated to
  `false` and `HashMap[fn(i32) -> i32, i32]` inserted 3 distinct entries for `f`
  with `m.get(f) == None`. The exact compiler chain was:
  1. `gen_fn_abi_thunk` (`src/Codegen.with:6151-6154`) mints a fresh uncached
     internal `@__fn_thunk_N` per materialization of a bare function as a
     `{ ptr, ptr }` `TY_FN` value.
  2. `SemaCheck` (`src/SemaCheck.with:16705-16707`) included `TY_FN` and
     `TY_GENERIC_FN` in `lhs_ptr_like`/`rhs_ptr_like`, falling through to
     aggregate comparison of `(a.0 == b.0) && (a.1 == b.1)` (distinct thunk
     addresses for bare functions and distinct heap env addresses for cloned
     closures).
  3. `map_key_problem` (`src/SemaCheck.with:35496-35532`) omitted `TY_FN` even
     though §11.7 (D96) never listed `fn(...) -> ...` as a `Key`.
- **6-tree compiler sweep:** An instrumented compiler sweep across all 6 trees
  (`src/` + `build.with`, `lib/` including all 11 engines, `tools/`,
  `examples/`, `test/corpora/`, `uat/` + `benchmarks/`, and `test/`) found **0**
  uses of `TY_FN` equality, ordering, or `Key`.
- **Why `extern "C" fn` stays a `Key` under D96:** An `extern "C" fn` value is a
  single bare C code pointer with stable pointer identity (parallel to
  `*const T` / `*mut T` in §11.7), so Eric accepted keeping `extern "C" fn` for
  both pointer equality and `Key`.
