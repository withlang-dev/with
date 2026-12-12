# D284 — Structural types and typed JSON

**Ruled by Eric, 2026-12-10 and 2026-12-11.** Laws 1, 2, 4, 5, 6, 7, 10
and 14. The [proposal](../proposals/017-structural-types.md) records
the original eighteen rulings and six modifications. Eric blessed the
v7.108 wording on 2026-12-12. The [structural types stack](https://github.com/withlang-dev/with/pull/3918)
implements the ruling.

An alias names existing data. A declaration or `distinct` introduces
identity. Demand can give a literal its identity (D153), but a conversion
cannot silently take one away. A shape's observable order cannot depend
on the target ABI. Names order operations, alignment orders storage and
the program orders evaluation.

Width may observe values or transfer **all** resources by consuming
the whole source (D32). Blanket refusal would require redundant work.
Dropping an omitted resource would be an extra effect (D283). Reject
that case with a destructure showing how to keep the resource.

JSON permissions come from declarations, independently for reading
and writing. A caller's proximity to private fields never changes the
public contract (D100). A writer observes (D110) and can fail. A
reader must keep both numeric value and kind. Widening the large integer
variant to validated exact numbers avoids rounding or refusing valid
decimals. Retain original spelling only where the guarantees require it.

**Delegated under D237 and Law 14 (D283).** The integer token `-0`
uses `Json.Exact(ExactNumber)`. Storing it in `Int` loses its sign,
and writing a decimal would change its kind. Decimal `-0.0` and `-0e0`
already have a signed zero in `Float`.

The reader and the public constructor share one classification. Grammar
alone would permit a caller to wrap `42` as `Exact`, then get `Int(42)`
back after writing and reading it. Require the constructor to reject
any token that would read as `Int` or `Float`. This keeps the same
guarantee for hand-built and parsed values. Revisit storage if
measurements warrant it, preserving these guarantees.

**Review by Eric, 2026-12-12.** A value-only width conversion observes
even a borrowed record or one with its own destructor. Transfer alone
requires an unborrowed owner without its own destructor. Shape bounds
and trait bounds both constrain arguments. Each instantiation checks
the body with the concrete type's visible members.

Dynamic decimals use at most 17 significant digits and reproduce the
value at the token's precision. The [typed reads brief](../proposals/017-structural-types/typed-reads.md)
was ruled A with an exception. Integer tokens must survive exactly,
including at float targets. A fraction or exponent authorizes direct
rounding to the requested float width. Overflow to infinity is an error.

**Final review, 2026-12-12.** Only a named type parameter allows the
body to use other visible members. An implicit shape parameter is
specialized for layout, but exposes only the named fields. Access to
another member is refused at declaration, with the explicit bound as
the remedy. The guidance on optional bounds remains in §11.2. A decimal
of more than 17 significant digits is Exact even for a value such as
`1.00000000000000000` that binary64 represents exactly.
