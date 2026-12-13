# v0.17 portable With project archives

Send a With project as one file. The recipient can inspect it, check it, run it or unpack it into a normal working directory. An application, a library, a bug report and a notebook share the same rules for storing files, finding the project root and resolving dependencies.

An ordinary project uses **`.with.zip`**. A With Notebook uses **`.wnb`**. Both are standard ZIP files. Opening either in an archive viewer shows the project at the root.

## A round trip

```text
with pack sales --include assets/quarter.csv
with archive inspect sales.with.zip
with check sales.with.zip
with run sales.with.zip
with unpack sales.with.zip -o review
```

The first command creates `sales.with.zip` beside the `sales` directory. The last creates `review/with.toml`, `review/src/main.with` and the rest of the project. Inside `review`, the usual `with build`, `with test` and `with get` commands work on ordinary files.

| Member | Purpose |
|---|---|
| `archive.toml` | Archive version and, when necessary, a selected source entry point |
| `with.toml` | Project identity, dependencies and target settings |
| `.with/lock.json` | The package manager’s existing lockfile, including provider and target information |
| `src/main.with`, `src/sales.with` | The application and its modules |
| `build.with` | The project’s build recipe when present |
| `test/totals.with` | Tests included by the sender |
| `assets/quarter.csv` | Data the sender chose to include |

## One project root

A version 1 archive has a root `with.toml`, a root `.with/lock.json` and exactly one descriptor. The descriptor filename identifies the kind. Each descriptor contains the integer `format = 1`. The reader checks the descriptor against the requested operation and reports the actual kind and supported versions on a mismatch. A file extension helps the user choose an application. The contents establish the format.

| Descriptor | Contents | Consumer |
|---|---|---|
| `archive.toml` | Format version and optional `entry` | Project commands |
| `notebook.toml` | Format version and ordered cell IDs | Notebook application and runner |

For a conventional application the entire generated descriptor is one line.

```toml
format = 1
```

For a project with several programs, the sender may choose one for direct execution.

```toml
format = 1
entry = "examples/quarterly.with"
```

`entry` is an existing, root-relative With source file. In its absence, direct execution uses `src/main.with` when present. A library can travel without an executable. If a command needs an entry, it names the missing choice and offers `--entry PATH`. The build graph continues to belong to `build.with`. A notebook’s source is always `notebook.with`, and its application owns cell boundaries, outputs and attachments.

## Packing

```text
with pack [DIRECTORY] [-o FILE] [--entry PATH] [--include PATH]... [--list]
with archive inspect FILE
with unpack FILE [-o DIRECTORY]
```

The input directory defaults to the current project root. The default destination is a sibling named after that directory with `.with.zip` appended. The packer generates the descriptor for a new project archive. Repacking an unpacked project preserves its descriptor and selected entry unless the sender supplies a new `--entry`. The package manager writes a valid empty lock into the archive for a dependency-free project if needed. The source directory stays unchanged.

The default selection includes the project files, root With sources, With sources under `src/`, `lib/`, `test/` and `examples/`, and root README and licence files. `--include` adds a named project file or subtree such as `assets/`. `--entry` includes its source. `--list` prints the complete proposed member list and byte counts before writing. The packer reports missing declared local inputs with their paths. Applications that open data by a computed name declare those files through `--include`.

Version control data, generated `out/` trees, the output archive and local package caches stay on the sender’s machine. The sole packaged member under `.with/` is the lockfile. A request to include a reserved path, a link or a file outside the root fails with the offending path. Packing reads files as data. It leaves build recipes, project code and dependency fetching to an explicit operation.

The writer sorts paths by UTF-8 bytes, fixes timestamps and ordinary file permissions, and preserves member bytes. With the same writer version and settings, identical inputs produce identical archives. A changed file during packing aborts that write. If the destination already exists, the sender selects a fresh path with `-o`.

## Opening and executing

**Inspect** lists kind, version, project name, entry point, package pins, available targets, paths and expanded sizes. It validates the directory and bounded manifests before presenting them. Inspection, listing and unpacking work offline and execute zero project code.

**Unpack** creates a new directory named by `-o` or by removing the complete suffix from the filename. It verifies each member in a fresh private sibling directory, then renames the complete directory into place. An existing destination is a conflict. A failure cleans up the staging directory and leaves the destination untouched. All members, including the descriptor, are available for inspection.

**Check and run** use a fresh private project directory for each invocation. Source imports, manifest discovery, project-relative data and package operations resolve from that root. Discovery stops at the root even when a surrounding directory contains its own project. Diagnostics use stable paths such as `sales.with.zip!/src/sales.with:12`. The compiler receives ordinary source paths and uses its existing checker and runtime. An explicit check or run can execute compile-time code. Running a project has the user's normal process privileges.

