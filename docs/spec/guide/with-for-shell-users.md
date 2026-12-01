# With for grep, sed, awk and jq users

> Every example below was executed against **with v0.16.0.8** on Linux x86-64.
> Constructs that need a newer compiler are grouped in
> [Coming in v0.17](#coming-in-v017), not mixed into the tables.

The principle: **the command you already know has a With equivalent, and it is checked at compile time.**

With one-liners are not interpreted. The CLI builds a small With program, compiles it through the normal pipeline, and runs it. You get real types, real ownership checking, and real regex, not a separate mini-language.

---

## The three modes

| Flag | What it does |
|------|--------------|
| `-e CODE` | Run `CODE` once as top-level statements |
| `-n CODE` | Loop over input lines, run `CODE` for each |
| `-p CODE` | Like `-n`, then print `line` after `CODE` |

Exactly one mode per invocation. `-e`, `-n` and `-p` are mutually exclusive.

Multiple flags of the **same** mode concatenate as separate lines:

```bash
with -n 'let f = line.split(" ")' -n 'print(f[0])' < file
```

---

## Feed input on stdin

Redirect a file or pipe into the command. Both work:

```bash
with -n 'print(line)' < access.log
cat access.log | with -n 'print(line)'
```

Prefer `<` over a pipe where you can. It skips a process and avoids encoding differences between shells.

Passing a filename **after** the code is a v0.17 feature. On v0.16 it is an error:

```bash
# error: cannot combine one-liner code with a source file
with -n 'print(line)' access.log
```

---

## Built-in bindings

| Name | Type | Available in | Meaning |
|------|------|--------------|---------|
| `line` | `str` | `-n`, `-p` | Current line, newline stripped. Mutable under `-p` |
| `nr` | `i64` | `-n`, `-p` | Line number, 1-based |
| `args` | `List[str]` | all modes | Arguments after `--` |

```bash
with -e 'for a in args: print(a)' -- x y
```

Every mode implicitly imports `std.io`, `std.str`, `std.regex` and `std.math`. `std.json` is **not** implicit: name it with `use std.json`.

---

## grep: find lines

| You know | With |
|----------|------|
| `grep pat file` | `with -n 'if line.contains("pat"): print(line)' < file` |
| `grep -i pat file` | `with -n 'if line =~ /pat/i: print(line)' < file` |
| `grep -v pat file` | `with -n 'if not line.contains("pat"): print(line)' < file` |
| `grep -n pat file` | `with -n 'if line.contains("pat"): print(f"{nr}: {line}")' < file` |
| `grep -o '[0-9]*' file` | `with -n 'if line =~ /(\d+)/: print($1)' < file` |
| `grep -c pat file` | `with -e 'var n = 0; for l in stdin.lines() { if l.contains("pat") { n += 1 } }; print(n)' < file` |

`grep -c` has no counter flag, so it becomes an `-e` program with an explicit loop. That is the general shape for anything that needs state across the whole input.

---

## sed: transform lines

| You know | With |
|----------|------|
| `sed 's/old/new/g' file` | `with -p 'line = line.replace("old", "new")' < file` |
| `sed -n '2,3p' file` | `with -n 'if nr >= 2 and nr <= 3: print(line)' < file` |
| `sed '/pat/d' file` | `with -n 'if not line.contains("pat"): print(line)' < file` |
| `sed -E 's/(\w+) (\d+)/\2 \1/'` | `with -p 'line = /(\w+) (\d+)/.replace(line, "$2 $1")' < file` |
| `sed '3i text' file` | `with -n 'if nr == 3: print("text")' -n 'print(line)' < file` |

### Deleting lines under `-p`

`continue` skips the automatic print, so the line is dropped:

```bash
with -p 'if line.contains("pat"): continue' < file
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
| `awk '{print $2}' file` | `with -n 'print(line.fields()[1])' < file` |
| `awk -F' ' '{print $1}' file` | `with -n 'print(line.split(" ")[0])' < file` |
| `awk 'NF > 1' file` | `with -n 'if line.fields().len() > 1: print(line)' < file` |
| `awk 'NR % 2 == 0' file` | `with -n 'if nr % 2 == 0: print(line)' < file` |
| `awk '{s+=$2} END{print s}' file` | `with -e 'var s = 0; for l in stdin.lines() { s += parse(l.fields()[1]) }; print(s)' < file` |

Fields are **0-based**, so awk's `$2` is `[1]`.

### `fields()` versus `split(" ")`

`line.fields()` splits on runs of whitespace the way awk does, so a double space does not produce an empty field. `line.split(" ")` splits on single spaces and **does** produce empty fields. Pick the one you mean.

### The awk difference that will bite you

Indexing past the end **panics**. awk hands you an empty string for a missing field; With raises an error. Guard ragged input:

```bash
with -n 'let f = line.fields(); if f.len() > 1: print(f[1])' < file
```

### `BEGIN` and `END`

There is no `BEGIN`/`END` block syntax. An `-e` program with a loop over `stdin.lines()` is the equivalent, and it reads the same way: declare, loop, report.

```bash
with -e 'var s = 0; for l in stdin.lines() { s += parse(l.fields()[1]) }; print(s)' < file
```

`parse` is the free function `parse(s) -> i32`. A typed `x.parse[i32]` is not available yet.

---

## head, tail, wc

| You know | With |
|----------|------|
| `head -n 2 file` | `with -n 'if nr <= 2: print(line)' < file` |
| `tail -n 1 file` | `with -e 'let l = stdin.lines(); print(l[l.len()-1])' < file` |
| `wc -l file` | `with -e 'print(stdin.lines().len())' < file` |

`stdin.lines()` materialises the input as a `List[str]`, so indexing the last element and taking the length are both direct. The trade-off is that a very large file is held in memory.

---

## tr, cut, paste

| You know | With |
|----------|------|
| `tr a-z A-Z < file` | `with -p 'line = line.upper()' < file` |
| `tr A-Z a-z < file` | `with -p 'line = line.lower()' < file` |
| `sed 'y/xy/XY/' file` | `with -p 'line = line.replace("x", "X").replace("y", "Y")' < file` |
| `paste -sd, file` | `with -e 'print(stdin.lines().join(","))' < file` |
| `cut -c1-5 file` | `with -p 'line = line.slice(0, if line.len() < 5: line.len() else: 5)' < file` |

`line.len()` counts **bytes**. The `cut` row clamps the end index because slicing past the end is an error, and an inline `if` expression is allowed as an argument.

---

## jq: read JSON

`std.json` is not an implicit import, so name it. `read_all()` slurps stdin:

```bash
with -e 'use std.json; print(JsonDocument.parse(read_all()).root().field("name").raw())' < data.json
```

Nested fields chain:

```bash
with -e 'use std.json; print(JsonDocument.parse(read_all()).root().field("user").field("email").raw())' < data.json
```

Array indexing, `keys` and pretty-printing are not on `JsonView` yet. See [Known gaps](#known-gaps).

---

## Regex captures

Regex literals are `/pattern/flags`. Match with `=~`, negate with `!~`. A **direct positive match** binds captures for the body that follows:

```bash
with -n 'if line =~ /status=(\d+)/: print($1)' < access.log
with -n 'if line =~ /(?<word>\w+)/: print($word)' < words.txt
```

`$0` is the whole match, `$1`..`$n` are groups, `$name` is a named group.

Three rules keep capture scope predictable.

**1. A negative match never binds captures.**

```bash
# error: undefined variable ($1 not bound)
with -n 'if line !~ /error (\d+)/: print($1)' < file
```

**2. A compound condition does not bind captures.**

```bash
# error: undefined variable (compound condition)
with -n 'if line.len() > 0 and line =~ /error (\d+)/: print($1)' < file
```

Nest the extra test inside instead:

```bash
with -n 'if line =~ /error (\d+)/ { if line.len() > 0: print($1) }' < file
```

**3. There is no `s///` syntax.** Use the regex API shown in the sed section.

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

> The With code in this guide was verified on Linux. The quoting rules below
> follow each shell's documented behaviour and were not executed on Windows.
> Treat them as guidance, and report anything that does not hold.

Shell quoting is where one-liners fail first on Windows, and the rule differs between PowerShell and cmd.

### PowerShell

Use **single quotes** for the outer string. PowerShell does not interpolate inside single quotes, so `$1` reaches With intact:

```powershell
with -n 'if line =~ /(\d+)/: print($1)' < file.txt
with -n 'if line.contains("error"): print(line)' < file.txt
```

Do not wrap code containing `$1` in double quotes. PowerShell expands it as a variable and With receives an empty string:

```powershell
# wrong: PowerShell eats $1
with -n "if line =~ /(\d+)/: print($1)" < file.txt
```

On PowerShell 7.3+ you can make native argument passing use the standard rules for the session:

```powershell
$PSNativeCommandArgumentPassing = 'Standard'
```

### cmd.exe

cmd does not treat single quotes as string delimiters. Use **double quotes** outside and escape inner double quotes with a backslash:

```bat
with -n "if line.contains(\"error\"): print(line)" < file.txt
with -n "if line =~ /(\d+)/: print($1)" < file.txt
```

`$1` is safe in cmd, which has no `$` interpolation.

---

## Coming in v0.17

These are decided and in the tree, but **not in the v0.16 release binary**. Each row shows the error you get today so you can recognise it.

### File operands and in-place editing

Operands after `-n`/`-p` code become input files, with `filename` and `fnr` bound. `-i` writes each file back.

```bash
# today: error: cannot combine one-liner code with a source file
with -n 'print(line)' a.txt b.txt

# today: same error
with -p -i 'line = line.replace("old", "new")' a.txt
```

Until then, redirect one file at a time and write to a temporary file yourself.

### `-e` beside the loop, and `last`

`-e` code will run once before the loop when it comes first, and once after when it comes last. `last` will be true on the final input line.

```bash
# today: error: -e, -n, and -p are mutually exclusive
with -e 'var s = 0' -n 's += parse(line)' -e 'print(s)' < file

# today: error: undefined variable
with -n 'if last: print(line)' < file
```

The `-e`-with-a-loop forms in the awk and head/tail/wc sections are the working equivalents, and they will keep working afterwards.

---

## Known gaps

Tracked issues, not v0.17 decisions. Do not expect these to work:

| Missing | Issue | Workaround |
|---------|-------|------------|
| `List.sort`, `str.reverse` | #960 | Sort in a `with run` script |
| jq array and index surface, `keys`, pretty-print | #961 | Use the token-pointer functions, or a script |
| Typed parse `x.parse[i32]` | #959 | Free function `parse(s) -> i32` |

---

## How this guide was verified

Each table row was run as a real command against `with v0.16.0.8` with fixed input files and compared against an exact expected output. The three replacement behaviours were checked on `banana` specifically, so the first-versus-all distinction is measured rather than assumed.

If you find a row that does not behave as written, that is a bug in this guide. Please report the command, the input, and what you got.

---

## See also

- [CLI one-liners spec](../toolchain/cli-one-liners.md): the normative rules, including the v0.17 forms
- [Idiomatic With](with-idiomatic-guide.md): writing With the short way
- [Regular expressions](../stdlib/regular-expressions.md): the full regex surface
