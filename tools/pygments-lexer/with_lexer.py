"""
Pygments lexer for the With programming language.
"""
from pygments.lexer import RegexLexer, include
from pygments.token import (
    Text, Comment, Keyword, Name, String, Number,
    Operator, Punctuation
)

__all__ = ['WithLexer']


class WithLexer(RegexLexer):
    name = 'With'
    aliases = ['with']
    filenames = ['*.with']
    mimetypes = ['text/x-with']

    tokens = {
        'root': [
            include('comments'),
            include('whitespace'),
            include('strings'),
            include('chars'),
            include('keywords'),
            include('types'),
            include('numbers'),
            include('regex'),
            include('operators'),
            include('punctuation'),
            include('identifiers'),
        ],

        'comments': [
            (r'///.*$', Comment.Special),
            (r'//!.*$', Comment.Special),
            (r'//.*$', Comment.Single),
        ],

        'whitespace': [
            (r'\s+', Text),
        ],

        'strings': [
            (r'"""', String, 'triple-string'),
            (r'r###"', String, 'raw-string-3'),
            (r'r##"', String, 'raw-string-2'),
            (r'r#"', String, 'raw-string-1'),
            (r'r"', String, 'raw-string-0'),
            (r'f"', String.Interpol, 'fstring'),
            (r'"', String, 'string'),
        ],

        'triple-string': [
            (r'"""', String, '#pop'),
            (r'\\.', String.Escape),
            (r'[^"\\]+', String),
            (r'"', String),
        ],

        'raw-string-0': [
            (r'"', String, '#pop'),
            (r'[^"]+', String),
        ],
        'raw-string-1': [
            (r'"#', String, '#pop'),
            (r'[^"]+', String),
            (r'"(?!#)', String),
        ],
        'raw-string-2': [
            (r'"##', String, '#pop'),
            (r'[^"]+', String),
            (r'"(?!##)', String),
        ],
        'raw-string-3': [
            (r'"###', String, '#pop'),
            (r'[^"]+', String),
            (r'"(?!###)', String),
        ],

        'fstring': [
            (r'"', String.Interpol, '#pop'),
            (r'\{', String.Interpol, 'fstring-interp'),
            (r'[^"{\\]+', String.Interpol),
            (r'\\.', String.Escape),
        ],
        'fstring-interp': [
            (r'\}', String.Interpol, '#pop'),
            include('root'),
        ],

        'string': [
            (r'"', String, '#pop'),
            (r'\\.', String.Escape),
            (r'[^"\\]+', String),
        ],

        'chars': [
            (r"b'(?:[^'\\\n]|\\.)'", String.Char),
            (r"'(?:[^'\\\n]|\\.)'", String.Char),
            (r"'[a-zA-Z_][a-zA-Z0-9_]*", Name.Label),
        ],

        'keywords': [
            (r'\b(fn|let|var|type|use|if|else|match|for|in|while|loop|return|break|'
             r'continue|and|or|not|as|mut|pub|impl|trait|extend|defer|with|comptime|'
             r'const|async|await|extern|unsafe|gen|yield|spawn|error|select|scope|'
             r'move|where|enum|copy|opaque|union|ephemeral|module|global|dyn|contract|'
             r'convention|resource|domain|c_import|no_suspend|errdefer|asm|goto|do|it)\b', Keyword),
            (r'\b(true|false|None|Some|Ok|Err|null)\b', Keyword.Constant),
            (r'\b(self)\b', Name.Builtin.Pseudo),
        ],

        'types': [
            (r'\b(i8|i16|i32|i64|i128|u8|u16|u32|u64|u128|f32|f64|bool|str|usize|isize|'
             r'Unit|Never|CStr|Self|Option|Result|List|HashMap|HashSet|BTreeMap|BTreeSet|'
             r'Box|Rc|Arc|Mutex|Atomic|Task|Channel|Sender|Receiver)\b', Name.Builtin),
        ],

        'numbers': [
            (r'0[xX][0-9a-fA-F_]+', Number.Hex),
            (r'0[bB][01_]+', Number.Bin),
            (r'0[oO][0-7_]+', Number.Oct),
            (r'[0-9][0-9_]*\.[0-9_]+([eE][+-]?[0-9_]+)?', Number.Float),
            (r'[0-9][0-9_]*', Number.Integer),
        ],

        'regex': [
            (r'/(?=[^/\s])', String.Regex, 'regex-body'),
        ],
        'regex-body': [
            (r'/[gimsux]*', String.Regex, '#pop'),
            (r'\\.', String.Escape),
            (r'\[', String.Regex, 'regex-class'),
            (r'[^/\\\[]+', String.Regex),
        ],
        'regex-class': [
            (r'\]', String.Regex, '#pop'),
            (r'\\.', String.Escape),
            (r'[^\]\\]+', String.Regex),
        ],

        'operators': [
            (r'=>|->|::|&&|\|\||==|!=|<=|>=|<<|>>|\.\.[=<]?|\|>|\+\+|=~|!~', Operator),
            (r'[+\-*/%&|^~<>=!]=?', Operator),
            (r'\?', Operator),
        ],

        'punctuation': [
            (r'[{}()\[\],;:.]', Punctuation),
        ],

        'identifiers': [
            (r'[a-zA-Z_][a-zA-Z0-9_]*', Name),
        ],
    }
