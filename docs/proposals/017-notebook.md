# v0.17 notebook

`with notebook` is With’s own notebook application. It runs With code locally without Python or a separate Jupyter server. A notebook can start as a script, move to a browser and be shared with a Jupyter user without changing how With executes a cell.

## Three ways to work

| Command | What opens | What Save writes |
|---|---|---|
| `with notebook` | A new notebook with the With kernel | An `.iwnb` file by default |
| `with notebook analysis.with` | With source split into interactive cells | Plain With source, including the cell markers |
| `with notebook analysis.ipynb` | A standard Jupyter notebook | The same `.ipynb` file |
| `with notebook analysis.iwnb` | A native With notebook | The same `.iwnb` file |

All three use one interface. Opening a document never runs it. Save preserves the original format. Conversion is an explicit action.

## First, reproducible execution

`with notebook run analysis.ipynb` starts a fresh session, runs the code cells in order and writes `analysis.executed.ipynb`. The corresponding result for `analysis.iwnb` is `analysis.executed.iwnb`. The runner preserves source, metadata and attachments. `-o` names another destination. Replacing the input requires an explicit request and an atomic write.

The runner stops on the first error by default. `--continue` lets the remaining cells run. Any failed cell makes the command exit unsuccessfully. A run of a `.with` file sends results to the caller and leaves the script unchanged.

With execution goes directly through the persistent session engine in process. Each code cell is a submission. An earlier binding is available in later cells subject to the same ownership rules as in the With kernel. The runner never reconstructs state by replaying cells.

## Source notebooks

The notebook, editor and converter share a single interpretation of `// %%` code cells and `// %% [markdown]` comment cells. Source before the first marker is included. A script without markers opens as a single code cell. Markdown renders from comments. Execution counts and output stay in the interactive view.

`with notebook convert` imports marked With source into either notebook extension and exports With notebooks as marked source. Export keeps code and Markdown in order. A plain script cannot carry saved output or arbitrary notebook metadata. Before a conversion would lose content, the tool identifies what cannot be represented and preserves the original.

## Browser application

The `with` binary embeds the local browser application and its assets. CodeMirror 6 provides cell editing. A WebSocket carries Jupyter message shapes to the session engine. A small HTTP server in `std.http` supplies routing, static assets and the WebSocket upgrade.

The application supports editing code and Markdown, running one cell or all cells, interruption, restart, rich output, completion and save. Restart clears the live session. Saved results remain document content and never stand in for live bindings.

The local server binds to `127.0.0.1`, requires a random launch token and checks both `Host` and `Origin` before accepting requests and WebSocket upgrades.

## Jupyter interchange

Both notebook extensions use the same nbformat 4.5 reader and writer. New With notebooks set `metadata.kernelspec.name` to `with` and use the kernel’s `language_info`. Optional With data belongs in `metadata.with`. An existing kernel declaration takes precedence over either extension. An unavailable kernel leaves the notebook editable and prevents execution until a suitable kernel is selected. A headless run reports the problem and exits unsuccessfully.

## Acceptance

- Rename a new `.iwnb` to `.ipynb` and execute it in JupyterLab with the With kernel installed. Open a JupyterLab notebook in With, edit it and reopen it in JupyterLab. Check IDs, cell kinds, attachments, MIME outputs, execution counts and unknown metadata.
- Run the same example in all three formats. Rerun the last cell and verify that the first cell’s side effect occurs only once. Save the script and run it with `with run`.
- Run the example notebooks headlessly in CI and compare their outputs. Cover a With tour beginning with a C library, ownership across cells, a SQLite query displayed as a table, a raylib frame and text processing with regex and zlib.
- Exercise failure and continuation, an unavailable foreign kernel, interrupted writes and rejected browser requests with a missing token or unexpected origin or host.
