"""Tests for dependency analyzer."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from rulegen.analyzer.dependencies import DependencyAnalyzer
from rulegen.models import CodebaseProfile


class TestDependencyAnalyzer:
    def setup_method(self):
        self.analyzer = DependencyAnalyzer()

    def test_empty_dir(self, tmp_path: Path):
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.frameworks == []
        assert profile.package_manager is None

    def test_package_json_npm(self, tmp_path: Path):
        pkg = {
            "dependencies": {"react": "^18.0.0"},
            "devDependencies": {"jest": "^29.0.0"},
        }
        (tmp_path / "package.json").write_text(
            json.dumps(pkg), encoding="utf-8"
        )
        (tmp_path / "package-lock.json").write_text("{}", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        fw_names = {f.name for f in profile.frameworks}
        assert "React" in fw_names
        assert "Jest" in fw_names
        assert profile.package_manager == "npm"

    def test_package_json_yarn(self, tmp_path: Path):
        pkg = {"dependencies": {"vue": "^3.0.0"}}
        (tmp_path / "package.json").write_text(
            json.dumps(pkg), encoding="utf-8"
        )
        (tmp_path / "yarn.lock").write_text("", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.package_manager == "yarn"

    def test_package_json_pnpm(self, tmp_path: Path):
        pkg = {"dependencies": {"next": "^14.0.0"}}
        (tmp_path / "package.json").write_text(
            json.dumps(pkg), encoding="utf-8"
        )
        (tmp_path / "pnpm-lock.yaml").write_text("", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.package_manager == "pnpm"
        fw_names = {f.name for f in profile.frameworks}
        assert "Next.js" in fw_names

    def test_package_json_bun(self, tmp_path: Path):
        pkg = {"dependencies": {"hono": "^4.0.0"}}
        (tmp_path / "package.json").write_text(
            json.dumps(pkg), encoding="utf-8"
        )
        (tmp_path / "bun.lockb").write_text("", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.package_manager == "bun"

    def test_requirements_txt(self, tmp_path: Path):
        (tmp_path / "requirements.txt").write_text(
            "fastapi>=0.100\npydantic>=2.0\nuvicorn\n",
            encoding="utf-8",
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        fw_names = {f.name for f in profile.frameworks}
        assert "FastAPI" in fw_names
        assert "Pydantic" in fw_names
        assert profile.package_manager == "pip"

    def test_pyproject_toml_poetry(self, tmp_path: Path):
        (tmp_path / "pyproject.toml").write_text(
            '[tool.poetry]\nname = "myapp"\n\n'
            '[tool.poetry.dependencies]\npython = "^3.10"\n',
            encoding="utf-8",
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.package_manager == "poetry"

    def test_pyproject_toml_dependencies(self, tmp_path: Path):
        (tmp_path / "pyproject.toml").write_text(
            '[project]\nname = "myapp"\n'
            'dependencies = ["flask>=2.0", "click>=8.0"]\n',
            encoding="utf-8",
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        fw_names = {f.name for f in profile.frameworks}
        assert "Flask" in fw_names
        assert "Click" in fw_names

    def test_go_mod(self, tmp_path: Path):
        (tmp_path / "go.mod").write_text(
            "module github.com/example/app\n\ngo 1.21\n\n"
            "require (\n"
            "\tgithub.com/gin-gonic/gin v1.9.1\n"
            "\tgithub.com/stretchr/testify v1.8.4\n"
            ")\n",
            encoding="utf-8",
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        fw_names = {f.name for f in profile.frameworks}
        assert "Gin" in fw_names
        assert "Testify" in fw_names
        assert profile.package_manager == "go"

    def test_go_mod_version_extraction(self, tmp_path: Path):
        (tmp_path / "go.mod").write_text(
            "module example\n\ngo 1.21\n\n"
            "require github.com/gin-gonic/gin v1.9.1\n",
            encoding="utf-8",
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        gin = [f for f in profile.frameworks if f.name == "Gin"][0]
        assert gin.version == "v1.9.1"

    def test_cargo_toml(self, tmp_path: Path):
        (tmp_path / "Cargo.toml").write_text(
            '[package]\nname = "myapp"\nversion = "0.1.0"\n\n'
            '[dependencies]\naxum = "0.7"\ntokio = { version = "1", features = ["full"] }\n'
            'serde = { version = "1", features = ["derive"] }\n',
            encoding="utf-8",
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        fw_names = {f.name for f in profile.frameworks}
        assert "Axum" in fw_names
        assert "Tokio" in fw_names
        assert "Serde" in fw_names
        assert profile.package_manager == "cargo"

    def test_no_duplicate_frameworks(self, tmp_path: Path):
        # Both requirements.txt and pyproject.toml mention fastapi
        (tmp_path / "requirements.txt").write_text(
            "fastapi>=0.100\n", encoding="utf-8"
        )
        (tmp_path / "pyproject.toml").write_text(
            '[project]\nname = "app"\ndependencies = ["fastapi>=0.100"]\n',
            encoding="utf-8",
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        fastapi_count = sum(1 for f in profile.frameworks if f.name == "FastAPI")
        assert fastapi_count == 1

    def test_setup_py_detection(self, tmp_path: Path):
        (tmp_path / "setup.py").write_text(
            "from setuptools import setup\nsetup(name='app')\n",
            encoding="utf-8",
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.package_manager == "pip"

    def test_pipenv_detection(self, tmp_path: Path):
        (tmp_path / "pyproject.toml").write_text(
            '[project]\nname = "app"\n', encoding="utf-8"
        )
        (tmp_path / "Pipfile").write_text(
            "[packages]\nflask = '*'\n", encoding="utf-8"
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.package_manager == "pipenv"

    def test_nestjs_detection(self, tmp_path: Path):
        pkg = {"dependencies": {"@nestjs/core": "^10.0.0"}}
        (tmp_path / "package.json").write_text(
            json.dumps(pkg), encoding="utf-8"
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        fw_names = {f.name for f in profile.frameworks}
        assert "NestJS" in fw_names

    def test_vitest_detection(self, tmp_path: Path):
        pkg = {"devDependencies": {"vitest": "^1.0.0"}}
        (tmp_path / "package.json").write_text(
            json.dumps(pkg), encoding="utf-8"
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        fw_names = {f.name for f in profile.frameworks}
        assert "Vitest" in fw_names

    def test_malformed_package_json(self, tmp_path: Path):
        (tmp_path / "package.json").write_text("not json", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.frameworks == []

    def test_malformed_go_mod(self, tmp_path: Path):
        (tmp_path / "go.mod").write_bytes(b"\xff\xfe")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        # Should not raise
        assert profile.package_manager == "go"

    def test_python_project_fixture(self, python_project: Path):
        profile = CodebaseProfile(root_path=python_project)
        self.analyzer.analyze(python_project, profile)
        fw_names = {f.name for f in profile.frameworks}
        assert "FastAPI" in fw_names

    def test_typescript_project_fixture(self, typescript_project: Path):
        profile = CodebaseProfile(root_path=typescript_project)
        self.analyzer.analyze(typescript_project, profile)
        fw_names = {f.name for f in profile.frameworks}
        assert "Next.js" in fw_names
        assert "React" in fw_names
        assert "Jest" in fw_names

    def test_go_project_fixture(self, go_project: Path):
        profile = CodebaseProfile(root_path=go_project)
        self.analyzer.analyze(go_project, profile)
        fw_names = {f.name for f in profile.frameworks}
        assert "Gin" in fw_names
        assert "Testify" in fw_names

    def test_go_chi_detection(self, tmp_path: Path):
        (tmp_path / "go.mod").write_text(
            "module example\n\ngo 1.21\n\n"
            "require github.com/go-chi/chi v5.0.0\n",
            encoding="utf-8",
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        fw_names = {f.name for f in profile.frameworks}
        assert "Chi" in fw_names

    def test_tailwind_detection(self, tmp_path: Path):
        pkg = {"devDependencies": {"tailwindcss": "^3.4.0"}}
        (tmp_path / "package.json").write_text(
            json.dumps(pkg), encoding="utf-8"
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        fw_names = {f.name for f in profile.frameworks}
        assert "Tailwind CSS" in fw_names

    def test_prisma_detection(self, tmp_path: Path):
        pkg = {"dependencies": {"prisma": "^5.0.0"}}
        (tmp_path / "package.json").write_text(
            json.dumps(pkg), encoding="utf-8"
        )
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        fw_names = {f.name for f in profile.frameworks}
        assert "Prisma" in fw_names
