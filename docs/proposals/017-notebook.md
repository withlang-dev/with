# v0.17 notebook

`with notebook` starts a local web server and opens the notebook in the user’s default browser. A new notebook opens with the cursor in the first cell, ready to type. The application and the With execution engine ship in the `with` binary.

## Three ways to work

| Command | What opens | What Save writes |
|---|---|---|
| `with notebook` | A new notebook with the With kernel | A `.wnb` file by default |
| `with notebook analysis.with` | With source split into interactive cells | Plain With source, including the cell markers |
| `with notebook analysis.ipynb` | A standard Jupyter notebook | The same `.ipynb` file |
| `with notebook analysis.wnb` | A portable With project with its own source, dependencies, attachments and results | An atomically replaced ZIP archive |

All three use one interface. Opening a document restores its contents without executing its cells. Save preserves the original format. Conversion is an explicit action.

## From the terminal to the first cell

1. The command resolves the requested file relative to the directory where it was invoked. A new notebook starts in that directory. An existing file starts in its parent directory. This starting directory is the root of the file navigator and file dialogs. For an unreadable file, unsupported extension or invalid notebook, the command names the path and cause in the terminal and exits unsuccessfully.
2. The server binds to `127.0.0.1` on an available port. Once it can serve the application, the terminal prints the authenticated URL and `Ctrl+C to stop`. The command stays in the foreground.
3. With asks the operating system to open that URL once in the default browser. The first page is the requested document. The editor becomes usable while the kernel starts. If the browser launch fails, the terminal explains how to open the printed URL and the server keeps running. If the server fails to start, the command reports the cause and exits before requesting a browser.
4. A new document is called `Untitled.wnb`. It contains one empty code cell in edit mode. The first save chooses its path. An existing document opens at the top with its first cell selected and Markdown rendered. An empty document offers the same first cell as a new one.

Closing the browser tab leaves the server and its live sessions running. The server keeps the open document list, unsaved buffers and active selection in memory for the lifetime of the launch. Returning to the printed URL restores the workspace and reconnects to the sessions. Ctrl+C in the terminal or **Shut Down** in the application ends all sessions and stops the server. A connected page then reads **Server stopped** and shows the launch command.

## The page

The page opens with a single fixed header and a scrolling column of cells. **Files** opens a collapsible navigator on the left. Opening a second document reveals a row of tabs above the cells. The header acts on the active document. Actions for a cell appear beside that cell.

### First launch

```text
 Files   Untitled.wnb   Unsaved                Save    Run All    With · Ready ▾    ⋯
──────────────────────────────────────────────────────────────────────────────────────

        ▶  │ ▏                                        Shift+Enter to run   Code ▾  ⋯
           │

                              + Code     + Markdown
```

The caret and the Run button draw the eye first. The shortcut hint sits in the empty editor, disappears on the first keystroke and stays out of the document. The two insertion buttons stay below the last cell. The remaining space belongs to the next cells.

### A working notebook

```text
 Files   analysis.wnb   Saved                  Save    Run All    With · Ready ▾    ⋯
──────────────────────────────────────────────────────────────────────────────────────

             Monthly sales
             Revenue for the first quarter, in thousands.

       [1]   let sales = [12, 18, 24]

        ▶  │ sales[0] + sales[1] + sales[2]                                Code ▾  ⋯
       [2] │
             54

                              + Code     + Markdown
```

Here the heading and sentence are one rendered Markdown cell. The second code cell is selected. The number in brackets is its execution count. The result belongs to the expression directly above it. Moving selection leaves both the count and the result in place.

### Switching files

```text
 Files   analysis.wnb   Saved                  Save    Run All    With · Ready ▾    ⋯
──────────────────────────────────────────────────────────────────────────────────────
 sales              +  │ analysis.wnb ×   clean.with • ×   report.ipynb ×
                       │ ━━━━━━━━━━━━━━━
 ▾ notebooks           │
     analysis.wnb      │         Monthly sales
     report.ipynb      │         Revenue for the first quarter, in thousands.
 ▸ archive             │
   clean.with          │   [1]   let sales = [12, 18, 24]
                       │
                       │    ▶  │ sales[0] + sales[1] + sales[2]            Code ▾  ⋯
                       │   [2] │
                       │         54
```

