# D270 — Bootstrap via checked-in raw `bootstrap/with1.wasm` and generated C strictly from `tools/wasm2c.with` (#2363)

**Date:** 2026-12-05
**Status:** Implemented — Option 1 verified natively on all 5 platforms (`darwin-aarch64`, `linux-x86_64`, `linux-aarch64`, `windows-x86_64`, `windows-aarch64`); Condition 6 (`seed.lock` retired) was reversed on 2026-12-10, see its note
**Tracking issue:** `#2363`
**Related:** D131 (validation tiers), D171 (bootstrapped toolchain), D269 (PR `:battery` vs `:release-checks` tiering)

## Decision

Option 1 is approved for self-contained source bootstrap (`#2363`): check in raw,
uncompressed `bootstrap/with1.wasm` alongside generated portable C99
`bootstrap/wasm2c.c` produced strictly from `tools/wasm2c.with`, plus machine-generated
provenance in `bootstrap/PROVENANCE.txt`.

### Narrow reading of *"not a line of non-With code"*

Generated bootstrap C is permitted **only** under `bootstrap/`, is **never**
hand-maintained, and every generated file under `bootstrap/` carries a header
naming its With source (`tools/wasm2c.with`) and the exact command that
regenerates it (`with build :bootstrap-update`). Outside `bootstrap/` and
platform fiber assembly (`runtime/fiber_asm_*.s`, plus existing `--emit-c`
headers in `runtime/`), the repository remains 100% With.

### `seed.lock` stays until all targets are green

`seed.lock` and the existing `src/main` seed workflow remain intact until
Conditions 2–4 below are green on **all** supported targets (macOS ARM64,
Linux x86_64, Linux ARM64, Windows x86_64, and Windows ARM64).

---

## The Seven Conditions and How This Tree Satisfies Them

### Condition 1 — Zero hand-written C (POSIX + Win32 WASI host strictly from `tools/wasm2c.with`)

- `tools/wasm2c.with` emits a complete, portable C99 WASI preview1 host runtime
  and `main()` under `--standalone` (and `--emit-wasi=<path>`) covering **both**
  POSIX (`#if !defined(_WIN32)`) and Win32 (`#if defined(_WIN32)`):
  - **POSIX:** `opendir`/`readdir`, `open`/`read`/`write`/`lseek`/`close`,
    `stat`/`lstat`/`fstat`, `mkdir`/`rmdir`/`unlink`/`rename`/`symlink`/`readlink`,
    `clock_gettime`/`nanosleep`, `/dev/urandom`, `getcwd`/`setenv`, `environ`,
    `isatty`. Feature-test macros (`_DARWIN_C_SOURCE`, `_POSIX_C_SOURCE 200809L`,
    `_DEFAULT_SOURCE`) are emitted before the first `#include` so strict C99
    on glibc Linux compiles cleanly.
  - **Win32:** `GetCurrentDirectoryA`/`_putenv` (exposing `PWD=/X:/...` and
    preopens `/` and `.`), `_open` (`_O_BINARY`)/`_read`/`_write`/`_lseeki64`/
    `_close`, `_stat64`/`_fstat64`, `_mkdir`/`_rmdir`/`_unlink`, `MoveFileExA`,
    `FindFirstFileA`/`FindNextFileA`/`FindClose`, `GetSystemTimeAsFileTime`/
    `QueryPerformanceCounter`/`Sleep`, `_isatty`, `_environ`, and
    `BCryptGenRandom` (dynamically resolved from `bcrypt.dll` with
    `advapi32.dll` `SystemFunction036` fallback — requiring zero extra `-l`
    linker flags on Windows).
- `bootstrap/wasm2c.c` itself is generated **strictly from `tools/wasm2c.with`**
  with zero hand-written C: `tools/wasm2c.with` is compiled to `wasm32`
  (`--target=wasm32 -O1 -g0`) and self-translated with `--standalone
  --header-source=tools/wasm2c.with --regen-cmd="with build :bootstrap-update"`.
  It compiles on any host with a single C99 command (`cc -O1 -std=c99 -Wno-unused-label
  bootstrap/wasm2c.c -lm -o wasm2c`; omit `-lm` on Windows) and self-reproduces
  byte-for-byte.
