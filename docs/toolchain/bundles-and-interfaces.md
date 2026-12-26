# 18.5c Bundles and interfaces

A bundle is a migrated corpus compiled once (docs/toolchain/wo_bundles.md, decisions
D38, D39): object code, a manifest, a canonical textual module interface
(.wi), and an interface fingerprint, keyed by corpus content, target, and
the ABI identity `with version --abi-sha` prints. The compiler embeds the
bundles it ships and links into a program exactly the bundles the program
references; the program is standalone.

A module a bundle provides resolves to its .wi, not its source. A .wi is
ordinary With declaration syntax in an interface-only mode: a function may
omit its body and a storage-backed global may omit its initializer only in
interface input; in ordinary source both remain errors. A constant in an
interface carries its folded value. Callable semantics of an interface
declaration are determined by the declared signature alone (§3.8): a plain
`T` parameter is consumed, `&T` is borrowed for the call, receiver modes as
written, raw pointers carry no ownership; no body-inferred information is
part of an interface. A generic function does not cross the boundary: it
stays internal to its corpus and is omitted from the interface, which
names it. A `comptime fn` crosses the boundary with its body, and with the
body of every function of its package that it reaches: the importer
evaluates them. A `comptime fn` whose compile-time answer the compiler
supplies crosses as a declaration without a body. *(Status: implemented for
a tree bundle, for functions and methods; a body in an interface is
accepted only on a function one of its `comptime fn`s reaches. A stored
bundle carries only the declaration form.)*
The bundle build proves that the interface yields the same
exported declaration model as the source, records that fingerprint in the
manifest, and rejects a mismatch before linking.

## Session admission

A verified With bundle may participate in recovery with a compatible
cleanup proof or proof that no failure can escape the activation.
Otherwise, admit only a contracted native engine with a status channel for
all supported failures, an explicit terminal internal-failure contract
and an enforceable non-propagating boundary. A panic that would have to
cross such an active boundary poisons the kernel. A panic raised by the
With caller after the boundary closes follows ordinary session recovery.
If a required guarantee cannot be met, reject the submission before
publication and identify the incompatible artifact. No bundle is
reclassified as C.

Enforce the non-propagating boundary mechanically at panic entry
(covering callbacks and re-entry through the contained activation) so
a panic cannot begin unwinding through an unverified frame—it poisons
and terminates immediately, while a With panic raised *after* the boundary
closes recovers normally.

Stamp explicit cleanup-proof / `nounwind` capability metadata into newly
produced `.wo` artifacts going forward so admission never relies on
heuristic unwind-table inspection.

*Implementation status (D285). The four tiers and manifest records specified
in the [implementation plan](../completed/017-orc-session-unwind.md#62-four-tier-bundle-admission),
emission, admission (`test/internals_compiler/cases/session_bundle_admission.with`
in `session_suite_a_test.with`), and
[§10.10](../spec/010_errors.md#1010-structured-session-unwinding) are
implemented on macOS (Linux and Windows are tracked in #4037). D282 continues
to prohibit rebuilding the corpus fleet.*
