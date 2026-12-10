# Storage Types — Specification

**Status (2026-12-10): proposal, not started, and waiting on a decision
about COBOL migration** (`COBOL-migrate.md`), its motivating workload and
first consumer; nothing in v0.17 needs it. Checked on v0.16.1: `storage
type` is a parse error, and neither the specification nor the decision log
mentions it.

This file once held a second part, caller-place parameters (`inout` and
`byref`). It was removed on 2026-12-10 (Eric): D172 overtook it, making
mutation a declared capability on any parameter, spelled `mut` at the
declaration and at the call, and §3.2 refuses the aliasing `byref` would
have allowed. Where the text below passes a projection to a function that
writes it, it now says `mut`.

Feature proposal: **`storage type`**, an aggregate that owns exactly N
bytes and exposes typed, possibly overlapping *projections* onto regions
of them.

Notation: `bytes[N]` in this document means `[u8; N]`. It is not a new
type; it is used because "bytes" reads better than "array of u8" in a
layout context and may become a prelude alias, but nothing here depends
on it being distinct.

It is a general-purpose language feature. The COBOL modernization
campaign (`docs/proposals/COBOL-migrate.md`) is the motivating workload and the
first serious consumer, but no COBOL concept appears in these rules;
`std.cobol`, `cobol_import`, and `dec[P,S]` are separate proposals
layered on top.

Not spec-normative until accepted and merged into
`docs/spec/004_types.md` (target: a new chapter alongside §4).

---

## Storage types

### A.1 Motivation

An ordinary `type` says: *these fields are values that together form an
object.* A record layout, a wire packet, a database page, a file record,
or a hardware register block says something different: *these bytes
exist, and these names are typed views onto regions of them.*

With today can approximate the second with `@[repr(C)]`,
`@[repr(packed)]`, and `union`, but three things are missing:

1. **Arbitrary overlap at arbitrary offsets.** A union puts every member
   at offset 0. Real layouts overlay a 6-byte region at offset 10 with a
   differently typed 4-byte region at offset 12.
2. **Whole-value copy that is a byte copy.** Struct assignment is
   field-wise. Copying a record with overlapping views must copy the
   bytes once, regardless of how they are projected.
3. **Safe reads of any overlay.** §16.4's union rule (a safe read
   requires the member to be the last one written) is correct for
   unions of arbitrary types. It is the wrong rule for layouts whose
   every projection admits every bit pattern, and weakening it for
   unions would lose the safety it provides.

`storage type` supplies all three without touching `union`.

### A.2 What it looks like to a mainstream developer

```
storage type CustomerRecord[128]:
    customer_id: text[10, ebcdic_037]   at 0
    balance:     packed_dec[9, 2]       at 10
    overlay at 16:
        status_text: text[4, ebcdic_037]
        status_code: bytes[4]
    items: [Item; 10]                   at 32
    // bytes 20..32 and 112..128 are unnamed; they still exist
```

- The type is exactly 128 bytes. `sizeof(CustomerRecord) == 128`,
  alignment 1, array stride 128.
- `record.balance` reads a `packed_dec[9, 2]`; because `packed_dec` is
  `Copy`, that is a plain value you can bind, copy, or pass.
  `record.balance = v` writes it. A projection whose type is *not*
  `Copy` (say a large nested storage record that chose not to
  `impl Copy`) can be borrowed, passed as a `mut` argument, or explicitly
  snapshotted, but `let c = parent.child` is rejected: `BitwiseCopyable`
  lets the compiler move bytes, `Copy` lets *you* duplicate a value, and
  the two stay separate. No decoding
  happens on either side; if the bytes are not a well-formed packed
  decimal, you still get a `packed_dec[9, 2]` value. Interpreting it is
  a separate call (`record.balance.value(profile)`, defined by
  `std.cobol`, not by this feature).
- `status_text` and `status_code` name the same four bytes. Reading
  either is always fine.
- `a = b` between two `CustomerRecord`s copies 128 bytes. Whether `b` is
  still usable afterwards follows ordinary `Copy`/move rules, exactly as
  for any other type; storage types are not implicitly `Copy`.
- Construction is physical: `CustomerRecord.zeroed()` or
  `CustomerRecord.from_bytes(b)`, then write projections. There is no
  `CustomerRecord { balance: ..., status_text: ... }` literal, because
  with overlays it would have no defined meaning.

The mental model: **a storage value is a byte array with names.** Nothing
inside it is a separately owned thing. That is the whole feature.

