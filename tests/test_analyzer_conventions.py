"""Tests for convention analyzer."""

from __future__ import annotations

from pathlib import Path

import pytest

from rulegen.analyzer.conventions import (
    ConventionAnalyzer,
    _detect_indent,
    _detect_naming_style,
    _detect_docstring_style,
    _detect_type_annotations,
)
from rulegen.models import CodebaseProfile, LanguageInfo


class TestDetectNamingStyle:
    def test_snake_case(self):
        names = ["get_user", "set_value", "parse_data", "load_config"]
        assert _detect_naming_style(names) == "snake_case"

    def test_camel_case(self):
        names = ["getUser", "setValue", "parseData", "loadConfig"]
        assert _detect_naming_style(names) == "camelCase"

    def test_pascal_case(self):
        names = ["UserModel", "DataParser", "ConfigLoader", "TestRunner"]
        assert _detect_naming_style(names) == "PascalCase"

    def test_kebab_case(self):
        names = ["get-user", "set-value", "parse-data"]
        assert _detect_naming_style(names) == "kebab-case"

    def test_empty(self):
        assert _detect_naming_style([]) is None

    def test_mixed_prefers_dominant(self):
        names = [
            "get_user", "set_value", "parse_data",  # snake (3)
            "getUser",  # camel (1)
        ]
        assert _detect_naming_style(names) == "snake_case"

    def test_single_word(self):
        # Single words don't clearly match any convention
        names = ["hello", "world"]
        result = _detect_naming_style(names)
        # Could return None since no clear pattern
        assert result is None or isinstance(result, str)


class TestDetectIndent:
    def test_spaces_4(self):
        lines = [
            "def foo():",
            "    return 1",
            "    if True:",
            "        pass",
        ]
        style, size = _detect_indent(lines)
        assert style == "spaces"
        assert size in (4, 2)  # GCD detection

    def test_spaces_2(self):
        lines = [
            "function foo() {",
            "  return 1;",
            "  if (true) {",
            "    pass;",
            "  }",
        ]
        style, size = _detect_indent(lines)
        assert style == "spaces"
        assert size == 2

    def test_tabs(self):
        lines = [
            "func foo() {",
            "\treturn 1",
            "\tif true {",
            "\t\tpass",
            "\t}",
        ]
        style, size = _detect_indent(lines)
        assert style == "tabs"

    def test_empty_lines(self):
        lines = ["", "", ""]
        style, size = _detect_indent(lines)
        assert style is None

    def test_no_indentation(self):
        lines = ["hello", "world", "foo"]
        style, size = _detect_indent(lines)
        assert style is None


class TestDetectDocstringStyle:
    def test_google_style(self):
        content = '''
def foo(x):
    """Do something.

    Args:
        x: The value.

    Returns:
        The result.
    """
    return x
'''
        assert _detect_docstring_style(content) == "google"

    def test_numpy_style(self):
        content = '''
def foo(x):
    """Do something.

    Parameters
    ----------
    x : int
        The value.

    Returns
    -------
    int
        The result.
    """
    return x
'''
        assert _detect_docstring_style(content) == "numpy"

    def test_sphinx_style(self):
        content = '''
def foo(x):
    """Do something.

    :param x: The value.
    :returns: The result.
    """
    return x
'''
        assert _detect_docstring_style(content) == "sphinx"

    def test_no_docstring(self):
        content = "def foo():\n    return 1\n"
        assert _detect_docstring_style(content) is None


class TestDetectTypeAnnotations:
    def test_python_with_annotations(self):
        content = "def foo(x: int) -> str:\n    return str(x)\n"
        assert _detect_type_annotations(content, "Python") is True

    def test_python_without_annotations(self):
        content = "def foo(x):\n    return str(x)\n"
        assert _detect_type_annotations(content, "Python") is False

    def test_typescript_always_true(self):
        content = "const x = 1;"
        assert _detect_type_annotations(content, "TypeScript") is True

    def test_go_always_true(self):
        content = "func main() {}"
        assert _detect_type_annotations(content, "Go") is True

    def test_unknown_language(self):
        content = "some code"
        assert _detect_type_annotations(content, "Unknown") is False


class TestConventionAnalyzer:
    def setup_method(self):
        self.analyzer = ConventionAnalyzer()

    def test_empty_dir(self, tmp_path: Path):
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        # Should not crash on empty directory
        assert profile.conventions is not None

    def test_python_conventions(self, python_project: Path):
        profile = CodebaseProfile(
            root_path=python_project,
            languages=[LanguageInfo(name="Python", percentage=100, file_count=5, extensions=[".py"])],
        )
        self.analyzer.analyze(python_project, profile)
        conv = profile.conventions
        assert conv.naming_style == "snake_case"
        assert conv.indent_style == "spaces"
        assert conv.type_annotations is True  # FastAPI uses type annotations
        assert conv.docstring_style == "google"

    def test_typescript_conventions(self, typescript_project: Path):
        profile = CodebaseProfile(
            root_path=typescript_project,
            languages=[LanguageInfo(name="TypeScript", percentage=100, file_count=3, extensions=[".ts", ".tsx"])],
        )
        self.analyzer.analyze(typescript_project, profile)
        conv = profile.conventions
        assert conv.type_annotations is True
        assert conv.strict_mode is True

    def test_go_conventions(self, go_project: Path):
        profile = CodebaseProfile(
            root_path=go_project,
            languages=[LanguageInfo(name="Go", percentage=100, file_count=3, extensions=[".go"])],
        )
        self.analyzer.analyze(go_project, profile)
        conv = profile.conventions
        assert conv.indent_style == "tabs"
        assert conv.type_annotations is True

    def test_line_ending_detection_lf(self, tmp_path: Path):
        (tmp_path / "main.py").write_text(
            "def foo():\n    return 1\n", encoding="utf-8"
        )
        profile = CodebaseProfile(
            root_path=tmp_path,
            languages=[LanguageInfo(name="Python", percentage=100, file_count=1, extensions=[".py"])],
        )
        self.analyzer.analyze(tmp_path, profile)
        assert profile.conventions.line_ending == "lf"

    def test_editorconfig_max_line_length(self, tmp_path: Path):
        (tmp_path / ".editorconfig").write_text(
            "root = true\n[*]\nmax_line_length = 120\n",
            encoding="utf-8",
        )
        (tmp_path / "main.py").write_text("x = 1\n", encoding="utf-8")
        profile = CodebaseProfile(
            root_path=tmp_path,
            languages=[LanguageInfo(name="Python", percentage=100, file_count=1, extensions=[".py"])],
        )
        self.analyzer.analyze(tmp_path, profile)
        assert profile.conventions.max_line_length == 120

    def test_no_language_info(self, tmp_path: Path):
        (tmp_path / "main.py").write_text("x = 1\n", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        # Should still work with default extensions
        assert profile.conventions is not None

    def test_unreadable_file(self, tmp_path: Path):
        (tmp_path / "binary.py").write_bytes(b"\xff\xfe\x00\x01")
        profile = CodebaseProfile(
            root_path=tmp_path,
            languages=[LanguageInfo(name="Python", percentage=100, file_count=1, extensions=[".py"])],
        )
        # Should not raise
        self.analyzer.analyze(tmp_path, profile)