- The exact command-by-command fresh-host sequence and the complete inventory of
  every file involved that is not generated from With source live in
  `bootstrap/README.md`.

### Condition 2 — Declared fresh-host dependencies

A fresh host reaching a fixpoint-verified With compiler from git checkout via
`bootstrap/` requires:
1. A host C99 compiler and standard OS headers/CRT (`clang`, `gcc`, or MSVC
   `cl`/`clang-cl`, plus `math` library on POSIX).
2. A host assembler able to assemble `runtime/fiber_asm_<arch>.s` (part of the
   C compiler driver on POSIX; bundled/host clang or MASM on Windows).
3. The pinned static LLVM/Clang/lld SDK (`.deps/llvm-<ver>-<host>`, pinned in
   `sdk.lock` and built from source via `tools/build-static-llvm.sh` / `.ps1` or
   fetched from the release asset) to link the full LLVM-capable compiler
   (`with0` → `stage1` → `stage2` == `stage3`).

`seed.lock` is **not** retired until these dependencies and Conditions 3–4 are
verified natively on every supported platform.

### Condition 3 — Wasm-vs-native byte-identity in `:release-checks`

- Target `:bootstrap-parity-check` (implemented in `build/bootstrap.with` and
  wired into `:release-checks`, NOT ordinary PR `:battery` per D131/D269) runs
  the fresh-host wasm route:
  1. Compile `bootstrap/wasm2c.c` → `out/bootstrap-parity/wasm2c`
  2. Translate `bootstrap/with1.wasm` → `out/bootstrap-parity/with1.c` (`--standalone`)
  3. Compile `out/bootstrap-parity/with1.c` → `out/bootstrap-parity/with1`
  4. Compile `out/gen/versioned_main.with` via `with1 build --emit-c` → `with_compiler.c`
  5. Compile and link `with_compiler.c` into `out/bootstrap-parity/with-from-wasm`
  6. Use `with-from-wasm` to compile the compiler with identical reproducible-build
     settings (`WITH_FILE_PREFIX_MAP`, `-O1`, stage2 layer bundles) and compare
     its compiled unit digests (`with-rebuilt.units`) **byte-for-byte** against
     `out/stage/bin/with-stage2.units` produced via the native `src/main` seed.

### Condition 4 — Deterministic regeneration + complete provenance in `:release-checks`

- `bootstrap/PROVENANCE.txt` is generated by `with build :bootstrap-update` and
  records: source commit SHA, generating compiler version and SHA-256 digest,
  build configuration and target, host platform, pinned SDK / LLVM / clang
  version, and exact byte counts and SHA-256 digests of `bootstrap/wasm2c.c` and
  `bootstrap/with1.wasm`.
- Target `:bootstrap-regen-check` (implemented in `build/bootstrap.with` and
  wired into `:release-checks`) regenerates `wasm2c.c` from `tools/wasm2c.with`
  and `with1.wasm` from `:with1-wasm` (stripped of custom sections via
  `tools/wasm2c.with --strip-custom`) and asserts byte-for-byte identity against
  `bootstrap/wasm2c.c` and `bootstrap/with1.wasm`, plus digest agreement with
  `bootstrap/PROVENANCE.txt`.
- **Honest scope:** `:bootstrap-regen-check` proves deterministic consistency
  with the generating compiler, **not** independent verification (a compiler bug
  reproducing itself would still pass regeneration). Independent trust comes
  from `:bootstrap-parity-check` (Condition 3) together with `stage2 == stage3`
  fixpoint convergence.

### Condition 5 — Uncompressed `bootstrap/with1.wasm` + exact size breakdown vs Zig's 3.2 MB

`bootstrap/with1.wasm` is stored **uncompressed** raw WebAssembly (`\0asm\x01\x00\x00\x00`,
zero decompressor needed in bootstrap).

#### Measured section-by-section breakdown (`out/bootstrap/with1.wasm`, commit `d0ad308e8`)

