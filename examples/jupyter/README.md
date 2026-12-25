# spiral notebook

The raylib spiral from [`examples/spiral`](../spiral), built up one cell at a
time: open a window, define the function that draws one frame, animate it,
close the window.

The same notebook is here in three forms.

| File | What it is | Open it with |
|---|---|---|
| `spiral-notebook.with` | With source with `// %%` cell markers | `with notebook spiral-notebook.with`, or any editor |
| `spiral-notebook.ipynb` | A Jupyter notebook that names the With kernel | JupyterLab, VS Code, or any Jupyter client |
| `spiral-notebook.wnb` | A With Notebook archive: the source, `with.toml` and the lock file in one ZIP | Nothing yet; see below |

## Run it

From this directory, fetch the dependency once and run the notebook:

```sh
with get
with notebook spiral-notebook.with
```

`with get` builds raylib, which takes a minute. A window opens, the spiral
follows the mouse for ten seconds, and the window closes.

The notebook is plain With: `with check spiral-notebook.with` checks it as
a script.

For Jupyter, install the kernel once and open the notebook:

```sh
with kernel install
jupyter lab spiral-notebook.ipynb
```

Run the cells in order. The **Animate** cell can be run again for ten more
seconds. Define `draw_spiral` again with different numbers and run
**Animate** once more: the window stays open and the new function is the
one that draws.

## What each cell shows

- `use c_import("raylib.h")` reads the header. No bindings are written.
- `let background = ...` and the open window stay for later cells.
- `fn draw_spiral` is called by a later cell and can be redefined.
- The last expression of a cell (`frames`) is shown as its result.

## The `.wnb` file

`spiral-notebook.wnb` follows the archive layout in
`017-notebook.md`: `notebook.toml` (format 1 and one ID per cell),
`notebook.with`, `with.toml` and `.with/lock.json`. No command reads or
writes that format yet, so the file has been checked only as a ZIP with
those members. It carries no saved outputs.
