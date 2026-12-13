# v0.17 editor support

**Proposal for v0.17.0.** With ships one language server and first-party integrations for eight editor families. The compiler owns language analysis. Editors provide their native controls, and the With kernel runs interactive code.

## Editing a portable project in place

Opening `ecs.with.zip` in VS Code opens a project tree rooted at the archive. Selecting a member opens a normal source or asset editor. The user can browse, create, rename, move and delete members, follow definitions across modules, change a dependency, run a test and save the project in place. The same operations are available from **Open With Project Archive** in an editor's command palette or native equivalent.

```text
ecs.with.zip
    README.md
    with.toml
    .with/lock.json
    src/
        main.with
        components.with
        systems.with
        world.with
    test/
        ecs_test.with
```

### Editor, language server and compiler

| Owner | Contract |
|---|---|
| Shared archive service | Validates the archive, reads members on demand, tracks the base revision and pending changes, supplies immutable snapshots and commits member changes atomically. |
| Editor integration | Provides the tree, ordinary buffers, dirty indicators, file operations, save commands and conflict dialogs. VS Code exposes the tree through a filesystem provider. |
| `with lsp` | Analyzes each project with its own manifest, lock, imports and unsaved buffers. Resolves definitions, references, workspace symbols, diagnostics, formatting, code actions and rename edits across members. |
| Toolchain and debugger | Build, test, run and debug the selected snapshot. Map diagnostics, breakpoints and stack frames to the corresponding member and source revision. |

The editor registers a workspace root with an opaque open-project ID. A member URI has the form `with-archive://PROJECT/src/main.with`. Path components use UTF-8 percent encoding. The service resolves the ID to a validated project, checks decoded paths and rejects escaping names. Two archives named `ecs.with.zip` in different folders have independent roots. The same open archive reached through an alias activates its existing workspace.

Clients supporting virtual files send ordinary LSP document changes and workspace edits against the member URIs. Clients requiring local paths use a private working tree managed by the same service. The integration maps file events and source locations both ways and commits through the same save operation. The user sees archive member paths throughout. Saving and reopening through either client yields the same project.

### Editing and execution

Opening and indexing read project data and execute zero project code. The client keeps unsaved changes above the last saved revision. Completion, diagnostics and navigation see those changes across files. A rename affecting several modules is one workspace edit with a preview and one undo operation. File moves refresh import resolution. Manifest and lock changes refresh dependency analysis.

**Save** commits the selected member and all changes belonging to the same workspace edit. Other unsaved buffers remain dirty. **Save All** commits the pending project changes in one archive replacement. **Save As** writes a separate complete project. Removing or moving a selected entry requires resolving its descriptor as part of the same edit. Saving ordinary source is possible while it has compile errors.

An external change refreshes a clean workspace. A dirty workspace preserves the edits and offers **Compare**, **Reload** or **Save As**. Compare shows member differences against the base revision. Reload confirms discarding pending work. A failed save keeps dirty buffers available for retry. Closing the last view of a dirty project offers Save, Discard and Cancel.

**Build**, **Run**, **Test** and **Debug** take a snapshot of the current project including unsaved buffers. A pending edit can therefore be tested before saving. Changes made while a command runs apply to the next invocation. A diagnostic for an older revision opens the submitted text. Interactive cells in a member use that project’s session. A package operation updates the project manifest and lock as one editable change. Program-created files remain in the execution workspace with a visible path and an explicit action to add chosen files to the archive.

## Interactive cells in ordinary With source

Opening a `.with` file containing `// %%` in VS Code should feel like opening a Python file containing `# %%`. The file stays in the source editor. The first run opens the Interactive Window beside it and starts a With session. No notebook conversion, Python environment or separate server setup is required.

```with
// %%
let base = 40
print("setup")

// %% [markdown]
// The next cell uses the binding above.

// %%
print(base + 2)
```

Running the first cell prints `setup`. Running the last prints `42`. Changing the last expression to `base + 3` and running that cell again prints `43` without printing `setup` again. The editor uses the unsaved buffer. Saving leaves ordinary With source. Running the original file with `with run` prints `setup` and `42` in one script invocation.

### The editing experience

