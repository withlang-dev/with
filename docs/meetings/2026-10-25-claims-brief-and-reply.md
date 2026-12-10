# Claims: the brief of 2026-10-25 and Eric's reply

**Date:** 2026-10-25. **Status:** a reply to a brief, not a numbered
decision. Eric asked for the design "as a proposal, not a decision"; nothing
here is normative until its words land in the spec. **Relates to:** D51
(modeled C), D112 (a corpus is never edited by hand), D121 (contracts from
evidence), D159 (the migrator's proved signatures), §31 (the With Contract
Language). **Proposal:** `docs/proposals/future-claims.md`.

This record exists so the reply survives the proposal it was first written
into. The quotations are the excerpts that proposal carried; an ellipsis
marks where it abridged Eric's text. The full reply was not kept elsewhere.

## The brief

D159 made the migrator emit a safe signature wherever a migrated function's
body proves its contract. The proof stops where a C body stops saying: an
accessor that returns a pointer loaded from a field and stepped
(`self->data + k`) cannot be shown non-null or inside the engine's own
storage, so it stays `pub unsafe fn` and the facade over it keeps an
`unsafe` around every element read.

The brief proposed two tiers: a facts file for a migrated engine, and
`claim <fact>` for With code, checked in a debug build where the fact is
decidable, counted by kind, and never written by a tool.

## Eric's reply

> Yes, it belongs, and the argument that convinces me is the one about
> types: `unsafe` can carry responsibility but it can't carry an origin or a
> non-null into the checker, and With's whole model runs on origins. A claim
> is the form that lets a human-known fact enter the type system through the
> front door.

> **Declaration-site claims: adopt now.** … The one requirement I'd add is a
> per-corpus cap on *uncited* claims of zero, the same rule CiFacts already
> enforces for facades: in the standard library a claim without a citation
> is refused, not merely reviewed.

> **Expression-site claims: adopt the form, with three constraints** …
> 1. The debug check is mandatory for every decidable claim, not optional.
> … Origin and range claims that can't be checked at run time are trusted
> outright, and the census should count them in their own bucket, because
> they're the ones nothing will ever catch.
> 2. A claim is a boundary, not a paint. … a claim must be stated once at
> the point the fact enters the program … the checker should refuse a claim
> on a value whose fact is already known, with a fix-it to delete it. … a
> claim only strengthens a value's type and never changes a program's
> meaning, so removing every claim gives the same program with more checker
> errors, never a different behavior.
> 3. The spelling should be a declaration, not a block. `let v = claim p !=
> null` reads as "from here, `p` is non-null," which is what it is.

> **One thing I'd keep off the table:** claims written by tools. … If the
> migrator could emit a claim where its proof failed, "proved" and "claimed"
> would blur within a generation. The migrator proves or stays raw; a human
> writes the facts line.

> Worth saying in the decision record why this isn't Rust's `unsafe` with a
> nicer name: a `claim` states *what*, is checked where it can be, is typed
> so the checker carries it forward, and is counted by kind. `unsafe` does
> none of those.

## What the reply fixes

These hold for any design that follows, whatever its syntax:

1. A tool never writes a claim. The migrator proves or stays raw.
2. In the standard library an uncited claim is refused: the cap is zero.
3. A decidable expression claim is checked in a debug build. One that
   cannot be checked is trusted and counted in its own bucket.
4. A claim is stated once, where the fact enters the program. A claim on a
   value whose fact is already known is refused.
5. A claim strengthens a type and never changes a program's meaning.
6. An expression claim is a declaration, never a block.

## Later, 2026-11-11

When Eric named the With Contract Language (D202) he added a definition the
proposal recorded in these words: a claim is every unproven grant. It is
about what the clause rests on, not which file it is in; a grant a program
states in its own contract is a claim, counted and printed with the
registry's. §31 carries the language, its provenances and the citation rule
(§31.7, §31.9).