| Build configuration | Total bytes | Custom sections (DWARF + `name`) | `code` section (`id=10`) | `data` section (`id=11`) | Other metadata |
|---|---:|---:|---:|---:|---:|
| Raw `-O1` (previous default) | 19,511,298 (18.61 MiB) | 6,450,888 (33.1%) | 9,527,771 (7,515 fns) | 3,521,987 (2 segs) | 10,652 |
| `-O1 -g0` (before strip) | 13,740,966 (13.10 MiB) | 680,556 (rt DWARF + `name`) | 9,527,771 (7,515 fns) | 3,521,987 (2 segs) | 10,652 |
| **`-O1 -g0` + `--strip-custom` (checked in)** | **13,054,986 (12.45 MiB)** | **0 (0.0%)** | **9,521,971 (7,523 fns)** | **3,522,355 (2 segs)** | **10,660** |
| `-O2 -g0` + `--strip-custom` (measured reference) | 12,471,557 (11.89 MiB) | 0 (0.0%) | 9,073,912 (7,513 fns) | 3,386,995 (2 segs) | 10,650 |

- **Immediate safe shrinkage applied now:** adding `-g0` to `:with1-wasm` and
  stripping custom sections (`id=0`: 6,152,600 B of DWARF `.debug_*` + 298,111 B
  of `name` + 177 B of `producers`/`target_features`) via `tools/wasm2c.with
  --strip-custom` cuts **6,456,312 bytes (-33.1%)** with zero semantic change.
- **Why `bootstrap/with1.wasm` is 12.45 MiB where Zig's `zig1.wasm` is 3.2 MiB:**
  1. **PCRE2 Unicode table init functions in `code` (~1.8+ MiB):** Because the
     default full prelude includes `std.regex` (`std.engines.pcre2`) and `with1`
     has no `.wo` bundle, PCRE2 compiles in-unit with runtime array-initializer
     functions (`__with_init_const__pcre2_ucd_stage2_8` = 1,074,396 B alone,
     `stage1_8` = 222,736 B, `ucd_records_8` = 117,518 B, `utt_names` = 210,626 B,
     plus `compile_error_texts` = 158,155 B).
  2. **Duplicated per-CGU drop glue in `code` (~2.0 MiB):** Multi-CGU emits
     internal copies of large compiler-struct destructors (`__drop_struct_1176`
     appears 7+ times at 53–61 KiB each; `__drop_struct_1280` twice at 65–73 KiB
     each).
  3. **Embedded `lib/std/` + `rt/` `.with` sources in `data` (1.97 MiB):**
     `lib/std/` (non-engines: 1,106,079 B) + `rt/` (955,135 B) = 2,061,214 B
     are embedded directly inside the `data` segment (3,521,987 B total, rest is
     compiler string literals/diagnostics/prelude snapshot), whereas `zig1.wasm`
     reads its stdlib from disk.
  4. **Compiler code at `-O1` (~5.7 MiB across Sema 2.54 MiB, Comptime 1.97 MiB,
     MIR 0.63 MiB, CCodegen 0.49 MiB, Parser/AST 0.34 MiB, Resolve/Zcu 0.25 MiB):**
     Zig compiles `zig1.wasm` with `-OReleaseSmall` (`-Oz`) and no comptime build
     evaluator or full contract/proof engine inside `zig1`.
- **Follow-up shrinkage levers (future work, not required to land D270):**
  building `bootstrap_main.with` without `std.regex`/PCRE2 (~-2 MiB),
  deduplicating drop glue across CGUs (~-2 MiB), reading `lib/std` + `rt` from
  the checkout in `with1` (~-2 MiB), and supporting `-Oz` for wasm size targets
  would bring `with1.wasm` into the ~4–5 MiB range.
- **Expected change frequency:** `bootstrap/with1.wasm` changes **only** on seed
  raises (when `src/` or `build.with` begins relying on a language, runtime, or
  backend capability that the previous `with1.wasm` cannot compile) or before a
  release cut — historically once every 1–3 weeks (matching `seed.lock` bump
  cadence). `bootstrap/wasm2c.c` changes even less often — only when
  `tools/wasm2c.with` changes.

### Condition 6 — `seed.lock` retirement, caching, and seed-raise procedure

> **Reversed, 2026-12-10 (Eric, 2026-12-09).** "The purpose of wasm is
> bootstrapping. We are already bootstrapped, we have a seed." and "I do
> not want every release to be bootstrapped from nothing. I want it to be
> built from the previous seed." `seed.lock` and `tools/bump_seed_pins.with`
> are back: `with build :seed` fetches the pinned published compiler, and
> the battery, CI and a release are driven by it. The wasm route stays as
> `with build :bootstrap-seed`, for a machine with no published compiler.
> The text below records what #3828 did.