The underline marks the active tab. The dot on `clean.with` marks unsaved edits. **Files** hides the tree completely, leaving the tabs available for switching. Closing all but one document returns the remaining notebook to the single-document layout.

### Dimensions and visual hierarchy

- The header spans the window, is 52 CSS pixels high and has 20 pixels of horizontal padding. A fine rule separates it from the page. Files, the title and save state align left. The action group aligns right in the order shown.
- The navigator occupies 240 pixels below the header and scrolls independently. The tab row is 40 pixels high and spans the remaining width. It scrolls horizontally to keep the active tab visible.
- The cell column is centred in the remaining area, at most 960 pixels wide including the gutter, with at least 24 pixels on either side. It starts 32 pixels below the tabs or header. Cells have 20 pixels of vertical separation. A 48-pixel left gutter holds run controls and execution counts. Code, rendered text and output share a left edge.
- Code uses the system monospace face at 14 pixels with a 22-pixel line height and 12 pixels of inner padding. Inputs grow with their lines. Rendered Markdown uses the system text face at 16 pixels with a 24-pixel line height. Headings, lists and tables retain their document structure. Labels use 13-pixel text.
- The page follows the system light or dark appearance. Markdown and results sit on the page. Code has a faint contrasting background. A 2-pixel accent line identifies the selected cell, and keyboard focus adds a visible outline. A single accent colour marks actions and selection. Errors use a distinct icon, text and colour.
- Each input reserves 112 pixels at the right for cell controls, visible on the selected cell. Long code lines scroll within the input. Selecting a different cell keeps the text and output aligned. The page scrolls vertically as a single document.

## Header

| Control | Behaviour |
|---|---|
| Files | Opens or closes the navigator. The first opening reveals the active file. Subsequent openings restore expanded folders and scroll position. |
| Document title | Shows the filename. A long name shortens in the middle, keeping its extension visible. Focus or hover reveals the full path. Selecting the title opens Save As. |
| Save state | Reads **Unsaved**, **Saving…**, **Saved** or **Save failed**. An edit made during a save returns the state to Unsaved when that write completes. |
| Save | Writes the current document. The first save opens the name and location dialog. |
| Run All | Runs cells in order. While any execution is active, this same position holds **Interrupt**. |
| Kernel and state | Shows the kernel name and state, such as **With · Ready**. Its menu offers **Select Kernel** for notebook files and **Restart Kernel** for the current session. |
| More (`⋯`) | Groups **New Notebook**, **Open…**, **Save As…** and **Close** together, then **Attachments**, **Clear All Outputs** and **Keyboard Shortcuts**, with **Shut Down** last. |

Menus open below their control. One is open at a time. Escape dismisses the current menu or dialog and returns focus to its trigger. Confirmation dialogs name the affected document or session and label the action explicitly.

## File navigator

The root folder name and a **+** menu sit above the tree. Folders expand in place. Each level lists folders first, then `.with`, `.ipynb` and `.wnb` files, alphabetically within each group. Selecting a file opens it in a new document tab. Selecting a file already open activates its existing tab, including when opened through another path to the same file.

The active file is highlighted in the tree. Each row exposes a **⋯** menu on hover, focus or touch. The menu names the target. The root menu and folder menus offer **New Notebook** and **New Folder**. Files and folders beneath the root also offer **Rename** and **Delete**.

