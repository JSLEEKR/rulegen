"""CLI interface for rulegen."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from rulegen import __version__
from rulegen.analyzer.pipeline import AnalysisPipeline
from rulegen.generator.claude import ClaudeGenerator
from rulegen.generator.codex import CodexGenerator
from rulegen.generator.cline import ClineGenerator
from rulegen.generator.cursor import CursorGenerator
from rulegen.models import Platform, RuleCategory
from rulegen.rules.registry import generate_rules


PLATFORM_GENERATORS = {
    Platform.CLAUDE: ClaudeGenerator,
    Platform.CURSOR: CursorGenerator,
    Platform.CODEX: CodexGenerator,
    Platform.CLINE: ClineGenerator,
}

PLATFORM_NAMES = {
    "claude": Platform.CLAUDE,
    "cursor": Platform.CURSOR,
    "codex": Platform.CODEX,
    "cline": Platform.CLINE,
}


def _parse_platforms(value: str) -> list[Platform]:
    """Parse platform argument into list of Platforms."""
    if value == "all":
        return list(Platform)

    platforms = []
    for name in value.split(","):
        name = name.strip().lower()
        if name not in PLATFORM_NAMES:
            raise argparse.ArgumentTypeError(
                f"Unknown platform: {name}. "
                f"Choose from: {', '.join(PLATFORM_NAMES.keys())}, all"
            )
        platforms.append(PLATFORM_NAMES[name])

    return platforms


def _parse_categories(value: str) -> set[str]:
    """Parse category names into a set."""
    valid = {c.value for c in RuleCategory}
    result = set()
    for name in value.split(","):
        name = name.strip().lower()
        if name not in valid:
            raise argparse.ArgumentTypeError(
                f"Unknown category: {name}. Choose from: {', '.join(sorted(valid))}"
            )
        result.add(name)
    return result


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser."""
    parser = argparse.ArgumentParser(
        prog="rulegen",
        description="Analyze codebases and auto-generate AI coding rules",
        epilog="Example: rulegen . --platform claude",
    )

    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Path to the codebase to analyze (default: current directory)",
    )

    parser.add_argument(
        "--platform",
        "-p",
        default="claude",
        help="Target platform(s): claude, cursor, codex, cline, all (default: claude)",
    )

    parser.add_argument(
        "--output",
        "-o",
        help="Output file path (overrides default platform filename)",
    )

    parser.add_argument(
        "--dry-run",
        "-n",
        action="store_true",
        help="Show what would be generated without writing files",
    )

    parser.add_argument(
        "--analyze-only",
        "-a",
        action="store_true",
        help="Only analyze the codebase, don't generate rules",
    )

    parser.add_argument(
        "--format",
        "-f",
        choices=["text", "json"],
        default="text",
        help="Output format for --analyze-only (default: text)",
    )

    parser.add_argument(
        "--include",
        help="Only include these rule categories (comma-separated)",
    )

    parser.add_argument(
        "--exclude",
        help="Exclude these rule categories (comma-separated)",
    )

    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Show detailed analysis information",
    )

    parser.add_argument(
        "--version",
        "-V",
        action="version",
        version=f"rulegen {__version__}",
    )

    return parser


def _print_profile_text(profile: "CodebaseProfile") -> None:
    """Print profile in human-readable text format."""
    from rulegen.models import CodebaseProfile

    print("=== Codebase Analysis ===\n")

    if profile.languages:
        print("Languages:")
        for lang in profile.languages:
            print(f"  {lang.name}: {lang.percentage}% ({lang.file_count} files)")

    if profile.frameworks:
        print("\nFrameworks:")
        for fw in profile.frameworks:
            version = f" v{fw.version}" if fw.version else ""
            print(f"  {fw.name}{version} ({fw.language})")

    if profile.package_manager:
        print(f"\nPackage Manager: {profile.package_manager}")

    if profile.test_framework:
        print(f"Test Framework: {profile.test_framework}")

    if profile.linters:
        print(f"Linters: {', '.join(profile.linters)}")

    if profile.formatters:
        print(f"Formatters: {', '.join(profile.formatters)}")

    if profile.ci_system:
        print(f"CI/CD: {profile.ci_system}")

    if profile.monorepo:
        print("Structure: Monorepo")

    print(f"\nDirectory stats:")
    print(f"  Files: {profile.structure.total_files}")
    print(f"  Directories: {profile.structure.total_dirs}")
    print(f"  Max depth: {profile.structure.depth}")

    if profile.structure.source_dirs:
        print(f"  Source dirs: {', '.join(profile.structure.source_dirs)}")
    if profile.structure.test_dirs:
        print(f"  Test dirs: {', '.join(profile.structure.test_dirs)}")

    conv = profile.conventions
    if any(
        [
            conv.naming_style,
            conv.indent_style,
            conv.docstring_style,
            conv.type_annotations,
        ]
    ):
        print("\nConventions:")
        if conv.naming_style:
            print(f"  Naming: {conv.naming_style}")
        if conv.indent_style:
            size = f" ({conv.indent_size})" if conv.indent_size else ""
            print(f"  Indent: {conv.indent_style}{size}")
        if conv.docstring_style:
            print(f"  Docstrings: {conv.docstring_style}")
        if conv.type_annotations:
            print("  Type annotations: yes")
        if conv.strict_mode:
            print("  Strict mode: yes")


