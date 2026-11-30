# `with migrate` — C-to-With Source Translator

**Guaranteed-correct translation of C source files to With.**

The output compiles, links, and produces identical behavior to the
original C. No human review required for correctness. The migrated
code can be incrementally cleaned up later.

---

## Design Goals

1. **100% success on valid C.** Every compilable C file produces a
   compilable With file with identical runtime behavior. No
   `comptime_error` stubs. No "manual fixup needed."

2. **Preserve the test suite.** If the C project's tests pass
   before migration, they pass after migration. The user migrates
   the source, not the tests.

3. **Ugly but correct first.** The output is mechanically
   translated, not idiomatic. It uses `unsafe` liberally. Cleanup
   is a separate, optional pass.

4. **One command.** `with migrate pcre2/src/ -o lib/std/regex/ --prefer-brace`
   translates an entire directory.

---

## Usage

```
with migrate foo.c                    # writes foo.with
with migrate foo.c -o bar.with           # explicit output path
with migrate src/ -o out/             # directory mode
with migrate src/ --check             # dry run: exit 1 if changes needed
with migrate src/ --diff              # show unified diff
with migrate src/ --stats             # print translation statistics
with migrate src/ --contract libfoo     # the contract draft the sources prove (§31, §16.2b.15)
```

**`--contract NAME`** (D121, §16.2b.15 step 1) translates nothing. The units
are scanned as one corpus, as a directory migration scans them, and the
ownership facts their bodies prove are drawn as a least fixed point, in
this order: retention (a parameter stored into a field or a global, or
handed to a callee that retains it; a callee outside the package retains
what it is given unless it is a C library function known to read and keep
nothing), destruction (a parameter passed to `free`, to a global the
package initializes to `free`, or to a package destroyer at its destroyed
position), then returns: an owned producer returns, on every path, a fresh
allocation (an allocator, or a package producer) it never retained; a
borrowed return is, on every path, a part of one parameter's memory (the
parameter, a field, an element, an offset), directly or through a package
function proven to borrow from its argument. No name enters a verdict.
Below a proof and above the registry (§16.2b.2) come the annotations the
library ships: a declaration carrying `__attribute__((malloc))` whose body
proves nothing is an owned producer with the provenance `annotation:`;
`nonnull` and `returns_nonnull` are header facts `c_import` reads directly
and the report names them beside the function. The package's
GObject-introspection files (every `*.gir` under the input directory, or
one named with `--gir FILE`) are read the same way (`src/CiGir.with`, over
`std.encoding.xml`), joined by C identifier: a return with
`transfer-ownership="full"` the body proves nothing about is an owned
producer; one with `"none"` is a borrow of the instance parameter when the
function is a method, else of its one pointer parameter (D134: one origin
per call); a parameter with `"full"` that is a modeled resource and not
destroyed is `consumes param N`; a record's `free-function` (or
`glib:unref-func`) is its destroyer when no body proves it, and among
several proven unary destroyers names the `drop`. A function only the file
describes (declared, never defined in the package) is a subject with its
declared signature. `transfer-ownership="container"`, callbacks, closures
and out-parameters stay raw with their reason. The report prints what the
file said beside each function and says DISAGREES where the proof and the
file differ; the proof stands. Below both comes the package registry
(`--facts FILE`, `registry/c/<package>/facts.with` in the toolchain's
repository, `registry/README.md`; `src/CiFacts.with`): a contract fragment in
the draft's own spelling whose every fact carries its citation after `//`
(a fact without one is refused with its line), stating what neither a
proof nor an annotation settled: `from F`, `drop F` and `destroys F` on a
resource, `consumes param N`, `returns borrow R from param N` and `lend`
on an item. Among several proven unary destroyers the registry's `drop`
is the drop; a registry fact's provenance in the draft is `registry:` with
its citation; the report says DISAGREES where a proof differs.

The draft contract goes to stdout (`-o FILE` writes it): one `resource` per
pointer-to-record representation that has at least one owned producer and
exactly one unary destroyer, with every `from`, `drop` and `destroys`
clause carrying its proof as a comment; `returns borrow R from param N` on
every proven borrow whose return and origin are modeled resources and that
retains no argument. The report on stderr names every function and how the
draft presents it (owned producer, destroyer, borrow, lend, value-only) or
why it stays raw (retains a parameter, returns global state, two sources,
an unmodeled pointer type), and lists each representation the draft could
not model (producers with no unary destroyer, or several) for the package
registry (§16.2b.15 step 3).

