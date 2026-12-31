# `.wo` bundles: compile a migrated corpus once, link it forever

## Session records in older manifests

A bundle built between 2026-12-18 and 2026-12-28 may carry `session-proof` and
`session-requires` rows in its manifest. The session engine that read them is
gone (D300). Nothing reads them now, and they do not make a bundle stale:
preserve existing objects, interfaces, manifests, keys and pins (D282).

## Consuming an explicit store

When `WITH_WO_DIR` is set to a nonempty path, the build treats it as a
read-only collection of published inputs. Stage 1 embeds the host
interfaces and objects before it compiles any programs. The host and
cross-target embedding steps verify the stored bytes, corpus and
carried-module hashes, target, ABI and imported runtime contracts.
Stage 1 produces the runtime manifest, so that last check happens when
the build stages the corresponding runtime and engine together.

An absent or invalid input stops the target and names the failed check.
Restore the matching approved artifacts. Never re-migrate a corpus,
compile its source or relabel a different ABI to fill a cache. A human
changing a named upstream pin authorizes migration of that engine alone.
The `:wo-input-check` target tests the checks with synthetic data.

Use the explicit store for compiler work. `:dev` needs only host corpus
slots. `:build`, `:gate`, `:fixpoint` and the battery also need the slots
for every target the compiler carries. A store populated by an older
build may lack those slots even if its host bundles are complete.

## Publishing the release bundles

