# `with fmt` — Specification

> **Part of v0.17** (Eric, 2026-12-10; `017-plan.md`, the editors track: it
> is the formatter behind format-on-save). **Largely implemented.** Run on
> v0.16.1: spacing around operators and after commas and colons, blank-line
> collapsing, folding a one-expression body onto its header, `--check`
> (exit 1 when a file would change), `-l`, `--max-width`, `--prefer-brace`,
> `-w`, and a second run that changes nothing. Not checked: comment
> alignment (§1.10), trailing commas (§1.9), skipping (§2) and the
> no-argument recursive form with `.withignore`; §6 lists what is left.
> One thing seen: an expression inside an f-string
> interpolation is left as written (`{add(1,2)}`); this document does not
> say whether that is intended.

> **Status (2026-11-26, Law 13 / D238):** Updated to follow **Law 13**
> (*Meaning belongs to the compiler; presentation belongs to the formatter*).
> `with fmt` owns layout and presentation only — configurable, idempotent,
> and strictly semantics-preserving. Semantic and Sema-backed rewrites
> (removing proven-redundant return types, annotations, widening casts, etc.)
> belong in `with fix-ceremony` (#3061), never in `with fmt`. Line width is
> strictly a `with fmt` setting (default 100 columns, configurable via
> `--max-width N` and `[fmt] max_width` in `with.toml`), never enforced by
> the compiler (#2519).

## Overview

`with fmt` is a source-to-source formatter that normalizes the **presentation**
of valid With source (Law 13):

- **Layout and presentation only** — whitespace, indentation, blank lines,
  operator spacing, delimiter style (`--prefer-colon` / `--prefer-brace`),
  and width-governed folding/unfolding of single-expression bodies.
- **Strictly semantics-preserving** — `with fmt` never alters what a program
  means, never requires type checking, and never runs semantic rewrites
  (those live in `with fix-ceremony`).
- **Configurable and idempotent** — running `with fmt` twice produces the
  exact same output as running it once.
- **Never enforced by the compiler** — the compiler accepts every valid
  spelling and any line width without opinion (Law 13).

---

## 1. Layout Rules

### 1.1 Indentation

4 spaces per level. No tabs. Continuation lines are indented one additional level beyond the opening construct.

### 1.2 Trailing whitespace

Stripped from all lines.

### 1.3 Final newline

Every file ends with exactly one newline.

### 1.4 Blank lines

- Maximum two consecutive blank lines anywhere → collapse to two.
- Exactly one blank line between top-level declarations (fn, type, enum, trait, impl, extend, let, const, use).
- No blank line after `:` that opens a block.
- No blank line before the first statement in a block.
- No trailing blank lines before a block-closing dedent.

### 1.5 Line length

Line width is strictly a `with fmt` concern, never enforced by the compiler (Law 13).

- **Default:** 100 columns.
- **Configurable:** via `--max-width N` on the command line or `max_width = N`
  under `[fmt]` in `with.toml` (CLI overrides `with.toml`).
- Used symmetrically for single-expression body folding and unfolding (§1.8).

### 1.6 Spaces around operators

- Binary operators: one space each side (`a + b`, `x = 3`, `a and b`).
- Unary prefix operators: no space (`-x`, `not valid`, `&mut v`).
- Commas: no space before, one space after.
- Colons in type annotations: no space before, one space after (`x: i32`).
- Colons opening blocks: no space before, one space after when inline (`fn f: expr`), newline after when starting indented block.
- `=>` in match arms: one space each side.
- `|>` pipeline: one space each side, or at start of continuation line.

### 1.7 Parentheses

No spaces inside parentheses: `f(x, y)` not `f( x, y )`.
No spaces inside brackets: `a[i]` not `a[ i ]`.

### 1.8 One-liner vs block (symmetric folding)

A comment-free block body holding a single plain (single-line, non-block)
expression is folded onto the header line when the full rendered line
(including leading indentation) is at most the configured width:

```
fn double(x: i32) -> i32: x * 2
```

Symmetrically, an inline single-expression body whose rendered line exceeds
the configured width is unfolded into a multi-line body (preserving any
trailing comment and remaining idempotent). Bodies carrying comments are not
folded.

### 1.9 Trailing commas

Add trailing commas to multi-line struct literals, function arguments, and array literals. Remove trailing commas from single-line forms.

### 1.10 Comment alignment

Comments are not reformatted. Their indentation is adjusted to match the block they belong to.

---

## 2. Skipping

### 2.1 Line skip

A `// fmt:skip` comment on the line immediately before a construct leaves
that construct as written.

```
// fmt:skip
let table = [ 1,  0,  0,
              0,  1,  0 ]
```

### 2.2 Block skip

```
// fmt:off
... left as written ...
// fmt:on
```

---

## 3. Non-goals

`with fmt` does **not**:

- Change what a program means, or need type checking to run (Law 13).
- Remove ceremony the compiler can prove redundant. That is
  `with fix-ceremony` (#3061).
- Rename identifiers, reorder declarations or imports, or add or remove
  `use` lines.
- Warn about anything. It only rewrites layout; warnings belong to
  `with check`.

The April 2026 draft of this document also listed sixteen idiom rewrites
(`bool-wrap`, `redundant-parens`, `implicit-it` and others) to run inside
the formatter, with a named skip for each and a pass over `with migrate`
output. D238 moved all of them out; they are in this file's history.

---

## 4. CLI

```
with fmt [files...]                  # format (stdout)
with fmt -w [files...]               # format in place
with fmt --check [files...]          # exit 1 if any file would change
with fmt -l [files...]               # list files that would change
with fmt --max-width N [files...]    # override configured line width (default 100, or [fmt] max_width in with.toml)
with fmt --prefer-colon [files...]   # convert braced bodies to colon form
with fmt --prefer-brace [files...]   # convert colon bodies to brace form
with fmt --strip-comments [paths...] # remove the comments nothing reads (§4.1)
```

When invoked with no arguments, formats all `.with` files in the current
directory recursively (respecting `.withignore` if present).

### 4.1 `--strip-comments`

> **Status:** implemented (Eric's request of 2026-12-22). The words of this
> section are drafted from the implementation and are his to amend.

`with fmt --strip-comments` removes comments and does nothing else: the
code is left byte for byte as written, and is not formatted. `--prefer-colon`,
`--prefer-brace` and `--max-width` are refused beside it.

A path is a file or a directory. A directory means the With sources in
it, in path order; `--recursive` adds every one beneath it, except that a
directory whose name begins with `.` and a directory named `out` are not
entered. `-w` rewrites each file in place,
`-l` lists the files that would change, and `--check` exits 1 if any would.
With any of the three, the last line on stderr counts the comments and
lines removed, the files changed and the comments that stay. With none of
the three, a file's result is printed and a directory is refused. With no path, stdin is read and the result printed.

The lexer says what a comment is, so a `//` in a string, an f-string, a raw
or multi-line string, a regex or a char literal is not one.

- A line that holds only a comment is removed with its newline.
- A comment after code is removed with the spaces before it.
- Blank lines that a removed comment stood between do not add up: the ones
  before the first removed line stay, or, with none there, the ones after
  the last. None are left at the start or the end of the file.
- Nothing else changes: a file with no comment to remove is the same bytes.

A comment something reads stays:

| Comment | Read by |
|---|---|
| `//!` | `with test` (a test's directives) and the build's test lanes |
| `///` on a line of its own | `with doc` and the language server's hover |
| `// %%` | `with notebook` (a cell boundary) |
| `// fmt:` | `with fmt` (§2: `fmt:skip`, `fmt:off`, `fmt:on`) |
| every comment in a `contract` or `convention` declaration | the compiler: a clause's citation (§31.3, §31.9 of the specification) |
| every comment in a facts file (`facts NAME:` first) | the registry reader: a line without its citation is refused |

The first four are told by how the comment begins and stay wherever they
stand. Every other `//` comment is prose and is removed: no tool reads a
plain comment, so what a tool must read is spelled `//!` (Eric, 2026-12-22). The parser says where a `contract` or `convention` declaration is; a
source that declares one and does not parse is refused and left as written.
A `#!` first line is not a comment and stays.

After removal the tool lexes its result and compares it with the source's
tokens; a difference is reported as a bug and the file is left as written.

---

## 5. One run is enough

Formatting a formatted file changes nothing. A test formats every file of
the behavior corpus twice and compares.

---

## 6. What is left for v0.17

The formatter is the engine behind format-on-save in every editor
integration, so what remains is checking, not building:

1. Verify by running, and fix what fails: comment indentation (§1.10),
   trailing commas (§1.9), both skip forms (§2), and the no-argument
   recursive form with `.withignore` (§4).
2. Decide whether an expression inside an f-string interpolation is
   formatted. Today `{add(1,2)}` is left as written.
3. The corpus-wide idempotence test of §5.
4. Format-on-save and range formatting through `with lsp`.
