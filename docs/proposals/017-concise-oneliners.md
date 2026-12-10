# Concise One-Liners: Proposal

## Goal

With this release, `with` has a short, readable answer to the everyday uses
of `grep`, `sed`, `awk`, `cut`, `tr`, `sort`, `uniq`, `wc`, `head`, `tail`,
`xargs` and `jq`. The measure is a table (§11): each common invocation beside
its With one-liner, run against the real tool on the same input. The table
is the acceptance test, and a row that comes out clumsy is a defect in this
design or in the standard library.

## Summary

POSIX tools come in two shapes, and a one-liner has a mode for each.

**One record at a time** (`grep`, `sed`, `cut`, `tr`, the row half of
`awk`): `-n` and `-p`, which supply the loop and the current `line`.

```
with -n '/error/' app.log                      # grep error
with -n 'not /debug/i' app.log                 # grep -vi debug
with -p 's/old/new/g' notes.txt                # sed 's/old/new/g'
with -n 'fields[1]' data.txt                   # awk '{print $2}'
with -n -F, 'fields[0]' data.csv               # cut -d, -f1
with -i -n 'not /^#/' config.txt               # sed -i '/^#/d'
```

**The whole input at once** (`sort`, `uniq`, `wc`, `head`, `tail`, sums and
counts, `jq`): `-e`, with the input available as `lines`, `text` or `json`.

```
with -e 'lines.count()' app.log                # wc -l
with -e 'lines.sorted()' names.txt             # sort
with -e 'lines.take(10)' app.log               # head
with -e 'lines |> counts |> sorted |> reversed'   # sort | uniq -c | sort -rn
with -e 'json["user"]["name"]' me.json         # jq -r .user.name
```

In both modes the value of a one-expression body is its output, so there is
no `print`. Names from the standard library need no `use`. The proposal adds
one piece of syntax (`s/old/new/`, as a whole body only) and no grammar
anywhere else. Every shorthand is a rewrite into ordinary With that
`with --expand` prints. There is no second language, no second type system
and no interpreter.

## What exists today, and what this adds

Already on main, and unchanged by this proposal: `-e`, `-n` and `-p`; `line`
and `nr`; `fnr`, `filename` (`""` for standard input) and `last`; `-e`
fragments before and after a loop; file operands; `-i` with `-p`; `line` not
assignable under `-n`; the regex flags, `g` among them; bare pipeline stages
(`x |> f`).

New here: implicit output and the `if` rule (§1, §2); a bare regex matching
`line` (§3); `s///` (§4); `fields`, `-F` and `flast`, and the whole-input
bindings `lines`, `text` and `json` (§5); the one-liner prelude (§6); `-0`
(§8); `-i` with `-n` and the in-place rules that follow from implicit output
(§9); `--expand`, `--expand-line` and the editor command (§10); and the
language and library changes of §12.

Wherever a later section describes something in the first list, it says
"exists today" and states only what this proposal adds to it.

## Design rules

1. **A one-liner says what to do with the input. With supplies everything
   that can be mechanically inferred from it.**
2. **Nothing is implicit unless exactly one meaning is possible.** Where two
   are, the shorthand is refused and the message shows the long form.
3. **Every shorthand expands to ordinary With**, and that expansion is what
   is checked and compiled. Ownership, types, regex scoping and diagnostics
   are the language's own.
4. **No hand-kept lists in the compiler.** A rule is stated in terms of
   types and resolved operations the checker already has.
5. **Brevity that belongs in the library goes in the library.** `sorted`,
   `count` and `take` are methods any With program can call, not one-liner
   features.

---

## 1. The value of a one-expression body is its output

When a body is a single expression, what happens to its value depends on its
type and the mode. A body of more than one statement keeps today's meaning
exactly: it outputs what it prints.

| The expression is | `-e` | `-n` | `-p` |
|---|---|---|---|
| `bool` | print it | print the record when true | error: `-p` prints every record; filter with `-n` |
| `str` | print it | print it | it replaces `line`, which is printed |
| an integer or float | print it | print it | error: `-p` wants the new line |
| a sequence of the above | each element on its own line | the same | error |
| a tuple of the above | its parts, separated by a tab | the same | error |
| a JSON value | a string raw, anything else as JSON text | the same | error |
| an `Option` of any of these | as its value when there is one; nothing when there is none | the same | as its value when there is one; `line` unchanged when there is none |
| `Unit` | nothing | nothing | print `line` |
| anything else | nothing; the value is dropped | the same | print `line` |

```
with -e '6 * 7'                    # 42
with -n 'nr % 2 == 0'              # even-numbered records
with -n 'line.len()'               # the length of each line
with -p 'line.to_upper()'          # upper-case every line
with -n 'fields'                   # one field per line: tr ' ' '\n'
with -e '1..=10'                   # seq 1 10
```

**Which row applies.** A type can fit more than one row: a `str` can be
iterated, and a JSON value can be indexed like a list. The first of these
that fits decides, in this order, and the definition is recursive:

1. A `str` is printed as its text.
2. A JSON value is printed raw when it is a string and as JSON text
   otherwise.
3. A scalar (an integer, a float, a `bool`) is printed as `print` prints it.
4. A tuple whose parts are each one of 1 to 3 is printed as its parts
   separated by a tab.
