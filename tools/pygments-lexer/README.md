# Pygments Lexer for With

This package provides a [Pygments](https://pygments.org/) lexer for the [With programming language](https://github.com/withlang-dev/with).

It enables syntax highlighting for With code in any Pygments-compatible tool, including:
- **Sphinx** and **MkDocs** documentation sites
- **Jupyter** notebook exports (via `nbconvert`)
- **GitHub** code rendering (once registered upstream)
- Terminal viewers like `pygmentize`

## Features

- **Keywords**: all current With keywords (`fn`, `let`, `copy`, `opaque`, `union`, `ephemeral`, `module`, `global`, `dyn`, `contract`, `convention`, `resource`, `domain`, `c_import`, `no_suspend`, etc.)
- **Types**: primitives (`i8`..`i128`, `u8`..`u128`, `f32`, `f64`, `bool`, `str`) and standard library types (`List`, `HashMap`, `BTreeMap`, `Option`, `Result`, `Channel`, `Self`, `Unit`, `Never`, `CStr`, etc.)
- **Strings**: regular, f-strings with interpolation (`f"..."`), raw strings (`r"..."`, `r#"..."#`), and triple-quoted multiline strings (`"""..."""`)
- **Characters & bytes**: `'a'`, `b'x'` with escape sequences
- **Regex literals**: `/pattern/flags` with character classes
- **Numbers**: integers, floats, hex (`0xFF`), binary (`0b1010`), octal (`0o77`)
- **Performance and robustness**: Includes tests for pathological
  inputs, long tokens, malformed strings, and potential ReDoS issues.

## Installation instructions


### Linux / macOS:

```shell
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
```

### Windows (CMD):

```shell
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install .
```

## Usage

### Command line

```bash
pygmentize -l with samples/sample.with
```

### Python API

```python
from pygments import highlight
from pygments.lexers import get_lexer_by_name
from pygments.formatters import TerminalFormatter

code = 'fn main(): let x: i32 = 42'
lexer = get_lexer_by_name("with")
print(highlight(code, lexer, TerminalFormatter()))
```


## Testing

The lexer includes a comprehensive test suite covering correctness, ReDoS resistance, Unicode handling, and malformed input:

```bash
python -m unittest discover -s tests/
```

## Integration

This lexer provides syntax highlighting for:

- **nbconvert**: HTML exports of Jupyter notebooks
- **Static documentation**: Sphinx, MkDocs, and other Pygments-based systems
- **GitHub**: Once upstreamed to Pygments, GitHub will render .with files with syntax highlighting

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
