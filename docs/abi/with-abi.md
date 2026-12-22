# The With ABI (version 15)

Status: DRAFT v15 (2026-11-28), the convention as the compiler implements
it today, written down so `.wo` bundles (D38,
`docs/toolchain/wo_bundles.md`) can depend on it. Nothing here is a new rule. The
sources named in §7 define the ABI; this document describes them, and at
Level 0 of `docs/abi/abi_roadmap.md` their sha256 — not a version number — is
what keys a bundle. `WITH_ABI_VERSION` labels the version history below;
it becomes a frozen, normative major version at Level 1.

This is With's own calling convention. It is not a C ABI and exposes none
(`@[c_export]` is for foreign callers and does not appear in the compiler).
Where the platform ABI appears below it is as LLVM's substrate for lowering
a With value type, not as a contract With makes with another language.

## 1. Scalars and pointers

- `i8/i16/i32/i64`, `u8..u64`, `f32/f64`, `bool` (1 byte), `Unit` (zero
  size) lower to the LLVM integer/float types of that width. A `Unit`
  *result* is LLVM `void` in every signature, whether spelled `-> Unit` or
  left off; as a value (local, parameter, generic argument) `Unit` is
  carried as `i32`.
- Raw pointers (`*const T`, `*mut T`), references (`&T`), and
  `extern fn` values are one pointer word — 8 bytes on every native target,
  4 on `wasm32` (`target_spec_ptr_bytes`).
- A pointer to a trait object is fat: `&dyn T`, `*dyn T` and `Box[dyn T]`
  are `{ data, vtable }`, two pointer words (v13).
- Ordinary With function values use `{ function pointer, environment pointer }`.
  Named functions acquire an adapter thunk when converted to this representation.
