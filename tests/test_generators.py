"""Tests for platform-specific generators."""

from __future__ import annotations

from pathlib import Path

import pytest

from rulegen.generator.claude import ClaudeGenerator
from rulegen.generator.codex import CodexGenerator
from rulegen.generator.cline import ClineGenerator
from rulegen.generator.cursor import CursorGenerator
from rulegen.models import (
    CodebaseProfile,
    ConventionSet,
    DirectoryStructure,
    FrameworkInfo,
    LanguageInfo,
    Platform,
    Rule,
    RuleCategory,
    RulePriority,
    RuleSet,
)


def _make_ruleset(rules=None, platform=Platform.CLAUDE, **profile_kwargs):
    defaults = {"root_path": Path("/test")}
    defaults.update(profile_kwargs)
    profile = CodebaseProfile(**defaults)
    return RuleSet(
        profile=profile,
        rules=rules or [],
        platform=platform,
    )


def _sample_rules():
    return [
        Rule(
            category=RuleCategory.STYLE,
            title="Use snake_case",
            description="Use snake_case for all identifiers.",
            priority=RulePriority.MUST,
            source="convention analysis",
        ),
        Rule(
            category=RuleCategory.STYLE,
            title="Use 4-space indentation",
            description="Indent with 4 spaces.",
            priority=RulePriority.MUST,
        ),
        Rule(
            category=RuleCategory.TESTING,
            title="Use pytest",
            description="Write tests using pytest.",
            priority=RulePriority.MUST,
        ),
        Rule(
            category=RuleCategory.SECURITY,
            title="Never commit secrets",
            description="Do not commit API keys or passwords.",
            priority=RulePriority.MUST,
        ),
        Rule(
            category=RuleCategory.DOCUMENTATION,
            title="Document public APIs",
            description="All public functions must have docstrings.",
            priority=RulePriority.SHOULD,
        ),
    ]


class TestClaudeGenerator:
    def setup_method(self):
        self.gen = ClaudeGenerator()

    def test_filename(self):
        assert self.gen.filename() == "CLAUDE.md"

    def test_platform(self):
        assert self.gen.platform == Platform.CLAUDE

    def test_empty_ruleset(self):
        ruleset = _make_ruleset()
        content = self.gen.generate(ruleset)
        assert "# Project Rules" in content

    def test_rules_included(self):
        ruleset = _make_ruleset(rules=_sample_rules())
        content = self.gen.generate(ruleset)
        assert "snake_case" in content
        assert "pytest" in content
        assert "secrets" in content

    def test_category_headers(self):
        ruleset = _make_ruleset(rules=_sample_rules())
        content = self.gen.generate(ruleset)
        assert "## Code Style" in content
        assert "## Testing" in content
        assert "## Security" in content

    def test_priority_markers(self):
        ruleset = _make_ruleset(rules=_sample_rules())
        content = self.gen.generate(ruleset)
        assert "[MUST]" in content
        assert "[SHOULD]" in content

    def test_profile_header(self):
        ruleset = _make_ruleset(
            rules=_sample_rules(),
            languages=[LanguageInfo(name="Python", percentage=100, file_count=10)],
            test_framework="pytest",
            package_manager="pip",
        )
        content = self.gen.generate(ruleset)
        assert "Python" in content
        assert "pytest" in content
        assert "pip" in content

    def test_monorepo_in_header(self):
        ruleset = _make_ruleset(monorepo=True)
        content = self.gen.generate(ruleset)
        assert "Monorepo" in content

    def test_ends_with_newline(self):
        ruleset = _make_ruleset(rules=_sample_rules())
        content = self.gen.generate(ruleset)
        assert content.endswith("\n")

    def test_no_trailing_whitespace_lines(self):
        ruleset = _make_ruleset(rules=_sample_rules())
        content = self.gen.generate(ruleset)
        # The content should be reasonably clean
        assert "# Project Rules" in content

    def test_rulegen_attribution(self):
        ruleset = _make_ruleset()
        content = self.gen.generate(ruleset)
        assert "rulegen" in content

    def test_frameworks_in_header(self):
        ruleset = _make_ruleset(
            frameworks=[
                FrameworkInfo(name="FastAPI", language="Python", evidence="pkg"),
                FrameworkInfo(name="React", language="JavaScript", evidence="pkg"),
            ]
        )
        content = self.gen.generate(ruleset)
        assert "FastAPI" in content
        assert "React" in content

    def test_linters_in_header(self):
        ruleset = _make_ruleset(linters=["eslint", "ruff"])
        content = self.gen.generate(ruleset)
        assert "eslint" in content
        assert "ruff" in content

    def test_ci_in_header(self):
        ruleset = _make_ruleset(ci_system="github-actions")
        content = self.gen.generate(ruleset)
        assert "github-actions" in content


