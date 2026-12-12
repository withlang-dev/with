# v0.17 notebook

`with notebook` starts a local web server and opens the notebook in the user’s default browser. A new notebook opens with the cursor in the first cell, ready to type. The application and the With execution engine ship in the `with` binary.

## Three ways to work

| Command | What opens | What Save writes |
|---|---|---|
| `with notebook` | A new notebook with the With kernel | An `.iwnb` file by default |
| `with notebook analysis.with` | With source split into interactive cells | Plain With source, including the cell markers |
| `with notebook analysis.ipynb` | A standard Jupyter notebook | The same `.ipynb` file |
| `with notebook analysis.iwnb` | A native With notebook | The same `.iwnb` file |

All three use one interface. Opening a document restores its contents without executing its cells. Save preserves the original format. Conversion is an explicit action.

## From the terminal to the first cell

1. The command resolves the requested file relative to the directory where it was invoked. A new notebook starts in that directory. An existing file starts in its parent directory. This starting directory is the root of the browser’s file picker. For an unreadable file, unsupported extension or invalid notebook, the command names the path and cause in the terminal and exits unsuccessfully.
2. The server binds to `127.0.0.1` on an available port. Once it can serve the application, the terminal prints the authenticated URL and `Ctrl+C to stop`. The command stays in the foreground.
3. With asks the operating system to open that URL once in the default browser. The first page is the requested document. The editor becomes usable while the kernel starts. If the browser launch fails, the terminal explains how to open the printed URL and the server keeps running. If the server fails to start, the command reports the cause and exits before requesting a browser.
4. A new document is called `Untitled.iwnb`. It contains one empty code cell in edit mode. The first save chooses its path. An existing document opens at the top with its first cell selected and Markdown rendered. An empty document offers the same first cell as a new one.

Closing the tab leaves the server and live session available at the printed URL. Returning to that URL reconnects to the session. Ctrl+C in the terminal or **Shut Down** in the application ends the session and stops the server. The tab then reads **Server stopped** and shows the command to open the document again.

## The page

The page has two parts, a single fixed header and a scrolling column of cells. The notebook occupies the whole working area. The header holds actions for the document. Actions for a cell appear beside that cell.

### First launch

```text
 Untitled.iwnb   Unsaved                       Save    Run All    With · Ready ▾    ⋯
──────────────────────────────────────────────────────────────────────────────────────

        ▶  │ ▏                                        Shift+Enter to run   Code ▾  ⋯
           │

                              + Code     + Markdown
```

The caret and the Run button draw the eye first. The shortcut hint sits in the empty editor, disappears on the first keystroke and stays out of the document. The two insertion buttons stay below the last cell. The remaining space belongs to the next cells.

### A working notebook

```text
 analysis.iwnb   Saved                         Save    Run All    With · Ready ▾    ⋯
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

### Dimensions and visual hierarchy

- The header spans the window, is 52 CSS pixels high and has 20 pixels of horizontal padding. A fine rule separates it from the page. The document title and save state align left. The action group aligns right in the order shown.
- The cell column is centred, at most 960 pixels wide including the gutter, with at least 24 pixels on either side. It starts 32 pixels below the header. Cells have 20 pixels of vertical separation. A 48-pixel left gutter holds run controls and execution counts. Code, rendered text and output share a left edge.
- Code uses the system monospace face at 14 pixels with a 22-pixel line height and 12 pixels of inner padding. Inputs grow with their lines. Rendered Markdown uses the system text face at 16 pixels with a 24-pixel line height. Headings, lists and tables retain their document structure. Labels use 13-pixel text.
- The page follows the system light or dark appearance. Markdown and results sit on the page. Code has a faint contrasting background. A 2-pixel accent line identifies the selected cell, and keyboard focus adds a visible outline. A single accent colour marks actions and selection. Errors use a distinct icon, text and colour.
- Each input reserves 112 pixels at the right for cell controls, visible on the selected cell. Long code lines scroll within the input. Selecting a different cell keeps the text and output aligned. The page scrolls vertically as a single document.

## Header

| Control | Behaviour |
|---|---|
| Document title | Shows the filename. A long name shortens in the middle, keeping its extension visible. Focus or hover reveals the full path. Selecting the title opens Save As. |
| Save state | Reads **Unsaved**, **Saving…**, **Saved** or **Save failed**. An edit made during a save returns the state to Unsaved when that write completes. |
| Save | Writes the current document. The first save opens the name and location dialog. |
| Run All | Runs cells in order. While any execution is active, this same position holds **Interrupt**. |
| Kernel and state | Shows the kernel name and state, such as **With · Ready**. Its menu offers **Select Kernel** for notebook files and **Restart Kernel** for the current session. |
| More (`⋯`) | Groups **New**, **Open…**, **Save As…** together, then **Clear All Outputs** and **Keyboard Shortcuts**, with **Shut Down** last. |

Menus open below their control. One is open at a time. Escape dismisses the current menu or dialog and returns focus to its trigger. Confirmation dialogs name the affected document or session and label the action explicitly.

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

Tab and Shift+Tab traverse the header, cell controls and insertion points in reading order. Escape from the code editor returns to cell navigation. Each icon has a visible tooltip and an accessible name including its target. A screen reader announces cell position, kind, execution state, errors and save failures. Stream output stays available for reading without announcing each fragment.

Below 720 CSS pixels the header has two 48-pixel rows. The title, save state and More occupy the first. Save, Run All or Interrupt, and the kernel control occupy the second. The kernel name shortens before its state does. The page uses 12-pixel side margins and a 44-pixel gutter. Cell type and More move above the selected input, freeing the full input width. The shortcut hint moves below the empty editor.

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

New and Open replace the current document and start a fresh session. For unsaved changes, New, Open and Shut Down first offer **Save**, **Discard** and **Cancel**. A failed or cancelled save keeps the document open. The application requests the browser’s standard warning on closing or reloading a tab with unsaved changes.

## Reproducible execution

`with notebook run analysis.ipynb` starts a fresh session, runs the code cells in order and writes `analysis.executed.ipynb`. The corresponding result for `analysis.iwnb` is `analysis.executed.iwnb`. The runner preserves source, metadata and attachments. `-o` names another destination. Replacing the input requires an explicit request and an atomic write.

The runner stops on the first error by default. `--continue` lets the remaining cells run. Any failed cell makes the command exit unsuccessfully. A run of a `.with` file sends results to the caller and leaves the script unchanged.

With execution goes directly through the persistent session engine in process. Each code cell is a submission. An earlier binding is available in later cells subject to the same ownership rules as in the With kernel. The runner never reconstructs state by replaying cells.

## Source notebooks

The notebook, editor and converter share a single interpretation of `// %%` code cells and `// %% [markdown]` comment cells. Source before the first marker is included. A script without markers opens as a single code cell. Markdown renders from comments. Execution counts and output stay in the interactive view.