- A reference is a **value of pointer type**: it is passed as that pointer,
  never as the pointee (D5/D6: "an explicit `&T` is a reference value with
  the ABI of that reference type"). One reference is not a pointer: a
  shared `&str` (or `&T` of a distinct type over str) is a **view value**
  with str's own layout, `{ ptr: *const u8, len: i64 }` — the bytes it
  observes, never the address of some str header — so a range view
  `s[a..b]` exists without a header of its own (spec §4.8a, #1810). `&mut
  str` names the caller's header and stays a pointer.
  (`TypeLayout.type_layout_is_str_view`.)

## 2. Aggregates

- **Structs:** fields in declaration order, each at the next offset aligned
  to the field's alignment; size rounded up to the struct's alignment
  (`TypeLayout.type_layout_struct_field_offset`). No reordering, no
  packing, no niche use. A `Drop` struct whose all-zero storage can be a
  live value — no field whose zero is the reset sentinel: a str, a
  container, a raw pointer, a callable, another `Drop` value — carries one
  hidden liveness byte after its last field, inside the size rounding
  (`Sema.struct_needs_liveness_byte`, spec §2.5.1, D72); a construction
  sets it, the reset blank clears it. `union` types size to the largest
  member at offset 0. Distinct (newtype) declarations have the layout of
  their underlying type.
- **Enums:** a tag followed by the payload area. The tag is the declared
  `repr` type, else 4 bytes; the payload area is the largest variant's
  fields laid out as a struct; the enum is aligned to the larger of the
  tag's and the payloads' alignment
  (`TypeLayout`, the `TY_ENUM` size/align rules). Payload-less enums with
  a `repr` lower to that integer.
- **Tuples** lay out as structs of their elements.
- **Generic instantiations** lay out as the instantiated struct/enum.
- **SIMD vectors and masks** (spec §4.3d): `Vector[T, N]` is LLVM
  `<N x T>`; `Mask[N, W]` is `<N x iW>`, each lane all ones (true) or zero
  (false). Size is `N × size(T)` (a mask: `N × W/8`) rounded up to a power
  of two, so `Vector[f32, 3]` is 16 bytes. Alignment is the target's for
  that shape, as clang lays out `vector_size` / `ext_vector_type`: the size
  on x86_64 and WebAssembly, and at most 16 bytes on AArch64
  (`TypeLayout.type_layout_vector_bytes`, `type_layout_vector_align`). A
  struct holding a vector whose TypeLayout alignment is below LLVM's (a
  vector over 16 bytes on AArch64) is emitted as a packed body with explicit
  padding, so the field sits where C puts it.

## 3. The built-in value types (the runtime's headers)

These are With value types with fixed layouts shared between the compiler's
generated code and `rt/rt_core.with`:

| Type | Layout | Size |
|---|---|---|
| `str` | `{ ptr: *const u8, len: i64 }` | 16 |
| `List[T]` | `{ ptr: *mut u8, len: i64, cap: i64, start: i64 }`: `ptr` is the first live element, `start` the elements before it in the allocation (D115); the element size is static, never stored | 32 |
| `HashMap[K, V]` / `HashSet[T]` | handle: one pointer to a 64-byte runtime header (`keys, vals, occupied, cap, len, key_size, val_size, is_str_key`) | 8 |
| `SlotMap[T]` | handle: one pointer to a 56-byte runtime header (`values, next, generations, len, cap, elem_size, free_head: u32, free_tail: u32`) | 8 |
| `Handle[T]` | `{ index: u32, generation: u32 }` | 8 |
| `StringBuilder` / `FmtBuffer` | `{ buf: *mut u8, len: i64, cap: i64 }` | 24 |
| slices `[]T`, `[]mut T` | fat: `{ ptr, len: i64 }` | 16 |
| `&str` view (§1) | `{ ptr: *const u8, len: i64 }`, str's layout | 16 |

`Option[T]` whose payload is a single non-null address — `&T`, `*T`, an
`extern fn`, a std `Box[T]` — lowers to that **nullable pointer**: null is
`None`, a live address is `Some` (the D22 lookup representation shared by
`HashMap.get` and `SlotMap.get`). `&str` (a view) and `&dyn`/`Box[dyn]`
(fat, §1) do not: their payload is not one address, so they are ordinary
tagged enums, and a lookup that finds a str slot builds `Some` from the
view read out of the slot. Every other `Option[T]` and every
`Result[T, E]` is an ordinary tagged enum under §2.

**Guarantee (D102).** `Option[extern "C" fn(...) -> R]`,
`Option[unsafe extern "C" fn(...) -> R]` (for every parameter and return
type) and `Option[&T]` have exactly the size and alignment of a pointer,
`None` is the null pointer, and `Some(p)` is `p`'s address. This is a
guarantee of the language, not an optimization a later layout may drop: C
records that hold a callback depend on it (spec §16.6), and changing it
breaks every one of them.

## 4. Function calls

The substrate is LLVM's C calling convention for the target. On top of it
With decides, per parameter, ONE pass mode from the signature — computed
once and read by both the callee prologue (`declare_function_from_sig`)
and every call site (D6; `docs/abi/fn_abi_descriptor_design.md`):

| Signature | Pass mode | Physical form |
|---|---|---|
| plain `T`, `T: Copy` | COPY | the LLVM value of `T` (§1–3 layout); a pointer to a caller-made copy when `T` is an aggregate over two words (below) |
| plain `T`, not Copy | OWNED | the LLVM value of `T`, or a pointer to a caller-made copy when `T` is an aggregate over two words (below); the callee owns it |
| `&T` / `&mut T` (explicit reference) | reference value | pointer word |
| receiver `mut self` (in-place), compiler-modeled borrowed places | IndirectPlace (`SHARE-PLACE` in `--dump-abi`) | pointer to the caller's place |
| `[]T` slices, `&str` views | Fat | `{ ptr, len }` by value (indirect under the Windows x86_64 rule below) |

A vector or mask is passed and returned as its LLVM vector value under
With's own convention. At a C boundary (an `extern fn`, a `c_import`
declaration, a C callable type) it follows the target's C rule, checked
against clang's IR: up to 16 bytes in a vector register everywhere; larger,
AAPCS64 (Darwin and Linux) passes a pointer to a caller-made copy and
returns through `sret`, SysV x86_64 passes it `byval` in memory and returns
it by value, and Windows x86_64 leaves both to LLVM's vector lowering
(`fn_abi_c_vector_param_indirect`, `fn_abi_c_vector_return_indirect`).

Return values are returned by LLVM value of the return type, up to a
size. A struct or array larger than two words (16 bytes) is returned
through a hidden `sret` pointer and passed as a pointer to a caller-made
copy, applied by the compiler on both sides (`internal_abi_needs_sret`,
`internal_abi_needs_indirect_param`, `fn_abi_platform_aggregate_indirect`);
on windows-x86_64 the line is one word (8 bytes). So `str` and a `&str`
view (16 bytes) pass and return by value; a `List` header (32 bytes) and
any larger struct go through memory. The pointer is a plain pointer, never
LLVM `byval`, on every target; `byval` belongs to the C convention on SysV
x86_64 alone (`fn_abi_indirect_uses_byval`).

**Ownership is part of the ABI.** A plain `T` parameter transfers
ownership: the callee drops it (or moves it on). A reference parameter
transfers nothing. A returned value is owned by the caller. Receiver modes
(`fn` read, `mut fn` in-place, `move fn` consume) are encoded the same way
(D5; D21 for in-place receivers). A `.wo` boundary function with an owned
parameter therefore drops it inside the bundle, with the drop glue the
bundle was compiled with.

Effects (`read`/`write`/`consume`/`escape`) are Sema facts carried by the
source interface, not encoded in the object.

## 5. Symbols

A function's link name is its semantic symbol text — `main`, `peek`,
`List.push`, and for specializations the mono name Sema assigns
(`List.iter__receiver__158_16` style) — qualified by module when objects
are built per module: `__with_mod_<hash>__<base>`, where `<hash>` is
`with_str_hash` (FNV) of the canonical module path
(`module_link_name_for_path`). Runtime ABI symbols (`with_*`) keep their
bare names. Symbols are not otherwise mangled; the source interface, not
the symbol, carries types. A function whose short name another module's
declaration takes in the flat merge carries the semantic symbol
`<name>$in$<module>` (#1350); its module-qualified link name drops the
`$in$` suffix, so it is `__with_mod_<hash>__<name>` — the name its module
exports whichever unit compiles it.

For `.wo`: the bundle's objects are built in module-object mode, so every
exported function is `__with_mod_<hash(canonical path)>__<base>`; the
canonical path is the bundle-relative module path, which makes the name
stable across checkouts.

## 6. Drops

The destructor body's descriptor records aggregate receivers as owned
indirect storage, without byval copying. The body and subsequent field
cleanup use that same storage so a field moved out by the body is not
dropped again. This physical mode does not turn `move self` into a borrow.

Drop glue is generated per type by codegen (`mir_emit_drop_*`): a `str`
frees its buffer through the runtime allocator; a `List[T]` drops each
element then its buffer; enums drop the live variant's payload; structs
drop fields in declaration order. The runtime allocator's header is 16
bytes with the aligned payload size in the first word; `.wo` objects
allocate and free through the same runtime, which is linked once per
executable.

## 7. ABI-defining sources (what `WITH_ABI_VERSION` stamps)

- `src/TypeLayout.with` — §2 layouts.
- the cached descriptor and function declaration in `src/Codegen.with`
  (`compute_fn_abi`, `abi_param_source_type`, `declare_function_from_sig`,
  `push_call_arg`) and
  Sema's `sig_param_uses_value_ref_abi` — §4.
- symbol naming in `src/Codegen.with` (`module_link_name_for_path`,
  `function_symbol_name`, `codegen_canonical_module_path`) and
  `with_str_hash` — §5.
- the header layouts in `rt/rt_core.with` (`str`, List, HashMap, SlotMap,
  FmtBuffer sections) and the allocator header — §3, §6.
- drop glue in `src/CodegenDispatch.with` (`mir_emit_drop_*`) — §6.
- the LLVM version and target triple the object is built for (part of
  the `.wo` key, not of the version number).

**Enforcement** (implemented): the §4–5 rules live in `src/FnAbi.with`
(`WITH_ABI_VERSION`, the `PM_*` modes, `fn_abi_pass_mode`,
`fn_abi_argument_pass`, `fn_abi_return_pass`, `fn_abi_owned_place`,
`fn_abi_platform_aggregate_indirect`, the symbol-naming rules), with
one-line adapters left on `Codegen`; §2 lives in `src/TypeLayout.with`.
`docs/with-abi.sha256` records the sha256 of each file's code (the file
without the comments nothing reads, `with fmt --strip-comments`; a comment
edit changes no hash, D288), and the `abi-hash-check` action in `build.with` (`build/abi.with`,
part of `:test`) fails when a recorded hash no longer matches. To change
the convention: edit the rule, bump `WITH_ABI_VERSION`, add a
version-history entry, re-record the hashes. A comment-only or refactor
edit re-records without a bump. Non-ABI edits to `Codegen.with` never trip
it.

Not yet under the hash: the runtime header layouts (§3) and drop glue
(§6) still sit inside `rt/rt_core.with` and `CodegenDispatch.with`, which
change for non-ABI reasons too often to hash whole. They move under an
ABI-owned file when D30's in-unit runtime retirement lands; until then a
layout change there is caught by the `wo-drift` lane, not by this check.

## Version history

- **v15** (2026-11-28): a global whose initializer is `offsetof[T](field)`
  arithmetic, or the address of a global declared later, folds to data
  (#3134). A bundle built under v14 left such a global out of its interface
  and its object (pcre2's `HEAPFRAME_ALIGNMENT`); under v15 it is exported.
  No layout or passing rule changes; the version moves so every stored
  bundle is rebuilt once and its interface re-written.
- **v14** (2026-11-18): `c_char` is a type of its own (D207, §16.1), one
  byte with the target's `char` signedness. A bundle interface written
  under v13 spells a C `char *` parameter as `*const i8` or `*const u8`,
  which is no longer a pointer to `c_char`. No layout or passing rule
  changes; the version moves so every stored bundle is rebuilt once and
  its interface re-written.

- **v13** (2026-10-02): an enum's payload area sits at the largest
  payload's alignment and the enum is aligned to the larger of tag and
  payload (§2 as written); payloads were packed at offset 4. `E64` 12→16,
  `Result[i64, str]` 20→24. TypeLayout is read by codegen for every enum,
  `Option` and `Result` body and the emitted size is verified against it.
  `Option[T]` over a single non-null address — `&T`, `*T`, an `extern fn`,
  a std `Box[T]` — is the nullable pointer (§3; `Box` and `extern fn` were
  always emitted so, the model now says so); `&dyn T`, `*dyn T` and
  `Box[dyn T]` are two words (§1). Objects built under v12 that exchange
  affected values must be rebuilt.

- **v12** (2026-09-30): empty ordinary `Drop` structs now carry D72's
  hidden liveness byte, as nonempty live-zero `Drop` structs already did.
  Their size is one byte rather than zero; containing aggregates and
  element strides change accordingly. Empty structs without `Drop` retain
  zero size, and explicit foreign layouts are unchanged. Objects built
  under v11 that exchange affected values must be rebuilt.

- **v11** (2026-09-30): a struct or array larger than two words is passed
  as a pointer to a caller-made copy and returned through `sret` on every
  target (§4); only windows-x86_64 did so before, above one word. By LLVM
  value, an aggregate crossed a call scalarized: one load, `insertvalue`
  and argument slot per leaf field, so a 700-field `Sema` passed to one
  call became ~2800 stack arguments; instruction selection and scheduling
  over those blocks was 94% of the slowest codegen unit's time, and
  compiling the compiler went from 115 s to 47 s (slowest unit 63 s →
  4 s, peak RSS 11.3 GB → 3.8 GB). AAPCS64 and Rust's own ABI draw
  the same two-word line. Objects built under v10 do not link with v11
  code on any target but windows-x86_64.

- **v10** (2026-09-30): windows-x86_64 objects target x86_64-w64-windows-gnu,
  no longer x86_64-pc-windows-msvc (#1915; Eric, 2026-09-30): programs and
  the compiler link the SDK's mingw-w64 UCRT runtime, so the platform
  substrate With's convention lowers onto is the GNU environment's. With's
  own rules (§1–§6, including the windows-x86_64 indirect-aggregate rule)
  are unchanged; what changes is what LLVM emits under them: stack probes
  call `___chkstk_ms` (compiler-rt) instead of `__chkstk`, no `_fltused`
  reference, `main` calls mingw-w64's `__main`, constructors run from
  `.ctors`, and a C `long double` is the 16-byte x87 type rather than
  `double`. Debug info stays CodeView. Objects built under v9 for
  windows-x86_64 do not link with v10 code; every other target is
  unchanged. windows-aarch64 stays MSVC-environment until its slice.

- **v9** (2026-09-30): SIMD vectors and masks (spec §4.3d, D78/D80; #1874):
  `Vector[N, T]` and `Mask[N, W]` lay out as `<N x T>` / `<N x iW>`, size
  rounded up to a power of two, alignment the target's (capped at 16 bytes
  on AArch64), a record holding an over-aligned-in-LLVM vector packed with
  explicit padding (§2). A vector crossing a C boundary takes the target's
  C vector rule (§4). No existing layout changes; the version marks the new
  types a bundle may expose.

- **v8** (2026-09-28): a shared `&str` is a view value, `{ ptr, len }` with
  str's layout (16 bytes, align 8), passed and returned by value like a
  slice; it had been a pointer to a str header (§1, §3; spec §4.8a, #1810).
  `Option[&str]` is a tagged enum, no longer a nullable pointer. Every
  runtime `with_*` / `wl_*` parameter of type `&str` changes physical form,
  so objects built under v7 do not link with v8 code (#1815 keeps a stage
  from linking another generation's runtime).
- **v7** (2026-09-28): a function defined with a trailing `...` (D75, spec
  §16.2b.5) uses the target's C calling convention for its fixed
  parameters and its return (`fn_abi_definition_convention`); before, only
  its variable arguments were C's and an aggregate before the `...` took
  With's convention. `c_va_list` on Darwin x86_64 is SysV's 24-byte
  `__va_list_tag[1]`, a parameter using the caller's place, as on Linux
  x86_64 (it was an 8-byte pointer); on WebAssembly it is a pointer (its
  LLVM type was an empty struct).
- **v6** (2026-09-27): a `Drop` struct whose all-zero storage can be a live
  value gains a hidden liveness byte after its fields (§2; spec §2.5.1,
  D72). Every other layout is unchanged; a bundle built under v5 that
  exposes such a type sizes it one byte (plus rounding) smaller.
- **v5** (2026-09-19): a `Unit` result lowers to LLVM `void` in every
  signature. An explicit `-> Unit` had lowered to an `i32` result while an
  absent return type lowered to `void`, so a definition and a declaration of
  the same symbol could disagree — harmless on the native ABIs (an unused
  return register), a signature-mismatch trap on WebAssembly. Pointer-sized
  types (pointers, references, `extern fn`, trait objects, the two words of
  a function value) take their width from the target: 4 bytes on `wasm32`.
- **v4** (2026-09-12): SlotMap replaces its occupied-byte array with a `u32`
  free-list link array and adds FIFO head/tail indices to its runtime header.
  Insertion reuses free slots without scanning capacity. Slots whose generation
  is exhausted are retired permanently instead of overflowing or reviving stale
  handles. The public SlotMap and Handle value layouts stay unchanged.
- **v3** (2026-09-12): declarations use finalized signature types for every
  parameter, including consuming receivers and parameters of the owner's type.
  Removes the AST shortcut that passed those owned values as borrowed pointers.
  Named calls, callable types, closures, and thunks share cached `FnAbi`
  descriptors; indirect C calls use the same C aggregate classification as
  named C declarations.
- **v2** (2026-09-09): adds target-sized, eight-byte-aligned `c_va_list`;
  SysV x86_64 parameters use the caller's place, while other targets retain
  value semantics. The AAPCS64 C call uses the existing aggregate-copy ABI.
- **v1** (2026-09-02): the convention as implemented at `23293bf0`.
