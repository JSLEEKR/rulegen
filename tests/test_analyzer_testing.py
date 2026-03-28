"""Tests for testing analyzer."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from rulegen.analyzer.testing import TestingAnalyzer
from rulegen.models import CodebaseProfile, LanguageInfo


class TestTestingAnalyzer:
    def setup_method(self):
        self.analyzer = TestingAnalyzer()

    def test_empty_dir(self, tmp_path: Path):
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.test_framework is None

    def test_pytest_ini(self, tmp_path: Path):
        (tmp_path / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.test_framework == "pytest"

    def test_conftest_py(self, tmp_path: Path):
        (tmp_path / "conftest.py").write_text("", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.test_framework == "pytest"

    def test_jest_config(self, tmp_path: Path):
        (tmp_path / "jest.config.js").write_text("module.exports = {}", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.test_framework == "jest"

    def test_jest_config_ts(self, tmp_path: Path):
        (tmp_path / "jest.config.ts").write_text("export default {}", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.test_framework == "jest"

    def test_vitest_config(self, tmp_path: Path):
        (tmp_path / "vitest.config.ts").write_text("export default {}", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.test_framework == "vitest"

    def test_mocharc(self, tmp_path: Path):
        (tmp_path / ".mocharc.yml").write_text("timeout: 5000\n", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.test_framework == "mocha"

    def test_playwright_config(self, tmp_path: Path):
        (tmp_path / "playwright.config.ts").write_text("", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.test_framework == "playwright"

    def test_cypress_config(self, tmp_path: Path):
        (tmp_path / "cypress.config.ts").write_text("", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.test_framework == "cypress"

    def test_setup_cfg_pytest(self, tmp_path: Path):
        (tmp_path / "setup.cfg").write_text(
            "[tool:pytest]\ntestpaths = tests\n", encoding="utf-8"
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.test_framework == "pytest"

    def test_pyproject_pytest(self, tmp_path: Path):
        (tmp_path / "pyproject.toml").write_text(
            '[tool.pytest.ini_options]\ntestpaths = ["tests"]\n',
            encoding="utf-8",
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.test_framework == "pytest"

    def test_package_json_jest(self, tmp_path: Path):
        pkg = {"devDependencies": {"jest": "^29.0.0"}}
        (tmp_path / "package.json").write_text(
            json.dumps(pkg), encoding="utf-8"
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.test_framework == "jest"

    def test_package_json_vitest(self, tmp_path: Path):
        pkg = {"devDependencies": {"vitest": "^1.0.0"}}
        (tmp_path / "package.json").write_text(
            json.dumps(pkg), encoding="utf-8"
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.test_framework == "vitest"

    def test_package_json_playwright(self, tmp_path: Path):
        pkg = {"devDependencies": {"@playwright/test": "^1.40.0"}}
        (tmp_path / "package.json").write_text(
            json.dumps(pkg), encoding="utf-8"
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.test_framework == "playwright"

    def test_go_test_files(self, tmp_path: Path):
        (tmp_path / "main.go").write_text("package main", encoding="utf-8")
        (tmp_path / "main_test.go").write_text("package main", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.test_framework == "go test"

    def test_python_test_files(self, tmp_path: Path):
        (tmp_path / "main.py").write_text("", encoding="utf-8")
        (tmp_path / "test_main.py").write_text("", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.test_framework == "pytest"

    def test_ts_test_files(self, tmp_path: Path):
        (tmp_path / "index.ts").write_text("", encoding="utf-8")
        (tmp_path / "index.test.ts").write_text("", encoding="utf-8")
        profile = CodebaseProfile(
            root_path=tmp_path,
            languages=[LanguageInfo(name="TypeScript", percentage=100, file_count=2)],
        )
        self.analyzer.analyze(tmp_path, profile)
        assert profile.test_framework == "jest"

    def test_spec_files(self, tmp_path: Path):
        (tmp_path / "app.ts").write_text("", encoding="utf-8")
        (tmp_path / "app.spec.ts").write_text("", encoding="utf-8")
        profile = CodebaseProfile(
            root_path=tmp_path,
            languages=[LanguageInfo(name="TypeScript", percentage=100, file_count=2)],
        )
        self.analyzer.analyze(tmp_path, profile)
        assert profile.test_framework == "jest"

    def test_python_project_fixture(self, python_project: Path):
        profile = CodebaseProfile(root_path=python_project)
        self.analyzer.analyze(python_project, profile)
        assert profile.test_framework == "pytest"

    def test_typescript_project_fixture(self, typescript_project: Path):
        profile = CodebaseProfile(root_path=typescript_project)
        self.analyzer.analyze(typescript_project, profile)
        assert profile.test_framework == "jest"

    def test_go_project_fixture(self, go_project: Path):
        profile = CodebaseProfile(root_path=go_project)
        self.analyzer.analyze(go_project, profile)
        assert profile.test_framework == "go test"

    def test_ava_from_package_json(self, tmp_path: Path):
        pkg = {"devDependencies": {"ava": "^5.0.0"}}
        (tmp_path / "package.json").write_text(
            json.dumps(pkg), encoding="utf-8"
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.test_framework == "ava"

    def test_malformed_package_json(self, tmp_path: Path):
        (tmp_path / "package.json").write_text("invalid", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        # Should not raise
        assert profile.test_framework is None
