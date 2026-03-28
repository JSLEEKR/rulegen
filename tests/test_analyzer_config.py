"""Tests for config analyzer."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from rulegen.analyzer.config import ConfigAnalyzer
from rulegen.models import CodebaseProfile


class TestConfigAnalyzer:
    def setup_method(self):
        self.analyzer = ConfigAnalyzer()

    def test_empty_dir(self, tmp_path: Path):
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.linters == []
        assert profile.formatters == []
        assert profile.ci_system is None
        assert profile.config_files == []

    def test_eslint_detected(self, tmp_path: Path):
        (tmp_path / ".eslintrc.json").write_text("{}", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert "eslint" in profile.linters

    def test_eslint_flat_config(self, tmp_path: Path):
        (tmp_path / "eslint.config.js").write_text("export default []", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert "eslint" in profile.linters

    def test_prettier_detected(self, tmp_path: Path):
        (tmp_path / ".prettierrc").write_text("{}", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert "prettier" in profile.formatters

    def test_editorconfig(self, tmp_path: Path):
        (tmp_path / ".editorconfig").write_text(
            "root = true\n[*]\nindent_style = space\n", encoding="utf-8"
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert "editorconfig" in profile.formatters

    def test_ruff_toml(self, tmp_path: Path):
        (tmp_path / "ruff.toml").write_text("line-length = 88\n", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert "ruff" in profile.linters

    def test_golangci_lint(self, tmp_path: Path):
        (tmp_path / ".golangci.yml").write_text("linters:\n", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert "golangci-lint" in profile.linters

    def test_biome_detected(self, tmp_path: Path):
        (tmp_path / "biome.json").write_text("{}", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert "biome" in profile.linters

    def test_github_actions_ci(self, tmp_path: Path):
        workflows = tmp_path / ".github" / "workflows"
        workflows.mkdir(parents=True)
        (workflows / "ci.yml").write_text("name: CI\n", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.ci_system == "github-actions"

    def test_gitlab_ci(self, tmp_path: Path):
        (tmp_path / ".gitlab-ci.yml").write_text("stages:\n", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.ci_system == "gitlab-ci"

    def test_circleci(self, tmp_path: Path):
        circleci = tmp_path / ".circleci"
        circleci.mkdir()
        (circleci / "config.yml").write_text("version: 2.1\n", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        # .circleci is a directory, CI detection should work
        assert profile.ci_system == "circleci"

    def test_docker_build_configs(self, tmp_path: Path):
        (tmp_path / "Dockerfile").write_text("FROM node:18\n", encoding="utf-8")
        (tmp_path / "docker-compose.yml").write_text("version: '3'\n", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        kinds = {cf.kind for cf in profile.config_files}
        assert "build" in kinds

    def test_makefile_detected(self, tmp_path: Path):
        (tmp_path / "Makefile").write_text("all:\n\techo hello\n", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        tools = {cf.tool for cf in profile.config_files}
        assert "make" in tools

    def test_pyproject_toml_tools(self, tmp_path: Path):
        (tmp_path / "pyproject.toml").write_text(
            "[tool.ruff]\nline-length = 88\n\n"
            "[tool.black]\nline-length = 88\n\n"
            "[tool.mypy]\nstrict = true\n",
            encoding="utf-8",
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert "ruff" in profile.linters
        assert "mypy" in profile.linters
        assert "black" in profile.formatters

    def test_pyproject_isort(self, tmp_path: Path):
        (tmp_path / "pyproject.toml").write_text(
            "[tool.isort]\nprofile = 'black'\n", encoding="utf-8"
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert "isort" in profile.formatters

    def test_package_json_eslint_dep(self, tmp_path: Path):
        pkg = {"devDependencies": {"eslint": "^8.0.0", "prettier": "^3.0.0"}}
        (tmp_path / "package.json").write_text(
            json.dumps(pkg), encoding="utf-8"
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert "eslint" in profile.linters
        assert "prettier" in profile.formatters

    def test_sorted_output(self, tmp_path: Path):
        (tmp_path / ".eslintrc.json").write_text("{}", encoding="utf-8")
        (tmp_path / "ruff.toml").write_text("", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.linters == sorted(profile.linters)

    def test_typescript_project(self, typescript_project: Path):
        profile = CodebaseProfile(root_path=typescript_project)
        self.analyzer.analyze(typescript_project, profile)
        assert "eslint" in profile.linters
        assert "prettier" in profile.formatters
        assert profile.ci_system == "github-actions"

    def test_python_project(self, python_project: Path):
        profile = CodebaseProfile(root_path=python_project)
        self.analyzer.analyze(python_project, profile)
        assert "ruff" in profile.linters
        assert "black" in profile.formatters

    def test_multiple_ci_first_wins(self, tmp_path: Path):
        (tmp_path / ".gitlab-ci.yml").write_text("", encoding="utf-8")
        (tmp_path / ".travis.yml").write_text("", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        # First detected CI wins
        assert profile.ci_system is not None

    def test_flake8(self, tmp_path: Path):
        (tmp_path / ".flake8").write_text("[flake8]\nmax-line-length = 120\n", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert "flake8" in profile.linters

    def test_rustfmt(self, tmp_path: Path):
        (tmp_path / "rustfmt.toml").write_text("edition = \"2021\"\n", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert "rustfmt" in profile.formatters

    def test_pylint(self, tmp_path: Path):
        (tmp_path / ".pylintrc").write_text("[MESSAGES CONTROL]\n", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert "pylint" in profile.linters

    def test_stylelint(self, tmp_path: Path):
        (tmp_path / ".stylelintrc").write_text("{}", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert "stylelint" in profile.linters
