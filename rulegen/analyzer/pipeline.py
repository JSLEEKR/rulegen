"""Analysis pipeline - orchestrates all analyzers."""

from __future__ import annotations

from pathlib import Path

from rulegen.analyzer.config import ConfigAnalyzer
from rulegen.analyzer.conventions import ConventionAnalyzer
from rulegen.analyzer.dependencies import DependencyAnalyzer
from rulegen.analyzer.language import LanguageAnalyzer
from rulegen.analyzer.structure import StructureAnalyzer
from rulegen.analyzer.testing import TestingAnalyzer
from rulegen.models import CodebaseProfile


class AnalysisPipeline:
    """Orchestrate codebase analysis through all analyzers."""

    def __init__(self) -> None:
        """Initialize the analysis pipeline with all analyzers."""
        # Order matters: language first, then structure, then deps (needs language info)
        self.analyzers = [
            LanguageAnalyzer(),
            StructureAnalyzer(),
            DependencyAnalyzer(),
            TestingAnalyzer(),
            ConfigAnalyzer(),
            ConventionAnalyzer(),
        ]

    def analyze(self, root: Path) -> CodebaseProfile:
        """Run all analyzers on the codebase.

        Args:
            root: Root directory of the codebase.

        Returns:
            Complete CodebaseProfile with all analysis results.
        """
        root = Path(root).resolve()
        if not root.is_dir():
            raise ValueError(f"Not a directory: {root}")

        profile = CodebaseProfile(root_path=root)

        for analyzer in self.analyzers:
            analyzer.analyze(root, profile)

        return profile