```text
with check FILE [--entry PATH]
with run FILE [--entry PATH] [-- ARGS...]
```

For ordinary projects, these commands select the source as above. For a notebook, `with check` checks the entire marked source as a script, and `with notebook run` executes its cells in order. The notebook server keeps a private project directory for the open document. Each application uses the same validated archive reader.

The original archive stays unchanged during a direct run. A relative write such as `reports/summary.txt` lands in the private project directory. At exit the launcher compares project files with the original member list and digests. It cleans up an unchanged project. If the application created, changed or removed project files, the launcher preserves the working directory and prints its path, including after a failed run. Toolchain scratch files use a separate location. The program’s exit status is preserved. For continuing work, unpacking first gives the user a named, durable directory.

## Dependency contract

The packer checks the existing manifest and lock together. A missing or stale fetched dependency identifies the package that needs resolution before packing. A dependency declared through local paths travels only when its required inputs are inside the project and included. The packer reports machine-specific absolute paths and external local dependencies so the sender can supply portable inputs.

The recipient resolves the recorded pins for the chosen target through the existing package manager. A verified cache hit works offline. Fetching a missing artifact requires an explicit package operation. A missing target, mismatched digest or unavailable pin reports the dependency, requested target and expected identity. The recipient can unpack the project and resolve missing packages there.

The archive carries project sources and pins. Offline execution also needs the target toolchain and the pinned artifacts locally. Test these guarantees separately. Compiler installation, the SDK and prebuilt standard-library bundles come from the recipient’s With installation. Archive operations reuse those bundles unchanged.

## Shared ZIP reader and writer

The shared implementation belongs above `std.zip`. The archive reader validates the container, the project loader handles manifest and lock semantics, and each consumer validates its own descriptor and content. Browser upload, CLI inspection, conversion, execution and extraction share these checks.

1. Read the central directory with bounded memory. Accept regular files and directory entries using Store or Deflate. Reject encrypted entries, links, devices, inconsistent headers, overlapping member ranges and unsupported compression. Preserve the file-type bits through validation.
2. Require valid UTF-8 names and relative paths separated by `/`. Reject absolute paths, drive prefixes, backslashes, NUL, empty interior components, `.`, `..`, file/directory conflicts, duplicate names and names that collide after normalization on the target. A directory may end in one slash. Check parent directories during creation and refuse link traversal.
3. Proposed defaults are 16,384 entries, 1,024 UTF-8 bytes per path, 1 MiB per descriptor, 512 MiB per expanded member and 2 GiB expanded in total. Check declared sizes with overflow-safe arithmetic and enforce the same budgets while streaming actual bytes. Verify size and CRC for every consumed member. Abort on the first violation and name the offending member and limit.
4. Resolve every descriptor reference within its permitted directory. Read only validated members. Preserve project paths when reporting an error. Content hashes and ZIP checksums detect changes. The decision to trust or execute a project belongs to the recipient.

The current `std.zip` reads and writes ZIP entries. Its entry API exposes permission bits and its read path collects the whole member. The shared reader needs file-kind reporting, bounded directory traversal and streaming reads with actual byte counts before it can enforce these rules.

Writers create a temporary file beside the destination, finish the ZIP directory, flush and close it, check for an intervening edit and atomically rename it into place. A failure removes the temporary file and preserves the previous archive. Saving costs a complete archive rewrite. Large unchanged entries can be copied in bounded chunks. The writer reports progress and handles insufficient space before replacing the original.

## Acceptance

1. Pack a small application with a helper module, a test and a binary asset. Compare directory and archive results, then unpack, build and run the tests. Repeat the pack and compare the bytes.
2. Exercise a library, a project with two possible entry points and a custom build. Confirm that inspect and unpack leave a sentinel in the build recipe unexecuted.
3. Place the archive under an unrelated project with conflicting dependencies. Verify import isolation, cache hits offline, errors for missing and mismatched pins, and an unchanged surrounding manifest and lock.
4. Run a program that writes a report, then one that writes and exits unsuccessfully. Check the reported working directories, report bytes, exit statuses and unchanged input archives.
5. Feed the project and notebook readers the same malformed archives. Cover traversal, links, duplicate paths, case collisions, misleading sizes, CRC failures and truncated writes. Verify cleanup and preservation of existing files.
6. Open a native notebook, add a dependency and attachment, save, inspect the ZIP with an independent reader and reopen it on a second host. Verify the project files, attachment bytes, source and outputs.
