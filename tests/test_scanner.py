"""Tests for file system scanner."""

from __future__ import annotations

from pathlib import Path

import pytest

from rulegen.scanner import (
    count_files_by_extension,
    find_config_files,
    parse_gitignore,
    scan_directory,
    should_ignore,
    _matches_pattern,
)


class TestParseGitignore:
    def test_empty_file(self, tmp_path: Path):
        gitignore = tmp_path / ".gitignore"
        gitignore.write_text("", encoding="utf-8")
        assert parse_gitignore(gitignore) == []

    def test_basic_patterns(self, tmp_path: Path):
        gitignore = tmp_path / ".gitignore"
        gitignore.write_text("node_modules\n*.pyc\n.env\n", encoding="utf-8")
        patterns = parse_gitignore(gitignore)
        assert "node_modules" in patterns
        assert "*.pyc" in patterns
        assert ".env" in patterns

    def test_comments_ignored(self, tmp_path: Path):
        gitignore = tmp_path / ".gitignore"
        gitignore.write_text("# comment\nnode_modules\n# another\n", encoding="utf-8")
        patterns = parse_gitignore(gitignore)
        assert len(patterns) == 1
        assert patterns[0] == "node_modules"

    def test_blank_lines_ignored(self, tmp_path: Path):
        gitignore = tmp_path / ".gitignore"
        gitignore.write_text("foo\n\nbar\n\n\nbaz\n", encoding="utf-8")
        patterns = parse_gitignore(gitignore)
        assert len(patterns) == 3

    def test_nonexistent_file(self, tmp_path: Path):
        gitignore = tmp_path / ".gitignore"
        assert parse_gitignore(gitignore) == []

    def test_whitespace_stripped(self, tmp_path: Path):
        gitignore = tmp_path / ".gitignore"
        gitignore.write_text("  node_modules  \n  *.pyc  \n", encoding="utf-8")
        patterns = parse_gitignore(gitignore)
        assert "node_modules" in patterns
        assert "*.pyc" in patterns


class TestMatchesPattern:
    def test_exact_match(self):
        assert _matches_pattern("node_modules", "node_modules")

    def test_wildcard(self):
        assert _matches_pattern("test.pyc", "*.pyc")

    def test_nested_path(self):
        assert _matches_pattern("src/test.pyc", "*.pyc")

    def test_directory_match(self):
        assert _matches_pattern("node_modules/foo.js", "node_modules")

    def test_no_match(self):
        assert not _matches_pattern("src/main.py", "*.js")

    def test_glob_pattern(self):
        assert _matches_pattern(".github/workflows/ci.yml", ".github/**/*.yml")

    def test_component_match(self):
        assert _matches_pattern("deep/nested/__pycache__/file.py", "__pycache__")


class TestShouldIgnore:
    def test_ignored_pattern(self):
        assert should_ignore("node_modules", ["node_modules"])

    def test_not_ignored(self):
        assert not should_ignore("src/main.py", ["node_modules", "*.pyc"])

    def test_wildcard_ignore(self):
        assert should_ignore("test.pyc", ["*.pyc"])

    def test_empty_patterns(self):
        assert not should_ignore("anything", [])

    def test_negation_pattern_skipped(self):
        # Negation patterns are not supported in simple matching
        assert not should_ignore("important.log", ["!important.log"])