5. A sequence whose elements are each one of 1 to 4 is printed one element
   per line. A sequence is anything a `for` can iterate: a list, a range, a
   lazy stream, a map (whose elements are key and value pairs).
6. An `Option` whose value is one of 1 to 5: `Some(v)` is printed as `v`
   is; `None` prints nothing.
7. Anything else has no implicit output. A sequence of sequences is not
   flattened; it lands here.

- **A view prints as what it views.** `&str`, `&i64` and `Option[&str]`
  follow the rule for `str`, `i64` and `Option[str]`. The value is printed
  through the borrow: nothing is cloned and no lifetime is extended.
- **An `Option` is not allowed inside a tuple.** A tuple with a missing part
  would lose a column and shift the rest. Such a tuple lands in 7; the
  program says what absence means, for example with `??`.
- **Filtering is the top level only.** A `bool` that is the whole value of
  an `-n` body selects the record. A `bool` anywhere else is a scalar and
  prints as `true` or `false`.
- **A lazy sequence is printed as it is produced.** `lines |> take(10)`
  reads ten records, prints them and stops reading.
- **The tab is fixed.** Output that another tool will read matters more
  than how it looks on a terminal.

**An action is not a result.** An expression whose outermost operation
changes something is a statement, whatever it returns: an assignment, a call
of a `mut fn`, a call that passes a `mut` argument. Its return value is
dropped and the mode then does what it does for `Unit`. The test is the
resolved operation, never a function's name and never an inferred I/O
effect.

```
with -n 'counts.increment(line)'     # silent
with -n 'seen.insert(line)'          # silent, though insert returns a bool
with -p 'line .= trim()'             # an action; the trimmed line is printed
```

A dropped return value stays legal, as everywhere in With. `print(...)` in a
body works as before, and `continue` skips the implicit output for that
record.

## 2. `if` without `else`

A one-expression body may be an `if` with no `else`. When the condition
holds, §1 applies to the arm. When it does not, `-e` and `-n` print nothing
and `-p` prints `line` unchanged.

```
with -n 'if /error/: nr'
with -n 'if fields.len() > 1: fields[1]'
with -p 'if /^#/: line.to_upper()'
with -e 'var seen = HashSet.new()' -n 'if seen.insert(line): line'     # each line the first time it is seen
```

- The condition is evaluated as written, mutations included. The action
  rule of §1 is about the arm, not the condition.
- The rule applies to whichever arm is selected, at any depth: an arm that
  is itself an `if` is treated the same way, and an `if` with an `else`
  outputs the value of the arm taken. Arms that must agree in type under D43
  still must.
- An arm has implicit output only when it is a single expression. An arm of
  several statements outputs only what it prints, exactly as a body of
  several statements does. Implicit output always comes from one expression,
  reached through zero or more `if`s.

This needs no grammar. Elsewhere an `if` with no `else` is `Unit` (D43), and
that does not change.

## 3. A regex literal matches `line`

In `-n` and `-p`, a regex literal that stands alone as a condition is
matched against `line`:

- as the whole loop body;
- as an operand of `not`, `and` or `or`;
- as the condition of an `if` or a `while`.

```
with -n '/error/'                 # line =~ /error/
with -n 'not /debug/i'
with -n '/GET/ and not /health/'
with -n 'if /(\w+)=(\d+)/: $2'    # captures as in any match
```

Each is rewritten to `=~`. Captures and their scope follow the existing
rules. A regex literal in any other position, and anywhere in `-e`, is the
regex value it is today.

## 4. Substitution

In `-n` and `-p`, when the entire loop body is
`s/pattern/replacement/flags`, it is a substitution on `line`, through the
existing regex replacement API.

```
with -p 's/old/new/'              # first match in each record
with -p 's/old/new/g'             # every match
with -p 's/(\w+) (\d+)/$2 $1/'    # captures
with -n 's/^\s+//'                # prints the result, as any str body does
```

- Recognised only as the whole body. Inside a larger expression `s/a/b/g` is
  what it has always been: a division.
- Which reading a body gets is mechanical. "Checks as ordinary With" means
  the whole body type-checks as an expression, not merely that the names
  `s`, `old`, `new` and `g` are bound. "Checks as a substitution" means the
  pattern compiles and every flag is known.

  | Ordinary With | Substitution | The body is |
  |---|---|---|
  | checks | checks | an error that shows both readings |
  | checks | does not | ordinary With |
  | does not | checks | a substitution |
  | does not | does not | an error, reported for the substitution |

- Parentheses select the arithmetic; `/old/.replace(line, "new")` selects
  the substitution.
- The delimiter is `/`; `\/` writes one in the pattern or the replacement.
- Flags are the regex flags plus `g`.
- The result is a `str` and §1 decides what happens to it. Nothing is
  mutated under `-n`.

This is the one new piece of syntax.

## 5. Implicit bindings

A binding is supplied only when a fragment names it and the name is
otherwise unbound; a program's own binding of that name wins. Nothing asks
for one with a flag.

**The whole input**, for `-e`:

| Binding | Meaning |
|---|---|
| `lines` | the input's records, as a lazy stream of `str` |
| `text: str` | the whole input as one string |
| `json` | the whole input parsed as one JSON document |

```
with -e 'lines.count()'
with -e 'lines.sorted_by(it.fields()[1])'      # sort -k2
with -e 'text.len()'                           # wc -c
with -e 'json["items"].map(it["name"])'        # jq -r '.items[].name'
```

