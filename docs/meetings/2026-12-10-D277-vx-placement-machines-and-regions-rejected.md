# D277 — vx (placement, machines and regions as language features) is rejected

- **Date:** 2026-12-10
- **Status:** Ruled (Eric): "vx is rejected. delete it"
- **Proposals deleted:** `docs/proposals/vx.md` (the checker),
  `docs/proposals/vx-dispatch.md` (running placed code on a device),
  `docs/proposals/vx-frontier.md` (what the two would make possible)

## Decision

With does not take placement as a type fact, machine descriptions, `on`
regions, per-processor instantiation, capacity admission or device dispatch
into the language. The three proposals are deleted; this record is what
remains of them, and git keeps their text.

## Context & Reasoning

The proposals asked for the memory space a value lives in and the processor
code runs on to be facts the compiler checks against a declared machine,
with a host-lowered checker first and device dispatch as a later, separate
decision. The review Eric accepted on 2026-12-10 gave these reasons against:

1. The checker alone checks programs that cannot run on a device. The bugs
   it refuses exist only once code runs there, which is dispatch, and the
   dispatch proposal itself called that "a standing tax" on every later
   language change for a one-person project.
2. It is a second type system: a space on every pointer, reference and
   slice, a function instantiated per processor, region syntax, a kernel
   sub-language with its own disjointness rule, a machine-file format,
   routing, and a capacity analysis. Every later ruling on views, origins
   and iteration would need a second answer for placement.
3. Most of what it promises is expressible today in a library: a buffer
   type with its space as a type parameter, a transfer that consumes, an
   asynchronous transfer that is a task to await, and device memory freed
   through a contract. Ownership and the contract language (§31) already
   enforce those.
4. The one check a library cannot make, capacity admission folded across
   calls, held for static sizes only; the proposal said the first real
   kernel would need the dynamic case, and left its rule open.
5. Its first customer, Crux, is a demo plan that was to be rewritten once
   vx existed. Nothing in the v0.17 plan asks for it.

## If the need returns

Write the placed-buffer types and consuming transfers as an ordinary
package over a contract for one vendor's driver API, and port one real
kernel path onto it. The placement bugs that still get through are the
list of what needs the compiler. That list is the brief; this record is
reopened by it, not by the deleted designs.