### A.3 Syntax

```
StorageDecl  := 'storage' 'type' Ident '[' IntLit ']' AlignClause? ':' NEWLINE INDENT StorageBody DEDENT
AlignClause  := 'align' '(' IntLit ')'
StorageBody       := (Projection | Overlay)+
Projection        := Ident ':' PhysType 'at' IntLit
OverlayProjection := Ident ':' PhysType ('at' IntLit)?
Overlay           := 'overlay' 'at' IntLit ':' NEWLINE INDENT OverlayProjection+ DEDENT
```

Inside an `overlay at O:` block, a projection without `at` is placed at
`O`; with `at K` it is placed at `O + K`. Projections in the same
overlay block are declared to overlap. Projections outside any overlay
block that overlap each other are a compile error (A.5 rule 3).

Reserved words added: `storage` (contextual, only before `type`),
`overlay`, `at` (contextual, only inside a storage body). None of these
are reserved elsewhere; existing identifiers named `at` remain valid.

### A.4 Capabilities

Three compiler-derived properties. User code cannot assert them.

| Capability | Meaning |
|---|---|
| `BitwiseCopyable` | The representation may be transported byte-for-byte. |
| `AnyBitPattern` | Every bit pattern of the type's size is a valid *physical* value. |
| `Copy` | Ordinary With `Copy`: duplication does not consume the source. |

Every storage type is `BitwiseCopyable` and `AnyBitPattern` by
construction. It is `Copy` only if declared `impl Copy for T`.

`AnyBitPattern` is a claim about physical validity only. A
`packed_dec[9, 2]` field holding `0xFF FF FF FF FF` is a valid
`packed_dec[9, 2]` *value*; it is not a valid decimal *number*. The
distinction is the point: malformed legacy data is representable in safe
code without the type system pretending it is well-formed.

### A.5 Rules

1. **Size and alignment.** `storage type T[N]` has exactly `N` bytes and
   alignment 1 by default. `align(A)` is permitted only when
   `N % A == 0`. Therefore `sizeof(T) == N` and an array of `T` has
   stride `N` in every case.

2. **Projection types.** A projection's type must be an exact-size
   physical value type that is `BitwiseCopyable` and `AnyBitPattern`:
   fixed-size integers, `bytes[K]`, `[P; K]` arrays of such types, nested
   storage types, and std-supplied physical field types (`text[K, Enc]`,
   `packed_dec[P, S]`, `zoned_dec[P, S, Enc]`, `binary_dec[...]`,
   `be_i32`, `le_u16`, ...). Writing a projection stores a value of that
   type; reading one as an owned value is permitted only when the
   projection type is `Copy` (rule 13). No decoding, validation, or
   conversion occurs in either direction.

3. **Range and overlap.** Every projection's byte range lies within
   `[0, N)`. Two projections whose ranges intersect must be declared in
   the same `overlay` block; otherwise intersection is a compile error
   with both projections and the intersecting range named.

4. **Storage origin.** Every projection carries a compiler-visible
   *storage origin*: the outermost storage value plus a final byte range.
   Every subprojection refines that range, whether through a nested
   storage field, an ordinary field of an admissible physical type, or an
   array index: `r.address.zip`, `r.header.code`, `r.balance.raw[2]`,
   and `r.items[1]` all keep origin `r` with a narrowed range. A constant
   index yields the exact element range; a runtime index keeps the
   containing array's range. So `mut r.items[0], mut r.items[1]` is
   provably disjoint, and `mut r.items[i], mut r.items[j]` is not
   unless index facts prove `i != j`. Two projections of one origin with
   intersecting ranges are *known to overlap*; with disjoint ranges,
   *known disjoint*. §3.2's check on the `mut` arguments of one call consumes
   these facts.

5. **Access lowering.** Projection reads and writes lower to alignment-1
   loads and stores, byte assembly, or `memcpy`. Unaligned projections
   have defined semantics on every supported target for by-value access.

6. **Under-aligned places.** Alignment does not itself prohibit
   by-value access to a projection (owned reads remain subject to rule
   13; writes are always permitted). Any typed borrowed or place
   capability that
   assumes the projection type's natural alignment — `&T`, a `mut`
   argument, slices and `prefix(n)` views over `[P; K]`, and `with ...
   as` place aliases — may be formed only when the compiler can prove
   that the projected address `addr(origin) + offset` is always a
   multiple of `alignof(T)`.
   The proof uses both the origin's guaranteed alignment and the offset;
   an aligned offset does not compensate for an under-aligned origin, so
   `x: i32 at 4` in an alignment-1 storage type may not form an `&i32`.
   *v1 restriction, not fundamental.* It costs nothing for the physical
   field types, which are all alignment-1.