**The current record**, for `-n` and `-p` (`line`, `nr`, `fnr`, `filename`
and `last` exist today; `flast` and `fields` are added):

| Binding | Meaning |
|---|---|
| `line: str` | the current record; assignable under `-p` only (exists today) |
| `nr: i64` | the record's number across all input, from 1 (exists today) |
| `fnr: i64` | the record's number within the current file, from 1 (exists today) |
| `filename: str` | the current file operand; `""` for standard input (exists today) |
| `last: bool` | whether this is the final record of all input (exists today) |
| `flast: bool` | whether this is the final record of the current file |
| `fields: List[str]` | the fields of the record as it was read |

```
with -n 'fields[1]'
with -n -F, 'fields[0]'
with -n 'fnr == 1' *.txt                                   # first line of each file
with -n 'last' *.log                                       # last line of all input
with -n 'flast' *.log                                      # last line of each file
with -i -n 'fnr > 1 and not flast' *.txt                   # drop first and last of each
with -n 'if /error/: f"{filename}:{fnr}:{line}"' *.log     # grep -Hn
with -n 'line.json()["user"]' events.ndjson                # one JSON value per line
```

Rules:

- **The input is read once.** A program names at most one of `lines`,
  `text` and `json`, and a program with a loop names none of them: the loop
  is already reading the input. Each is an error that says why.
- **`lines` is a single-pass stream, and ordinary ownership says so.** It is
  a value with identity, like any stream. An operation that exhausts it or
  wraps it (`count`, `sorted`, `take`, `map`) consumes it, and using it
  again is the ordinary "use of moved value" error at compile time. It is
  never silently empty and the input is never read a second time.

  ```
  with -e '(lines.count(), lines.count())'          # error: lines was moved
  with -e 'let all = lines.collect[List]()' \
       -e '(all.len(), all.map(it.len()).max())'    # collect once, use twice
  ```
- `last` and `flast` stand to each other as `nr` and `fnr` do. A binding
  means the same thing with and without `-i`.
- `fields` is `line.fields()`: runs of blanks separate. `-F` gives a literal
  separator instead; each occurrence separates, so empty fields are kept. It
  is not a regex and not CSV. In `-e`, a record is split where it is needed:
  `it.fields()`, `it.split(",")`.
- `-F` understands `\t`, `\n`, `\r`, `\0` and `\\`. An empty separator or an
  unknown escape is an error.
- Fields are zero-based. An index out of range panics, as any index does.
- The split happens at most once per record, and not at all for a record
  whose body never reaches `fields`. Changing `line` does not change
  `fields`.
- `last` and `flast` need to read one record ahead: `flast` within the
  current file, `last` into the next file when the current one ends. That
  happens only in a program that names them. If the read ahead fails, the
  record in hand is not processed and the failure is reported as any read
  error is (§8); under `-i` the file that record belongs to is not replaced
  (§9).
- `line` cannot be assigned under `-n`. `-n` selects records and `-p`
  transforms them, and a `bool` body that prints "the record" would
  otherwise have two candidates. A body that wants a changed copy binds one:
  `let t = line.trim()`.

## 6. Standard-library names need no `use`

The standard library declares a **one-liner prelude**: a module whose public
exports are the names a one-liner may use without importing them. In a
one-liner fragment a name is resolved in this order:

1. the fragment's own names and its explicit imports;
2. the implicit bindings of §5;
3. the public exports of the one-liner prelude.

The prelude is a library module, not a list in the compiler: the compiler
knows only which module it is. Its exports carry the library's ordinary
compatibility guarantee, so a function added elsewhere in the standard
library can never make an existing one-liner ambiguous, and a name is added
to the prelude deliberately.

```
with -e 'walk(".").filter(it.ends_with(".with"))'          # find . -name '*.with'
with -n 'run("git", ["log", "-1", "--", line])'            # xargs -n1 git log -1 --
```

This applies to one-liner fragments only. A source file still states its
imports, and `--expand` prints the `use` lines it resolved, so the saved
program is ordinary With.

## 7. Before and after the loop

`-e` fragments before and after a loop exist today: those before run once
before the first record, and those after run once after the last. This
proposal adds implicit output on single-expression fragments.

```
with -e 'var by_user = [:]' \
     -n 'by_user.increment(fields[0], fields[1].int())' \
     -e 'by_user' sales.txt            # awk '{a[$1]+=$2} END{for(k in a) print k, a[k]}'
```

- All fragments are one program with ordinary scoping. A declaration before
  the loop is visible in it and after it; a declaration in the loop is local
  to it.
- `-n` and `-p` are exclusive. Several fragments of the same mode are one
  loop body, in order. An `-e` between two loop fragments is an error.
- Implicit output applies to a loop made of a single one-expression
  fragment, and to each `-e` fragment that is a single expression. So the
  final `-e 'by_user'` above prints the map, one pair per line.
- `break` ends the loop; the fragments after it still run.

## 8. Files and records

**File operands** (exists today). Arguments after the last fragment are input
files, read in order as one stream; with none, standard input. `--` keeps its
present meaning and introduces the program's own arguments. This proposal
streams input rather than reading each file whole: a file is never read whole
unless the program asks for `text` or `json`, or calls something that needs
every record, such as `sorted`.

