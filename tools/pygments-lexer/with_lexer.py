"""
Pygments lexer for the With programming language.
"""
from pygments.lexer import RegexLexer, bygroups, include
from pygments.token import (
    Text, Comment, Keyword, Name, String, Number,
    Operator, Punctuation, Literal, Error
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
            include('keywords'),
            include('types'),
            include('literals'),
            include('strings'),
            include('regex'),
            include('numbers'),
            include('operators'),
            include('punctuation'),
            include('identifiers'),
        ],

        'comments': [
            (r'//!.*$', Comment.Special),
            (r'//.*$', Comment.Single),
        ],

        'whitespace': [
            (r'\s+', Text),
        ],

        'keywords': [
            (r'\b(fn|let|var|type|use|if|else|match|for|while|return|break|'
             r'continue|and|or|not|in|as|mut|pub|impl|trait|extend|defer|'
             r'with|comptime|const|async|await|extern|unsafe|gen|yield|'
             r'spawn|error|select|scope|move|where|enum|loop)\b', Keyword),
            (r'\b(true|false|None|Some|Ok|Err)\b', Keyword.Constant),
        ],

        'types': [
            (r'\b(i8|i16|i32|i64|u8|u16|u32|u64|f32|f64|bool|str|usize|isize|'
             r'List|HashMap|HashSet|Option|Result|Box|Arc)\b', Name.Builtin),
        ],

        'literals': [
            (r'\b(self)\b', Name.Builtin.Pseudo),
        ],

        'strings': [
            include('fstring'),
            (r'"', String, 'string'),
        ],

        'fstring': [
            (r'f"', String.Interpol, 'fstring-body'),
        ],

        'fstring-body': [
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

        'regex': [
            (r'/(?=[^/\s])', Literal.String.Regex, 'regex-body'),
        ],

        'regex-body': [
            (r'/[gimsux]*', Literal.String.Regex, '#pop'),
            (r'\\.', Literal.String.Escape),
            (r'\[', Literal.String.Regex, 'regex-class'),
            (r'[^/\\[]+', Literal.String.Regex),
        ],

        'regex-class': [
            (r'\]', Literal.String.Regex, '#pop'),
            (r'\\.', Literal.String.Escape),
            (r'[^\]\\]+', Literal.String.Regex),
        ],

        'numbers': [
            (r'0[xX][0-9a-fA-F_]+', Number.Hex),
            (r'0[bB][01_]+', Number.Bin),
            (r'0[oO][0-7_]+', Number.Oct),
            (r'[0-9][0-9_]*\.[0-9_]+([eE][+-]?[0-9_]+)?', Number.Float),
            (r'[0-9][0-9_]*', Number.Integer),
        ],

        'operators': [
            (r'=>|->|::|&&|\|\||==|!=|<=|>=|<<|>>|\.\.=?', Operator),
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
