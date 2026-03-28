"""Tests for CLI interface."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pytest

from rulegen.cli import (
    build_parser,
    run,
    _parse_categories,
    _parse_platforms,
    PLATFORM_NAMES,
)
from rulegen.models import Platform


class TestParsePlatforms:
    def test_claude(self):
        platforms = _parse_platforms("claude")
        assert platforms == [Platform.CLAUDE]

    def test_cursor(self):
        platforms = _parse_platforms("cursor")
        assert platforms == [Platform.CURSOR]

    def test_codex(self):
        platforms = _parse_platforms("codex")
        assert platforms == [Platform.CODEX]

    def test_cline(self):
        platforms = _parse_platforms("cline")
        assert platforms == [Platform.CLINE]

    def test_all(self):
        platforms = _parse_platforms("all")
        assert len(platforms) == 4
        assert Platform.CLAUDE in platforms
        assert Platform.CURSOR in platforms

    def test_multiple(self):
        platforms = _parse_platforms("claude,cursor")
        assert len(platforms) == 2
        assert Platform.CLAUDE in platforms
        assert Platform.CURSOR in platforms

    def test_whitespace_handling(self):
        platforms = _parse_platforms("claude , cursor , codex")
        assert len(platforms) == 3

    def test_unknown_platform(self):
        with pytest.raises(argparse.ArgumentTypeError, match="Unknown platform"):
            _parse_platforms("unknown")

    def test_case_insensitive(self):
        platforms = _parse_platforms("Claude")
        assert platforms == [Platform.CLAUDE]


class TestParseCategories:
    def test_single(self):
        cats = _parse_categories("style")
        assert cats == {"style"}

    def test_multiple(self):
        cats = _parse_categories("style,testing,security")
        assert cats == {"style", "testing", "security"}

    def test_unknown_category(self):
        with pytest.raises(argparse.ArgumentTypeError, match="Unknown category"):
            _parse_categories("unknown")

    def test_whitespace(self):
        cats = _parse_categories("style , testing")
        assert cats == {"style", "testing"}


class TestBuildParser:
    def test_defaults(self):
        parser = build_parser()
        args = parser.parse_args([])
        assert args.path == "."
        assert args.platform == "claude"
        assert args.output is None
        assert args.dry_run is False
        assert args.analyze_only is False
        assert args.verbose is False

    def test_path(self):
        parser = build_parser()
        args = parser.parse_args(["/some/path"])
        assert args.path == "/some/path"

    def test_platform(self):
        parser = build_parser()
        args = parser.parse_args(["--platform", "cursor"])
        assert args.platform == "cursor"

    def test_platform_short(self):
        parser = build_parser()
        args = parser.parse_args(["-p", "codex"])
        assert args.platform == "codex"

    def test_output(self):
        parser = build_parser()
        args = parser.parse_args(["--output", "rules.md"])
        assert args.output == "rules.md"

    def test_dry_run(self):
        parser = build_parser()
        args = parser.parse_args(["--dry-run"])
        assert args.dry_run is True

    def test_dry_run_short(self):
        parser = build_parser()
        args = parser.parse_args(["-n"])
        assert args.dry_run is True

    def test_analyze_only(self):
        parser = build_parser()
        args = parser.parse_args(["--analyze-only"])
        assert args.analyze_only is True

    def test_format_json(self):
        parser = build_parser()
        args = parser.parse_args(["--analyze-only", "--format", "json"])
        assert args.format == "json"

    def test_include(self):
        parser = build_parser()
        args = parser.parse_args(["--include", "style,testing"])
        assert args.include == "style,testing"

    def test_exclude(self):
        parser = build_parser()
        args = parser.parse_args(["--exclude", "security"])
        assert args.exclude == "security"

    def test_verbose(self):
        parser = build_parser()
        args = parser.parse_args(["--verbose"])
        assert args.verbose is True


class TestRun:
    def test_nonexistent_path(self):
        parser = build_parser()
        args = parser.parse_args(["/nonexistent/path/xyz"])
        result = run(args)
        assert result == 1

    def test_analyze_only_text(self, python_project: Path, capsys):
        parser = build_parser()
        args = parser.parse_args([str(python_project), "--analyze-only"])
        result = run(args)
        assert result == 0
        captured = capsys.readouterr()
        assert "Python" in captured.out

    def test_analyze_only_json(self, python_project: Path, capsys):
        parser = build_parser()
        args = parser.parse_args([
            str(python_project), "--analyze-only", "--format", "json"
        ])
        result = run(args)
        assert result == 0
        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert "languages" in data
        assert "frameworks" in data

    def test_dry_run_claude(self, python_project: Path, capsys):
        parser = build_parser()
        args = parser.parse_args([str(python_project), "--dry-run"])
        result = run(args)
        assert result == 0
        captured = capsys.readouterr()
        assert "CLAUDE.md" in captured.out
        assert "Would write to" in captured.out

    def test_dry_run_cursor(self, python_project: Path, capsys):
        parser = build_parser()
        args = parser.parse_args([
            str(python_project), "--dry-run", "--platform", "cursor"
        ])
        result = run(args)
        assert result == 0
        captured = capsys.readouterr()
        assert ".cursorrules" in captured.out

    def test_dry_run_all(self, python_project: Path, capsys):
        parser = build_parser()
        args = parser.parse_args([
            str(python_project), "--dry-run", "--platform", "all"
        ])
        result = run(args)
        assert result == 0
        captured = capsys.readouterr()
        assert "CLAUDE.md" in captured.out
        assert ".cursorrules" in captured.out
        assert "codex.md" in captured.out
        assert ".clinerules" in captured.out

    def test_generate_claude(self, python_project: Path):
        parser = build_parser()
        args = parser.parse_args([str(python_project)])
        result = run(args)
        assert result == 0
        output_file = python_project / "CLAUDE.md"
        assert output_file.is_file()
        content = output_file.read_text(encoding="utf-8")
        assert "# Project Rules" in content

    def test_generate_cursor(self, python_project: Path):
        parser = build_parser()
        args = parser.parse_args([str(python_project), "-p", "cursor"])
        result = run(args)
        assert result == 0
        assert (python_project / ".cursorrules").is_file()

    def test_generate_codex(self, python_project: Path):
        parser = build_parser()
        args = parser.parse_args([str(python_project), "-p", "codex"])
        result = run(args)
        assert result == 0
        assert (python_project / "codex.md").is_file()

    def test_generate_cline(self, python_project: Path):
        parser = build_parser()
        args = parser.parse_args([str(python_project), "-p", "cline"])
        result = run(args)
        assert result == 0
        assert (python_project / ".clinerules").is_file()

    def test_custom_output(self, python_project: Path):
        output = python_project / "custom-rules.md"
        parser = build_parser()
        args = parser.parse_args([str(python_project), "--output", str(output)])
        result = run(args)
        assert result == 0
        assert output.is_file()

    def test_include_filter(self, python_project: Path, capsys):
        parser = build_parser()
        args = parser.parse_args([
            str(python_project), "--dry-run", "--include", "style"
        ])
        result = run(args)
        assert result == 0
        captured = capsys.readouterr()
        assert "Code Style" in captured.out
        # Testing section should not be present
        assert "## Testing" not in captured.out

    def test_exclude_filter(self, python_project: Path, capsys):
        parser = build_parser()
        args = parser.parse_args([
            str(python_project), "--dry-run", "--exclude", "security,documentation"
        ])
        result = run(args)
        assert result == 0
        captured = capsys.readouterr()
        assert "## Security" not in captured.out

    def test_verbose(self, python_project: Path, capsys):
        parser = build_parser()
        args = parser.parse_args([str(python_project), "--verbose", "--dry-run"])
        result = run(args)
        assert result == 0
        captured = capsys.readouterr()
        assert "=== Codebase Analysis ===" in captured.out

    def test_invalid_platform(self, python_project: Path):
        parser = build_parser()
        args = parser.parse_args([str(python_project), "-p", "invalid"])
        result = run(args)
        assert result == 1

    def test_invalid_category(self, python_project: Path):
        parser = build_parser()
        args = parser.parse_args([
            str(python_project), "--include", "invalid_cat"
        ])
        result = run(args)
        assert result == 1

    def test_empty_project(self, empty_project: Path):
        parser = build_parser()
        args = parser.parse_args([str(empty_project)])
        result = run(args)
        assert result == 0
        # Should still generate a file with minimal rules
        assert (empty_project / "CLAUDE.md").is_file()

    def test_typescript_project(self, typescript_project: Path, capsys):
        parser = build_parser()
        args = parser.parse_args([str(typescript_project), "--dry-run"])
        result = run(args)
        assert result == 0
        captured = capsys.readouterr()
        assert "TypeScript" in captured.out

    def test_go_project(self, go_project: Path, capsys):
        parser = build_parser()
        args = parser.parse_args([str(go_project), "--dry-run"])
        result = run(args)
        assert result == 0
        captured = capsys.readouterr()
        assert "Go" in captured.out

    def test_monorepo_project(self, monorepo_project: Path, capsys):
        parser = build_parser()
        args = parser.parse_args([str(monorepo_project), "--dry-run"])
        result = run(args)
        assert result == 0
        captured = capsys.readouterr()
        assert "Monorepo" in captured.out or "monorepo" in captured.out

    def test_json_analysis_structure(self, python_project: Path, capsys):
        parser = build_parser()
        args = parser.parse_args([
            str(python_project), "--analyze-only", "-f", "json"
        ])
        result = run(args)
        assert result == 0
        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert "root_path" in data
        assert "languages" in data
        assert "frameworks" in data
        assert "test_framework" in data
        assert "package_manager" in data
        assert "linters" in data
        assert "formatters" in data
        assert "ci_system" in data
        assert "monorepo" in data
        assert "structure" in data
        assert "conventions" in data

    def test_generated_file_rule_count(self, python_project: Path, capsys):
        parser = build_parser()
        args = parser.parse_args([str(python_project)])
        result = run(args)
        assert result == 0
        captured = capsys.readouterr()
        # Should print rule count
        assert "rules" in captured.out


class TestPlatformNames:
    def test_all_platforms_mapped(self):
        assert len(PLATFORM_NAMES) == 4
        assert "claude" in PLATFORM_NAMES
        assert "cursor" in PLATFORM_NAMES
        assert "codex" in PLATFORM_NAMES
        assert "cline" in PLATFORM_NAMES