The reference for VS Code is the [Python Interactive Window](https://code.visualstudio.com/docs/python/jupyter-support-py). Every other editor that supports interactive execution offers the same operations through its native controls. An editor without inline commands can expose the actions through its command palette, menus or key bindings.

| Action | Behaviour |
|---|---|
| Run Cell | Runs just the current code cell in the active With session. VS Code shows the action above the cell and binds Ctrl+Enter to run in place. |
| Run and Advance | Shift+Enter runs the current cell and moves to the next. At the end of the file it inserts a new `// %%` cell. |
| Run Above | Runs the preceding cells in source order, excluding the current cell. Available after the first cell. |
| Run Below | Runs the current and following cells in source order. On the first cell it runs the whole file cell by cell. |
| Run All | Captures the current cell order and source and runs that snapshot in the active session. |
| Restart and Run All | Checks the complete With source snapshot, then runs its cells in order in a fresh kernel. A script error preserves the active session. Jupyter documents use the selected kernel’s fresh-session rules. |
| Command Input | Opens the active kernel’s command prompt. Package operations show their destination project. |
| Run Selection or Line | Sends the selected text, or the current line, to the same session. |
| Debug Cell | Starts recording at the selected cell. Breakpoints, Step In, Next, Step Out, Step Back and Reverse Continue navigate real statement visits. Locals and stack frames follow the selected event. |
| Return to Live / Resume Here | Return to Live restores the original stop. Resume Here continues on a new branch. A write reached again executes again. |
| Edit cells | Navigate, select, extend selection, insert above or below, move, delete and change between code and Markdown. Editing never executes a cell. |
| Interrupt or restart | Interrupt targets the running submission. Restart clears the session and makes the loss of state visible. Neither replays earlier cells. |

VS Code shows Run Cell and Debug Cell above each code cell, Run Below on the first and Run Above on later cells. Shortcuts are scoped to cell editing and remain rebindable. A plain `.with` file without markers keeps the normal source editor experience.

The interactive view shows code, execution counts, streams, rich results and errors in execution order. Markdown renders in the view without reaching the compiler. A diagnostic links to its original source range. If that text has since changed, the editor shows the submitted version. Results never enter the source file.

While debugging, a **History** or **Live** indicator identifies the branch and stop. Selecting history shows the exact source version that ran. The editor labels Continue at a historical stop **Resume Here**. The real-editor acceptance run steps back across two visits to the same line, verifies different locals, then resumes before an append and verifies the second write.

### One interpretation of a cell

The same With code finds cell boundaries for `with notebook`, the language server and text notebook conversion. A standalone top-level `// %%` comment starts a code cell. Text before the first marker is included if present. A marker inside a string or a nested block cannot split a cell. A `// %% [markdown]` marker introduces comment lines and blank lines. The editor preserves the comment prefixes on disk. An uncommented statement in a Markdown cell gets a diagnostic so the interactive view cannot silently discard executable code.

Cell ranges follow the current document version. When a change inserts, removes or moves a marker, the next command uses the updated ranges. A stale action is refreshed before execution. A document position, a notebook cell ID and an execution count never identify a binding.

## Responsibilities

| Component | Responsibility |
|---|---|
| `with lsp` | Tracks the current buffer, identifies cells and provides diagnostics, completion, hover, signature help and navigation across cells. It offers cell actions through `textDocument/codeLens` to clients that support them. Computing a lens or asking a question about code never starts a kernel or executes code. |
| Editor integration | Registers the commands, resolves the selection against the current buffer, chooses or connects to the kernel, submits the requested source and presents results. It maps diagnostics and debugger locations back to the submitted text. |
| With kernel | Runs With submissions through the persistent session engine. It owns execution order, bindings, ownership, display, interruption and debugging. Each code cell is one submission. Running a later cell first never runs an earlier cell to make a missing name available. |

A marked `.with` file remains one LSP text document. Editors opening `.ipynb` or `.wnb` as notebooks use LSP 3.17 `notebookDocument/*` synchronization for the notebook structure and its With cells. In both cases the client offers the same execution commands for With code. It respects an explicitly declared foreign kernel.

The language server continuously checks the complete unsaved `.with` or `.wnb` program in source order and publishes diagnostics for the current revision at cell-relative locations in notebook views. Independent declarations of `let price` in two cells underline the second as it is typed and link to the first. The user can still submit either cell to the live session. Resubmitting a single edited definition replaces its session version.

A kernel command at the start of a With source cell points to **Command Input** and leaves the buffer untouched. Jupyter `.ipynb` cells retain their command text and send it directly to the kernel. Interactive inspection and completion use the live session plus the text being edited, so they can distinguish executed bindings from pending edits. The editor translates positions between the negotiated LSP encoding, source ranges and Jupyter cursor offsets. A non-ASCII character before the cursor must not shift the result.

## Language server and clients

The server already handles diagnostics, completion, hover, signature help, definitions, references, rename, document symbols, formatting and inlay hints. The v0.17 work adds semantic tokens, diagnostic fixes and lint actions, workspace symbols, highlights, folding and selection ranges, call hierarchy, notebook synchronization and cell commands. It extends hints to cover inferred types, collection choices and drops, and refreshes project analysis when the manifest or lockfile changes.

Clients share the TextMate and tree-sitter grammars where supported and overlay semantic tokens from the server. Formatting uses `with fmt` and preserves cell boundaries. Clients check the server version and describe any mismatch.

| Editor family | Integration and distribution |
|---|---|
| VS Code | Extend the With extension, publish to VS Code Marketplace and Open VSX, and integrate with the Interactive Window. |
| JetBrains | Plugin using the platform LSP client and TextMate support, published to JetBrains Marketplace. |
| Visual Studio | VSIX with language server support, published to Visual Studio Marketplace. |
| Vim and Neovim | Vim LSP setup and Neovim client configuration, package registry entry and tree-sitter parser. |
| Zed | With extension and tree-sitter grammar in the extension registry. |
| Emacs | With major mode using tree-sitter and Eglot, distributed through MELPA. |
| Helix | Language configuration and tree-sitter queries upstream. |
| Sublime Text | LSP helper and TextMate grammar through Package Control. |

## Integration choices

The proposed JetBrains plugin uses the platform LSP client. Debug Cell uses the kernel’s debugger. Debugging a compiled application through an LLDB adapter depends on whether the SDK can carry LLDB under D81. That adapter needs formatters for `List`, `str`, `Option` and enums.

Notebook highlighting uses the With grammar in VS Code, a CodeMirror language extension in JupyterLab and Notebook 7, and a Pygments lexer for static exports. Submit the lexer upstream and test JetBrains notebook support by edition.

## Verification

1. **Protocol tests first.** Drive `with lsp` directly. Check each advertised capability, including lens ranges after unsaved edits, marker-like strings, nested comments, Markdown, non-ASCII offsets and notebook cells reordered or deleted. Opening, editing, formatting, completing and requesting lenses produce zero executions.
2. **VS Code acceptance.** Run the example above in a real editor. Check the output sequence, edit without saving, debug at the last line and inspect `base`. Exercise Run Above, Run Below, Run All and both keyboard paths. Verify that advancing from the final cell adds one marker. Restart and run the last cell alone. It reports the missing binding without printing `setup`. Save, reopen and run the script outside the editor.
3. **Notebook parity.** Run the same cells in `.ipynb` and `.wnb`. Check identical With results, Markdown rendering, a rich display, interrupt and recovery, and a diagnostic that navigates to the correct source after an edit.
   Verify a duplicate declaration diagnostic before save, successful individual submissions and a refused clean run. Remove the duplicate and check that the diagnostic clears. Verify a command in source links to Command Input while the same Jupyter cell reaches the kernel unchanged.
4. **Real-editor matrix.** Each published client opens a file, reports a diagnostic, completes, navigates to a definition, renames and formats. Every client with interactive execution also runs the cell acceptance cases through its native controls. Record results per feature and editor, including any host limitation. A server test alone cannot establish that an editor command works.
5. **Portable projects.** Open two same-named archives in separate folders. Change an imported type in an unsaved buffer and verify diagnostics only in its project. Rename it across modules, create and move a test, run the dirty snapshot and verify that disk bytes stay unchanged. Save All, reopen and run the archive from the CLI. Verify the lock, untouched binary assets, source mappings and cached executable after a rename. Repeat with the private working tree adapter.
6. **Save conflicts.** Open the same archive in two processes, save from one and attempt a stale save from the other. Exercise Compare and Save As. Fail a write partway through and confirm that the original archive and pending edits survive. Check that opening a project with a build recipe never runs the recipe.