| Action | Result |
|---|---|
| New Notebook | Opens a fresh, unsaved `.wnb` tab in the chosen folder. The suggested name advances from `Untitled.wnb` to `Untitled 2.wnb` and so on to avoid a collision. First save confirms the name. |
| New Folder | Opens an inline name field. Enter creates the folder and expands it. Escape cancels. |
| Rename | Edits the name in place. Enter commits and Escape cancels. Renaming a file keeps its extension. A successful rename updates the tree, open tabs and save destinations together, including descendants of a renamed folder. The buffers and live sessions stay attached. |
| Delete | Shows the relative path and asks for confirmation. A folder must be empty. An open file must first be closed through its tab, giving the user a chance to save edits. |

A name conflict or filesystem error appears beside the affected row and leaves the original item intact. All file operations stay within the launch root after resolving symbolic links.

## Document tabs

Each tab shows the filename, an unsaved dot when applicable and a close button. Matching filenames include enough of their parent paths to distinguish them. Focus or hover reveals the full path. A busy indicator marks an executing tab. A background tab waiting for input or reporting an error shows its state beside the name and leaves focus where it is.

Switching tabs restores the selected cell, caret, scroll position, undo history, edits and output. Each open document keeps its own kernel session, bindings and execution count. A running cell continues when the user switches away. Its output, input prompts and diagnostics stay with the originating document. Save, Run All, Interrupt and Restart Kernel target the active tab. Switching tabs neither saves nor runs code.

The server manages a separate kernel process for each With session. Restart replaces that process. If a kernel crashes or reports a poisoned session, the server starts a fresh kernel for that document and reports the lost state. For a stuck native call, Restart Kernel terminates and replaces the affected process. Other documents retain their sessions. Saved output and unsaved edits belong to the document and survive kernel replacement.

Closing a document tab ends just its session. A busy tab asks for confirmation before stopping execution. Closing a background tab preserves the current selection. Closing the active tab selects the next tab to the right, or the preceding tab at the end. With a single document, **Close** is available in the header’s More menu. Closing the last document reveals the navigator and **New Notebook** and **Open** in the empty work area. The server stays available.

## Working with cells

Each document has one selected cell. Clicking an input places the caret. Clicking the gutter selects the cell. Escape leaves editing and selects the cell. Enter edits the selection. While editing, ordinary typing and cursor keys belong to the editor.

| Place | Action |
|---|---|
| Left gutter | The selected or hovered code cell shows **Run Cell** (▶). Its count stays visible below the button. Other code cells show their count or empty brackets. The running cell shows a busy indicator and **Interrupt** even when selection moves. |
| Upper right of the selected input | The type menu switches between **Code** and **Markdown**, keeping the source text. The adjacent menu offers **Move Up**, **Move Down**, **Duplicate**, **Clear Output** and **Delete** as applicable. |
| Between cells | Hover or keyboard focus reveals **+ Code** and **+ Markdown** in the gap. Choosing either inserts a cell there and starts editing. The same pair is always visible at the end. |
| Code | Syntax highlighting, indentation and completion use the current text and session. The completion list opens at the caret. Enter accepts a suggestion and Escape dismisses the list before leaving edit mode. |
| Markdown | Running or leaving the editor renders the text in place. Double-click or Enter returns to its source. Markdown rendering happens locally and leaves the execution count unchanged. |
| Raw notebook cell | Shows its literal text with a **Raw** label. Editing and saving preserve the raw cell kind. Run All passes over it. |

After deletion the next cell becomes selected, or the preceding one at the end. Deleting the last cell leaves an empty input. Undo restores a deleted cell with its output. Moving, duplicating or deleting cells changes the document. Only an explicit execution or kernel action changes the live session. A duplicate starts with fresh identity, empty output and an empty count.

### Keyboard and touch

| Shortcut | Action |
|---|---|
| Shift+Enter | Run or render and advance. At the end, add a code cell and place the caret there. |
| Ctrl+Enter or Cmd+Enter | Run or render in place. |
| Ctrl+S or Cmd+S | Save. |
| Ctrl+Space | Request completion in a code cell. |
| Escape / Enter | Select the cell / edit the selected cell. |
| ↑ / ↓ in selection mode | Select the previous / next cell and scroll it into view. |
| A / B in selection mode | Insert a code cell above / below and start editing. |
| Ctrl+Z or Cmd+Z | Undo text edits in edit mode or structural changes in selection mode. |

