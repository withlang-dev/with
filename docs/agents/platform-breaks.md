# What breaks Linux and Windows, and what stops it before the merge

Read this before merging anything that touches `lib/std`, `rt/`, `with get`,
C interop, the SDK, the build, a test's skip, or a scenario's `platforms:`
line.

A red nightly is the last place a platform break should be found. Every
class below was found there first, in November 2026, and every one could
have been stopped earlier. Each has two defenses, and the first is the one
to reach for:

1. **By construction.** A rule for how the code is written, with a check
   that runs on every host, the Mac included. It does not need the other
   platform to exist.
2. **Before the merge.** The change is run on the other platform before it
   lands. This is a net under the first, never a replacement for it.

When a new class is found, it is added here with both defenses in the same
pull request as the fix. A fix that adds no defense leaves the next one to
be found the same way.

## The rule that prevents most of them

**The platform is a parameter, not an ambient fact.** Code that behaves
differently per platform is a pure function that takes the operating system
(or the path style, the line ending, the C `long` width) as an argument, and
its test calls it with every value on every host. `if os() == "Windows":`
inside a function that also runs a subprocess can only be tested on Windows.
The same decision as `fn msys_path(path) -> str`, called by that function,
is tested on the Mac.

The second half of the rule is about inputs: a test of anything that reads
text feeds it LF and CRLF; a test of anything that takes a path feeds it `/`
and `\`, a drive letter, and a name that differs only in case.

## The classes

Status says whether the by-construction check exists today. Most of the
checks listed below were built under #3700 (#3703, #3706, #3712, #3714) and
tiered between PR `:battery` and `:battery-uat-full` / `:release-checks`
under D269 (#3790). Where a row is still partial or by hand, the pre-merge
run on the other hosts is the net and is mandatory.

| # | What broke | Example (2026-11) | By construction | Status |
|---|---|---|---|---|
| 1 | **A lane passed here and timed out on a slower runner.** CI runners have 4 cores; the Mac has 14. | `emit-compiler-c`: 425 s here, over 900 s on every runner. `sema-order-check` on the clean Windows VM. `battery-uat` at 30 minutes. | A lane fails locally when it uses more than a third of its limit. Raising a limit needs the measured time written beside it. | Exists (`build/budget.with`, `build-budget-check` in `:gate`, enforced on `emit-c` and UAT lanes; #3703) |
| 2 | **Line endings.** A checkout on Windows has CRLF. | A PEM test fixture read with `\r` in every line (`std.tls`). | Text readers in `std` strip `\r`; every test that reads a text fixture runs it both ways. | Exists (`rt_core.with` line readers strip `\r`; `with_both_line_endings` in `test/behavior/lib/line_endings.with` and `behav_crlf_line_readers.with`; #3706); new text-fixture tests opt in by hand |
| 3 | **Path spelling.** `\`, drive letters, `.exe`, a relative path used from another directory. | The UAT handed a package build a relative compiler path. `with test test\behavior\x.with` could not open its redirect file. msys wants `/c/x`, not `C:/x`. | Paths cross a process boundary absolute. Path conversions are pure functions tested with both spellings (`conan_to_msys_path`). | Partly: per function, by hand |
| 4 | **Case-insensitive file systems** (Windows and macOS). | OpenSSL's Perl `Configure` was taken for an autotools `configure`. | A file is recognised by what is in it, not only by its name, when two names differ in case. | By hand |
| 5 | **C types that differ.** `long` is 32 bits on Windows; a socket is 64. A system record has members Linux's does not. | `sockaddr_in6` holds `SCOPE_ID` bitfields on Windows and imports opaque. `WSAPOLLDATA` ends in a zero-length array of an 8-aligned record. | `:every-target-check` type-checks `rt` and `std` for every target on every host. A header shape that broke gets a small `.h` fixture with that shape, so the test runs everywhere. | Exists for `rt`/`std` (`:every-target-check`) and UAT programs (`with uat --cross-check` in `:battery-uat-full` / `:release-checks`, D269 #3790; `--c-sysroot` / `--c-target` in #3712; #3714); header-shape fixtures by hand |
| 6 | **A tool the host happened to have.** `sh`, `make`, `perl`, `pkg-config`, `windres`, `git`. | libgit2 used the host's `pkg-config`; a plain Windows has no `sh`; CMake named a `windres` that does not exist. | The compiler carries the tool or fetches the one the recipe names. `:no-host-toolchain` builds in an image with none. A missing tool is refused by name, never worked around. | Partly (`:no-host-toolchain`, D261, also runs `with uat cjson --from-source` in the sandbox; #3714 — the full UAT is not run there) |
| 7 | **A library or header the host happened to have.** | `-latomic` on linux-aarch64; `gdi32`, `synchronization`, `pthread.h`, `dllcrt2.o` on Windows. | The SDK carries it, and the compiler's toolchain pack refuses an SDK without it by name. | Exists per item; the list grows with each find |
| 8 | **The shell's environment reached a build.** | `LDFLAGS=-L/opt/llvm/lib` linked another libc++ into protobuf. Homebrew's `pkg-config` path. | A build we drive starts from a cleared environment. The battery's UAT runs with `CFLAGS`, `LDFLAGS`, `CPPFLAGS`, `PKG_CONFIG_PATH` and `LIBRARY_PATH` set to paths that do not exist. | Exists (cleared in `with get`; `battery-uat` and `battery-uat-full` poison `CFLAGS`, `CPPFLAGS`, `LDFLAGS`, `PKG_CONFIG_PATH`, and `LIBRARY_PATH`; #3706) |
| 9 | **Conan Center has a binary here and not there.** Only the platform without one takes the source path. | linux-aarch64 has no binaries: every source-build defect appeared only there. | The source path is exercised on every platform: the UAT runs each package scenario once with `--from-source`. | Exists (tiered under D269 #3790: PR `:battery` runs `zlib`, `sqlite3`, `cjson` with `--from-source`; `:battery-uat-full` / `:release-checks` runs every scenario with `--from-source`; #3714) |
| 10 | **A warm cache hid the cold path, or the reverse.** | A requirement restored from the build cache had no report; the first line of nothing was indexed. | Cache restore and fresh build produce their result through one function. A scenario that installs a requirement runs twice in the UAT. | Exists (tiered under D269 #3790: PR `:battery` runs `zlib`, `sqlite3`, `cjson` with `--cold-and-warm` and an isolated cache; `:battery-uat-full` / `:release-checks` runs every scenario with `--cold-and-warm`; #3714) |
| 11 | **File semantics.** Windows will not delete a read-only file or an open one. | A cloned repository's objects are read-only; the scenario's directory was left behind and the next run met it. | `std.fs` gives one behaviour on every platform, and its tests set up the hard case (read-only, nested, a link) everywhere. | Exists for `remove_tree`; by hand otherwise |
| 12 | **Object format and linker.** COFF is not ELF. | `-fPIC`; BSD archive padding; `__start_<section>` symbols; a DLL needs `dllcrt2.o`. | No flag is passed that one target ignores. Archive and object code is tested against fixtures in each format on every host. | Partly (`archive_extract_test`) |
| 13 | **Errors reported another way.** | Winsock returns its code from `WSAGetLastError`, not `errno`; `std.net` returned a bare -1. | Each `rt` backend maps to the one error space in the backend, and a behaviour test asserts the code, not `< 0`. | By hand |
| 14 | **A claim nobody ran.** A `platforms:` line, a removed skip, "passes on Linux". | Seven scenarios listed `windows` and had never passed there; 38 stale Windows skips. | A platform named in a scenario or a test needs a recorded pass on that platform, keyed by the inputs (D49). Without one the battery refuses the line. | Partly (UAT `platforms:` enforced by `:uat-platform-passes-check` in `:gate` and `:battery-checks` against the D49 ledger `uat/platform-passes.tsv`, #3714; test skips are not yet ledger-checked) |
| 15 | **A limit that depends on the size of the tree.** | The build evaluator's step limit, reached on one platform first. | Build-file code does no per-byte work in the evaluator: it searches, then walks. | By hand |

## Before the merge

This is the net, and where a row above is still partial or by hand it is the
only defense. Run it for any change this file's first paragraph names.
`with run tools/verify_hosts.with` runs `:gate` and `with uat --strict`
across `linux-x86_64`, `linux-aarch64`, and `windows-x86_64` for a pushed
commit and writes per-host logs and `out/host-verify/<sha>/summary.tsv`
(#3712); post the result on the pull request beside the battery.

| Host | How | What |
|---|---|---|
| macOS arm64 | here | the battery (`with run tools/battery.with`); also `:battery-uat-full` for changes touching `ConanClient`, `RecipeInterp`, `Uat`, `registry/`, or SDK/build tooling (D269; `:release-checks` is for seed cuts and releases only, D131) |
| linux-x86_64 | `ssh eric-5090` | `src/main build :gate`, then `out/release/bin/with uat --strict` |
| linux-aarch64 | the `tools/docker/linux-aarch64` image on the Mac, plus `make` and Perl as the CI runner has, and no `pkg-config` | build, then `with uat --strict` |
| windows-x86_64 | `ssh win10` (the VM on `eric-5090`) | `src\main.exe build :gate`, then `out\release\bin\with.exe uat --strict` |

Rules for reading it:

- **The whole UAT, not the scenario that was failing.** A fix for one
  package has broken another through the build cache.
- **The commit that merges is the commit that ran.** A later commit is
  rerun on the host it could affect.
- **The lanes the nightly runs and the battery does not** are run by hand
  when the change is near them: `emit-c-test` for a change to `CCodegen` or
  to the size of the compiler; `release-uat` for `with get`.
- **A skip is not a pass**, and a scenario that does not list the platform
  did not run there.

## When the nightly is red anyway

It means a class is missing from the table or a defense has a hole. The fix
has three parts: the defect, the row or the check that would have caught it
here, and a line in the pull request saying which.
