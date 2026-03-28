"""Tests for language detection analyzer."""

from __future__ import annotations

from pathlib import Path

import pytest

from rulegen.analyzer.language import LanguageAnalyzer, EXTENSION_MAP
from rulegen.models import CodebaseProfile


class TestLanguageAnalyzer:
    def setup_method(self):
        self.analyzer = LanguageAnalyzer()

    def test_empty_dir(self, tmp_path: Path):
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.languages == []

    def test_python_only(self, tmp_path: Path):
        (tmp_path / "main.py").write_text("", encoding="utf-8")
        (tmp_path / "utils.py").write_text("", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert len(profile.languages) == 1
        assert profile.languages[0].name == "Python"
        assert profile.languages[0].percentage == 100.0
        assert profile.languages[0].file_count == 2

    def test_typescript_only(self, tmp_path: Path):
        (tmp_path / "index.ts").write_text("", encoding="utf-8")
        (tmp_path / "app.tsx").write_text("", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert len(profile.languages) == 1
        assert profile.languages[0].name == "TypeScript"
        assert profile.languages[0].file_count == 2

    def test_go_only(self, tmp_path: Path):
        (tmp_path / "main.go").write_text("", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert len(profile.languages) == 1
        assert profile.languages[0].name == "Go"

    def test_mixed_languages(self, tmp_path: Path):
        (tmp_path / "main.py").write_text("", encoding="utf-8")
        (tmp_path / "utils.py").write_text("", encoding="utf-8")
        (tmp_path / "index.js").write_text("", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert len(profile.languages) == 2
        # Python should be first (higher percentage)
        assert profile.languages[0].name == "Python"
        assert profile.languages[0].percentage == pytest.approx(66.7, abs=0.1)
        assert profile.languages[1].name == "JavaScript"

    def test_rust_detection(self, tmp_path: Path):
        (tmp_path / "main.rs").write_text("", encoding="utf-8")
        (tmp_path / "lib.rs").write_text("", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.languages[0].name == "Rust"

    def test_java_detection(self, tmp_path: Path):
        (tmp_path / "Main.java").write_text("", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.languages[0].name == "Java"

    def test_csharp_detection(self, tmp_path: Path):
        (tmp_path / "Program.cs").write_text("", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.languages[0].name == "C#"

    def test_extensions_tracked(self, tmp_path: Path):
        (tmp_path / "index.ts").write_text("", encoding="utf-8")
        (tmp_path / "app.tsx").write_text("", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert ".ts" in profile.languages[0].extensions
        assert ".tsx" in profile.languages[0].extensions

    def test_no_code_files(self, tmp_path: Path):
        (tmp_path / "readme.md").write_text("", encoding="utf-8")
        (tmp_path / "data.csv").write_text("", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.languages == []

    def test_sorted_by_percentage(self, tmp_path: Path):
        for i in range(5):
            (tmp_path / f"mod{i}.py").write_text("", encoding="utf-8")
        for i in range(3):
            (tmp_path / f"app{i}.ts").write_text("", encoding="utf-8")
        (tmp_path / "main.go").write_text("", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        # Should be sorted descending by count
        assert profile.languages[0].name == "Python"
        assert profile.languages[1].name == "TypeScript"
        assert profile.languages[2].name == "Go"

    def test_shell_detection(self, tmp_path: Path):
        (tmp_path / "deploy.sh").write_text("", encoding="utf-8")
        (tmp_path / "setup.bash").write_text("", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.languages[0].name == "Shell"
        assert profile.languages[0].file_count == 2

    def test_nested_files(self, tmp_path: Path):
        src = tmp_path / "src"
        src.mkdir()
        (src / "main.py").write_text("", encoding="utf-8")
        tests = tmp_path / "tests"
        tests.mkdir()
        (tests / "test_main.py").write_text("", encoding="utf-8")
        profile = CodebaseProfile(root_path=tmp_path)
        self.analyzer.analyze(tmp_path, profile)
        assert profile.languages[0].name == "Python"
        assert profile.languages[0].file_count == 2

    def test_python_project_fixture(self, python_project: Path):
        profile = CodebaseProfile(root_path=python_project)
        self.analyzer.analyze(python_project, profile)
        assert profile.primary_language == "Python"

    def test_typescript_project_fixture(self, typescript_project: Path):
        profile = CodebaseProfile(root_path=typescript_project)
        self.analyzer.analyze(typescript_project, profile)
        assert profile.primary_language == "TypeScript"

    def test_go_project_fixture(self, go_project: Path):
        profile = CodebaseProfile(root_path=go_project)
        self.analyzer.analyze(go_project, profile)
        assert profile.primary_language == "Go"


class TestExtensionMap:
    def test_all_common_extensions(self):
        assert ".py" in EXTENSION_MAP
        assert ".ts" in EXTENSION_MAP
        assert ".tsx" in EXTENSION_MAP
        assert ".js" in EXTENSION_MAP
        assert ".jsx" in EXTENSION_MAP
        assert ".go" in EXTENSION_MAP
        assert ".rs" in EXTENSION_MAP
        assert ".java" in EXTENSION_MAP
        assert ".rb" in EXTENSION_MAP

    def test_dart_extension(self):
        assert EXTENSION_MAP.get(".dart") == "Dart"

    def test_kotlin_extension(self):
        assert EXTENSION_MAP.get(".kt") == "Kotlin"

    def test_swift_extension(self):
        assert EXTENSION_MAP.get(".swift") == "Swift"
