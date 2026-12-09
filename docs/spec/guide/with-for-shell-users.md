# With for grep, sed, awk and jq users

> Every example below targets **current `main`** (v0.17+).
> If you are using the older v0.16.0.8 release tarball, see the [Compatibility Note](#compatibility-note-for-v01608) at the end, as some features require the newer compiler.

The principle: **the command you already know has a With equivalent, and it is checked at compile time.**

With one-liners are not interpreted. The CLI builds a small With program, compiles it through the normal pipeline, and runs it. You get real types, real ownership checking, and real regex, not a separate mini-language.

---

## The three modes

| Flag | What it does |
|------|--------------|
| `-e CODE` | Run `CODE` once as top-level statements |
| `-n CODE` | Loop over input lines, run `CODE` for each |
| `-p CODE` | Like `-n`, then print `line` after `CODE` |
| `-i` | With `-p` and input files: write each file back in place instead of printing |
| `--lossy` | With `-n` or `-p`: replace invalid UTF-8 bytes with `U+FFFD` instead of exiting with an error |

`-n` and `-p` are mutually exclusive. `-e` can be combined
with either mode to execute setup or finalization statements.

For example:

```bash
with -e 'var count = 0' -n 'count += 1' -e 'print(count)' file.txt
```

Multiple flags of the **same** mode concatenate as separate lines:

```bash
with -n 'let f = line.split(" ")' -n 'print(f[0])' file.txt
```

---

## Feed input

Line-processing modes accept filenames directly. Examples that consume all input through `stdin.lines()` use explicit stdin redirection below.

```bash
with -n 'print(line)' access.log
```

Piping or redirection also works:

```bash
cat access.log | with -n 'print(line)'
```

---

## Built-in bindings

| Name | Type | Available in | Meaning |
|------|------|--------------|---------|
| `line` | `str` | `-n`, `-p` | Current line, newline stripped. Mutable under `-p` |
| `nr` | `i64` | `-n`, `-p` | Line number, 1-based |
| `filename` | `str` | `-n`, `-p` | Current file name (v0.17+) |
| `fnr` | `i64` | `-n`, `-p` | Line number within current file (v0.17+) |
| `last` | `bool` | `-n`, `-p` | True on the final input line (v0.17+) |
| `args` | `List[str]` | all modes | Arguments after `--` |

```bash
with -e 'for a in args: print(a)' -- x y
```

Every mode implicitly imports `std.io`, `std.str`, `std.regex`, `std.math`, `std.collections`, and `std.algorithms`. `std.json` is **not** implicit: name it with `use std.json`.

---

## grep: find lines

| You know | With |
|----------|------|
| `grep pat file` | `with -n 'if line.contains("pat"): print(line)' file` |
| `grep -i pat file` | `with -n 'if line =~ /pat/i: print(line)' file` |
| `grep -v pat file` | `with -n 'if not line.contains("pat"): print(line)' file` |
| `grep -n pat file` | `with -n 'if line.contains("pat"): print(f"{nr}: {line}")' file` |
| `grep -o '[0-9]+' file` | `with -n 'if line =~ /(\d+)/: print($1)' file` *(first match per line)* |
| `grep -c pat file` | `with -e 'var n = 0' -n 'if line.contains("pat"): n += 1' -e 'print(n)' file` |

`-e` before `-n` initializes `n`, `-n` increments it for each matching line, and `-e` after `-n` prints the total.

---

## sed: transform lines

| You know | With |
|----------|------|
| `sed 's/old/new/g' file` | `with -p 'line = line.replace("old", "new")' file` |
| `sed -i 's/old/new/g' file` | `with -i -p 'line = line.replace("old", "new")' file` |
| `sed -n '2,3p' file` | `with -n 'if nr >= 2 and nr <= 3: print(line)' file` |
| `sed '/pat/d' file` | `with -n 'if not line.contains("pat"): print(line)' file` |
| `sed -E 's/(\w+) (\d+)/\2 \1/'` | `with -p 'line = /(\w+) (\d+)/.replace(line, "$2 $1")' file` |
| `sed '3i text' file` | `with -n 'if nr == 3: print("text")' -n 'print(line)' file` |

### Deleting lines under `-p`

`continue` skips the automatic print, so the line is dropped:

```bash
with -p 'if line.contains("pat"): continue' file
```

### Three replacement forms, three behaviours

This trips people up. On the input `banana`:

| Form | Result | Rule |
|------|--------|------|
| `line.replace("a", "A")` | `bAnAnA` | plain strings, **every** occurrence |
| `/a/.replace(line, "A")` | `bAnana` | regex, **first** match only |
| `/a/g.replace(line, "A")` | `bAnAnA` | regex with `g`, **every** match |

So `str.replace` is already global, while a regex needs the `g` flag to be global. That is the opposite of what sed habits suggest.

---

## awk: fields and aggregation

| You know | With |
|----------|------|
| `awk '{print $2}' file` | `with -n 'print(line.fields()[1])' file` |
| `awk -F' ' '{print $1}' file` | `with -n 'print(line.split(" ")[0])' file` |
| `awk 'NF > 1' file` | `with -n 'if line.fields().len() > 1: print(line)' file` |
| `awk 'NR % 2 == 0' file` | `with -n 'if nr % 2 == 0: print(line)' file` |
| `awk '{s+=$2} END{print s}' file` | `with -e 'var s = 0' -n 's += parse(line.fields()[1])' -e 'print(s)' file` |

Fields are **0-based**, so awk's `$2` is `[1]`.

### `fields()` versus `split(" ")`

`line.fields()` splits on runs of whitespace the way awk does, so a double space does not produce an empty field. `line.split(" ")` splits on single spaces and **does** produce empty fields. Pick the one you mean.

### The awk difference that will bite you

Indexing past the end **panics**. awk hands you an empty string for a missing field; With raises an error. Guard ragged input:

```bash
with -n 'let f = line.fields(); if f.len() > 1: print(f[1])' file
```

### `BEGIN` and `END`

`-e` before `-n`/`-p` acts as `BEGIN`, and `-e` after acts as `END` — streaming line by line without buffering the whole file:

```bash
with -e 'var s = 0' -n 's += parse(line.fields()[1])' -e 'print(s)' file
```

When you want all lines in memory (for sorting or random access), a single `-e` program can loop over `stdin.lines()`:

```bash
with -e 'var s = 0; for l in stdin.lines() { s += parse(l.fields()[1]) }; print(s)' < file
```

`parse` is the free function `parse(s) -> i32`. You can also parse into any numeric type via demand inference (`let x: i32 = "42".parse().unwrap()`), or convert directly with `"42" as i32`.

---

## head, tail, wc

| You know | With |
|----------|------|
| `head -n 2 file` | `with -n 'if nr <= 2: print(line)' file` |
| `tail -n 1 file` | `with -n 'if last: print(line)' file` |
| `wc -l file` | `with -e 'print(stdin.lines().len())' < file` |

`last` is `true` on the final input line, so `tail -n 1` streams without buffering the file. `stdin.lines()` materialises the input as a `List[str]`, which is convenient for `wc -l` or sorting, at the cost of holding the input in memory.

---

## tr, cut, paste

| You know | With |
|----------|------|
| `tr a-z A-Z < file` | `with -p 'line = line.upper()' file` |
| `tr A-Z a-z < file` | `with -p 'line = line.lower()' file` |
| `sed 'y/xy/XY/' file` | `with -p 'line = line.replace("x", "X").replace("y", "Y")' file` |
| `paste -sd, file` | `with -e 'print(stdin.lines().join(","))' < file` |
| `cut -c1-5 file` | `with -p 'line = line.slice(0, if line.len() < 5: line.len() else: 5)' file` |

`line.len()` counts **bytes**, and `line.slice(0, ...)` slices by byte offset (clamping to `line.len()` avoids slicing past the end; slicing inside a multi-byte UTF-8 character panics with `panic: string slice inside a UTF-8 character`).

---

## jq: read JSON

`std.json` is not an implicit import, so name it. `read_all()?` reads all of stdin as UTF-8 (`Result[str, IoError]`):

```bash
with -e 'use std.json; print(JsonDocument.parse(read_all()?).root().field("name").raw())' < file.json
```

Nested fields chain:

```bash
with -e 'use std.json; print(JsonDocument.parse(read_all()?).root().field("user").field("email").raw())' < file.json
```

In v0.17+, `JsonView` has `.at(i)`, `.items()`, `.keys()`, `.pretty()`, `.compact()`, `.len()`, `.as_str()`, `.as_i64()`, `.as_bool()`, `.as_f64()`, and `.is_null()`.

---

## Regex captures

Regex literals are `/pattern/flags`. Match with `=~`, negate with `!~`. A **direct positive match** binds captures for the body that follows:

```bash
with -n 'if line =~ /status=(\d+)/: print($1)' access.log
with -n 'if line =~ /(?<word>\w+)/: print($word)' words.txt
```

`$0` is the whole match, `$1` through `$n` are numbered capture groups, and `$name` refers to a named capture group.

Three rules keep capture scope predictable.

### 1. A negative match never binds captures.

```bash
# error: undefined variable ($1 not bound)
with -n 'if line !~ /error (\d+)/: print($1)' file
```

### 2. A compound condition does not bind captures.

```bash
# error: undefined variable (compound condition)
with -n 'if line.len() > 0 and line =~ /error (\d+)/: print($1)' file
```

Nest the extra test inside instead:

```bash
with -n 'if line =~ /error (\d+)/ { if line.len() > 0: print($1) }' file
```

### 3. There is no `s///` syntax. Use the regex API shown in the sed section.

---

## Semicolons and blocks

Inside a code string `;` becomes a newline. It does **not** infer indentation:

```bash
# the second print is NOT inside the if
with -e 'if true: print("yes"); print("also yes")'
```

Use braces for a multi-statement body:

```bash
with -e 'if true { print("yes"); print("also yes") }'
```

This is why the accumulating loops above wrap their bodies in braces. Without them the accumulator update would fall outside the loop.

---

## Windows quoting

> The With code examples were verified on Linux. Windows examples below
> describe expected shell quoting behaviour but have not been tested
> on Windows.

Shell quoting is where one-liners fail first on Windows, and the rule differs between PowerShell and cmd.

### PowerShell

Use **single quotes** for the outer string. PowerShell does not interpolate inside single quotes, so `$1` reaches With intact:

```powershell
with -n 'if line =~ /(\d+)/: print($1)' file.txt
with -n 'if line.contains("error"): print(line)' file.txt
```

Do not wrap code containing `$1` in double quotes. PowerShell expands it as a variable and With receives an empty string:

```powershell
# wrong: PowerShell eats $1
with -n "if line =~ /(\d+)/: print($1)" file.txt
```

On PowerShell 7.3+ you can make native argument passing use the standard rules for the session:

```powershell
$PSNativeCommandArgumentPassing = 'Standard'
```

### cmd.exe

cmd does not treat single quotes as string delimiters. The following examples are illustrative only: verify native argument parsing with the actual Windows executable before relying on backslash-escaped quotes:

```bat
with -n "if line.contains(\"error\"): print(line)" file.txt
with -n "if line =~ /(\d+)/: print($1)" file.txt
```

`$1` is safe in cmd, which has no `$` interpolation.

---

## Additional v0.17+ features

Current main also provides:

- `List.sort()` for sorting lists.
- `str.reverse()` for reversing strings.
- Typed `.parse()` methods.
- `JsonView` array indexing and iteration through `.at(i)` and `.items()`.
- `JsonView` key access and formatting through `.keys()`, `.pretty()`,
  and `.compact()`.

These features are not available in the v0.16.0.8 release tarball.

---

## Compatibility Note for v0.16.0.8

If you are using the older v0.16.0.8 release tarball, the following features are not yet available:

1. **File operands**: You cannot pass filenames directly. Use `< file` redirection instead.
   ```bash
   # v0.16 workaround
   with -n 'print(line)' < file.txt
   ```
2. **`-e` beside the loop, and `last`:** `-e`, `-n`, and `-p` are mutually exclusive, and `last` is undefined. Use the aggregate-input loop approach shown in the awk section, adapted to the v0.16 CLI restrictions.
3. **Typed parse**: Use the free function `parse(s) -> i32` instead of `"42".parse().unwrap()`.
4. **List.sort / str.reverse**: These are not yet available in v0.16.
5. **`read_all()` return type**: v0.16 returned `str` directly rather than `Result[str, IoError]` (`read_all()?`).

---

## See also

- [CLI one-liners spec](../toolchain/cli-one-liners.md): the normative rules
- [Idiomatic With](with-idiomatic-guide.md): writing With the short way
- [Regular expressions](../stdlib/regular-expressions.md): the full regex surface
