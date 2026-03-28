"""Configuration file detection analyzer."""

from __future__ import annotations

from pathlib import Path

from rulegen.analyzer.base import BaseAnalyzer
from rulegen.models import CodebaseProfile, ConfigFile


# Linter config files
LINTER_CONFIGS = {
    ".eslintrc": "eslint",
    ".eslintrc.js": "eslint",
    ".eslintrc.cjs": "eslint",
    ".eslintrc.json": "eslint",
    ".eslintrc.yml": "eslint",
    ".eslintrc.yaml": "eslint",
    "eslint.config.js": "eslint",
    "eslint.config.mjs": "eslint",
    "eslint.config.ts": "eslint",
    ".pylintrc": "pylint",
    "pylintrc": "pylint",
    ".flake8": "flake8",
    "ruff.toml": "ruff",
    ".golangci.yml": "golangci-lint",
    ".golangci.yaml": "golangci-lint",
    "clippy.toml": "clippy",
    ".rubocop.yml": "rubocop",
    ".stylelintrc": "stylelint",
    ".stylelintrc.json": "stylelint",
    "biome.json": "biome",
    "biome.jsonc": "biome",
}

# Formatter config files
FORMATTER_CONFIGS = {
    ".prettierrc": "prettier",
    ".prettierrc.js": "prettier",
    ".prettierrc.cjs": "prettier",
    ".prettierrc.json": "prettier",
    ".prettierrc.yml": "prettier",
    ".prettierrc.yaml": "prettier",
    ".prettierrc.toml": "prettier",
    "prettier.config.js": "prettier",
    "prettier.config.mjs": "prettier",
    "prettier.config.ts": "prettier",
    ".editorconfig": "editorconfig",
    ".clang-format": "clang-format",
    "rustfmt.toml": "rustfmt",
    ".rustfmt.toml": "rustfmt",
    "gofmt": "gofmt",
}

# CI/CD config files
CI_CONFIGS = {
    ".github/workflows": "github-actions",
    ".gitlab-ci.yml": "gitlab-ci",
    ".circleci/config.yml": "circleci",
    "Jenkinsfile": "jenkins",
    ".travis.yml": "travis",
    "azure-pipelines.yml": "azure-devops",
    "bitbucket-pipelines.yml": "bitbucket",
    ".drone.yml": "drone",
    "cloudbuild.yaml": "cloud-build",
    "cloudbuild.yml": "cloud-build",
}

# Build tool configs
BUILD_CONFIGS = {
    "Makefile": "make",
    "Taskfile.yml": "task",
    "Taskfile.yaml": "task",
    "justfile": "just",
    "Dockerfile": "docker",
    "docker-compose.yml": "docker-compose",
    "docker-compose.yaml": "docker-compose",
}


def _check_pyproject_tools(path: Path) -> tuple[list[str], list[str]]:
    """Check pyproject.toml for tool configurations."""
    linters: list[str] = []
    formatters: list[str] = []

    try:
        with open(path, encoding="utf-8") as f:
            content = f.read()
    except (OSError, UnicodeDecodeError):
        return linters, formatters

    if "[tool.ruff" in content:
        linters.append("ruff")
    if "[tool.pylint" in content:
        linters.append("pylint")
    if "[tool.flake8" in content:
        linters.append("flake8")
    if "[tool.mypy" in content:
        linters.append("mypy")
    if "[tool.black" in content:
        formatters.append("black")
    if "[tool.isort" in content:
        formatters.append("isort")
    if "[tool.autopep8" in content:
        formatters.append("autopep8")
    if "[tool.yapf" in content:
        formatters.append("yapf")

    return linters, formatters


def _check_package_json_tools(path: Path) -> tuple[list[str], list[str]]:
    """Check package.json for linter/formatter dependencies."""
    linters: list[str] = []
    formatters: list[str] = []

    try:
        import json

        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (Exception,):
        return linters, formatters

    all_deps: dict[str, str] = {}
    all_deps.update(data.get("dependencies", {}))
    all_deps.update(data.get("devDependencies", {}))

    linter_deps = {"eslint", "tslint", "oxlint", "biome", "@biomejs/biome"}
    formatter_deps = {"prettier", "biome", "@biomejs/biome"}

    for dep in all_deps:
        if dep in linter_deps:
            linters.append(dep.replace("@biomejs/", ""))
        if dep in formatter_deps:
            name = dep.replace("@biomejs/", "")
            if name not in formatters:
                formatters.append(name)

    return linters, formatters


class ConfigAnalyzer(BaseAnalyzer):
    """Detect configuration files, linters, formatters, and CI systems."""

    def analyze(self, root: Path, profile: CodebaseProfile) -> None:
        """Scan for configuration files and classify them."""
        root = root.resolve()
        config_files: list[ConfigFile] = []
        linters: set[str] = set()
        formatters: set[str] = set()

        # Check linter configs
        for filename, tool in LINTER_CONFIGS.items():
            if (root / filename).is_file():
                linters.add(tool)
                config_files.append(ConfigFile(path=filename, kind="linter", tool=tool))

        # Check formatter configs
        for filename, tool in FORMATTER_CONFIGS.items():
            if (root / filename).is_file():
                formatters.add(tool)
                config_files.append(
                    ConfigFile(path=filename, kind="formatter", tool=tool)
                )

        # Check CI configs
        for filename, tool in CI_CONFIGS.items():
            path = root / filename
            if path.is_file() or path.is_dir():
                if not profile.ci_system:
                    profile.ci_system = tool
                config_files.append(ConfigFile(path=filename, kind="ci", tool=tool))

        # Check build configs
        for filename, tool in BUILD_CONFIGS.items():
            if (root / filename).is_file():
                config_files.append(ConfigFile(path=filename, kind="build", tool=tool))

        # Check pyproject.toml for embedded tool configs
        pyproject = root / "pyproject.toml"
        if pyproject.is_file():
            py_linters, py_formatters = _check_pyproject_tools(pyproject)
            linters.update(py_linters)
            formatters.update(py_formatters)

        # Check package.json for embedded tool configs
        pkg_json = root / "package.json"
        if pkg_json.is_file():
            js_linters, js_formatters = _check_package_json_tools(pkg_json)
            linters.update(js_linters)
            formatters.update(js_formatters)

        profile.linters = sorted(linters)
        profile.formatters = sorted(formatters)
        profile.config_files = config_files
