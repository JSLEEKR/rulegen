"""Tests for structure analyzer."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from rulegen.analyzer.structure import StructureAnalyzer
from rulegen.models import CodebaseProfile


class TestStructureAnalyzer:
    def setup_method(self):
        self.analyzer = StructureAnalyzer()

    def test_empty_dir(self, empty_project: Path):
        profile = CodebaseProfile(root_path=empty_project)
        self.analyzer.analyze(empty_project, profile)
        assert profile.structure.source_dirs == []
        assert profile.structure.test_dirs == []
        assert profile.monorepo is False

    def test_source_dirs(self, tmp_path: Path):
        (tmp_path / "src").mkdir()
        (tmp_path / "lib").mkdir()
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert "src" in profile.structure.source_dirs
        assert "lib" in profile.structure.source_dirs

    def test_test_dirs(self, tmp_path: Path):
        (tmp_path / "tests").mkdir()
        (tmp_path / "spec").mkdir()
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert "tests" in profile.structure.test_dirs
        assert "spec" in profile.structure.test_dirs

    def test_doc_dirs(self, tmp_path: Path):
        (tmp_path / "docs").mkdir()
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert "docs" in profile.structure.doc_dirs

    def test_config_dirs(self, tmp_path: Path):
        (tmp_path / "config").mkdir()
        (tmp_path / ".github").mkdir()
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert "config" in profile.structure.config_dirs
        assert ".github" in profile.structure.config_dirs

    def test_monorepo_packages(self, tmp_path: Path):
        (tmp_path / "packages").mkdir()
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.monorepo is True

    def test_monorepo_apps(self, tmp_path: Path):
        (tmp_path / "apps").mkdir()
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.monorepo is True

    def test_monorepo_from_package_json(self, tmp_path: Path):
        pkg = {"name": "root", "workspaces": ["packages/*"]}
        (tmp_path / "package.json").write_text(
            json.dumps(pkg), encoding="utf-8"
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.monorepo is True

    def test_monorepo_from_pnpm_workspace(self, tmp_path: Path):
        (tmp_path / "pnpm-workspace.yaml").write_text(
            "packages:\n  - 'packages/*'\n", encoding="utf-8"
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.monorepo is True

    def test_monorepo_from_lerna(self, tmp_path: Path):
        (tmp_path / "lerna.json").write_text("{}", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.monorepo is True

    def test_not_monorepo(self, tmp_path: Path):
        (tmp_path / "src").mkdir()
        (tmp_path / "tests").mkdir()
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.monorepo is False

    def test_hidden_dirs_ignored(self, tmp_path: Path):
        (tmp_path / ".hidden").mkdir()
        (tmp_path / "src").mkdir()
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert ".hidden" not in profile.structure.source_dirs
        assert ".hidden" not in profile.structure.config_dirs

    def test_github_not_ignored(self, tmp_path: Path):
        (tmp_path / ".github").mkdir()
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert ".github" in profile.structure.config_dirs

    def test_file_count(self, tmp_path: Path):
        (tmp_path / "main.py").write_text("", encoding="utf-8")
        src = tmp_path / "src"
        src.mkdir()
        (src / "app.py").write_text("", encoding="utf-8")
        (src / "utils.py").write_text("", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        # total_files includes root-level file + scanner files
        assert profile.structure.total_files >= 3

    def test_python_project(self, python_project: Path):
        profile = CodebaseProfile(root_path=python_project)
        self.analyzer.analyze(python_project, profile)
        assert "src" in profile.structure.source_dirs
        assert "tests" in profile.structure.test_dirs

    def test_monorepo_project(self, monorepo_project: Path):
        profile = CodebaseProfile(root_path=monorepo_project)
        self.analyzer.analyze(monorepo_project, profile)
        assert profile.monorepo is True

    def test_go_project(self, go_project: Path):
        profile = CodebaseProfile(root_path=go_project)
        self.analyzer.analyze(go_project, profile)
        # cmd and internal should be detected
        assert "cmd" in profile.structure.source_dirs or "internal" in profile.structure.source_dirs

    def test_malformed_package_json(self, tmp_path: Path):
        (tmp_path / "package.json").write_text("not json", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        # Should not raise
        self.analyzer.analyze(tmp_path, profile)
        assert profile.monorepo is False