Tab and Shift+Tab traverse the header, navigator, document tabs, cell controls and insertion points in reading order. In the tree, Up and Down move between visible rows, Right expands and Left collapses or moves to the parent. Enter opens the selected file. In the tab row, Left and Right switch documents. Escape from the code editor returns to cell navigation. Each icon has a visible tooltip and an accessible name including its target. A screen reader announces the active document, unsaved state, cell position, kind, execution state, errors and save failures. Stream output stays available for reading without announcing each fragment.

Below 960 CSS pixels the navigator slides over the document. Opening a file, tapping outside the panel or pressing Escape dismisses it. The tab row stays horizontally scrollable. On touch screens it grows to 48 pixels high.

Below 720 CSS pixels the header has two 48-pixel rows. Files, the title, save state and More occupy the first. Save, Run All or Interrupt, and the kernel control occupy the second. The kernel name shortens before its state does. The page uses 12-pixel side margins and a 44-pixel gutter. Cell type and More move above the selected input, freeing the full input width. The shortcut hint moves below the empty editor.

On touch screens a tap selects a cell and exposes its actions. Insertion controls appear below the selection, and **Insert Above** in the cell menu reaches the first position. Touch targets are at least 44 pixels in each dimension. At 320 CSS pixels and at 200% zoom the page still fits horizontally. Wide code, tables and output scroll inside their own regions.

## Running and reading results

**Run Cell** submits the current buffer once. Shift+Enter moves focus on submission. Output always returns to the cell that produced it. Each submission retains its own source snapshot, so editing during a run marks the result **Source changed**. An error link then opens the submitted text at the reported line. Running the edited cell replaces that result.

**Run All** starts at the top in the current session. It captures the cell order and text at the time of the click. The header reports progress through the code cells, for example **Running 2 of 5**. The application submits one code cell at a time, renders Markdown in place and stops at the first error or interruption. The failing cell comes into view. While a run is active, text editing and saving remain available. Structural changes and further run commands wait for the user to invoke them after the run ends.

| Output | Presentation directly below its input |
|---|---|
| Text and streams | Monospace text preserves whitespace and arrival order. A final expression result appears once. An empty result takes no space. |
| Tables and images | A table uses a header row and aligned columns. Images scale down to the column width and open at natural size on request. The renderer uses a supported safe MIME representation, with plain text as the fallback. |
| Long output | The first 320 pixels are visible. **Show more** expands the result and changes to **Collapse**. A separate truncation notice identifies any data discarded by the kernel. |
| Input request | A labelled field appears at the end of the output. Enter sends the response. Password input is masked and kept out of the document. |
| Error | Earlier output stays visible. A concise message and a link to the source line appear first. **Details** expands the diagnostic or trace in place. |

Clearing output removes the displayed results and counts from the document. The live bindings remain available. In a notebook file, new or cleared output marks the document unsaved. Running a `.with` file changes only its interactive view.

## Time-travel debugging

**Debug Cell** in the cell menu starts recording before the first statement. Selecting a line in the gutter toggles a breakpoint. While paused, a compact strip below the header shows the branch, event, **Step Back**, **Reverse Continue**, forward stepping and **Continue**. An expandable panel shows the stack, local values, moves and drops for the selected stop.

Selecting an earlier stop changes the strip to **History**. The editor shows the original submitted source and highlights the statement about to execute. Earlier output is shown with its event. **Return to Live** restores the original stop. **Resume Here** executes from the selected stop on a new branch. An effect such as appending to a file can happen again on that branch. The history panel shows the path taken through cells in execution order, including repeated visits to one cell.

Each document has its own recording. Switching tabs preserves a paused stop. The strip and inspector close when debugging ends. Saving a notebook stores document results independently of debugger memory.

## Session states and recovery

