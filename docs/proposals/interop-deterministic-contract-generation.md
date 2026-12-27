# Deterministic generation of idiomatic With contracts

**Proposal.** Run `with get` on a library the With team has never seen.
The programmer should get the interface a careful With author would
write from the same evidence. Two machines with the same inputs should
agree on every name, every guarantee and every operation they refuse.

Consider a test library that exports `image_load`, `image_save`,
`image_resize` and `image_free`. After `with get c.image` we want to
write this caller.

```with
use c.image

fn thumbnail(source: &str, destination: &str) -> Result[Unit, ImageError]:
    let image = Image.load(source)?
    image.resize(160, 90)?
    image.save(destination)
```

Suppose the library adds `get_version`. The common prefix of all its
functions has just disappeared. The caller must keep working. Now
suppose the library changes `image_resize` to consume the image on
failure. The spelling of every function is unchanged, but the old
cleanup would free the same image twice.

**The first update should leave the generated operations alone. The
second must change what the compiler permits or how it cleans up.**
Comparing names alone gets both decisions wrong.

This is the generation part of [Foreign ecosystems](interop-foreign-ecosystems.md).
It builds on [WCL](../spec/031_contract-language.md), the
[C presentation rules](../spec/016_ffi.md#162a-auto-method-generation)
and [D121](../meetings/2026-10-09-D121-with-get-builds-the-facade-from-evidence.md).
C already has a contract drafter, registry facts, convention profiles
and automatic method generation. The general algorithm, compatibility
checks and cross-provider tests below are proposed. The image library
is a fixture design. The [SQLite observations](#what-sqlite-actually-returns)
come from a running binding.

## What the generator owns

A provider resolves foreign declarations and supplies evidence about
them. The generator chooses how to present the supported operations in
WCL. **Applying that contract to those declarations gives the With
interface.** There is one contract language and one verifier.

| Question | Who answers it |
| --- | --- |
| Which declaration, implementation and representation does the call use? | The provider, under the selected producer and target rules |
| What does the evidence allow a caller to do? | WCL's checked clauses and their provenance |
| Which names and With idioms express those operations? | The generator, subject to explicit presentation and ordinary With lookup |
| Does this call, with these types, satisfy the obligations? | Sema |
| Which values move, stay borrowed or need cleanup on each exit? | With MIR, using the checked call |
| How is a native call made? | `FnAbi`, including for a call into an interpreter |

Generate during `with get`. Once the inputs are available locally,
generation must run offline without AI, a network service, hand-written
bindings or prior knowledge of the library. A reviewed facts file may
increase coverage. Its absence is a normal input. Tools, including AI,
can suggest clauses for review outside the reproducible build. An
unreviewed suggestion has no authority.

## Start from the whole declaration graph

Take the resolved package graph, selected public entry points, exact
artifacts, target, producer configuration and language versions. Include
the WCL rules, generator and provider versions, evidence, explicitly
adopted profiles and applicable project clauses. A build that executes
package code is a separate, [authorized installation step](interop-foreign-ecosystems.md#when-code-runs).
Discovering the interface must never require evaluating an arbitrary
module initializer.

1. **Identify declarations.** Key a declaration by the resolved package
   instance and the provider's defining identity. Keep overloads and
   generic families distinct. Resolve aliases and re-exports back to
   the definition, retaining every public path. A displayed name, a
   machine address or a compiler's process-local index cannot establish
   identity.
2. **Record relationships.** Connect types, parameters, results, owners,
   operations and implementations. Record which return slot a status
   describes, which bytes a count measures, which owner releases a
   callback and which operations invalidate a view. Distinguish a
   proposed relationship from one supported by evidence.
3. **Resolve facts.** Check each relationship against its declaration
   and the applicable WCL evidence. Follow dependencies across files
   and packages. For recursive groups, propagate established facts
   until no new fact follows. A cycle of assumptions cannot prove
   itself. An unresolved fact keeps its restrictive default.
4. **Construct candidate operations.** Account for every outcome, then
   apply the transformations below. Track which original arguments,
   results and effects each candidate accounts for. A hidden argument
   still needs a value, its justification and a place in the call.
5. **Resolve competing presentations together.** Apply the
   [naming rules](#deterministic-naming-and-progressive-shortening)
   to all candidates. Verify the effective WCL contract against the
   original declarations. Account for every export in the report,
   including raw entries and unavailable operations.
6. **Publish atomically.** Install the checked contract, evidence report,
   interface and corresponding artifacts together. Failed validation
   leaves the prior installation usable. `use` reads the installed
   interface without invoking a generator.

Read the whole graph to find relationships. Limit a decision to the
facts that can affect it. For instance, a matching destructor may live
in a different header. Adding a hundred functions to that header
cannot make an unrelated parameter a receiver by majority vote.

## Three questions for every transformation

| Question | Example | Sufficient basis |
| --- | --- | --- |
| How should it be spelled? | `image_resize` becomes `image.resize` | A deterministic naming rule, an unambiguous receiver and an already supported operation |
| Which behavior did the program select? | Prepare the first SQL statement and decline the remaining text | A defined operation with those semantics, or an explicit choice by the caller |
| What may safe code rely on? | The statement keeps its connection alive and must be finalized | An applicable producer guarantee, a verified proof or an attributable trusted claim |

One candidate can require all three answers. Knowing a library accepts
two values for a flag does not choose one. If the arguments or the
contract select exactly one behavior, supply the corresponding values.
If two meanings remain, expose the argument or separately named
operations. Preserve the [guarantees the operation leaves intact](../mission.md).

### Evidence and precedence

Apply [§31.7](../spec/031_contract-language.md#317-precedence) **per fact**.
For a C subject, the imported header constrains all choices. Within
those constraints the order is stated clauses, proof, annotations,
registry facts, adopted profiles and defaults. Other providers must
identify their equivalent declaration constraints and the authority for
each additional guarantee. A Python type stub can guide a checked
conversion. It cannot establish that the callee returns a loan.

A proof is tied to the build it analyzed. Failure to prove a claim
leaves it unproved. Evidence contradicting a claim triggers WCL's
conflict rules. Only an explicitly stated `override` can answer a
contradictory proof under those rules. Record the contradiction and
who took responsibility. Keep claims, overrides and stale overrides
distinct. No generator writes a claim or an override.

An explicitly adopted, versioned convention profile can supply a
trusted grant where exactly one of its rules matches. Preserve that
attribution. An ordinary spelling heuristic such as a `_free` suffix
has no such authority. Even an empty `fn f` can assert that the callee
keeps and frees nothing under [§31.9](../spec/031_contract-language.md#319-claims).
Never emit it just to make a discovered name visible.

### Audit the effective contract

Check what the caller will be allowed to do after WCL applies its
rules. For each operation, expand the explicit clauses, inherited
facts, implications and defaults. Use the verifier's result for
the interface, the evidence report and the semantic comparison on
update. Record the rule and the evidence behind each effective fact,
including the source of an assertion implied by another clause.

For example, deleting `lend` from a described function can leave
the same assertion in force through the enclosing `fn` item. Test
that the report still attributes that assertion. Then withdraw the
only evidence that the callee neither keeps nor frees the argument.
Regeneration must lose the unsupported loan even if the proposed
method name and parameter types still look right. A restrictive
default grants nothing. A rename cannot supply the missing evidence.

## Choosing the With operation

Apply explicit WCL presentations first. For automatic candidates, work
from the resource and its effects to the parameter list, then to the
public spelling. A later step cannot strengthen a guarantee established
by an earlier one.

| Recognized relationship | With presentation | Evidence required beyond a matching shape |
| --- | --- | --- |
| Producer of an owned value | Associated constructor or method on its parent | Which outcomes initialize the value, who owns it and how to clean it up |
| Destroyer | Automatic `Drop` | The matching representation, valid states, required context and consumption of exactly this owner |
| Operation on a resource | Method | One justified receiver and its actual borrow, mutation or consumption mode |
| Pointer and count | Slice | Pairing, units, bounds, direction, initialization, validity and retention. Distinguish length from writable capacity. |
| Status and outputs | `Result` | Defined success predicate and the state of every output on every exit |
| Meaningful absence | `Option` | The sentinel denotes absence. No distinct error or missing-data state is erased. |
| Returned view | Borrow with its origin | All possible origins, lifetime, invalidators and permissible access through other aliases |
| Traversal protocol | Ordinary With iteration | Acquisition, advance, end, errors, item lifetime, early exit and cleanup |
| Callback with context | Closure | Argument pairing, capture ownership, thread, re-entry, registration failure and last possible invocation |
| Asynchronous completion | Awaitable typed result | Completion and rejection channels, cancellation semantics and release after the final foreign access |

**Composition order.** Establish ownership and outcomes first. Bind
receivers and output slots. Pair the remaining buffers, counts,
callbacks and contexts. Form the result type from the known outcomes
and only then consider iteration or asynchronous completion. Apply
the naming rules last. Never let a match hide information a later
check needs.

A length shared by two buffers constrains both of them. Remove it only
if the generated operation enforces that relationship. A callback
context that looks like an output pointer cannot also disappear into
a second transformation. Combine candidates only when their parameter
bindings and effects agree. If incompatible interpretations survive,
retain the more explicit checked operation where possible. Otherwise
report the conflicting facts.

For example, an iterator may return a view into scratch storage that
the next advance overwrites. Offer ordinary iteration only if the With
item's lifetime enforces that restriction. A scoped operation can be
safe where collecting the views would be invalid. Never invent a deep
copy to make collection work.

### Deterministic naming and progressive shortening

Consider a library named `ink`. Its declarations establish the image
type, and its annotations establish how to produce, observe and destroy
an image. The programmer should be able to write the following.

```with
let image = Image.open(path)?
let width = image.width()
```

The generator has two decisions to make. Which type owns the operation?
Which words can the caller leave out without losing a distinction?

#### Choose the receiver

1. Retain the provider's public module boundaries and the imported
   identity. Respect an explicit `of` or `rename` and existing With
   declarations. A producer has one home. A producer receiving a parent
   resource is a method on that parent unless the contract selects the
   produced type. Preserve separately declared presentations.
2. Prefer a receiver identified by the producer language. For C, use
   [§16.2a](../spec/016_ffi.md#162a-auto-method-generation). Derive a
   snake-case prefix from the represented type. For `ImageBuffer` the
   prefix is `image_buffer_`. Require the receiver position and type to
   match. A candidate without a receiver needs production evidence
   before it can construct an owner.
3. Among eligible C receiver prefixes, the longest matching prefix
   wins. Equal best matches omit the automatic method. Restoring a
   word can resolve a spelling conflict. It cannot choose a receiver.

#### Build the candidate names

Honor an explicit WCL name under §31 precedence. Otherwise remove
leading words already supplied by the established module and receiver,
once each, at whole-word boundaries. In `ink_image_get_width`, `ink`
comes from the module and `image` from the type. The unshortened
member name is `get_width`. For a free function, only a proven
namespace or adopted naming rule can supply the prefix. Never compute
it from the common prefix of today's exports.

Apply the following additional rules once to the unshortened member.
Keep each intermediate spelling for collision resolution. The list
for `ink_image_get_width`, in order of preference, is `width`,
`get_width`, `image_get_width`, `ink_image_get_width`.

| Foreign operation | Preferred With spelling | Condition |
| --- | --- | --- |
| `ink_image_open` | `Image.open(path)` | The operation constructs an image. Preserve its failure channel. |
| `ink_image_new_from_file` | `Image.from_file(path)` | Remove `new_` from `new_from_x` only for an established constructor with a named source. |
| `ink_image_get_width` | `image.width()` | Remove `get_` only for an observing query with a scalar result and no argument beyond the receiver. |
| `ink_image_set_width` | `image.set_width(width)` | Keep the verb that identifies the mutation. |
| `ink_image_get_next_id` | `image.get_next_id()` | This fixture advances a counter. The scalar return and argument count alone would misclassify it. |
| `ink_image_free` | Automatic `Drop` | A matching release contract establishes destruction. The name contributes no evidence. |

If the effect of a query is unknown, keep `get_`. A loan alone does
not establish observation. Preserve qualifiers that distinguish
operations, including units, versions and ownership modes. Only an
explicit rule can turn `prepare_v2` into `prepare`. Skip empty or
illegal candidates under the identifier rules for that position.

#### Resolve a collision in rounds

Group candidates by scope and spelling. Coalesce re-exports of the
same operation. Keep an overload set only where ordinary With lookup
distinguishes the intended calls without changing dispatch.

1. Fix explicit WCL presentations and respect existing With methods.
   A written method takes precedence over automatic sugar. Diagnose
   incompatible explicit declarations together, without silently
   renaming either.
2. Try the first justified spelling of every remaining operation.
   Fixed names win, then exact unshortened members, then all other
   inferred spellings at equal priority. Thus `width` wins over a
   query that reached `width` by removing `get_`.
3. In each contested group, advance every loser to its next longer
   candidate. If the best inferred candidates tie, advance all tied
   candidates as well. Undo the last shortening first. Restore
   redundant type and module words in reverse order if needed.
4. Apply all advances together. Regroup with the other candidates,
   including provisional winners. Every advance consumes a candidate,
   so the process terminates. Never choose a winner by traversal order,
   alphabetical order or an invented numeric suffix.

For example, when both `ink_image_width` and `ink_image_get_width`
exist, the first keeps `width` and the second gets `get_width`.
If an explicit method already occupies `get_width`, try
`image_get_width` next. The report records each contested name,
the declarations involved and the final choice.

When a candidate list runs out, omit that automatic shorthand and
report the qualified imported spelling. If even that spelling is
ambiguous, diagnose the conflict with both declarations.
Under [D215](../meetings/2026-11-18-D215-a-described-functions-c-name-means-the-modeled-operation.md)
the imported C name of a described operation still means its modeled
operation. A naming collision cannot turn a safe call into a raw call.

### Work the image example by hand

Assume the fixture supplies evidence for a single owned image output
at parameter 1, a matching destroyer, zero as the success status, valid
text inputs and no retention by resize or save. Resize mutates the
image and leaves it owned by the caller on either outcome. The following
is a **reference contract excerpt** for the ownership and status facts.
A generator must retain the evidence for each line.

```with
contract image error ImageError:
    resource Image wraps *mut image
        from image_load(out param 1)
        drop image_free
        ok IMAGE_OK
    fn image_resize
        lend
        ok IMAGE_OK
    fn image_save
        lend
        ok IMAGE_OK
```

The fixture defines `IMAGE_OK` as zero. The output slot disappears from
`Image.load`. The first parameter of `image_resize` and `image_save`
selects their receiver. `lend` requires evidence that the callee neither
keeps nor frees that argument. It does not promise to preserve views.
The caller can propagate an error from resize and still rely on the
image being destroyed on exit.

Now remove the evidence for `image_free` while leaving its name and
signature untouched. Without another destruction path, stop offering
the owned constructor. The proposed `with contract report c.image`
output should explain the decision in terms of the caller.

```text
Image.load unavailable
  image_load produces an owned Image through parameter 1
  image_free accepts the representation
  missing evidence that image_free destroys the owned Image
  cannot supply Drop on the error exit from Image.resize
```

The report should link each established fact to its source. A programmer
looking at `with analyze` for the thumbnail caller should also see where
the accepted contract puts the drop on each exit.

## Account for every outcome

For every producer, record status, initialized outputs, validity,
ownership before and after, active loans, and cleanup for each permitted
combination. Include partial initialization, throws and cancellation
where the foreign protocol permits them. Model correlated outputs
together. Inspect only storage valid on that path.

For a C pointer out-parameter, [§16.2b.4](../spec/016_ffi.md#162b4-production-and-status)
initializes the slot to null and observes it after the call. With an
established `ok` convention, the four cells are distinct.

| Status | Slot | Consequence |
| --- | --- | --- |
| Success | Resource | Return the owner in `Ok` with its dependencies. |
| Success | Empty | Return `NothingProduced(status)` under the existing producer rule. |
| Failure | Empty | Return `Failed` with the status and any contracted diagnostic. |
| Failure | Resource | An independent failed resource can move into `FailedWithResource`. For a dependent child that cannot escape, finalize it while the parent is live and return `Failed`. |

Without a success convention the modeled result retains the status
and `Option` separately. An in-place initialization failure follows
its own rule. Release the storage without destroying an uninitialized
value. Check both propagation and direct handling of each failure.
The [dependent producer test](../../test/behavior/behav_c_facade_dependent_ok.with)
illustrates the cleanup distinction.

### What SQLite actually returns

The [SQLite registry facts](../../registry/c/sqlite3/facts.with)
select a single-statement operation. Three decisions explain the short
call `db.prepare(sql)`.

* `rename prepare` supplies the public name.
* `param nByte fixed -1` selects input through the first zero terminator.
  `param pzTail fixed null` declines the position of the unused suffix.
  Neither choice follows from the types of the parameters.
* `from sqlite3_prepare_v2(out param 3)`, `ok SQLITE_OK` and the resource
  clauses establish production, success, dependency and destruction.

The following observations used SQLite 3.55.0 in a fresh project on
macOS arm64 with a development compiler containing the
[fixed function-pointer argument change](https://github.com/withlang-dev/with/commit/7b1effa07).
The caller used today's `use contracts.sqlite3`, opened `:memory:`,
called `db.prepare` for each input and stepped each successful statement.

| Input | Observed result |
| --- | --- |
| `SELECT 4, 5` | A statement. The first step returned 100 and the first column was 4. |
| Empty string | `NothingProduced(0)` |
| `-- comment` | `NothingProduced(0)` |
| `SELECT FROM` | `Failed(1, "near \"FROM\": syntax error")` |
| `SELECT 4; SELECT FROM` | A statement. The first step returned 100 and the first column was 4. |

[SQLite permits success without a statement](https://www.sqlite.org/c3ref/prepare.html).
[D59](../meetings/2026-09-23-D59-ok-projects-a-producer-to-result-r-rerror-the-generated.md)
gives that case a distinct With error. The last row shows a separate
choice. SQLite prepared the first statement and the caller received
no indication of the invalid suffix. A generator cannot infer that a
caller asking to validate a whole script wanted this operation.

This is evidence for the existing C binding. Repeat the table under
`use c.sqlite3` when the proposed package spelling is available.

## Stable generation and updates

Generate a canonical contract and report in a fixed order over the
resolved identities, public paths and clause kinds. Preserve any
producer order with semantic effect, including field layout and argument
positions. Use package-relative evidence locations. Keep timestamps,
host paths, addresses, parallel scheduling and cache hits out of the
canonical output. A cold build and a warm build of the same locked
inputs must agree byte for byte.

**A fresh installation and an update to the same inputs must agree.**
Never feed the old generated names into the new naming algorithm.
Use the old installation to compare results. An intentionally maintained
name can live in a versioned, attributed presentation rule available
to both installations.

Record the dependencies of each decision, including the set searched
for competing names, implementations and applicable evidence. An
unrelated declaration changes none of these for the existing operation.
It cannot change its spelling, receiver, signature or effects. An
addition that introduces a genuine ambiguity is related. Show both
candidates and report the loss of shorthand as a compatibility change.

### What `with update` compares

Compare by defining declaration and public path across the resolved
old and new package versions. Use a producer-supported correspondence
when available. If correspondence is uncertain, report removal and
addition. Never infer nominal type equality from similar signatures.

| Change | Report and action |
| --- | --- |
| Independent addition | List the addition. Existing operations retain their meanings. |
| Removed name, changed receiver, overload choice, result, error or generic requirement | Show the old and new With declarations and affected callers. |
| Same spelling and signature, different defining operation | Report a breaking change. Show both targets and the spelling that still reaches the old operation, if available. |
| Changed fixed value, mutation, borrow origin, retention, validity, destructor, thread or cancellation behavior | Show the changed guarantee even when the signatures print identically. Recheck affected uses. |
| Changed proof, claim, override, runtime identity or reachable implementation | Re-evaluate admission and invalidate dependent compiled code where the assumption no longer holds. |
| Different artifact or generator with equivalent checked meaning | Refresh integrity and cache records. A digest change alone establishes no source incompatibility. |

Report compatibility changes before replacing the lock. Require an
explicit choice for a breaking change. A failed check leaves the old
graph usable. Apply the same comparison when only the toolchain,
profile, registry facts or project contract changed.

For the image example, adding `get_version` is independent. Adding a
second incompatible `Image.resize` candidate changes name resolution.
Changing who owns the image on failure changes cleanup even if the
caller ignores the result. Exercise all three updates and compare
each with a clean installation. In the last case, run both the success
and failure paths with a destruction counter. Require one destruction
in total on each path, including any performed by the library.

### An unchanged caller can call the wrong function

In version 1 of `ink`, the only width query is `ink_image_get_width`.
It returns the width of the visible region. Version 2 adds
`ink_image_width` for the entire image. Both return the same integer
type. Use a fixture with a 320-pixel region in a 640-pixel image.

| With call | Version 1 | Version 2 |
| --- | --- | --- |
| `image.width()` | `ink_image_get_width` returns 320 | `ink_image_width` returns 640 |
| `image.get_width()` | No such member | `ink_image_get_width` returns 320 |

The version 2 naming decision is deterministic. The update is still
breaking. Before replacing the lock, show that `image.width()` would
change targets and offer `image.get_width()` to preserve the original
choice. Verify that declining leaves the old caller returning 320.
After accepting the change, compare the installed interface with a
fresh version 2 installation and run both calls. A check that merely
recompiles the unchanged caller would miss the regression.

## Guarantees that outlive installation

### Specialization

A generator can describe a family of operations without knowing its
future arguments. Retain the defining declaration, parameter constraints
and conditions under which each guarantee applies. Sema checks the
instantiated obligations before accepting a concrete call.

For [`rs.operations`](interop-packages-and-rust-interop.md#c-compile-a-new-instance-from-rust-mir),
install the library first. Then introduce a With resource implementing
the imported `Measure` trait. Verify the associated output, borrowing
and destruction for that type. Refuse a second type with matching
method names and no qualifying implementation. The [Rust importer](interop-packages-and-rust-interop.md#how-with-imports-a-rust-crate)
resolves the Rust facts and prepares the code. Neither call regenerates
the package contract or runs rustc.

### Dynamic dispatch

Before exposing With-owned storage, require one of two conditions.

* The guarantee holds for every implementation reachable by this call,
  including overrides and callbacks the operation can invoke.
* The provider selects and enforces a particular implementation whose
  contract establishes the guarantee. Selection remains valid through
  the last access covered by that guarantee.

Looking up a method, checking its name and then dispatching again is
insufficient. A replacement between the check and the call must never
receive the loan. Bind the checked target where that preserves the
language's dispatch semantics, or use a host mechanism that prevents
an incompatible change. If neither works, retain an opaque object,
make an authorized value conversion or reject the operation. Checking
the return type comes too late to protect the input.

Test two implementations with identical result types. One only reads
the buffer. The other retains it. Change the receiver class, add a more
specific method for a second argument, and replace a method in a live
notebook. Each change must invalidate the affected assumption or leave
the call covered by a common guarantee. Attempt replacement again from
a callback while the call is in flight.

An R [`Summary` method](https://stat.ethz.ch/R-manual/R-devel/library/base/html/Extremes.html)
can change the behavior of `max`. [Julia dispatch](https://docs.julialang.org/en/v1/manual/methods/)
can change when an argument other than the first changes type. A guard
on the receiver alone cannot cover both. Apply the same test to Python
methods, JavaScript property lookup and C++ virtual calls.

### Published With packages

Extend the [With bundle manifest](interop-packages-and-rust-interop.md#calling-a-with-binary)
to carry the foreign assumptions used by compiled code. Include private
callees and the obligations of exported generic bodies. Record the
defining foreign instance and artifact, operation, relied-upon fact,
evidence and author, any override and the proof it answered. Tie this
record to the code and interface fingerprints. A public signature alone
cannot reveal what a private function did with a borrowed pointer.

On installation, resolve the transitive assumptions against the actual
graph and the consumer's trust policy. Preserve the publisher's identity
on a private claim. Accepting it for one package grants no authority to
unrelated calls in the application. If a required fact is absent,
contradicted or inadmissible, reject that binary and identify the
dependency path. Changing the consumer's local WCL cannot repair
already compiled code.

Extend the [`tiles` release test](interop-foreign-ecosystems.md#the-tiles-release-test).
Build a fixture in which the publisher's only basis for lending the
pixels is a private statement about retention. Repeat with an explicit
override answering a contrary proof. Both packages expose the same
`interior_peak` signature. Under a policy accepting only the original
proofs and reviewed registry facts, reject both binaries. Show the
publisher, the exact fact and, in the second case, the contradiction.
As a control, install the version with independently verified borrowing
and check that the interior peak is still 9.

## Acceptance

### A library the generator has never seen

Freeze the generator, generic rules and profiles before choosing a
package for each provider. Have a different evaluator choose a library
absent from the registry and development fixtures. It must have no
handwritten With contract and should exercise production, borrowing
and destruction. Record the upstream version, target, features, public
entry points and an ordinary upstream caller. Cache the inputs, then
disconnect the network.

Apply [the same caller test](interop-packages-and-rust-interop.md#the-same-caller)
to the unseen library.

1. Before running the generator, have the evaluator write a native With
   fixture for the operations justified by the available evidence.
   Record the supporting facts. Run the intended caller against the
   fixture and verify its behavior against the upstream program.
2. Freeze the caller, fixture, inputs and expected observations. Keep
   them outside the generator's inputs. Generate the foreign interface
   offline, with no package-specific fixes.
3. Change only the import. For example, the `ink` control would
   replace `use pictures` with `use c.ink`. Require the rest of the
   file to remain byte for byte identical. Compare results, failures,
   mutation, view validity and cleanup on ordinary and early exits.
4. Count a required rename, extra argument, wrapper or changed error
   check as a deviation even when a modified caller would run. Record
   missing evidence separately from a missed transformation. Never
   weaken a safety check to make the fixture pass.

Keep `ink` and other known controls separate from the unseen library.
One control should contain a misleadingly named function that would
make an unsafe constructor or destroyer if selected by spelling alone.

Publish counts with the declaration inventory and reasons for every
exclusion. Count one defining operation once, even if it has several
aliases. Report generic families and the concrete cases exercised
separately.

| Measure | What to record |
| --- | --- |
| Reach | Safely callable, available only through checked opaque operations, raw and unsupported, as disjoint counts out of all public operations |
| Idiomatic use | Expected calls accepted unchanged, deviations and the exact spelling or argument the caller had to supply |
| Evidence | Grants by source, missing facts, ambiguities, unsupported WCL subjects and provider limitations |
| Manual work | Package-specific rules, patches or contract lines needed after the blind run. Report a curated rerun separately. |
| Soundness | Unsupported grants, lost outcomes, invalid accesses, duplicate destruction and silent substitutions. Each count must be zero. |

Reject a generator that passes by declining every operation. The
reference set must include demonstrably safe calls and at least one
relationship the generator should recover. An evidence gap is an
honest reason to narrow an interface. Failing to use available evidence
is a missed capability. Once a library has informed a change, keep it
as a regression fixture and choose a new unseen library for the next
blind run.

### Four reductions with different answers

Compare default reductions of plain one-dimensional floating-point
inputs, without an initial value, custom comparator or missing-value
filter. These are **expected outcomes for differential tests**. The
four With providers have not been demonstrated together.

| Input | [NumPy `max`](https://numpy.org/doc/stable/reference/generated/numpy.max.html) | [D3 `max`](https://d3js.org/d3-array/summarize#max) | [R `max`](https://stat.ethz.ch/R-manual/R-devel/library/base/html/Extremes.html) | [Julia `maximum`](https://docs.julialang.org/en/v1/base/collections/#Base.maximum) |
| --- | --- | --- | --- | --- |
| 2, 5, 3 | 5 | 5 | 5 | 5 |
| Empty numeric input | `ValueError` | `undefined` | `-Inf` and a warning | `ArgumentError` |
| 2, NaN, 3 | NaN | 3 | NaN | NaN |

Capture the [R warning](https://github.com/wch/r-source/blob/trunk/src/main/summary.c)
as well as the result. Add an R vector containing both `NA` and NaN
and expect `NA`. Add a [Julia vector containing `missing`](https://github.com/JuliaLang/julia/blob/master/test/reduce.jl)
and expect `missing`. Compare NaN by classification. Check that the
chosen With representation can distinguish all states observable in
each API. An absent answer, a missing observation, a numeric NaN,
a thrown exception and a failed With conversion have different meanings.

### Reproducibility and release checks

* Shuffle discovery order without changing declaration semantics.
  Vary worker count, cache state and installation path. Compare the
  canonical contract, report, interface and fingerprints.
* Run the `ink` naming cases in every declaration order. Include a
  fixed `get_width`, two equally ranked candidates and a collision
  introduced by restoring a word. Require the same names and
  diagnostics in every order. Keep `get_next_id` intact when its
  mutation is known and when its effects are unknown.
* Compare the verifier's effective guarantees before and after removing
  an explicit `lend`. Then remove its supporting evidence as well.
  Check that an implied assertion cannot survive without attribution.
* Remove one proof, then introduce a conflicting annotation, two
  matching profile rules and a name collision in separate runs.
  Check the exact operation that loses a guarantee or shorthand and
  confirm unrelated operations are unchanged.
* Exercise a cold install, an update and a restore of the same final
  graph. Change only the generator version in a separate test. Compare
  the semantic report before accepting the new lock.
* Install without a registry entry. Disable the generator after
  installation. Check completion, import and a new concrete caller
  offline. Verify that no build script or dynamic initializer ran
  during lookup.

Start with the existing SQLite contract, the image fixture and the
first Rust specialization. They exercise presentation, outcomes and
conditional facts before another hosted runtime is needed. Require
the dispatch, publication and blind tests as each provider arrives.
Report exactly which operations ran. A generated contract that passes
the verifier is only the beginning of the test.