**Records.** A record is a line without its terminator. `\n` and `\r\n` both
end a line. A final line with no terminator is a record like any other.
`-0` makes records NUL-terminated, on input and in implicit output.

**Output.** Implicit output writes each value followed by `\n`, whatever
terminators the input used, or by NUL under `-0`. In-place editing is the
one exception: it keeps each record's own terminator (§9). `print` is the
ordinary `print`.

**Failure and `--lossy`.** Input that is not valid UTF-8, input that is not
valid JSON where `json` was named, and any read or write error stop the program
with a message naming the file and the position, and a non-zero exit status.
Nothing is skipped or repaired silently. In default (strict) mode, invalid UTF-8
on line `N` prints `error: invalid UTF-8 on line N (use --lossy to replace
invalid bytes)` to standard error and exits 1 (a clean CLI error, not a panic).
Passing `--lossy` opts in to replacing each ill-formed byte sequence with
`U+FFFD` (`str.from_utf8_lossy`) so pipelines over mixed-encoding logs or
binary-tainted text can proceed explicitly.

## 9. In-place editing

```
with -i -p 's/old/new/g' file
with -i -n 'not /^#/' config.txt
with -i.bak -p 'line .= trim()' *.txt
```

`-i` with `-p` exists today. This proposal adds `-i` with `-n`, `-i.bak`,
and the rules that follow from implicit output. `-i` makes each file
operand's contents the output the loop produced for it; it works with `-n`
and with `-p`, and requires file operands.

- Output for a file goes to a temporary file in the same directory, which
  replaces the original atomically only after that file has been processed
  and the temporary file closed without error.
- Implicit output keeps each record's own terminator, `\r\n` included, and a
  final record that had none still has none.
- When one input record produces several output records (a sequence body
  such as `fields`), they are separated by `\n`, or NUL under `-0`, and the
  last of them takes the input record's own terminator. A file that ends
  `hello world` with no newline becomes `hello`, newline, `world`, still
  with no newline at the end.
- **Where the output goes.** While a file is being processed the loop runs
  inside an output scope on that file's temporary file (§12): implicit
  output, `print`, and `print` in any function the loop calls all go there.
  Nothing else is redirected: a raw write to the file descriptor, output
  from C code, output from a child process, and standard error go where they
  always do. The process's standard output is never swapped. The expansion
  shows this as an ordinary `with output_to(...)` block.
- Under `-i -n`, a one-expression body whose value has no implicit output
  (the "anything else" row of §1) is a compile error. Outside `-i` that
  value is dropped and nothing is printed; here it would replace every file
  with an empty one. The message names the type and shows the fix. Actions
  and bodies of several statements are unaffected, and so is `-i -p`, where
  that row prints `line`.
- The new file has the original's permission bits.
- A symbolic link or anything that is not a regular file is refused.
- `-i.bak` keeps the original under that suffix. An existing backup is never
  overwritten. Every operand's backup name is checked before the first file
  is touched, so the common case fails with nothing changed. That check is a
  courtesy, not the guarantee: the backup itself is created atomically and
  exclusively, so a file that appears between the check and the creation
  makes the creation fail instead of being overwritten. The original is
  replaced only if the backup was made. If the replacement then fails, the
  original is still in place, the temporary file is removed, and the backup
  is left where it is and named in the message.
- **`break`** ends the whole loop. The current file is replaced with the
  output so far; files not yet reached are left exactly as they are; the
  fragments after the loop run. Keeping ten lines is
  `with -i -n 'nr <= 10' f`.
- An error leaves the current original untouched, including an error met
  while reading ahead for `last` or `flast`. Files already replaced stay
  replaced, and the message says which were.
- Output from the fragments before and after the loop goes to standard
  output, not to a file.

## 10. `--expand`

`with --expand` prints the ordinary With program a one-liner stands for, and
does not run it.

```
with --expand -e 'lines |> counts |> sorted |> reversed' app.log
with --expand -n 'if /error/: nr' app.log > tool.with
```

The second line is how a one-liner grows into a script. What `--expand`
prints is a complete program, with its `use` lines, that can be saved and
run.

The rewrite depends on types (a `bool` body filters, a sequence prints one
element per line), so the front end resolves the fragments far enough to
know them, rewrites, and then checks the resulting program in the ordinary
way. The expansion is the implementation, not a description of it, so:

- an error is reported at the position in what the user typed;
- the one-liner and its expansion agree on output, exit status, effects on
  files and behavior on failure, and a test holds that for every row of §11.

**Expand to Program.** First-party editor integrations provide a command,
with a configurable key binding, that expands a selected With one-liner into
a complete, formatted, editable With program in a new tab. The original text
is left as it is, and expansion never runs the program. "Expand and save as
a file" and "preview the expansion" are the same command with a different
destination.

Every integration does this by calling the compiler and nothing else. What
an editor has is a line of text as someone would type it in a shell, quotes
included, so the compiler takes it in that form:

```
with --expand-line < selection.txt
```

`--expand-line` reads one command line from standard input, splits it into
arguments by POSIX shell quoting rules, and expands it as `--expand` would.
No editor parses shell quoting or knows anything about one-liners; a new
shorthand reaches every editor the day the compiler has it.

This is the path the design is built around: a one-liner is the short form
of a real program, so it grows into a script and then an application with no
rewrite and no change of language.

---

## 11. The table

