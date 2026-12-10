# Hardening: what is still open

Status: plan, cut down on 2026-12-10 to two gated items. It began as two
documents of 2026-09-01, a whole-project plan and a migrator plan
(`harden_migrate.md`), which were merged and checked against the tree that
day. What was done is listed below in a few lines. Three open items moved
into `docs/proposals/017-plan.md`, where the work they protect is: the
compile-time evaluator as a differential oracle, the determinism lane, and
the language server's fixtures. Nothing here is normative.

## What was done, and is no longer in this plan

From the whole-project plan:

- **Audits and validators as ratchets.** `audit:all` is clean on the
  compiler's own source and the battery keeps it there (#3427); every test
  runs under every MIR validator (#3547).
- **Loud, not silent.** #925, #926, #927 and #929 are closed.
- **Ownership bookkeeping as validator invariants.** The ownership
  validator exists and found three double frees in safe code (#3542,
  #3543).
- **D30**, the in-unit runtime.
- **Windows** is a gating platform; tests skipped there fell from 18 to 12.
- **The release sequence as targets**: the battery tool, `:gate`,
  `:release-pre-uat`, `:release-checks`.

From the migrator plan:

- **The generality gate.** It asked for a third library migrated with no
  engine edits. There are eleven migrated corpora.
- **Recipes as data.** Each corpus has a build record (`build/pcre2.with`,
  `build/stc.with`, `build/tommyds.with`, `build/bearssl.with`, …).
- **The assignment bug it ranked highest.** Scalar-versus-memcpy
  assignment was chosen by a `c_` name prefix; it is chosen by type now
  (`ci_type_needs_memcpy_assignment`).

## 1. The seed: now, before v0.17 starts

This closes out the v0.16.1 release; it is not v0.17 work.

The original item asked for a ring of earlier seeds and a lane that builds
main from the one before. Neither was built, and on 2026-12-08 the pinned
seed was removed altogether in favour of bootstrapping from
`bootstrap/with1.wasm` on every host (#3828). Eric, 2026-12-09: "i do not
want every release to be bootstrapped from nothing. I want it to be built
from the previous seed", and "node will be a dependency only for new
platforms, not for incremental builds."

- Restore `seed.lock` and the fetch of the pinned seed for builds,
  batteries and releases. The v0.16.1 binaries of the four gating
  platforms, all published as of 2026-12-10, are the seed to pin. The wasm
  route stays as the way onto a machine with no compiler.
- Then the original item: a lane that builds main from the pinned seed on
  a clean checkout, so "every commit is buildable from the seed" is a
  check. A compiler source that needs a runtime function the seed lacks
  fails there with a message that says so.

**Done means:** `seed.lock` is on main naming all four platforms; the
battery refuses a seed the lock does not pin; the clean-checkout lane is
green.

## 2. The migrator's special cases: when the migrator is next built on

This has no date of its own. It is done before the engine is next extended:
before a second front end is added to it, if one is, and otherwise before
the next new C corpus is promoted.

The migrator plan listed code in the engine that knows about one library
or guesses from spelling. Searched by name on 2026-12-10, these remain:

| In the engine today | Where | What replaces it |
|---|---|---|
| Integer promotion decided by type-name lists, PCRE2's among them (`ci_type_is_small_int`, 14 uses) | `src/CImport.with` | The canonical type Clang reports |
| A 32-entry table of PCRE2 file names that fixes their order (`ci_migrate_pcre2_order_rank`) | `src/CiMigrate.with` | Shared definitions merged without regard to order |
| pcre2test's `cfprintf` lowered by hand (`lower_cfprintf_effect_ir`) | `src/CImport.with` | A shim header named by PCRE2's build record, or a loud refusal |
| raylib's `CLITERAL` matched by name (4 places) | `src/CImport.with` | The same |
| A macro recognised by being ALL CAPS (`ci_string_text_contains_macro_like_ident`) | `src/CImport.with` | Migrating after macro expansion |
| Types rebuilt by parsing translated text (`type_from_translated_text`, 30 uses) | `src/CImport.with` | Carrying the type, not its spelling |
| Declarations merged through `@@DECL\|` text markers | `src/CiMigrate.with` | The declaration pool (`CiDeclPool`), which exists and is only partly used |
| `"-> void"` replaced as text across the output | `src/CiMigrate.with`, `src/CiPrint.with` | Emitting the right type at each site |
| `pcre2` by name, 39 times in `CiMigrate.with` and 20 in `CImport.with` | both | Whatever is left after the rows above |

Each row is a way the next library can be translated wrongly without a
message, which is the standard the migrator is held to elsewhere (no
silent fallbacks). The wrong-code rows come first: the promotion lists and
the text-rebuilt types.

**What changed under the original plan.** Its first goal was output that
diffs cleanly when a library is re-migrated after a version bump. D112 and
D206 later ruled that a corpus is migrated at promotion and never by
anything routine. A row above is therefore worth doing when it removes a
wrong translation or a library-specific branch, not because it would tidy
a diff.

**Under the rules now in force**, removing a special case changes the
migrator's generation, and a promoted corpus keeps its pin until it is
deliberately re-promoted. So each row lands with a fixture for the general
rule, and no corpus moves because of it.

**Done means:** each row is gone or has a recorded reason to stay; the
count of `pcre2` in the two engine files is recorded here and falls; each
removal adds a fixture.

## Settled on 2026-12-10

Two questions this plan carried were answered by Eric the same day, after
a brief on each. `test/migrate` held five C files that nothing ran; it is
deleted (all five still migrate and check, and the constructs they cover
are among the 80 migrator checks in `build/selfhost.with`). The
conformance inventory (`test/conformance`) is deleted with its lane: its
rule that every ruling from D181 on has a row had never fired, because it
looked for the ruling's name after the wrong space, and 86 rulings had no
row; 57 of those have a test that names them all the same. A ruling lands
with its tests, and the decision log is the list of rulings.

For the record, the thin test areas measured on 2026-12-10: codegen
has 17 files (16 in September) for a compiler with an LLVM backend and a C
backend; behavior grew from 987 to 2,579, compile errors from 746 to
2,424, internals from 14 to 179.
