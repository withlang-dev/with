# D302 — `core.alloc.Allocator`, `core.sync.CriticalCell[T]`, and uniform `@[global_allocator]` lowering

**Laws:** 1, 2, 3, 14 (`docs/mission.md`).

**Date:** 2026-12-31. **Status:** ruled by Eric (§18.7, §19.1; extends D172).

## Context

`docs/spec/018_modules.md` §18.7 specified `--no-std --alloc` and
`@[global_allocator]` without defining the allocator trait, how a `&self`
allocator mutates its state on single-core targets lacking lock-free atomics
(AVR, Cortex-M0, RV32IMC, `wasm32`), caller preconditions, OOM handling, or the
separate-compilation ABI. Meanwhile, Sema accepted `@[global_allocator] global
ALLOC: i32 = 0` and codegen hardcoded `with_alloc_aligned`/`with_free` in both
hosted and `no_std + alloc` builds.

## Ruling

Eric (2026-12-31) blessed the `Allocator` trait shape and exact §18.7 normative
wording with five requirements:

1. **Trait name and placement (`core`, not `std`):** Name the trait
   `Allocator` (not `GlobalAlloc`, avoiding Rust's global vs per-container
   split), keep the attribute `@[global_allocator]`, require `Allocator: Sync`,
   and place `Allocator` in `core.alloc` (re-exported by `std.alloc` and the
   preludes) so it exists under `--no-std`.
2. **Public `Sync` critical-section cell in `core`:** Land
   `core.sync.CriticalCell[T]` (built over `core.cell.Interior[T]`, re-exported
   by `std.sync` / `std.memo`) in the same change so `&self` allocators like
   `BumpAllocator` can mutate state on targets with no lock-free atomics
   without exposing `rt_critical_enter`. To satisfy §19.1 ("must never expose a
   view of its contents") and avoid `ScopedMut` copy-out/write-back holes,
   `CriticalCell[T]` is `Sync` when `T: Send` and mutates via
   `update(f: fn(T) -> (T, R)) -> R`, `get()`, `set()`, and `replace()`.
3. **Explicit caller obligations and OOM contract:** `size > 0` (containers
   never call for ZSTs); `align` is a nonzero power of two; `dealloc` and
   `realloc` receive the exact `(size, align)` of the allocation; `null`
   signals failure (preserving the original block on `realloc` failure); in
   `no_std + alloc`, infallible callers such as `Box.new` invoke the user's
   `@[panic_handler]` on `null` and reference no `rt.o` symbols.
4. **One lowering path across every profile (Law 3):** Hosted builds do not
   remain on hardcoded `with_alloc_aligned`; the hosted runtime allocator
   (`SystemAllocator`) implements `core.alloc.Allocator` so every profile
   lowers through the same Sema-resolved global allocator binding.
5. **Separate-compilation ABI (`.wo` bundles):** Because With compiles packages
   separately into `.wo` bundles before the final executable chooses its
   allocator, separately compiled packages and containers call four fixed
   compiler-owned link symbols (`__with_global_alloc`, `__with_global_dealloc`,
   `__with_global_alloc_zeroed`, `__with_global_realloc`), and the final
   executable binds those symbols to its resolved global allocator.