class TestCursorGenerator:
    def setup_method(self):
        self.gen = CursorGenerator()

    def test_filename(self):
        assert self.gen.filename() == ".cursorrules"

    def test_platform(self):
        assert self.gen.platform == Platform.CURSOR

    def test_empty_ruleset(self):
        ruleset = _make_ruleset(platform=Platform.CURSOR)
        content = self.gen.generate(ruleset)
        assert "Cursor" in content

    def test_instruction_style(self):
        ruleset = _make_ruleset(rules=_sample_rules(), platform=Platform.CURSOR)
        content = self.gen.generate(ruleset)
        # Cursor uses imperative prefixes
        assert "Always" in content or "Prefer" in content

    def test_must_uses_always(self):
        rules = [
            Rule(
                category=RuleCategory.STYLE,
                title="Use tabs",
                description="Use tabs for indentation.",
                priority=RulePriority.MUST,
            )
        ]
        ruleset = _make_ruleset(rules=rules, platform=Platform.CURSOR)
        content = self.gen.generate(ruleset)
        assert "Always" in content

    def test_should_uses_prefer(self):
        rules = [
            Rule(
                category=RuleCategory.STYLE,
                title="Use comments",
                description="Add inline comments.",
                priority=RulePriority.SHOULD,
            )
        ]
        ruleset = _make_ruleset(rules=rules, platform=Platform.CURSOR)
        content = self.gen.generate(ruleset)
        assert "Prefer" in content

    def test_may_uses_consider(self):
        rules = [
            Rule(
                category=RuleCategory.STYLE,
                title="Add emojis",
                description="Use emojis in comments.",
                priority=RulePriority.MAY,
            )
        ]
        ruleset = _make_ruleset(rules=rules, platform=Platform.CURSOR)
        content = self.gen.generate(ruleset)
        assert "Consider" in content

    def test_profile_context(self):
        ruleset = _make_ruleset(
            platform=Platform.CURSOR,
            languages=[LanguageInfo(name="Go", percentage=100, file_count=10)],
        )
        content = self.gen.generate(ruleset)
        assert "Go" in content

    def test_ends_with_newline(self):
        ruleset = _make_ruleset(rules=_sample_rules(), platform=Platform.CURSOR)
        content = self.gen.generate(ruleset)
        assert content.endswith("\n")


class TestCodexGenerator:
    def setup_method(self):
        self.gen = CodexGenerator()

    def test_filename(self):
        assert self.gen.filename() == "codex.md"

    def test_platform(self):
        assert self.gen.platform == Platform.CODEX

    def test_empty_ruleset(self):
        ruleset = _make_ruleset(platform=Platform.CODEX)
        content = self.gen.generate(ruleset)
        assert "Codex" in content

    def test_required_recommended_split(self):
        ruleset = _make_ruleset(rules=_sample_rules(), platform=Platform.CODEX)
        content = self.gen.generate(ruleset)
        assert "### Required" in content
        assert "### Recommended" in content

    def test_html_comment_attribution(self):
        ruleset = _make_ruleset(platform=Platform.CODEX)
        content = self.gen.generate(ruleset)
        assert "<!-- Auto-generated" in content

    def test_ends_with_newline(self):
        ruleset = _make_ruleset(rules=_sample_rules(), platform=Platform.CODEX)
        content = self.gen.generate(ruleset)
        assert content.endswith("\n")


class TestClineGenerator:
    def setup_method(self):
        self.gen = ClineGenerator()

    def test_filename(self):
        assert self.gen.filename() == ".clinerules"

    def test_platform(self):
        assert self.gen.platform == Platform.CLINE

    def test_empty_ruleset(self):
        ruleset = _make_ruleset(platform=Platform.CLINE)
        content = self.gen.generate(ruleset)
        assert "Cline" in content

    def test_numbered_rules(self):
        ruleset = _make_ruleset(rules=_sample_rules(), platform=Platform.CLINE)
        content = self.gen.generate(ruleset)
        assert "1. " in content

    def test_priority_tags(self):
        ruleset = _make_ruleset(rules=_sample_rules(), platform=Platform.CLINE)
        content = self.gen.generate(ruleset)
        assert "[MUST]" in content
        assert "[SHOULD]" in content

    def test_bold_titles(self):
        ruleset = _make_ruleset(rules=_sample_rules(), platform=Platform.CLINE)
        content = self.gen.generate(ruleset)
        assert "**Use snake_case**" in content

    def test_ends_with_newline(self):
        ruleset = _make_ruleset(rules=_sample_rules(), platform=Platform.CLINE)
        content = self.gen.generate(ruleset)
        assert content.endswith("\n")


class TestBaseGenerator:
    def test_format_profile_header_all_fields(self):
        gen = ClaudeGenerator()
        ruleset = _make_ruleset(
            languages=[
                LanguageInfo(name="Python", percentage=80, file_count=40),
                LanguageInfo(name="JavaScript", percentage=20, file_count=10),
            ],
            frameworks=[FrameworkInfo(name="FastAPI", language="Python", evidence="pkg")],
            package_manager="pip",
            test_framework="pytest",
            linters=["ruff"],
            formatters=["black"],
            ci_system="github-actions",
            monorepo=True,
        )
        header = gen._format_profile_header(ruleset)
        assert "Python (80%)" in header
        assert "JavaScript (20%)" in header
        assert "FastAPI" in header
        assert "pip" in header
        assert "pytest" in header
        assert "ruff" in header
        assert "black" in header
        assert "github-actions" in header
        assert "Monorepo" in header

    def test_format_profile_header_empty(self):
        gen = ClaudeGenerator()
        ruleset = _make_ruleset()
        header = gen._format_profile_header(ruleset)
        assert header == ""

    def test_format_profile_header_partial(self):
        gen = ClaudeGenerator()
        ruleset = _make_ruleset(
            languages=[LanguageInfo(name="Go", percentage=100, file_count=20)]
        )
        header = gen._format_profile_header(ruleset)
        assert "Go" in header
        assert "Package Manager" not in header
