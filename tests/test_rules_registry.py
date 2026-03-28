"""Tests for rule registry / generation."""

from __future__ import annotations

from pathlib import Path

import pytest

from rulegen.models import (
    CodebaseProfile,
    ConventionSet,
    DirectoryStructure,
    FrameworkInfo,
    LanguageInfo,
    Platform,
    RuleCategory,
    RulePriority,
)
from rulegen.rules.registry import (
    generate_architecture_rules,
    generate_dependency_rules,
    generate_documentation_rules,
    generate_rules,
    generate_security_rules,
    generate_style_rules,
    generate_testing_rules,
    generate_workflow_rules,
)


def _make_profile(**kwargs) -> CodebaseProfile:
    defaults = {"root_path": Path("/test")}
    defaults.update(kwargs)
    return CodebaseProfile(**defaults)


class TestGenerateStyleRules:
    def test_naming_convention(self):
        profile = _make_profile(
            conventions=ConventionSet(naming_style="snake_case")
        )
        rules = generate_style_rules(profile)
        titles = [r.title for r in rules]
        assert any("snake_case" in t for t in titles)

    def test_indentation(self):
        profile = _make_profile(
            conventions=ConventionSet(indent_style="spaces", indent_size=4)
        )
        rules = generate_style_rules(profile)
        titles = [r.title for r in rules]
        assert any("4-space" in t for t in titles)

    def test_tabs(self):
        profile = _make_profile(
            conventions=ConventionSet(indent_style="tabs")
        )
        rules = generate_style_rules(profile)
        titles = [r.title for r in rules]
        assert any("tabs" in t for t in titles)

    def test_line_endings(self):
        profile = _make_profile(
            conventions=ConventionSet(line_ending="lf")
        )
        rules = generate_style_rules(profile)
        titles = [r.title for r in rules]
        assert any("LF" in t for t in titles)

    def test_crlf_endings(self):
        profile = _make_profile(
            conventions=ConventionSet(line_ending="crlf")
        )
        rules = generate_style_rules(profile)
        titles = [r.title for r in rules]
        assert any("CRLF" in t for t in titles)

    def test_type_annotations(self):
        profile = _make_profile(
            conventions=ConventionSet(type_annotations=True),
            languages=[LanguageInfo(name="Python", percentage=100, file_count=10)],
        )
        rules = generate_style_rules(profile)
        titles = [r.title for r in rules]
        assert any("type annotation" in t.lower() for t in titles)

    def test_docstring_style(self):
        profile = _make_profile(
            conventions=ConventionSet(docstring_style="google")
        )
        rules = generate_style_rules(profile)
        titles = [r.title for r in rules]
        assert any("google" in t.lower() for t in titles)

    def test_max_line_length(self):
        profile = _make_profile(
            conventions=ConventionSet(max_line_length=120)
        )
        rules = generate_style_rules(profile)
        titles = [r.title for r in rules]
        assert any("120" in t for t in titles)

    def test_strict_mode(self):
        profile = _make_profile(
            conventions=ConventionSet(strict_mode=True)
        )
        rules = generate_style_rules(profile)
        titles = [r.title for r in rules]
        assert any("strict" in t.lower() for t in titles)

    def test_linter_rules(self):
        profile = _make_profile(linters=["eslint", "ruff"])
        rules = generate_style_rules(profile)
        titles = [r.title for r in rules]
        assert any("eslint" in t.lower() for t in titles)
        assert any("ruff" in t.lower() for t in titles)

    def test_formatter_rules(self):
        profile = _make_profile(formatters=["prettier", "black"])
        rules = generate_style_rules(profile)
        titles = [r.title for r in rules]
        assert any("prettier" in t.lower() for t in titles)
        assert any("black" in t.lower() for t in titles)

    def test_linter_must_priority(self):
        profile = _make_profile(linters=["eslint"])
        rules = generate_style_rules(profile)
        eslint_rules = [r for r in rules if "eslint" in r.title.lower()]
        assert all(r.priority == RulePriority.MUST for r in eslint_rules)

    def test_empty_conventions(self):
        profile = _make_profile()
        rules = generate_style_rules(profile)
        # No conventions detected, no rules generated
        assert len(rules) == 0

    def test_all_rules_have_category(self):
        profile = _make_profile(
            conventions=ConventionSet(naming_style="camelCase"),
            linters=["eslint"],
        )
        rules = generate_style_rules(profile)
        assert all(r.category == RuleCategory.STYLE for r in rules)