| State | What the user sees and can do |
|---|---|
| Starting / Ready | The kernel control shows progress. Editing is available immediately. Run controls become active when the kernel is ready. |
| Running / Waiting for input | The active cell is marked and Interrupt is available in the header. An input request has a link back to its field. |
| Interrupting | The request has been sent. The state changes to Ready when execution actually stops. If native code remains busy, the message explains the delay and offers Restart Kernel. |
| Restarting | Confirmation explains that live bindings will be cleared. The document and outputs remain. A fresh session labels earlier results **Previous session** until rerun. |
| Kernel unavailable | The header names the requested kernel. An inline notice offers a matching kernel selection or a retry. The user can still edit and save the document. |
| Disconnected | A narrow banner offers **Reconnect**. The editor retains unsaved changes. Reconnection checks the session identity and the outcome of any outstanding run before enabling execution. A lost session is reported explicitly. |

Reopening a file shows saved outputs as earlier results. Restarting or reconnecting never automatically runs a cell.

## Opening and saving

**Open** and **Save As** use a compact dialog. The folder path runs across the top, folders and supported files fill the centre, and **Cancel** and **Open** or **Save** sit at the bottom right. Save As adds a filename field, initially selected up to the extension. The dialog starts in the document directory. The server confines file operations from the picker to its launch root, including after resolving symbolic links.

Save writes a complete replacement atomically. A failed save keeps the buffer and shows the reason with **Retry** and **Save As**. If the file changed on disk, a dialog offers **Save a Copy**, **Reload from Disk** or **Cancel**, with confirmation before discarding edits. Save As confirms replacement of an existing file. Changing the format uses explicit conversion.

**New Notebook** and **Open** keep the other tabs intact. A failed open leaves the current document selected. Save As associates the active tab with its new path and keeps the current session. If another tab owns the destination, the dialog offers to switch to that tab or choose another name.

**Close** on an unsaved document offers **Save**, **Discard** and **Cancel**. A failed or cancelled save keeps the document open. **Shut Down** lists unsaved documents and running sessions across all tabs. It offers **Save All and Shut Down**, **Discard and Shut Down** and **Cancel**. All requested saves must succeed before shutdown begins. Closing or reloading the browser tab with unsaved changes in any document requests the browser’s standard warning.

## Native notebook format (`.wnb`)

A With Notebook is a portable With project archive. Its descriptor is `notebook.toml`. Version 1 stores one source file, the project manifest and lock, attachments, and the latest ordered outputs with their provenance. The debugger keeps recordings, branch state and execution history in the live kernel.

```text
analysis.wnb
├── notebook.toml
├── notebook.with
├── with.toml
├── .with/lock.json
├── attachments/
│   └── quarter.csv
└── outputs/
    ├── b2/
    │   ├── index.toml
    │   └── 0.txt
    └── d4/
        ├── index.toml
        └── 0.txt
```

### One source file

`notebook.with` is the authoritative UTF-8 source. The notebook application, editor and converter share the top-level `// %%` and `// %% [markdown]` boundaries. Markdown is written as With comments. Exporting source copies this file byte for byte. A user can check the entire script with `with check analysis.wnb` or check the extracted file with `with check notebook.with`. A script diagnostic maps back to the cell and line. Interactive commands and session-only declarations remain subject to ordinary script checks on export.

```with
// %%
var x = 10
// %%
print(x)
// %%
x = 20
// %%
print(x)
```

The two identical print cells have different results. This is the complete descriptor for that example.

```toml
format = 1
cells = ["a1", "b2", "c3", "d4"]
```

The descriptor pairs one ID with each parsed cell in order, including Markdown and empty cells. IDs are generated, unique within the document and composed of 1 to 64 lowercase ASCII letters and digits. A move carries the ID and output. An edit keeps the ID. Insertion or duplication allocates a fresh ID. Deletion removes the ID and its outputs on the next save. A count mismatch, duplicate ID or output for an unknown ID identifies a malformed notebook.

### Project and attachments

