# D283 — Implicit work preserves every guarantee the operation leaves intact

**Ruled by Eric, 2026-12-11.** [Law 14 and its test](../mission.md) apply
alongside Laws 1, 2, 4, 5, 6 and 11.

The structural types review exposed a gap. Knowing the only way to produce
a result does not establish permission for every effect of doing so.
Ownership accounting can be perfect while a conversion silently closes
the caller's other file. This is a change to a guarantee, even in safe code.

For each observable difference, identify the operation or declaration
that authorizes it. A literal can take its demanded identity. An existing
value keeps its identity until the programmer converts it. A request for
one resource cannot dispose of another. A layout decision cannot determine
comparison order. A reader cannot silently round a number to fit its storage.
Visibility to the compiler alone grants no right to publish a private field.

The test case is a record owning two files. A width conversion selecting
only one must point to an explicit destructure. Selecting both may transfer
both when there is no other obstacle. A rule allowing implicit destruction
would need to show where the caller chose that effect.