class TestGenerateArchitectureRules:
    def test_source_dirs(self):
        profile = _make_profile(
            structure=DirectoryStructure(source_dirs=["src", "lib"])
        )
        rules = generate_architecture_rules(profile)
        assert any("src" in r.description and "lib" in r.description for r in rules)

    def test_monorepo_rule(self):
        profile = _make_profile(monorepo=True)
        rules = generate_architecture_rules(profile)
        assert any("monorepo" in r.title.lower() for r in rules)

    def test_python_architecture(self):
        profile = _make_profile(
            languages=[LanguageInfo(name="Python", percentage=100, file_count=10)]
        )
        rules = generate_architecture_rules(profile)
        assert any("python" in r.title.lower() for r in rules)

    def test_go_architecture(self):
        profile = _make_profile(
            languages=[LanguageInfo(name="Go", percentage=100, file_count=10)]
        )
        rules = generate_architecture_rules(profile)
        assert any("go" in r.title.lower() for r in rules)

    def test_ts_architecture(self):
        profile = _make_profile(
            languages=[LanguageInfo(name="TypeScript", percentage=100, file_count=10)]
        )
        rules = generate_architecture_rules(profile)
        assert any("module" in r.title.lower() for r in rules)

    def test_nextjs_framework(self):
        profile = _make_profile(
            frameworks=[FrameworkInfo(name="Next.js", language="JavaScript", evidence="pkg")]
        )
        rules = generate_architecture_rules(profile)
        assert any("next.js" in r.title.lower() for r in rules)

    def test_fastapi_framework(self):
        profile = _make_profile(
            frameworks=[FrameworkInfo(name="FastAPI", language="Python", evidence="pkg")]
        )
        rules = generate_architecture_rules(profile)
        assert any("fastapi" in r.title.lower() for r in rules)

    def test_django_framework(self):
        profile = _make_profile(
            frameworks=[FrameworkInfo(name="Django", language="Python", evidence="pkg")]
        )
        rules = generate_architecture_rules(profile)
        assert any("django" in r.title.lower() for r in rules)

    def test_react_framework(self):
        profile = _make_profile(
            frameworks=[FrameworkInfo(name="React", language="JavaScript", evidence="pkg")]
        )
        rules = generate_architecture_rules(profile)
        assert any("react" in r.title.lower() for r in rules)

    def test_gin_framework(self):
        profile = _make_profile(
            frameworks=[FrameworkInfo(name="Gin", language="Go", evidence="go.mod")]
        )
        rules = generate_architecture_rules(profile)
        assert any("gin" in r.title.lower() for r in rules)

    def test_no_frameworks_no_extra_rules(self):
        profile = _make_profile()
        rules = generate_architecture_rules(profile)
        assert len(rules) == 0


class TestGenerateTestingRules:
    def test_test_framework(self):
        profile = _make_profile(test_framework="pytest")
        rules = generate_testing_rules(profile)
        assert any("pytest" in r.title.lower() for r in rules)

    def test_test_dir(self):
        profile = _make_profile(
            structure=DirectoryStructure(test_dirs=["tests"])
        )
        rules = generate_testing_rules(profile)
        assert any("tests" in r.title for r in rules)

    def test_python_test_naming(self):
        profile = _make_profile(
            languages=[LanguageInfo(name="Python", percentage=100, file_count=10)]
        )
        rules = generate_testing_rules(profile)
        assert any("test_" in r.description for r in rules)

    def test_go_test_naming(self):
        profile = _make_profile(
            languages=[LanguageInfo(name="Go", percentage=100, file_count=10)]
        )
        rules = generate_testing_rules(profile)
        assert any("_test.go" in r.description for r in rules)

    def test_ts_test_naming(self):
        profile = _make_profile(
            languages=[LanguageInfo(name="TypeScript", percentage=100, file_count=10)]
        )
        rules = generate_testing_rules(profile)
        assert any(".test.ts" in r.description for r in rules)

    def test_always_includes_write_tests(self):
        profile = _make_profile()
        rules = generate_testing_rules(profile)
        assert any("write tests" in r.title.lower() for r in rules)

    def test_must_priority_for_framework(self):
        profile = _make_profile(test_framework="jest")
        rules = generate_testing_rules(profile)
        fw_rules = [r for r in rules if "jest" in r.title.lower()]
        assert all(r.priority == RulePriority.MUST for r in fw_rules)


