"""Base generator interface."""

from __future__ import annotations

from abc import ABC, abstractmethod

from rulegen.models import RuleSet, Platform


class BaseGenerator(ABC):
    """Base class for platform-specific rule generators."""

    platform: Platform

    @abstractmethod
    def generate(self, ruleset: RuleSet) -> str:
        """Generate platform-specific rules content.

        Args:
            ruleset: The complete rule set to format.

        Returns:
            Formatted string content for the platform's rules file.
        """
        ...

    @abstractmethod
    def filename(self) -> str:
        """Return the default output filename for this platform."""
        ...

    def _format_profile_header(self, ruleset: RuleSet) -> str:
        """Generate a common profile summary header."""
        profile = ruleset.profile
        lines = []

        # Languages
        if profile.languages:
            langs = ", ".join(
                f"{l.name} ({l.percentage}%)" for l in profile.languages[:5]
            )
            lines.append(f"Languages: {langs}")

        # Frameworks
        if profile.frameworks:
            fws = ", ".join(f.name for f in profile.frameworks[:8])
            lines.append(f"Frameworks: {fws}")

        # Package manager
        if profile.package_manager:
            lines.append(f"Package Manager: {profile.package_manager}")

        # Test framework
        if profile.test_framework:
            lines.append(f"Test Framework: {profile.test_framework}")

        # Linters/Formatters
        if profile.linters:
            lines.append(f"Linters: {', '.join(profile.linters)}")
        if profile.formatters:
            lines.append(f"Formatters: {', '.join(profile.formatters)}")

        # CI
        if profile.ci_system:
            lines.append(f"CI/CD: {profile.ci_system}")

        # Monorepo
        if profile.monorepo:
            lines.append("Structure: Monorepo")

        return "\n".join(lines)
