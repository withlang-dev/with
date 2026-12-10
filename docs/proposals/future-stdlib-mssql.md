# `std.mssql`: Microsoft SQL Server from the standard library

**Status (2026-12-10): one plan, partly built, route not chosen.** This
file replaces two documents written on 2026-10-09, a plan (`mssql.md`) and
a protocol design (`tds.md`); the design is the last part of this file.
Three things have happened since they were written, and the sections below
are rewritten around them:

1. **The source changed.** On 2026-10-18 Eric named
   [microsoft/mssql-rs](https://github.com/microsoft/mssql-rs) (MIT) as the
   source to port, in place of a build from the specification alone (D123).
2. **A module landed.** `std.mssql` exists (#3762): 2,798 lines in five
   files, with one behavior test.
3. **How to port is open.** By hand, or with a Rust-to-With migrator that
   Eric is considering (2026-12-10) and has not decided on.

**Decided 2026-12-10 (Eric): the interface is the standard library's, the
driver is a first-party package, and the full port is after v0.17.** The
standard library owns what a `from` query targets, a provider interface;
the SQL Server driver plugs into it and is fetched by `with get`, with no C
library and nothing to install. In v0.17 the client that exists serves as
`from`'s second SQL backend (`017-plan.md`). This file is the plan for what
comes after: the full port of the protocol core and its tests. It waits on
the decision about a Rust-to-With migrator, whose first corpus that core
would be; if there is no migrator, it is a hand port. The module is still
`std.mssql` today, and this file keeps its name until it moves.

**Why:** a customer needs With programs to talk to Microsoft SQL Server
with no setup, the way `std.http` talks to a web server.

## What the user writes

```
use std.mssql

fn main:
    let db = Connection.open("server=db.example.com;database=orders;user=app;password=…")?
    let rows = db.query("select id, name, total from orders where total > @p1", [100])?
    for row in rows:
        print(f"{row.int("id")} {row.str("name")} {row.decimal("total")}")
```

The program writes no `unsafe`, installs nothing and links no C library.
TLS is on by default. Parameters are always sent as parameters, never
spliced into the SQL text. Errors carry the server's message number, state,
severity and text.

## Licensing

**FreeTDS is LGPL and is never read.** A migration or a hand port made
while reading it is a derived work that stays LGPL. Eric (2026-10-09): "we
need to implement it fresh from the specification, and from the external
facing interfaces, specifications, and documentation of freeTDS. I'll not
be encumbered with lgpl." That rule stands: nobody working on `std.mssql`
reads FreeTDS's source, headers or tests, nor those of any other GPL or
LGPL client.

**Permissive drivers may be read and ported from (D123).** The source of
record is mssql-rs (MIT, Copyright (c) Microsoft Corporation). Others that
may be consulted for behavior: `mssql-jdbc` and `SqlClient` (MIT),
`go-mssqldb` (BSD-3-Clause), `tedious` (MIT), `tiberius` (Apache-2.0).
Microsoft's Open Specifications (MS-TDS, MS-NLMP) and the SQL Server
documentation remain the reference for what the protocol means.

**The notice is owed and is missing.** D123 requires that anything ported
or closely followed be recorded in `lib/std/mssql/THIRD_PARTY` (source,
file, license, copyright notice) in the commit that adds it. The module's
header says it is "ported from the MS-TDS specification / mssql-tds
architecture", and that file does not exist. Adding it is step 0 below.

## The source: mssql-rs

Read at commit `c9a755a3` in `.reference/mssql-rs`, 2026-12-10. The crate
that matters is `mssql-tds`: 192 files and about 146,000 lines under `src`,
of which roughly 71,000 are production code and 75,000 are tests written
in the same files (an estimate: everything after a file's first
`#[cfg(test)]` counted as test). Another 36,500 lines of integration tests
need a live server. It is growing: D123 measured 52,000 production lines
on 2026-10-18.

It divides into two halves.

| | Protocol core | Platform layer |
|---|---|---|
| Directories | `token`, `datatypes`, `message`, `io`, `query`, `cursor`, `error`, `handler` | `connection`, `security`, `connection_provider` |
| Lines, tests included | about 61,000 | about 78,000 |
| `unsafe` | 13 | 284 |
| Hand-written futures (`Poll::`) | 0 | 231 |
| In-file tests | 1,478 | about 1,490 |

The core is plain protocol code with linear `async`: read an integer, read
a string, build a token, encode a value. Its tests build synthetic packets
and need no server. **The core and its tests are what gets ported.**

The platform layer is four TLS engines (SChannel, Apple's
Network.framework, OpenSSL, native-tls), SSPI and GSSAPI through foreign
calls, Windows CNG, named pipes and LocalDB. **None of it is ported.**
`std.tls` and `std.net` take its place. The client logic that sits above
the transports (`tds_client`, bulk copy, session recovery, failover) is
ported after the core.

## What exists, and what it lacks

`lib/std/mssql.with` and `lib/std/mssql/{packet,login,tokens,types}.with`:
packet framing, PRELOGIN and LOGIN7, the token stream, the common types,
SQL and Entra ID (FedAuth) login, TDS 7.4 and 8.0 over `std.tls` (BearSSL,
TLS 1.2), routing redirects, batches, `sp_executesql`, stored procedure
calls, transactions and cancel. `Config`, `Connection`, `Row` and
`QueryResult` are the public types.

Against the source it has about a twentieth of the code and none of the
tests. Missing, judged from the source's file names and not yet from its
behavior: bulk copy, cursors, session recovery, multi-subnet failover, data
classification, Always Encrypted, and `varchar` in code-page collations.
Missing from the original plan: NTLMv2, a test-server lane, `uat/mssql.uat`
and benchmarks.

## The open choice (Eric's)

1. **Port by hand.** Bottom-up through the core, each layer's tests first.
   Needs no new tool.
2. **A Rust-to-With migrator**, with the core as its first corpus. Under
   consideration, not decided. The core needs few of Rust's hard features;
   what it does need is listed under step 1.
3. **Link the vendor's driver.** Raised on 2026-10-18: the repository's
   `mssql-odbc` crate exports the ODBC entry points as a C library, which a
   contract could present. It needs a Rust toolchain or pinned binaries,
   which the project has none of (upstream publishes no releases), and it
   breaks "links no C library" above. Recorded in D123; not pursued here.

Step 1 below serves both of the first two routes.

## Work, in order

0. **The notice.** `lib/std/mssql/THIRD_PARTY`, naming mssql-rs, its
   license and copyright.
1. **The `token` layer, ported by rule, with its tests.** 25 files, 9,352
   lines, tests included. Translate it mechanically and write down each
   rule as a migrator would apply it, then run the ported tests. This gives
   `std.mssql` tests it lacks, and the list of constructs that needed
   judgment is the evidence for or against route 2. What the core uses of
   Rust: `async_trait` (60 places), `derive` (212), `bitflags!` (9),
   logging macros (111), generic functions with trait bounds, `Arc` (30),
   `Box<dyn …>` (26), lifetimes (234 mentions), and `tokio` I/O calls
   (390), which map onto `std.net` and tasks.
2. **`io`, then `datatypes`, then `message`**, each with its tests, by
   whichever route step 1 favours. `datatypes` brings the code-page
   collations (the source uses `encoding_rs` in 104 places; With needs an
   equivalent).
3. **The client:** `tds_client`, bulk copy, cursors, session recovery,
   failover, over `std.net` and `std.tls`.
4. **Authentication beyond SQL and Entra ID**, by customer need: NTLMv2
   (MD4, MD5 and HMAC-MD5 in `std.crypto` from their RFCs, then MS-NLMP),
   Kerberos through the host's GSSAPI.
5. **A live server.** SQL Server 2022 in its Linux container on the Linux
   host, as a lane, not every battery. Then `uat/mssql.uat`: a fresh
   project that creates a table, inserts with parameters and reads it back.
6. **Benchmarks** against a reference client on the same server: connect
   and login, a 100,000-row fetch, 10,000 parameterized inserts.

## Scope

**First release.** TDS 7.4 and 8.0. SQL Server logins and Entra ID tokens;
NTLMv2 for domain accounts. TLS on by default with certificate validation,
and a `trust_server_certificate` option that is off by default. The common
types: the integers and bit; decimal, numeric, float, real, money; the
character and binary types and their `max` forms; date, time, datetime,
datetime2, datetimeoffset; uniqueidentifier; NULL as `Option`.
Parameterized queries, multiple result sets, row counts, server messages,
transactions. Azure SQL routing.

**Later, by customer need.** Kerberos. MARS. Bulk copy (present in the
source, so it may come with step 3). Always Encrypted. Table-valued
parameters.

## What `std` must supply

- **`std.tls`.** It runs over the migrated BearSSL engine and speaks TLS
  1.2, both inside PRELOGIN packets (TDS 7.x) and directly on the socket
  (TDS 8.0). SQL Server 2022's strict mode prefers TLS 1.3, which BearSSL
  does not have; whether 1.2 suffices for the customer's servers is a
  question to answer with the live-server lane.
- **`std.crypto`:** MD4, MD5 and HMAC-MD5 for NTLMv2.
- **Character sets:** conversion for code-page collations.
- **`std.decimal`, `std.guid`, `std.time`:** present (D123 made them std
  modules).

## Risks

- **The source moves.** It grew by half in two months. A port is pinned to
  a commit, recorded in `THIRD_PARTY`, and moved deliberately.
- **A port without the tests finds the corner cases again.** The tests come
  first in every step.
- **A live server in CI** runs in a lane; the synthetic-packet tests run
  everywhere.
- **The FreeTDS rule** holds only if nobody on the work reads its source.

## Protocol design

Written 2026-10-09 as `tds.md`, before the source of record was chosen. It
describes the client by the sections of MS-TDS it implements and is kept as
the map from the specification to the module; where it and the ported
source differ in structure, the source's structure wins.

### Shape

```
std.mssql                 the user's API: Connection, query, Rows, Transaction, MssqlError
std/mssql/internal/
    transport.with           byte streams: TCP, TLS on TCP, TLS inside PRELOGIN
    packet.with              the 8-byte header, messages split and joined
    prelogin.with            PRELOGIN options and the encryption decision
    login.with               LOGIN7, FeatureExt, password obfuscation
    tokens.with              the token stream, pulled one token at a time
    types.with               TYPE_INFO and value decoding and encoding
    request.with             SQL batch, RPC (sp_executesql), ALL_HEADERS, attention
    session.with             the client state machine, ENVCHANGE state, routing
    ntlm.with                MS-NLMP (phase 5)
```

`internal` modules are reachable only from `std.mssql` (D100). The user
never names a packet, a token or a TDS version.

### The client state machine (MS-TDS §3.2)

A connection is one value of an enum whose variants are the spec's client
states:
- Sent Initial PRELOGIN;
- Sent TLS/SSL Negotiation;
- Sent LOGIN7 (with SPNEGO, or with Federated Authentication, later);
- Logged In;
- Sent Client Request;
- Sent Attention;
- Routing Completed;
- Final.

Each transition is a `match` arm that consumes the old state and returns
the new one, so a message that is illegal in a state does not type-check
as a call in it. One request is in flight per connection (no MARS in the
first release).

### Transport and encryption

Three transports implement one `Transport` interface (read, write, close):
1. **TCP**, for the unencrypted phases and for a server that explicitly
   allows plaintext.
2. **TLS on TCP**, for TDS 8.0 (`encrypt=strict`). TLS starts right after
   the TCP connect. The client offers the ALPN protocol `tds/8.0` (MS-TDS
   §1.7: a server that sees no ALPN assumes TDS 8.0), and PRELOGIN then
   runs inside TLS.
3. **TLS inside PRELOGIN**, for TDS 7.x. After the cleartext PRELOGIN
   exchange agrees on encryption, the TLS handshake records travel as the
   data of type-0x12 (PRELOGIN) packets (MS-TDS §2.2.6.5); after the
   handshake the session continues as TLS on the TCP stream.

`std.tls` gains the ability to run its handshake over any `Transport`.

**The encryption decision.** It follows MS-TDS §2.2.6.5's tables, with the
client's policy chosen by `encrypt=`:
- `strict` (the default when the server supports TDS 8.0): transport 2.
- `mandatory`: send ENCRYPT_ON (0x01). Encrypt the whole connection if the
  server answers ENCRYPT_ON or ENCRYPT_REQ. Terminate if it answers
  ENCRYPT_NOT_SUP.
- `optional`, which must be asked for: as `mandatory`, but a server that
  answers ENCRYPT_NOT_SUP is used in plaintext. The client never offers
  ENCRYPT_OFF, the mode in which only the login packet is encrypted.

Certificate validation is on in every encrypted mode:
- the host's trust store;
- the hostname, or `host_name_in_certificate`;
- expiry.

`trust_server_certificate=true` exists for development and is refused
together with `strict`.

### Packets (MS-TDS §2.2.3)

A message is a sequence of packets, each with an 8-byte header: type,
status, length (big-endian), SPID, packet id, window. The last packet sets
the end-of-message status bit.
- **Writing:** a message is split at the negotiated packet size (4096 until
  an ENVCHANGE says otherwise), and the packet id counts up and wraps.
- **Reading:** packets are joined into the message the token reader sees.
  A row is read in place where it lies inside one packet and copied only
  when it spans packets.
- **Cancel:** an attention packet. Results are then read and discarded
  until the DONE that acknowledges the attention.

### PRELOGIN and LOGIN7 (MS-TDS §2.2.6.5, §2.2.6.4)

**PRELOGIN** sends these options:
- VERSION (0x00, first, required);
- ENCRYPTION (0x01);
- INSTOPT (0x02), the instance name;
- THREADID (0x03);
- MARS (0x04), off;
- TRACEID (0x05), a fresh connection id;
- TERMINATOR (0xFF).

The client terminates when INSTOPT comes back 1.

**LOGIN7**:
- **Fixed part:** TDSVersion is 7.4, PacketSize is the requested size, and
  the option flags set fUseDB, fDatabase (INIT_DB_FATAL), fODBC (so the
  session gets ANSI defaults), fUnknownCollationHandling and fExtension.
- **Variable part:** host name, user name, password, app name
  (`with-mssql`), server name, client interface name, language, database.
  Each is UTF-16LE, at most 128 characters (§2.2.6.4's validation rules,
  checked before sending).
- **Password obfuscation:** for each byte, swap the high and low nibbles,
  then XOR with 0xA5 (§2.2.6.4). This is obfuscation, not protection: the
  password is sent only inside TLS unless the user chose `optional`
  against a plaintext server, and that case says so in the connection's
  warnings.
- **FeatureExt:** UTF8_SUPPORT (0x0A, so `varchar` columns in UTF-8
  collations decode as UTF-8), then TERMINATOR (0xFF). Later:
  - FEDAUTH (0x02) for Entra ID;
  - SESSIONRECOVERY (0x01) for reconnecting a dropped session.

Login succeeds on LOGINACK, which carries the TDS version the server
chose, and fails on an ERROR token (18456 for bad credentials) followed by
DONE.

### The token stream (MS-TDS §2.2.7)

`tokens.with` is a pull reader: `next()` returns the next token as an enum
value over views into the current message. Nothing is decoded until it is
asked for.

| Token | What the session does |
| --- | --- |
| COLMETADATA | becomes the current result's column list (names, TYPE_INFO, collation, nullability) |
| ROW / NBCROW | a row view over the message; NBCROW's null bitmap marks NULL columns |
| DONE / DONEPROC / DONEINPROC | ends a statement: status bits for more results, error and row count |
| ERROR / INFO | an `MssqlError` (number, state, class, message, server, procedure, line) or a message on the connection |
| ENVCHANGE | updates session state: database, language, collation, packet size, transaction descriptor (begin, commit, rollback), routing |
| LOGINACK / FEATUREEXTACK | the negotiated TDS version and the features the server accepted |
| RETURNVALUE (0xAC) / RETURNSTATUS | output parameters and a procedure's return status |
| ORDER, TABNAME, COLINFO | read and skipped |

An unknown token ends the connection with an error naming its byte and
offset. A token's declared length is always checked against the message's
remaining bytes before anything is read, so a malformed or hostile stream
is refused instead of overread.

### Types (MS-TDS §2.2.5)

Each column's TYPE_INFO decides its With type:

| SQL Server | With |
| --- | --- |
| tinyint, smallint, int, bigint (INTN) | `u8`, `i16`, `i32`, `i64` |
| bit | `bool` |
| real, float | `f32`, `f64` |
| decimal, numeric, money, smallmoney | `Decimal` (new: up to 38 digits, a 128-bit coefficient and a scale) |
| char, varchar, nchar, nvarchar, and the `max` forms | `str` |
| binary, varbinary, `varbinary(max)` | `List[u8]` |
| date, time, datetime2, datetime, smalldatetime | `Date`, `Time`, `DateTime` (new) |
| datetimeoffset | `DateTimeOffset` (new) |
| uniqueidentifier | `Guid` (new; canonical in std, mixed byte order only on the wire) |
| any of the above, NULL | `Option[...]` of it |

- **Text.** `nchar`/`nvarchar` are UTF-16LE and decode to `str`.
  `char`/`varchar` decode by the column's collation: UTF-8 when the
  collation says so and UTF8_SUPPORT was acknowledged, CP1252 for the
  default Latin1 collations. Any other code page refuses to decode as text
  and is available as bytes (unknown encoding is bytes).
- **Large values.** The `max` types arrive as PLP (partially length-prefixed):
  a total length, which may be unknown, then chunks, then a zero
  terminator. They are read into one value; streaming large values is a
  later feature.
- **GUIDs.** `uniqueidentifier` stores its first three fields
  little-endian on the wire. `std.guid` holds the canonical byte order, and
  the conversion lives only in this module, so a GUID read from SQL Server
  prints and compares the same as one from anywhere else.
- **Prerequisites (D123).** `Decimal`, the date and time types and `Guid`
  do not exist in std yet (`std.time` has `now` and `Duration` only). They
  are added as std modules in their own changes before phase 2:
  `std.decimal`, `std.time` (`Date`, `Time` to 100 ns, `DateTime`,
  `DateTimeOffset` with a fixed offset; no time zones in the first
  version) and `std.guid`. `Decimal` is built over `i128` (`i128.md`),
  which lands first; there is no two-word stand-in.

### Requests (MS-TDS: SQL batch, RPC request)

- **SQL batch** (`db.execute(sql)` with no parameters): ALL_HEADERS
  carrying the transaction descriptor header (required since TDS 7.2),
  then the text in UTF-16LE.
- **RPC to `sp_executesql`** (every call with parameters). The statement is
  `@stmt`; the parameter declaration string (`@p1 int, @p2 nvarchar(4000)`)
  is built from the With values' types; then the values in TYPE_INFO
  form. Parameters are never spliced into the text.
- **Transactions.** `db.begin()` returns a `Transaction` value. Its commit
  and rollback are requests, and the descriptor comes from ENVCHANGE. If
  it is dropped without `commit()`, it rolls back.

### Errors

Every failure is an `MssqlError`:
- **Server errors** carry number, state, class, message, server,
  procedure and line.
- **Protocol errors** name the MS-TDS rule broken and the byte offset.
- **Transport and TLS errors** name the step: connect, handshake,
  certificate (with the reason) or read.
- **Login failure** keeps the server's message (18456 and its state).

A class-20-or-higher error, or a protocol error, ends the connection (it is
`Final`); anything else leaves it usable.

### Routing and timeouts

- **Routing.** An ENVCHANGE routing token after login (Azure SQL gateways,
  read-only replicas) closes the connection and repeats the login against
  the named host and port, once per connection (MS-TDS, ENVCHANGE routing).
- **Timeouts.** Connect, login and command timeouts are options with
  defaults (15 s, 15 s, none). A command timeout sends an attention.

### Testing

1. **Byte-exact fixtures** from MS-TDS §4's sample messages (PRELOGIN
   §4.1, LOGIN7 §4.2, the SQL batch and RPC samples, the token streams):
   encoders reproduce them and decoders read them.
2. **A live server** (SQL Server 2022's Linux container on the Linux host,
   the `mssql` lane), with a type-by-type round trip covering min, max,
   NULL and the `max` forms, error paths, cancel and transactions. 2017
   and 2019 containers join the lane's matrix for TDS 7.4 without strict
   mode.
3. **Malformed streams.** A fuzzer feeds truncated and corrupted token
   streams to the reader. Every input ends in an error, never a crash or
   an overread, which the debug allocator and bounds checks confirm.
4. **Black-box comparison:** the same queries through Microsoft's ODBC
   driver (`sqlcmd`), compared value by value.

## Open questions

1. The route: hand port or migrator (above).
2. The customer's login method, which orders step 4.
3. Whether TLS 1.2 suffices for the customer's servers.
4. Async: the module is blocking, one request per connection. The source is
   async throughout; whether `std.mssql` exposes tasks is decided with the
   client in step 3.
