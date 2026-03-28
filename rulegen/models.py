"""Data models for rulegen."""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional


class RuleCategory(enum.Enum):
    """Categories of coding rules."""

    STYLE = "style"
    ARCHITECTURE = "architecture"
    TESTING = "testing"
    DEPENDENCIES = "dependencies"
    SECURITY = "security"
    DOCUMENTATION = "documentation"
    WORKFLOW = "workflow"


class RulePriority(enum.Enum):
    """Priority levels for rules."""

    MUST = "must"
    SHOULD = "should"
    MAY = "may"


class Platform(enum.Enum):
    """Supported AI coding platforms."""

    CLAUDE = "claude"
    CURSOR = "cursor"
    CODEX = "codex"
    CLINE = "cline"


@dataclass
class LanguageInfo:
    """Information about a detected programming language."""

    name: str
    percentage: float
    file_count: int
    extensions: list[str] = field(default_factory=list)


@dataclass
class FrameworkInfo:
    """Information about a detected framework."""

    name: str
    language: str
    version: Optional[str] = None
    evidence: str = ""


@dataclass
class ConfigFile:
    """A detected configuration file."""

    path: str
    kind: str  # e.g., "linter", "formatter", "build", "ci"
    tool: str  # e.g., "eslint", "prettier", "black"


@dataclass
class DirectoryStructure:
    """Analysis of directory structure."""

    source_dirs: list[str] = field(default_factory=list)
    test_dirs: list[str] = field(default_factory=list)
    doc_dirs: list[str] = field(default_factory=list)
    config_dirs: list[str] = field(default_factory=list)
    depth: int = 0
    total_files: int = 0
    total_dirs: int = 0


@dataclass
class ConventionSet:
    """Detected coding conventions."""

    naming_style: Optional[str] = None  # snake_case, camelCase, PascalCase
    import_style: Optional[str] = None  # grouped, alphabetical, etc.
    indent_style: Optional[str] = None  # spaces, tabs
    indent_size: Optional[int] = None
    line_ending: Optional[str] = None  # lf, crlf
    max_line_length: Optional[int] = None
    docstring_style: Optional[str] = None  # google, numpy, sphinx
    type_annotations: bool = False
    strict_mode: bool = False


@dataclass
class CodebaseProfile:
    """Complete profile of an analyzed codebase."""

    root_path: Path
    languages: list[LanguageInfo] = field(default_factory=list)
    frameworks: list[FrameworkInfo] = field(default_factory=list)
    test_framework: Optional[str] = None
    package_manager: Optional[str] = None
    linters: list[str] = field(default_factory=list)
    formatters: list[str] = field(default_factory=list)
    ci_system: Optional[str] = None
    structure: DirectoryStructure = field(default_factory=DirectoryStructure)
    conventions: ConventionSet = field(default_factory=ConventionSet)
    monorepo: bool = False
    config_files: list[ConfigFile] = field(default_factory=list)

    @property
    def primary_language(self) -> Optional[str]:
        """Get the primary language by percentage."""
        if not self.languages:
            return None
        return max(self.languages, key=lambda l: l.percentage).name

    @property
    def has_tests(self) -> bool:
        """Check if the project has tests."""
        return bool(self.test_framework or self.structure.test_dirs)


@dataclass
class Rule:
    """A single coding rule."""

    category: RuleCategory
    title: str
    description: str
    priority: RulePriority = RulePriority.SHOULD
    source: str = ""
    examples: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "category": self.category.value,
            "title": self.title,
            "description": self.description,
            "priority": self.priority.value,
            "source": self.source,
            "examples": self.examples,
        }


@dataclass
class RuleSet:
    """A complete set of generated rules."""

    profile: CodebaseProfile
    rules: list[Rule] = field(default_factory=list)
    platform: Platform = Platform.CLAUDE
    generated_at: datetime = field(default_factory=datetime.now)

    def by_category(self) -> dict[RuleCategory, list[Rule]]:
        """Group rules by category."""
        result: dict[RuleCategory, list[Rule]] = {}
        for rule in self.rules:
            result.setdefault(rule.category, []).append(rule)
        return result

    def by_priority(self, priority: RulePriority) -> list[Rule]:
        """Filter rules by priority."""
        return [r for r in self.rules if r.priority == priority]

    def filter_categories(
        self,
        include: Optional[set[str]] = None,
        exclude: Optional[set[str]] = None,
    ) -> "RuleSet":
        """Return a new RuleSet with filtered categories."""
        filtered = []
        for rule in self.rules:
            cat_val = rule.category.value
            if include and cat_val not in include:
                continue
            if exclude and cat_val in exclude:
                continue
            filtered.append(rule)
        return RuleSet(
            profile=self.profile,
            rules=filtered,
            platform=self.platform,
            generated_at=self.generated_at,
        )
