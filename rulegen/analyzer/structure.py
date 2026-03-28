"""Directory structure analyzer."""

from __future__ import annotations

import os
from pathlib import Path

from rulegen.analyzer.base import BaseAnalyzer
from rulegen.models import CodebaseProfile, DirectoryStructure
from rulegen.scanner import scan_directory

# Known source directory names
SOURCE_DIR_PATTERNS = {
    "src",
    "lib",
    "app",
    "pkg",
    "cmd",
    "internal",
    "core",
    "modules",
    "components",
    "pages",
    "routes",
    "api",
    "services",
    "utils",
    "helpers",
    "models",
    "views",
    "controllers",
}

# Known test directory names
TEST_DIR_PATTERNS = {
    "test",
    "tests",
    "spec",
    "specs",
    "__tests__",
    "test_",
    "testing",
    "e2e",
    "integration",
    "unit",
    "fixtures",
}

# Known doc directory names
DOC_DIR_PATTERNS = {
    "docs",
    "doc",
    "documentation",
    "wiki",
    "guides",
    "examples",
    "samples",
}

# Known config directory names
CONFIG_DIR_PATTERNS = {
    "config",
    "configs",
    "conf",
    ".github",
    ".circleci",
    ".gitlab",
    "scripts",
    "tools",
    "infra",
    "deploy",
    "k8s",
    "docker",
    "terraform",
    "ansible",
}

# Monorepo indicators
MONOREPO_INDICATORS = {
    "packages",
    "apps",
    "libs",
    "modules",
    "services",
    "workspaces",
}


class StructureAnalyzer(BaseAnalyzer):
    """Analyze directory structure of the codebase."""

    def analyze(self, root: Path, profile: CodebaseProfile) -> None:
        """Analyze directory structure and detect patterns."""
        root = root.resolve()
        structure = DirectoryStructure()

        total_files = 0
        total_dirs = 0
        max_depth = 0
        seen_dirs: set[str] = set()

        # Walk only top-level directories for classification
        try:
            entries = list(os.scandir(root))
        except OSError:
            profile.structure = structure
            return

        for entry in entries:
            if not entry.is_dir():
                total_files += 1
                continue

            name = entry.name
            if name.startswith(".") and name not in {".github", ".circleci", ".gitlab"}:
                continue

            total_dirs += 1
            seen_dirs.add(name)
            lower = name.lower()

            if lower in SOURCE_DIR_PATTERNS:
                structure.source_dirs.append(name)
            if lower in TEST_DIR_PATTERNS:
                structure.test_dirs.append(name)
            if lower in DOC_DIR_PATTERNS:
                structure.doc_dirs.append(name)
            if lower in CONFIG_DIR_PATTERNS:
                structure.config_dirs.append(name)

        # Count files from scanner
        for file_path in scan_directory(root, max_depth=10):
            total_files += 1
            depth = len(file_path.parts)
            if depth > max_depth:
                max_depth = depth

        structure.total_files = total_files
        structure.total_dirs = total_dirs
        structure.depth = max_depth

        # Detect monorepo
        profile.monorepo = bool(seen_dirs & MONOREPO_INDICATORS)

        # Also detect monorepo from config files
        if not profile.monorepo:
            pnpm_workspace = root / "pnpm-workspace.yaml"
            lerna_json = root / "lerna.json"
            if pnpm_workspace.is_file() or lerna_json.is_file():
                profile.monorepo = True

            # Check package.json for workspaces
            pkg_json = root / "package.json"
            if pkg_json.is_file():
                try:
                    import json

                    with open(pkg_json, encoding="utf-8") as f:
                        pkg = json.load(f)
                    if "workspaces" in pkg:
                        profile.monorepo = True
                except (json.JSONDecodeError, OSError):
                    pass

        profile.structure = structure