class TestGenerateDependencyRules:
    def test_package_manager(self):
        profile = _make_profile(package_manager="npm")
        rules = generate_dependency_rules(profile)
        assert any("npm" in r.title.lower() for r in rules)

    def test_python_pinning(self):
        profile = _make_profile(
            languages=[LanguageInfo(name="Python", percentage=100, file_count=10)]
        )
        rules = generate_dependency_rules(profile)
        assert any("pin" in r.title.lower() for r in rules)

    def test_js_minimal(self):
        profile = _make_profile(
            languages=[LanguageInfo(name="TypeScript", percentage=100, file_count=10)]
        )
        rules = generate_dependency_rules(profile)
        assert any("minimal" in r.title.lower() for r in rules)

    def test_no_package_manager(self):
        profile = _make_profile()
        rules = generate_dependency_rules(profile)
        # No package manager rule, but may have language-specific
        pm_rules = [r for r in rules if "package manager" in r.description.lower()]
        # Without detected package manager, there is no PM rule
        assert not pm_rules or len(pm_rules) == 0


class TestGenerateSecurityRules:
    def test_always_has_secrets_rule(self):
        profile = _make_profile()
        rules = generate_security_rules(profile)
        assert any("secret" in r.title.lower() for r in rules)

    def test_always_has_validation_rule(self):
        profile = _make_profile()
        rules = generate_security_rules(profile)
        assert any("validate" in r.title.lower() or "input" in r.title.lower() for r in rules)

    def test_express_security(self):
        profile = _make_profile(
            frameworks=[FrameworkInfo(name="Express", language="JavaScript", evidence="pkg")]
        )
        rules = generate_security_rules(profile)
        assert any("middleware" in r.description.lower() for r in rules)

    def test_fastapi_security(self):
        profile = _make_profile(
            frameworks=[FrameworkInfo(name="FastAPI", language="Python", evidence="pkg")]
        )
        rules = generate_security_rules(profile)
        assert any("fastapi" in r.description.lower() for r in rules)

    def test_must_priority_for_secrets(self):
        profile = _make_profile()
        rules = generate_security_rules(profile)
        secret_rules = [r for r in rules if "secret" in r.title.lower()]
        assert all(r.priority == RulePriority.MUST for r in secret_rules)


class TestGenerateDocumentationRules:
    def test_always_has_doc_rule(self):
        profile = _make_profile()
        rules = generate_documentation_rules(profile)
        assert len(rules) >= 1
        assert any("document" in r.title.lower() for r in rules)

    def test_doc_dirs(self):
        profile = _make_profile(
            structure=DirectoryStructure(doc_dirs=["docs"])
        )
        rules = generate_documentation_rules(profile)
        assert any("docs" in r.title for r in rules)


class TestGenerateWorkflowRules:
    def test_ci_system(self):
        profile = _make_profile(ci_system="github-actions")
        rules = generate_workflow_rules(profile)
        assert len(rules) == 1
        assert "github-actions" in rules[0].title.lower()

    def test_no_ci(self):
        profile = _make_profile()
        rules = generate_workflow_rules(profile)
        assert len(rules) == 0


class TestGenerateRules:
    def test_full_generation(self):
        profile = _make_profile(
            languages=[LanguageInfo(name="Python", percentage=100, file_count=10)],
            frameworks=[FrameworkInfo(name="FastAPI", language="Python", evidence="pyproject.toml")],
            test_framework="pytest",
            package_manager="pip",
            linters=["ruff"],
            formatters=["black"],
            ci_system="github-actions",
            conventions=ConventionSet(
                naming_style="snake_case",
                indent_style="spaces",
                indent_size=4,
                type_annotations=True,
                docstring_style="google",
            ),
            structure=DirectoryStructure(
                source_dirs=["src"],
                test_dirs=["tests"],
            ),
        )
        ruleset = generate_rules(profile, Platform.CLAUDE)
        assert len(ruleset.rules) > 10
        assert ruleset.platform == Platform.CLAUDE

        # Check all categories are represented
        categories = {r.category for r in ruleset.rules}
        assert RuleCategory.STYLE in categories
        assert RuleCategory.ARCHITECTURE in categories
        assert RuleCategory.TESTING in categories
        assert RuleCategory.SECURITY in categories

    def test_empty_profile(self):
        profile = _make_profile()
        ruleset = generate_rules(profile, Platform.CURSOR)
        # Should still generate security and documentation rules
        assert len(ruleset.rules) >= 2

    def test_different_platforms(self):
        profile = _make_profile(
            linters=["eslint"],
            conventions=ConventionSet(naming_style="camelCase"),
        )
        for platform in Platform:
            ruleset = generate_rules(profile, platform)
            assert ruleset.platform == platform
            assert len(ruleset.rules) > 0
