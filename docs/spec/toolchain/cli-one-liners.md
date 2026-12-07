# 18.5b CLI One-Liners

The `with` CLI supports small programs directly on the command line:

```
with -e 'print("hello")'
cat log.txt | with -n 'if line =~ /error (\d+)/: print($1)'
cat names.txt | with -p 'line = line.upper()'
```

One-liners are not interpreted and do not use a separate execution
model. The CLI constructs a synthetic With entry source file, compiles
it through the normal build/run pipeline, runs the resulting binary,
and returns that binary's exit code. The generated source uses
top-level executable statements; the CLI does not generate an explicit
`fn main` wrapper.

A module file holds declarations. A file whose top level also holds
executable statements is an entry source: those statements are its `main`,
run in order, and it may not also declare `fn main`. An imported module may
not hold executable statements. Every command that takes an entry file
(`run`, `build`, `check`, `test`) applies the same rule (D74).

An invocation uses one of `-e`, `-n` and `-p` as its mode; `-n` and `-p`
are never combined:

| Mode | Meaning |
|------|---------|
| `-e CODE` | Compile and run `CODE` as top-level executable statements |
| `-n CODE` | Loop over stdin lines and run `CODE` for each line |
| `-p CODE` | Like `-n`, then print the current `line` after `CODE` |
| `-i` | With `-p` and input files: write each file back in place of printing |
| `--lossy` | With `-n` or `-p`: replace invalid UTF-8 bytes in input lines with `U+FFFD` instead of exiting with an error |

Multiple flags of the same mode are allowed and concatenate as separate
generated lines:

```
with -e 'var total = 0' -e 'total = total + 1' -e 'print(total)'
```

Beside `-n` or `-p`, `-e` code runs once: before the loop when it comes
before the first `-n` or `-p`, after the loop when it comes after the last
(§18.5b.3). `-e` between two `-n` or `-p` parts is an error.

`-e` code cannot be combined with a source file argument. Operands after
`-n` or `-p` code are input files, read in order in place of stdin, with
`filename` and `fnr` bound; `-i` with `-p` writes each file back
(§18.5b.3).
