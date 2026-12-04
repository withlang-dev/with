#!/usr/bin/env python3
"""Comprehensive security and correctness tests for the With Pygments lexer."""
import unittest
import time
import sys
from pygments import lex
from pygments.token import Token
from with_lexer import WithLexer

class TestWithLexerCorrectness(unittest.TestCase):
    def setUp(self):
        self.lexer = WithLexer()

    def assertTokens(self, code, expected_tokens):
        tokens = [(t, v) for t, v in lex(code, self.lexer) if v.strip()]
        self.assertEqual(tokens, expected_tokens)

    def test_keywords(self):
        self.assertTokens("fn main:", [
            (Token.Keyword, 'fn'),
            (Token.Name, 'main'),
            (Token.Punctuation, ':'),
        ])

    def test_types(self):
        self.assertTokens("let x: i32 = 42", [
            (Token.Keyword, 'let'),
            (Token.Name, 'x'),
            (Token.Punctuation, ':'),
            (Token.Name.Builtin, 'i32'),
            (Token.Operator, '='),
            (Token.Literal.Number.Integer, '42'),
        ])

    def test_fstring(self):
        self.assertTokens('f"hello {name}"', [
            (Token.Literal.String.Interpol, 'f"'),
            (Token.Literal.String.Interpol, 'hello '),
            (Token.Literal.String.Interpol, '{'),
            (Token.Name, 'name'),
            (Token.Literal.String.Interpol, '}'),
            (Token.Literal.String.Interpol, '"'),
        ])

    def test_regex(self):
        self.assertTokens('/pattern/g', [
            (Token.Literal.String.Regex, '/'),
            (Token.Literal.String.Regex, 'pattern'),
            (Token.Literal.String.Regex, '/g'),
        ])

    def test_comments(self):
        self.assertTokens('// normal\n//! doc', [
            (Token.Comment.Single, '// normal'),
            (Token.Comment.Special, '//! doc'),
        ])


class TestReDoS(unittest.TestCase):
    """Test that no regex pattern causes catastrophic backtracking."""
    def setUp(self):
        self.lexer = WithLexer()

    def _assert_fast(self, code, max_seconds=0.1, label=""):
        start = time.perf_counter()
        list(lex(code, self.lexer))
        elapsed = time.perf_counter() - start
        self.assertLess(elapsed, max_seconds,
                        f"ReDoS in {label}: lexing took {elapsed:.2f}s")

    def test_long_string(self):
        self._assert_fast('"' + '\\"' * 10000 + '"', label="escaped string")

    def test_long_identifier(self):
        self._assert_fast("let " + "a" * 10000 + " = 1", label="identifier")

    def test_unclosed_regex(self):
        self._assert_fast("/" + "a" * 10000, label="unclosed regex")

    def test_fstring_braces(self):
        self._assert_fast('f"{' + '{' * 1000 + '}"', label="fstring braces")

    def test_long_number(self):
        self._assert_fast("0x" + "a" * 10000, label="hex number")
        self._assert_fast("0b" + "1" * 10000, label="binary number")
        self._assert_fast("3." + "1" * 10000, label="float")

    def test_long_operator_chain(self):
        self._assert_fast("a " + "=== " * 5000 + "b", label="operators")

    def test_many_keywords(self):
        self._assert_fast("fn " * 5000, label="repeated keywords")

    def test_many_comments(self):
        self._assert_fast("// x\n" * 5000, label="comments")

    def test_regex_with_classes(self):
        self._assert_fast("/" + "[a-z]" * 1000 + "/", label="regex classes")


class TestStackAndRecursion(unittest.TestCase):
    """Test that recursive states don't blow the Python stack."""
    def setUp(self):
        self.lexer = WithLexer()

    def test_deeply_nested_fstring_braces(self):
        # 500 nested braces in an f-string interpolation context
        code = 'f"' + '{' * 500 + 'x' + '}' * 500 + '"'
        list(lex(code, self.lexer))  # Should not raise RecursionError

    def test_many_interpolations(self):
        code = 'f"' + '{x}' * 1000 + '"'
        list(lex(code, self.lexer))


class TestMalformedInput(unittest.TestCase):
    """Test that malformed input doesn't crash or hang."""
    def setUp(self):
        self.lexer = WithLexer()

    def test_null_bytes(self):
        code = "let x\x00= 1"
        list(lex(code, self.lexer))

    def test_binary_garbage(self):
        code = bytes(range(256)).decode('latin-1')
        list(lex(code, self.lexer))

    def test_empty_input(self):
        self.assertEqual(list(lex("", self.lexer)), [(Token.Text, "\n")])

    def test_only_whitespace(self):
        list(lex("   \n\t  \n" * 1000, self.lexer))

    def test_unclosed_string(self):
        list(lex('"unclosed' + 'a' * 1000, self.lexer))

    def test_unclosed_fstring(self):
        list(lex('f"unclosed {x', self.lexer))

    def test_very_long_line(self):
        # A single line with 100,000 characters
        code = "let x = " + "a" * 100000
        start = time.perf_counter()
        list(lex(code, self.lexer))
        elapsed = time.perf_counter() - start
        self.assertLess(elapsed, 1.0, f"Long line took {elapsed:.2f}s")


class TestUnicode(unittest.TestCase):
    """Test Unicode handling doesn't crash."""
    def setUp(self):
        self.lexer = WithLexer()

    def test_unicode_in_string(self):
        list(lex('"héllo wörld 你好"', self.lexer))

    def test_unicode_in_identifier(self):
        # With identifiers are ASCII, but lexer shouldn't crash on Unicode
        list(lex("let café = 1", self.lexer))

    def test_zero_width_chars(self):
        list(lex("let\u200b\u200cx = 1", self.lexer))

    def test_emoji_in_string(self):
        list(lex('"hello 🦀 world"', self.lexer))


if __name__ == '__main__':
    unittest.main()
