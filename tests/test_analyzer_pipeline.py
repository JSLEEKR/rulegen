"""Tests for analysis pipeline."""

from __future__ import annotations

from pathlib import Path

import pytest

from rulegen.analyzer.pipeline import AnalysisPipeline


class TestAnalysisPipeline:
    def setup_method(self):
        self.pipeline = AnalysisPipeline()

    def test_invalid_path(self):
        with pytest.raises(ValueError, match="Not a directory"):
            self.pipeline.analyze(Path("/nonexistent/path/that/does/not/exist"))

    def test_empty_project(self, empty_project: Path):
        profile = self.pipeline.analyze(empty_project)
        assert profile.root_path == empty_project.resolve()
        assert profile.languages == []
        assert profile.frameworks == []

    def test_python_project(self, python_project: Path):
        profile = self.pipeline.analyze(python_project)
        assert profile.primary_language == "Python"
        fw_names = {f.name for f in profile.frameworks}
        assert "FastAPI" in fw_names
        assert profile.test_framework == "pytest"
        assert "ruff" in profile.linters
        assert "black" in profile.formatters
        assert "src" in profile.structure.source_dirs
        assert "tests" in profile.structure.test_dirs

    def test_typescript_project(self, typescript_project: Path):
        profile = self.pipeline.analyze(typescript_project)
        assert profile.primary_language == "TypeScript"
        fw_names = {f.name for f in profile.frameworks}
        assert "Next.js" in fw_names
        assert "React" in fw_names
        assert profile.test_framework == "jest"
        assert profile.ci_system == "github-actions"
        assert "eslint" in profile.linters
        assert "prettier" in profile.formatters
        assert profile.conventions.strict_mode is True

    def test_go_project(self, go_project: Path):
        profile = self.pipeline.analyze(go_project)
        assert profile.primary_language == "Go"
        fw_names = {f.name for f in profile.frameworks}
        assert "Gin" in fw_names
        assert profile.test_framework == "go test"
        assert profile.package_manager == "go"

    def test_monorepo(self, monorepo_project: Path):
        profile = self.pipeline.analyze(monorepo_project)
        assert profile.monorepo is True

    def test_mixed_project(self, mixed_project: Path):
        profile = self.pipeline.analyze(mixed_project)
        assert len(profile.languages) >= 2
        # Python should be primary (2 files vs 1 JS + 1 Shell)
        assert profile.primary_language == "Python"

    def test_analyzers_count(self):
        assert len(self.pipeline.analyzers) == 6

    def test_profile_root_is_resolved(self, tmp_path: Path):
        profile = self.pipeline.analyze(tmp_path)
        assert profile.root_path.is_absolute()

    def test_has_tests_property(self, python_project: Path):
        profile = self.pipeline.analyze(python_project)
        assert profile.has_tests is True

    def test_no_tests_empty(self, empty_project: Path):
        profile = self.pipeline.analyze(empty_project)
        assert profile.has_tests is False
