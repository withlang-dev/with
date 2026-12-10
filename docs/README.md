# With Language Design

This is where the With language is specified, where changes to it are
proposed, and where the decisions that shaped it are recorded. The
compiler in `src/` implements what is written here; the specification
leads the implementation (see [Design-Process.md](Design-Process.md)).

You can find:

- The language specification, one file per chapter, in the
  [spec folder](spec) ([table of contents](spec/README.md)).
- Beside it, and not part of it: the [guides](guide), which teach the
  language; the [ABI](abi), the compiler's binary convention; the
  [toolchain](toolchain), with the CLI, the build, bundles, the debugging
  tools and the runbooks; and the [standard library](stdlib), the documents
  of modules that exist.
- Live plans and design proposals in the [proposals folder](proposals).
- The decision log — one file per ruling, plus Eric's canonical rulings
  — in the [meetings folder](meetings).
- A summary of the [language version history](Language-Version-History.md).
- The [mission](mission.md).
- Completed phase documents, debug logs and handoffs, kept as history, in
  [completed](completed).

The complete design process is described in
[Design-Process.md](Design-Process.md).

## Layout

```
docs/
  README.md                     this map
  Design-Process.md             how a change to the language happens
  Language-Version-History.md   one entry per specification version
  mission.md                    the mission statement
  spec/                         the specification, one file per chapter
    README.md                   front matter, changelogs, table of contents
  guide/                        the AI primer, idioms, migration, shell users
  abi/                          the binary convention and how the compiler implements it
  toolchain/                    CLI, build, bundles, debugging tools, runbooks
  stdlib/                       documents of standard library modules that exist
  proposals/                    live plans and proposals
  meetings/                     the decision log, one file per decision
  completed/                    finished phases, debug logs, handoffs
```

## Authority

`docs/spec/` is normative. Where a proposal, a plan, a meeting note, a
comment, a test or the compiler disagrees with it, the specification wins,
and the implementation is non-compliant until it conforms. Two rulings in
`meetings/` are canonical in their own right and are never edited:
[d22-Eric-Ruling.md](meetings/d22-Eric-Ruling.md) and
[Ruling-modeled-C-ownership-effects-conventions-and-foreign-lifetimes.md](meetings/Ruling-modeled-C-ownership-effects-conventions-and-foreign-lifetimes.md).

The build reads the specification: `with build :spec-inventory-check`
compares the keywords, attributes and CLI commands the chapter files
document with the ones the compiler implements.

## Maintenance

The tree was given this shape by `tools/docs_restructure.with`, which moves
text and never rewords it; the same tool reassembles the split documents
and proves them byte-identical to their sources (`verify-spec`,
`verify-decisions`).
