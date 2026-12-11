# Where a clean checkout gets a corpus bundle

Decision requested from Eric, 2026-12-11. D282 settles when migration is
allowed. This question concerns distribution and binary compatibility.

## Guarantees

A changed upstream version authorizes migration of that engine only. The
promoter produces the object, interface, manifest and fingerprint together
and tests them against upstream. Ordinary builds consume verified artifacts.
A missing artifact or incompatible contract must name the engine, target
and cause, with no source fallback. A language change can make old source
uncompilable while the object remains valid.

## Current behavior

* The seed and main have the same ABI on this Mac. The successful #3915
  build already contains all 66 engine/target triples of files. The shared
  store has 16 slots for that ABI. One host slot, llhttp, still referenced
  the discarded migration. The slot path omits the corpus hash, so two
  checkouts can displace each other's objects.
* In build.with, bootstrap-embedded-objects-asm gives stage1 empty engine
  slots. Compilation.with then resolves source, including in builds of
  std packages. The failed cast run compiled old receiver bodies while
  building std.cfg. No evidence says the old objects failed to link.
* In wo.with, run_wo_bundle_build_action compiles on any cache miss. A
  cold store, a change to the hash of FnAbi.with or TypeLayout.with, or
  a carried module or import mismatch can cause that miss. Link.with
  also refuses a different ABI stamp. Reusing a directory under a new
  name would bypass none of these checks safely.
* The release wo-drift lane recompiles into scratch even on a hit.
  The emit-C path explicitly uses source. Inspect those consumers and
  the upstream test lanes too. Fixing the cache alone leaves source
  compilation on the release path.

## Existing contract and references

§18.5 points to the [bundle contract](../toolchain/bundles-and-interfaces.md)
which says “A module a bundle provides resolves to its .wi, not its source.”
It keys the artifact by “corpus content, target, and the ABI identity”.
D38 and D39 establish separate compilation. D138 keeps import and carried
module checks. D132 still requires the runtime's own generation. None
chooses an artifact host or proves two different ABI identities equivalent.

In the local reference trees, Rust bootstrap downloads a versioned,
host-specific rust-std archive and checks SHA-256 before unpacking
(`.reference/rust/src/bootstrap/src/core/download.rs`, lines 624 and
838–872). Go puts a version and OS/architecture in a toolchain module
and fetches it through the module cache
(`.reference/go/src/cmd/go/internal/toolchain/select.go`, lines 357–364).
Both distribute compiler components. Neither makes a global source hash
a proof of per-library compatibility.

## Choice

**A. Publish immutable artifacts independently.** Pin the artifact
digest per upstream version, target and bundle ABI in the engine's own
metadata. Cache by digest. Resolve only the requested dependency closure.
On a miss, fetch from the project's artifact store and verify the pinned
digest before reading the manifest. Stage1, release and CI consume the
same bytes. A pin change can ship independently of a compiler release.
Offline builders prefetch that closure once.

**B. Ship the needed set in a companion pack with the pinned seed.**
Verify the pack against seed.lock and use its index to extract just the
needed objects. A fresh builder can work offline after fetching the seed
and its pack. Each change to the shipped set requires a new pack pin.
Limit the pack to bootstrap dependencies. A pack containing the entire
catalog would violate the scale requirement.

In either design, keep the present ABI check until its replacement is
proved. Separate the compiler source audit from a versioned bundle ABI.
Record the target layouts and lowered call conventions actually used at
the boundary, including contained types, globals and runtime imports.
Reject a missing proof or a changed contract. Do not restamp old objects.
For the transition, pin already verified artifacts for their original
ABI. A genuinely incompatible change needs compatibility support or a
specific diagnostic before it lands. No automatic rebuild.

Move source-to-interface drift verification and upstream source tests to
artifact production. Preserve consumer coverage by checking the locked
bytes, interfaces, contracts and linked behavior. For emit-C, supply the
matching object to the link or a separately pinned portable artifact
where a standalone C distribution is required.

## Mission fit

**Law 8.** “does carrying this remove an environmental dependency from an
ordinary build, or does it just add a tool?” A removes the dependency on
a warm machine with a verified download per needed artifact. B removes
it for the bootstrap set at the cost of coupling its updates to the seed.

**Law 7.** “did I make the success condition true by doing the work, or by
redefining it?” A must authenticate each object and verify its contracts.
B must do the same after checking the pack and index. Either must reject
corrupt bytes, wrong targets and incompatible imports before linking.

**Law 10.** “what program would fail if this rule were quietly lost?”
Build a consumer with an empty cache and an intentionally unparseable
body in a synthetic producer fixture. A fetches only that dependency, B
extracts it offline. Require the expected executable output and zero
producer invocations. Repeat warm, change an unrelated compiler source,
then corrupt each artifact and change an imported signature. Both paths
must reuse compatible bytes and reject incompatible ones. A second fixture
outside the closure must never be fetched or built.

**Prediction.** A, 90%. D38, D138 and the 100,000,000-corpus requirement
favor independent pins with work proportional to the requested dependencies.
The choice of publication channel and compatibility contract needs Eric's
ruling before changing the bootstrap trust chain.
