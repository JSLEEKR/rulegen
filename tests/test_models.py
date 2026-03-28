"""Tests for data models."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

from rulegen.models import (
    CodebaseProfile,
    ConfigFile,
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


class TestLanguageInfo:
    def test_create(self):
        lang = LanguageInfo(name="Python", percentage=75.0, file_count=30)
        assert lang.name == "Python"
        assert lang.percentage == 75.0
        assert lang.file_count == 30
        assert lang.extensions == []

    def test_with_extensions(self):
        lang = LanguageInfo(
            name="TypeScript", percentage=80.0, file_count=40,
            extensions=[".ts", ".tsx"]
        )
        assert lang.extensions == [".ts", ".tsx"]


class TestFrameworkInfo:
    def test_create(self):
        fw = FrameworkInfo(name="FastAPI", language="Python")
        assert fw.name == "FastAPI"
        assert fw.language == "Python"
        assert fw.version is None
        assert fw.evidence == ""

    def test_with_version(self):
        fw = FrameworkInfo(name="React", language="JavaScript", version="18.2.0")
        assert fw.version == "18.2.0"

    def test_with_evidence(self):
        fw = FrameworkInfo(
            name="Gin", language="Go",
            evidence="go.mod: github.com/gin-gonic/gin"
        )
        assert "go.mod" in fw.evidence


class TestConfigFile:
    def test_create(self):
        cf = ConfigFile(path=".eslintrc.json", kind="linter", tool="eslint")
        assert cf.path == ".eslintrc.json"
        assert cf.kind == "linter"
        assert cf.tool == "eslint"


class TestDirectoryStructure:
    def test_defaults(self):
        ds = DirectoryStructure()
        assert ds.source_dirs == []
        assert ds.test_dirs == []
        assert ds.doc_dirs == []
        assert ds.config_dirs == []
        assert ds.depth == 0
        assert ds.total_files == 0
        assert ds.total_dirs == 0

    def test_populated(self):
        ds = DirectoryStructure(
            source_dirs=["src", "lib"],
            test_dirs=["tests"],
            depth=5,
            total_files=100,
            total_dirs=20,
        )
        assert len(ds.source_dirs) == 2
        assert ds.total_files == 100


class TestConventionSet:
    def test_defaults(self):
        cs = ConventionSet()
        assert cs.naming_style is None
        assert cs.indent_style is None
        assert cs.indent_size is None
        assert cs.type_annotations is False
        assert cs.strict_mode is False

    def test_populated(self):
        cs = ConventionSet(
            naming_style="snake_case",
            indent_style="spaces",
            indent_size=4,
            type_annotations=True,
            docstring_style="google",
        )
        assert cs.naming_style == "snake_case"
        assert cs.indent_size == 4


class TestCodebaseProfile:
    def test_defaults(self):
        profile = CodebaseProfile(root_path=Path("/test"))
        assert profile.root_path == Path("/test")
        assert profile.languages == []
        assert profile.frameworks == []
        assert profile.test_framework is None
        assert profile.package_manager is None
        assert profile.monorepo is False

    def test_primary_language_none(self):
        profile = CodebaseProfile(root_path=Path("/test"))
        assert profile.primary_language is None

    def test_primary_language(self):
        profile = CodebaseProfile(
            root_path=Path("/test"),
            languages=[
                LanguageInfo(name="Python", percentage=60.0, file_count=30),
                LanguageInfo(name="JavaScript", percentage=40.0, file_count=20),
            ],
        )
        assert profile.primary_language == "Python"

    def test_primary_language_single(self):
        profile = CodebaseProfile(
            root_path=Path("/test"),
            languages=[
                LanguageInfo(name="Go", percentage=100.0, file_count=50),
            ],
        )
        assert profile.primary_language == "Go"

    def test_has_tests_with_framework(self):
        profile = CodebaseProfile(
            root_path=Path("/test"), test_framework="pytest"
        )
        assert profile.has_tests is True

    def test_has_tests_with_dir(self):
        profile = CodebaseProfile(
            root_path=Path("/test"),
            structure=DirectoryStructure(test_dirs=["tests"]),
        )
        assert profile.has_tests is True

    def test_has_tests_false(self):
        profile = CodebaseProfile(root_path=Path("/test"))
        assert profile.has_tests is False


class TestRule:
    def test_create(self):
        rule = Rule(
            category=RuleCategory.STYLE,
            title="Use snake_case",
            description="Use snake_case naming.",
        )
        assert rule.category == RuleCategory.STYLE
        assert rule.title == "Use snake_case"
        assert rule.priority == RulePriority.SHOULD
        assert rule.source == ""
        assert rule.examples == []

    def test_to_dict(self):
        rule = Rule(
            category=RuleCategory.TESTING,
            title="Write tests",
            description="Write tests for all features.",
            priority=RulePriority.MUST,
            source="best practice",
            examples=["pytest test_main.py"],
        )
        d = rule.to_dict()
        assert d["category"] == "testing"
        assert d["title"] == "Write tests"
        assert d["priority"] == "must"
        assert d["source"] == "best practice"
        assert d["examples"] == ["pytest test_main.py"]

    def test_all_priorities(self):
        for priority in RulePriority:
            rule = Rule(
                category=RuleCategory.STYLE,
                title="test",
                description="test",
                priority=priority,
            )
            assert rule.priority == priority


class TestRuleSet:
    def _make_ruleset(self) -> RuleSet:
        profile = CodebaseProfile(root_path=Path("/test"))
        return RuleSet(
            profile=profile,
            rules=[
                Rule(
                    category=RuleCategory.STYLE,
                    title="Style 1",
                    description="desc",
                    priority=RulePriority.MUST,
                ),
                Rule(
                    category=RuleCategory.STYLE,
                    title="Style 2",
                    description="desc",
                    priority=RulePriority.SHOULD,
                ),
                Rule(
                    category=RuleCategory.TESTING,
                    title="Test 1",
                    description="desc",
                    priority=RulePriority.MUST,
                ),
                Rule(
                    category=RuleCategory.SECURITY,
                    title="Sec 1",
                    description="desc",
                    priority=RulePriority.MAY,
                ),
            ],
            platform=Platform.CLAUDE,
        )

    def test_by_category(self):
        rs = self._make_ruleset()
        by_cat = rs.by_category()
        assert len(by_cat[RuleCategory.STYLE]) == 2
        assert len(by_cat[RuleCategory.TESTING]) == 1
        assert len(by_cat[RuleCategory.SECURITY]) == 1
        assert RuleCategory.ARCHITECTURE not in by_cat

    def test_by_priority(self):
        rs = self._make_ruleset()
        must = rs.by_priority(RulePriority.MUST)
        assert len(must) == 2
        should = rs.by_priority(RulePriority.SHOULD)
        assert len(should) == 1
        may = rs.by_priority(RulePriority.MAY)
        assert len(may) == 1

    def test_filter_include(self):
        rs = self._make_ruleset()
        filtered = rs.filter_categories(include={"style"})
        assert len(filtered.rules) == 2
        assert all(r.category == RuleCategory.STYLE for r in filtered.rules)

    def test_filter_exclude(self):
        rs = self._make_ruleset()
        filtered = rs.filter_categories(exclude={"style"})
        assert len(filtered.rules) == 2
        assert all(r.category != RuleCategory.STYLE for r in filtered.rules)

    def test_filter_include_and_exclude(self):
        rs = self._make_ruleset()
        filtered = rs.filter_categories(
            include={"style", "testing"}, exclude={"testing"}
        )
        assert len(filtered.rules) == 2
        assert all(r.category == RuleCategory.STYLE for r in filtered.rules)

    def test_filter_no_match(self):
        rs = self._make_ruleset()
        filtered = rs.filter_categories(include={"workflow"})
        assert len(filtered.rules) == 0

    def test_filter_preserves_metadata(self):
        rs = self._make_ruleset()
        filtered = rs.filter_categories(include={"style"})
        assert filtered.profile == rs.profile
        assert filtered.platform == rs.platform


class TestEnums:
    def test_rule_category_values(self):
        assert RuleCategory.STYLE.value == "style"
        assert RuleCategory.ARCHITECTURE.value == "architecture"
        assert RuleCategory.TESTING.value == "testing"
        assert RuleCategory.DEPENDENCIES.value == "dependencies"
        assert RuleCategory.SECURITY.value == "security"
        assert RuleCategory.DOCUMENTATION.value == "documentation"
        assert RuleCategory.WORKFLOW.value == "workflow"

    def test_rule_priority_values(self):
        assert RulePriority.MUST.value == "must"
        assert RulePriority.SHOULD.value == "should"
        assert RulePriority.MAY.value == "may"

    def test_platform_values(self):
        assert Platform.CLAUDE.value == "claude"
        assert Platform.CURSOR.value == "cursor"
        assert Platform.CODEX.value == "codex"
        assert Platform.CLINE.value == "cline"

    def test_all_categories_count(self):
        assert len(RuleCategory) == 7

    def test_all_platforms_count(self):
        assert len(Platform) == 4
