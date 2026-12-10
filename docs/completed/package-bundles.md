# Package bundles: a program that imports a package does not recheck it (#3401)

**Status:** ruled design, implemented (Steps 1–6 complete).

**Controlling decisions (all settled; do not reopen without new evidence):**
- **2026-11-20 rulings** (Eric, `#3497`, `#3401` comments): this design — the
  interface crosses, never the body; inferred facts are printed into the
  interface; a generic's private callees are compiled into the bundle; std is
  bundled after user packages; D178 unchanged; inferred-change notes on build.
- **D227** ([`docs/meetings/2026-11-21-D227-a-compile-time-call-across-a-package-boundary-reaches-a-comptime-fn.md`](../meetings/2026-11-21-D227-a-compile-time-call-across-a-package-boundary-reaches-a-comptime-fn.md),
  Eric 2026-11-21, spec v7.78, `#3522`, `#3529`): a compile-time call across a
  package boundary reaches only a `comptime fn`; a bundle carries the bodies of
  its `pub comptime fn`s and every function of its package they reach.
- **D235** ([`docs/meetings/2026-11-25-D235-rulings-on-the-briefs-of-2026-11-25.md`](../meetings/2026-11-25-D235-rulings-on-the-briefs-of-2026-11-25.md),
  Eric 2026-11-25, `#3401` section): a build file's dependencies are read from
  source, under the two invariants below (source is always distributed with a
  package; source read by build files is hash-checked against the bundle).
- **2026-12-04 confirmation** (Eric, `#3401` comment): all of the above rulings
  stand.

**Implementation progress:**
- `#3501`: inferred return types, inferred view origins (`from`), inferred
  callable escape (`@[effect]`), inferred `once`; `package-interface-check`
  lane.
- `#3503`: free generic functions carried as source; importer instantiates and
  links private callees from the bundle object.
- `#3505`: `with run --link-bundle` reads the linked bundle's interface and
  links its object.
- `#3506`: generic types, their `impl` blocks, and generic methods carried as
  source.
- `#3512`: bundled modules resolve from their `.wi` section without source on
  disk; `package-interface-check` removes the fixture source before checking.
- `#3522`, `#3529`: D227 (`pub comptime fn` and transitively reached package
  functions/methods carried as source in `.wi`).
- Step 1 completion (`#3770`): `pub`-only package bundle interfaces (keeping
  private callees of generics and `comptime fn`s, while preserving full private
  output for internal tree bundles), inferred suspension (`@[suspends]`),
  inferred global view origins (`from`), callable-invoked-twice diagnostic
  parity, silence of D39 effect-disagreement noise for package bundles, and
  end-to-end `build`/`run` verification against hidden-source bundles.
- Steps 2 & 3 completion (`#3774`): automatic workspace-member package bundle
  discovery, per-user content-addressed cache (`$WITH_PACKAGE_BUNDLE_DIR`, else
  `<user-cache>/with/package-bundles`), relocatable `<pkg:<name>>` canonical
  paths and keys with no timestamps or checkout paths (D49/D50/D132), early
  cutoff on unchanged `.wi` interface digests, manifest-backed private-symbol
  diagnostic parity, D235 build-file source hash verification, internal linkage
  for carried async functions across multiple bundles, and topological
  dependency-order multi-bundle initializers (`dep-init`).
- Step 4 completion (`#3777`): manifest-only `inferred-fact` snapshots for
  `pub` package declarations, comparing inferred return types, view origins,
  parameter effects (callable escape, callable invoke-many, view escape,
  raw-pointer validity), and suspension against the previous local build for the
  same `(package, target)` when the written signature is unchanged, printing
  once per package as a compiler note to stderr (never an error; silent on first
  build, cache hits, unchanged inferred facts, and author-typed signature
  changes).
