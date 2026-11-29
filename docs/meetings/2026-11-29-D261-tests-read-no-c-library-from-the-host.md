# D261 — The test suite reads no C library from the host (delegated; #1915)

- **Date:** 2026-11-29
- **Status:** Delegated under D237 (mission-settled). Veto by revert.
- **Issue:** #1915

## Context

Run in a container with no toolchain and no development packages (debian:12-slim), the battery was red in 24 tests that `c_import` the host's `sqlite3.h`, `curl/curl.h`, `zlib.h` or `bzlib.h` and link the host's library. Every other host that runs the battery has those packages installed; Windows skipped the same tests. They were written before `with get c.<lib>` shipped registry facades (their header says "Linux CI installs it; the release UAT project gets it from `with get`"), over hand-written contracts in `test/lib/contracts/`.

They cannot simply be pointed at the fetched package: built from source, the package's proofs refuse those contracts (`fn sqlite3_exec` lends param 0, "which contradicts a proof: the function stores param 0").

## Decision

1. A test of a facade-language feature runs over a C header of its own (inline in the `c_import`, or beside the test), never the host's library.
2. A real C library is tested the way a user reaches it: `with get` in a UAT scenario (`uat/sqlite3.uat`, `uat/libcurl.uat`, `uat/zlib.uat`, `uat/bzip2.uat`).
3. The 24 tests, by what happens to each:

| Test | Now |
|---|---|
| `behav_3113_two_callback_pairs_on_one_resource` | rewritten over its own header; also checks each callback reaches its own userdata |
| `behav_3128_variadic_ok_result_and_present_cases` | keeps its own header's cases; the libcurl tail that repeated them is gone |
| `behav_2179_facade_one_error_type` | rewritten over its own header, in the shape of SQLite's connection and statement |
| `behav_libcurl_facade_callback_pair_failure` (D66's required acceptance case) | rewritten as `behav_1652_callback_pair_second_setter_fails`; its library logs how the handle is let go and the test asserts one reset, one free, the reset first, no callback from cleanup, which the libcurl version could not observe |
| `behav_libcurl_facade_callback_pair` | removed: the rewritten 3113 sets and drives two pairs; the real transfer is `uat/libcurl.uat` |
| `behav_3119_libcurl_getinfo_fills`, `behav_3121_libcurl_slist_new` | removed: `behav_3119_variadic_case_fills` and `behav_3121_consumes_same_producer` test the same clauses over their own headers |
| `behav_libcurl_facade_setopt`, `behav_sqlite_facade_end_to_end`, `behav_sqlite_facade_exec_no_callback`, `behav_sqlite_facade_failed_open_errmsg`, `behav_zlib_facade_roundtrip`, `behav_bzip2_facade_roundtrip` | removed: the real library over a facade is the UAT scenario of that library |
| six `err_sqlite_facade_*`, two `err_libcurl_facade_*` | removed: each refusal they expect is expected by a test over inline C (view invalidated by a later call: 6 tests; callback-scope handle: 2; unlisted variadic case: 1; view of foreign state: 3; capturing closure to a C callback: 3; view outliving its origin: 2) |
| `da_sqlite_facade_destroy_once`, `da_libcurl_facade_easy_cleanup_once` | removed: the eight `da_c_facade_*` fixtures check destruction counts over inline C |
| `test/lib/contracts/{sqlite3,libcurl,zlib,bzip2}.with` | removed with their last users |

`behav_sqlite_facade_end_to_end` was the deliverable of the SQLite-facade-first ruling (D51 stage 12, ruling §66). Its successor is the registry facade for `c.sqlite3` and `uat/sqlite3.uat`; the hand-written contract it exercised is the one the package's proofs now refuse.

4. `examples/c-interop` read the host's `sqlite3.h` the same way, and its README said its contract was the project's own "until the `c.sqlite3` package ships one". The package ships one. The example now declares `c.sqlite3` in `with.toml` and uses the package's facade; its 305-line hand-written contract is gone. The program's code is unchanged apart from the import line (no `link:` clause) and one printed heading ("a fetched library"), and its 13 tests pass unchanged on macOS and on Windows, where the example could not run before. The examples lane restores the package with a bare `with get` before running it, and skips it with a printed reason where that cannot run. It is a contract program: its own commit, so a veto reverts it alone.

## Mission fit (D237)

- **Law 8.** *Test: does carrying this remove an environmental dependency from an ordinary build, or does it just add a tool?* The battery is an ordinary build of this repository; a `-dev` package on the host is an environmental dependency of it. A header beside the test removes the dependency and adds nothing.
- **Law 9.** *Test: is this route still the unique way to say something, or a habit?* A hand-written contract over the host's library was the only way to test a facade against a real library before `with get` wrote facades. It is now a second route, and one the proofs contradict.
- **Law 7.** *Test: did I make the success condition true by doing the work, or by redefining it?* No refusal and no clause loses its test: the table names where each is tested. Two rewrites test more than the originals did.
- **Law 10.** *Test: what program would fail if this rule were quietly lost?* The battery in a container with no development packages (#1915's Linux proof), which is how this was found.

## What would reopen it

A facade feature whose behaviour only a real library shows. It then gets a UAT scenario, not a host header.