7. **Endianness.** Native multi-byte integer projections (`i16`, `u32`,
   ...) use the target's object byte order and do not promise a
   target-independent representation. Portable layouts use
   explicit-order physical types. A storage type declared portable
   (attribute spelling to be settled with syntax) may not contain a
   native multi-byte integer *anywhere* in its projection types,
   recursively: `[u32; 4]` or a nested non-portable storage type both
   violate it. This is an error.

8. **Construction.** v1 construction is physical only: `T.zeroed()` or
   `T.from_bytes(b: bytes[N])`, followed by explicit projection writes. No fieldwise aggregate
   initializer. A later feature may define one with explicit write
   order.

9. **Resource-free.** A storage type and every projection type are
   resource-free. A storage type may not implement `Drop`, contain owned
   resources, or attach destruction semantics to its representation.
   This is what makes rule A.4's "`BitwiseCopyable` by construction"
   true.

10. **Assignment.** `=` between identical storage types is a bytewise
    representation transfer with ordinary assignment semantics: the
    right-hand value is conceptually materialized before the destination
    is written, so `r.a = r.b` between two overlapping `Copy`
    projections yields the pre-assignment bytes of `r.b` in `r.a`.
    Ownership follows ordinary `Copy`/move rules; there is no
    storage-specific ownership rule. `=` is not
    defined between different storage types or lengths; such movement
    is an explicit domain operation supplied by a library
    (e.g. `dst.cobol_move_from(src, profile)`), which never consumes
    its source.

11. **Arrays and bounded views.** `[P; K]` is an ordinary projection.
    `r.items.prefix(n)` yields a runtime-bounded read view over the
    first `n` elements under ordinary view-origin rules. A projection
    never reads another field to determine its own extent.

12. **Overlays are not unions.** Overlapping projections are ordinary
    places. §16.4's last-written rule for `union` is untouched. Reading
    any overlay member is always defined because every projection type
    is `AnyBitPattern` (rule 2).

12a. **Recursive storage views (v1).** A storage type may not project
    itself, directly or through mutual reference (`storage type A[8]:
    self_view: A at 0`). Although a projection contributes no storage
    and such a layout is not infinitely sized, v1 rejects it with a
    specific diagnostic rather than letting ordinary aggregate
    cycle-checking decide; a later feature may permit it deliberately.

13. **Place capability vs. value; `Copy` governs owned reads.**
    `BitwiseCopyable` authorizes representation transport;
    `Copy` authorizes source-visible duplication. An owned read of a
    projection (`let x = r.field`, passing `r.field` to an owned
    parameter, returning it) is permitted only when the projection type
    is `Copy`, and materializes by byte copy. For a non-`Copy` projection
    type the owned demand is rejected; the projection remains usable as a
    place (borrow, view, `mut` argument, assignment target) and may be
    duplicated only by an explicit operation. Small physical field types
    (`packed_dec`, `text`, integers) will normally be `Copy`; large
    nested storage records need not be. The projection's *place
    capability* is not a first-class value and cannot outlive its
    storage origin. References and other ephemeral views derived from a
    projection follow §3 and §21's view-origin and escape rules; a
    read-only view may be returned where those rules permit.

14. **Ownership.** Storage values otherwise participate in ownership
    like any value: one owner, moved by value, borrowed ephemerally.

### A.6 What it looks like to library authors

Physical field types are ordinary types that satisfy rule 2. A library
supplies them as exact-size, alignment-1, `AnyBitPattern` values with
methods for interpretation:

```
// in std.cobol (sketch; the real one is its own proposal)
@[physical]
type packed_dec[P: comptime u8, S: comptime u8] { raw: [u8; (P + 2) / 2] }

impl packed_dec[P, S]:
    fn value(self, profile: &CobolProfile) -> dec[P, S]: ...
    fn store(mut self, v: dec[P, S], profile: &CobolProfile): ...
```

`@[physical]` is a std/compiler-internal attribute that requests exact
layout (alignment 1, no padding). Every field of a `@[physical]` type
must itself have alignment 1 in v1 (`[u8; N]`, `u8`, `i8`, other
`@[physical]` types), so that ordinary field access on a `@[physical]`
value at an odd address is never under-aligned; a `@[physical] Wrapper
{ x: u32 }` is rejected. It does *not* assert `BitwiseCopyable` or
`AnyBitPattern`; the compiler still derives those structurally from the
fields (A.4). A `@[physical] type Bad { flag: bool }` is rejected as
a projection type because `bool` is not `AnyBitPattern`, attribute or
not.