In the default writable workflow, the release stamp requests the install
group for each slot in the compiler's bundle index. Each group publishes
the object and interface before the manifest under
`~/.local/with-wo/<name>/<target>-<abi-sha>/`. Stage links, embeddings
and bundle imports depend only on the files staged in `out/wo/`, so
reinstalling a slot cannot invalidate a stage compile (#1157).

Publication does not backfill a read-only store. To recover a missing
slot, restore the approved `<name>.o`, `<name>.wi` and `<name>.manifest`
together from the same verified build. Its host files are in `out/wo/`
and its carried files in `out/wo/<target>/`. Preserve the target and ABI
recorded in the manifest. The descriptions of cold builds below record
the earlier implementation.

Status (2026-09-12): batches A through C4 are implemented; #1101 merged
the PCRE2 shim retirement and corrected cold stage embedding. The zlib
bundle merged in #1103 after full build, fixpoint, tests, and both bundle
drift lanes passed, including the SDK-macro and target-va_list fixes
(#1107, #1108). Historical before/after
descriptions below explain the transition. Ruled in direction by Eric
(D38, D39). Companions: D30
(runtime objects as a cache), #761 (the mixed-generation corruption
class this design must never reintroduce).

Status (2026-10-22, D146): every migrated corpus is an **engine** under one
namespace, `std.engines.<library>` (`lib/std/engines/<library>/`), named for
the library it is; the facades over them (`std.regex`, `std.zlib`,
`std.collections.*`) are named for their function and compose from any
engines they need. Bundle names (`pcre2.wo`, `zlib.wo`, …) are the corpus
names and did not move.

## The requirement, verbatim

> I do not wanna compile the migrated code over and over when there's no
> changes to it. I wanna compile the migrated code once and keep the .wo.
> The normal build cycle should *not* recompile the migrated libraries. It
> should reuse the .wo's we already compiled.

> None of our compiler code should have c_export. We are not exposing any
> C ABIs.

> Compiled user binaries will need to embed those .wo's that they use. We
> should automatically do this.

So: a `.wo` is rebuilt only when its corpus changes (a re-migration or a
pin bump), never because the compiler changed; the `with` executable
embeds every `.wo` and is one standalone file; a user program links the
`.wo`s it uses, automatically, and is one standalone file too; and no C
ABI is exposed anywhere.

## What a `.wo` is

A **With module bundle**: a corpus's migrated With source and tests in
the tree (`lib/std/<corpus>/`), plus, per (target, ABI), three store
artifacts the compiler writes together and embeds together:

```
lib/std/<corpus>/                the raw migrated modules + the corpus's own
                                 tests (the oracle); source of every artifact
<store>/<corpus>-<key>.o         With-native object: With-mangled symbols
<store>/<corpus>-<key>.manifest  abi-sha, target, object name, one `prefix`
                                 line per module (the on-demand predicate)
<store>/<corpus>-<key>.wi        the interface: every module's public
                                 declarations, bodies removed
```

The **interface is the source's declarations.** It is With text, written
by the compiler from Sema's finalized declarations, and Sema reads it
exactly as it reads embedded stdlib source, so signatures carry receiver
modes, ownership modes, and layouts, and the facade over a raw corpus is
ordinary With. There is no serialized metadata format to design or keep
in sync, and nothing another language could consume: the bundle is
With-only by construction, not by policy. It is the declarations rather
than the whole source because Sema on pcre2's 155k lines costs 6.06 s
per program that imports it (hello world: 0.03 s) and `std.regex` is in
the prelude; see "Implementation notes (batch C)".

The **object is With-native.** Its functions are compiled with With's
calling convention (`FnAbi` pass modes), carry With-mangled names, and
export no C surface. `@[c_export]` does not appear (§Runtime Architecture:
any `@[c_export]` in the compiler codebase is a bug). Inbound `extern fn`
calls from a corpus into libc remain what they are today.

## The one design decision: a versioned With ABI at the bundle boundary

An object compiled by an older compiler is linked into a newer one. That
is safe only if the calling convention at the boundary does not move with
the compiler. Today `FnAbi`, the `str`/`List` headers, view
representations, the drop protocol, and mangling may change with any
commit. For `.wo` they change only deliberately:

- `docs/abi/with-abi.md` names the boundary rules; the rules live in
  ABI-owned files (`src/FnAbi.with`, `src/TypeLayout.with`).
- The `.wo` object key is `corpus content sha × target × sha256(ABI-defining
  sources)` and nothing else (`docs/abi/abi_roadmap.md`, Level 0). The compiler
  generation is not in the key. An edit to an ABI-defining file changes
  the key, so every `.wo` is rebuilt once, automatically; nothing has to
  be remembered. `WITH_ABI_VERSION` is a documentation label.
- **Creep is enforced, not remembered.** The `abi-hash-check` battery
  target compares the recorded hashes (`docs/with-abi.sha256`) with the
  files, so an ABI-affecting rule cannot move into an unhashed file, and a
  legitimate change re-records the hash consciously — the fixpoint
  discipline applied to the ABI.

Inside a `.wo` nothing is constrained: it was compiled as one unit by one
compiler.

## How the compiler build uses `.wo`s

1. `build.with` has, per corpus, one pipeline: pin, reference fetch,
   whole-corpus migrate, upstream tests.
   Its output is the bundle's `src/` and `tests/`.
2. A `<corpus>-wo` target compiles `src/` to `obj/<sha>-<target>-abi<N>.o`
   **only if that object does not already exist** in the store. A normal
   build finds it and compiles nothing.
3. The **store** lives outside `out/` so `:clean` never touches it
   (`~/.local/with-wo/` or a repo-local ignored directory), and each
   corpus version is also published as a release asset next to the seed,
   fetched by pin the way `:seed` fetches the seed. The corpus source is
   in the tree, so any `.wo` object can always be rebuilt from source; no
   object is ever checked into git.
4. Every stage of the bootstrap chain (stage1, stage2, stage3, the release
   binary) links the same `.wo` objects, so fixpoint (stage2 == stage3) is
   unaffected by their presence.
5. The compiler **embeds** every `.wo` (source and object) the way it
   embeds the stdlib source and `rt_core.o` today, so the release asset
   stays one file.

## How a user program uses `.wo`s

`use std.zlib` (or `use std.engines.stc.deque` through its facade) resolves against
the embedded bundle interface; Sema checks the program with full ownership
knowledge. At link time the compiler extracts from its embedded store
exactly the `.wo` objects the program referenced and static-links them;
the linker dead-strips what is unreferenced. The user's binary is
standalone and never sees a `.wo` on disk. ABI consistency is automatic
here: a user binary only ever links objects embedded in the compiler that
built it, so they share its `WITH_ABI_VERSION` by construction.

## Verification across compiler generations

Byte-identity no longer applies (a `.wo` compiled by generation G is
linked by G+k), so two checks replace it:

- **Link-time interface check.** Every symbol the bundled source promises
  must be present in the object with the expected mangled name; a miss is
  a hard error naming the corpus and symbol.
- **Battery lane `wo-drift`.** Rebuild each `.wo` from its source with the
  current compiler into a scratch object and run the corpus's migrated
  tests against both the stored and the fresh object. Any boundary drift
  the ABI hash did not catch fails here, in the battery, not in a user's
  program.

## Sequence

1. This note reviewed; `docs/abi/with-abi.md` v1 written by enumerating what
   `compute_fn_abi`, the layout tables, and the header types do today (no
   new rules — the version stamps the current convention); the ABI-hash
   check added to the battery.
2. pcre2 converted first: `lib/std/engines/pcre2` becomes the `pcre2.wo` source,
   the object replaces the per-stage `regex_runtime.o` build, and the
   `with_regex_*` shim retires (D30). Measured: compiler build time before
   and after.
3. zlib converted (today it recompiles its migrated modules in-unit on
   every build).
4. Every new corpus (c-algorithms, TommyDS, STC, M*LIB bptree) arrives as
   a `.wo` from day one. Compiler build cost stays flat as the count
   grows to 30.

## Conforming pcre2 and zlib (the first two bundles)

(c-algorithms is the third bundle, 2026-09-13: `lib/std/engines/c_algorithms/`,
package `std.engines.c_algorithms`, root `bundle.with`, harness `test_cpp.with`. TommyDS is the fourth,
2026-09-14: `lib/std/engines/tommyds/`, package `std.engines.tommyds`, root `bundle.with`,
harness `check_.with` (upstream's `check.c`; `check` collides with the
prelude name), corpora lane `tommyds-test`. See "Phase 2 status" in the
same plan. Since 2026-09-14 every corpus is one entry in the registry
below; nothing in `build.with` names a corpus.)

## The corpus registry (build/corpus.with, build/corpora.with)

Four corpora were enough to see the repeated shape, and enough to see the
failure mode: corpus identity was threaded by hand through 27 sites of
`build.with` (the compat runtime's bundle args, the stage and release
embeddings, the bootstrap empty slots, four stage links, two Linux and two
Windows cross plans, the drift and root-check lanes) plus three exclusion
lists in `build.with`, `build/runtime.with` and `build/compiler.with`, and each
`build/<corpus>.with` copied the same fetch/stage/migrate/root/check/promote
pipeline. Missing one site does not fail cleanly; it embeds a corpus as
source, or links a stage without its bundle, or leaves a cross target
without it. At 20 corpora that is a hand-expanded database in code.

The registry replaces that with two records and one loop:

- **`Corpus`** (`build/corpus.with`) is the upstream source, its migration and
  its test oracle: name, target stem, package, corpus directory, the pinned
  `Upstream` (URL, sha256, revision, where the tree lives under `out/`),
  the license file, the harness modules, the drift harness, the module
  floor, the migration's defines and excludes, what a promote waits for,
  which lane `:test` runs, and six hooks — `prepare_reference`, `stage`,
  `migrate`, `finish_generated`, `verify_generated`, `lanes`. A hook is an
  explicit function; there are no flags. The common path is strong
  (`corpus_migrate_directory`, the `corpus_no_*` defaults) and an unusual
  library gets one small hook: PCRE2 generates its `config.h` in
  `prepare_reference` and completes cross-module imports in
  `finish_generated`; zlib migrates its two test programs one at a time in
  `migrate`; STC will stage template instantiations in `stage`.
- **`WoBundle`** (`build/wo.with`) is the compiled artifact: name, corpus
  spelling, root, target, ABI stamp, store slot. `corpus_bundle_plan`
  derives one from a `Corpus`; today every corpus produces one bundle, and
  the two records stay separate so that can change (one upstream backing
  several bundles, or several small corpora sharing one) without touching
  the registry.
- **The registry** (`build/corpora.with`): `corpus_count()` and
  `corpus_at(i)`, in bundle order. `build.with` derives `corpus_plans` from
  it and every site loops; the embedded-stdlib exclusion, the compat
  runtime's `exclude=` args and the spec inventory's `internal-module=`
  args come from the same list; `corpus_pipeline` registers the generic
  targets for each corpus — `<stem>-download`, `<stem>-reference`,
  `<stem>-prepare-reference`, `<stem>-migrate`, `<stem>-check-generated`,
  `<stem>-promote`, `<stem>-bundle-root` (regenerates the root),
  `<stem>-bundle-root-check`, `<name>-wo-drift` — and then the corpus's
  own lanes. A corpus is present everywhere it must be by construction.

Adding a corpus: one `build/<corpus>.with` with `pub fn <corpus>_corpus() ->
Corpus` (its facts and hooks; the lanes hook registers its upstream test
lane), one line in `corpus_at`, and `corpus_count` bumped. The registry
is indexed rather than a `List[Corpus]` because a `Corpus` is ephemeral
(its hooks take references, which a plain record may not hold) and the
pinned seed's comptime evaluator iterates a `List` of ephemeral records
incorrectly; every other shape in the registry is what the seed already
evaluates for `Target`.

The proof of the refactor was byte identity: with the same migrator, the
old per-corpus pipelines and the registry pipeline produce identical
migrated trees, and `wo-drift` rebuilds every stored bundle byte for byte.
The one deliberate text change is the bundle root's header comment, now
written by the generic generator (`with build :<stem>-bundle-root`).

What each is today, and what changes. Both follow the one pattern; every
later corpus follows it from day one.

**pcre2 today.** `lib/std/engines/pcre2/` holds the migrated modules. A 297-line
shim, `rt/regex_runtime.with`, imports all of them and exports `with_regex_*`;
it is compiled whole-module to IR and then to `regex_runtime.o` three
times per build (`bootstrap-`, `stage2-`, `cross-` targets), embedded
through the `EmbedObjectFiles` assembly generator
(`with_embedded_regex_runtime_o_start/_end`), and linked on demand when a
program's undefined symbols need it (`Link.with`'s
`link_stage_undefined_symbols_need_regex_runtime`). `std.regex` and the
compiler itself (SemaCheck 12 call sites, CCodegen 10, CiMigrate 3,
CodegenDispatch 1) call the shim.

**zlib today.** `lib/std/engines/zlib/` holds the migrated modules (package
`std.engines.zlib`); `std.zlib` imports them directly (the model facade). Nothing
prebuilt: every consumer (`std.build`, `build/zlib_gzip.with`,
`build/zlib_gunzip.with`) compiles the corpus in-unit.