Opening a native notebook gives the kernel a private working directory rooted at the validated project. A new notebook starts with a generated `with.toml` and an empty package-manager lock. Existing `with.toml` and `.with/lock.json` files keep their ordinary project formats. Package discovery ends at this root. `%get` and `%remove` operate here, update the document’s dependency files and mark it unsaved. On reopen the package manager uses the recorded pins. A missing artifact leaves the document readable and identifies the package needed for execution.

**Attachments** in the document menu lists names and sizes and offers Add, Save a Copy and Remove. Files retain their exact bytes and project-relative paths under `attachments/`. Code can read `attachments/quarter.csv` and Markdown can link to the same file. Replacing an existing attachment requires confirmation. Saving packages the managed document files and attachments. Other files created by a running cell stay in the working directory. The server preserves that directory and reports its path on close if it contains user-created files outside the document.

### Output index

Each code cell with saved output has one `outputs/<id>/index.toml`. The ID associates a result with its cell even after reordering. The index records what produced the result. For example, the following index describes one run with a printed line and a rich display. The digest fields are illustrated separately below.

```toml
[[output]]
kind = "stdout"
file = "0.txt"

[[output]]
kind = "display"
"text/plain" = "1.txt"
"image/png" = "1.png"
```

The array preserves arrival order, including interleaved `stdout`, `stderr`, `display`, `result` and `error` items. Each stream item references one UTF-8 file. A display or final result maps each MIME type to a file and includes a plain-text representation. PNGs and other binary representations store their native bytes. An error records `name`, `message` and a UTF-8 traceback `file`. File references are unique basenames in the cell’s output directory. Missing members, malformed item fields and invalid MIME payloads produce a diagnostic naming the cell and item.

Each completed run replaces that cell’s previous index and payloads, including when the run ends in an error after producing output. A run with empty output or Clear Output removes the saved result. Execution counts may be stored as an optional integer `count` on the index. They label results independently of document order and the new kernel’s counter.

### Provenance and stale results

Each native execution records two lowercase SHA-256 digests at the start of the index. An imported result whose original inputs are unknown uses `provenance = "unknown"` in place of both digests. It stays labelled **Unverified** until the cell runs. The following complete index is for `b2` in a dependency-free copy of the four-cell example, before adding the CSV attachment.

```toml
source = "b65b5c01e2e754f09757f2c828db9419890c41ad1cb27be76cb9b8e231645bef"
inputs = "ed34cf8c6a3670ba6a3cf69146365e459de209b53d417d7f745620027de61bd2"

[[output]]
kind = "stdout"
file = "0.txt"
```

- `source` hashes the exact UTF-8 bytes submitted for the cell, excluding the marker line and retaining line endings. Both print cells hash the same `print(x)` line with its trailing LF. Their respective `0.txt` files contain `10` and `20` followed by LF.
- `inputs` hashes a sequence of UTF-8 records. Each record is the name, one ASCII space, the lowercase SHA-256 digest of the corresponding bytes and one LF. Include `with.toml`, then `.with/lock.json`, then attachment paths sorted by UTF-8 bytes, then the IDs of preceding code cells in document order paired with their source digests. The example uses project name `sample`, an empty version 1 lock and zero attachments.
- Capture both digests at submission, including during Run All. Saving retains the values from execution. Editing while a cell runs can therefore make its result stale as soon as it arrives.

Show **Source changed** for a source mismatch and **Inputs changed** for an input mismatch. Editing an earlier code cell, moving a dependency, changing a pin or replacing an attachment can invalidate a downstream result. In the example, changing `10` to `15` marks both print results as potentially stale. Markdown edits leave code fingerprints intact.

These digests describe the document inputs. A matching fingerprint says those inputs match. Live state can also depend on out-of-order runs, external data and time. Such results retain their **Previous session** label on reopen. A fresh Run All establishes results for the current document order.

### Trust and saving