**`with get` writes the contract (step 5).** After it installs a C package,
`with get` runs this engine over the package's own build: the source the
recipe names is fetched and configured with CMake (the build `with get`
makes when it builds from source, or a configure-only pass under
`.with/deps/c/<name>/<version>/.build` for a Conan Center binary), and the
corpus is exactly the C units that build compiles, with its include paths
and defines (`compile_commands.json`), every `.gir` under the source, and
the registry's facts file for the package, fetched from the toolchain's
repository at one commit (`WITH_REGISTRY=<base URL>` names a mirror or a
fixture instead). It writes `.with/deps/c/<name>/<version>/contract.with`, a
complete module (`use c_import` of each installed header that declares a
presented function, then the draft), and `contract-report.txt` beside it,
whose summary `with get` prints; a function whose prototype is only in a
header the package does not install is not presentable and the report
says so, and a unit the parser could not read is named with the reason. The
lock pins the registry commit and the facts file's digest (`registry`,
`facts_sha256`), and a restore fetches the file at that commit. A program
reaches the contract as `use contracts.<name>` when the project has no
`contracts/<name>.with` of its own under `lib/` or `src/`; a `c contract <name>:`
block in the project's source overrides any item (an fn item, or a
resource) the written block also has, and the rest of the written block
stays. Without CMake, Ninja or `with cc` the package installs with no
contract and `with get` says why.

