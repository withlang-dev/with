# 18.8 Package Management

With has two dependency sources managed through the same CLI and
`with.toml`:

- **With packages** — `with get json`, `with get http`
- **C packages** — `with get c.glib`, `with get c.sqlite3`

The `c.` prefix routes through Conan Center (conan.io/center).
With packages come from the With package registry (future). Both
produce entries in `with.toml`:

```toml
[project]
name = "myapp"
version = "0.1.0"

[deps]
c.glib = "2.78"
c.sqlite3 = "3.45"
```

**`with get c.X`** resolves the package from Conan Center, builds it
from source, installs its headers, libraries and transitive deps into
`.with/deps/c/<name>/<version>/`, and updates `with.toml`. Each
package includes a `metadata.json` with include paths, library
paths, library names, and transitive dependencies.

**Source by default (D212).** A proof about a library's code holds only
where the source analyzed and the library linked are the same build
(§31.8.5), so `with get c.X` builds the package from source and draws
its contract from the patched tree it compiled. Four things go with
that:

- **The build is cached per user.** The installed tree and its contract
  are kept under the user's cache directory, keyed on the package's
  version, source and recipe, the target, the compiler, the CMake
  settings given, and the registry's facts. A second project on the
  machine copies it.
- **A requirement that cannot be built is taken as a binary.** A package
  or requirement that is not a CMake project, or needs a tool this
  machine lacks, is taken as Conan Center's prebuilt binary. Calls into
  it are calls outside the package, which the proofs already handle.
- **One line per package says which it was:** built from source, with
  its contract drawn from that build; or a prebuilt binary with no
  proofs, and why. Both point at `with contract report`.
- **The registry's settings are applied.** A facts file's `build define`
  and `define` lines are passed to the build, and a `define` also to the
  program's import of the headers (§16.2b.15).
- **`--binary` opts out** and takes Conan Center's binary where one
  links.

The recipe
Conan Center publishes is read as data and never executed: it names
the source archive, its digest and patches, the requirements, and the
CMake variables. The package's own CMake build runs with `with cc` as
the C compiler, and the result installs into
`.with/deps/c/<name>/<version>/` exactly as a binary package does. The
lock records the source archive's digest. A CMake build needs nothing
installed: the compiler carries the `cmake` and `ninja` it runs (D81). A
package that does not build with CMake names the tool its build system
needs and stops; installing that tool is the programmer's step, since the
package is the application's dependency.

**Build integration.** When `with build` encounters
`use c_import("<glib.h>")`, the compiler reads `with.toml`, finds
all `c.*` deps, reads their `metadata.json`, and constructs include
and link paths automatically. The user never writes `-I` or `-l`
flags. `c_import` headers are found by searching each dep's include
paths, and the matching package's libraries are linked automatically.

**Explicit override.** If auto-resolution picks the wrong library:

```
use c_import("<glib.h>", link: "glib-2.0", "gio-2.0")
```

**Manual C deps** work without Conan by specifying paths directly:

```toml
[deps.c.custom_lib]
include = "/opt/custom/include"
lib = "/opt/custom/lib"
link = ["custom"]
```

**CLI commands:**

| Command | Action |
|---------|--------|
| `with init` | Create new project with `with.toml`, `src/main.with`, `test/`, and `uat/hello.uat` (§18.5d) |
| `with get c.X` | Add C dependency via Conan |
| `with get c.X@2.78` | Pin specific version |
| `with get --option k=v c.X` | Pin a Conan recipe option in `[deps.options.c.X]` (e.g. `--option with_ssl=openssl`) |
| `with get --force-reinstall c.X@2.78` | Delete and recreate the local installed C package |
| `with get --from-source c.X` | Build the C package from source even when a binary exists |
| `with get --install-system-packages c.X` | Install the host packages the C package's source build needs, with the host's package manager |
| `with remove c.X` | Remove dependency |
| `with update` | Update all deps to latest compatible |
| `with get` (no args) | Restore deps from lock file |

**Recipe options and TLS backend selection (#2757).** A project may pin Conan
recipe options for a fetched C package in `with.toml` (or via `with get --option
key=value c.<name>`):

```toml
[deps]
c.libcurl = "8.23.0"

[deps.options.c.libcurl]
with_ssl = "openssl"
```

When a recipe defaults `with_ssl` to `openssl` and declares `mbedtls` as an
option (such as `libcurl`), and `openssl` has neither a binary nor a CMake
source build on the host (for example on `linux-aarch64`), `with get` selects
`with_ssl=mbedtls` (upgrading `mbedtls/3.5.0` onto the `3.6` LTS line) and
reports the choice. An explicit pin (`with_ssl = "openssl"`) is never
substituted: if `openssl` cannot be installed on that platform, `with get`
refuses. Effective per-platform options (including `with_ssl` even when
default) are recorded under `"options"` in `.with/lock.json` keyed by platform
(e.g. `"macos-aarch64": "with_ssl=openssl"`, `"linux-aarch64": "with_ssl=mbedtls"`),
so cross-platform differences are visible in the lock and reported on restore.

**System packages.** A `<name>/system` requirement stands for a library the
host provides (X11 on Linux). Before a source build, `with get` checks that
the host has the development files of every component of it that the recipe
links. When one is missing, `with get` stops before building and names the
missing components, the command that installs them (the system recipe's own
package list for the host's package manager, less what is already
installed), and the recipe option that builds without each one.
`--install-system-packages` runs that command, under `sudo` unless already
root, and continues. Without the flag `with get` never installs a host
package.

**Build variables for a source build.** `WITH_GET_CMAKE_<PACKAGE>` (the
package name uppercased, `-` as `_`) carries CMake cache variables into that
package's source build: `NAME=VALUE` entries separated by `;`, applied after
the recipe's own so they win. A Conan Center binary cannot honor a build
variable, so a set variable builds the package from source, as
`--from-source` does. It is a host provision, like `LIBGL_ALWAYS_SOFTWARE`:
a GPU-less macOS host draws raylib through its software rasterizer with
`WITH_GET_CMAKE_RAYLIB="PLATFORM=RGFW;OPENGL_VERSION=Software;USE_EXTERNAL_GLFW=OFF"`. An entry
that is not `NAME=VALUE` is an error, never ignored.

**Directory structure:**

```
.with/
├── deps/c/<name>/<version>/   # headers + libraries
├── cache/c_import/            # c_import translation cache
└── lock.json                  # exact version pins
```

`.with/` is gitignored. `with.toml` and `lock.json` are committed.

A contract or a convention profile is a versioned package (§31). When a C
package publishes a contract that declares compatibility with the resolved
package version, `with get` installs and applies it automatically; package-owned
metadata needs no opt-in ceremony. A contract a package ships is trusted
exactly as the package's own code is: it is pinned by the same lock and
digest, and every fact it contributes carries its package provenance, which
the contract view reports. The contract `with get` builds from evidence is
trusted fact by fact, each with its provenance (§31.6 / §16.2b.2); a contract
a project writes by hand is the project's own and overrides any single fact.
The toolchain publishes no contract beyond the C standard library's; it
publishes the package registry (`registry/c/<package>/facts.with`, §31 /
§16.2b.15), one cited facts file per package, landing by pull request.

---