The notebook reader applies the shared archive checks before exposing content. It rejects escaping paths, links, duplicate members, inconsistent sizes and decompression beyond the configured limits. Loading previews, inspecting attachments and rendering a document leave the kernel idle. Dependency retrieval requires an explicit package operation.

Saved outputs are untrusted on open in both notebook formats. The renderer sanitizes Markdown, HTML and SVG, blocks scripts and external resource loads and offers plain text when it cannot render a safe representation. A notebook cannot declare its own outputs trusted. A matching source hash establishes provenance only. The browser never serves arbitrary archive members as application assets.

Save snapshots the document and writes a complete temporary ZIP in the destination directory. The writer finishes, flushes and closes the archive, checks for an external edit and atomically renames it into place. An interruption or failed write leaves the last saved version and current buffer intact. Saving rewrites the archive, so large attachments cost time and temporary disk space on each save. The application shows byte progress and supports cancellation before replacement.

## Reproducible execution

`with notebook run analysis.ipynb` starts a fresh session, runs the code cells in order and writes `analysis.executed.ipynb`. The corresponding result for `analysis.wnb` is `analysis.executed.wnb`. The runner preserves source, metadata and attachments. `-o` names another destination. Replacing the input requires an explicit request and an atomic write.

The runner stops on the first error by default. `--continue` lets the remaining cells run. Any failed cell makes the command exit unsuccessfully. A run of a `.with` file sends results to the caller and leaves the script unchanged.

The runner launches one kernel process for the document and closes it when the run ends. Each code cell is a submission. Earlier bindings remain available under the kernel’s ownership rules.

## Source notebooks

The notebook, editor and converter share a single interpretation of `// %%` code cells and `// %% [markdown]` comment cells. Source before the first marker is included. A script without markers opens as a single code cell. Markdown renders from comments. Execution counts and output stay in the interactive view.

`with notebook convert` imports marked With source into either notebook extension and exports With notebooks as marked source. Export keeps code and Markdown in order. A plain script carries the source. The converter lists any outputs, attachments, project dependencies or metadata left behind and preserves the original.

## Local server

The `with` binary embeds the local browser application and its assets. CodeMirror 6 provides cell editing. A WebSocket carries Jupyter message shapes to the session engine. A small HTTP server in `std.http` supplies routing, static assets and the WebSocket upgrade.

The server requires a random launch token, validates the request host and checks the browser origin for state changes and WebSocket upgrades. The initial browser navigation establishes an authenticated session and removes the launch credential from the visible address. The terminal link remains usable while the server runs. Each launch has its own port and credential.

The interactive command owns browser launch. `with notebook run` and `with notebook convert` complete in the terminal.

## Jupyter interchange

`.ipynb` uses Jupyter nbformat 4.5. Opening and saving it preserves cell IDs, code, Markdown, raw cells, attachments, MIME bundles, execution counts and unknown metadata. A declared kernel takes precedence. A declared foreign language requires a matching kernel. An unlabelled file asks for a kernel before execution. An unavailable kernel leaves the notebook editable and a headless run reports the error.

`with notebook convert analysis.wnb -o analysis.ipynb` writes a Jupyter document with `metadata.kernelspec.name` set to `with` and the kernel’s `language_info`. It translates cells, output order and MIME alternatives, base64-encodes binary Jupyter payloads and puts optional provenance under `metadata.with`. The inverse operation requires With source. It preserves compatible IDs, generates native IDs where needed and labels imported results with unknown provenance when the original execution inputs are unavailable.

Conversion checks representability before writing. Examples requiring a decision include a raw Jupyter cell, a foreign kernel, a source line that would become an extra cell boundary, project dependencies and standalone datasets. The converter names the affected cells or files and asks for an explicit choice before any loss. A headless conversion with unresolved loss exits unsuccessfully. The source file remains available.

## Acceptance

### Browser launch and layout

