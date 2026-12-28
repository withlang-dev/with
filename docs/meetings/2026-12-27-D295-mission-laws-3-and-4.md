# D295 — The mission's Laws 3 and 4: the stage that computes a fact rejects on it, and a proof covers only the code it has seen

**Laws:** 3, 4 (`docs/mission.md`).

**Date:** 2026-12-27. **Status:** ruled (Eric: "I approve the mission.md
change"). Amends D65: its smell test, and its clause that Sema alone decides
whether a program is accepted.

## Decision

Two laws of `docs/mission.md` change. The words are the ruling.

- **Law 3.** "Sema owns meaning; MIR owns control flow and drop points;
  codegen owns representation. One stage computes each fact and rejects on
  it; no other stage reconstructs, predicts or overrides it. Others may
  verify it, and a failed verification is a compiler bug. *Test: do two
  stages work this out, or does a stage decide something it doesn't own?*"
- **Law 4, added.** "A proof covers only the code it has seen. Code it has
  not seen must be bound by a contract or checked when it arrives."

Law 2 lists six features and said five; the count is corrected.

## Why

- **Law 3** let a later stage verify, and its test ("if deleting this
  downstream code could change which programs are accepted, the boundary is
  wrong") said that stage may never refuse. It gave MIR the drop points,
  which safety depends on, and no way to judge by them. It forbade a later
  stage to reconstruct an earlier answer and was silent on an earlier stage
  predicting a later one.
- **Law 4** accepted "a proof" without saying what the proof must cover. "No
  code that can still run touches this" passed.

Both came from asking why each fix to the session engine exposed more holes.

## Alternatives

- Law 3 with the test "does lowering change what is accepted?": it brings
  back the contradiction, since MIR is a lowering and rejects on drop points.
- Law 4 with "or be checked where it is relied on": it lets any static proof
  be replaced by a check at run time. Which guarantees may be checked at run
  time is a separate question the mission does not yet answer.

## Not decided here

- A sentence for Law 6 was approved with these two: "A function value, a
  trait object and a destructor hide their bodies too, so what the body
  touches travels with the value." It is held back. A review before landing
  found that under Law 6's own test ("Then spell it") it would make the
  programmer write what a function value touches. It goes back to Eric.
- Whether a top-level binding that a function names may be moved out (D184,
  D286, D287).

## Reopen if

A sound design is refused by one of the two laws.
