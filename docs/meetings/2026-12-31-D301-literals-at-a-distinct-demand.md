# D301 — Any literal at a matching distinct-type demand takes the distinct type

**Laws:** 1, 2, 14 (`docs/mission.md`).

**Date:** 2026-12-31. **Status:** ruled by Eric (extends
[D153](2026-10-23-D153-a-literal-at-a-distinct-numeric-demand-takes-the-distinct-type.md)
and [D284](2026-12-11-D284-structural-types.md); v7.118, §4.5).

## Context

D153 allowed unsuffixed numeric literals (`0`, `2.5`) to take a demanded
distinct numeric type (`let m: Meters = 2.5`), and D284 allowed brace literals
to construct a demanded distinct shape directly (`let p: MyPair = { a: 1 }`),
but string literals (`"lit"`) and boolean literals (`true`/`false`) were still
rejected at a distinct demand (`const N: Name = "lit"` / `let f: Flag = true`),
forcing redundant `"lit" as Name` ceremony even when the target type was
already stated by the binding, parameter, return type, field, or container.

## Ruling

Eric (2026-12-31): requiring `"lit" as Name` where `Name` (`distinct str`) is
demanded violates `docs/mission.md` (Laws 1 & 2); the compiler knows `"lit"`
coerces cleanly to `Name`, and an error should only occur when the literal
cannot cleanly become the demanded distinct type.

- **Literals:** A string literal where a distinct type over `str` (or a view
  `&Name`, `Option[Name]`, `Result[Name, E]`) is demanded takes that distinct
  type directly; likewise a boolean literal (`true`/`false`) at a distinct
  `bool` demand, alongside D153's numeric literals and D284's brace literals.
- **Guardrail preserved:** An already-typed value (`let s: str = "lit"; let n:
  Name = s`, or two distinct types over `str`) still requires explicit `as`,
  preventing accidental mixing of typed values.
- **Explicit `const` casts:** Explicit `as` casts into/out of distinct types
  (`const N: Name = "lit" as Name`, `300 as Small`, `256 as Flag`,
  `Pair { ... } as MyPair`) are also supported in `ComptimeEval`, LLVM static
  global emission, and `CCodegen` (§4.2.6 item 5, D281).
