"""Integration tests - end-to-end scenarios."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from rulegen.analyzer.pipeline import AnalysisPipeline
from rulegen.generator.claude import ClaudeGenerator
from rulegen.generator.codex import CodexGenerator
from rulegen.generator.cline import ClineGenerator
from rulegen.generator.cursor import CursorGenerator
from rulegen.models import Platform
from rulegen.rules.registry import generate_rules


class TestEndToEnd:
    """Full pipeline: analyze -> generate rules -> format output."""

    def _run_pipeline(self, root: Path, platform: Platform) -> str:
        pipeline = AnalysisPipeline()
        profile = pipeline.analyze(root)
        ruleset = generate_rules(profile, platform)

        generators = {
            Platform.CLAUDE: ClaudeGenerator,
            Platform.CURSOR: CursorGenerator,
            Platform.CODEX: CodexGenerator,
            Platform.CLINE: ClineGenerator,
        }

        gen = generators[platform]()
        return gen.generate(ruleset)

    def test_python_claude(self, python_project: Path):
        content = self._run_pipeline(python_project, Platform.CLAUDE)
        assert "# Project Rules" in content
        assert "Python" in content
        assert "FastAPI" in content
        assert "pytest" in content
        assert "snake_case" in content
        assert "[MUST]" in content

    def test_python_cursor(self, python_project: Path):
        content = self._run_pipeline(python_project, Platform.CURSOR)
        assert "Cursor" in content
        assert "Python" in content
        assert "Always" in content

    def test_python_codex(self, python_project: Path):
        content = self._run_pipeline(python_project, Platform.CODEX)
        assert "Codex" in content
        assert "### Required" in content

    def test_python_cline(self, python_project: Path):
        content = self._run_pipeline(python_project, Platform.CLINE)
        assert "Cline" in content
        assert "[MUST]" in content
        assert "1. " in content

    def test_typescript_claude(self, typescript_project: Path):
        content = self._run_pipeline(typescript_project, Platform.CLAUDE)
        assert "TypeScript" in content
        assert "Next.js" in content
        assert "React" in content
        assert "strict" in content.lower()
        assert "eslint" in content.lower()
        assert "prettier" in content.lower()

    def test_go_claude(self, go_project: Path):
        content = self._run_pipeline(go_project, Platform.CLAUDE)
        assert "Go" in content
        assert "Gin" in content
        assert "go test" in content

    def test_monorepo_claude(self, monorepo_project: Path):
        content = self._run_pipeline(monorepo_project, Platform.CLAUDE)
        assert "Monorepo" in content or "monorepo" in content

    def test_empty_project_claude(self, empty_project: Path):
        content = self._run_pipeline(empty_project, Platform.CLAUDE)
        assert "# Project Rules" in content
        # Should still have security rules at minimum
        assert "secret" in content.lower()

    def test_all_platforms_produce_output(self, python_project: Path):
        for platform in Platform:
            content = self._run_pipeline(python_project, platform)
            assert len(content) > 100
            assert content.endswith("\n")

    def test_consistent_rule_counts(self, python_project: Path):
        pipeline = AnalysisPipeline()
        profile = pipeline.analyze(python_project)

        counts = {}
        for platform in Platform:
            ruleset = generate_rules(profile, platform)
            counts[platform] = len(ruleset.rules)

        # All platforms should get the same number of rules
        values = list(counts.values())
        assert all(v == values[0] for v in values)


class TestFilterIntegration:
    def test_include_filter(self, python_project: Path):
        pipeline = AnalysisPipeline()
        profile = pipeline.analyze(python_project)
        ruleset = generate_rules(profile, Platform.CLAUDE)
        filtered = ruleset.filter_categories(include={"style"})

        gen = ClaudeGenerator()
        content = gen.generate(filtered)
        assert "## Code Style" in content
        assert "## Testing" not in content
        assert "## Security" not in content

    def test_exclude_filter(self, python_project: Path):
        pipeline = AnalysisPipeline()
        profile = pipeline.analyze(python_project)
        ruleset = generate_rules(profile, Platform.CLAUDE)
        full_count = len(ruleset.rules)

        filtered = ruleset.filter_categories(exclude={"security", "documentation"})
        assert len(filtered.rules) < full_count

    def test_multiple_include(self, python_project: Path):
        pipeline = AnalysisPipeline()
        profile = pipeline.analyze(python_project)
        ruleset = generate_rules(profile, Platform.CLAUDE)
        filtered = ruleset.filter_categories(include={"style", "testing"})

        gen = ClaudeGenerator()
        content = gen.generate(filtered)
        assert "## Code Style" in content
        assert "## Testing" in content
        assert "## Security" not in content


class TestSelfAnalysis:
    """Test rulegen analyzing its own codebase."""

    def test_analyze_own_codebase(self):
        # Analyze the rulegen source directory itself
        rulegen_root = Path(__file__).parent.parent
        if not (rulegen_root / "rulegen").is_dir():
            pytest.skip("Cannot find rulegen source directory")

        pipeline = AnalysisPipeline()
        profile = pipeline.analyze(rulegen_root)
        assert profile.primary_language == "Python"
        assert profile.has_tests is True

    def test_generate_own_rules(self):
        rulegen_root = Path(__file__).parent.parent
        if not (rulegen_root / "rulegen").is_dir():
            pytest.skip("Cannot find rulegen source directory")

        pipeline = AnalysisPipeline()
        profile = pipeline.analyze(rulegen_root)
        ruleset = generate_rules(profile, Platform.CLAUDE)
        assert len(ruleset.rules) > 5

        gen = ClaudeGenerator()
        content = gen.generate(ruleset)
        assert "Python" in content
        assert len(content) > 200
