// Fiber context switch for Windows ARM64 (AArch64, COFF).
//
// Sibling of runtime/fiber_asm_linux_aarch64.s. Windows-on-ARM64 uses the
// AAPCS64 integer/FP calling convention, so the register save/restore set
// and the x0..x3 argument registers are identical to the Linux backend.
// The Windows deltas are COFF-only:
//   - plain (non-underscored) global symbol names, like the x86_64 Windows
//     backend (COFF/aarch64 does not use a leading-underscore mangling);
//   - an explicit .text section directive;
//   - x18 is the Windows TEB pointer (NtCurrentTeb()). Every switch swaps the
//     four NT_TIB stack-description fields through x18 (mirroring
//     runtime/fiber_asm_windows_x86_64.s) so __chkstk, SEH/VEH dispatch, and
//     guard-page stack-overflow handling see the active fiber's bounds.
//
// Context layout (saved registers, fits within FIBER_CTX_SIZE = 328):
//   [0]   x19   [1]   x20   [2]   x21   [3]   x22   [4]   x23   [5]   x24
//   [6]   x25   [7]   x26   [8]   x27   [9]   x28   [10]  x29 (fp)  [11] x30 (lr)
//   [12]  sp
//   [13]  d8    [14]  d9    [15]  d10   [16]  d11   [17]  d12   [18]  d13
//   [19]  d14   [20]  d15
//   264   NT_TIB FiberData          (TEB+0x20)
//   272   NT_TIB DeallocationStack  (TEB+0x1478)
//   280   NT_TIB StackLimit         (TEB+0x10)
//   288   NT_TIB StackBase          (TEB+0x08)

        .text
        .globl with_fiber_switch
        .globl with_fiber_prepare_initial_context
        .p2align 2
with_fiber_switch:
        // x0 = pointer to current fiber context (save here)
        // x1 = pointer to target fiber context (restore from here)

        // Save callee-saved registers to current context
        stp x19, x20, [x0, #0]
        stp x21, x22, [x0, #16]
        stp x23, x24, [x0, #32]
        stp x25, x26, [x0, #48]
        stp x27, x28, [x0, #64]
        stp x29, x30, [x0, #80]
        mov x2, sp
        str x2, [x0, #96]

        // Save callee-saved FP registers
        stp d8, d9, [x0, #104]
        stp d10, d11, [x0, #120]
        stp d12, d13, [x0, #136]
        stp d14, d15, [x0, #152]

        // Save outgoing NT_TIB stack fields from TEB (x18) into save context.
        ldr x2, [x18, #0x20]           // FiberData
        ldr x3, [x18, #0x1478]         // DeallocationStack
        stp x2, x3, [x0, #264]
        ldr x2, [x18, #0x10]           // StackLimit
        ldr x3, [x18, #0x08]           // StackBase
        stp x2, x3, [x0, #280]

        // Restore callee-saved registers from target context
        ldp x19, x20, [x1, #0]
        ldp x21, x22, [x1, #16]
        ldp x23, x24, [x1, #32]
        ldp x25, x26, [x1, #48]
        ldp x27, x28, [x1, #64]
        ldp x29, x30, [x1, #80]
        ldr x2, [x1, #96]
        mov sp, x2

        // Restore callee-saved FP registers
        ldp d8, d9, [x1, #104]
        ldp d10, d11, [x1, #120]
        ldp d12, d13, [x1, #136]
        ldp d14, d15, [x1, #152]

        // Install incoming NT_TIB stack fields into TEB (x18).
        ldp x2, x3, [x1, #264]
        str x2, [x18, #0x20]           // FiberData
        str x3, [x18, #0x1478]         // DeallocationStack
        ldp x2, x3, [x1, #280]
        str x2, [x18, #0x10]           // StackLimit
        str x3, [x18, #0x08]           // StackBase

        ret

        .p2align 2
with_fiber_prepare_initial_context:
        // x0 = context pointer
        // x1 = usable stack base
        // x2 = usable stack size
        add x3, x1, x2
        and x3, x3, #-16
        str x3, [x0, #96]              // sp
        str x3, [x0, #80]              // x29/fp
        adrp x4, with_fiber_start
        add  x4, x4, :lo12:with_fiber_start
        str x4, [x0, #88]              // x30/lr
        // Seed the NT_TIB stack fields so the first switch into this fiber
        // installs its bounds (StackBase = high end, StackLimit &
        // DeallocationStack = low end, FiberData = 0).
        stp xzr, x1, [x0, #264]        // FiberData=0, DeallocationStack=base
        add x5, x1, x2
        stp x1, x5, [x0, #280]         // StackLimit=base, StackBase=base+size
        ret

        .globl with_fiber_start
        .p2align 2
with_fiber_start:
        sub sp, sp, #32
        mov x0, sp
        add x1, sp, #8
        add x2, sp, #16
        bl with_fiber_bootstrap_load
        ldr x9, [sp]
        ldr x0, [sp, #8]
        ldr x1, [sp, #16]
        blr x9
        bl with_fiber_bootstrap_finish
        brk #0
