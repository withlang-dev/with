# LSP-with

Sublime Text support for the [With programming language](https://github.com/with-lang/with).

## Features

- **Syntax highlighting** with unclosed string detection
- **LSP integration** (completion, go-to-definition, hover)
- **16 snippets** (fn, let, if, for, while, match, etc.)
- **Build system** (Ctrl+B with error navigation via F4)
- **Comment toggling** (Ctrl+/)

## Installation

**Sublime Text → Package Control → Install Package → LSP-with**

That's it. Zero configuration required.

### Manual

```bash
git clone https://github.com/with-lang/LSP-with.git ~/.config/sublime-text/Packages/LSP-with #put the Correct Sublime Packages path for your OS to drop the LSP-With in it
```

## Requirements

- Sublime Text 4 (build 4070+)
- LSP package (installed automatically with this package)
- The `with` toolchain installed and available in your system PATH

## Snippets

| Trigger | Expands to |
|---------|-----------|
| `fn` | `fn name(args) -> Type:` |
| `let` | `let name = value` |
| `if` | `if condition:` |
| `for` | `for item in collection:` |
| `main` | `fn main():` |
| `pr` | `print(message)` |

*(16 total - see `*.sublime-snippet` files in the package)*

## Build System

Press **Ctrl+B** to run the current file with `with run`.

Errors are clickable in the output panel — press **F4** to cycle through them and jump directly to the error location.

## License

MIT
