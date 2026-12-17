# Native imports in an interactive session

The loader has two jobs. It checks which bytes implement a symbol, then
checks how control can return from that implementation. The second check
applies even when the bytes came from the compiler's embedded store.
See [D285, sections 6.2 through 6.4](../completed/017-orc-session-unwind.md#62-four-tier-bundle-admission).

## Stored engines

The reviewed entry list lives in
[`session_engine_contract`](../../src/compiler/SessionAdmission.with).
Each row selects a provider, an exact SHA-256 of its complete manifest and
a fully qualified entry. The loader checks the manifest's target, compiler
ABI, object digest, interface digest and import bindings against the actual
inputs. It walks the undefined references in the authenticated objects,
including archive members. For example, the PNG decoder can reach zlib.
Each such edge also needs a contract. The review covers the pinned inputs
for x86-64 Linux and Windows and arm64 Linux, Windows and macOS. Coverage
of a key is independent of execution evidence on that platform.

These are synchronous Tier C calls. The API returns the following
information to its caller, which applies the API's normal ownership
and error rules after the adapter returns.

| Provider | How the caller detects failure or completion |
| --- | --- |
| BearSSL | The engine state, last error, reset result, decoder event, acknowledged byte count and verification result describe the handshake, records and certificates. Record decryption can return null. The two ChaCha20-Poly1305 tables have typed indirect adapters. |
| PCRE2 | Compilation returns a code pointer or null with an error code and offset. Match, pattern information and substitution return status values. A negative match result distinguishes no match from an engine error. Creation and table allocation can return null. Release operations consume the corresponding resources. |
| lexbor | The parser and tokenizer report a status, an event or a null result. Allocation and lookup return pointers. End of input is a tokenizer event. |
| llhttp | Execution and finish return parser status. Error name, reason and position remain available on the parser. Pausing and input completion use the library's status codes. |
| libspng | Context creation and buffer retrieval can return null. Header, size, decode and encode operations return a status, with a library error string for diagnostics. |
| zlib and minizip | The stream, archive and entry APIs return status, byte counts or a null handle. End of stream, end of archive, insufficient space and corrupt input have distinct results. Checksum calls return values. |
| c_algorithms | Constructors and lookups can return null. Insertion reports success. Removal and traversal return an element, absence, a count or an end position. The allocation test counter is integer data. |
| mlib, stc and tommyds | Searches and iteration return presence, position, end or a null pointer. Insertion reports the library's result where provided. Operations with no failure return require a valid initialized container, valid indices and available storage. |
| compiler_rt_complex | The four scalar complex arithmetic helpers return the floating-point result, including infinities and NaNs. They have no separate error channel. |

For all rows, a void operation with its preconditions met has no supported
recoverable failure. A broken invariant, allocation failure in an operation
with no error return, or a panic inside an engine or one of its callbacks
is terminal. No adapter synthesizes a status. A With panic at this boundary
poisons the session and exits before raising a native exception. Once the
call has returned normally, a caller can release temporary storage and
translate its status into a recoverable With error or panic.

## Control flow and lifetime

The direct adapter has the lowered function ABI and replaces address uses
as well as direct calls. A callback into With runs within the dynamic
extent of its calling engine on the same thread. Re-entry nests another
record. The return adapter must close that thread's innermost token.
An interrupt remains masked until the final return. Other threads can make
progress while a call is active. No reviewed entry authorizes detaching a
worker, suspending through foreign frames or publishing an unguarded callback.

Integer data has no callable edge. The PCRE2 default compile context is
copied as a template by the regex implementation, which installs the
general context's memory control before compilation. An imported function
table needs separate review of each function-pointer layout and call site.
The reviewed BearSSL layouts are checked in `emit_session_record_guards`.

On Linux x86-64, non-PIC archive members can address data through 32-bit
absolute relocations. The compiler scopes low address placement to the
materializing thread for the candidate, including its root's shared unwind
references. JITLink retains responsibility for final page protections,
frame registration and release. A failed mapping or relocation aborts
publication.

An unknown entry, artifact mismatch or missing adapter is a Tier D
diagnostic. Changing a digest alone cannot extend this review. The loader
does not write the store, migrate source or use an AOT result as an ORC
observation.
