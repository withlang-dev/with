# D284 — Structural types and typed JSON

**Ruled by Eric, 2026-12-10 and 2026-12-11.** Laws 1, 2, 4, 5, 6, 7, 10
and 14. The [proposal](../proposals/017-structural-types.md) records
the original eighteen rulings and six modifications. The language and
library are pending implementation. The draft words require review.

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

The spelling of that variant, the treatment of integer `-0`, the
constructor's domain and the precise specification words are proposals.
Revisit the representation
if measurements warrant it, preserving the guarantees.