def _profile_to_dict(profile: "CodebaseProfile") -> dict:
    """Convert profile to a JSON-serializable dict."""
    return {
        "root_path": str(profile.root_path),
        "languages": [
            {
                "name": l.name,
                "percentage": l.percentage,
                "file_count": l.file_count,
                "extensions": l.extensions,
            }
            for l in profile.languages
        ],
        "frameworks": [
            {
                "name": f.name,
                "language": f.language,
                "version": f.version,
                "evidence": f.evidence,
            }
            for f in profile.frameworks
        ],
        "test_framework": profile.test_framework,
        "package_manager": profile.package_manager,
        "linters": profile.linters,
        "formatters": profile.formatters,
        "ci_system": profile.ci_system,
        "monorepo": profile.monorepo,
        "structure": {
            "source_dirs": profile.structure.source_dirs,
            "test_dirs": profile.structure.test_dirs,
            "doc_dirs": profile.structure.doc_dirs,
            "total_files": profile.structure.total_files,
            "total_dirs": profile.structure.total_dirs,
            "depth": profile.structure.depth,
        },
        "conventions": {
            "naming_style": profile.conventions.naming_style,
            "indent_style": profile.conventions.indent_style,
            "indent_size": profile.conventions.indent_size,
            "line_ending": profile.conventions.line_ending,
            "docstring_style": profile.conventions.docstring_style,
            "type_annotations": profile.conventions.type_annotations,
            "strict_mode": profile.conventions.strict_mode,
            "max_line_length": profile.conventions.max_line_length,
        },
    }


def run(args: argparse.Namespace) -> int:
    """Execute the rulegen command.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    root = Path(args.path).resolve()
    if not root.is_dir():
        print(f"Error: Not a directory: {root}", file=sys.stderr)
        return 1

    # Analyze
    pipeline = AnalysisPipeline()
    try:
        profile = pipeline.analyze(root)
    except Exception as e:
        print(f"Error during analysis: {e}", file=sys.stderr)
        return 1

    if args.verbose:
        _print_profile_text(profile)
        print()

    # Analyze-only mode
    if args.analyze_only:
        if args.format == "json":
            print(json.dumps(_profile_to_dict(profile), indent=2))
        else:
            _print_profile_text(profile)
        return 0

    # Parse platforms
    try:
        platforms = _parse_platforms(args.platform)
    except argparse.ArgumentTypeError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    # Parse category filters
    include_cats = None
    exclude_cats = None
    try:
        if args.include:
            include_cats = _parse_categories(args.include)
        if args.exclude:
            exclude_cats = _parse_categories(args.exclude)
    except argparse.ArgumentTypeError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    # Generate for each platform
    for platform in platforms:
        ruleset = generate_rules(profile, platform)

        # Apply category filters
        if include_cats or exclude_cats:
            ruleset = ruleset.filter_categories(include_cats, exclude_cats)

        generator_cls = PLATFORM_GENERATORS[platform]
        generator = generator_cls()
        content = generator.generate(ruleset)

        # Determine output path
        if args.output and len(platforms) == 1:
            output_path = Path(args.output)
        else:
            output_path = root / generator.filename()

        if args.dry_run:
            print(f"=== {generator.filename()} ({platform.value}) ===")
            print(content)
            print(f"Would write to: {output_path}")
            print()
        else:
            try:
                output_path.parent.mkdir(parents=True, exist_ok=True)
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(content)
                rule_count = len(ruleset.rules)
                print(
                    f"Generated {generator.filename()} "
                    f"({rule_count} rules) -> {output_path}"
                )
            except OSError as e:
                print(f"Error writing {output_path}: {e}", file=sys.stderr)
                return 1

    return 0


def main() -> None:
    """Main entry point."""
    parser = build_parser()
    args = parser.parse_args()
    sys.exit(run(args))
