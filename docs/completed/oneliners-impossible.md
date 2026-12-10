# Impossible With One-Liners

> **Finished; archived 2026-12-10.** No recipe is impossible any more. The
> HTML entity codec landed (#673). The listener functions are real (#658,
> closed 2026-07-17): the web-server recipe was run on v0.16.1, serving a
> file with 200 and a missing one with 404. The same day `serve` and
> `serve_dir` landed in `std.http.server` (#3887), and the recipe in
> `with_oneliners.md` is one call.

This document groups the `IMPOSSIBLE_ONELINER` entries in
[`with_oneliners.md`](with_oneliners.md) by the capability that is missing
today. “Impossible” means there is no working, reusable With API from which to
write an honest concise port. It does not mean arbitrary source text could
never be forced onto one physical line.

## Missing HTML entity codec

**Status (resolved, #673):** Implemented via the migrated Lexbor v3.0.0 corpus
(`std.engines.lexbor`) with facades `std.encoding.html` (`decode_entities`,
`decode_entities_attr`, `encode_entities`) and `std.html` (`tokenize_html`,
`extract_text`, `strip_tags`). Both affected recipes now work as concise
one-liners (and via Tier 5 unique std fallback without explicit `use` lines):

    with -e 'print(decode_entities("Tom &amp; Sue"))'

    with -e 'write(extract_text(https_get("https://example.com")))'

## Listener APIs are runtime stubs

Affected recipe:

- Launch a simple web server

[`lib/std/net.with`](../lib/std/net.with) exposes `tcp_listen`, `tcp_accept`, and
`udp_bind`, so the source-level API appears to support servers. The user
runtime does not implement those operations: the corresponding functions in
[`rt/rt_core.with`](../rt/rt_core.with) unconditionally return `-1`. The failure is
therefore below one-liner syntax; every server written against the advertised
API fails before it can accept a connection. There is also no high-level HTTP
server package in the repository. The standard-library plan intentionally
places HTTP servers in the ecosystem, but no fetchable one-liner dependency
currently fills that role. The runtime defect is tracked in
[#658](https://github.com/withlang-dev/with/issues/658).

Potential redesigns:

- Implement socket creation, `bind`, `listen`, `accept`, and UDP binding in
  platform-specific With runtime modules for Darwin, Linux, and Windows. Keep
  this compiler-owned code in With rather than adding a C helper.
- Replace raw `i32`/`-1` results at the public boundary with typed
  `Result[TcpListener, NetError]`, `TcpStream`, and `UdpSocket` APIs. A listener
  should own and close its descriptor, expose its selected address (including
  port `0`), and support an incoming-connection iterator or generator.
- Keep HTTP serving out of `std`, as the library plan proposes, but publish a
  small ecosystem package and let `with -e` resolve it directly. A handler API
  such as `serve(8080, request => Response.text("hello"))` would make the
  original recipe concise without making HTTP policy part of the core runtime.
- Alternatively, standardize only a tiny development server in `std.http`,
  with explicit limits: HTTP/1.1, loopback by default, bounded request sizes,
  and no implicit TLS. This gives scripts a dependable surface while leaving
  production servers to packages.

The low-level implementation should first be verified with loopback tests that
bind an ephemeral port, connect, accept, exchange bytes, and close both ends.
Only after that succeeds can a simple HTTP server one-liner be considered
working.
