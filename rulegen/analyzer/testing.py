"""Test framework detection analyzer."""

from __future__ import annotations

from pathlib import Path

from rulegen.analyzer.base import BaseAnalyzer
from rulegen.models import CodebaseProfile
from rulegen.scanner import scan_directory


# Test framework indicators
TEST_FRAMEWORK_FILES = {
    # Python
    "pytest.ini": "pytest",
    "conftest.py": "pytest",
    "setup.cfg": None,  # needs content check
    "tox.ini": None,
    # JavaScript/TypeScript
    "jest.config.js": "jest",
    "jest.config.ts": "jest",
    "jest.config.mjs": "jest",
    "jest.config.cjs": "jest",
    "vitest.config.ts": "vitest",
    "vitest.config.js": "vitest",
    "vitest.config.mts": "vitest",
    ".mocharc.yml": "mocha",
    ".mocharc.yaml": "mocha",
    ".mocharc.json": "mocha",
    "karma.conf.js": "karma",
    "cypress.config.ts": "cypress",
    "cypress.config.js": "cypress",
    "playwright.config.ts": "playwright",
    "playwright.config.js": "playwright",
    # Go
    # Go uses built-in testing, detected by _test.go files
}

# Frameworks detectable from package.json
PKG_JSON_TEST_DEPS = {
    "jest": "jest",
    "@jest/core": "jest",
    "vitest": "vitest",
    "mocha": "mocha",
    "ava": "ava",
    "tap": "tap",
    "jasmine": "jasmine",
    "cypress": "cypress",
    "playwright": "playwright",
    "@playwright/test": "playwright",
}


class TestingAnalyzer(BaseAnalyzer):
    """Detect test frameworks and testing patterns."""

    def analyze(self, root: Path, profile: CodebaseProfile) -> None:
        """Detect test framework from config files and file patterns."""
        root = root.resolve()

        # Check for config files
        for filename, framework in TEST_FRAMEWORK_FILES.items():
            config_path = root / filename
            if config_path.is_file():
                if framework:
                    profile.test_framework = framework
                    return
                # Need content check
                if filename == "setup.cfg":
                    try:
                        with open(config_path, encoding="utf-8") as f:
                            content = f.read()
                        if "[tool:pytest]" in content:
                            profile.test_framework = "pytest"
                            return
                    except (OSError, UnicodeDecodeError):
                        pass

        # Check pyproject.toml for pytest config
        pyproject = root / "pyproject.toml"
        if pyproject.is_file():
            try:
                with open(pyproject, encoding="utf-8") as f:
                    content = f.read()
                if "[tool.pytest" in content:
                    profile.test_framework = "pytest"
                    return
                if "pytest" in content.lower():
                    profile.test_framework = "pytest"
                    return
            except (OSError, UnicodeDecodeError):
                pass

        # Check package.json for test dependencies
        import json

        pkg_json = root / "package.json"
        if pkg_json.is_file():
            try:
                with open(pkg_json, encoding="utf-8") as f:
                    data = json.load(f)
                all_deps = {}
                all_deps.update(data.get("dependencies", {}))
                all_deps.update(data.get("devDependencies", {}))
                for dep, fw in PKG_JSON_TEST_DEPS.items():
                    if dep in all_deps:
                        profile.test_framework = fw
                        return
            except (json.JSONDecodeError, OSError):
                pass

        # Detect by file patterns
        has_test_files = False
        has_go_tests = False
        has_py_tests = False

        for file_path in scan_directory(root, max_depth=6):
            name = file_path.name
            suffix = file_path.suffix.lower()

            # Go test files
            if name.endswith("_test.go"):
                has_go_tests = True

            # Python test files
            if suffix == ".py" and (
                name.startswith("test_") or name.endswith("_test.py")
            ):
                has_py_tests = True

            # JS/TS test files
            if suffix in (".ts", ".tsx", ".js", ".jsx") and (
                ".test." in name or ".spec." in name
            ):
                has_test_files = True

        if has_go_tests:
            profile.test_framework = "go test"
        elif has_py_tests:
            profile.test_framework = "pytest"  # Assume pytest for Python
        elif has_test_files:
            # Default to jest for JS/TS if we can't determine
            primary = profile.primary_language
            if primary in ("TypeScript", "JavaScript"):
                profile.test_framework = "jest"