This table is the acceptance test. Each row is run against the tool it
names, on the same input, and the two must agree wherever the row does not
note a difference. The table lives in the tree as a test file; a row is
added before the work that makes it pass.

A name marked † is library vocabulary this proposal needs (§12). It is used
as spelled in the standard library where it already exists.

**Selecting records**

| POSIX | With |
|---|---|
| `grep error` | `with -n '/error/'` |
| `grep -v debug` | `with -n 'not /debug/'` |
| `grep -i error` | `with -n '/error/i'` |
| `grep -n error` | `with -n 'if /error/: f"{nr}:{line}"'` |
| `grep -c error` | `with -e 'lines |> grep(/error/) |> count'` † |
| `grep -o '[0-9]+'` | `with -n 'line.matches(/[0-9]+/)'` † |
| `grep -H error *.log` | `with -n 'if /error/: f"{filename}:{line}"' *.log` |
| `sed -n '5,10p'` | `with -n 'nr >= 5 and nr <= 10'` |
| `sed 1d` / `tail -n +2` | `with -n 'nr > 1'` |
| `sed '$d'` | `with -n 'not last'` |
| `sed '/^#/d'` | `with -n 'not /^#/'` |
| `awk '$3 > 100'` | `with -n 'fields[2].int() > 100'` † |
| `awk 'NF'` (non-blank lines) | `with -n 'fields.len() > 0'` |
| `awk '!seen[$0]++'` | `with -e 'lines.unique()'` |

**Changing records**

| POSIX | With |
|---|---|
| `sed 's/old/new/g'` | `with -p 's/old/new/g'` |
| `sed -i.bak 's/old/new/g' f` | `with -i.bak -p 's/old/new/g' f` |
| `sed 's/^[ \t]*//'` | `with -p 'line.trim_start()'` |
| `tr a-z A-Z` | `with -p 'line.to_upper()'` |
| `tr -d ,` | `with -p 'line.replace(",", "")'` |
| `tr ' ' '\n'` | `with -n 'line.split(" ")'` |
| one word per line | `with -n 'fields'` (runs of blanks collapse) |
| `rev` | `with -p 'line.reversed()'` † |
| `nl` / `cat -n` | `with -n 'f"{nr}\t{line}"'` |

**Fields**

| POSIX | With |
|---|---|
| `awk '{print $2}'` | `with -n 'fields[1]'` |
| `awk '{print $NF}'` | `with -n 'fields.last()'` |
| `awk '{print $2, $1}'` | `with -n '(fields[1], fields[0])'` (tab between; awk uses a space) |
| `awk '{print NF}'` | `with -n 'fields.len()'` |
| `cut -d, -f1` | `with -n -F, 'fields[0]'` |
| `cut -f2` | `with -n -F'\t' 'fields[1]'` |

**The whole input**

| POSIX | With |
|---|---|
| `wc -l` | `with -e 'lines.count()'` |
| `wc -w` | `with -e 'lines |> map(it.fields().len()) |> sum'` |
| `wc -c` | `with -e 'text.len()'` |
| `head` / `head -n 3` | `with -e 'lines.take(10)'` / `lines.take(3)` |
| `tail` / `tail -n 3` | `with -e 'lines.tail(10)'` / `lines.tail(3)` † |
| `tail -1` | `with -n 'last'` |
| `tac` | `with -e 'lines.reversed()'` |
| `sort` | `with -e 'lines.sorted()'` |
| `sort -r` | `with -e 'lines |> sorted |> reversed'` |
| `sort -n` | `with -e 'lines |> sorted_by(it.float())'` |
| `sort -u` | `with -e 'lines |> sorted |> dedup'` |
| `sort -k2,2` | `with -e 'lines |> sorted_by(it.fields()[1])'` |
| `uniq` | `with -e 'lines.dedup()'` |
| `sort \| uniq -c` | `with -e 'lines |> counts |> sorted'` † (count, tab, value) |
| `sort \| uniq -c \| sort -rn` | `with -e 'lines |> counts |> sorted |> reversed'` |
| `shuf` | `with -e 'lines.shuffled()'` |
| `paste -sd,` | `with -e 'lines.join(",")'` † |
| `seq 1 10` | `with -e '1..=10'` |

**Arithmetic over a column**

| POSIX | With |
|---|---|
| `awk '{s+=$2} END{print s}'` | `with -e 'lines |> map(it.fields()[1].int()) |> sum'` |
| `awk '{s+=$1} END{print s/NR}'` | `with -e 'lines |> map(it.float()) |> mean'` † |
| `sort -n \| tail -1` | `with -e 'lines |> map(it.int()) |> max'` |
| `awk '{print length}' \| sort -n \| tail -1` | `with -e 'lines |> map(it.len()) |> max'` |
| `awk '{a[$1]+=$2} END{for(k in a) print k, a[k]}'` | `with -e 'var a = [:]' -n 'a.increment(fields[0], fields[1].int())' -e 'a'` † |

**JSON**

| `jq` | With |
|---|---|
| `jq -r .user.name` | `with -e 'json["user"]["name"]'` |
| `jq '.items \| length'` | `with -e 'json["items"].len()'` |
| `jq -r '.items[].name'` | `with -e 'json["items"].map(it["name"])'` |
| `jq -r .user` (one object per line) | `with -n 'line.json()["user"]'` † |

**Running commands and walking files**