- Step 5 completion (`#3778`): fetched With dependencies declared under
  `[deps]` in `with.toml` and installed at `.with/deps/<name>/<version>/`
  (including transitive fetched dependencies in the enclosing `.with/deps/`
  directory) resolve across `Resolve`, `FrontendCore`, `ProjectConfig`, and
  `PackageBundles` and share the same content-addressed per-user bundle cache
  across independent projects with zero rebuilds on matching pinned versions,
  dependency-order initialization, §7 inferred-change notes across version
  upgrades, and D235 `build.with` source hash verification for both direct and
  transitive fetched dependencies (while fetched C packages under
  `.with/deps/c/` continue through the C/contract path and uninstalled `[deps]`
  With packages still report registry-unavailable).
- Step 6 completion (this work): cohesive non-prelude standard-library units
  (`stdpkg:<unit>`: `std.crypto`, `std.mssql`, `std.cfg`, `std.encoding.*`,
  `std.http`, `std.http.parse`, `std.tls`, `std.json`, `std.time`,
  `std.decimal`, `std.zip`, `std.complex`, `std.html`, `std.guid`, `std.zlib`,
  `std.png`, `std.alloc`, `std.compiler`, `std.random`, `std.process`,
  `std.os`, `std.sys`, `std.fs`, `std.net`, `std.io`, `std.signal`) bundle
  automatically through the same per-user content-addressed cache under
  `<cache>/std/<unit>/<key>/` (keyed by compiler generation/ABI, embedded
  bundle set, target, overflow mode, std sources, and transitive bundle `.wi`
  digests), preserve `#682` prelude snapshots across bundled compiles,
  compose cleanly with workspace and fetched package bundles in topological
  dependency-initializer order, preserve cross-target (`wasm32`) isolation and
  `--emit-c` source compilation, and verify `source-sha` under D235 tool mode.

**The rule (Eric).** An importer reads the interface, never the body; the
interface records what was inferred.

## The problem

