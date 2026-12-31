# The With Programming Language — Specification v7.118

**Author:** Eric Hartford
**Status:** Reference specification for prototype implementation
**D22 authority:** `docs/meetings/d22-Eric-Ruling.md` is Eric's canonical and complete
D22 ruling. This specification records its normative language, but cannot
amend, narrow, or override it. Any D22 omission or conflict here is a
specification defect to repair in favor of the ruling.
**D22 implementation status: implemented (2026-10-18).** The D22 rules are
normative, and the compiler conforms to them.

**Changelog v7.118** — [D301](../meetings/2026-12-31-D301-literals-at-a-distinct-demand.md),
ruled by Eric 2026-12-31 (extends D153 and D284).
[§4.5](004_types.md#45-distinct-types): any literal (string, bool, numeric,
or shape brace literal) whose underlying type matches a demanded distinct
type takes that distinct type directly without an explicit `as` cast; an
already-typed value still crosses the wrapper boundary only by explicit `as`.
Implemented.

**Changelog v7.117** — [D281](../meetings/2026-12-11-D281-what-as-converts.md),
ruled by Eric 2026-12-11, §4.2.6 words blessed 2026-12-31 (#3910).
[§4.2.6](004_types.md#426-implicit-widening): exhaustive allow-list of
conversions performed by `as` (`ptr as Box[T]` requires `unsafe`, `Box[T]`
gives up its cell via `into_raw()`, `bool`/number casts, payloadless enum
casts, `str` to raw pointer, `&T` to `&dyn Trait`, and refusal of
value-to-own-address/view casts). Implemented (#3915).

**Changelog v7.116** — [D299](../meetings/2026-12-28-D299-a-cell-is-always-an-implicit-main.md),
ruled by Eric 2026-12-28.
[§29.15](029_lexical-and-binding-rules.md#2915-scripts-top-level-statements):
an interactive submission is always the body of an implicit main, and
declaring `fn main` in one is an error. Not yet implemented.

**Changelog v7.115** — [D298](../meetings/2026-12-28-D298-handing-a-value-on-is-not-a-move.md),
ruled and blessed by Eric 2026-12-28.
[§2.2](002_ownership.md#22-move-semantics): an expression that hands a value
on does not move the binding that holds it; what uses the result does, if it
takes ownership. [§14.6](014_concurrency.md#146-async-blocks): an `async:`
block takes ownership of the value its body ends in. Not yet implemented.

**Changelog v7.114** — [D297](../meetings/2026-12-27-D297-main-does-not-move-a-named-binding.md),
ruled by Eric 2026-12-27.
[§29.15](029_lexical-and-binding-rules.md#2915-scripts-top-level-statements):
main does not move a top-level binding that a function in the file names.
Not yet implemented.

**Changelog v7.113** — [D296](../meetings/2026-12-27-D296-a-change-invalidates-code-never-data.md),
ruled and blessed by Eric 2026-12-27.
[§29.15](029_lexical-and-binding-rules.md#2915-scripts-top-level-statements):
an interactive submission is not refused for what earlier code uses; earlier
code that can no longer work stops at run time and names the submission to run
again; a replaced value lives until a suspended task or generator is done with
it; `with run` may refuse at compile time what a session allows; that stop, in
a destructor during unwinding, does not terminate the kernel (an exception to
§10.10). Not yet implemented.

**Changelog v7.112** — [D293](../meetings/2026-12-25-D293-a-declaration-without-a-value.md),
delegated under D237, 2026-12-25 (#4040). [§29.8a](029_lexical-and-binding-rules.md#298a-a-declaration-without-a-value):
a variable declared without a value holds zero when zero is a value of its
type; otherwise it has no value until it is assigned, a read before that is
an error, and its first assignment destroys nothing. A global of such a type
is declared with a value. Implemented.

**Changelog v7.111** — [D288](../meetings/2026-12-22-D288-comments.md),
blessed by Eric 2026-12-22. [§29.16](029_lexical-and-binding-rules.md#2916-comments)
defines a comment: `//` to the end of its line, no block comment, and which
comments a tool reads; every other comment is prose. Implemented.

**Changelog v7.110** — [D286](../meetings/2026-12-14-D286-interactive-session-semantics.md),
blessed by Eric 2026-12-14. [§29.15](029_lexical-and-binding-rules.md#2915-scripts-top-level-statements),
[§29.8](029_lexical-and-binding-rules.md#298-no-shadowing),
[§9.1](009_functions.md#91-functions), [§9.1c](009_functions.md#91c-global-declarations),
and [§9.3a](009_functions.md#93a-methods-as-values) specify interactive-session
persistent frame locals, cross-submission rebinding, the one-way script
guarantee, and same-ABI versioned calls. Not yet implemented (#3994, #3995,
#3996).

**Changelog v7.109** — [D285](../meetings/2026-12-13-D285-session-unwinding.md),
ruled 2026-12-13. [§10.10](010_errors.md#1010-structured-session-unwinding)
specifies stack-local session unwinding, normal-exit cleanup panics, and
double-panic termination. [§18.5c](../toolchain/bundles-and-interfaces.md#session-admission)
specifies session admission of With bundles. Implementation and GATE-A-4
verification remain open.

**Changelog v7.108** — D284, structural types and JSON. Eric blessed
§§2.2, 4.3e, 4.5, 11.2, 11.4, 15.9 and 30 on 2026-12-12.

**Changelog v7.107:** D280 (the specification `docs/completed/product-loops-and-enum-iteration.md`, approved in review 2026-12-11; the words are drafted from it and are Eric's to amend). §4.4b (rewritten): the trait `Values`, one static method `values()` returning a slice of a constant table of a type's declared values; the compiler implements it for every enum without payloads, generic or not, and for `bool`, and a hand-written impl is refused; a type name in the iterable position of a clause means that call; a type parameter is iterated under the written bound; the per-loop list of D279 is replaced. §13.5: `else` belongs to `for` alone; a header takes no `if`; changing a collection during a loop follows the element binding. §13.5e: why only the first clause takes an index; a header continues after a comma. §13.6: one `if` after each clause; no `else`. §30: the clause grammar. Implemented.

**Changelog v7.106:** D279 (Eric's ruling of 2026-12-10; the words are drafted from it and are his to amend). §13.5e (new): product clauses: a `for` header lists several clauses and runs every combination as the nested loops would, and is one loop to `break`, `continue` and a label. §13.6: a comprehension takes product clauses, a later one by a comma or a second `for` with one meaning; `with fmt` writes the comma. §4.4b (new): the name of an enum without payloads, or of an alias of one, is in the iterable position of a clause the sequence of its values in declaration order; the order of a public enum's variants is part of its interface. §13.5 also states `else` on a `for`, which the compiler has had and the specification did not mention: its body runs when the loop's body never ran (ruled 2026-12-10, keeping what was built); on a product loop that is when it yielded no combination. §30: `FOR_STMT` takes clauses and an `else`. Implemented.

**Changelog v7.105:** D278 (delegated under D237, 2026-12-10; Eric approved the direction the same day). §15.8: a regular expression matches characters, never bytes, because a `str` is UTF-8 (D274): `.` and a class match one whole character, `\w`, `\d`, `\s`, `\b` and case-insensitive matching follow Unicode with `(?a)` as the ASCII spelling, a match and the step past an empty match fall on character boundaries, and a start offset inside a character is a panic. The `u` flag is retired and refused, with a rewrite in `with fix-ceremony`. A match the engine abandons is a panic, never "no match". The paragraph no longer cites a document outside the specification.

**Changelog v7.104:** Eric, 2026-12-10 (words approved the same day). §31.2: the section states the one subject the chapter specifies, C header imports; the table's four rows for subjects not yet specified (foreign ABI interfaces, inline assembly and hardware boundaries, migrated corpus functions, With code) leave the specification, as does the chapter's closing list of open items. The compiler refuses the retired `c contract` header, as it does `c facade`; the runtime's own contracts are spelled `contract`. A specification describes the language that exists.

**Changelog v7.103:** Eric, 2026-12-09 (words blessed the same day). toolchain/package-management.md: `with get` checks the host for the components of a `<name>/system` requirement before a source build, and when one is missing stops and names them, the install command and the option that builds without each; `with get --install-system-packages` runs the install. Implemented.

**Changelog v7.102:** D266 (Eric, 2026-12-03; extends D142, amends D168). §13.5, §9.6: implicit iteration applies to a method call on a sequence (`xs.map(f)` is `xs.iter().map(f)`), as it does to `for` and `|>`; the result is the iterator method's result with no implicit collection, own methods never fall back, and consuming/mutable traversal remain explicit. Implemented.

**Changelog v7.101:** D263 (Eric, 2026-11-29). §31, §29.11, §16.2b: the With Contract Language applies uniformly across boundaries where the developer states or redefines ownership, lifetimes, effects, threads, or state (C header imports, foreign ABIs, inline assembly, migrated corpora, and With code); block headers drop the unnecessary `c ` prefix and are spelled `contract name:`, `facts name:`, and `convention name.vN:` as contextual declaration words. Not yet implemented (compiler migration pending).

**Changelog v7.100:** D262 (delegated, D237). §9.5: a bare call that passes more arguments than any method of that name takes is not a call of the member; a pipeline's function is found from the piped value and is no bare use of a member. D260 is implemented (#727).

**Changelog v7.99:** D260 (delegated, D237; proposal `eliminate-self.md`, reviewed by Eric 2026-10-25). §9.5: in an instance method declared in the receiver's own package, the receiver's fields and methods are in scope by bare name; a parameter or local may have a member's name and is the bare name within its scope; a member that is also a declaration or explicit import of the method's module is an error at the use; a member shadows a prelude name silently (`builtins.name`); `self.` is the only spelling in an `extend` of another package's type. Supersedes D83's own-module boundary and its error on every collision. Not yet implemented.

**Changelog v7.98:** D242 (delegated, D237/D98; direction ruled in D235 item 9a, 2026-11-26, #3128). §16.2b.5, §31.5, §31.8.3: `ok CONST` on a variadic operation unconditionally presents `Result[T, E]` for `fills T` cases and `Result[Unit, E]` for all other listed cases, with MIR pair-flow reading `Result` branches (`?`, `match`, `if let`, `.is_ok()`, `.is_err()`, `.unwrap()`, `.expect()`); `present cases [stripping PREFIX]` presents each listed case (and implied userdata case) as a typed per-option method or function omitting the selector parameter. Implemented.

**Changelog v7.97:** D241 (delegated, D237/D98; direction ruled in D235, 2026-11-26, #3121). §16.2b.4, §31.5, §31.8.3: a direct-return pointer producer stating `consumes param N` for its own resource `R` requires `null status CONST` and presents `move fn <name>(...) -> Result[R, E]`, returning the consumed input intact in `FailedWithResource(status, resource: R)` in a good state on `NULL`. Implemented.

**Changelog v7.96:** D240 (delegated, D237/D98; direction ruled in D235, 2026-11-26, #3120). §16.2b.5: a retained variadic case may name `&R`, a shared borrow of a pointer-wrapping contract resource (for example `case CURLOPT_HTTPHEADER: &HeaderList retains by param 0 until curl_easy_reset`); the call passes the borrowed resource's representation, two handles may share the same resource, and while held the borrowed resource cannot be dropped, moved, or passed to a consuming or non-`preserves` operation. Implemented.

**Changelog v7.95:** D238 / Law 13 (Eric, 2026-11-26, #2519). §29.13: line width is not enforced by the compiler; `with fmt` defaults to 100 columns and is configurable (`--max-width N` and `[fmt] max_width` in `with.toml`, CLI overriding `with.toml`); a comment-free block body holding a single plain expression folds onto the header line when the folded line fits within the configured width, and an over-width inline single-expression body unfolds into a multi-line body (preserving any trailing comment and staying idempotent). The formatter's specification and the D235 note revised to follow Law 13. Implemented.

**Changelog v7.94:** D239 (delegated, D237/D98; 2026-11-26, #3629). §29.11: a reserved word may name a record field (`type: T`, `Ev { type: 3 }`, `Ev { type: t }`, `e.type`, `offsetof[Ev](type)`), with `:` deciding in declarations, literals and patterns and member position deciding after `.` and in `offsetof`; imported C fields keep their C names without a trailing underscore. Implemented.

**Changelog v7.93:** D216 (Eric, 2026-11-18; words blessed 2026-11-25). §16.2b.9a, new: polled messages. A `message` item states the function that fills a record, the tag field and each case; it presents an open sum and `Name.poll(…)`, iterated with `for`. A message with `release` takes the resource its producer receives `mut`; one whose producer receives none refuses a second running poll with a panic. Implemented.

**Changelog v7.92:** D235 (Eric, 2026-11-25; the words delegated, D98). §29.11: ten words that only open or modify a declaration are contextual (`c_import`, `dyn`, `ephemeral`, `extend`, `gen`, `global`, `module`, `opaque`, `union`, `where`), each a keyword only where its construct can begin; `spawn`, which has no construct, is not reserved (#3132). Implemented.

**Changelog v7.91:** D235 (Eric, 2026-11-25). §16.2b.11: a `param N fixed` clause may end with `since V`, the release its claim holds from; releases compare by dotted numeric parts, then trailing letters, with a `-prerelease` before the bare release; a project that pins an earlier release, or none, is refused; a release in no such form is refused. The name after `rename` may be a keyword. Implemented.

**Changelog v7.90:** D235 (Eric, 2026-11-25). §16.2b.5: a variadic case may state `fills T`, an out-pointer the callee writes without reading and does not keep; With passes a zeroed `T` and presents the value as the result under the function's `ok` contract (#3119; not yet implemented). §16.2b.11: on a producer, `param N fixed null` on a parameter that receives a resource states the absent parent, and a second presentation of a producer is itself a producer (D214's words; implemented).

**Changelog v7.89:** D234 (delegated, D98; 2026-11-24). §10.2: a `main` that declares `-> Result[T, E]` and returns an `Err` ends the program as `?` in main does (the error's `Debug` form on stderr, exit status 1, after the return's defers and drops); an `Ok` exits with status 0. It was accepted and its `Err` discarded (exit status 0), and a `Result` returned through a slot failed in code generation.

**Changelog v7.88:** D233 (Eric, 2026-11-23). §6.2: making a slot is a write of the collection it comes from. `slot`, `iter_place` and `get_disjoint` need a writable place, whether or not the slot is then written; the table states the receiver mode of `slot` and `get_disjoint`. Implemented for `List` and `SlotMap`.

**Changelog v7.87:** (Eric, 2026-11-22/23.) §16.2b.15, §31: a facts file states how its package is configured when built from source. `build define NAME[=value]` reaches the library's build only and must not change what the installed headers declare beyond `const` (checked by preprocessing each header with and without it); `define NAME[=value]` reaches the build and the program's import. Each is set explicitly and is part of a cached build's key; a library not built with a setting does not get the facts that cite it. zlib is built with `ZLIB_CONST`. Implemented.

**Changelog v7.86:** D231 amended (Eric, 2026-11-23). §16.2b.8: a callee outside the package does not write through the pointer when a facts file states `reads` for that parameter; the platform C library's facts file states it for the functions ISO C and POSIX specify as reading through a pointer. This replaces the sentence that named the C standard library, and the list of names the compiler carried for it. Implemented.

**Changelog v7.85:** D231 (Eric, 2026-11-22; #3173). §16.2b.8, §31: `buffer field P remaining field N reads`. C only reads through `P`, so the slice is `[]u8` though the header does not declare `P` const. From a facts file it takes effect only where it was checked against the package's source and passed: the pointer is followed through copies, casts, arithmetic and the package's own functions; a C standard library function taking it as a pointer to const is trusted; anything else leaves it undecided and not applied, and the report says what stopped the check. Implemented.

**Changelog v7.84:** D213 (Eric, 2026-11-22; from libcurl 8.23.0's `setopt.c`, `http2.c` and `vdns/doh.c`). §16.2b.15: two more stores fit the role `callback`: the same field of another record of the same type, and the next variadic argument read under `case K` of a switch on the selector, at the field's type, when the list and the selector arrive unchanged from every public function that reaches it, each such function's contract states case K as a callback, and every call from inside the package with selector K passes null or the same field of another record. Not yet implemented.

**Changelog v7.83:** D213 (Eric, ruled 2026-11-18, amended 2026-11-22). §16.2b.15, §31: the field role `callback`. The field holds only callbacks the program registered through a presented operation; a call through it lends its arguments. The stores that fit are a null store, the setter's named callback parameter and a whole-record copy; a package function stored there contradicts the role, and any other store leaves the field undecided. The thread of a call through it is what the setters' `callback_thread` clauses state. Implemented.

**Changelog v7.82:** (Eric, 2026-11-22.) §9.7: in `name @ pattern` the name binds the subject and the names inside the pattern observe it (#3543; a move of the name while an inner name is in scope is refused). §31.8: the row for a fixed parameter names the three values §16.2b.11 allows. No words were needed for a pipeline over a field as a function's last line: §2.2 already refuses the implicit field move, and the compiler now does. Implemented.

**Changelog v7.81:** #3521 (Eric, 2026-11-21). §16.2b.15: `use contracts.<name>` and a `c_import` of the library's header see the same types, functions, constants and globals; the sentence listed only types and functions, and through the contract route only the modeled resource was visible. Implemented.

**Changelog v7.80:** #3173 (Eric, 2026-11-21; words blessed the same day). §31: a fixed argument is a literal, a constant the header defines, or `sizeof` of a type the header declares (`fixed_value`). §16.2b.11 says what each must be: a constant is a value of the parameter's type, and a size fits the integer parameter that receives it. Implemented, with an in-place initializer taking fixed arguments (zlib's `inflateInit_` passes `ZLIB_VERSION` and `sizeof(z_stream)`).

**Changelog v7.79:** (Eric, 2026-11-21.) §18.1: a file named on the command line is With source whatever its name; where the toolchain finds source files itself, it finds files with the extension `.with` (status note: `.w` is still found while the extension changes). §17.1 (D227): the package rule does not apply to evaluation in the capability-bearing mode, of a build file or a tool; the sentence that exempted only the build and compiler APIs is replaced.

**Changelog v7.78:** D227 (Eric, 2026-11-21; words blessed the same day). §17.1: a compile-time call that crosses a package boundary reaches only a `comptime fn`, transitively; the runtime's target queries are `comptime fn`s the compiler answers; reflection on a type and the build and compiler APIs are outside the rule. §18.5c (D39 amended): a `comptime fn` crosses a bundle boundary with its body and the bodies of the functions of its package it reaches. Implemented for calls of functions and methods; status notes say what is not yet.

**Changelog v7.77:** #3173 (Eric, 2026-11-21; rulings A to E, words blessed the same day). §31: a status after `ok` is a constant's name or an integer literal (`status_value`); a resource may state several `init` clauses, each a constructor, and `init f(self), ok K` states that initializer's own success status. §16.2b.3: what the proof of a drafted in-place resource is, including a failed allocation and the init's `ok`. §16.2b.15: a facts file may state an in-place resource. Implemented: the grammar, several initializers, and the facts-file form. Not yet: the draft's proof, and checking a stated pair against it.

**Changelog v7.76:** #3177 (Eric, 2026-11-20). §31: `abandon f(param N)` names the parameter that receives the resource, as `drop` and `destroys` do (D209); the grammar's `destruction` production, the `abandon f` row and verification rule 2 say so. Implemented.

**Changelog v7.75:** D215 (Eric, 2026-11-18; words blessed 2026-11-20). §16.2b.11: a described function's imported name means its modeled operation for every representation; a function more than one resource names as its drop or destroyer consumes whichever of those resources it is given; a function whose resource parameter is `void *` keeps its raw meaning. §31: the raw declaration of an imported function is spelled `c.name` and a call of it requires `unsafe`. Implemented, with the limits the §16.2b.11 status note lists.

**Changelog v7.74:** D214 (Eric, 2026-11-18; words blessed 2026-11-20). §16.2b.11: a producer has one home, chosen by `of`; one that receives a resource is that resource's method unless its fn item states `of` the produced type, and then no method is generated on the resource it receives. Implemented. The second half of D214 (`param N fixed null` on a resource parameter as a second constructor) is NOT yet implemented.

**Changelog v7.73:** D223 (Eric, 2026-11-19). §9.3a: a method may not have the name of a variant of its own enum; where a name has an observing and a taking form, `Type.name` is the observing one unless a function type is expected whose first parameter is taken by value. Both implemented.

**Changelog v7.72:** D223 (Eric, 2026-11-19). §9.3a (new): methods as values. `Type.method` names the method as a function value whose first parameter is the receiver in the method's own mode (`&T`, `mut T`, `T`); a method with no receiver has none; found and visibility-checked as for a call; `x.method` without a call is not a value. Implemented, compiler-implemented methods (`List[i32].len`) included.

**Changelog v7.71:** D218 (Eric, 2026-11-19). §3.2: a closure passed in the same call may not capture a view of any place that overlaps a `mut` receiver or `mut` argument, for reading or writing; a callee that brackets work on it passes it to the closure. Implemented (a writing capture was already refused; a reading one is now). Another field of the same variable than the one the call holds does not overlap. No program in the tree was affected.

**Changelog v7.70:** D218 (Eric, 2026-11-19). §9.3: a closure checked against a function type with a `mut` parameter receives that parameter as `mut`; the literal need not repeat it. Implemented, with the literal's own spelling `(mut b: T) => …`. Still NOT implemented from D218: an unbound `mut fn` as a value, and the §3.2 capture rule.

**Changelog v7.69:** D218 (Eric, 2026-11-19). §3.8a: a function type states the mode, `fn(mut T) -> R`; it is a different type from `fn(T) -> R` and neither converts to the other; a call through such a value follows the direct call's rules; a C function pointer type has no `mut` parameter. Implemented for named functions as values; a closure checked against such a type (§9.3) and the §3.2 capture rule are NOT yet implemented.

**Changelog v7.68:** #958 (delegated, D222). §18.5b.3: operands after `-n` or `-p` code are input files, read in order in place of stdin; `filename` and `fnr` are bound; `-i` with `-p` writes each file back through a sibling and a rename. Implemented.

**Changelog v7.67:** #823 (delegated, D221). §9.7: the alternatives of an or-pattern may bind names: every alternative binds the same names with one type, and the arm sees one binding per name, made by the alternative that matched; the arm means what it means written once per alternative. Implemented, a list pattern that takes elements inside an alternative included (#3459).

**Changelog v7.66:** #690 (D220, Eric's words). §9.1: a parameter is an immutable binding; assigning to it is an error, `var x = x` is the working copy and `mut x: T` changes the caller's variable. §29.8: the consuming rebind applies to a parameter, and a read of a value with no destructor in the initializer ends the old binding as a move would; the rebind is refused while a view of the old binding is live. Implemented.

**Changelog v7.65:** #957 (delegated, D217). §18.5b: beside `-n` or `-p`, `-e` code before the first loop part runs once before the loop and `-e` code after the last runs once after it; `-e` between two loop parts is an error; `last` is bound to whether the current line is the final one. A `var` in `-n` code stays per line. Implemented.

**Changelog v7.64:** #2261 (Eric, 2026-11-18). §4.2.6: the D183 lint is not issued when the declaration on the other side of the conversion was imported from C; the range check stays in every case. D108's `length param N` follow-on is recorded as not needed. Implemented.

**Changelog v7.63:** D210 (Eric, 2026-11-18; #3173). §16.2b.8, §31: `buffer field P remaining field N` pairs two fields of the record a lent resource wraps; the slice is stored before the call, the count read back and both fields cleared after it, and the operation returns a record of how much moved. The implementation lands with #3173's change.

**Changelog v7.62:** D208's derived words and D209 (Eric, 2026-11-18). §31 grammar: a domain's `written by` list and the contract-level `preserves domain D`; §16.2b.7: what `written by any` means, what the contract-level line says, and that the condition on a writer's call applies where some function returns a view; the `environ` and curl examples name their writers, and `curl_version()` is a view of its own static buffer. D209: `drop f(param N)` and `destroys f(param N)` name the parameter that receives the resource, the first when the parentheses are absent; `drop f(param N)` requires every other parameter fixed; `param p discarded` fixes an out-pointer as discarded. Both are implemented (D209 with #3177's change).

**Changelog v7.61:** #3178 (Eric, 2026-11-18). §16.2b.9, §31: `callback param N` describes a callback with no userdata parameter; the argument is a function or a closure that captures nothing, and a callback the library retains states `callback_thread`. Implemented with these words; the drafter writes the clause where the C body only calls the pointer or tests it for NULL.

**Changelog v7.60:** D208 (Eric, 2026-11-18). §16.2b.7: a process domain names the functions that rewrite it, `domain D process written by f, g` or `written by any`, and one that says neither is an error; functions not named preserve it; a call of a named writer is safe where every call of the domain's writers and of the functions returning views of it is provably on one thread and every linked contract says `runs no threads` or `preserves domain D`, and is raw otherwise. The compiler implements none of it yet: a process domain names no writers, and every function of its library invalidates its views unless it says `preserves`.

**Changelog v7.59:** D207 (Eric, 2026-11-18; amends D155). §16.1: `c_char` is a builtin integer type of its own on every target, one byte with the target's `char` signedness, never an alias of `i8` or `u8`; operations among `c_char` values behave as the target's `char`, and a conversion happens without `as` only when it keeps the value on every target. The compiler implements none of it yet: `c_char` is still an alias.

**Changelog v7.58:** D204 (Eric, 2026-11-14; amends D203). §15.5: text converts with `as`, `"42" as i32`, panicking on bad text; a type is not called with text and is not a pipeline stage; a base is given only to `text.parse(base: N)`. §4.2.6: text is the one cast that can fail, and every other cast is unchanged. The compiler implements none of it yet.

**Changelog v7.57:** D203 (Eric, 2026-11-14). §15.5 rewritten: `T(text)` and `text.parse()` are one conversion that differ only in what failure is; the whole text is the value; an integer is With's notation, or with `base: N` (2 through 36) digits of that base with no prefix read; floating-point text is decimal, with `inf`, `infinity` and `nan`; a failed call panics with `cannot parse T from "text"` and where the call is, and says overflow. §4.1a (new): `min` and `max` on every numeric type, `inf` and `nan` on the floating-point types. The compiler implements none of it yet.

**Changelog v7.56:** (Eric, 2026-11-14). §15.5 (new): a type that implements `Parse` is called with text, `i32("42")`, and the result is the type; text that spells no value of it is a panic naming the text and the type. `text.parse()` reports the failure as `Option[T]`, typed by the demand on its result, and takes no type argument. The compiler is non-compliant until it implements the call form.

**Changelog v7.55:** (Eric, 2026-11-14). §31.8.6: a global a `freed by`, `drop` or `destroys` clause names holds a function of one parameter, the pointer the resource wraps or the text to release; any other shape is an error, and an in-place or by-value resource names a function.

**Changelog v7.54:** (Eric, 2026-11-13). §16.1: code translated from an imported header calls the functions the header names; the allocator rewrite applies only to `with migrate`. §16.2b.15: `with get` writes what the source proves against a grant (`contract-proofs.txt`) beside the contract. §31.7: the proofs a stated contract is held against are the ones recorded for the package it describes; the mark names what is implemented. §31.9: a citation on an `fn` or `resource` line covers the clauses under it that carry none.

**Changelog v7.53:** (Eric, 2026-11-13). §31.4: a function a contract names, in an `fn` item or in a resource's `from`, `init`, `drop`, `destroys`, `abandon` or `freed by`, is described; the base rule does not apply to it, and it has the meaning the contract gives it.

**Changelog v7.52:** D202 (Eric, 2026-11-11). The keyword of a contract block is `contract`: `c contract name:`. `c facade` is refused, naming `with fix-contracts`, which respells it and `use facades.` (§18.5, new line). A fetched package's contract is `contract.w` with `contract-report.txt` and `contract.json`; a project's own are under `contracts/` and are used as `contracts.<name>`; `with migrate --contract` draws one. The examples and guides are respelled.

**Changelog v7.51:** (Eric, 2026-11-12). §29.11: `error` is contextual; before a name it opens an error declaration or states a contract's error type, and elsewhere it is an ordinary identifier (#3131). §4.3c rule 1: a private module-level binding of an empty literal takes its demands from its own module, and a `pub` binding states its type (#3194).

**Changelog v7.50:** D201 (Eric, 2026-11-11). §31, new: the With Contract Language, the chapter that specifies contracts: its grammar, what each clause means and whether it grants, where each fact comes from, precedence and the override, claims, verification and run-time checks. It rules where it differs from §16.2b, which opens with the list of those places and of its subsections that remain. Adopted with it and not yet implemented, each marked in the chapter: no default grants (`runs no threads`, `callback_thread registering`); `override`; a pointer return is inert; the resource owns its destroyers; `from f, nonnull`; proven invalidators; a destroyer named through a function-pointer global; a result drawn for a prebuilt binary is evidence, not proof.

**Changelog v7.49:** D200 (Eric, 2026-11-11). §16.2b.7: established domains. A facade states the calls that establish and end a domain; an operation that `requires domain D` is checked when it is called; establishing an established domain and ending a domain with a live resource of it are contract failures naming the call; a resource that `requires domain D` is a resource of `D`. `with-build.md`: `--target wasm32` needs no sysroot (#2981).

**Changelog v7.48:** D198 Amendment 6 (Eric, 2026-11-11). §16.2b.4: a by-value producer states the field whose NULL means nothing was produced, checked when the call returns: `nullable field F` presents `Option[R]`; `nonnull field F` presents `R`, and a NULL there is a contract failure naming the function. `F` may be a path.
**Changelog v7.47:** D198 Amendment 5 (Eric, 2026-11-11, #3220, #3237). §16.3: an imported C global follows §9.1 rule 3, with one difference: C may write it; it is safe to access when every call into the library that declares it and every access to its globals is provably on one thread, or the header declares it `const` or thread-local; a library whose facade says `runs threads` has no such proof.
**Changelog v7.46:** D198 Amendment 4 (Eric, 2026-11-10, #3173). §16.2b.3: the fields of a type a facade generates belong to its generated code; outside it the only one a program can name is `.repr`, and that needs `unsafe`.

**Changelog v7.45:** D198 Amendment 3 (Eric, 2026-11-10, #3173). §16.2b.3: a field of a by-value or in-place resource's record is read through the resource (`image.width`); fields are not assigned through it; the record itself is `.repr`, under the raw C rules; a field named like a presented operation, or `repr`, is a facade error; a pointer resource has no such reads.

**Changelog v7.44:** D198 amendments (Eric, 2026-11-10, #3173). §16.2b.5: a value record is flat, and each clause asserts the callee touches no memory but the record's own; "holds a pointer" is defined once, and a parameter passed by value whose type holds a pointer is a pointer parameter, raw unless a facade models that type; a by-value token's operations are what their imported names mean. §16.2b.15: a `c_import` of a header that resolves inside a fetched package applies that package's facade. §16.3, §19.2: assigning a C global whose type holds a pointer is raw; conversion to a function type from an integer, a pointer or another signature requires `unsafe`.

**Changelog v7.43:** D198 (Eric, 2026-11-09, #3173, #3206). §16.2b.5: value records — a pointer parameter to one complete record that is not a resource's representation is described by `reads param N` (presented as `&T`), `fills param N` (the operation's result; `T.zeroed()` is passed) or `updates param N` (a `mut` parameter); each asserts no retention of the pointer or of any pointer derived from it; with no clause the parameter stays raw, `const` included. §16.2b.11: how the three are presented. §16.2b.3: a draft proposes an in-place init and drop pair only from a proof over the library's source, never from names. §16.2b.15: a facts file may state the role of a function-pointer field (`allocator`, `reallocator`, `deallocator`, `context`), one field per line with its citation; a role is never drawn from a field's name. The compiler is NON-COMPLIANT until it implements them.

**Changelog v7.42:** D197 (delegated, 2026-11-09, #3072). §4.2.4: a shift count is any integer type; a signed count converts to `u32` with a range check as §4.2.6 converts a value at a narrower demand, so a negative count panics; an untyped literal count stays `u32`; D160's `u32` demand on a literal-typed local retires (the local is typed by its other uses and converts). The sentence "a signed right operand is a type error; callers must cast explicitly" is struck: the cast stated nothing about the shift (law 1), and the error only caught a logic mistake (law 11).

**Changelog v7.41:** D196 (Eric, 2026-11-08, #2372). §11.7: the per-process seed is the default hasher for every key type; a map or set keyed by integer IDs the program minted may name the unseeded `Minted` hasher as a type argument (`HashMap[K, V, Minted]`, `HashSet[T, Minted]`), a multiply-mix, refused over a non-integer key, never chosen by key type. A declared generic type now refuses a wrong argument count (`HashMap[i32, i32, i32]` was accepted and miscompiled).

**Changelog v7.40:** D195 (delegated, 2026-11-07, #3052). §14.3: a fiber-aware runtime operation is one whose declaration says it may suspend (`@[suspends]` on a std method, or the compiler's own declaration of a builtin); the compiler keeps no list of names. Implemented in the same change, with #2977 (concurrency evidence counts only where the program reaches it) and #2636 (`T.zeroed()` is a value, not the reset-on-move blank).

**Changelog v7.39:** D194 (Eric, 2026-11-07, #3010). §16.2b.5: a retained pointer case of a variadic contract (`case CONST: &CString retains by param N [length param CONST as T] [until <op>, …]`) is a borrow of caller-managed storage held under §16.2b.9's retained-borrow window; a pointer read to a separately set length is one presented operation over `&[u8]`; `str` in the slot is refused with its fix. §16.2b.9: several retentions per resource, each with its own release.

**Changelog v7.38:** two delegated rulings of 2026-11-06. §9.9: `..` and `..=` are a precedence level of their own, above `|>` and `??` and below `|`, so `0..n |> map(f)` pipes the range (D192, #3001). §15.4: `{x}` in an f-string displays a type with an `impl Display` through its `to_str`, as `print(x)` does; `:?` stays the Debug form, and a type with neither is still refused (D193, #3005). Both implemented in the same change.
**Changelog v7.37:** §9.6: a line that begins with `|>` (or `<|`, `??`) continues the expression whose line is indented no more than its own; at a `match`'s column it pipes the whole match (D191, Eric 2026-11-02). Implemented in the same change.
**Changelog v7.36:** §10.2: in `main` (`fn main:` or a script's implicit main) `?` on a `Result` needs no `Result` return; an `Err` it meets is written to stderr in its `Debug` form after `error: ` and the process exits with status 1 (D190, delegated). Implemented in the same change (#2935).
**Changelog v7.35:** seven rulings of 2026-11-02 (D183–D189). §4.2.6: an
integer where a narrower integer or the other signedness is demanded
converts with a range check, `as` is the wrap, a comptime value out of range
is an error, positions are `isize`, and the lint names the narrow
declaration (D183); the section's rationale is "`as` where two meanings
remain". §29.15: a script's top-level bindings are locals of the implicit main,
typed by their uses in main; a helper that names one captures it (D184,
amended the same day). §13.6/§13.6a: one comprehension family, the
bracket form over `Option`/`Result` yields an `Option`/`Result` of the
element, the `yield` expression form is retired, the statement form stays
(D185). §13.3: `skip(n)`/`skip_while`, and `zip`/`chain`/`zip_with` take
any iterable (D186). §16.2b.6: `returns borrow T from params N, M` (D187).
std.time: `Duration` is `i64` nanoseconds (D188). §14.11: no tuple-await
arity limit (D189). §14.6's example no longer writes `Ok(...)` or `String`.
**Changelog v7.34:** three modeled-C rulings for the facade proof engine,
2026-10-15 (D134). §16.2b.6: a borrowed value's origin is the argument's
origin, bound per call, one borrowed type for every origin; `detaches param
N` yields an owned, origin-dependent `R`. §16.2b.8: a facade-level `text
utf8` declaration, `text return bytes` per item, validated at the boundary
and a contract failure when violated.

**Changelog v7.33:** locals typed by their uses, 2026-10-10 (D128). §4.2.1: a
binding whose untyped integer literal typed it takes the type its demanding
uses in its function agree on; `isize` where none narrows; two demands
that differ are an error naming both; never changes a compiling program.
**Changelog v7.32:** slice demands and views of constants, 2026-10-09
(D126, D127). §4.3c: a slice demand supplies the element type to a literal
in argument position and views it; it demands no collection. §3.1: a view
of a constant is a view of an immutable static, materialized once at the
demanded type, with static lifetime; a mutable view of a constant is an
error.
**Changelog v7.31:** literal join arms and what a cast does, 2026-10-09
(D125). §4.2.1 rule 8: an untyped literal arm of an `if`, `match` or `??`,
or a literal return of a function whose return type is inferred, takes the
typed arms' type (a tuple of literals and an all-literal `if` too; beside a
view, the number's type); an all-literal join is typed by its outer context;
typed arms that disagree are an error. §4.2.1: exact constant evaluation has
no width limit. §4.2.6: integer casts keep the low two's-complement bits;
float to integer truncates and saturates, NaN gives 0; to a float, nearest
ties-to-even, overflow to ±infinity.
**Changelog v7.30:** a cast converts an untyped constant exactly,
2026-10-09 (D124). §4.2.1: an untyped constant expression is evaluated
exactly, with no width, until a context types it; a cast is such a context
(rule 7) and converts the exact value with the runtime cast's wrap and
truncate rule, never through `isize`; float constants follow the runtime
rule.
**Changelog v7.29:** `offsetof[T](field)`, 2026-10-07 (D109, delegated).
§16.12: a built-in generic function returning a field's byte offset in a
struct's layout for the compilation target, beside `sizeof` and
`alignof`; the field is named bare, never evaluated. The migrator spells
C's `offsetof(T, f)` with it instead of folding the host's number
(#2131).
**Changelog v7.28:** the width of a length, 2026-10-07 (D108). §18.6:
`len()`, `count()` and `position()` return `isize`, the signed
pointer-width integer; `Int` stays the fixed 64-bit alias. §4.2: `usize`
and `isize` are pointer-width, 32 bits on wasm32 (the previous sentence
predated that target).
**Changelog v7.27:** visibility, 2026-10-05 (D100). §18.3: a declaration
without `pub` is visible throughout its package, and `pub` means it leaves
the package (it was private to its file); the rule covers methods and
fields too. A module under an `internal` path segment is importable only
from inside its parent's tree. §18.4: a package is a directory with
`with.toml`; a file run outside one is its own package; the standard
library is one package.
**Changelog v7.26:** three rulings, 2026-10-05 (D97). §11.7: `std.TotalF64`
(and `TotalF32`) is a float key: NaN equals NaN and sorts last, `-0.0` equals
`0.0` (#2182). §11.8: derived `Ord` orders an enum's variants by
declaration, then their payloads; §10.1: `Option` is declared
`None | Some(T)`, so `None` sorts first. §16.2b.4: a facade may state one
error type for all of its fallible operations, `error SqliteError` (#2179).
**Changelog v7.25:** keys and maps, 2026-10-05 (D96). §11.7: a key is any
type whose `==` is structural and that holds no float; every key implements
`Key`; a type whose equality is about one part of its value states that
part as its key projection (`fn key()`), from which `==` and the hash both
follow; the hash is the compiler's, seeded per process; `Hash` is no longer
written or derived (§11.8). Collection operations: `HashMap` and `HashSet`
iterate in insertion order.
**Changelog v7.24:** five rulings, 2026-10-05 (D95). §29.6: `_` binds
nothing, so `let _ = x` moves a non-`Copy` `x` and drops it there (#2074).
§9.1b: a `pub const` may omit its type as a private one may; §4.2.1: a use
the value does not fit is an error at that use (#2101). §9.9: `??` has its
own level between the comparisons and `|>`, right-associative (#2142).
§11.8: a tuple, a fixed array, `Option` and `Result` implement `Clone`, `Eq`,
`Ord` and `Debug` when every element type does (`Hash` was in this list for a
day: v7.25, D96, retired it — it is never written or derived); a clone that
panics partway drops what it cloned (#2161).
**Changelog v7.23:** a collection literal's binding, 2026-10-05 (D93).
§4.3c rule 1: an annotation may name the collection without its arguments
(`let w: List = [1, 2, 3]`); a binding with no annotation takes its type
from its uses (a parameter, a typed place, a return, a method exactly one
collection has), element type included; a slice demand is met by the fixed
array; two demanded types are an error; an empty literal with no demand is
an error (#2144).
**Changelog v7.22:** modeled-C Amendment 3, 2026-10-04 (D92). §16.2b.4: an
fn item whose C function returns a status may state `ok`, with one
constant or several, and is then presented as a `Result`; a resource may
name the operation that describes its most recent failure (`message`),
and its operations' errors carry the text. §16.2b.11: an fn item may be
written more than once under distinct `rename`s.
**Changelog v7.21:** the target at compile time, 2026-10-04 (D91). §17.1a:
`Target` is a declared build input. §17.5: `Target.os` and `Target.arch`
are compile-time constants of `OsKind` and `ArchKind`; a per-target value
is an exhaustive `comptime match`; a branch not taken is parsed and not
compiled; `with check --target <t>` checks a program as target `t`
compiles it.
**Changelog v7.20:** what a literal already says, 2026-10-04 (D88, D89).
§4.2.1: a `const` without a type whose initializer is unsuffixed numeric
literals has no numeric type of its own; each use is typed as the
initializer would be there (#2096). §4.3: a field with a default may omit
its type; an unsuffixed numeric default takes the type its uses in the
module demand, the default type when none does, and two demands are an
error (#2097).
**Changelog v7.19:** implicit fills, 2026-10-03 (D87). §7.3a: an implicit
fill observes the binding and never consumes it; a non-Copy `implicit T`
is passed explicitly; `std.context` APIs take `implicit &Context`.
**Changelog v7.18:** #1930 answers and the `from` grammar, 2026-10-03
(D83 and D84 amendments). §9.5: a bare name that resolves to a receiver
field and to any other name in scope is an error at that use; a
destructuring binding is a local binding. §18.1: a module names itself
by the last segment of its module path, a qualifier only; a stem that is
not an identifier is sanitized. §18.2: every prelude function and bare
intrinsic is reachable as `builtins.name`. §21.1 rule 6: what a `from`
origin names, the union over several views, inference, and the bundle
boundary. §30: `FROM_CLAUSE`, `ORIGIN`.
**Changelog v7.17:** four rulings of 2026-10-03. §9.5: in an instance
method declared in its type's own module, receiver fields are in scope by
bare name; every collision is a shadowing error (D83; #1930). §21.1 rule 6:
a returned view's origins include every global it views, `from G` names
one, and a global origin widens a bundle's `writes` clause past exported
globals (D84, amends D79; #1903). §16.2b.6: `returns borrow T from parent
T of param N` (D85; #2003). §18.2: `assert`, `require`, `check` are
compiler-known forms whose message is evaluated only on failure (D86;
#1864).
**Changelog v7.16:** §4.3d masks (D80 amendment): a mask lane is
writable, a `bool` literal in a mask context and a scalar operand of
`m.select` broadcast, the width-cast example is `m as Mask[4, 8]`; `m == n`,
mask-vector casts, `.bits()`/`.from_bits` and components on a mask, and
`~m`, are refused.
**Changelog v7.15:** §16.1: the C standard library headers `c_import`
reads come from the target's sysroot, which the compiler carries; other C
headers come from the program's dependencies; no host SDK is consulted
unless the program names one (D81).
**Changelog v7.14:** SIMD masks and lane selection (D80): `m.select(a, b)`
replaces `select(m, a, b)`, so `select` stays the `select await` keyword
alone; a scalar broadcasts on either side of every lane-wise operator;
masks construct, index, combine with `& | ^` and `not`, broadcast a
`bool`, and cast between widths; `W` includes 128, so `i128`/`u128` lanes
compare.
**Changelog v7.13:** a bundle's `pub` function declares the exported
globals it writes with a trailing `writes` clause; absent means none,
verified by the bundle build; a superset warns; transitivity is checked
from interfaces (../toolchain/wo_bundles.md, grammar `WRITES_CLAUSE`, D79;
refines D39; #1827).
**Changelog v7.12:** the unsafe callable type is spelled `unsafe fn(A) -> R` /
`unsafe extern "C" fn(A) -> R`; it never coerces to the safe type of the same
signature; only the variadic type implies `unsafe` (§16.11; #1829).
**Changelog v7.11:** SIMD vectors: `Vector[N, T]` with the aliases `f32x4`…,
`Mask[N, W]` with `m32x4`…, lane-wise operators, splat in the two
one-meaning positions, swizzles, `.bits()`; c_import maps C vector types
onto them (§4.3d, §16.1, D78; #1874, retires #1872's omission).
**Changelog v7.10:** a match on a `&dyn T` subject downcasts with the typed
binding pattern `name: C`, which binds `&C` observing the same object; a
`@[sealed]` trait's implementors are the exhaustiveness domain; mutation is
only through `mut fn` methods, and owned by-value trait-object matching is
not defined (§9.7, grammar `TYPED_BIND_PAT`, D77; #1860). A parameter cannot
take a bare `dyn Trait` by value (§11.3; #1852).
**Changelog v7.9:** the type of a variadic C function as a value is `extern "C" fn(A, B, ...) -> R`, its `unsafe` implied, distinct from every fixed-arity function type (§16.2b.5, D75 item 6 extended; #1832).
**Changelog v7.8:** Process-global C state no safe view reaches is an audited
effect, not a domain (§16.2b.14, D76); a registering function may present a
callback's `argv`/`argc` as `&[Value]` and its user data as `&U` (§16.2b.9,
D76; modeled-C ruling Amendment 2).
**Changelog v7.7:** A consuming closure crosses a bundle boundary only to a
`once` parameter, and a non-`move` closure argument may not be returned
(§12.4, D75); `[value; N]` evaluates `value` once per element with a
compile-time `N` (§4.3a, D75); a cast into or out of a distinct type moves an
owned value and borrows through a view (§4.5, D75); an explicit `= N` makes a
backing-less payload enum a discriminant enum (§4.4a, D75); variadic
definitions (§16.2b.5, D75).
**Changelog v7.6:** A module file holds declarations; a file with top-level
executable statements is an entry source whose statements are its `main`,
and every command applies the same rule (§18.5b, D74). An optional chain on
a named place yields a view, `Option[&U]`; an owned demand on a non-`Copy`
payload gets the clone fix-it (§10.3, D74). Examples track §3.8/D27's
field-view binding (D74).
**Changelog v7.5:** An assignment's value is a read of the place after the
store — C's rule under With's view semantics (§9.1, D73); a `Drop` type whose
all-zero storage is a live value gets a hidden liveness byte (§2.5.1, D72).
**Changelog v7.4:** Ten rulings from the modeled-C close-out (D71): string
range slices are `&str` views (§4.8a); a positional collection has no `get`,
`xs[i]` is the one spelling (§ Element access, D27); `@[flags]` doubles
without a representation type and `from_int` requires unit variants
(§4.4a); a closure's `-> T` is checked (§12); `:?` refuses types with no
Debug form (§15.4.7); `@[repr(packed(N))]` (§16.4); and the facade gains
`ok` lists, `valid on failed`, and callback-scope `handle`s (§16.2b.4,
§16.2b.9; modeled-C ruling Amendment 1).
**Changelog v7.3:** Generators are push-based (§13.4, D69): a `gen fn`
is an ordinary function that calls the consumer's loop body at each
`yield`. A consumer's stop leaves the generator at its `yield`, releasing
its scopes; a generator may yield views of its own locals; `g.pull()`
gives a fiber-backed `Iter[T]` where code must step the sequence itself.
The state-machine model, its no-references-across-`yield` rule, and its
`.await` prohibition are retired (§13.4, §14.20).
**Changelog v7.2:** Owning keyed-map lookup has one uniform contract: `get`
returns `Option[&V]`; ownership transfer is performed by `remove`, which
returns `Option[V]`. A shared reference to a `Copy` value remains a reference
during inference and structural projection, but may satisfy an independently
established owned-value demand through contextual Copy materialization.
Pattern bindings preserve exact projected types. Option/Result elimination
preserves exact payload types, while `??`, `unwrap_or`, `unwrap_or_else`, and
other multi-expression joins use the contextual join rule. View origins
propagate through transparent carriers and eliminators until an operation
actually produces an independent owned value (§3.4, §3.8, §9.7, §10,
§13.3, §21.1, D22).
**Changelog v7.1:** Unit-returning `mut fn` pipeline stages thread the
receiver place; non-Unit stages thread their returned value, with resolved
generic returns and ordinary temporary/drop/alias rules (§9.6, D21). A
`mut fn` may not duplicate ownership still retained by its receiver into an
owned return; receiver-returning fluency is consuming (§9.5). Global
declarations specified (§9.1c): `global`
(stable) / `global var` (rebindable), pre-`main` initialization, and
the usage-based data-race rule — never-mutated and synchronized
globals always safe; bare mutation safe iff the program is provably
single-threaded, `unsafe` past the proof (E0921). §19.4 amended:
proof-dependent operations inside `unsafe` warn (not error) when
newly proven safe. **Integrated collections syntax** (Scala-inspired
target polymorphism): one bracket comprehension family with
expected-type-driven targets and `key: value` map form (§13.6);
collection literals incl. map literals `[k: v]` and `[:]` (§4.3c);
`vec![...]` examples replaced with collection literals; §30.5
grammar updated. **`loop` specified** (§13.5d): expression-valued
via `break expr`; §13.5a value-break text refined; §30.4 grammar.
**Regular expressions promoted to language surface** (§15.8): regex
literals `/pattern/flags`, `=~`/`!~` at precedence level 3,
branch-scoped `$capture` bindings as a refutable-binding condition
form; §18.5b.6 now defers to §15.8; `std.regex` added to §18.6.
`@[effect]` declared-effect contracts for bodiless declarations
(§16.3d). §14.19 `[runtime]` config for fiber stack and pool sizing.
CLI table completed (§18.5); module map extended with
regex/json/http/crypto + internal-modules note (§18.6); Attribute
Index appendix (§29.14). Named arguments: `pub` parameter names are
API surface (§9.1a). §18.7's `static` example corrected to `global`.
**Changelog v7.0:** Parameter passing: the signature states the mode —
`&T` borrows, plain `T` consumes; share-place call semantics removed
(§3.8; §12.4 retains by-place capture for closures; §21.1 example
fixed). Cancellation observation moved to the `Task` handle
(`was_cancelled`); the `TaskCancelled`/`.is_cancelled()` error story
removed — awaiting a cancelled task unwinds, never returns `Err`
(§14.7). `Result` removed from `@[must_use]` match exhaustiveness
(§9.7). `with ... as mut` always returns the binding (§7.2, §23.1).
Iterator borrow-origin via `@[iter_of_self]` specified for all
libraries (§13.2). `[]mut T` exclusivity rules and
`split_at`/`split_at_mut` (§4.8a). Ephemeral diagnostic contract
(§22.3). Fiber stack conforming baseline = fixed pooled stacks;
growth and FFI stack switching are roadmap (§14.19). c_import
contract metadata sources named, including the curated libc overlay
(§16.3c). Implicit default return gated to bodies with no explicit
value return (§4.10). Consuming-rebind shadowing exception (§29.8).
String-literal elision is an optimization, not a guarantee (§15.3,
§20). Hygiene: enum-only sum-type syntax swept (§10.1, §11.7, §30.3);
keyword list synced to the lexer (§29.11, §30.9 now defers to it);
`usize`/`isize` documented (§4.1, §4.2.1); duplicate §18.7 renumbered
to §18.8; `let mut` removed from §30.4 grammar; §14.21 match arms
fixed to `=>`; f-string examples fixed (§15.4.5, §15.4.7); generator
return type wording fixed (§13.1, §13.4); select-await dead panic
clause removed (§14.10); §22.1 Rule 6 distinguished from Rule 4;
module resolution and `pub` enforcement stated (§18.1, §18.3).
**Changelog v6.9:** CLI one-liners (`with -e`, `with -n`, `with -p`)
are specified as normal compiled With entry sources with implicit-main
semantics, stdin line bindings, `args`, semicolon splitting, and regex
capture behavior (§18.5b).
**Changelog v6.8:** Three universal body forms (§29.13) — inline colon,
indented colon, and braced — now apply to every block-introducing construct
including `defer`, `errdefer`, `comptime`, and `unsafe`. `if`, `else if`,
and `else` use those same body forms; every arm requires `:` or `{`.
`else if` is a two-token keyword pair parsed as a chain continuation.
**Changelog v6.7:** Reorganized — extracted test cases to `test/spec/`,
the roadmap out of the specification, and stdlib API tables to
`docs/libstd-spec.md`. Added grammar appendix (§30). Added labels on
arbitrary statements and `goto` (§13.5a, §13.5b).
**Positioning:** Systems programming that feels like a modern language.
**Principle:** Make the common case delightful. Be as safe as Rust without front-loading Rust's ceremony. Trust the programmer at the edges without accepting safety-contract violations.

---

## Table of Contents

### Part I — Language Design

---

- [§1. Design Goals](001_design-goals.md)
  - [§1.1 Identity](001_design-goals.md#11-identity)
  - [§1.2 Positioning](001_design-goals.md#12-positioning)
  - [§1.3 Target Domains](001_design-goals.md#13-target-domains)
  - [§1.4 Ownership Philosophy](001_design-goals.md#14-ownership-philosophy)
  - [§1.5 Explicit Non-Goals](001_design-goals.md#15-explicit-non-goals)
  - [§1.6 Comparison](001_design-goals.md#16-comparison)
  - [§1.7 Ergonomics](001_design-goals.md#17-ergonomics)
  - [§1.8 Known Tradeoffs](001_design-goals.md#18-known-tradeoffs)
- [§2. Values and Ownership](002_ownership.md)
  - [§2.1 Values](002_ownership.md#21-values)
  - [§2.2 Move Semantics](002_ownership.md#22-move-semantics)
  - [§2.3 Copy Types](002_ownership.md#23-copy-types)
  - [§2.4 Destructors and `defer`](002_ownership.md#24-destructors-and-defer)
  - [§2.5 Generational Ownership](002_ownership.md#25-generational-ownership)
- [§3. References and Borrowing](003_borrowing.md)
  - [§3.1 Reference Types](003_borrowing.md#31-reference-types)
  - [§3.2 Aliasing Rule](003_borrowing.md#32-aliasing-rule)
  - [§3.2a Access Activation](003_borrowing.md#32a-access-activation)
  - [§3.3 Second-Class Restriction](003_borrowing.md#33-second-class-restriction)
  - [§3.4 Returning References](003_borrowing.md#34-returning-references)
  - [§3.5 Borrow Scope: Non-Lexical Lifetimes](003_borrowing.md#35-borrow-scope-non-lexical-lifetimes)
  - [§3.6 Disjoint Field Access](003_borrowing.md#36-disjoint-field-access)
  - [§3.7 Auto-Dereferencing](003_borrowing.md#37-auto-dereferencing)
  - [§3.8 Auto-Referencing](003_borrowing.md#38-auto-referencing)
  - [§3.8a Mutable Parameters](003_borrowing.md#38a-mutable-parameters)
  - [§3.9 Implicit Trait Object Coercion](003_borrowing.md#39-implicit-trait-object-coercion)
- [§4. Types](004_types.md)
  - [§4.1 Primitive Types](004_types.md#41-primitive-types)
  - [§4.1a Members of the Numeric Types](004_types.md#41a-members-of-the-numeric-types)
  - [§4.2 Arithmetic and Operators](004_types.md#42-arithmetic-and-operators)
  - [§4.2a Boolean Tests](004_types.md#42a-boolean-tests)
  - [§4.3 Structs](004_types.md#43-structs)
  - [§4.3a Fixed-Size Arrays](004_types.md#43a-fixed-size-arrays)
  - [§4.3b Bitpacked Structs](004_types.md#43b-bitpacked-structs)
  - [§4.3c Collection Literals](004_types.md#43c-collection-literals)
  - [§4.3e Shapes and anonymous records](004_types.md#43e-shapes-and-anonymous-records)
  - [§4.4a Discriminant Enums](004_types.md#44a-discriminant-enums)
  - [§4.5 Distinct Types](004_types.md#45-distinct-types)
  - [§4.6 Type Inference](004_types.md#46-type-inference)
  - [§4.7 Ranges](004_types.md#47-ranges)
  - [§4.8 Tuples](004_types.md#48-tuples)
  - [§4.8a Slices](004_types.md#48a-slices)
  - [§4.9 Implicit `Ok` Wrapping](004_types.md#49-implicit-ok-wrapping)
  - [§4.10 Implicit Default Return](004_types.md#410-implicit-default-return)
- [§5. Ephemeral Types](005_ephemeral.md)
  - [§5.1 Definition](005_ephemeral.md#51-definition)
  - [§5.2 Propagation](005_ephemeral.md#52-propagation)
  - [§5.3 Canonical Ephemeral Types](005_ephemeral.md#53-canonical-ephemeral-types)
  - [§5.4 Views: Ephemeral vs Storable](005_ephemeral.md#54-views-ephemeral-vs-storable)
  - [§5.5 Ephemeral Structs](005_ephemeral.md#55-ephemeral-structs)
- [§6. Handles and Generational Arenas](006_handles.md)
  - [§6.1 Handles](006_handles.md#61-handles)
  - [§6.2 SlotMap (Standard Library Requirement)](006_handles.md#62-slotmap-standard-library-requirement)
  - [§6.3 Performance Characteristics](006_handles.md#63-performance-characteristics)
- [§7. `with` — Scoped Access](007_with-scoped-access.md)
  - [§7.1 Form 1: Guarded Access](007_with-scoped-access.md#71-form-1-guarded-access)
  - [§7.2 Form 2: Scoped Mutation (Builder Pattern)](007_with-scoped-access.md#72-form-2-scoped-mutation-builder-pattern)
  - [§7.3 Form 3: Scoped Binding](007_with-scoped-access.md#73-form-3-scoped-binding)
  - [§7.3a Form 3a: Implicit Context](007_with-scoped-access.md#73a-form-3a-implicit-context)
  - [§7.4 Form 4: Record Update](007_with-scoped-access.md#74-form-4-record-update)
  - [§7.5 Dispatch Rule](007_with-scoped-access.md#75-dispatch-rule)
  - [§7.6 `with` as Expression](007_with-scoped-access.md#76-with-as-expression)
  - [§7.7 Control Flow Inside `with` Blocks](007_with-scoped-access.md#77-control-flow-inside-with-blocks)
  - [§7.8 `with` Frequency](007_with-scoped-access.md#78-with-frequency)
  - [§7.9 `with` Idioms and Rules](007_with-scoped-access.md#79-with-idioms-and-rules)
- [§8. Memory Management](008_memory.md)
  - [§8.1 No Garbage Collector](008_memory.md#81-no-garbage-collector)
  - [§8.2 No Transparent Reference Counting](008_memory.md#82-no-transparent-reference-counting)
  - [§8.3 Allocators](008_memory.md#83-allocators)
  - [§8.3a Temporary Arenas](008_memory.md#83a-temporary-arenas)
  - [§8.4 Convenience Type](008_memory.md#84-convenience-type)
- [§9. Functions and Expressions](009_functions.md)
  - [§9.1 Functions](009_functions.md#91-functions)
  - [§9.1a Named Arguments, Default Parameters, and Implicit Parameters](009_functions.md#91a-named-arguments-default-parameters-and-implicit-parameters)
  - [§9.1b `const` Declarations](009_functions.md#91b-const-declarations)
  - [§9.1c Global Declarations](009_functions.md#91c-global-declarations)
  - [§9.2 Tail Call Optimization](009_functions.md#92-tail-call-optimization)
  - [§9.3 Closures](009_functions.md#93-closures)
  - [§9.4 Partial Application](009_functions.md#94-partial-application)
  - [§9.5 Extension Blocks](009_functions.md#95-extension-blocks)
  - [§9.6 Pipeline and Composition Operators](009_functions.md#96-pipeline-and-composition-operators)
  - [§9.7 Pattern Matching](009_functions.md#97-pattern-matching)
  - [§9.8 Pipeline DSL Patterns](009_functions.md#98-pipeline-dsl-patterns)
  - [§9.9 The `in` Operator](009_functions.md#99-the-in-operator)
- [§10. Error Handling](010_errors.md)
  - [§10.1 Result and Option](010_errors.md#101-result-and-option)
  - [§10.2 The `?` Operator](010_errors.md#102-the--operator)
  - [§10.3 Optional Chaining (`?.`)](010_errors.md#103-optional-chaining-)
  - [§10.4 Default Operator (`??`)](010_errors.md#104-default-operator-)
  - [§10.5 Option Combinators (Standard Library Requirement)](010_errors.md#105-option-combinators-standard-library-requirement)
  - [§10.6 Result Combinators (Standard Library Requirement)](010_errors.md#106-result-combinators-standard-library-requirement)
  - [§10.7 Collection Combinators: `sequence` and `traverse`](010_errors.md#107-collection-combinators-sequence-and-traverse)
  - [§10.8 Error Declarations](010_errors.md#108-error-declarations)
  - [§10.9 Error Conversion with `from`](010_errors.md#109-error-conversion-with-from)
  - [§10.10 Structured session unwinding](010_errors.md#1010-structured-session-unwinding)
- [§11. Traits](011_traits.md)
  - [§11.1 Definition and Implementation](011_traits.md#111-definition-and-implementation)
  - [§11.2 Generic Bounds](011_traits.md#112-generic-bounds)
  - [§11.2a `where` Clauses](011_traits.md#112a-where-clauses)
  - [§11.2b Explicit Type Arguments at Calls and Bare-Constructor Completion](011_traits.md#112b-explicit-type-arguments-at-calls-and-bare-constructor-completion)
  - [§11.3 Static Dispatch by Default](011_traits.md#113-static-dispatch-by-default)
  - [§11.4 Coherence (Orphan Rules)](011_traits.md#114-coherence-orphan-rules)
  - [§11.5 Async Methods in Traits](011_traits.md#115-async-methods-in-traits)
  - [§11.6 Feature Scope (v1.0)](011_traits.md#116-feature-scope-v10)
  - [§11.7 Syntax Traits](011_traits.md#117-syntax-traits)
  - [§11.8 Derive](011_traits.md#118-derive)
  - [§11.9 Debug Formatting (`:?`)](011_traits.md#119-debug-formatting-)
- [§12. Closures and Escaping](012_closures.md)
  - [§12.1 Non-Escaping Closures](012_closures.md#121-non-escaping-closures)
  - [§12.2 Escaping Closures](012_closures.md#122-escaping-closures)
  - [§12.3 Precise Rules (v1.0)](012_closures.md#123-precise-rules-v10)
  - [§12.4 Capture Semantics and Effects](012_closures.md#124-capture-semantics-and-effects)
- [§13. Iteration and Collection Operations](013_iteration.md)
  - [§13.1 Iterators Over Borrowed Data Are Ephemeral](013_iteration.md#131-iterators-over-borrowed-data-are-ephemeral)
  - [§13.2 The Iterator Trait](013_iteration.md#132-the-iterator-trait)
  - [§13.2a The `IntoIter` Trait](013_iteration.md#132a-the-intoiter-trait)
  - [§13.2b `FromIter[T]` and `collect`](013_iteration.md#132b-fromitert-and-collect)
  - [§13.3 Collection Operations (Standard Library)](013_iteration.md#133-collection-operations-standard-library)
  - [§13.4 Generators (`yield`)](013_iteration.md#134-generators-yield)
  - [§13.5 For-In Loops](013_iteration.md#135-for-in-loops)
  - [§13.5a Labels, Labeled Break, and Continue](013_iteration.md#135a-labels-labeled-break-and-continue)
  - [§13.5b Goto Statement](013_iteration.md#135b-goto-statement)
  - [§13.5c `do`-`while` Loop](013_iteration.md#135c-do-while-loop)
  - [§13.5d The `loop` Construct](013_iteration.md#135d-the-loop-construct)
  - [§13.6 Collection Comprehensions](013_iteration.md#136-collection-comprehensions)
  - [§13.6a Option and Result For-Comprehensions](013_iteration.md#136a-option-and-result-for-comprehensions)
- [§14. Concurrency](014_concurrency.md)
  - [§14.1 Design Principles](014_concurrency.md#141-design-principles)
  - [§14.2 What `async`/`.await` Mean in With](014_concurrency.md#142-what-asyncawait-mean-in-with)
  - [§14.3 Formal Invariants](014_concurrency.md#143-formal-invariants)
  - [§14.4 `async fn` Semantics](014_concurrency.md#144-async-fn-semantics)
  - [§14.5 `.await` Semantics](014_concurrency.md#145-await-semantics)
  - [§14.6 `async:` Blocks](014_concurrency.md#146-async-blocks)
  - [§14.7 `Task[T]`](014_concurrency.md#147-taskt)
  - [§14.8 Parallel Execution](014_concurrency.md#148-parallel-execution)
  - [§14.9 Structured Concurrency](014_concurrency.md#149-structured-concurrency)
  - [§14.10 Select Await](014_concurrency.md#1410-select-await)
  - [§14.11 Concurrent Await](014_concurrency.md#1411-concurrent-await)
  - [§14.12 Why Fibers, Not State Machines?](014_concurrency.md#1412-why-fibers-not-state-machines)
  - [§14.13 Interaction with Ownership](014_concurrency.md#1413-interaction-with-ownership)
  - [§14.14 OS Threads (Always Available)](014_concurrency.md#1414-os-threads-always-available)
  - [§14.15 Channels](014_concurrency.md#1415-channels)
  - [§14.16 Send, Sync, and ScopedSend](014_concurrency.md#1416-send-sync-and-scopedsend)
  - [§14.17 Synchronization Primitives](014_concurrency.md#1417-synchronization-primitives)
  - [§14.18 The Fiber Runtime](014_concurrency.md#1418-the-fiber-runtime)
  - [§14.19 Fiber Stack Management](014_concurrency.md#1419-fiber-stack-management)
  - [§14.20 Generators vs. Async: A Clarification](014_concurrency.md#1420-generators-vs-async-a-clarification)
  - [§14.21 Real-World Example](014_concurrency.md#1421-real-world-example)
  - [§14.22 Task Ephemerality and Send](014_concurrency.md#1422-task-ephemerality-and-send)
- [§15. Strings](015_strings.md)
  - [§15.1 String Types](015_strings.md#151-string-types)
  - [§15.2 Conversions](015_strings.md#152-conversions)
  - [§15.3 String Literals](015_strings.md#153-string-literals)
  - [§15.4 Formatted String Interpolation (F-Strings)](015_strings.md#154-formatted-string-interpolation-f-strings)
  - [§15.5 Values from Text](015_strings.md#155-values-from-text)
  - [§15.7 Output Functions](015_strings.md#157-output-functions)
  - [§15.8 Regular Expressions](015_strings.md#158-regular-expressions)
  - [§15.9 Typed JSON](015_strings.md#159-typed-json)
- [§16. FFI and C Interoperability](016_ffi.md)
  - [§16.1 `c_import`: Automatic C Header Import](016_ffi.md#161-c_import-automatic-c-header-import)
  - [§16.2 Macro Handling](016_ffi.md#162-macro-handling)
  - [§16.2a Auto-Method Generation](016_ffi.md#162a-auto-method-generation)
  - [§16.2b Contracts: Modeled C Ownership, Effects and Lifetimes](016_ffi.md#162b-contracts-modeled-c-ownership-effects-and-lifetimes)
  - [§16.3 Manual Declarations](016_ffi.md#163-manual-declarations)
  - [§16.3b External Variables](016_ffi.md#163b-external-variables)
  - [§16.3c Contract-Driven Coercion at `c_import` Boundaries](016_ffi.md#163c-contract-driven-coercion-at-c_import-boundaries)
  - [§16.3d `@[effect]` — Declared Effect Contracts](016_ffi.md#163d-effect--declared-effect-contracts)
  - [§16.3e ABI Boundary Signatures Are C-Representable](016_ffi.md#163e-abi-boundary-signatures-are-c-representable)
  - [§16.4 Layout Control](016_ffi.md#164-layout-control)
  - [§16.5 Exporting to C](016_ffi.md#165-exporting-to-c)
  - [§16.6 Function Pointers](016_ffi.md#166-function-pointers)
  - [§16.7 Callback Pattern](016_ffi.md#167-callback-pattern)
  - [§16.8 Link Directives](016_ffi.md#168-link-directives)
  - [§16.9 Opaque Types](016_ffi.md#169-opaque-types)
  - [§16.10 Null Pointer Literal](016_ffi.md#1610-null-pointer-literal)
  - [§16.11 Raw Pointer Operations and `unsafe`](016_ffi.md#1611-raw-pointer-operations-and-unsafe)
  - [§16.12 Intrinsics](016_ffi.md#1612-intrinsics)
  - [§16.13 Inline Assembly](016_ffi.md#1613-inline-assembly)
- [§17. Metaprogramming](017_metaprogramming.md)
  - [§17.0 Magic Constants](017_metaprogramming.md#170-magic-constants)
  - [§17.1 Compile-Time Evaluation](017_metaprogramming.md#171-compile-time-evaluation)
  - [§17.1a Tracked-Input Comptime](017_metaprogramming.md#171a-tracked-input-comptime)
  - [§17.1b Capability-Bearing Comptime](017_metaprogramming.md#171b-capability-bearing-comptime)
  - [§17.2 Compile-Time Type Introspection](017_metaprogramming.md#172-compile-time-type-introspection)
  - [§17.3 Derive-Like Code Generation](017_metaprogramming.md#173-derive-like-code-generation)
  - [§17.4 comptime Loops](017_metaprogramming.md#174-comptime-loops)
  - [§17.5 Compile-Time Branching](017_metaprogramming.md#175-compile-time-branching)
  - [§17.6 Real-World Examples](017_metaprogramming.md#176-real-world-examples)
  - [§17.6a Compiler Intrinsics](017_metaprogramming.md#176a-compiler-intrinsics)
  - [§17.7 Constraints](017_metaprogramming.md#177-constraints)
- [§18. Modules and Packages](018_modules.md)
  - [§18.1 Modules](018_modules.md#181-modules)
  - [§18.2 Imports](018_modules.md#182-imports)
  - [§18.3 Visibility](018_modules.md#183-visibility)
  - [§18.4 Packages](018_modules.md#184-packages)
  - [§18.5 Toolchain](../toolchain/toolchain.md)
  - [§18.5a Project Builds](../toolchain/project-builds.md)
  - [§18.5b CLI One-Liners](018_modules.md#185b-cli-one-liners)
  - [§18.5c Bundles and interfaces](../toolchain/bundles-and-interfaces.md)
  - [§18.5d Acceptance scenarios](../toolchain/acceptance-scenarios.md)
  - [§18.6 Standard Library Design](../stdlib/standard-library-design.md)
  - [§18.7 Freestanding Mode (`no_std`)](018_modules.md#187-freestanding-mode-no_std)
  - [§18.8 Package Management](../toolchain/package-management.md)
- [§19. Safety Boundaries](019_safety.md)
  - [§19.1 Safe by Default](019_safety.md#191-safe-by-default)
  - [§19.2 `unsafe` Required For](019_safety.md#192-unsafe-required-for)
  - [§19.2a `unsafe fn` — Function-Level Unsafe Context](019_safety.md#192a-unsafe-fn--function-level-unsafe-context)
  - [§19.3 `unsafe` Constraints Across Suspension Points](019_safety.md#193-unsafe-constraints-across-suspension-points)
  - [§19.4 Unnecessary `unsafe` is a Compile Error](019_safety.md#194-unnecessary-unsafe-is-a-compile-error)
- [§20. Performance Guarantees](020_performance.md)
- [§20b. Denied Patterns (Compile Errors)](020b_denied-patterns.md)
  - [§20b.1 `.await` Inside `@[no_await_guard]` Guard](020b_denied-patterns.md#20b1-await-inside-no_await_guard-guard)
  - [§20b.2 Task Disposition](020b_denied-patterns.md#20b2-task-disposition)
  - [§20b.3 Unnecessary `unsafe` Block](020b_denied-patterns.md#20b3-unnecessary-unsafe-block)
  - [§20b.4 Implicit Numeric Narrowing](020b_denied-patterns.md#20b4-implicit-numeric-narrowing)
  - [§20b.5 Unreachable Code](020b_denied-patterns.md#20b5-unreachable-code)
  - [§20b.6 Pointer Compared to Array](020b_denied-patterns.md#20b6-pointer-compared-to-array)
### Part II — Normative Rules

These sections define **what** the compiler must enforce. Implementation
strategies (algorithms, data structures, lowering approaches) are in
the companion document: *Implementation Notes*.

---

- [§21. Borrow Checker Rules](021_borrow-checker-rules.md)
  - [§21.1 Rules](021_borrow-checker-rules.md#211-rules)
- [§22. Ephemeral Type Rules](022_ephemeral-rules.md)
  - [§22.1 Rules](022_ephemeral-rules.md#221-rules)
  - [§22.2 Closure Escaping (v1.0)](022_ephemeral-rules.md#222-closure-escaping-v10)
  - [§22.3 Diagnostic Contract](022_ephemeral-rules.md#223-diagnostic-contract)
- [§23. `with` Block Semantics](023_with-block-semantics.md)
  - [§23.1 Plain Binding Desugaring](023_with-block-semantics.md#231-plain-binding-desugaring)
  - [§23.2 Multiple Bindings](023_with-block-semantics.md#232-multiple-bindings)
  - [§23.3 Non-Local Control Flow](023_with-block-semantics.md#233-non-local-control-flow)
- [§24. `async`/`.await` Equivalences](024_async-equivalences.md)
  - [§24.1 `async fn` Equivalence](024_async-equivalences.md#241-async-fn-equivalence)
  - [§24.2 `.await` Equivalence](024_async-equivalences.md#242-await-equivalence)
  - [§24.3 `no_runtime` Gate](024_async-equivalences.md#243-no_runtime-gate)
### Part III — Appendices

---

- [§29. Additional Lexical and Binding Rules (Wave Language Rules)](029_lexical-and-binding-rules.md)
  - [§29.1 Numeric separators](029_lexical-and-binding-rules.md#291-numeric-separators)
  - [§29.2 Trailing commas](029_lexical-and-binding-rules.md#292-trailing-commas)
  - [§29.3 Raw string literals](029_lexical-and-binding-rules.md#293-raw-string-literals)
  - [§29.4 Triple-quoted multiline strings](029_lexical-and-binding-rules.md#294-triple-quoted-multiline-strings)
  - [§29.5 Byte literals](029_lexical-and-binding-rules.md#295-byte-literals)
  - [§29.5a Labels](029_lexical-and-binding-rules.md#295a-labels)
  - [§29.6 Unused bindings](029_lexical-and-binding-rules.md#296-unused-bindings)
  - [§29.7 String escape parity](029_lexical-and-binding-rules.md#297-string-escape-parity)
  - [§29.8 No-shadowing](029_lexical-and-binding-rules.md#298-no-shadowing)
  - [§29.9 Pipeline-first guidance](029_lexical-and-binding-rules.md#299-pipeline-first-guidance)
  - [§29.10 `todo` and `unreachable`](029_lexical-and-binding-rules.md#2910-todo-and-unreachable)
  - [§29.11 Reserved Keywords](029_lexical-and-binding-rules.md#2911-reserved-keywords)
  - [§29.12 Error Codes](029_lexical-and-binding-rules.md#2912-error-codes)
  - [§29.13 Block Body Syntax](029_lexical-and-binding-rules.md#2913-block-body-syntax)
  - [§29.14 Attribute Index](029_lexical-and-binding-rules.md#2914-attribute-index)
- [§30. Formal Grammar (Informative)](030_grammar.md)
  - [§30.1 Notation](030_grammar.md#301-notation)
  - [§30.2 Lexical Grammar](030_grammar.md#302-lexical-grammar)
  - [§30.3 Declarations](030_grammar.md#303-declarations)
  - [§30.4 Statements](030_grammar.md#304-statements)
  - [§30.5 Expressions](030_grammar.md#305-expressions)
  - [§30.6 Patterns](030_grammar.md#306-patterns)
  - [§30.7 Format Specification](030_grammar.md#307-format-specification)
  - [§30.8 Block Syntax](030_grammar.md#308-block-syntax)
  - [§30.9 Reserved Keywords](030_grammar.md#309-reserved-keywords)
- [§31. The With Contract Language](031_contract-language.md)
  - [§31.1 Names](031_contract-language.md#311-names)
  - [§31.2 Subjects](031_contract-language.md#312-subjects)
  - [§31.3 Lexical structure](031_contract-language.md#313-lexical-structure)
  - [§31.4 The base rule: what is raw](031_contract-language.md#314-the-base-rule-what-is-raw)
  - [§31.5 Grammar](031_contract-language.md#315-grammar)
  - [§31.6 What a clause is](031_contract-language.md#316-what-a-clause-is)
  - [§31.7 Precedence](031_contract-language.md#317-precedence)
  - [§31.8 Clause reference](031_contract-language.md#318-clause-reference)
  - [§31.9 Claims](031_contract-language.md#319-claims)
  - [§31.10 Verification](031_contract-language.md#3110-verification)
  - [§31.11 Run-time checks](031_contract-language.md#3111-run-time-checks)
  - [§31.12 Known limits and open questions](031_contract-language.md#3112-known-limits-and-open-questions)