- **Implemented:** `seed.lock` and `tools/bump_seed_pins.with` are retired.
  `bootstrap/with1.wasm` + `bootstrap/wasm2c.c` + `bootstrap/PROVENANCE.txt`
  are the single platform-independent seed committed in git. Per-machine builds
  cache the compiled native `with1` and `.wo`-embedded `with0` executables under
  `${WITH_BOOTSTRAP_CACHE_DIR:-~/.local/with-bootstrap}/<with1-sha256>-<wasm2c-sha256[0..16]>-<os>_<arch>/{with1,with0,with0.sha256,sdk.sha256}`
  so repeated worktrees and batteries restore `src/main` in ~1–2s and pay the
  cold bootstrap once per seed raise.
- **Seed-raise procedure:**
  1. Land compiler changes that remain buildable by the current checked-in
     `bootstrap/with1.wasm`.
  2. Run `with build :bootstrap-update` to regenerate `bootstrap/wasm2c.c`,
     `bootstrap/with1.wasm`, and `bootstrap/PROVENANCE.txt`.
  3. Run `with build :release-checks` (which runs `:bootstrap-regen-check`,
     `:bootstrap-parity-check`, and `stage2 == stage3` `:fixpoint`).
  4. Commit the updated `bootstrap/` artifacts and land via PR.
  5. Subsequent PRs may now use the new compiler/language surface in `src/` and
     `build.with`.

### Condition 7 — Honest host verification matrix

Verified natively across all 5 platforms:

| Platform | C99 compiler | WASI host branch | Status |
|---|---|---|---|
| `darwin-aarch64` | Bundled Clang 22 (`-std=c99 -O1`) | POSIX (`#ifndef _WIN32`) | **Tested — PASS** (`40c150caf`; `:bootstrap-regen-check`, `:fixpoint`, and `:bootstrap-parity-check` PASS in `460.2s` — byte-identical object units AND linked compiler executable, SHA-256 `e8f5122a4731b4b736f494b9492ea8e239853d26669e2222e83489604359beeb`) |
| `linux-x86_64` | Bundled Clang 22 (`-std=c99 -O1`) | POSIX (`#ifndef _WIN32`) | **Tested — PASS** (`40c150caf`; `:bootstrap-regen-check` PASS in `4.8s`; `:bootstrap-parity-check` PASS in `538.9s` — byte-identical object units AND linked compiler executable, SHA-256 `644f65aad6b37f3c24c87adaa48c1c3b3e259dea04cb839efe7bfbae055c10ae`) |
| `linux-aarch64` | Bundled Clang 22 (`-std=c99 -O1`) | POSIX (`#ifndef _WIN32`) | **Tested — PASS** (`40c150caf`; `:bootstrap-regen-check` PASS in `4.4s`; `:bootstrap-parity-check` PASS in `544.3s` — byte-identical object units AND linked compiler executable, SHA-256 `9d77ecb2f1a2863649e84aca5ee0bd8b7a0d334cc70e41a10cd109fdaa4a9dda`) |
| `windows-x86_64` | Bundled MinGW Clang 22 (`-std=c99 -O1`) | Win32 (`#ifdef _WIN32`) | **Tested — PASS** (`40c150caf`; `:bootstrap-regen-check` PASS in `7.1s`; `:bootstrap-parity-check` PASS in `558.2s` — byte-identical object units AND linked compiler executable, SHA-256 `4316f35c7663f9c858a1c574df4c074bf8c82051c74457c92520ab493d7e1c09`) |
| `windows-aarch64` | Bundled MinGW Clang 22 (`-std=c99 -O1`) | Win32 (`#ifdef _WIN32`) | **Tested — PASS** (PR #3829 `4fd594eb4` on `windows-11-arm`, run `48167797411`; `:fixpoint` and `:bootstrap-parity-check` PASS in `734.0s` — byte-identical object units AND linked compiler executable, SHA-256 `407e3d00470b13ea29f294dab86a89f8238fa21bba44809048c8b2b5a3cbdc58`) |
