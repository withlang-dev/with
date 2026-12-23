# D289 — An engine's session contract is keyed on its bundle's fingerprint

Delegated under D237 on 2026-12-22: `docs/mission.md` settles it. Eric
vetoes by revert. Amends the implementation of D285's Tier C; no spec
words change.

**What was wrong.** `session_engine_contract` admitted a bundled engine
under Tier C only when the sha256 of the bundle's whole manifest stood in a
list written into the compiler, five digests an engine. A manifest opens
with `abi-sha`, so any change of the ABI key, and any rebuild that wrote a
session-proof block, changed all 55 digests and every engine was refused:
`with -n 'if line =~ /…/'` stopped working. Nothing in the build recorded
or checked the lists. D288's change to how the ABI hash is taken found it.

**The rule.** The contract is a person's claim about what the engine's
bundle exports: these symbols are data, these have adapters. The bundle's
`fingerprint` names exactly that, per target, and is the same across ABI
keys and compiler generations (D138 already treats two bundles of one
fingerprint as one bundle). The contract is keyed on it. The object's
bytes, the target, the ABI key and the interface are still checked against
the manifest before the contract is consulted.

**Why the mission settles it.**

- Law 3. *Test: if deleting this downstream code could change which
  programs are accepted, the boundary is wrong.* A bundle's identity is the
  build's fact. The digest lists were a second, hand-copied record of it,
  and letting them go stale changed which programs ran.
- Law 4. *Test: what happens if this inference is wrong?* The claim can be
  wrong only if the engine's exports change, and then the fingerprint
  changes and the contract stops applying. Nothing is admitted that was
  not before.
- Law 9. *Test: is this route still the unique way to say something, or a
  habit?* A lane that reprints the digests for pasting would keep the
  second record alive.
- A workflow in which rebuilding bundles requires editing the compiler is
  invalid at the scale the build is designed for (D282).

**Not done here.** Which symbols each engine's contract covers is still a
block per engine in `src/compiler/SessionAdmission.with`. That belongs
with the engine, and goes with the session engine's rebuild (proposal 017).
