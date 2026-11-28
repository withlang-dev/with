# D258 — `retain <fn>` Resource Clause and CoreFoundation Convention Profile (Delegated; #357)

- **Date:** 2026-11-28
- **Status:** Delegated under D237 (mission-settled; Eric vetoes by revert)
- **Tracking:** #357

## Decision

1. Add `retain <fn>` as a WCL resource clause (`destruction` / ownership group in §31.5) and `<name>: retain <pattern>` as a `c convention` resource rule (§16.2b.12).
   - `retain <fn>` names a 1-parameter C function that accepts the resource's representation (or `void *` / `const void *` for pointer representations, per the C conversion rule in §16.2b.13) and returns an independent `+1` reference (either the representation, `void *` / `const void *`, or a non-pointer status/count).
   - For a non-dependent pointer resource `R`, `retain <fn>` renders `fn retain() -> R` and `impl Clone for R` (forwarding to `self.retain()`), returning a distinct owned `R { repr, live: true }` whose `Drop` calls the resource's `drop` function once. Moving or dropping either wrapper cannot double-release the other.
   - `extends Base` (D255) also inherits `lend` methods uniquely hosted by `Base` onto subtypes, so family-wide accessors taking `CFTypeRef` (e.g. `CFGetRetainCount`) are available on subtypes (`CFString extends CFObject`) with safe upcasting.
2. Ship the CoreFoundation convention profile in `lib/std/conventions/corefoundation/v1.with` (`c convention std.conventions.corefoundation.v1:`) with rules:
   - `release: drop CFRelease`
   - `retain: retain CFRetain`
   - `create: from CF*Create*`
   - `copy: from CF*Copy*`
   - `get: fn CF*Get* lend`

## Mission Fit

- **Law 1** (*The compiler never asks for what it already knows.* Test: *does this make the programmer state something the compiler can establish, or something with no consequence?*) — No. Once a contract adopts `std.conventions.corefoundation.v1` or states `retain CFRetain`, the compiler generates safe `.retain()` / `Clone` and subtype accessors without manual `unsafe` pointer casts.
- **Law 4** (*A fact is inferred only when being wrong cannot create unsafety.* Test: *what happens if this inference is wrong?*) — A wrong retain claim would double-free when two wrappers drop. Retention is never inferred from a function name; it enters safe With only through an explicit `retain <fn>` clause or an explicitly adopted convention profile with unique-or-nothing matching (§16.2b.12) and full provenance in the contract audit view.
- **Law 5** (*Observing is not owning; transport is not duplication.* Test: *does this operation create an owner the type system does not know about?*) — No. Each `.retain()` / `.clone()` invokes the C retain function to mint a genuine `+1` reference tracked by its own `live` Drop-arming bit; borrowing accessors (`lend`) remain non-owning and acquire no `Drop`.
- **Law 12** (*The programmer has the last word on what the compiler cannot see.*) — Adopting `use convention std.conventions.corefoundation.v1` records the exact trusted claim and provenance (`profile:std.conventions.corefoundation.v1:<rule>@...`).