The library owns validity semantics; the language owns bytes. A library
that wants a different interpretation of the same bytes defines a
different physical type and lets users overlay it.

Comptime reflection (`T.fields()`, §17.2) reports each projection's
name, type, offset, range, and overlay membership, which is what
`cobol_import`-style generators and serializers consume.

### A.7 What it looks like to compiler maintainers

- A new `TypeDeclKind.Storage`, distinct from `Struct`, `Union`, and
  `Enum`. Layout is declared, not computed: the compiler *checks*
  offsets rather than assigning them.
- Projection access is a new place kind carrying `(origin, range)`. The
  borrow checker's overlap query for two storage places is range
  intersection on a shared origin.
- Codegen never emits a typed GEP + load for a projection; it emits an
  `i8` GEP to the offset and an alignment-1 load/store or `memcpy` of
  the projection's size.
- No new runtime support.

### A.8 Interaction with existing features

| Feature | Interaction |
|---|---|
| `union` (§16.4) | Unchanged. Storage overlays are a separate kind. |
| `@[repr(C)]`, `@[repr(packed)]` | Unchanged. Ordinary structs keep computed layout. A `@[repr(C)]` struct is not a valid projection type unless it is also `AnyBitPattern`, which requires every field to be. |
| `c_import` | A C struct can be re-declared as a storage type by hand; automatic conversion is out of scope for v1. |
| Ephemeral types (§5, §22) | A storage type cannot be ephemeral and cannot contain ephemerals (rule 2 excludes them). |
| `with` blocks (§7) | `with record.balance as mut b:` is an ordinary place-scoped access; no special casing. |
| Generics | v1 storage declarations are concrete: `N` is an integer literal and projection types are concrete. Generic storage types (`N: comptime usize`, generic projection types) are deferred to a later feature; copybook-generated records are concrete regardless. |

### A.9 Diagnostics contract

The compiler must diagnose at least:

- Projection range outside `[0, N)`.
- Two projections with intersecting ranges outside a shared overlay block.
- A projection type that is not `BitwiseCopyable + AnyBitPattern`, naming
  which property fails and, for aggregates, the first offending field.
- `impl Drop for` a storage type.
- `align(A)` with `N % A != 0`.
- Forming any typed borrowed or place capability (`&T`, a `mut`
  argument, a slice or `prefix(n)` view, a `with ... as` alias) from an
  under-aligned projection, with the guaranteed alignment of the origin
  and the offset shown.
- An owned read (`let`, owned argument, return) of a projection whose
  type is not `Copy`, suggesting a borrow, a `mut` argument, or an
  explicit snapshot.
- A storage type projecting itself, directly or mutually.
- A fieldwise initializer on a storage type, suggesting `zeroed()` /
  `from_bytes()`.
- A native multi-byte integer projection in a portable storage type.

### A.10 Non-goals (v1)

- Fieldwise initializers.
- Unaligned reference places.
- Automatic C-struct-to-storage conversion.
- Volatile or ordered access (storage types are a layout substrate for
  MMIO, not a sufficient MMIO facility).
- Any interpretation semantics (decimal, text encoding, dates). Those are
  library types.

---

## Rationale summary

**Represent the physical thing first, and let abstraction be earned by
proof.** A storage type is bytes with names; interpretation is a library
operation. The migrator, the borrow checker and the backend all read the
same facts.

Ada gets close with representation clauses but treats the record as
fields; C and C++ get the bytes with unions and give up safety; C# needs
explicit layout plus `unsafe`.

---

## Implementation notes

Merged here on 2026-12-10 from `docs/spec/implementation/`, where a plan for
an unaccepted feature did not belong (Eric). Its stages for the removed
caller-place half (P1 to P6) are gone with that half; where a storage stage
leaned on them it now names what the language has, `mut` arguments and
§3.2. Module and function names were checked against `src/` when the notes
were written in the autumn of 2026 and have not been re-checked; line
numbers were never given because they rot.

Governing discipline, unchanged from the D22 and fn-ABI campaigns: every
stage lands behind a green test suite, every rule above gets a pinned
fixture, and no stage may regress an existing lane. Behavior-neutral
refactors land first and separately from behavior changes.

### Order