| POSIX | With |
|---|---|
| `xargs rm` | `with -e 'run("rm", lines)'` † |
| `xargs -n1 echo` | `with -n 'run("echo", [line])'` † |
| `find . -name '*.txt'` | `with -e 'walk(".").filter(it.ends_with(".txt"))'` † |

**Intended differences.** A row promises the same useful result, not every
historical behavior of the tool. With's semantics are not bent to imitate
these, and each is tested as stated here:

| Row | Difference |
|---|---|
| `wc -l` | `wc` counts newline characters; `lines.count()` counts records, so a final line with no terminator is counted. |
| `cut -f2`, `awk '{print $2}'` | A record with too few fields is a panic naming the record, not an empty line. Guard with `fields.len()`. |
| `sort -n` | `sort -n` reads a leading number and ignores the rest; `float()` requires the whole record to be a number and panics otherwise. |
| `sort -k2,2` | The plain `sort -k2` keys on field two to the end of the line; the With row keys on field two alone. |
| `sort`, `uniq`, `counts` | Ordering is by code point, not by the locale. |
| `xargs rm` | `xargs` splits its input on blanks and quotes and may run the command several times; `run("rm", lines)` passes one argument per record in a single invocation (§12). |
| `shuf` | Verified by property (same records, each once), not by matching output. |
| `grep` | `grep` exits 1 when nothing matched. A With one-liner exits 0 unless it failed. |
| `awk '{print $2, $1}'` | A tab between the parts, not a space. |
| `jq` | `jq` yields `null` for a missing key or a wrong kind, where With stops the program. |
| `grep`, `sed`, `awk`, `cut`, `tr`, `sort`, `uniq` (non-UTF-8 input) | POSIX byte-oriented tools pass arbitrary non-UTF-8 bytes through unchanged; With's `str` is strictly UTF-8, so one-liners reject invalid UTF-8 with exit 1 (`error: invalid UTF-8 on line N (use --lossy to replace invalid bytes)`). Pass `--lossy` to replace ill-formed sequences with `U+FFFD`. |

## 12. What this asks of the language and the library

Writing the table against With as it is today turned up places where the
one-liner was clumsy because ordinary With was. Each is fixed where every
program benefits. None is a one-liner feature. Each lands as its own change,
with its own review, and the ones that change what a program may write come
to Eric as briefs.

**Language.** Method-call iteration (D266, landed) and user-written pipeline
stages (D267 / the pipeline-stages companion, landed). The table depends on
neither: its rows are pipelines over library stages, which D142 already
iterates.

**Library.**

| Change | Why |
|---|---|
| **`HashSet.insert` returns `bool`**, true when the element was new | `OrderedSet.insert` and `UnorderedSet.insert` already return `bool` (`BTreeSet.insert` also still returns `Unit` on `main` and should match). The inconsistency is a defect on its own, and the result is what the "first time seen" idiom needs (`if seen.insert(line): line`). Dropping it stays legal. |
| **An owned JSON value** with `[]` by key and by position, `len()`, iteration, and `str.json()` | `json["user"]["name"]` against `.field("user").field("name")`. An owned value is also what lets `line.json()["user"]` be printed without a view into a dropped temporary. A missing key, a position out of range and a value of the wrong kind are defined failures, as an index out of range is; a tolerant form returns an `Option`. `jq`'s coercions are not copied. |
| **A scoped output sink**: `with output_to(file): …` | Everything With prints inside the scope, in called functions too, goes to the sink. The previous sink is restored when the scope ends, on a panic as well. Scopes nest, and one task's scope does not redirect another's. C output and raw descriptor writes are untouched. Useful for tests, reports and capturing a function's output; `-i` is one user of it. |
| **`increment(key, by)`** on a map, `by` defaulting to 1 | A grouped sum. The one-argument call keeps working. |
| **`run(command, args)`** | `args` is a sequence of `str`, one argument each. The command is executed directly, with no shell. It returns `Unit` on success and fails otherwise. A stream argument is collected and the command runs once; past the system's limit that is an error naming the limit, never silent batching. No variadic form. |
| **Sequence stages to add** | `grep(regex)`, `mean`, `tail(n)`, `counts` (`(count, value)` pairs, first-seen order), and `join(sep)` on a stream as well as a list. These exist today and are used as they are: `count`, `sum`, `min`, `max`, `take`, `skip`, `dedup`, `unique`, `sorted`, `sorted_by` (D268), `reversed`, `shuffled`. The lazy ones must not read more input than they need. |
| **`str`** | `int()`, `float()`: parse, panicking on text that is not a number. `matches(regex)`, `reversed()`. |
| **`walk(path)`** | Every path under a directory, lazily. |
| **`str.split` takes a regex** as well as a `str` | `line.split(/\s*,\s*/)`. `Regex.split(text)` exists; the receiver-first spelling is the one every other split has, and the one a reader tries first. |
| **Transliteration** on `str`: each character of one set becomes the matching character of another | `tr a-z A-Z` and `sed 'y/xy/XY/'`. Today it is one `replace` per character. The method's name and whether a set may be a range (`a-z`) come as a brief. |
| **The text before and after a match**, on `Match` | `m.start` and `m.end` exist, so it is `text.slice(0, m.start)` today; two methods say it. |
| **The one-liner prelude module** (§6) | Exports `run`, `walk` and whatever else the table uses without a receiver. |

### Library gaps the cookbook found

