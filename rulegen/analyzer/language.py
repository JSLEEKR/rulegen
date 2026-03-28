"""Language detection analyzer."""

from __future__ import annotations

from pathlib import Path

from rulegen.analyzer.base import BaseAnalyzer
from rulegen.models import CodebaseProfile, LanguageInfo
from rulegen.scanner import scan_directory

# Extension to language mapping
EXTENSION_MAP: dict[str, str] = {
    ".py": "Python",
    ".pyi": "Python",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".go": "Go",
    ".rs": "Rust",
    ".java": "Java",
    ".kt": "Kotlin",
    ".kts": "Kotlin",
    ".rb": "Ruby",
    ".php": "PHP",
    ".cs": "C#",
    ".fs": "F#",
    ".swift": "Swift",
    ".c": "C",
    ".h": "C",
    ".cpp": "C++",
    ".cc": "C++",
    ".cxx": "C++",
    ".hpp": "C++",
    ".scala": "Scala",
    ".ex": "Elixir",
    ".exs": "Elixir",
    ".erl": "Erlang",
    ".hs": "Haskell",
    ".lua": "Lua",
    ".r": "R",
    ".R": "R",
    ".dart": "Dart",
    ".zig": "Zig",
    ".v": "V",
    ".nim": "Nim",
    ".cr": "Crystal",
    ".sh": "Shell",
    ".bash": "Shell",
    ".zsh": "Shell",
    ".sql": "SQL",
    ".vue": "Vue",
    ".svelte": "Svelte",
}

# Extensions to group under a parent language
EXTENSION_GROUPS: dict[str, list[str]] = {
    "Python": [".py", ".pyi"],
    "TypeScript": [".ts", ".tsx"],
    "JavaScript": [".js", ".jsx", ".mjs", ".cjs"],
    "Go": [".go"],
    "Rust": [".rs"],
    "Java": [".java"],
    "C++": [".cpp", ".cc", ".cxx", ".hpp"],
    "C": [".c", ".h"],
    "C#": [".cs"],
    "Ruby": [".rb"],
    "Shell": [".sh", ".bash", ".zsh"],
}


class LanguageAnalyzer(BaseAnalyzer):
    """Detect programming languages used in the codebase."""

    def analyze(self, root: Path, profile: CodebaseProfile) -> None:
        """Scan files and detect languages by extension."""
        lang_counts: dict[str, int] = {}
        lang_extensions: dict[str, set[str]] = {}

        for file_path in scan_directory(root, max_depth=10):
            ext = file_path.suffix.lower()
            if ext in EXTENSION_MAP:
                lang = EXTENSION_MAP[ext]
                lang_counts[lang] = lang_counts.get(lang, 0) + 1
                if lang not in lang_extensions:
                    lang_extensions[lang] = set()
                lang_extensions[lang].add(ext)

        total = sum(lang_counts.values())
        if total == 0:
            return

        languages: list[LanguageInfo] = []
        for lang, count in sorted(
            lang_counts.items(), key=lambda x: x[1], reverse=True
        ):
            pct = (count / total) * 100
            languages.append(
                LanguageInfo(
                    name=lang,
                    percentage=round(pct, 1),
                    file_count=count,
                    extensions=sorted(lang_extensions.get(lang, set())),
                )
            )

        profile.languages = languages
