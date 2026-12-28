# ORC materialization and structured session unwinding decision briefs

**Two decision briefs · GATE-A-4 · v0.17**

Base `d82f2cbdd` · LLVM 22.1.6 · companion to [017-jupyter-engine.md](017-jupyter-engine.md) and [017-time-travel.md](../proposals/017-time-travel.md).

**Historical brief, v7.108.** Eric approved A and B1 with guardrails on 2026-12-13, along with the normal-exit cleanup panic clarification, Windows SEH SDK verification, and Law 14 interrupt-checkpoint safety invariant. The comparisons, alternatives and predictions below record the pre-ruling analysis for [D285](../meetings/2026-12-13-D285-session-unwinding.md). Follow the [implementation specification](017-orc-session-unwind.md) for the settled design and GATE-A-4.

| Question | Recommendation | Strongest reason to choose the alternative |
|---|---|---|
| [A. How does a failure reach cleanup?](#a-how-does-a-failure-reach-cleanup) | Native EH on each participating stack, cooperative delivery, one MIR plan. | Explicit outcomes keep control flow visible to MIR across targets and make suspending cleanup easier to represent. |
| [B. What if a verified bundle lacks cleanup evidence?](#b-what-if-a-verified-bundle-lacks-cleanup-evidence) | Permit normal calls only where the runtime can enforce a non-propagating boundary and the session contract expressly allows it. | Rejection before publication guarantees this particular risk can never cost a running session. |

**What the mission already settles.** Require truthful ownership, no implicit replay, no inference of missing destruction behavior, no unapproved corpus rebuild, no surprise AOT semantics and no recovery through an unknown frame. D172 and D237 settle those constraints. D98 leaves the remaining decisions here because one affects an ABI and the other changes the failure guarantee at an ownership boundary.

## A. How does a failure reach cleanup?

**Recommendation.** Give MIR one cleanup plan per exit state. Use native exception handling (EH) to reach that plan on a panic, a checked failure, or a delivered session interrupt. Deliver interrupts cooperatively at MIR-verified checkpoints. Keep §14.7 task cancellation at its specified suspension points. End native unwinding on the stack where it began and convey failures between stacks as owned outcomes.

### A1. Current specification and rulings

- [§10.1](../spec/010_errors.md) establishes value-based errors with no source exceptions. The machine unwind mechanism is private to session execution.
- [§2.4](../spec/002_ownership.md) runs `defer` in LIFO order and limits `errdefer` to error returns.
- [§14.7](../spec/014_concurrency.md) guarantees destructors run in reverse declaration order during unwinding; cancellation is a control transfer, not an error value.
- [§14.9](../spec/014_concurrency.md) cancels tracked sibling tasks and propagates a child panic to the enclosing scope.
- [D282](../meetings/2026-12-11-D282-corpus-pin-only.md) prohibits rebuilding the corpus fleet; D30, D51, D52, D72, D82, D132 and D184 remain intact.

### A2. Alternatives weighed

| Dimension | Native EH (chosen) | Explicit MIR error propagation |
|---|---|---|
| Successful With call | Preserves ordinary call path and `FnAbi`; no per-call status branch. | Requires a return-status branch after every potentially escaping call, including indirect calls and helpers. |
| Failing call | Unwinder enters compiler-emitted cleanup pads; raising `Never` stays non-returning. | Requires a separate internal failure convention across all participating code, including `Never`. |
| Existing machine code | Requires cleanup proof or proven `nounwind` plus valid unwind tables. | Requires cooperating callers/callees or proof the call cannot escape. |
| Platform work | Two EH lowerings (Itanium on macOS/Linux, SEH via entryless PE on Windows) tied to code lifetime. | Uniform control flow, but still needs platform mapping, stack walks, source maps and reclamation. |
| Suspension | End native EH before switching stacks; re-enter parent cleanup after join. | Flows through normal suspension and return blocks. |

### A3. Mission fit

- **Law 1 / Law 6:** No new programmer annotations or source exception syntax; `FnAbi` stays unchanged.
- **Law 3 / Law 9:** MIR owns one cleanup plan for normal exit, error return, cancellation, panic and interrupt; codegen lowers it to native pads.
- **Law 4 / Law 5:** Completed moves belong to the callee even on failure; an unwritten result slot is never dropped; missing cleanup proof is never guessed.
- **Law 7 / Law 10:** Proven by real With `Drop`/`defer` traces across distinct JIT units on every target, never synthetic-only checks.
- **Law 8:** Uses only the pinned LLVM 22.1.6 SDK and OS unwind/loading facilities.
- **Law 14:** Prior committed writes and moves survive; panic/interruption ends only the active extent; newly introduced interrupt checkpoints must preserve resource safety.

## B. What if a verified bundle lacks cleanup evidence?

**Recommendation.** Admit verified bundles by per-entry evidence across four tiers: (A) compatible cleanup proof, (B) proven `nounwind`, (C) contracted native engine under mechanical non-propagating containment, or (D) reject before publication naming the incompatible artifact. Never reclassify a `.wo` bundle as C, infer cleanup from unwind sections, or rebuild the corpus fleet.

### B1. Concrete discriminator

In [regex.with](../../lib/std/regex.with) (`regex_match_spans_at`), `pcre2_match_8` returns an error code. The With facade frees native resources (using immediately armed lexical `defer`s so interrupt checkpoints and allocation panics cannot leak them) and then translates a match-limit error into an ordinary recoverable With panic after the boundary closes (preserving D278). By contrast, a panic raised *inside* an active Tier C boundary (including via callback or re-entry) poisons and terminates the kernel immediately at panic entry before any native unwind can start.

### B2. Mission fit

- **Law 3 / Law 4 / Law 5:** The session link plan owns capability admission; unverified frames are never unwound through; ownership stays with the declared `.wi` signature (D38, D39).
- **Law 7 / Law 10:** Normal match, recoverable facade status translation, fatal internal/callback panic, and pre-publication rejection are tested as distinct verdicts.
- **Law 8 / D138 / D282:** Existing verified artifacts stay read-only and intact; new `.wo` builds stamp explicit capability metadata.
- **Law 11 / Law 12 / Law 14:** Containment is restricted strictly to contracted native engines with documented status channels and terminal internal-failure terms; no application code writes `unsafe`, and no silent downgrade of a recoverable operation is permitted.
