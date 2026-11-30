# D263 — WCL is general across boundaries and drops the `c ` prefix (`contract`, `facts`, `convention`)

**Laws:** 1 (the compiler never asks for what it already knows), 9 (delete the
old route once the better one exists), 12 (the programmer has the last word on
what the compiler cannot see).

**Date:** 2026-11-29. **Status:** ruled by Eric. Supersedes D202's `c ` prefix.
Spec updated in v7.101 (§31, §29.11, §16.2b); compiler migration follows in its
own PR.

**Context.** D202 renamed the modeled-C language to the With Contract Language
(WCL) and reserved "facade" strictly for the hand-written With standard-library
layer over a migrated C engine (D37, D148). Two remnants from D51 remained:

1. Documentation and spec prose still framed contracts primarily around
   `with get c.<library>` and C headers, whereas WCL is the general mechanism
   whenever a developer states or redefines what the compiler knows about
   ownership, lifetimes, effects, threads, or state — across C header imports
   (`c_import` and `with get`), foreign ABIs (`extern`, Rust/C++/Zig/syscalls/
   dynamic libraries), inline assembly and hardware/MMIO boundaries, migrated
   corpora, and With code itself.
2. The block headers carried a leading `c ` (`c contract`, `c facts`,
   `c convention`), implying the subject must be C. Two identifiers side by
   side at a declaration start (`contract name:`, `facts name:`,
   `convention name.vN:`) already parse unambiguously as contextual keywords
   (§29.11) with zero reserved keywords taken from user code, and the subject
   declarations themselves (`c_import`, `extern`, `asm`, `fn`) already carry
   their ABI.

**Decision.** Eric's ruling:

1. **General scope, positive framing.** WCL applies to any boundary or
   operation where the developer states or redefines ownership, borrowing,
   retention, destruction, nullability, aliasing, domain state, or thread
   capability — including `c_import`, `with get`, foreign ABIs, inline
   assembly, migrated corpora, and With code. Documentation speaks in positives
   and gives no special preference to `with get c.<library>`.
2. **Drop the `c ` prefix.** Block headers are spelled `contract name:`,
   `facts name:`, and `convention name.vN:`. `contract`, `facts`, and
   `convention` are contextual declaration words (§29.11).
3. **Migration.** The parser refuses `c contract`, `c facade`, and
   `c convention`, directing the user to `with fix-contracts --apply <file>`.
   Because the pinned seed does not parse `rt/`, no dual-spelling period or
   seed bump is required.
