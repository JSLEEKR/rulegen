"""Base analyzer protocol."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from rulegen.models import CodebaseProfile


class BaseAnalyzer(ABC):
    """Base class for codebase analyzers."""

    @abstractmethod
    def analyze(self, root: Path, profile: CodebaseProfile) -> None:
        """Analyze the codebase and update the profile in-place.

        Args:
            root: Root directory of the codebase.
            profile: Profile to update with analysis results.
        """
        ...
