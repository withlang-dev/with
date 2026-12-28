# D286 — Interactive session semantics (persistent locals, rebinding, versioned calls)

**Amended by D296 (2026-12-27):** a change that invalidates earlier code is no
longer rejected before publication; that code is stopped when it runs. A
replaced value lives until a suspended task or generator is done with it, and
`with run` may refuse at compile time what a session allows.

**Blessed by Eric, 2026-12-14.** Normative wording for the remaining interactive
language clauses in [017-jupyter.md §2.1](../completed/017-jupyter-engine.md#4-language-semantics)
landed in specification v7.110:

- **Persistent locals ([§29.15](../spec/029_lexical-and-binding-rules.md#2915-scripts-top-level-statements), [§9.1c](../spec/009_functions.md#91c-global-declarations)):**
  Interactive submissions execute in a persistent frame whose top-level bindings
  are session-frame locals with ordinary move, initialization, and destruction
  rules. Imported module globals retain D52 unchanged. Helpers capture frame
  locals under D184; moves, retypes, or mutability changes that invalidate live
  dependents are rejected before publication. Cell-top-level views end at the
  submission boundary.
- **Interactive rebinding ([§29.8](../spec/029_lexical-and-binding-rules.md#298-no-shadowing), [§29.15](../spec/029_lexical-and-binding-rules.md#2915-scripts-top-level-statements)):**
  A later submission may replace a top-level binding by a fresh declaration.
  The initializer sees the previous binding and the new generation becomes
  visible after successful initialization. Each `let` remains immutable. Within
  a single submission and in all ordinary scripts, §29.8 and §29.15 (D184, D220)
  apply unchanged.
- **Versioned calls ([§9.1](../spec/009_functions.md#91-functions), [§9.3a](../spec/009_functions.md#93a-methods-as-values)):**
  Calls and stored safe function values crossing a replaceable session boundary
  follow same-ABI replacements at every optimization level. Active frames finish
  their entered version. A changed signature creates a new binding for
  subsequent submissions (no ad-hoc overloading) while pinning earlier callers
  to their original ABI version. Ordinary scripts and compiled modules keep
  direct resolution.
- **One-way script guarantee ([§29.15](../spec/029_lexical-and-binding-rules.md#2915-scripts-top-level-statements)):**
  A script passing Restart and Run All produces the same explicit output and
  effects under `with run`; automatic presentation of a final expression belongs
  to the interactive client and preserves observable effects.

Extends D52, D184, D220, and D285. Tracked in `#3994`, `#3995`, and `#3996`.