A program that imports a large package for one function has every body of
that package checked, lowered and generated on each build. The compiler's own
tests had this cost (a 31-line test that says `use Sema` spent 34 s in Sema);
a tree bundle removed it (`internals-tests` 260 s to 16 s, #3393). A user's
program with a large dependency still pays it.

## What exists

- **A stored bundle** (`.wo`, wo_bundles.md): object, interface (`.wi`),
  manifest. Level 0: no initializer, private copies of the std functions it
  reaches and never of their globals, `pub` declarations only. Used for the
  migrated corpora and the runtime.
- **A tree bundle** (#3351): the same three files for one checkout's own
  directories, read only by the compiler that wrote it in the same build. It
  may carry an initializer, the package's private view, and carried globals.

A package bundle is the stored form plus what a user's package needs and
Level 0 forbids: an initializer and globals. No third format.

## Rulings this design is built on

| Question | Ruling (Eric) |
|---|---|
| What crosses the boundary (2026-11-20) | The interface, never the body. The interface records what was inferred. |
| A generic's private callees (2026-11-20) | Compiled into the bundle and linked by the instance. |
| The standard library (2026-11-20) | After user packages. |
| A `pub` function with an inferred return type (2026-11-20) | The inferred type is printed into the interface; a changed interface is detected and importers are rechecked. |
| Other inferred facts — origins, effects, suspension (2026-11-20) | The same: printed into the interface. |
| D178 — written field paths (2026-11-20) | Unchanged: within a package a `mut` call mutates the paths the callee writes; across packages it mutates the whole place. |
| An interface change nobody typed (2026-11-20) | Reported to the author when the package is built (below). |
| Compile-time calls across a package boundary (D227, 2026-11-21) | Reach only a `comptime fn`; a bundle carries the bodies of its `pub comptime fn`s and every function of its package they reach. |
| Build files and capability-mode dependencies (D235, 2026-11-25) | Read from source; package distribution always includes source, and build-file source is hash-checked against the bundle. |

## The design

### 1. The unit is a package

A package is what D100 calls one: the directory of a `with.toml`, or a
dependency `with get` fetched. A workspace member is a package. The program
being built is never bundled; its dependencies are.

### 2. One bundle per (package inputs, compiler generation, target)

- **Where:** beside the other per-user caches, never in the project tree and
  never committed. A user does not name it, see it or clean it.
- **Key:** the digest of the package's source files and its `with.toml`, the
  compiler's generation (D132), the target, and the *interface* digests of
  the packages it imports. No timestamp and no path (D49, D50).
- **Built by:** the build, on first use. A missing or stale bundle is rebuilt.
- **A fetched dependency** is immutable once pinned, so its bundle is built
  once per compiler generation and target.

### 3. The interface records what was inferred

The importer reads the `.wi` and never the sources. For each `pub`
declaration the interface carries its signature as written, and beside it
every fact a caller reads that the compiler inferred from the body:

| Fact | Printed as |
|---|---|
| Return type, when not written | the type |
| Parameters a returned view comes from, when there is no `from` | the origin parameters, and for each whether the view points into its own storage or only into what it views |
| Globals a returned view comes from | the globals |
| Parameter effects | escapes by value, escapes by view, raw-pointer validity |
| A callable parameter invoked more than once | per parameter (§12.4) |
| Suspension | whether the function may suspend |
| Reads and writes of `pub` globals | the declared write contract (§21.1 rule 1) |
| Creation of a task that must not escape | per function |

Written field paths are not printed: across a package a `mut` call mutates
the whole place (D178).

**The measurement behind this (2026-11-20, non-generic `pub` functions):**
`lib/` has 1,933 and `examples/` 97. Of those, 50 rely on an inferred return
type, 46 return a view with no `from` and none has two possible origins, 26
have an inferred escape effect, 15 invoke a callable parameter more than
once, 7 may suspend. Refusing inference would have meant about 95
annotations stating what the compiler knows.

### 4. Generics and `comptime` travel as source

A generic function or type is the importer's to instantiate. The interface
carries its declaration's source text, and the importer checks and
instantiates it as today. A `comptime` function the importer may call
travels the same way.

A generic body's private callees are compiled into the bundle, and the
instance links to them. The bundle is private to one compiler generation,
so those symbols are not a lasting ABI.

The saving is the non-generic bodies. A package that is mostly generic
saves little; that is this design's limit.

**What "a `comptime` function the importer may call" means (Eric,
2026-11-21).** A compile-time call that crosses a package boundary reaches
only a `comptime fn` (§17.1). So the bodies a bundle carries for the
evaluator are exactly those of its `pub comptime fn`s and of every function
of the package they reach. A `comptime fn` whose compile-time answer the
compiler supplies (the runtime's target queries) crosses as a declaration
without a body.

**The build and compiler APIs — ruled (Eric, 2026-11-25, D235).** The D227
rule does not apply in capability-bearing mode (`build.with` or a tool may call
any function of any package — `env`, `print`, capability-registry functions, or
a helper package's functions). A bundle built for ordinary importers carries
none of those non-`comptime` bodies.

**Ruling (D235, option A):** **a build file's dependencies are read from
source**, under two mandatory invariants:

1. **Package distribution always includes source.** A published or fetched
   package always ships with its source files alongside (or to produce) its
   bundle; a bundle is never a source-free distribution format.
2. **Build-file source is hash-checked against the bundle.** When a build file
   evaluates a dependency from source, the compiler verifies that the source's
   content hash matches the bundle's recorded digest so the two can never be
   different versions.

Note the clean separation between the two modes:

- **Ordinary compilation** (`with check`, `with build`, `with run`, `with test`
  of a program) resolves bundled dependency modules directly from their `.wi`
  interface without reading their source files (the source need not even be
  consulted or present for ordinary compilation).
- **Build-file evaluation** (capability-bearing mode) reads the build file's
  dependencies from their distributed source, hash-checked against the bundle.
  This keeps bundles small (they never carry non-`comptime` bodies for
  capability-mode evaluation) while keeping "a program built with bundles and
  one built from source accept and reject the same programs" true for build
  files too.

### 5. Globals and initialization

- A package's globals are storage in its bundle, initialized by the
  bundle's initializer. The program's main wrapper runs the initializers of
  the bundles it links, in dependency order, before its own.
- A program links one copy of each package bundle, so a package's global
  has one instance.
- A `pub` function's writes of `pub` globals are declared and cross; writes
  of private globals do not appear.

### 6. What invalidates what

- An edit that leaves the interface text unchanged rebuilds that package's
  bundle and relinks its importers. They are not rechecked.
- An edit that changes the interface, typed or inferred, rechecks the
  importers that name what changed. This is why an importer's key holds each
  dependency's interface digest and not its source digest.

### 7. Telling the author about an interface change they did not type

Under the rule, editing a body can change a `pub` function's interface: its
inferred return type, its origins, an effect, whether it may suspend. For
the author's own tree that costs a recheck. For a package other people
depend on it is a breaking change nobody saw.

- **What is compared.** The interface the build just produced for the
  package against the interface of the previous build of the same package
  for the same target, kept beside the bundle in the per-user cache. Only
  inferred facts are compared here; a signature the author edited is a
  change they typed.
- **Where it is printed.** In the build's own output, once per package, as a
  note after that package is built:

  ```
  note: package `shapes`: 2 inferred facts in its interface changed
    area(s: &Shape): return type i32 -> i64
    first(xs: &List[Tag]): now may suspend
  ```

- **First build.** With no previous interface there is nothing to compare,
  and nothing is printed.
- **A published package.** The step that publishes a package should compare
  against the last *published* interface instead of the last local build,
  and print the same lines. No such step exists yet; whether a change must
  be acknowledged before publishing belongs to its design, not this one.
- It is a note, never an error: the program is correct, and the author is
  the only one who can say whether the change was meant.

## What it does not do

- It does not change which programs are accepted. A program built with
  bundles and one built from source accept and reject the same programs.
- No new file format, no new user command, nothing in `with.toml`.
- It does not bundle the program under construction.

## Order of work

1. **Done (`#3501`, `#3503`, `#3505`, `#3506`, `#3512`, `#3522`, `#3529`,
   `#3770`):** The interface printer for a user package: `pub` declarations
   with their inferred facts, generics and `comptime fn`s (plus reached
   callees) as source, hidden-source module resolution. Checked by compiling
   and running importers against the `.wi` + `.o` alone (source removed) and
   comparing with from-source checks: the same programs accepted, the same
   diagnostics.
2. **Done (`#3774`):** The package bundle build and its key, for a workspace
   member (automatic discovery, per-user content-addressed cache keyed on
   sources + `with.toml` + compiler generation/ABI + target + dependency `.wi`
   digests, relocatable `<pkg:<name>>` paths, D235 build-file source hash
   check).
3. **Done (`#3774`):** Initializers for more than one bundle, in topological
   dependency order (`dep-init` manifest edges, once per bundle before the
   program's own globals and `main`).
4. **Done (`#3777`):** The inferred-change note (item 7), against the previous
   local build for the same `(package, target)`.
5. **Done (`#3778`):** Fetched dependencies (`with get` / `.with/deps/<name>/<version>/`),
   after D212: pinned fetched With packages build and share the same
   content-addressed per-user bundle cache across projects, report §7 inferred
   interface changes across versions, and pass D235 build-file source hash
   verification (direct and transitive).
6. **Done (this PR):** The standard library (`stdpkg:<unit>` bundles for
   cohesive non-prelude `std.*` modules cached per-user by content key,
   target, embedded-bundle set, and ABI, with `#682` prelude-snapshot
   preservation, workspace/fetched bundle composition, diagnostic parity, and
   D235 `build.with` source-hash verification).
