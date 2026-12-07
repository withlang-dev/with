# 15.2 Conversions

| From | To | How |
|------|----|-----|
| `str` | `&str` | auto-borrow or `.as_view()` |
| `&str` | `str` | `.to_owned()` (allocates) |
| `"literal"` | `str` | direct (default) |
| `"literal"` | `&str` | when type context is `&str`, zero-cost static ref |
| `str` | `CString` | `.to_cstring()` (appends NUL) |
| `CString` | `CStr` | `.as_cstr()` |
| `CStr` | `CString` | `.to_owned()` (allocates raw NUL-terminated copy) |
| `CStr` | `[]u8` | `.as_bytes()` (borrows bytes before NUL) |
| `CStr` | `Result[&str, Utf8Error]` | `.to_str()` (validates UTF-8) |
| `CStr` | `str` | `.to_str_lossy()` (replaces ill-formed UTF-8 with `U+FFFD`) |
| `str` / `&str` | `[]u8` | implicit at `[]u8` demand (§3.8), `s as []u8`, or `.as_bytes()` (infallible zero-copy view) |
| `[]u8` | `Result[str, Utf8Error]` | `str.from_utf8(bytes)` (validates UTF-8, owned; `bytes as str` is a compile error, D204) |
| `[]u8` | `Result[&str, Utf8Error]` | `str.from_utf8_view(bytes)` (validates UTF-8, zero-copy) |
| `[]u8` | `str` | `str.from_utf8_lossy(bytes)` (replaces ill-formed UTF-8 with `U+FFFD`) |