class TestScanDirectory:
    def test_empty_dir(self, tmp_path: Path):
        files = list(scan_directory(tmp_path))
        assert files == []

    def test_basic_files(self, tmp_path: Path):
        (tmp_path / "main.py").write_text("", encoding="utf-8")
        (tmp_path / "utils.py").write_text("", encoding="utf-8")
        files = list(scan_directory(tmp_path))
        names = {f.name for f in files}
        assert "main.py" in names
        assert "utils.py" in names

    def test_ignores_node_modules(self, tmp_path: Path):
        nm = tmp_path / "node_modules"
        nm.mkdir()
        (nm / "pkg.js").write_text("", encoding="utf-8")
        (tmp_path / "index.js").write_text("", encoding="utf-8")
        files = list(scan_directory(tmp_path))
        names = {f.name for f in files}
        assert "index.js" in names
        assert "pkg.js" not in names

    def test_ignores_pycache(self, tmp_path: Path):
        pc = tmp_path / "__pycache__"
        pc.mkdir()
        (pc / "main.cpython-311.pyc").write_text("", encoding="utf-8")
        (tmp_path / "main.py").write_text("", encoding="utf-8")
        files = list(scan_directory(tmp_path))
        names = {f.name for f in files}
        assert "main.py" in names
        assert "main.cpython-311.pyc" not in names

    def test_respects_gitignore(self, tmp_path: Path):
        (tmp_path / ".gitignore").write_text("secret.txt\n", encoding="utf-8")
        (tmp_path / "main.py").write_text("", encoding="utf-8")
        (tmp_path / "secret.txt").write_text("", encoding="utf-8")
        files = list(scan_directory(tmp_path))
        names = {f.name for f in files}
        assert "main.py" in names
        assert "secret.txt" not in names

    def test_max_depth(self, tmp_path: Path):
        deep = tmp_path / "a" / "b" / "c" / "d"
        deep.mkdir(parents=True)
        (deep / "deep.py").write_text("", encoding="utf-8")
        (tmp_path / "shallow.py").write_text("", encoding="utf-8")
        files = list(scan_directory(tmp_path, max_depth=2))
        names = {f.name for f in files}
        assert "shallow.py" in names
        # deep.py is at depth 4 so should be excluded
        assert "deep.py" not in names

    def test_nested_directories(self, tmp_path: Path):
        src = tmp_path / "src"
        src.mkdir()
        (src / "main.py").write_text("", encoding="utf-8")
        (src / "utils.py").write_text("", encoding="utf-8")
        files = list(scan_directory(tmp_path))
        names = {f.name for f in files}
        assert "main.py" in names
        assert "utils.py" in names

    def test_ignores_venv(self, tmp_path: Path):
        venv = tmp_path / ".venv"
        venv.mkdir()
        (venv / "activate.py").write_text("", encoding="utf-8")
        (tmp_path / "main.py").write_text("", encoding="utf-8")
        files = list(scan_directory(tmp_path))
        names = {f.name for f in files}
        assert "activate.py" not in names

    def test_extra_ignore(self, tmp_path: Path):
        (tmp_path / "main.py").write_text("", encoding="utf-8")
        (tmp_path / "temp.txt").write_text("", encoding="utf-8")
        files = list(scan_directory(tmp_path, extra_ignore=["*.txt"]))
        names = {f.name for f in files}
        assert "main.py" in names
        assert "temp.txt" not in names


class TestCountFilesByExtension:
    def test_empty_dir(self, tmp_path: Path):
        counts = count_files_by_extension(tmp_path)
        assert counts == {}

    def test_single_extension(self, tmp_path: Path):
        (tmp_path / "a.py").write_text("", encoding="utf-8")
        (tmp_path / "b.py").write_text("", encoding="utf-8")
        counts = count_files_by_extension(tmp_path)
        assert counts[".py"] == 2

    def test_multiple_extensions(self, tmp_path: Path):
        (tmp_path / "a.py").write_text("", encoding="utf-8")
        (tmp_path / "b.js").write_text("", encoding="utf-8")
        (tmp_path / "c.ts").write_text("", encoding="utf-8")
        counts = count_files_by_extension(tmp_path)
        assert counts[".py"] == 1
        assert counts[".js"] == 1
        assert counts[".ts"] == 1


class TestFindConfigFiles:
    def test_empty_dir(self, tmp_path: Path):
        configs = find_config_files(tmp_path)
        assert configs == []

    def test_finds_json(self, tmp_path: Path):
        (tmp_path / "package.json").write_text("{}", encoding="utf-8")
        configs = find_config_files(tmp_path)
        names = {c.name for c in configs}
        assert "package.json" in names

    def test_finds_yaml(self, tmp_path: Path):
        (tmp_path / "config.yaml").write_text("", encoding="utf-8")
        configs = find_config_files(tmp_path)
        names = {c.name for c in configs}
        assert "config.yaml" in names

    def test_finds_toml(self, tmp_path: Path):
        (tmp_path / "pyproject.toml").write_text("", encoding="utf-8")
        configs = find_config_files(tmp_path)
        names = {c.name for c in configs}
        assert "pyproject.toml" in names

    def test_finds_makefile(self, tmp_path: Path):
        (tmp_path / "Makefile").write_text("", encoding="utf-8")
        configs = find_config_files(tmp_path)
        names = {c.name for c in configs}
        assert "Makefile" in names

    def test_finds_dockerfile(self, tmp_path: Path):
        (tmp_path / "Dockerfile").write_text("", encoding="utf-8")
        configs = find_config_files(tmp_path)
        names = {c.name for c in configs}
        assert "Dockerfile" in names
