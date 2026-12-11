# D282 — Only a changed upstream version permits re-migration

Ruled by Eric on 2026-12-11. Amends D112 and D206. D281 is reserved
for the cast ruling that exposed the conflict.

After the first promotion, only a change to the pinned upstream version
permits migrating that corpus again. The rule covers scratch output, test
programs and publication. It supersedes the migrator-pin, ruling and local
input overrides. Past stamps record history and stay untouched.

Compile once to produce the target's verified `.wo`. An old source file
can stop compiling without affecting the linked object. Test a language
change on a fixture and fix future output at the emitter. The nine engines
with older receiver casts retain their bundles.

Design for 100,000,000 corpora. A workflow that needs to rebuild them all
is invalid. Preserve target, interface, ABI and import checks. A missing
or incompatible bundle requires recovery or a diagnostic identifying the
artifact. Neither condition authorizes re-migration.

The pin guard runs before the migrator and before publication. The gate
tests first promotion, moved and unchanged versions, missing records and
both line endings. D138's global ABI key, cold-store behavior and the
release drift rebuild still need a separate distribution decision.
