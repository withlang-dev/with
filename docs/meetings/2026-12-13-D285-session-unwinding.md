# D285 — ORC materialization and structured session unwinding

**Ruled by Eric, 2026-12-13.** Both [briefs](../completed/017-orc-session-unwind-briefs.md)
approved with guardrails, plus the normal-exit cleanup clarification, Windows SEH
provider verification, and interrupt-checkpoint resource-safety invariant. Laws 1,
3–10, 11, 12 and 14. Extends D38, D39, D65 and D138. Preserves D278, D282 and D283.
The approved words are in [§10.10](../spec/010_errors.md#1010-structured-session-unwinding)
and [§18.5c](../toolchain/bundles-and-interfaces.md#session-admission). The
[implementation specification](../completed/017-orc-session-unwind.md) defines the
evidence for [GATE-A-4](../proposals/017-jupyter.md#gate-a--persistent-native-session-vertical-slice-battery).
Implementation and native verification remain open.

**A.** One MIR cleanup plan serves every exit. Native EH preserves the ordinary
successful call path. An explicit failure result would require participation at
every escaping call, including indirect calls and helpers. Neither strategy can
recover a missing destructor from frame metadata. Interrupt delivery is
cooperative, and MIR must establish that each newly introduced interrupt
checkpoint preserves resource safety (Law 14), including keeping acquisition and
cleanup arming indivisible.

A first panic raised during normal scope exit—including from a destructor,
`defer`, or replacement drop—begins structured session unwinding, disarms the
entered action so it is never repeated, and discharges remaining live ownership
obligations. A panic raised while structured unwinding is already in progress
(including cancellation unwinding, interruption unwinding, or cleanup suspended
to join tracked child tasks) immediately poisons and terminates the kernel. End
native unwinding on the current stack before switching stacks or suspending for
an `async scope` join.

Use LLJIT/JITLink on macOS and Linux. On Windows x64 (`x86_64-w64-windows-gnu`)
and ARM64 (`aarch64-pc-windows-msvc`), use one ORC materializer backed by
embedded `lld` and an entryless PE image with table-based SEH
(`__C_specific_handler` resolved from the pinned Windows SDK without assuming an
installed Visual C++ redistributable). The OS owns mapping, unwind registration,
and unload. Stage 1 stays open until production With drops, defers, suspending
cleanup, and native permissions pass on all five targets, including
release-signed macOS with `allow-jit`. This is a session gate independent of
D137's CI policy.

**B1.** A verified object can provide cleanup proof, prove `nounwind`, or enter
a strictly contracted engine boundary. Otherwise reject before publication and
name the artifact. Record capabilities in new manifests. Rebuilding promoted
corpora, guessing from unwind sections, and treating a With bundle as C are all
excluded. Blanket rejection would also lose working engines whose supported
failures return through documented statuses. Blanket admission would let a change
of object weaken recovery.

Inside containment, panic entry must stop the kernel before native dispatch,
including a callback or re-entry. Once the boundary closes, a With panic
translating a returned status recovers normally. This keeps a match limit a
genuine panic without risking an unwind through an unverified activation.

Revisit a provider only with native evidence for both registration and retirement
under the shipped policy. Revisit the containment exception if verified coverage
of existing artifacts makes it unnecessary. A failed proof keeps the gate open.
