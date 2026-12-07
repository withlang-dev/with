# D276 — `str` UTF-8 Invariant, Literal Escapes, `CStr.to_owned`, §3.8 `str` → `[]u8`, and OS I/O Text/Bytes Split

**Date:** 2026-12-06  
**Status:** Ruled by Eric (extends D112, D204, D274, D275)  
**Laws:** 1, 2, 3, 4, 5, 6, 7, 9, 11 (`docs/mission.md`)

## Decision

Safe With `str` values uphold an unconditional RFC 3629 UTF-8 invariant across every literal, builder, FFI conversion, and OS boundary. Raw byte sequences use `List[u8]`, `[]u8`, or `c"..."` (`CStr`/`CString`) instead of smuggling arbitrary bytes through `str`.

### 1. String Literals and Escapes (§29.7)
- `"\xNN"` in `str` literals (`"..."`, `f"..."`, `"""..."""`) is restricted to ASCII `0x00`–`0x7F`. Any `\x80`–`\xFF` in a `str` literal is a compile-time error with no path exemption, guiding programmers to `\u{H...}` (Unicode scalar), `[0x80u8, ...]` (raw bytes), or `c"..."` (raw C string).
- `\u{H...}` (1–6 hex digits naming a Unicode scalar value `0x0000`–`0xD7FF` or `0xE000`–`0x10FFFF`) is accepted in `str`, `f"..."`, `"""..."""`, and `c"..."` literals, rejecting surrogates and values above `U+10FFFF`.
- `c"..."` literals make no UTF-8 claim (§15.3) and continue to accept `\x00`–`\xFF`.
- **D112 trigger-3 corpus re-promotion:** Because `bearssl` and `tommyds` were migrated before the C migrator emitted `c"..."` for C string literals and contained 8 non-UTF-8 `"..."` literals, `bearssl` and `tommyds` are re-promoted under `WITH_CORPUS_PROMOTE=ruling:D276` (with the other 9 engines untouched) so `"\x80..\xFF"` is enforced globally with zero path exemptions.

### 2. `CStr.to_owned() -> CString` and `str` Coercion (§3.8, §15.3, D204)
- `CStr.to_owned()` returns `CString` (preserving arbitrary C bytes without claiming UTF-8); UTF-8 conversion goes explicitly through `CStr.to_str() -> Result[&str, Utf8Error]` and `CStr.to_str_lossy() -> str`.
- `str` and `&str` coerce implicitly to `[]u8` at call, assignment, and return sites (§3.8), so byte-oriented APIs (`send(fd, "hello")`, `write_bytes(path, "hello")`, `io.write_bytes("ok")`) accept text literals and strings with zero casts.
- D204 stands: `[]u8` / `List[u8]` never coerces or casts to `str` (`bytes as str` remains rejected); bytes become `str` only via `str.from_utf8`, `str.from_utf8_view`, or `str.from_utf8_lossy`.

### 3. `StringBuilder` and `FixedString`
- `StringBuilder` and `FixedString[N]` accept Unicode scalars via `push_char(cp: u32)` (panicking on invalid scalars) and `try_push_char(cp: u32) -> bool` (fallible, returning `false` on invalid scalar or capacity overflow).
- `push_byte` is retired: all call sites migrate to `push_char`, `push_str`, or `List[u8]` + `str.from_utf8`, and the two method definitions are removed once the pinned seed advances.

### 4. OS I/O, Network, and One-Liner Text/Bytes Split
- **`std.fs`:** `IoError` gains `| InvalidUtf8(offset: i64, path: str)` (`"invalid UTF-8 at byte {offset} in {path}"`). `read_file` validates RFC 3629 UTF-8. Raw byte twins `read_bytes`, `write_bytes`, `list_dir_bytes`, and `list_files_bytes` carry `List[u8]` / `[]u8`. `write_file` and `write_bytes` propagate real OS errors on open, write, short-write, and close. Every fallible `std.fs` operation (`write_file`, `remove_file`, `rename_file`, `create_dir`, `remove_dir`, `remove_tree`, `copy_tree`, `symlink`, `chmod`, `mkdir_p`, `list_dir_text`, `list_files_text`) returns `Result[_, IoError]` (`file_exists` remains `bool`).
- **`std.process`:** `args() -> List[str]` and `env(name: &str) -> str` keep their signatures, validate RFC 3629 UTF-8 (Windows preserves unpaired UTF-16 surrogates losslessly in WTF-8 rather than silently repairing to `U+FFFD`), and panic with guidance naming `args_bytes()` / `env_bytes(name)`. `args_bytes() -> List[List[u8]]` and `env_bytes(name: &str) -> Option[List[u8]]` provide lossless raw OS byte access.
- **`std.io` & One-Liner Driver:** No library function prints and exits. `io.read_line()` and `io.read_all()` return `Result[str, IoError]`; `io.read_bytes`, `io.read_all_bytes`, and `io.write_bytes` handle raw bytes. `stdin.lines()` stays `-> List[str]`, validating UTF-8 and panicking with guidance naming `lines_lossy()` and `lines_bytes()`, which are added alongside it. The one-liner CLI (`-n`, `-p`, `-e`) adds `--lossy`; default strict mode prints `error: invalid UTF-8 on line N (use --lossy to replace invalid bytes)` to stderr and exits 1 cleanly without a panic backtrace.
- **`std.net` & `std.http`:** `net.send(fd: i32, data: []u8) -> i64`, `net.recv(fd: i32, max_len: i64) -> List[u8]`, and `HttpResponse.body: List[u8]` with `.text() -> Result[str, Utf8Error]` and `.text_lossy() -> str`.
