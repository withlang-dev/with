# Claims for a migrated engine: implementation plan

Status: plan, not started, and not for v0.17 (Eric, 2026-12-10). It is done
when the migrator is next opened up, together with the special cases in
`future-harden_plan.md`, since both touch the contract and facts modules and both
end in a corpus re-promotion that should happen once. It carries out the part of the claims proposal
that Eric adopted on 2026-10-25 ("declaration-site claims: adopt now"); his
reply and the constraints it fixes are in
`docs/meetings/2026-10-25-claims-brief-and-reply.md`. The plan cannot amend
the specification: step 0 brings the words it needs as a brief, and nothing
after step 1 starts before they are blessed.

## What this is for

D159 made the migrator emit a safe signature wherever a migrated function's
body proves its contract. One refusal is left that a person can lift and a
proof cannot: a function that returns a pointer loaded from a field and
stepped (`self->data + k`). The contracts artifact names it "returns a
pointer the receiver's view cannot carry" or "returns a pointer loaded from
the parameter". The body cannot show the pointer is inside the engine's own
storage, so the function stays `pub unsafe fn`.

Measured on main, 2026-12-10, from each corpus's `contracts.tsv`:

| Corpus | Functions refused for this reason |
|---|---|
| stc | 64 |
| c_algorithms | 31 |
| bearssl | 24 |
| tommyds | 22 |
| mlib | 20 |
| llhttp | 2 |
| zlib | 1 |

The standard library calls 39 of those functions, at 64 places. Each of
those places is inside an `unsafe` today for this reason alone or among
others.

## What this is not for

`lib/std/collections` holds 285 uses of `unsafe`. This plan does not remove
most of them, and an earlier draft of this document was wrong to say it
would. The larger share is a different pattern: a generic facade stores a
pointer to a typed slot inside an engine that only knows words, and casts it
back on every read (50 casts to `StcSlot[T]`, 26 slot helper calls, and the
engine calls that store a slot, which the artifact marks `stored-unknown`).
A claim about a buffer says nothing about that cast. That work needs its
own design and is not planned here.

## The claim

A person states one fact per record, with a citation: the record's pointer
field addresses storage that holds at least as many elements as its count
field says. The migrator proves each accessor's return from that claim plus
the check the body already makes. The migrated `stc_word_stack_at` keeps the
C assertion `idx < size` and aborts when it is false, before the pointer is
formed.

One line per record is preferred to one line per function because a new
accessor in a later version of the library needs no new human line, and
because the proof engine can check that every function writing the two
fields keeps the invariant, where a per-function `nonnull` can only be
believed. If the proof cannot carry "invariant plus check" through
`data + idx`, the per-function form (`returns borrow T from param 0`, with
`nonnull`) is the fallback: the same file, the same citation rule. Step 1
decides which, by building it.

A sketch of the line, not proposed wording:

```
facts stc:
    record stc_word_stack
        buffer field data count field size    // <citation: the source lines that establish it>
```

The constraints from the 2026-10-25 reply apply as they stand: a tool never
writes the line, an uncited claim in the standard library is refused, and
the artifact keeps "proved" and "claimed" apart.

## Steps

**Step 0. The brief.** Two things need Eric's words: the sentence that makes
a migrated corpus function a subject of the contract language (§31.2 lists
it as "proposed; planned"), and the clause that states a record's buffer
invariant. The brief quotes the existing `buffer field p remaining field n`
(D210) and says how the new clause differs.

**Step 1. Prove it on one shape.** On STC's word stack only, with the claim
supplied by hand in a test, extend the migrator's verdict so `at`, `top`,
`front` and `back` are drawn as borrowed returns. This answers the open
question above before any grammar or file format is built. The verdicts are
drawn in `src/CiContracts.with`.

**Step 2. The facts file for a corpus.** `src/CiFacts.with` reads the claim
from a facts file the corpus's build record names (`build/stc.with`), never
from inside the generated modules (D112). The facts are read when
signatures are emitted, after the body proofs are drawn, so a claim never
widens a proof. `src/CiMigrate.with` prints the safe signature.

**Step 3. Provenance and refusals.** The contracts artifact marks a row that
rests on a claim, naming the claim. Fixtures in the migrator's own test
(`bs_check_migrate_contracts`) for: a claimed return; a claim a body
contradicts, refused naming both; an uncited claim, refused; a function
that writes the pointer or count field without keeping the invariant.

**Step 4. STC.** The cited lines for STC's word and slot stacks, deques and
the other shapes the facades use, then one re-promotion of the corpus under
a stated trigger (D112, D206: promotion is the only time a corpus
migrates). The promotion's printed diff shows every row that moved.

**Step 5. The facades.** The 64 call sites take the methods. A word-shaped
read loses its `unsafe`. A slot-shaped read keeps the cast to its typed
slot and loses only the engine call's.

**Step 6. The other corpora**, one promotion each, where the standard
library calls a refused function: c_algorithms, tommyds, mlib, bearssl.

## Done means

- The refused-for-this-reason count in each promoted corpus's
  `contracts.tsv` falls, and every row that fell names its claim.
- Every claim line is cited; the uncited count is zero.
- The count of `unsafe` in `lib/std/collections` is recorded here before
  and after, by shape, so the remainder is known and not assumed.

## Not in this plan

- **An expression form in With code** (`let v = claim p != null`). The
  earlier draft called it tier 2. It is removed: no use for it has been
  measured, its main use (a view's origin) is the kind that cannot be
  checked at run time, and §31.2 already sets a different direction for
  With code as a subject. If a need is measured after step 5, the reply of
  2026-10-25 holds the constraints a design must meet.
- **The typed-slot casts**, described above.
- **The naming of the With Contract Language.** Done; §31 and the decision
  log (D202, D263) carry it.

## Where the contract language goes next

Moved here from §31.2 of the specification on 2026-12-10 (Eric), where
they were listed as planned. The specification now states only the subject
it specifies, C header imports. These four are the subjects the clause
vocabulary was written to reach; the third is this plan. The rows are as
the specification had them.

| Subject | What it is | Status when moved |
|---|---|---|
| Foreign ABI interfaces (`extern` declarations, dynamic libraries, syscalls, cross-language ABIs) | functions or vtables consumed across an ABI boundary (Rust, C++, Zig, OS/kernel, `dlopen`/COM/plugin tables) | direction set; planned |
| Inline assembly and hardware / MMIO boundaries | `asm` blocks, register/memory effects, DMA buffers, and memory-mapped registers with explicit aliasing or lifetime contracts | direction set; planned |
| Migrated corpus functions | With source the migrator emitted from C, combining body proofs with cited human claims in a facts file | proposed; planned |
| With code (functions, allocators, intrusive/lock-free structures, expressions) | any With function (`unsafe fn` or developer-redefined boundary — custom arenas, pools, slab allocators, intrusive links, atomic handoffs) or expression (`claim <fact>`) where the developer states or redefines what the checker knows | direction set (Eric, 2026-11-11 & 2026-11-29); planned |


The chapter's closing list of open items left with them. Its first item,
the `callback` field role, was implemented as D213; the other two are the
third and fourth rows above.

## References

- `docs/meetings/2026-10-25-claims-brief-and-reply.md`
- `docs/completed/migrator-contracts-plan.md`: D159's steps and what it
  does not infer.
- `docs/spec/031_contract-language.md`: the language, provenance (§31.7)
  and citations (§31.9).
