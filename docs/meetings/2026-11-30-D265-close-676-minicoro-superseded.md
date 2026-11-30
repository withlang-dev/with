# D265 — Close #676 (minicoro fiber convergence) as superseded

- **Date:** 2026-11-30
- **Status:** Ruled (Eric)
- **Issue:** #676 (closed as superseded), #3029 (note added)

## Decision

Close #676 as superseded. With keeps its own native per-platform fiber context-switch assembly and multi-worker fiber cores (`rt/fiber_core_darwin.with`, `rt/fiber_core_windows.with`, and `runtime/fiber_asm_*.s`), rather than converging onto minicoro or maintaining a dual backend + differential C oracle.

## Context & Reasoning

1. All six native assembly backends (`darwin-aarch64`, `darwin-x86_64`, `linux-aarch64`, `linux-x86_64`, `windows-x86_64`, `windows-aarch64`) and both multi-worker cores are already implemented and in production, including stack pooling, guard pages, cancellation, and FFI stack switching.
2. The concrete correctness hole identified during the 2026-08-31 minicoro review — swapping the four `NT_TIB` TEB stack fields (`StackBase`, `StackLimit`, `DeallocationStack`, `FiberData`) on `windows-x86_64` — is already implemented in `runtime/fiber_asm_windows_x86_64.s`.
3. Maintaining a minicoro port map, external C differential oracle, and `--fiber-backend` A/B matrix adds complexity with no remaining benefit (minicoro has no `windows-aarch64` raw-asm backend and carries several open upstream caveats).
4. The one remaining small gap — swapping the four `NT_TIB` TEB fields via `x18` in `runtime/fiber_asm_windows_aarch64.s` — is noted on #3029 as a standalone follow-up when `windows-aarch64` comes off `held`.
