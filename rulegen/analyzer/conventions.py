"""Code convention detection analyzer."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

from rulegen.analyzer.base import BaseAnalyzer
from rulegen.models import CodebaseProfile, ConventionSet
from rulegen.scanner import scan_directory


def _detect_naming_style(names: list[str]) -> Optional[str]:
    """Detect the dominant naming convention from identifiers."""
    if not names:
        return None

    snake = 0
    camel = 0
    pascal = 0
    kebab = 0

    for name in names:
        if not name:
            continue
        if "_" in name and name == name.lower():
            snake += 1
        elif name[0].islower() and any(c.isupper() for c in name[1:]):
            camel += 1
        elif name[0].isupper() and any(c.isupper() for c in name[1:]):
            pascal += 1
        elif "-" in name:
            kebab += 1

    counts = {
        "snake_case": snake,
        "camelCase": camel,
        "PascalCase": pascal,
        "kebab-case": kebab,
    }

    if max(counts.values()) == 0:
        return None

    return max(counts, key=lambda k: counts[k])


def _detect_indent(lines: list[str]) -> tuple[Optional[str], Optional[int]]:
    """Detect indentation style and size."""
    space_counts: dict[int, int] = {}
    tab_count = 0
    space_count = 0

    for line in lines:
        if not line or not line[0] in (" ", "\t"):
            continue
        if line[0] == "\t":
            tab_count += 1
        else:
            spaces = len(line) - len(line.lstrip(" "))
            if spaces > 0:
                space_count += 1
                space_counts[spaces] = space_counts.get(spaces, 0) + 1

    if tab_count > space_count:
        return "tabs", None

    if not space_counts:
        return None, None

    # Find the GCD of space indents to determine size
    common_sizes = {2: 0, 4: 0, 8: 0}
    for size, count in space_counts.items():
        for cs in common_sizes:
            if size % cs == 0:
                common_sizes[cs] += count

    if not any(common_sizes.values()):
        return "spaces", 4

    # When scores are tied (e.g., 4-space code scores equally for 2 and 4),
    # prefer the larger indent size since smaller sizes are always divisors
    max_score = max(common_sizes.values())
    candidates = [s for s, c in common_sizes.items() if c == max_score]
    indent_size = max(candidates)
    return "spaces", indent_size


def _detect_docstring_style(content: str) -> Optional[str]:
    """Detect Python docstring style."""
    google_pattern = re.compile(r'""".*?\n\s+(Args|Returns|Raises|Yields):', re.DOTALL)
    numpy_pattern = re.compile(
        r'""".*?\n\s+(Parameters|Returns)\s*\n\s+[-]+', re.DOTALL
    )
    sphinx_pattern = re.compile(r'""".*?:param\s+\w+:', re.DOTALL)

    google_count = len(google_pattern.findall(content))
    numpy_count = len(numpy_pattern.findall(content))
    sphinx_count = len(sphinx_pattern.findall(content))

    counts = {
        "google": google_count,
        "numpy": numpy_count,
        "sphinx": sphinx_count,
    }

    if max(counts.values()) == 0:
        return None

    return max(counts, key=lambda k: counts[k])


def _detect_type_annotations(content: str, language: str) -> bool:
    """Detect if type annotations are used."""
    if language == "Python":
        # Check for function annotations
        pattern = re.compile(r"def\s+\w+\(.*?:.*?\)")
        return bool(pattern.search(content))
    elif language == "TypeScript":
        # TypeScript always has types
        return True
    elif language == "Go":
        # Go always has types
        return True
    return False


class ConventionAnalyzer(BaseAnalyzer):
    """Detect coding conventions in the codebase."""

    def analyze(self, root: Path, profile: CodebaseProfile) -> None:
        """Analyze coding conventions from source files."""
        conventions = ConventionSet()

        # Determine file extensions to scan based on languages
        extensions = set()
        for lang in profile.languages:
            extensions.update(lang.extensions)

        if not extensions:
            extensions = {".py", ".ts", ".js", ".go", ".rs"}

        all_names: list[str] = []
        all_lines: list[str] = []
        all_content = ""
        files_read = 0
        max_files = 50  # Sample up to 50 files

        for file_path in scan_directory(root, max_depth=8):
            if file_path.suffix.lower() not in extensions:
                continue
            if files_read >= max_files:
                break

            full_path = root / file_path
            try:
                with open(full_path, encoding="utf-8") as f:
                    content = f.read()
            except (OSError, UnicodeDecodeError):
                continue

            files_read += 1
            lines = content.split("\n")
            all_lines.extend(lines[:100])  # Sample first 100 lines per file
            all_content += content[:5000]  # Sample first 5000 chars per file

            # Extract function/variable names
            # Python: def func_name, class ClassName
            # JS/TS: function funcName, const varName
            # Go: func FuncName, type TypeName
            py_funcs = re.findall(r"def\s+(\w+)", content)
            py_classes = re.findall(r"class\s+(\w+)", content)
            js_funcs = re.findall(r"(?:function|const|let|var)\s+(\w+)", content)
            go_funcs = re.findall(r"func\s+(\w+)", content)

            all_names.extend(py_funcs)
            all_names.extend(py_classes)
            all_names.extend(js_funcs)
            all_names.extend(go_funcs)

        # Detect naming style
        conventions.naming_style = _detect_naming_style(all_names)

        # Detect indentation
        indent_style, indent_size = _detect_indent(all_lines)
        conventions.indent_style = indent_style
        conventions.indent_size = indent_size

        # Detect docstring style (Python)
        primary_lang = profile.primary_language
        if primary_lang == "Python":
            conventions.docstring_style = _detect_docstring_style(all_content)

        # Detect type annotations
        if primary_lang:
            conventions.type_annotations = _detect_type_annotations(
                all_content, primary_lang
            )

        # Detect line endings
        if "\r\n" in all_content:
            conventions.line_ending = "crlf"
        elif "\n" in all_content:
            conventions.line_ending = "lf"

        # Detect strict mode (TypeScript)
        if primary_lang == "TypeScript":
            tsconfig = root / "tsconfig.json"
            if tsconfig.is_file():
                try:
                    with open(tsconfig, encoding="utf-8") as f:
                        ts_content = f.read()
                    if '"strict": true' in ts_content or '"strict":true' in ts_content:
                        conventions.strict_mode = True
                except (OSError, UnicodeDecodeError):
                    pass

        # Detect max line length from config
        editorconfig = root / ".editorconfig"
        if editorconfig.is_file():
            try:
                with open(editorconfig, encoding="utf-8") as f:
                    ec_content = f.read()
                match = re.search(r"max_line_length\s*=\s*(\d+)", ec_content)
                if match:
                    conventions.max_line_length = int(match.group(1))
            except (OSError, UnicodeDecodeError):
                pass

        profile.conventions = conventions