- On macOS, Linux and Windows, launch `with notebook` from a terminal. Observe one default-browser request after the server is ready. Type immediately, run with Shift+Enter, see the result and continue typing in the next cell. Save, close the browser tab and reopen the terminal URL. Confirm the live binding survives. Stop the server and verify that it releases its port.
- Repeat with each supported extension, including a filename with spaces and non-ASCII characters. Verify that the browser opens the requested document, preserves its format on save and runs zero cells on open. Run and convert commands make zero browser requests.
- Deny browser launch and open the printed URL manually. Test a server startup failure separately. Launch two notebooks concurrently and verify independent addresses, credentials and sessions.
- Capture first launch, the working example, running, error and disconnected states at desktop and phone widths. Check that the result aligns with its input, the header remains usable while scrolling and wide output stays inside the cell. Exercise light and dark appearance, 200% zoom and a 320-pixel viewport.
- Complete a keyboard-only pass and a touch pass through insertion, Markdown editing, execution, interruption, undo and save. Check visible focus, screen reader announcements and access to every action.
- Edit during a run, interrupt Run All, reconnect after a dropped connection and restart the kernel. Verify correct output placement, stale-result labels and one execution per request. Simulate a failed save and an external edit, then save a copy and compare both files.

### Navigation and independent sessions

- Expand nested folders and open all three extensions. Reopen a file through the dialog and verify that its existing tab receives focus. Open two files with the same name in different folders and distinguish them by their labels.
- Bind the same name to different values in two documents. Leave edits unsaved, start a run and switch tabs. Check the values, execution counts, unsaved indicators, caret, scroll position and output routing. Restart one kernel and verify the other session still has its binding.
- Collapse the tree, switch tabs and restore the tree. Verify that folders stay expanded. Repeat with the keyboard and with the narrow-screen drawer. Close tabs down to one and check that the row disappears.
- Create a folder and a notebook, save, rename the folder and save again. Confirm the new path. Exercise a name collision, an attempted escape from the launch root, cancelled deletion, an open file and a nonempty folder. Confirm deletion of a closed file and an empty folder.
- Close a busy document, cancel a close with unsaved changes, and force a save failure during Save All and Shut Down. Check that the remaining sessions and unsaved buffers survive. Reconnect through the terminal URL and verify the active document and open tabs.

### Execution and interchange

- Record a loop, step back to the previous iteration and inspect the earlier total. Browse past an append and check that the file is unchanged. Resume before the append and verify a second line. Switch tabs while paused and verify that both sessions still have the correct state.
- Run a two-cell program in all three formats. Rerunning the second cell preserves the first cell’s binding and its single side effect. Check that a saved `.with` script retains its markers and runs with `with run`. Check that unmarked source opens as one cell.
- Open a native archive with an independent ZIP reader. Check and run the extracted example source. Verify distinct outputs for the identical print cells, edit the first binding, move a cell, duplicate it and check ID and stale-result behaviour after a save and reopen.
- Open a notebook inside another project. Use `%get`, save and reopen. Confirm that only the notebook’s project changed. Test pinned resolution offline with a warm cache and an explicit missing-package diagnostic with a cold cache.
- Round-trip interleaved streams, a display with text and PNG forms, a final result, an error and a binary attachment. Compare item order and bytes. Exercise an invalid index, an untrusted HTML payload, a link, oversized output, a cancelled save and insufficient disk space.
- Convert a `.wnb` to `.ipynb` and execute it in JupyterLab. Open a JupyterLab notebook in With, edit it, save and reopen it in JupyterLab. Check IDs, raw and Markdown cells, attachments, MIME outputs, execution counts and unknown metadata. Exercise a lossy conversion and confirm that the source survives. A notebook declaring an unavailable foreign kernel remains editable and makes zero submissions to With.
- Run the example notebooks headlessly in CI and compare their outputs. Cover a With tour beginning with a C library, ownership across cells, a SQLite query displayed as a table, a raylib frame and text processing with regex and zlib.
- Exercise failure and continuation, an unavailable foreign kernel, interrupted writes and rejected browser requests with a missing token or unexpected origin or host.
