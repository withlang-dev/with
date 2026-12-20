# Jupyter session interfaces, revision 1

This is the implementation map for [proposal 017, section 13](017-jupyter.md#13-interface-ownership-and-conformance).
The proposal, D285 and D286 govern behavior. This map identifies the
implementations and fixtures that have to change together. It describes
the Linux x86-64 implementation in PR #4026 and its follow-ups.

## Execution

`session_engine_create` selects the executable, project and optimization
level. Submit one complete UTF-8 source with `session_engine_submit` and
keep the returned engine even on failure. `SessionSubmitResult` reports
the internal submission ID, execution count, published revision, output,
result and error. History can be disabled. The execution count can repeat.
Never use it to look up a source version.

The standalone kernel fixes its import root at startup. A private
embedded project stays inside that root even if native code changes the
working directory or the manifest disappears. The package commands
report a missing manifest until it is restored. The RUN-004 test in
JupyterGateD1 checks this boundary with a real change of directory.

Read `session_engine_snapshot` for the catalog and `session_engine_metrics`
for JIT resources. One executor owns publication. A rejected candidate
leaves the previous revision usable. After a caught panic, consult the
returned state before proceeding. After poisoning, discard the process.
A refusal from `session_engine_dispose` can indicate a retained native
callback. Freeing the context or unmapping its trampoline then would
leave the native caller with a dangling address.

The executor joins tasks before releasing ordinary frame owners. On
Linux a successful `dlclose` releases the session's reference. A loader
policy such as `NODELETE` can retain the image. The session reports
continued residency by path after checking with `RTLD_NOLOAD`.

Suspended tasks keep their own call sites, locals and continuation
operands. The task's pin identifies its code version even when the first
poll occurs after replacement. The runtime records the origin before
cleanup can change the active stack. The session copies that origin into
the diagnostic before discarding a retired catalog entry.

| Producer and consumer | Positive and adversarial fixtures |
| --- | --- |
| SessionEngine passes a catalog and typed slots to the inspector and debugger | SessionEngineGate uses a saved binding, moves it, checks the original move site, rebinds it and counts its destructors. |
| SessionEngine and OrcSession publish versioned function addresses | `session_replaced_frame_test.with` replaces a callee during its native invocation. SessionEngineGate covers retained callers of an incompatible signature and release of the old version. |
| MIR and SessionUnwind transfer cleanup obligations, interrupt epochs and logical failure IDs | `__d285-gate-a4` checks real cleanup at both optimization levels and process termination on contained panic. SessionEngineGate interrupts three nested async frames. |
| Compilation supplies entry proofs to SessionAdmission before ORC publication | The A4 fixtures use real object bytes and tamper with their identities. The session gate requests an absent entry and checks that no candidate is published. |
| The C bridge and session linker resolve exact providers and adapters | The session gate changes a provider, exercises a retained callback and checks static and shared selection. See [native imports](../toolchain/session-native-imports.md) for the per-engine status channels. |

## Client interfaces

Editors use the same kernel requests as other frontends. Submit cells
on Shell. Use `complete_request`, `inspect_request` and
`is_complete_request` against that session. Use Control for debugging,
interrupt and shutdown. A synchronous execution request on Control
during a cell could wait for the very executor servicing that cell.
The kernel rejects it with `UnsupportedFeature`. An ordinary editor
document has no implicit execution rights in a running session.

The [Debug Adapter Protocol](https://microsoft.github.io/debug-adapter-protocol/specification)
uses a separate sequence for each sender. The adapter starts at 1 and
counts both Control replies and IOPub events. A response echoes the
client's number in `request_seq`. The `initialized` event follows the
initialization reply. `jupyter_debug_order` checks a sequence of 13
messages, including a failed request while the executor is paused.
The process gate checks both output files for private data after a
double panic terminates a separate kernel.

When an incompatible replacement leaves old callers bound to an
earlier signature, the Shell reply carries their descriptions in
`with_stale_callers`. A non-silent request also produces a stderr
notice. Publication survives a subsequent runtime failure. The signed
`jupyter_conformance` scenario checks normal and silent publication.

Command-only submissions have their own source IDs, allocated downwards
from the largest exactly representable JSON safe integer. A timed
program uses its compiler submission ID. Stored history charges the
original source, result or error summary, result class and request
metadata to its byte limit. History replies keep the Jupyter row format.

The implicit result renderer borrows the value. Reading an existing
place preserves its owner. A temporary is dropped after rendering.
When a record's display method would cause an external effect, the
compiler can render its labeled public fields if each formatter passes
the effect check. An unavailable or unsafe presentation reports the
original type and expression. The signed client checks owner lifetime,
explicit output, hidden file effects and nested record and table fields.

On Linux the standalone process drains stdout and stderr throughout
the kernel lifetime. The kernel keeps partial UTF-8 bytes across display
events and reports malformed or truncated sequences with byte positions.
After a request has ended, unattributed output has an empty parent.
The reader charges both descriptors to a shared allowance. Display
bundles and results reserve their bytes while the reader holds the same
lock used to measure stream positions. Bytes beyond the limit are
drained and discarded. The publisher reserves a truncation notice.
While the main result awaits publication, each user expression can
use only the remaining space. The D1 checks measure the retained bytes
and separately verify signed replies under each limit.

JupyterGateF checks late output and interrupt expiry. A blocked native
call triggers a Control message addressed to the interrupting client
and an IOPub error for the execution. Shutdown has a deadline even if
the executor is still blocked.

| Producer and consumer | Positive and adversarial fixtures |
| --- | --- |
| std.net and ZMTP return normalized readiness, multipart frames or a transport error | The network fixtures cover EINTR, descriptor reuse and late fragments. JupyterProtocolGate fills a subscriber socket and checks delivery to a second peer. |
| JupyterProtocol and JupyterKernel exchange signed Jupyter 5.5 envelopes | The protocol gate checks the signed lifecycle, rejects altered frames and verifies IO routing. The libzmq channel and browser UATs exercise independent clients. |
| The runtime supplies MIME bundles to the kernel. Inspection reads bounded snapshots | JupyterGateD1 renders tables, catches formatter panics and rejects malformed images. |
| JupyterDebugger maps submitted source and recorded events to Control DAP | JupyterGateD2 checks stepping, branch results, repeat file writes and rejected restoration. The debug session UAT checks actual breakpoint position, continuation, interruption and an independent task. |
| The kernel installer and platform probe serve the CLI and JupyterLab | `kernel status` probes transport, authentication, ORC unwind and source maps. JupyterGateF checks stale installations and a clean retry. The browser UAT uses a private prefix. |

## Errors

Use the [AGT-002 taxonomy](017-jupyter.md#13-interface-ownership-and-conformance).
`CompileError` and `LinkError` distinguish checking and materialization.
`OwnershipError` reports an invalidated binding or a blocked transition.
`RuntimePanic` and `Interrupted` indicate different unwind outcomes.
`UninterruptibleNativeCall` reports an expired grace period.
`UnsupportedFeature`, `StaleVersion` and `ResourceLimit` distinguish an
unavailable operation, an obsolete definition and a resource bound.
`ProtocolError` and `SecurityError` distinguish malformed input from
failed authentication. An invalid signature does not authorize a reply.
`PoisonedSession` requires a replacement process.

For a failed session submission, the Shell error reply and non-silent
IOPub error share `ename`, `evalue`, `traceback` and `with_diagnostic`.
The latter is a JSON object. The client can use these fields without
parsing the human-readable message. The traceback starts with the error
class so clients displaying only that list can identify the failure.

| Field | Meaning |
| --- | --- |
| `version` | Integer 1 for this record format |
| `submission_id` | Internal source identity in this session |
| `execution_count` | Execution counter observed by the request |
| `phase` | Session, admission, parse, sema, ownership, compile, link or execute phase, lowercase |
| `line`, `column` | One-based position in the submission. Columns count Unicode scalars. A zero indicates unavailable coordinates. |
| `related_submission_id`, `related_line` | Origin of a move, expired view, blocked replacement or failing helper. Zero indicates unavailable information. |

For a panic, the primary position identifies the executing statement in
the submitted cell. When a helper fails, the related position identifies
its implementation before unwind removes the frame. The protocol gate
checks the record on a signed reply. The session gate covers parser
positions, non-ASCII text, imports, moves and nested runtime failures. The
[verification record](017-jupyter-verification.md) tracks outstanding
coverage separately from this API description.