`with notebook convert` imports marked With source into either notebook extension and exports With notebooks as marked source. Export keeps code and Markdown in order. A plain script cannot carry saved output or arbitrary notebook metadata. Before a conversion would lose content, the tool identifies what cannot be represented and preserves the original.

## Local server

The `with` binary embeds the local browser application and its assets. CodeMirror 6 provides cell editing. A WebSocket carries Jupyter message shapes to the session engine. A small HTTP server in `std.http` supplies routing, static assets and the WebSocket upgrade.

The server requires a random launch token, validates the request host and checks the browser origin for state changes and WebSocket upgrades. The initial browser navigation establishes an authenticated session and removes the launch credential from the visible address. The terminal link remains usable while the server runs. Each launch has its own port and credential.

The interactive command owns browser launch. `with notebook run` and `with notebook convert` complete in the terminal.

## Jupyter interchange

Both notebook extensions use the same nbformat 4.5 reader and writer. New With notebooks set `metadata.kernelspec.name` to `with` and use the kernel’s `language_info`. Optional With data belongs in `metadata.with`. An existing kernel declaration takes precedence over either extension. An unavailable kernel leaves the notebook editable and prevents execution until a suitable kernel is selected. A headless run reports the problem and exits unsuccessfully.

## Acceptance

### Browser launch and layout

- On macOS, Linux and Windows, launch `with notebook` from a terminal. Observe one default-browser request after the server is ready. Type immediately, run with Shift+Enter, see the result and continue typing in the next cell. Save, close the tab and reopen the terminal URL. Confirm the live binding survives. Stop the server and verify that it releases its port.
- Repeat with each supported extension, including a filename with spaces and non-ASCII characters. Verify that the browser opens the requested document, preserves its format on save and runs zero cells on open. Run and convert commands make zero browser requests.
- Deny browser launch and open the printed URL manually. Test a server startup failure separately. Launch two notebooks concurrently and verify independent addresses, credentials and sessions.
- Capture first launch, the working example, running, error and disconnected states at desktop and phone widths. Check that the result aligns with its input, the header remains usable while scrolling and wide output stays inside the cell. Exercise light and dark appearance, 200% zoom and a 320-pixel viewport.
- Complete a keyboard-only pass and a touch pass through insertion, Markdown editing, execution, interruption, undo and save. Check visible focus, screen reader announcements and access to every action.
- Edit during a run, interrupt Run All, reconnect after a dropped connection and restart the kernel. Verify correct output placement, stale-result labels and one execution per request. Simulate a failed save and an external edit, then save a copy and compare both files.

### Execution and interchange

- Rename a new `.iwnb` to `.ipynb` and execute it in JupyterLab with the With kernel installed. Open a JupyterLab notebook in With, edit it and reopen it in JupyterLab. Check IDs, cell kinds, attachments, MIME outputs, execution counts and unknown metadata.
- Run the same example in all three formats. Rerun the last cell and verify that the first cell’s side effect occurs only once. Save the script and run it with `with run`.
- Run the example notebooks headlessly in CI and compare their outputs. Cover a With tour beginning with a C library, ownership across cells, a SQLite query displayed as a table, a raylib frame and text processing with regex and zlib.
- Exercise failure and continuation, an unavailable foreign kernel, interrupted writes and rejected browser requests with a missing token or unexpected origin or host.