The corpus package and the facade never share a dotted path (`std.engines.pcre2` /
`std.regex`, `std.engines.zlib` / `std.zlib`): the frontend resolves a dotted
import's parent module as a fallback, so a `lib/std/zlib.with` beside a
`lib/std/zlib/` corpus would be pulled into the `--no-prelude` bundle build
and fail there. `build/wo.with` refuses such a corpus by name.

**After.**
- `pcre2.wo` = `lib/std/engines/pcre2/` (source) + its migrated tests + one object per
  target × ABI version, built by a `pcre2-wo` target from a bundle root that
  imports every module (today that root is the shim's `use` list), keyed
  and stored per §"How the compiler build uses `.wo`s", built only when
  absent. `zlib.wo` likewise from `lib/std/engines/zlib/`.
- The embed generator and `Link.with`'s name→slice table become data-driven
  over the set of bundles instead of three hardcoded objects; on-demand
  linking generalizes from "needs regex runtime" to "an undefined symbol
  belongs to bundle X" using each bundle's manifest symbol list (this is
  also the link-time interface check).
- `std.regex` imports `std.engines.pcre2` directly, exactly as `std.zlib` imports
  `std.engines.zlib.*`; the compiler's internal callers move onto `std.regex`;
  `rt/regex_runtime.with` and the `with_regex_*` seam are deleted (D30).
- Each bootstrap stage links the store's objects; stage1 (built by the
  seed) receives them as plain link inputs from `build.with`, stage2 and the
  release binary embed them.

**Order of batches.** (A) extract the ABI-defining classifier and naming
into `src/FnAbi.with` beside `TypeLayout.with`, add `WITH_ABI_VERSION`, record
the ABI-source hash, add the battery check — alone in its battery
(codegen-touching). (B) the `.wo` mechanism: store, key, manifest,
data-driven embed and link tables, on-demand linking. (C) pcre2: bundle
target, `std.regex` over `std.engines.pcre2`, compiler callers off the shim, shim
deleted. (D) zlib: bundle target, consumers link it. (A) comes first so
the key is narrow from the first bundle; without it the only correct key
includes the whole of `Codegen.with`, which recompiles the corpora on most
compiler commits — the thing this design exists to stop.

## Implementation notes (batch B, the mechanism)

Everything below reuses an existing mechanism; the new code is glue.