**The registry states shape, too (step 6).** Beside its ownership facts, a
registry file states `nullable param N`, `text param N` and `text return,
owned, freed by F` on an item (§16.2b.8), several per item, each cited;
the draft writes them into the item's block with the provenance
`registry:`, and a producer or a destroyer that has no block of its own
gets one for them. `freed by F` names an imported function or an imported
global holding one (libxml2's `xmlFree`); the rendering releases the text
through the pointer the global holds at the call, and a NULL there is a
contract failure that names the C function. `nullable param N` on a
`const char *` presents `Option[&str]`, NULL for None (§16.2b.8). A
camel-case C name is shortened like a snake-case one (§16.2b.11):
`xmlDocGetRootElement` on `xmlDoc` is `doc.get_root_element()`,
`xmlFirstElementChild` on `xmlNode` is `node.first_element_child()` by the
library's `xml_` prefix. A proof treats a local
assigned from itself (`cur = cur->next`, a list walk) as one source, the
value its other assignments gave it. The report says where a retention
proof stopped: `retains param 0 (passed to xmlMemStrdup, which no unit
defines)`, the store or the undefined callee at the end of the chain, so a
reviewer of a registry fact sees what the fact covers.

**Modes:**
- `write` (default) — write `.with` files
- `check` — report what would change, exit nonzero if any
- `diff` — print unified diff to stdout

**Options:**
- `-o <path>` — output path (file or directory)
- `-I <dir>` — add C include path (passed to libclang)
- `-D <name>=<value>` — define C preprocessor macro
- `--config <path>` — read `with.toml` for c_import settings
- `--no-cleanup` — skip the optional cleanup pass
- `--stats` — print per-file statistics (gotos, unsafe blocks, etc.)

---

## Architecture

```
C source file(s)
    ↓ libclang
Clang AST (cursors)
    ↓ Phase 1: Declaration scan
Name table, type table, forward decl ordering
    ↓ Phase 2: Translate declarations
Structs, enums, typedefs, globals, function signatures
    ↓ Phase 3: Translate function bodies
    ├─ Functions without goto → structured translation (existing)
    └─ Functions with goto → CFG → goto elimination → structured code
    ↓ Phase 4: Emit
.w source text with imports, types, functions
    ↓ Phase 5: Optional cleanup
Remove redundant casts, simplify trivial unsafe blocks
```

### What already exists (in CImport.with)

The following are **already implemented** and working:

- libclang integration (parse session, cursor traversal)
- Type translation (C types → With types, 18 cast kinds)
- Declaration translation (structs, enums, typedefs, globals,
  function signatures, calling conventions, variadic)
- Expression translation (all binary/unary operators,
  pointer arithmetic, array subscript, member access, casts,
  function calls, ternary, sizeof, compound literals,
  initializer lists, designated initializers, comma expressions,
  pre/post increment/decrement, statement expressions)
- Statement translation (compound blocks, return, if/else,
  while, for, do-while, break, continue, switch, local decls)
- Scope tracking with variable shadowing (name mangling)
- Bool coercion (type-aware: int→`!=0`, ptr→`!=null`, float→`!=0.0`)
- Reserved word escaping
- Name collision resolution (two-pass, strong/weak)
- Member function detection (CamelCase prefix → methods)
- Macro translation (integer, float, string, char constants;
  simple function-like macros)

### What needs to be built

| Component | Status | Effort |
|---|---|---|
| File-level driver | New | 1 day |
| Translate ALL function bodies (not just `static inline`) | Wire existing code | 0.5 day |
| Goto elimination via CFG stackification | New | 3–4 days |
| Switch fallthrough (correct semantics) | Fix existing | 1 day |
| Topological ordering of type definitions | New | 0.5 day |
| Module header emission (imports, c_import for linking) | New | 0.5 day |
| Multi-file coordination (shared types across files) | New | 1 day |
| Optional cleanup pass | New | 1–2 days |
| CLI + modes (write/check/diff/stats) | Port from Migrate.zig | 0.5 day |
| **Total** | | **~10 days** |

---

## Phase 3: Goto Elimination (the hard part)

### Strategy: CFG stackification

Every C function body is analyzed for goto usage. Functions
without goto use the existing structured translator unchanged.
Functions with goto use the CFG/stackify pipeline.

### Algorithm

**Input:** libclang function cursor with CompoundStmt body.

**Step 1: Identify labels and gotos.**

Walk the function AST. Collect:
- Every label name and its cursor
- Every goto and its target label
- Whether any goto exists in the function

If no gotos: use existing `ci_trans_stmt` directly. Done.

**Step 2: Build basic blocks.**

Partition the function body into basic blocks. A new block starts:
- At the function entry
- At every label
- After every goto
- After every conditional branch
- After every return

Each block has:
- An ID (integer, used as state value)
- A list of statements
- A terminator (goto, conditional branch, return, or fallthrough
  to next block)

```
type BasicBlock {
    id: i32,
    label: str,          // "" if unlabeled
    stmts: List[Cursor],  // statement cursors in this block
    terminator: Terminator,
}

type Terminator =
    | Goto(target_label: str)
    | CondGoto(cond: Cursor, true_label: str, false_label: str)
    | Return(value: Option[Cursor])
    | Fallthrough(next_id: i32)
    | Break
    | Continue
    | Switch(cond: Cursor, cases: List[(i64, str)])
```

**Step 3: Build a stackify graph.**

Each basic block becomes a graph node. The function entry block is
the graph entry. C labels, structured joins, loop headers, switch
case entries, and branch targets are explicit nodes. `goto LABEL`
is a branch edge to the label node; `if`, loops, switch cases,
`break`, `continue`, and `return` become explicit graph
terminators.

Switch lowering uses equality-test condition chains in the CFG so
arbitrary case values, fallthrough, `default`, and labels inside
switch bodies keep their C semantics.

**Step 4: Stackify and emit labeled control flow.**

Run `std.cfg.stackify.stackify_graph` on the CFG. The emitter turns
stackify blocks into labeled `with` blocks and stackify loops into
labeled `while true` loops. Branches become `break 'L` or
`continue 'L`, depending on the resolved target frame.

```
fn translated_function(...) {
    // local declarations hoisted here (all vars from all blocks)
    var result: i32 = 0
    '__ci_s_10 {
        if cond {
            break '__ci_s_10
        } else {
            result = compute()
            break '__ci_s_10
        }
    }
    return result
}
```

**Step 5: Variable hoisting.**

C allows declaring variables inside blocks that are jumped over
by goto. In With, all locals in a goto-containing function must
be hoisted to the function's top scope and zero-initialized.

Walk all DeclStmt nodes in the function, collect their names and
types, emit `var name: type = default` at the top of the function,
and emit initializer assignments at the original declaration sites.

### Handling nested control flow inside goto functions

When a function uses goto, the CFG/stackify pipeline owns the
entire function body. This means if/else, while, for, switch, and
plain labels inside the function are all represented in the CFG
before structured control flow is recovered.

This is intentional. The stackify lowering correctly handles:
- Goto into a loop body
- Goto out of a loop body
- Goto into an if branch
- Goto between switch cases
- Reducible cyclic control flow

For functions **without** goto, the existing structured translator
produces natural if/while/for/match code.

If stackify rejects a CFG as irreducible, migration fails loudly
with a diagnostic naming the function and source location. There is
no state-machine fallback.

### Optimization: structured subregions

Most C functions with goto use it only for error cleanup. The
function might be 200 lines with 3 gotos all jumping to a cleanup
block at the end. Stackify often recovers this as one labeled block
around the cleanup region.

**Optimization:** Identify the smallest subregion of the function
that contains all gotos and their targets. Only that subregion
goes through the CFG/stackify path. Surrounding structured code can
translate normally.

This is a nice-to-have optimization. The correct baseline is:
if any goto exists, build and stackify the whole function CFG.
Optimize later.

---

## Switch Fallthrough

C switch statements have implicit fallthrough. The current
translator (`ci_trans_switch_body`) loses fallthrough semantics.

### Fix

Detect whether any case in the switch relies on fallthrough
(case body does not end with break/return/goto/continue).

**No fallthrough:** Emit `match` expression (current behavior, correct).

**With fallthrough:** Emit an explicit condition chain that preserves
case entry and fallthrough:

```
// C:
switch (x) {
    case 1: a(); // fallthrough
    case 2: b(); break;
    case 3: c(); break;
}

// With:
var __sw: i32 = -1
if x == 1: __sw = 0
else if x == 2: __sw = 1
else if x == 3: __sw = 2

if __sw <= 0:
    a()
if __sw <= 1:
    b()
if __sw == 2:
    c()
```

For simple cascading fallthrough (the common case), cascading
`if __sw <= N` produces correct behavior. For complex fallthrough
patterns in goto-containing functions, the surrounding CFG/stackify
pipeline preserves the exact edges.

---

## Variable Hoisting for Goto Functions

C allows:
```c
goto skip;
int x = 10;
skip:
printf("%d", x);  // undefined in C, but compilers allow it
```

In the CFG/stackify transform, all local variables must be hoisted
to the top of the function and zero-initialized:

```
fn f():
    var x: i32 = 0    // hoisted, zero-init
    'skip_block:
        print(f"{x}")
        return
```

### Collecting declarations

Walk the entire function AST recursively. For every VarDecl:
1. Record name, type, and whether it has an initializer
2. In the CFG path, split the declaration: `var name: type = default`
   at the top, and the initializer assignment `name = init_expr` at the
   original location

---

## Type Ordering

C allows forward references between types (via pointers). With
requires types to be defined before use (except through pointers).

### Algorithm

1. Collect all struct/union/enum/typedef declarations
2. Build a dependency graph: type A depends on type B if A has a
   field of type B (not pointer to B — pointers are always OK)
3. Topological sort
4. Emit declarations in dependency order
5. For cycles (mutual struct references via value, rare but legal
   in C via pointers): break the cycle by emitting an opaque
   forward declaration

---

## Arrays (D119)

A C array becomes what a With programmer writes for it, decided by what
the C program can do with it:

- **A local or file-scope array becomes a `List`.** An initialized table
  `int t[4] = {1, 2, 3, 4}` is `let t = [1, 2, 3, 4]`; an uninitialized
  buffer `char buf[256]` is a 256-element zero fill, never a capacity (a
  capacity is length 0, and `buf[10]` would panic). C cannot assign such
  an array or pass it by value — it decays to a pointer — so nothing it
  does needs the elements inline. The length is carried, so
  `sizeof(t) / sizeof(t[0])` becomes `t.len()`. A two-dimensional local
  `int a[4][4]` is `List[[i32; 4]]`: its rows are inline values and the
  whole is contiguous.
- **A struct or union field stays `[T; N]`** (`[T; M, N]` for C's `T f[M][N]`: the same dimensions in the same order).
  Migrated C treats structs as bytes — `memcpy(&a, &b, sizeof a)`,
  `memset(&s, 0, sizeof s)`, `fwrite(&rec, sizeof rec, 1, f)` — and struct
  assignment copies the array inline. A `List` field would copy a header
  and share a buffer.
- **An array whose address goes to C** (`fread(buf, 1, sizeof buf, f)`)
  passes the list's data pointer and its length, not the list.
- Elements are typed by the array's element type (§4.3c), never cast one
  by one, and a fixed array is spelled `[T; N]`.

The first rule depends on the guaranteed no-heap lowering of §4.3c: the
migrator emits a `List` for local and file-scope arrays only once that
lowering holds, and each corpus is benchmarked against its C before and
after the switch. The lowering held on 2026-10-12
(`test/debug_alloc/da_d119_literal_no_heap.with`), and the migrator emits the
`List` since then: `tools/corpus_bench.with` is the benchmark, and its before
and after numbers are recorded with D119 in the decision log. An array
whose element has no zero spelling (a record the migration does not lay
out) stays `[T; N]`, since an uninitialized C buffer of it has no fill.

---

## Multi-File Translation

A C project has multiple `.c` files that share headers.

### Strategy

1. Parse each `.c` file independently with libclang (libclang
   resolves includes automatically)
2. Each `.c` file becomes one `.with` file
3. Shared declarations (from headers) are emitted in a common
   module (`_types.with` or similar) and imported by each file
4. Deduplication: track which names have been emitted across files
   (the `with_cimport_is_name_emitted` / `mark_name_emitted`
   mechanism already exists)

### Linking

The migrated With code still needs to link against any C
libraries the original code used. Emit a `c_import` block at
the top of each file for the external dependencies:

```
// Auto-generated: external C dependencies
c_import("<stdlib.h>")
c_import("<string.h>")
```

Or, for a self-contained translation (no external C deps),
the migrated code is pure With and links normally.

---

## Macro Translation

### Object-like macros (constants)

Already handled: `#define FOO 42` → `let FOO: i32 = 42`.

### Simple function-like macros

Already handled: `#define MAX(a,b) ((a)>(b)?(a):(b))` →
generic function.

### Complex macros

For macros that can't be translated (variadic, token paste,
stringification, multi-statement):

**Strategy:** Expand the macro at every call site. libclang's
preprocessor does this — the AST already contains the expanded
code. The macro definition itself is dropped, and every use
site sees the expanded inline code.

This changes the source structure but preserves behavior
exactly. The original macro name can be emitted as a comment:

```
// was: PCRE2_SPTR16 (macro expanded inline)
let ptr: *const u16 = ...
```

---

## Unsafe Wrapping

All pointer dereferences, raw pointer indexing, and raw memory
access operations are wrapped in `unsafe`:

```c
// C
*ptr = 42;
ptr[i] = x;
ptr++;
```

```
// With
unsafe { *ptr = 42 }
unsafe { ptr[i] = x }
ptr = ptr + 1
```

The `unsafe` blocks are intentionally granular (one per
operation) to make later cleanup easy: a human can review
each `unsafe` and decide whether to replace it with safe
code (slice indexing, references, etc.).

---

## PCRE2-Specific Considerations

PCRE2 is the target use case. ~70K lines of C.

### What works out of the box

- Struct definitions (pcre2_real_code, pcre2_real_match_data, etc.)
- Function signatures (all 200+ API functions)
- Integer/string constants (#define PCRE2_*)
- The compile phase (pcre2_compile.c) — heavy switch/if logic,
  minimal goto
- Unicode tables (pcre2_tables.c) — large constant arrays
- Utility functions (pcre2_string_utils.c, etc.)

### What needs CFG stackification

- **pcre2_match.c** (~3K lines) — the interpretive match engine.
  Uses goto for backtracking. The CFG/stackify transform handles
  reducible control-flow regions mechanically, emitting labeled
  blocks and loops.

- **pcre2_dfa_match.c** (~3.5K lines) — the DFA match engine.
  Also uses goto for state transitions. Same treatment. Any
  irreducible region is reported as an untranslatable function with
  a stackify diagnostic instead of a fallback body.

### What to skip

- **pcre2_jit_compile.c** — the sljit JIT compiler. This
  generates machine code at runtime. It should be excluded from
  migration and linked as a C object, or dropped entirely (the
  interpreter is sufficient).

- **pcre2test.c** — the test harness. This is migrated too, and
  tests the migrated library through the same With module imports
  that stdlib users exercise.

### Memory allocator

Migrated code allocates from the runtime's allocator: a call of
`malloc`, `calloc`, `realloc` or `free` is rewritten to it, so a
block one migrated function allocates another can free. Memory a
libc function allocates itself (`strdup`, `getline`, `asprintf`,
`realpath` with a null buffer) comes from the same allocator. One
of the four named as a function value names a function with C's
signature over the same allocator.

### API preservation

PCRE2's public API is all `pcre2_*` functions. For stdlib
integration these are regular With module functions; external C ABI
exports are optional and separate from the migrated `pcre2test`
validation path.

---

## Correctness Guarantee

### How we ensure the output is correct

1. **Semantic preservation by construction.** Every C construct
   maps to a With construct with identical runtime behavior.
   Pointer arithmetic stays as pointer arithmetic in safe code.
   Raw pointer access stays visibly wrapped in `unsafe`. Integer
   overflow stays as wrapping arithmetic (`+%`). Casts stay as
   explicit `as` casts.

2. **No behavior changes.** The translator does not "improve"
   the code. It does not replace `malloc` with safe allocation.
   It does not replace pointer arithmetic with slice indexing.
   It does not add bounds checks. The migrated code does exactly
   what the C code did, bit for bit.

3. **CFG stackification is explicit.** The migrator builds a CFG
   from the C AST, preserving C labels, branch targets, loop
   headers, switch case entries, fallthrough, `break`, `continue`,
   and `return`. `std.cfg.stackify` then recovers structured
   labeled blocks and loops. If the CFG cannot be stackified, the
   migration fails non-zero instead of emitting a placeholder or
   state-machine fallback.

4. **Test with the original test suite.** The migrated code
   exposes the same C ABI (via `@[c_export]`). The original
   test harness links against it and runs unchanged. If the
   tests pass, the migration is correct.

### What could go wrong

| Risk | Mitigation |
|---|---|
| libclang parse failure (invalid C) | Reject with error. Only valid C is translated. |
| Undefined behavior in C source | Preserved identically — UB in C stays UB in With. |
| Platform-specific types (sizeof long) | Use same platform types as the C compiler (already handled by c_type aliases). |
| Inline assembly | Emit as `comptime_error("inline asm")`. The JIT files are excluded anyway. |
| Computed goto (`goto *ptr`) | Reject with an unsupported-construct diagnostic. |
| `setjmp`/`longjmp` | Emit as `c_import` extern calls. They still work — they're just C library functions. |
| Volatile access | Emit as `unsafe` volatile read/write intrinsics. |
| Bit-fields | Existing handling: demote struct to opaque. Access via C helper functions. |

---

## Output Format

### Single file (`foo.c` → `foo.with`)

```
// Generated by: with migrate foo.c
// Source: foo.c (1234 lines, 5 gotos eliminated, 42 unsafe blocks)

c_import("<stdlib.h>")
c_import("<string.h>")

// ── Types ──────────────────────────────────────────────

type FooContext {
    buffer: *mut u8,
    length: i32,
    flags: u32,
}

// ── Functions ──────────────────────────────────────────

@[c_export("foo_create")]
fn foo_create(size: i32) -> *mut FooContext:
    let ctx = unsafe { malloc(sizeof[FooContext]()) as *mut FooContext }
    if ctx == null:
        return null
    unsafe { (*ctx).buffer = malloc(size as u64) as *mut u8 }
    unsafe { (*ctx).length = size }
    unsafe { (*ctx).flags = 0 }
    ctx

@[c_export("foo_process")]
fn foo_process(ctx: *mut FooContext, data: *const u8, len: i32) -> i32:
    // [stackified CFG translation — original used goto for error cleanup]
    var result: i32 = 0
    'cleanup:
        if ctx == null:
            result = -1
            break 'cleanup
        // ... normal processing ...
        result = 1
        break 'cleanup
    result
```

### Statistics output (`--stats`)

```
with migrate pcre2/src/ --prefer-brace --stats

pcre2_compile.c   → pcre2_compile.with   2847 lines  0 gotos  123 unsafe
pcre2_match.c     → pcre2_match.with     3012 lines  47 gotos  456 unsafe
pcre2_dfa_match.c → pcre2_dfa_match.with 3521 lines  31 gotos  389 unsafe
pcre2_tables.c    → pcre2_tables.with     892 lines  0 gotos    0 unsafe
...
total: 23 files, 31847 lines, 78 gotos eliminated, 2341 unsafe blocks
```

---

## Implementation Plan

### Step 1: File-level driver

Create `src/MigrateC.with`. Read a `.c` file, pass to libclang,
iterate all declarations, call existing translators.

**Key difference from CImport.with:** CImport skips non-inline
function bodies and emits `extern fn`. MigrateC translates
every function body.

Reuse: `ci_translate_struct`, `ci_translate_enum`,
`ci_translate_typedef`, `ci_translate_var`,
`ci_trans_expr`, `ci_trans_stmt`, `ci_trans_bool_expr`,
`ci_try_translate_fn_body`, scope tracking, name collision
resolution — all from CImport.with.

**Done when:** `with migrate hello.c` produces a compilable
`hello.with` for a trivial C program.

### Step 2: Goto detection and basic block construction

Add `ci_function_has_goto(session, cursor) -> bool` — walk AST,
return true if any GotoStmt (kind 232) is found.

Add `ci_build_basic_blocks(session, cursor) -> List[BasicBlock]`:
- Walk the CompoundStmt
- Split at labels and gotos
- Record terminators

**Done when:** Can identify which functions need CFG stackification
and build their block graph.

### Step 3: Stackify goto CFGs

Add `ci_trans_goto_function(session, cursor, indent, scope) -> str`:
- Build basic blocks
- Hoist all variable declarations
- Run `std.cfg.stackify.stackify_graph`
- Emit labeled blocks/loops with labeled `break`/`continue`

**Done when:** A function with gotos translates to a compilable
stackified body. Test with a C function that has forward goto,
backward goto, cleanup goto, and an irreducible CFG rejection case.

### Step 4: Switch fallthrough fix

Replace `ci_trans_switch_body` for fallthrough cases. Use the
cascading `if __sw <= N` approach for simple fallthrough, full
state variable for complex fallthrough.

**Done when:** `switch` with fallthrough produces correct output.
Test with Duff's device.

### Step 5: Variable hoisting

For goto-containing functions, walk all VarDecl nodes, collect
to top of function, emit zero-initialized `var` declarations
before the stackified body.

**Done when:** Functions with goto that declare variables in
inner blocks compile correctly.

### Step 6: Type ordering

Topological sort of struct/typedef definitions. Break cycles
with opaque forward declarations.

**Done when:** Structs with mutual pointer references emit in
correct order.

### Step 7: Multi-file and directory mode

Walk directory, process each `.c` file independently. Track
emitted names across files for deduplication. Emit shared
types in a common file.

**Done when:** `with migrate pcre2/src/ -o lib/std/regex/ --prefer-brace`
processes all files.

### Step 8: `@[c_export]` for API functions

Detect which functions are "public" (non-static, declared in a
header). Add `@[c_export("original_name")]` so the migrated
library maintains C ABI compatibility.

**Done when:** C test programs can link against the migrated With
library without changes.

### Step 9: CLI polish

Three modes (write/check/diff), `-o` flag, `-I`/`-D` flags,
`--stats`, `--config`.

**Done when:** CLI matches the usage section of this spec.

### Step 10: PCRE2 migration

The proof of the pudding.

1. Clone PCRE2 to `.reference/pcre2/`
2. `with migrate .reference/pcre2/src/ -o lib/std/pcre2/ --prefer-brace`
3. Build: `with build` (the migrated files must compile)
4. Link pcre2test against the migrated library
5. Run PCRE2's test suite
6. Fix any translation bugs found
7. Iterate until all tests pass

**Done when:** `pcre2test` passes against the With-compiled PCRE2.