```
S1  physical-type capabilities (BitwiseCopyable / AnyBitPattern)
S2  storage type: parse, declare, layout check
S3  storage projections as places + origin facts
S4  storage codegen
S5  storage reflection + diagnostics polish
```

### S1. Capabilities

**Where.** `SemaTypes.with` (type property queries), `SemaDecl.with` (derive
at declaration), `CapabilityRegistry.with` if the existing registry is the
right home for compiler-derived traits (check before adding a parallel
mechanism).

**What.**
- Two new derived predicates on `TypeId`: `is_bitwise_copyable(ty)` and
  `is_any_bit_pattern(ty)`. Both memoized per type like the existing
  `Copy` query.
- Base cases: fixed-size integers (both), `f32`/`f64` (`BitwiseCopyable`
  only — NaN payloads are valid bits, but keep floats out of
  `AnyBitPattern` for v1 to avoid a debate we don't need), `bool`
  (`BitwiseCopyable` only; `2` is not a `bool`), `bytes[K]` (both),
  raw pointers (`BitwiseCopyable` only).
- Structural cases: `[T; K]` inherits both from `T`. A `@[repr(C)]` or
  `@[repr(packed)]` struct is `BitwiseCopyable` iff every field is and it
  has no `Drop`; `AnyBitPattern` iff every field is *and there is no
  padding* (padding bytes are unspecified, so the struct's size has
  bits not covered by any field — treat as not `AnyBitPattern` unless
  packed with no gaps).
- Storage types (S2) are both by construction.
- `impl Drop` anywhere in the type → not `BitwiseCopyable`.
- Ephemeral types (§5) → neither.
- A `@[physical]` attribute (std/compiler-internal; rejected in user
  code) requests exact layout: alignment 1, no padding, size = sum of
  fields, and **every field must itself have alignment 1** (`u8`, `i8`,
  `[u8; N]`, other `@[physical]` types). Otherwise ordinary field access
  on a `@[physical]` value at an odd address would need its own
  unaligned lowering; keeping fields at alignment 1 means `@[physical]`
  needs no codegen support at all. It does **not** assert either
  capability. The compiler still
  derives `BitwiseCopyable` and `AnyBitPattern` structurally from the
  fields, so `@[physical] type Bad { flag: bool }` is `BitwiseCopyable`
  but not `AnyBitPattern` and is rejected as a projection type. This is
  how `text[N, Enc]` and `packed_dec[P, S]` are declared without
  compiler special cases, and without the attribute being able to lie.

**Tests.** `test/compile_errors/` fixtures for each false case (a type
with `Drop` claimed bitwise; a padded struct claimed any-bit-pattern);
`test/comptime_diff/` fixtures asserting `T.is_bitwise_copyable()` via
reflection once S5 exposes it.

**Done when.** Both predicates are queryable, memoized, and pinned.

### S2. Parse, declare, layout check

**Where.** `Lexer.with` (no new token kinds; `storage`, `overlay`, `at` are
contextual identifiers), `Parser.with`/`Parse.with` (new decl form), `Ast.with`
(`TypeDeclKind.Storage = 7`; a new node kind for a projection carrying
`(name, type_node, offset, overlay_group)`), `SemaDecl.with` (declaration
and layout verification).

**Parsing.** `storage` is recognized only as the first token of a
declaration when followed by `type`. Inside a storage body, `at` is
recognized only after a type expression. `overlay at N:` opens an
indented block; projections inside default to offset `N` and may add
`at K` for `N + K`. Record for each projection: byte offset, overlay
group id (0 = none), source span. Do not compute size yet.

**Declaration (SemaDecl).** v1 declarations are concrete: `N` is an
integer literal and projection types are concrete (generic storage is
deferred; see spec A.8). After the projection types resolve:
1. Verify `N > 0`. Verify `align(A)` if present: `A` power of two,
   `N % A == 0`.
2. For each projection: resolve the type, require `is_bitwise_copyable
   and is_any_bit_pattern` (S1), compute `size = sizeof(type)`, range
   `[offset, offset + size)`, require range within `[0, N)`.
3. Overlap check. Adjacent-pair comparison after sorting is *not*
   sufficient (`A=[0,100)`, `B=[10,20)`, `C=[30,40)`: A–B and A–C
   intersect but B–C do not, so an adjacent walk misses A–C). Use an
   active-interval sweep:

   ```
   sort projections by start
   for each P:
       retire active projections whose end <= P.start
       for each still-active Q: if Q.group != P.group or P.group == 0:
           error(overlap, P, Q, intersection)
       add P to active
   ```

   With copybook-scale counts, plain O(n²) pairwise comparison is also
   acceptable and easier to audit; either is fine, adjacent-pair is not.
4. Reject `impl Drop for` the storage type at the impl site
   (`SemaDecl.with` impl handling), reject ephemeral flag on the decl.
4a. Recursive views: add storage types to the declaration-cycle audit,
   but with their own rule. A projection whose type is (or transitively
   projects) the enclosing storage type is rejected with
   `err_storage_recursive_view` — *not* by the existing infinite-size
   aggregate cycle checker, which would either mis-diagnose it as
   infinitely sized or, worse, accept it because projections add no
   size. Mutual reference between two storage types is rejected the same
   way. Fixture: `err_storage_recursive_view.with`, `err_storage_mutual_view.with`.
5. Record the storage type's layout as `(N, align, projections)` in the
   type table. Layout is *declared*; the existing struct-layout
   computation in `Codegen.with` (`wl_struct_set_body` path) must not run
   for `Storage`.

**Fieldwise initializer.** In `SemaCheck.with`'s struct-literal path, a
literal whose type is `Storage` is an error with the `zeroed()` /
`from_bytes()` suggestion. Add `zeroed` and `from_bytes` as compiler
intrinsics on storage types (or as generated methods; intrinsic is
simpler for v1 since they are a `memset` and a `memcpy`). There is no
literal construction form in v1; `from_bytes` already covers it.

**Tests.** `test/compile_errors/err_storage_*.with` for every S2
diagnostic. `test/behavior/behav_storage_decl_sizes.with` asserting
`sizeof` and array stride via existing size-probe helpers.

**Done when.** A storage type declares, all layout diagnostics fire, and
`sizeof(T) == N` for an array element.

### S3. Projections as places; origin facts

**Where.** `SemaCheck.with` (place classification, view-origin machinery
around `compute_expr_view_origin_mask` and `set_sig_param_view_origin`),
`BorrowCfg.with` if the CFG walk needs a new place kind, `Mir.with`/`MirCore.with`
(a place projection variant).

**Place kind.** Add a place projection `StorageField(base_place, offset,
size, overlay_group)`. *Every* subprojection below a storage root
refines the flattened `(root_place, [lo, hi))`, not only nested
`storage` fields: ordinary field access on an admissible physical type
(`r.header.code`, `r.balance.raw[2]`), and array indexing (`r.items[0]`).
A constant index narrows to the exact element range; a runtime index
keeps the enclosing array's range (a later pass may use index facts to
narrow `i != j`). The borrow checker never sees a chain, only the
flattened range on the root. This is rule A.5.4 and it is what makes
the overlap query cheap; it is also what makes `mut r.items[0], mut
r.items[1]` provably disjoint, which the `OCCURS` modernization path
depends on. Fixtures: `behav_storage_index_disjoint_mut_ok.with`,
`err_storage_runtime_index_mut_overlap.with`.

