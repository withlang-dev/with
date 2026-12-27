# D294 — With is the downstream compiler for Rust libraries

**2026-12-27.** Eric's architectural direction for the
[package proposal](../proposals/interop-packages-and-rust-interop.md).
This records the architecture. The language rules remain proposals
and the independent compilation tests are still to be demonstrated.

Once a compatible Rust library graph is installed, With compiles a
new caller without Cargo, rustc, Rust compiler libraries or the crate
sources. The first specialization test includes a With-defined
resource implementing an imported Rust trait. Its type did not
exist when the producer built the archive.

Under [D171](2026-10-28-D171-a-uat-scenario-uses-only-dependencies-with-get-provides-cleanly.md),
the user's package operation may still run Cargo and rustc to build
the libraries from source.

Asking rustc to compile a downstream crate can supply missing inline
methods and cleanup. It also makes the ability to compile a new With
program depend on having the matching Rust compiler. Eric chose to
maintain the producer-specific ABI and metadata support in With.
Use rustc as the reference in compatibility tests.

The [feasibility tests](../proposals/interop-packages-and-rust-interop.md#rust-feasibility-tests)
distinguish reading declarations, calling existing code and generating
missing code. Revisit this choice if a required operation cannot be
recovered from a supported installed graph. A missing requirement
is a diagnostic. There is no fallback to rustc.
