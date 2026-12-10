# Hardening: what is still open

Status: plan, rewritten 2026-12-10 (Eric: "rewrite and consolidate the two
harden plans"). It replaces two documents of 2026-09-01: the whole-project
plan that had this file's name, and `harden_migrate.md` for the migrator.
Both were checked against the tree that day. About half of each was done;
this file keeps only what is not, with today's measurements. Nothing here
is normative.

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

## Open: the whole project

### 1. The evaluator as a differential oracle

The compile-time evaluator is a second implementation of With's semantics
in the same binary, and it runs every `build.with`. The original plan
ranked this first of everything, and nothing was built:
`test/comptime_diff` holds 6 files, the number it started with.

- A lane runs the whole behavior corpus (2,579 files today) through the
  evaluator and natively, and compares standard output and exit status
  file by file.
- A program that cannot run interpreted (fibers, raw system calls) is
  excluded by a line in the file that says why. No test carries such a
  line today, so the first run produces the list.
- A difference is a bug in one of the two implementations and is fixed,
  not excluded.

**Done means:** the lane is in the battery, and the count of excluded
files is recorded here and only falls.

### 2. Determinism on other inputs

The fixpoint proves the compiler compiles itself to the same bytes twice.
It says nothing about other programs. `sema-order-check` covers one cause
(the order bodies are checked in); nothing compares objects.

- A lane compiles a fixed sample of behavior tests twice, each with a
  fresh compilation, and fails when two objects differ.

**Done means:** the lane is in the battery.

### 3. The seed: pinned, and proven to build main

The original item asked for a ring of earlier seeds and a lane that builds
main from the one before. Neither was built, and on 2026-12-08 the pinned
seed was removed altogether in favour of bootstrapping from
`bootstrap/with1.wasm` on every host (#3828). Eric, 2026-12-09: "i do not
want every release to be bootstrapped from nothing. I want it to be built
from the previous seed", and "node will be a dependency only for new
platforms, not for incremental builds."

- Restore `seed.lock` and the fetch of the pinned seed for builds,
  batteries and releases. The v0.16.1 binaries of the four gating
  platforms are the seed to pin. The wasm route stays as the way onto a
  machine with no compiler.
- Then the original item: a lane that builds main from the pinned seed on
  a clean checkout, so "every commit is buildable from the seed" is a
  check. A compiler source that needs a runtime function the seed lacks
  fails there with a message that says so.

**Done means:** `seed.lock` is on main naming all four platforms; the
battery refuses a seed the lock does not pin; the clean-checkout lane is
green.

### 4. Thin test areas

Measured 2026-12-10:

| Area | Files | Was (2026-09-01) |
|---|---|---|
| behavior | 2,579 | 987 |
| compile_errors | 2,424 | 746 |
| internals | 179 | 14 |
| debug_alloc | 239 | 73 |
| codegen | 17 | 16 |
| migrate | 5 | 5 |
| lsp | none | none |

- **Codegen:** 17 files for a native compiler with an LLVM backend and a C
  backend.
- **Migrate:** 5 files. The migrator's tests grew in its own lanes and in
  the corpora, so this may be the wrong measure; decide whether
  `test/migrate` should hold a fixture per engine rule or be retired.
- **LSP:** no request-and-response fixtures at all. The v0.17 plan makes
  the language server a release item, which makes this the most pressing
  row.
- **Spec promises without a fixture.** The mechanism exists
  (`test/conformance/conformance.tsv`, 40 rulings of 274; an open fixture
  must now fail for its stated reason). Whether to extend the inventory is
  Eric's call, since the spec has no build connection (#2986).

**Done means:** an LSP fixture lane exists; the codegen and migrate rows
each have a decision recorded here.

## Open: the migrator's special cases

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
silent fallbacks).

**What changed under the original plan.** Its first goal was output that
diffs cleanly when a library is re-migrated after a version bump. D112 and
D206 later ruled that a corpus is migrated at promotion and never by
anything routine. Diff quality across re-migrations therefore matters
little now, and the phases it justified (the large one-time regeneration
under "post-expansion migration") should be weighed on correctness alone.
A row above is worth doing when it removes a wrong translation or a
library-specific branch, not because it would tidy a diff.

**Under the rules now in force**, removing a special case changes the
migrator's generation, and a promoted corpus keeps its pin until it is
deliberately re-promoted. So each row lands with a fixture for the general
rule, and no corpus moves because of it.

**Done means:** each row is gone or has a recorded reason to stay; the
count of `pcre2` in the two engine files is recorded here and falls; each
removal adds a fixture.

## Order

1. The seed (item 3), because it is already half written and every
   release depends on it.
2. The evaluator oracle (item 1), the largest finder of unknown bugs.
3. The migrator's special cases, the wrong-code rows first (the promotion
   lists, the text-rebuilt types).
4. The LSP fixture lane (item 4), with the v0.17 editor work.
5. Determinism (item 2).

Each is its own stack with one battery. Items that touch ownership or
code generation stay alone in theirs.