The one-liner cookbook (`docs/toolchain/with_oneliners.md`, 125 recipes)
was sorted in July 2026 by why each recipe was long. Two of its causes,
writing the loop and the `print` by hand and parsing by hand, are what
this design removes. The rest were standard-library gaps, and rule 5 sends
them to the library. This table is what remained of that list after each
item was probed by compiling it on v0.16.1 (2026-12-10). About a third of
the original list already existed and is not here: `sum`, `product`,
`count`, `min`, `max`, `unique`, `flat_map`, `step_by`, `trim_start`,
`trim_end`, `sorted`, `reversed` on a list, `join` on a list, base64 and
HTML entities.

| Gap | July group (its recipes) | Where it goes |
|---|---|---|
| On a sequence: `counts` (frequencies), `max_by_key`, `sum_by`, `duplicates`, `last` and `take_last(n)` on a stream, `rev`, `mean`, `join` on a stream | whole-stream queries (19) | `std.iter`. `counts`, `mean`, `tail` and `join` are already in the table above |
| A stage for a range of records: `between(start, end)`, inclusive, for `sed '/a/,/b/'` | whole-stream queries | `std.iter`. It is a named stage, not a flip-flop operator; §13 leaves the address syntax out |
| `ngrams(n)`, `permutations()`, `combinations(k)`, all lazy | collection analysis (10); math and random (12) | `std.iter` |
| `to_set()` on a sequence; `contains_all` on a set | collection analysis | `std.collections` |
| A list prints: `print(xs)` and `f"{xs}"` | numeric formatting (2); ranges (3) | The formatting protocol. Today every element is mapped to a string by hand |
| `gcd`, `lcm`, `is_prime` | math and random | `std.math` |
| `shuffle`, `choose`, `sample(n)`, `random_string(n, alphabet)`, and a secure generator that password recipes must use | math and random | `std.random`. `shuffle` exists somewhere (one definition found); the others were not found under these names |
| On `str`: the characters of a string as a sequence, `words()`, `reversed()`, `swapcase()`, `capitalize()` | text conveniences (11) | `str`. `reversed()` is already in the table above; transliteration is its own row there |
| Dates: the current date and time in one call, an ISO form, calendar arithmetic ("a day ago" is not 86,400 seconds) | date and time (8) | `std.time` has `DateTime` and `DateTimeOffset`. The recipes need short constructors and a format; probe the existing API first |
| Percent-encoding, named by what is being encoded (a path segment, a query component, a form) | codecs (8) | `std.encoding` |
| JSON from a value: a list or a map encoded in one call | codecs | `std.json`, with the owned JSON value above |
| `IpAddr` with checked parsing and conversion to and from a 32-bit number | domain value types (4) | `std.net` |
| A character range: `'a'..='z'` iterates characters | ranges | The language, and §13 leaves a character type out. Until then a named library sequence |
| `serve(port, handler)` and `serve_dir(port, path)` | the web-server recipe | **Done** (`std.http.server`, #3887): loopback by default, bounded requests, no TLS. The recipe went from 290 characters to `serve_dir(8080,".")`. What is left is the prelude export (§6), so the `use` goes too |
| Typed sockets: a `TcpListener` that owns and closes its descriptor and yields connections | the web-server recipe | `std.net`. `tcp_listen` returns a bare `i32` that is a descriptor or a negated error |

Not going into the library: an `Rgb` colour type and the Dice, Jaccard and
cosine formulas. They belong in packages; the library's job is the set and
frequency primitives that make such a package small.

**The cookbook's markers are stale until this design lands.** Each
`POSSIBLE_IMPROVE` was computed by hand against the long form: 91 of the
125 recipes carry a `print` or `write` and 13 a `use`, all of which this
design removes. When it lands, a With tool runs every recipe and computes
the markers; they are not edited by hand before then.

## 13. What is left out, and why

Stated so the release does not promise them:

- **Context lines** (`grep -A`, `-B`, `-C`) and **range addresses**
  (`sed '/start/,/end/'`). Both need state that carries between records; a
  script does them better than a shorthand would.
- **Tools that take two inputs**: `join`, `comm`, `paste` of two files,
  `diff`. A one-liner has one input stream.
- **`-i` with `-e`.** Sorting a file in place means running the program once
  per file, which would give `lines` a different meaning under `-i`.
- **Parallel `xargs -P`.**
- **CSV.** `-F,` is not a CSV parser. A `--csv` mode is the likely
  follow-up.
- **A regex for `-F`.**
- **`-a`.** The body's use of `fields` already says it is wanted.
- **Postfix `if`** (`nr if /error/`). `if /error/: nr` is shorter and is
  already With.
- **Implicit receivers** (`upper()` for `line.upper()`). If it comes back,
  the rule is "a call that resolves to nothing else and names a `str` method
  is called on `line`", never a list.
- **`-0777` and `-l`.** `text` is the whole input, and records already
  arrive without their terminator.
- **`s///` inside expressions**, other delimiters, and mutation of `line`
  by a substitution under `-n`.
- **`!` for negation.** With uses `not` everywhere.
- **A variadic `run`.** `run(command, args)` takes a sequence of `str`; pass
  a list literal for fixed arguments (`run("echo", [line])`).
- **A character type (`char`).** Character literals are integers.
- **A switch to turn implicit output off.** See Compatibility.

## 14. Compatibility

Bodies of more than one statement do not change. These one-expression
bodies do:

- an expression in `-e`, `-n` or `-p` whose value is a `bool`, a `str`, a
  number, an `Option`, or a sequence or tuple of those, and which is not an
  action (§1). Before, that value was computed and dropped;
- a bare regex literal in a loop (§3). Before, it was a regex value that
  was dropped;
- an `if` with no `else` whose arm has such a value (§2). Before, the whole
  `if` was `Unit`.

Assigning to `line` under `-n` is already an error today (§5). A fragment
that declares its own `lines`, `text`, `json`, `fields`, `last`, `flast`,
`fnr` or `filename` is unaffected: its own binding wins.

The case that could matter is a function called for an effect the action
rule does not see, which returns one of those types: for example something
that runs a command and returns its status. Under this proposal that status
is printed.

Before this lands, every one-liner in the specification, the documentation,
the agents' guide and the tests is run under the new rules, and each whose
output changes is listed. If the list is empty, nothing more is needed. If
it is not, the choice is between rewriting those one-liners and adding a
switch that turns implicit output off. A switch is permanent, so it is added
only on that evidence.

## 15. Quoting on each platform

The examples use POSIX single quotes. `cmd.exe` has no single-quote quoting,
and PowerShell expands `$2` inside double quotes. Each row of the table is
tested as it must be typed in `sh`, `cmd.exe` and PowerShell. If a shorthand
cannot be typed in one of them without contortions, that is a finding
against the shorthand, raised before it ships.

## 16. Acceptance tests

- **§11: every row**, against the tool it names, on shared inputs that
  include an empty file, a single record, a final line with no terminator
  and `\r\n` lines. Output is compared, and exit status where the two are
  meant to agree. Each intended difference is written on its row.
- §1 and §2: every cell of the table; a lazy sequence stops reading
  (`take(10)` on unbounded input ends); each kind of action is silent under
  `-e` and `-n` and prints `line` under `-p`; a nested `if`; an `if` with an
  `else`; an arm of several statements has no implicit output; `continue`.
- §3 and §4: every position where a bare regex matches `line` and one where
  it stays a value; a regex in `-e` is a value; each row of the ambiguity
  table; an escaped `/`; `s/a/b/g` inside an expression is a division.
- §5: each binding; a user's own binding of the same name; naming two of
  `lines`, `text`, `json`; naming one in a program with a loop; `-F` and its
  escapes; empty fields; an index out of range; a record that never reaches
  `fields` is not split; `last` and `flast` on empty input, one record,
  several files and an empty file among them, with and without `-i`.
- §6: a prelude name resolved without `use`; a public library name that is
  not in the prelude is not found; the resolution order, with a fragment's
  own name and an implicit binding each winning over the prelude;
  `--expand` prints the `use`.
- §1 precedence: a `str` is not printed character by character; a JSON
  array is printed as JSON, not element by element; a sequence of tuples; a
  sequence of `bool` prints values; a sequence of sequences has no output.
- §5 ownership: `lines` used twice is a compile error; collected once and
  used twice works.
- §9 with a sequence body: several output records from one input record,
  with `\n`, `\r\n` and no terminator on the input record.
- §12: `run` with a sequence makes one invocation with one argument per
  record, and fails cleanly past the system's limit.
- §7: fragments before and after; scope; `break`; two loop modes; an `-e`
  between loop fragments; a one-expression `-e` after a loop prints.
- §8: several files; `--`; `-0`; invalid UTF-8; invalid JSON; a read error
  part-way; mixed terminators give `\n` output outside `-i`.
- §9: `-n` and `-p`; terminators preserved; permissions; a symbolic link; a
  backup that exists; a backup created by another process between the check
  and the creation; a backup that cannot be made; a replacement that fails
  after the backup; `print` in the loop goes to the file; output from a
  child process and from C code does not; `-i -n` of an unprintable value is
  a compile error and `-i -p` of the same body is not; `break`; an error in
  the second of three files; a read-ahead error; no file operands; `-i` with
  `-e` is refused.
- §10: for every row of §11, the one-liner and its saved expansion agree on
  output, exit status and file effects; error positions point into the
  typed text. `--expand-line` on each row as typed gives the same program as
  `--expand` with the same arguments, including rows with nested quotes,
  escaped quotes and `$` in a replacement; it never executes anything.
- Cost: start-up time; bounded memory for every row that does not need the
  whole input; no allocation per record beyond what the equivalent
  written-out With program makes.

## 17. Order of work

1. `--expand` and the rewrite it prints, for today's `-e`, `-n` and `-p`.
   Every later step is then a change to the rewrite.
2. The table (§11) as a test file, every row failing or skipped with its
   reason, and the vocabulary check (§12): what exists, under what name.
3. Implicit output in all three modes, sequences and tuples included, and
   `if` without `else`, with the compatibility run.
4. Regex on `line` and substitution.
5. The bindings: `fields` and `-F`, `fnr`, `filename`, `last`, `flast`;
   then `lines`, `text`, `json`.
6. Standard-library names without `use`.
7. The missing library vocabulary, each as its own library change.
8. Fragments before and after the loop.
9. File operands, record handling and in-place editing.
10. `--expand-line`, then Expand to Program in the first-party editor
    integration.

The work is done when every row of the table passes on every platform. Step
10 does not hold the release: the command-line feature ships when the table
passes, and the editor command follows.