**Object build.** `with build <root>.with --emit-obj -o <store>/<name>-<key>.o`
compiles the bundle in module-object mode (`emit_object_to_path`), so
every function is `__with_mod_<hash>__<base>`. The hash is of the module's
*canonical* path, and a bundle's modules are reached as `std.<corpus>.*`,
whose canonical path is `<embedded-std>/std/<corpus>/<module>.with` — the
same string in every checkout and every compiler generation. This is why
bundle sources live inside the embedded stdlib tree (`lib/std/<corpus>/`,
as pcre2's and zlib's already do) rather than a checkout-relative
`lib/vendor/`: a module reached by a filesystem path would hash an
absolute path into its symbols and the bundle would not be portable. The
root file is a `use` list of every module in the corpus (a bundle root is
generated by the corpus's migrate action, so it is always complete).

What the object defines (`Codegen.decl_path_is_bundle_owned`,
`decl_path_is_bundle_carried`): every function and global of a module
under `--bundle-corpus`, however it was reached; and, as *carried copies*
with internal linkage, the functions of any other With module the corpus
reaches that no other bundle provides — zlib's gz modules call std.libc's
`open`/`read`/`write`/`close`/`lseek` wrappers, which a consumer compiles
whole-program under bare names, so a declared-only module-link-named
reference from the object could never link; internal linkage lets each
bundle carry its own copy and `globaldce` drop the unreached ones. A
module another bundle provides stays declared-only. A carried module's
globals are never duplicated (that would fork state per bundle): they
stay declared-only, and a corpus reaching one fails at link naming it.

**Key.** `key = sha256(corpus_sha | target | abi_sha)` where `corpus_sha`
is the content hash of the bundle's `src/` (the build cache's
`build_cache_hash_directory_w_files` shape), `target` the triple, and
`abi_sha = sha256(docs/with-abi.sha256)`, the recorded hashes of the
ABI-defining sources. The compiler bakes its own `abi_sha` in at link time
(a second post-link sentinel beside the version stamp; `with version
--abi-sha` prints it), so a bundle built by compiler X carries X's ABI
identity, and a compiler that links a bundle checks the manifest's
`abi_sha` against its own — a mismatch is a hard error, never a silent
link (#761). An unstamped image — linked as a program (`with build
main.with`), so `with version --abi-sha` prints the placeholder — has no
identity to compare and links its embedded bundles and an explicit
`--link-bundle` unchecked, as a hand-linked compiler keeps no generation
(#1815, #1330).

**Durability (D138, Eric 2026-10-20).** A stored bundle is never rebuilt
because the compiler changed; the compiler that built it is provenance
(the manifest's `generation`), not a key. It is rebuilt when what it is
made of changed — the corpus, or a non-corpus module the object carries a
copy of (the manifest's `carried <module>` lines, which the build hashes
into `carried-sha`) — or when what it links against changed: the ABI
identity, or a contract it imports. Between 2026-09-09 and 2026-10-20 the
key also carried a hash of the tree's `src/`, after a stored object built
before the carried-copy rule referenced `std.libc` wrappers the new codegen
no longer defined; that is the import rule's refusal below, not a reason to
recompile every bundle on every commit (the store held 43 generations of one
unchanged zlib object; at fifty thousand bundles nothing per-commit may
touch them).

**Imports.** `--emit-bundle-manifest` records every symbol the object
references and does not define, one `import\t<symbol>\t<rt|foreign>\t<contract>`
row each, and the runtime bundle (D30) records every runtime symbol it
defines, one `provides\t<symbol>\t<contract>` row each. The contract is the
declaration's parameter types and effects, variadicity and return type,
spelled canonically (`BundleInterfaceEmit.bundle_symbol_contract`): `rt`
when this compiler's runtime provides the symbol — and then under the same
contract the corpus declared, or the build refuses the bundle (one symbol,
one contract, #761) — `foreign` when the platform does (libc). An undefined
symbol no declaration of the unit names (a module-link-named reference to
a module the object should have carried) is refused at the bundle build:
nothing at a consumer's link could define it. Every link — an embedded
bundle, `--link-bundle` — refuses a bundle whose `rt` imports this
compiler's runtime no longer provides as declared
(`Link.link_stage_bundle_import_drift`, naming the symbol and both
contracts), and the store applies the same rule before reusing a slot
(`build/wo.with wo_slot_status`), so a compiler never embeds a bundle it would
refuse. A bundle or a runtime from before the rows is judged as before: it
must be the compiler's own generation.

**Who builds a bundle.** The compiler whose baked `abi_sha` equals the
key's. In the bootstrap chain that is stage1 (the first compiler carrying
the tree's ABI); the seed builds bundles only for its own `abi_sha`,
which stage1's *link* uses (stage1's code was compiled by the seed). When
the ABI sources are unchanged — the normal cycle — both hashes are equal,
one stored object serves the seed, every stage, and the release binary,
and nothing is compiled. Because stage2 and stage3 embed the same stored
bytes, fixpoint holds for bundles by construction.

**Manifest.** `<name>-<key>.manifest`, written by the compiler with the
object (`--emit-bundle-manifest <path>` alongside `--emit-obj`): `name`,
`key`, `corpus_sha`, `target`, `abi_sha`, and one `prefix
__with_mod_<hash>__` line per module in the bundle. The prefixes are the
on-demand predicate and the link-time interface check: an undefined
symbol starting with a bundle's prefix means that bundle links.

**Store.** `$WITH_WO_DIR`, default `~/.local/with-wo/`, outside `out/`.
Release assets per corpus version later; source always in the tree.

**Link.** `Link.with` gains: `--link-object <path>` (repeatable; a plain
extra object, the way workspace units already join through
`extra_objects`) for `build.with` to hand a stage link its bundles; and
on-demand bundle selection after the undefined-symbol probe, over the
compiler's *embedded* bundles — a generated `out/gen/compiler/
EmbeddedBundles.with` (the `EmbeddedStdlibData.with` pattern) listing each
bundle's name with `with_embedded_wo_<name>_o` and `_manifest` blobs
(produced by the existing `EmbedObjectFiles` generator from the store
files). Empty index until the first bundle. Selection extracts the blob
to the link temp dir, exactly as `regex_runtime.o` is extracted today.

**Build.** `build.with` gains a `wo_bundle(name, root, source_dir)` helper
that registers `<name>-wo` (key computation; skip when the store has the
object; else run the right compiler with `--emit-obj
--emit-bundle-manifest`; publish atomically), adds the object and
manifest to the `embedded-objects` inputs for the stage that embeds
them, and passes `--link-object` for the stage links. The `wo-drift`
lane (rebuild to a scratch object with the current compiler, run the
corpus's migrated tests against stored and fresh) lands with the first
bundle.

**Declarations only for bundle-provided modules.** A program that `use`s
a module an embedded bundle provides must not compile that module's
bodies in-unit — that would duplicate every symbol the bundle defines and
the on-demand predicate would never fire (no undefined symbol would
reference the bundle). So codegen consults the embedded bundle index once
and, for every declaration whose source module carries a bundle prefix,
emits a declaration only, exactly as it does for `extern fn`; the body
comes from the bundle at link time. Sema still checks against the source.
A bundle module may not define generic functions or comptime bodies (the
C-shaped boundary of `docs/abi/abi_roadmap.md` Level 0; the bundle build
refuses one), so nothing from a bundle is ever instantiated at a use site.
Facades (`std.regex`, `std.zlib`) are stdlib source outside the bundle and
compile in-unit as before. (Batch C revises the bootstrap consequence:
stage1 must link the bundle through `--link-bundle` too, or stage1
compiles the corpus in-unit into stage2 while stage2 links the bundle
into stage3 and fixpoint breaks.)

**Order inside the batch.** (1) `--link-object`; (2) the ABI-sha stamp and
`with version --abi-sha`; (3) `--emit-bundle-manifest`; (4) `Link.with`
embedded-bundle selection with an empty index; (5) declarations-only
codegen for bundle-provided modules — all landed in `467aae3e` and
`8014b8e3`, battery green, reseeded. (6) the `build.with` helper and store
land with the first bundle (batch C).

## Implementation notes (batch C, pcre2) — ruled, D39

**Two gaps batch B left** (found mapping pcre2; fixed first as batch C0,
alone in a battery because both touch symbol naming):

- Whole-program codegen names a function by its bare base name
  (`fn_abi_module_link_name` with mode 0), but a bundle defines
  `__with_mod_<hash>__<base>`, so a bundle-provided call site would never
  reference a bundle symbol and the on-demand predicate would never fire.
  The three `module_object_mode != 0` naming guards in `Codegen` become
  one predicate — this path uses module link names — true in
  module-object mode or when an embedded bundle provides the path.
- `codegen_canonical_module_path` joins a tree-resolved `lib/std/engines/pcre2/x.with`
  with `$PWD`, so a bundle built from a checkout would hash an absolute
  path into every symbol. The rule maps `lib/std/<rest>` (and
  `…/lib/std/<rest>`) to `<embedded-std>/std/<rest>`, the identity Sema's
  module naming already applies. ABI-defining: re-record
  `docs/with-abi.sha256`. Verified by `--emit-bundle-manifest` on the
  corpus root printing `<embedded-std>/std/engines/pcre2/…` prefixes.

**The measured constraint.** `with check lib/std/engines/pcre2/pcre2test.with` takes
6.06 s; hello world 0.03 s. `std.regex` is imported by the prelude, so
"the facade imports `std.engines.pcre2.*` directly" would put six seconds of Sema on
every program. Batch B's declarations-only rule saves codegen, not Sema.
So a bundle ships its interface, and the compiler embeds interfaces,
never corpus sources.

**Interface (`.wi`) — D39.** A `.wi` is a compiler-recognized source
flavor: ordinary With declaration syntax read in an interface-only parser
mode, in which a function may omit its body and a storage-backed global
may omit its initializer. Ordinary `.with` source never admits either, so
the language does not acquire C-header forward declarations by accident.
In the AST the state is typed, never implied by a missing node: a
function declaration's body is `SourceBody | InterfaceBody`, a global's
initializer is `Expr | InterfaceProvided`, under the invariant that
anything requiring implementation information rejects or ignores
`InterfaceBody` and anything operating on declarations works identically
on both. The compiler writes the interface after full Sema
(`--emit-bundle-interface <path>`, beside `--emit-obj`) from finalized
semantic declarations, never as a syntactic projection: one `module
<embedded-std>/std/<corpus>/<name>.with` section per bundle module holding
the `pub` types with exactly the declarations needed to reproduce their
layout (canonicalized, no alias or import chains), `pub const NAME: T =
<folded value>` (canonical folded constants, never the source
expression, so interface constants carry no implementation
dependencies), `pub let NAME: T` for storage the object supplies, and
every `pub fn`/`pub unsafe fn` signature. Consumers resolve a
bundle-provided module to its `.wi`, run ordinary declaration, type and
layout Sema on it, and never body analysis or MIR for bundle
implementations. A generic or `comptime` declaration in a bundle module
is a bundle-build error (Level 0's C-shaped boundary,
`docs/abi/abi_roadmap.md`).

**Callable semantics are the declaration — D39.** No body-inferred
ownership or effect information is part of an interface. `T` is
consumed; `&T` is borrowed for the call; `&mut T` is a mutable borrow;
`move self` consumes the receiver; `mut self` is the mutable receiver;
raw pointers carry no With ownership beyond their declared type; a
returned reference's origin follows deterministic elision — the receiver
if there is one, else the single borrowed parameter, else the declaration
is ambiguous and the bundle build rejects it (`pub fn choose(a: &Foo, b:
&Foo) -> &Foo` has no interface under the default rules). A source
function whose `T` parameter is not consumed was declared wrong and
should say `&T`; the boundary exposing that is a feature. When an API
genuinely needs to state an origin, With's source language gains a way
to say it (conceptually `-> &Foo from a`): a real language feature for
authors, never an interface-only annotation of inferred Sema facts. If a
caller must know it for correctness, it belongs in the contract.
A declared `@[effect]` pin is declaration, not inference (D30 step 2,
2026-10-20): the interface prints it on the declaration exactly as the
parser reads it (`@[effect(ctx: escape_value)]`), the fingerprint row
carries the pinned bits in place of the type's declared effect, and the
interface twin applies it as an extern's pin. It is the one spelling of
what a raw-pointer parameter retains — the runtime keeps
`with_thread_spawn`'s `fn_ptr` and `ctx` — which no type spells and the
runtime bundle must carry; on a runtime ABI definition the pin is that
declared contract, on any other bodied function a checked one (§16.3d).

**Global writes are the declaration — D79.** A call writes every global
its callee writes (§21.1 rule 1), so for a function that crosses a bundle
boundary, which counted globals it writes is part of its contract. A
`pub` function of a bundle states them in a trailing clause,
`writes COUNTER` or `writes COUNTER, other.TOTAL`, the last clause of the
declaration:

```
pub fn bump() writes COUNTER:
pub fn get() -> &Foo from a writes COUNTER:
```

A function with no clause writes no counted global, and the bundle build
verifies both directions against the body. A body that writes a
counted global its clause omits is an error, and the diagnostic offers
the text to insert ("add `writes COUNTER` to `bump`'s declaration"). A
clause that names a global the body does not write is a warning, not an
error: declaring more is conservative, and it is how an author reserves a
later write without changing callers. The counted globals are the
exported globals, and every global that is an origin of an exported
function's returned view (§21.1 rule 6; amended 2026-10-03, D84); a
write to other bundle-private state cannot conflict with a caller's
view. A
function that calls another bundle's function declares at least that
callee's set, checked from the two interfaces without either body. The
clause names whole globals by name or path; a field of a global is not a
separate entry. `writes` is a keyword only in that position. The
interface prints the clause exactly as written. A caller treats a bundle
call as writing its declared set and nothing else.

**Fingerprint — D39.** The bundle build proves the interface is exact,
not merely parseable: Sema computes a canonical exported-declaration
graph from the full source and, separately, from the emitted `.wi`,
hashes both, and requires equality. The graph covers type layouts and
ABI-relevant field offsets, enum discriminant values, parameter and
return types, receiver mode, declaration-level ownership and borrow
modes, calling convention, visibility, constant type and value, extern
function-pointer signatures, and generic constraints when applicable.
The fingerprint is recorded in the manifest, so an object and an
interface from different generations can never be paired: the consumer
checks it before linking. An emitter bug is a build failure, never an
ABI corruption.

**Emitter and fingerprint (batch C2, implemented).** `with build <root>
--emit-obj --bundle-corpus <rel> --emit-bundle-interface <x>.wi
--bundle-fingerprint <a>` writes the object, the interface and the
source-side fingerprint from the Sema codegen hands back (layouts
frozen); `with check <x>.wi --bundle-corpus <rel> --bundle-fingerprint
<b>` reads the `.wi` as the whole bundle (every `module` section
registered, a synthesized root importing each) and writes the
interface-side fingerprint; the bundle build requires `a == b`. The
manifest records `fingerprint` and `interface-sha` (sha256 of the `.wi`
bytes); `--link-bundle` refuses an interface whose sha is not the
manifest's. `--bundle-corpus std/engines/pcre2` selects `<embedded-std>/std/engines/pcre2/…`;
`std/wi_demo` selects the single module `<embedded-std>/std/wi_demo.with`.
The emitter (`src/compiler/BundleInterfaceEmit.with`) prints from Sema's
finalized tables only, never source text, never a placeholder: a
declaration it cannot state exactly is a loud error naming it and
nothing is written. Per section: the `use` lines its declarations need, in
import order — every corpus sibling, and a module outside the corpus only
when one of the section's declarations names a type it declares; a
body's imports are implementation, never interface (pcre2_maketables'
`use std.libc` stays out of every program's prelude closure, where its
stdio globals would shadow any local named `stdout`) — (a module holding
only `use` lines, as pcre2's migrated table modules do, still gets a
section), then types, consts, storage globals, extern fns,
free fns and impl blocks, each group bytewise by name. Exported: every
`pub` declaration plus every corpus type a printed declaration names,
with its own visibility (a layout needs its field types; a std-tier
consumer sees private std declarations through Sema's internal
boundary either way). Aliases are emitted as declarations and resolved
inside every other spelling; `impl Copy for T` follows a Copy type;
struct field defaults are printed when they are literals, casts of
literals (`0 as c_ulong`) or repeat arrays (`[0 as u8; 32]`); a plain
enum never gets `= N`, a discriminant enum always does, with its backing
type. A generic function is corpus-internal at Level 0 (its body
instantiates at each use site, and an interface carries no bodies): it is
omitted from the interface, named there by a note line and in the
manifest's `omitted` lines, and the build warns — a migrated C corpus
exports its macro helpers this way. A variadic function crosses the
boundary spelled as in source (`..., ...`): a .wi is ordinary declaration
syntax (§18.5c) and Sema gives the declaration the same variadic signature
it gives the source, so a migrated corpus keeps its C-shaped entries
(zlib's `gzprintf`); the fingerprint row carries the `...` marker. Refused:
generic types and impls, async/gen/comptime/`@[c_export]`
functions, extension methods, default parameter values, destructured
parameters, a type with a `drop` method, a droppable mutable global, a
const whose folded value is not a literal, an ambiguous returned
reference (the C1 message), trait objects and Range types, ephemeral or
derived types, traits, `c_import`, extern storage, selector imports.
The fingerprint (`src/compiler/BundleFingerprint.with`) is sha256 over
sorted TSV rows holding spellings and layout numbers only — one `module`
row per corpus module; type rows with kind, size, align, Copy-ness,
layout flags, visibility, fields (name, spelling, offset, explicit
align, default) and variants (name, discriminant, payloads); const,
global, extern and fn rows, the fn rows carrying the receiver mode,
unsafe-ness, per-parameter spelling, share-place verdict and DECLARED
effect (SemaCheck's `declared_param_effect`/`declared_view_origin`, the
rule C1's interface Sema applies, so source and interface agree, or the
parameter's `@[effect]` pin where one is declared), the
return spelling and the declared view origin. The source pass warns when
a plain `T` parameter's body only reads it — the D39 "declare it `&T`"
signal. The harness `bundle-interface-tests` regenerates
`test/bundle_interface/wi_demo.wi` byte for byte, requires
fingerprint equality, checks that five interface mutations (a pin dropped among them) change it, runs
the consumer against the emitted interface, and fires each refusal.
Measured on pcre2 (2026-09-02, stage1): a 4.3k-line `.wi`, source and
interface fingerprints equal, and a tiny `std.engines.pcre2` consumer's `check`
drops from 5.2 s through the source to 0.26 s through the interface.
Corpus findings for batch C3: `defs.with` exports 46 generic functions
(migrated C macros such as `INT8_C[T]`, `PCRE2_GLUE[T]`, `MAX_255[T]`);
they stay corpus-internal and are omitted from the interface (above);
`pcre2_chartables.with`, `pcre2_tables.with` and `pcre2_ucd.with` carry only
`use` lines.

**Resolver.** `use std.engines.pcre2.X` on a compiler whose bundle index provides
`<embedded-std>/std/engines/pcre2/X.with` reads that module's interface section;
otherwise the source, as today. `lib/std/engines/pcre2/` stays out of
`EmbeddedStdlibData.with` (it is excluded today), and that exclusion becomes
the rule for every corpus: three blobs per bundle (object, manifest,
interface), never the 5.5 MB of source.

**`--link-bundle <store>/<name>-<key>`** (repeatable) replaces the bare
`--link-object` for stage links: it names the object, the manifest
(prefixes → declarations only) and the interface (resolver) together, so a
compiler with an empty index (stage1) compiles exactly what a compiler
with the bundle embedded compiles.

**Bootstrap chain.** `wo_bundle("pcre2", "lib/std/engines/pcre2", <root>)` registers
`pcre2-wo`: key = sha256(corpus_sha | target | abi_sha) with `corpus_sha`
from `build_cache_hash_directory_w_files` over the root's closure; store
`$WITH_WO_DIR` (default `~/.local/with-wo/`); present → nothing runs;
absent → the compiler whose stamp equals `abi_sha` builds it (`--emit-obj
--emit-bundle-manifest --emit-bundle-interface`, published atomically).
seed → stage1: the seed's own embedded bundle when it has one, else the
corpus in-unit once (only until the reseed after this batch). stage1 →
stage2: `--link-bundle` with the tree-ABI bundle stage1 built; stage2
embeds it. stage2 → stage3: stage2's index; same stored bytes, so
fixpoint holds by construction. Cross compilers embed the `--target`
bundles the release compiler builds (#946): each cross lane has its own
plan (`wo_bundle_plan_for_target`, `build/wo.with`) — the same corpus, root
and ABI, a store slot keyed by the target's `target_spec_resolved_name`
spelling, targets `pcre2-wo-<os>-<arch>{,-build,-install-*}`, the tree
copy under `out/wo/<target>/` — built by the release compiler with
`--target=<triple>` for the object, interface and manifest AND for the
second fingerprint pass (`with check <x>.wi --target=<triple>`), so both
fingerprints are the target's; the lane's embedded-objects set carries
that slot's blobs. Only bootstrap-lib keeps zero-length blobs (stage1 is
linked before the tree's bundle exists). The five `regex-runtime-ir`/`-object`
target pairs and the `regex_runtime.o` entries in `Link.with`,
`build/package.with`, `build/emit_c.with`, `build/runtime.with`, and
`install-regex-runtime` go away.

Stage2 and stage3 receive `out/stage/lib/embedded_objects.o` explicitly
through the build action's `embedded-object=` input, forwarded to the
linker as `WITH_COMPILER_EMBEDDED_OBJECT`. Its producer embeds the
runtime stage1 compiled (`out/bootstrap/lib`, #1815: stage2's code is
stage1's codegen) and adds the tree's bundle blobs. Stage1 keeps
`out/bootstrap-lib/embedded_objects.o`, whose bundle slots are empty.
These are separate graph outputs: linking a `.wo` with `--link-bundle`
does not embed its object, interface, or manifest in the resulting
compiler. The explicit embedding input also prevents a warm `out/lib`
from masking an empty stage payload. A missing selected embedding object
is a hard link failure. See [the cold-build diagnosis](macos-stage-bundle-debug.md).

**Root.** `rt/regex_runtime.with`'s `use` list (32 modules; `pcre2test` and
`pcre2posix` are harness, not bundle) is the bundle root, moved to
`lib/std/engines/pcre2/bundle.with` and written by the migrate action, which already
post-patches `use` lines into three modules
(`pcre2_ensure_generated_dependencies`).

**Retiring the shim (D30).** `std.regex` imports `std.engines.pcre2.*` through the
interface and calls pcre2 directly, as `std.zlib` does; `Regex.__literal_code`
stays the regex-literal entry and gains `Regex.__capture_count`, so
codegen's `gen_regex_literal_value` calls facade functions only;
SemaCheck's compile-time literal validation (`validate_regex_literal`)
uses `std.regex` like any program — the compiler is one more user of the
facade and links the bundle on demand; `CCodegen`'s ten `with_regex_*`
prototypes, `CiMigrate`'s borrowed-str mask, and `rt/regex_runtime.with` are
deleted; `build/emit_c.with` stops harvesting `with_regex_` exports (its
"found no runtime exports" check retires with the last runtime export; in
the emit-C lane the corpus compiles in-unit as C, no bundle involved).

**Lanes.** `wo-drift`: rebuild the bundle to a scratch object with the
current compiler — byte-identical to the stored one when corpus and ABI
are unchanged (determinism of the bundle itself) — and run `:pcre2-test`
(upstream RunTest) with `pcre2test` linked against the bundle.
`abi-hash-check` already guards the key.

**Known debt.** #941: the migrator emits `/`-based 128-bit overflow
helpers; the promoted `defs.with` files carry a hand edit a re-migrate would
drop. The generator is fixed before the first `wo-drift` run.

**Ruled** as D39 (2026-09-02); the spec projection landed
the same day with Eric's blessing of the words: specification §3.4 (the
separate-compilation origin rule) and §18.5c (bundles and interfaces).

## Shim retired (batch C4, 2026-09-04)

`rt/regex_runtime.with` and every `with_regex_*` hook are gone (D30's
regex seam). `std.regex` imports ten `std.engines.pcre2` modules through the
embedded interface and calls pcre2 directly; `Regex.__literal_code` and
`Regex.__capture_count` are the regex-literal entry points codegen calls
(`CodegenDispatch.regex_facade_fn`); `SemaCheck.validate_regex_literal`
compiles the literal with `Regex.compile_flags`, so the compiler is one
more user of the facade and its own link selects the embedded bundle.
Retired with the shim: the five `regex-runtime-ir`/`-object` lane pairs
and the `with_ir_target` helpers, the `regex_runtime_o` blob in every
embedded-objects set, `install-regex-runtime`, Link.with's on-demand
selection and its transitive probe (no on-demand runtime object references
a bundle any more; selection reads the program's own undefined symbols),
CCodegen's prototypes, CiMigrate's borrowed-str mask, emit_c.with's harvest
and `package.with`'s `regex_runtime.c`. The emit-C lane compiles every
embedded bundle's corpus in-unit: `--emit-c` registers no interface
(`Compilation.emit_c_in_unit`), the compiler's own C is emitted by the
release compiler with `--bundle-corpus std/engines/pcre2` (#955, option a), and the
C backend no longer redeclares a name the included libc headers own
(`strchr`, `__stdinp`…) while emitting `with_libc_*` prototypes from
std.libc's declarations.

**What the prelude reaching a corpus exposed.** Every program now carries
pcre2's interface (3,057 `pub let` globals, 87 types, 206 functions)
through `std.regex`, and Sema's global scope is flat (D29 campaign B):
`PACKAGE`, `NULL`, `BUFSIZ` collided with programs' own declarations,
std.libc's `stdout` (imported by `pcre2_maketables`'s body) with a local
`let stdout`, and a prelude function's locals with any top-level global.
Landed with C4: the ambient tier is the prelude's enumerated list and the
modules it names, not their closure (`init_module_graph`); an interface
section carries only the imports its declarations need (the emitter drops
`use std.libc`; fingerprint unchanged); interface globals live in a side
table reachable only by an explicit import (`Sema.interface_global_index`,
`MirLower.ensure_global_local` prefers source declarations); a local may
take the name of a global its module never imports (`scope_put_at`,
`scope_put_consuming_rebind_at`, restored by `pop_scope`). An unimported
interface global is an undefined variable — D29's fallback tier is not
implemented, and nothing offered these names before C4.

**Measured** (darwin-arm64, main `947b9e79` vs this batch; the release
compiler unless noted):

| | before | after |
|---|---|---|
| release compiler binary | 109,229,696 B | 108,695,600 B (−534,096) |
| hello-world `with check` | 0.03 s | 0.23 s with the shim retired; **0.04–0.05 s** with the interface on demand (below) |
| behavior-tests lane | 144 s | 414 s with the shim retired; 177 s with lazy collection; final on-demand A/B ratios **1.018 and 1.032**, below the 1.10 gate (below) |
| `with build` from a clean `out/` (bundle in the store; a battery was running on the same box) | 251.8 s (59 targets; regex-runtime-ir 5.7 s + bootstrap 5.5 s + objects) | 295.8 s (55 targets; stage1 +9 s, stage2 +25 s, link-compiler +29 s — every stage now Semas the interface; re-measure idle) |

**The interface on demand** (Eric's ruling: the cost above "is a bug; we
must fix it now before landing it"; hard gates — hello-world within
0.05 s for hello-world; the lane within 10% of the pre-C4 baseline).
Eric's subsequent ruling is to measure the lane locally as an interleaved
A/B ratio under normal laptop activity, with the first cold pair excluded;
an idle box is not required. Profiled with `WITH_PROFILE=1` (which now splits
`frontend.comptime` into prepare/transform and `check_module` into
`[profile] sema.<phase>`), the 0.20 s was `Sema.collect_declarations` run
three times per compile (comptime pre-Sema, the transform's Sema, the
frontend's) over the 3,828 interface declarations — 97 ms each — plus the
87 types' field defaults (70 ms) and per-identifier linear scans of
4k-entry visibility vectors in `check_bodies` (46 ms); after those, the
`.wi`'s own lex+parse ×2 (Resolve, then the import worklist) and its 937
`use` lines. Five mechanisms, each its own commit:

1. *Lazy collection* (`SemaDecl.prepare_interface_demand`): S is every
   symbol a non-interface node carries (every node records its file id);
   an interface declaration is demanded when its name — a method's bare
   name, an impl's target type — is in S, its subtree's symbols join S,
   to a fixpoint. Every whole-module pass and codegen loop skips an
   undemanded interface declaration (`decl_is_lazy_skipped`); field
   defaults skip every interface type. A `.wi` root and `--bundle-corpus`
   collect everything (`Zcu.interface_eager`: the emitter, the fingerprint
   and the check-wi pass read the full tables). `astpool_clone_deep` now
   keeps each node's file id.
2. *Indexed lookups*: `decl_visibility_*` chained by symbol and by node,
   `sig_names` chained by resolved text, an `extern_var_texts` set — the
   scans walked every declaration per identifier.
3. *Source wins a flat name whatever the order* (D29-B is pending):
   pcre2's `is_alpha`/`is_digit`/… beside std.string's, its
   `pub extern fn abort` beside every module's. `collect_fn_decl`,
   `collect_extern_fn` and codegen's `declare_function_at_inner` let an
   interface declaration yield to a source one.
4. *Sections parsed on demand*: Resolve and the import worklist read a
   section's imports from its `use` lines as text (no use declaration of
   a section enters the pool); once every source module is in,
   `merge_interface_sections_on_demand` parses whole declarations by
   demand as chunks with their own file ids, to a fixpoint, and places
   them before the root's declarations (`is_local_decl` takes the pool's
   tail). `[profile] frontend.interface 3.4 ms sections=32 lines=59 of
   3405`; parse decls 4771 → 463. A declaration includes its leading
   attributes and indented body; an inherent impl is demanded by its
   target type. The bundle-interface battery covers method receivers,
   a packed layout, and an import that demands none of the bundle types.
5. Sema's lazy layer stays underneath: it sees only the parsed lines and
   demands them all.

Measured on this box (stage1/release, idle, cold run excluded):
hello-world check 0.46 → 0.07 (lazy) → 0.05 (on demand) → 0.04 s (text
imports); `behav_derive_clone.with` check 21 ms on the seed, 40 ms here
(parse 5.5, resolve 10.3, imports 0.5, interface 4.7, comptime ~8,
sema ~5); `test` of it 0.40 s vs the seed's 0.39–0.54 s and the
shim-retired compiler's 0.81 s.

**Final local behavior gate (2026-09-08).** Pre-C4 main `79d523f4`
(`main79`) versus rebased C4 `973a738a` (`c4r`), using each tree's release
compiler. Runs were sequential A/B/A/B on the same laptop; each tree used
its own `out/wo-store-test` via `WITH_WO_DIR`. Test-pass and per-file verdict
caches were cleared before each measured lane. Timings below are the
runner's `[time] behavior-tests` wall times, excluding build dependencies.

| pair | pre-C4 | C4 | C4 / pre-C4 | result |
|---|---:|---:|---:|---|
| initial pair, excluded | 254.8 s | 261.3 s | 1.026 | green |
| warm pair 1 | 263.9 s | 268.7 s | **1.018** | green |
| warm pair 2 | 275.6 s | 284.3 s | **1.032** | green |

Every measured baseline run passed 985 files; C4 passed 986, including
the added corpus-import regression fixture. All had zero cached files.
Both warm pairs pass the **ratio ≤ 1.10** gate on the landing tree. This
establishes the performance gate; the full build/fixpoint/audit/test and
seed-compatibility battery remains a separate landing requirement.

## Non-goals

- Dynamic linking (`.so`): a runtime loader, C-ABI symbol tables, and
  version games; nothing here needs it.
- Third-party `.wo` distribution across compiler *releases*: possible
  once `WITH_ABI_VERSION` has been stable for a while, but not a promise
  made now while D22/D27/D30 are still moving pass modes and layouts.

## The runtime bundle (D30 R3, 2026-10-20)

The runtime is a bundle too, with this document's artifact shape and
none of its store (D30):

- **Corpus.** `--bundle-corpus rt` names the embedded runtime tree
  `<embedded-rt>/rt` (`bundle_corpus_contains`), and `use rt.<module>`
  resolves to `<embedded-rt>/rt/<module>.with` as `use std.x` resolves to the
  embedded stdlib. The root is generated per host by `rt-bundle`
  (build/rt_bundle.with): one `use` per module of the in-unit lane's set.
- **Build.** `stage1-rt-bundle` compiles it with stage1 under
  `WITH_RT_IN_UNIT=1` into `out/bootstrap/lib/rt.{o,wi,manifest}`;
  `rt-bundle` compiles it with stage2 into `out/lib/`. The interface is
  checked against the source's declaration fingerprint as a corpus
  bundle's is. A module's own foreign seam — its `extern var`s and
  `c facade` blocks — is the object's, not interface material, and is
  omitted rather than refused.
- **Key: the compiler generation, never the ABI hash.** The slot is
  embedded (`wo_rt_*` blobs, `rt` in the bundle index) and consulted only
  when `link_stage_embedded_runtime_is_this_generation()`; an rt bundle
  is never fetched from the store and never links across generations
  (D30, D132, #761). `rt-bundle-fixpoint` (in `:fixpoint`) proves the
  bundle stage1 built is byte for byte the one stage2 built: the embedded
  bytes are the in-unit result.
- **Link.** Under the lane the bundle object joins every link (its
  symbols are the flat `with_*`/`rt_*` names, not module prefixes, so the
  prefix predicate does not apply); in the object world it never joins.
  Its interface is registered like every embedded bundle's, so a lane
  compile parses declarations instead of runtime bodies.

### Step 3: the standard library imports the runtime (2026-10-20)

- **Imports, not externs.** A `lib/std` module writes `use rt.rt_core`
  (and `use rt.fiber_runtime`, `rt.channel_runtime`, `rt.compat_runtime`,
  `rt.panic_runtime`); the migrator's shared defs do the same. The 227
  `extern fn with_*` declarations of the standard library are gone, and
  the three `@[effect]` pins they carried live on the definitions.
- **By role, never by host.** `rt/platform.with` and `rt/fiber_core.with` resolve
  to the active target's platform module and fiber core
  (`EmbeddedRuntime.embedded_rt_platform_file`, the one owner the in-unit
  parse reads too): `std.net` writes `use rt.platform`, `std.task` writes
  `use rt.fiber_core`.
- **Internal.** The runtime is internal to the standard library (plan §9
  open question 3, answered as predicted): `use rt.*` from a program is
  refused in the §18.3 pass — "a program reaches it through std". The
  runtime's own tree and the build's generated roots import it.
- **An interface everywhere.** Outside the lane a runtime module reaches a
  unit only as its interface: the embedded `rt` slot (host), the target's
  slot in a cross compiler (`cross_rt_bundle_targets` builds one per cross
  tag), or `<runtime root>/rt.wi` beside the objects a compiler links (a
  `:dev` stage1, whose slot is empty — its lane links `<runtime root>/rt.o`
  too, #2485). With none, `use rt.<module>` is refused by name rather than
  compiling the runtime's bodies into a program that links the objects.
- **One symbol, one contract.** An extern's fingerprint row is its symbol's
  (no module column; every corpus module declaring it must agree): the
  runtime's modules each declare rt_libc_exit, and which declaration the
  merge keeps depends on who imports the module. A runtime ABI symbol's
  interface declaration beside a same-named `extern fn with_*` is never
  displaced to `name$in$<module>`.

### Step 4: the flip (2026-10-20)

- **The only path.** Every unit with a prelude parses the runtime's
  interface (Frontend.parse_runtime_modules_frontend, the module set
  `EmbeddedRuntime.embedded_rt_unit_files` owns per target), and every
  link whose undefined symbols reach the runtime joins the bundle's object
  — the embedded `rt` slot of the link's target, or this generation's
  `<runtime root>/rt.o` when the slot is empty — with `fiber_asm.o` off
  wasm and the on-demand `cimport_stubs.o` archive when the unit reaches
  libc or c_import symbols. `WITH_RT_IN_UNIT` is read nowhere; a `--no-std`
  unit (no prelude) gets no runtime, as before.
- **No `.with`-derived runtime object.** rt_core.o, the platform object,
  panic_runtime.o, compat_runtime.o, fiber_stubs.o, channel_runtime.o,
  fiber_runtime.o and fiber.o are not produced, embedded, installed or
  linked by anything: not the stages, the cross tags, wasm32, the emit-C
  smoke's C link, the selfhost C links. The install set carries
  `rt.{o,wi,manifest}`, `cimport_stubs.o` and `fiber_asm.o`.
- **A runtime root's identity.** A directory is this compiler's runtime
  when its `.producer` names this generation, or when its `rt.o` is the
  bytes of the embedded `rt` slot (and its `cimport_stubs.o` /
  `fiber_asm.o` the embedded ones), D132. The stale-root fixture plants a
  stale `rt.o` and `rt.manifest` and proves neither links.
- **R4c.** A runtime function is safe by its declaration (the interface's,
  the definition's): the migrator writes no `unsafe` around a runtime
  helper call, the corpora re-promoted without the 85 wrappers they carried
  (D112), the transition branch that counted such a call as an unsafe
  operation is gone, and an `unsafe` block whose only content is such a
  call is refused as vacuous.
- **Waiting for a seed cut from this tree.** The seed-built
  `out/bootstrap-lib` objects (the pinned seed links stage1 in the object
  world), and the compiler's own `src/` externs becoming `use rt.*`
  (`tools/sweep_rt_externs.with`; the resolver admits the compiler's sources,
  the pinned seed's does not).

## Tree bundles (#3351, 2026-11-17)

A **tree bundle** is the modules of one checkout's directories compiled
once, for that checkout's own tests: `--bundle-corpus tree:<dir>[,<dir>]`
(canonical directory paths) beside the flags every bundle build takes. The
first is the compiler's own (`build/compiler_bundle.with`: `src/` and
`out/gen/`, target `compiler-bundle`, `out/compiler-bundle/compiler.{o,wi,
manifest}`). A test that says `use Sema` used to check, lower and generate
every body of the compiler: 34 s of Sema for a 31-line test, 260 s for
`internals-tests`. Linked with `with test --link-bundle
out/compiler-bundle/compiler`, the same test's Sema is 1 s and the lane 16 s.

It is a build artifact, not a stored `.wo`: never embedded, never chosen on
demand, never published, and read only by the compiler that wrote it in the
same build. That is what lets it carry what Level 0 keeps out of a stored
bundle:

- **An initializer.** A global whose initializer does not fold
  (`HashMap.new()`) is storage the object defines and an initializer the
  object's `<prefix>bundle_init` runs. The manifest names it (`init
  <symbol>`), and the main wrapper of a program that links the bundle calls
  it before the program's own initializers (a program names a tree bundle
  with `--link-bundle`, so it knows at compile time that it links it).
- **The package's view.** Its importers are tests of the same package, so
  the interface prints every function, type and constant, `pub` or not
  (D100). Globals stay out unless `pub`: a function's writes of exported
  globals are a declared contract (§21.1 rule 1), and the tree's functions
  declare none.
- **Declarations as written.** A parameter default and a field default are
  printed as the source wrote them; `@[callconv]`, a `mut` parameter, an
  ephemeral type and a type with `Drop` are printed; every import of a
  module is kept in its section. A generic type, and a function whose
  returned view names no one origin, are left to the bundle with a note
  (`omitted` in the manifest): an importer that names one is told the name
  is unknown.
- **Carried state.** A stored bundle carries private copies of the
  functions of the std modules it reaches and never of their globals. A
  tree bundle carries the globals too: its copy of `std.tls` reads its own
  trace memo. The importer's copy of that module, functions and state, is
  separate.
- **Other bundles.** A reference to a module an embedded bundle provides
  (std's STC shapes) stays undefined in the object; the importer's link
  selects that bundle on demand, as it does for a program.

What it does not carry: a write of *another* bundle's exported global
reached through that bundle's functions (the compiler's regex use writes one
pcre2 default-context global). A test can observe that only by importing the
engine raw and holding a view of that global across a call into the tree.

Two modules of a tree may declare one type name (`Span` and
`compiler.foundation.Span`) or one function name (`span_zero`): each
section prints its own, a module's link names carry no `$m$` identity (the
module prefix is the identity), and an interface read whole displaces the
second function to its module, as the on-demand merge does.

The interface is checked like every bundle's: `with check <x>.wi
--bundle-corpus tree:… --bundle-fingerprint` must reproduce the source
pass's fingerprint, or the target fails. That check is what found the `mut`
parameters the interface first printed without their mode.