**Overlap query.** Two storage places on the same root overlap iff their
ranges intersect. Two storage places on different *owned* roots never
overlap. This is the same query used by every overlap check (call
arguments, guards, mutating receivers, nested calls), not only view
invalidation. A storage place and a whole-value access of its root
overlap. This query is used by:
- the receiver conflict check of a `mut fn` call (a projection of the
  receiver's root passed as an argument), and
- §3.2's check on the `mut` arguments of one call (D172).

**Reads and writes.** A projection *write* stores a value
(`store_bytes(place, temp, size)`). A projection *read* in an owned
context (`let x = r.f`, owned argument, return) is permitted only when
the projection type is `Copy`; it then materializes as a byte copy into
a temporary (MIR: `load_bytes(place, size)` → temp). For a non-`Copy`
projection type, the owned demand is rejected with a diagnostic pointing
at the type and suggesting a borrow, a `mut` argument, or an explicit
snapshot. This is the `BitwiseCopyable` vs. `Copy` split enforced at the
read: the former lets *codegen* move bytes (whole-value `=`, `memcpy`
lowering), the latter lets *source* duplicate a
value. Wire this through the same owned-demand resolution used by D22
(`resolve_contextual_join` and the owned-anchor path), not as a separate
check, so it behaves identically to any other non-`Copy` place. Neither touches the
union last-written tracking (`Sema.with`'s `union_last_written`); storage
overlays are a different kind and that map must not be consulted for
them. Add an assertion in `SemaCheck.with` that a `Storage` place never
reaches the union tracking path.

**Views.** `&record.field` is permitted when the alignment proof (rule
A.5.6) passes. Implement the proof as: `guaranteed_align(root_place)`
(1 for a storage local unless `align(A)` was declared, or the target's
guarantee if the root is a known-aligned allocation) combined with the
offset via `gcd(align, offset)` for offset ≠ 0, then compared against
`alignof(T)`. Emit the under-aligned diagnostic otherwise. Views derived
from a projection carry the root as their view origin using the existing
origin mask machinery, so §21's rules apply unchanged.

**`prefix(n)`.** Implement as a compiler-recognized method on `[P; K]`
projections returning a read slice view over `[0, n*sizeof(P))` of the
projection's range; bounds-check `n <= K` at runtime. Origin: the root.
It is a typed view, so it is subject to the same alignment proof as
`&P`; on an under-aligned `[u32; 4] at 1` it is rejected. The same
applies to `with r.field as mut b:` place aliases. Add fixtures
`err_storage_prefix_unaligned.with` and `err_storage_with_alias_unaligned.with`
alongside `err_storage_unaligned_ref.with`.

**Tests.** `test/behavior/behav_storage_overlay_read.with` (write via one
overlay member, read via the other, assert bytes);
`err_storage_owned_read_non_copy.with` (`let c = parent.child` for a
non-`Copy` nested storage type); `behav_storage_owned_read_copy_ok.with`
(same shape with `impl Copy for Child`); `behav_storage_non_copy_place_ok.with`
(borrow / `mut` argument / assign to a non-`Copy` projection all fine); `behav_storage_nested_origin.with`
(mutate `r.address.zip`, confirm a live `&r.address` view is rejected —
a `compile_errors` fixture); `err_storage_unaligned_ref.with`.

**Done when.** Overlapping projections are readable and writable in safe
code; the borrow checker rejects a live view across an overlapping write;
the alignment proof fires correctly for `at 4` in an align-1 type.

### S4. Codegen

**Where.** `Codegen.with` (type lowering; `declare_function` is untouched),
`CodegenDispatch.with` (MIR op lowering).

**Note on `bytes[N]`.** Wherever the spec says `bytes[N]` it means
`[u8; N]`. No new type is introduced by this campaign; if a prelude alias
is wanted, it is a one-line std change.

**Type lowering.** A storage type lowers to `[N x i8]`. Never to an LLVM
struct with typed fields. `align(A)` is recorded in the central
type-layout record (`SemaTypes.with`, wherever `alignof` is answered), not
inferred from the LLVM byte-array type: every site that asks `alignof`,
lays a storage value inside another aggregate, allocates one, or
classifies its ABI (`fn_abi_platform_aggregate_indirect`) reads that
record. The LLVM `alloca`/global gets the matching `align` attribute
from the same source. This means the
existing `wl_struct_set_body` path is bypassed for `Storage`.

**Projection access.** `load_bytes(place, size)`: GEP `i8` to
`root + offset`, then load the projection's *actual* codegen value type
with `align 1`, or `memcpy` into a correctly aligned alloca of that type
and load it. Do **not** reconstruct aggregates, `[u8; K]`, storage
values, or `@[physical]` wrappers from an `i<size*8>` integer; that is
both a representation mismatch and an endianness trap for a future
big-endian target. The `iN` shortcut is permitted only when the
projection type's codegen representation *is* that integer (`u32`,
`i64`, ...). Projection access performs **no conversion**; an
explicit-endian type such as `be_i32` is an alignment-1 `[u8; 4]`
physical type whose `.value()`/`.store()` perform the interpretation,
exactly like `packed_dec`. Do not hide a byte swap in projection
loading. Fixed-size `memcpy` optimizes away
readily; do not micro-optimize here. Store is symmetric. Never emit a
typed load at the projection type with its natural alignment; that is
exactly the UB the spec rules out.

**Whole-value assignment.** `=` between storage values (including
storage-typed *projections*) lowers by overlap class, using S3's range
query on the two places:

```
known disjoint (or distinct owned roots)  → memcpy(N)
identical place                           → no-op permitted
possible overlap                          → memmove(N), or RHS into a
                                            temporary then memcpy
```

`r.a = r.b` with `a` and `b` overlapping projections must leave `r.a`
holding the pre-assignment bytes of `r.b`; an unconditional `memcpy` on
overlapping ranges is UB and will produce garbage under LLVM. Fixture:
`behav_storage_assign_partial_overlay.with` (12-byte record, two 8-byte
`Copy` blocks at 0 and 4, assign, assert bytes). Because storage types
have no `Drop`, the existing drop-state machinery (see the
`*-drop-state-debug.md` docs) has nothing to do; add a `debug_assert`
in the drop lowering that a `Storage` value never reaches it.

**`zeroed` / `from_bytes`.** `memset` / `memcpy` into the destination
alloca.

**Optimizer.** `MirOpt.with`: storage loads/stores are ordinary memory ops
on the root's alloca; alias analysis at the MIR level should use the
same range-intersection query as S3 (share the helper). LLVM will see
byte GEPs on an `[N x i8]` and can reason about them precisely on its
own.

**Tests.** `test/codegen/` corpus entries for each lowering shape
(integer-representation projection → typed `align 1` load; aggregate /
`[u8; K]` / `@[physical]` projection → `memcpy` to aligned temporary and
typed load; disjoint whole copy → `memcpy`; overlapping assignment →
`memmove`/temp; `zeroed`). Run under the
debug allocator (`docs/toolchain/debug-allocator.md`) to confirm no hidden
allocations.

**Done when.** The S3 behavior tests pass through LLVM on all three
supported targets; stage2 self-host is unaffected (storage types are
not used by the compiler itself).

### S5. Reflection and polish

**Where.** `ComptimeEval.with` / `ComptimeValue.with` (`T.fields()`
extension), `Lsp.with` (hover shows offset/range/overlay), `Fmt.with`
(formatting the new decl form), `Analysis.with` (`analysis_collect_types`
reports storage layout for the `with analyze` output).

**Reflection.** `T.fields()` for a storage type returns entries with
`name, type, offset, size, overlay_group`. Add `T.is_storage()`,
`T.storage_size()`. This is the surface `cobol_import` will build on.

**Portable attribute.** Defer the spelling to the syntax ruling, but
reserve the check: if the attribute is present, reject native multi-byte
integers (`i16`..`u128`, `usize`, `isize`, floats) *anywhere* in a
projection type, recursively through arrays, `@[physical]` wrappers, and
nested storage types (a nested storage type qualifies iff it is itself
portable). Implement as a memoized per-type predicate
`contains_native_endian(ty)` alongside the S1 capability predicates,
consulted in S2's projection validation when the attribute is present.

**Done when.** `cobol_import`'s author can enumerate a storage layout at
comptime without further compiler changes.

---

### Cross-cutting

**Self-host.** The feature is not used by the compiler's own source in this
campaign, so the seed → stage1 → stage2 chain is unaffected until std adopts
it. Do not use storage types inside `src/` before the fixpoint check is
green for two consecutive releases with the feature present.

**Bundle interfaces.** `src/compiler/BundleInterfaceEmit.with` has
struct- and union-specific emission and no storage case. Public storage
types must round-trip through the bundle interface:

- **Emit:** a `storage` row carrying `N`, `align`, and every projection as
  `(name, type, offset, overlay_group)`. Overlay groups must be preserved,
  not just offsets, or a consumer re-checking S2's overlap rule would
  reject a legitimately overlaid layout.
- **Reconstruct:** `BundleInterfaces.with` rebuilds the storage declaration
  from the row and re-runs S2's validation as a consistency check (the
  declared layout is the contract; recomputation must agree).
- **Fingerprint:** `BundleFingerprint.with` must include the storage row so
  a layout change invalidates dependents.

Fixture: an end-to-end bundle test where module A exports a storage type
with an overlay and a function taking it as a `mut` parameter, and module B
consumes both; assert `sizeof`, an overlay read, and a caller-visible
mutation across the module boundary.

**`with migrate`.** The C migrator should not start emitting storage types
for C unions in this campaign; that is a separate decision.

**Documentation.** A new chapter after §4 of the specification, and one
sentence in §16.4 pointing storage overlays elsewhere, both in Eric's
words. `docs/proposals/COBOL-migrate.md`: update the mapping table
(`REDEFINES` → storage overlay, not anonymous union; `PIC X(n)` →
`text[N, Enc]`, not `FixedString`).

**Acceptance.** Every rule above has at least one `compile_errors` or
`behavior` fixture. `test/d_acceptance/` gains an end-to-end program: a
storage record with overlays, passed as a `mut` argument, its output
compared to a golden file.

**Shape of the work.** S1 and S2 are mostly mechanical. S3 is the real
work: it extends the borrow checker with range-overlap places.
