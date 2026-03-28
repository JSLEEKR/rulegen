"""File system scanner with gitignore support."""

from __future__ import annotations

import fnmatch
import os
from pathlib import Path
from typing import Iterator, Optional


# Default patterns to always ignore
DEFAULT_IGNORE_PATTERNS = [
    ".git",
    ".git/**",
    "__pycache__",
    "__pycache__/**",
    "*.pyc",
    "*.pyo",
    "node_modules",
    "node_modules/**",
    ".venv",
    ".venv/**",
    "venv",
    "venv/**",
    ".env",
    "*.egg-info",
    "*.egg-info/**",
    "dist",
    "dist/**",
    "build",
    "build/**",
    ".tox",
    ".tox/**",
    ".mypy_cache",
    ".mypy_cache/**",
    ".pytest_cache",
    ".pytest_cache/**",
    ".ruff_cache",
    ".ruff_cache/**",
    "coverage",
    "coverage/**",
    ".coverage",
    ".DS_Store",
    "Thumbs.db",
    "*.min.js",
    "*.min.css",
    "*.map",
    "*.lock",
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "Pipfile.lock",
    "go.sum",
    "Cargo.lock",
]


def parse_gitignore(gitignore_path: Path) -> list[str]:
    """Parse a .gitignore file and return patterns."""
    patterns: list[str] = []
    if not gitignore_path.is_file():
        return patterns

    try:
        with open(gitignore_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                patterns.append(line)
    except (OSError, UnicodeDecodeError):
        pass

    return patterns


def _matches_pattern(path_str: str, pattern: str) -> bool:
    """Check if a path matches a gitignore-style pattern."""
    # Remove trailing slash (directory indicator)
    pattern = pattern.rstrip("/")

    # Handle negation (not supported in simple matching)
    if pattern.startswith("!"):
        return False

    # Normalize path separators
    path_str = path_str.replace("\\", "/")
    pattern = pattern.replace("\\", "/")

    parts = path_str.split("/")

    # If pattern contains /, match from root
    if "/" in pattern:
        return fnmatch.fnmatch(path_str, pattern)

    # Otherwise, match against any path component or the full path
    for part in parts:
        if fnmatch.fnmatch(part, pattern):
            return True

    return fnmatch.fnmatch(path_str, pattern) or fnmatch.fnmatch(
        path_str, f"**/{pattern}"
    )


def should_ignore(
    rel_path: str,
    ignore_patterns: list[str],
) -> bool:
    """Check if a relative path should be ignored."""
    for pattern in ignore_patterns:
        if pattern.startswith("!"):
            continue
        if _matches_pattern(rel_path, pattern):
            return True
    return False


def scan_directory(
    root: Path,
    max_depth: Optional[int] = None,
    extra_ignore: Optional[list[str]] = None,
) -> Iterator[Path]:
    """Scan a directory tree, respecting .gitignore and default ignores.

    Yields file paths relative to root.
    """
    root = root.resolve()
    ignore_patterns = list(DEFAULT_IGNORE_PATTERNS)

    # Load .gitignore if present
    gitignore_path = root / ".gitignore"
    ignore_patterns.extend(parse_gitignore(gitignore_path))

    if extra_ignore:
        ignore_patterns.extend(extra_ignore)

    for dirpath, dirnames, filenames in os.walk(root):
        current = Path(dirpath)
        rel_dir = current.relative_to(root)
        depth = len(rel_dir.parts)

        if max_depth is not None and depth > max_depth:
            dirnames.clear()
            continue

        # Filter out ignored directories (in-place to prevent os.walk descent)
        dirnames[:] = [
            d
            for d in dirnames
            if not should_ignore(str(rel_dir / d), ignore_patterns)
        ]

        for filename in filenames:
            rel_file = str(rel_dir / filename)
            if rel_file.startswith("."):
                # Handle files in root like ".eslintrc"
                rel_file_check = filename
            else:
                rel_file_check = rel_file

            if not should_ignore(rel_file_check, ignore_patterns):
                yield rel_dir / filename


def count_files_by_extension(root: Path) -> dict[str, int]:
    """Count files grouped by extension."""
    counts: dict[str, int] = {}
    for file_path in scan_directory(root, max_depth=10):
        ext = file_path.suffix.lower()
        if ext:
            counts[ext] = counts.get(ext, 0) + 1
    return counts


def find_config_files(root: Path) -> list[Path]:
    """Find common configuration files in the root directory."""
    config_patterns = [
        "*.json",
        "*.yaml",
        "*.yml",
        "*.toml",
        "*.ini",
        "*.cfg",
        "*.conf",
        ".eslintrc*",
        ".prettierrc*",
        ".editorconfig",
        "Makefile",
        "Dockerfile",
        "docker-compose*",
        ".github/**/*.yml",
        ".github/**/*.yaml",
    ]

    configs: list[Path] = []
    root = root.resolve()

    for file_path in scan_directory(root, max_depth=3):
        name = file_path.name
        full = str(file_path)
        for pattern in config_patterns:
            if fnmatch.fnmatch(name, pattern) or fnmatch.fnmatch(full, pattern):
                configs.append(file_path)
                break

    return configs
