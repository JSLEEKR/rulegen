"""Dependency and package manager analyzer."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Optional

from rulegen.analyzer.base import BaseAnalyzer
from rulegen.models import CodebaseProfile, FrameworkInfo


# Framework detection patterns per manifest file
PYTHON_FRAMEWORKS = {
    "fastapi": ("FastAPI", "Python"),
    "flask": ("Flask", "Python"),
    "django": ("Django", "Python"),
    "starlette": ("Starlette", "Python"),
    "tornado": ("Tornado", "Python"),
    "aiohttp": ("aiohttp", "Python"),
    "sanic": ("Sanic", "Python"),
    "bottle": ("Bottle", "Python"),
    "celery": ("Celery", "Python"),
    "sqlalchemy": ("SQLAlchemy", "Python"),
    "pydantic": ("Pydantic", "Python"),
    "typer": ("Typer", "Python"),
    "click": ("Click", "Python"),
    "rich": ("Rich", "Python"),
    "pytest": ("pytest", "Python"),
    "httpx": ("HTTPX", "Python"),
    "requests": ("Requests", "Python"),
}

JS_FRAMEWORKS = {
    "react": ("React", "JavaScript"),
    "next": ("Next.js", "JavaScript"),
    "vue": ("Vue", "JavaScript"),
    "nuxt": ("Nuxt", "JavaScript"),
    "svelte": ("Svelte", "JavaScript"),
    "express": ("Express", "JavaScript"),
    "fastify": ("Fastify", "JavaScript"),
    "nest": ("NestJS", "TypeScript"),
    "@nestjs/core": ("NestJS", "TypeScript"),
    "hono": ("Hono", "JavaScript"),
    "elysia": ("Elysia", "TypeScript"),
    "jest": ("Jest", "JavaScript"),
    "vitest": ("Vitest", "JavaScript"),
    "mocha": ("Mocha", "JavaScript"),
    "tailwindcss": ("Tailwind CSS", "CSS"),
    "prisma": ("Prisma", "TypeScript"),
    "drizzle-orm": ("Drizzle", "TypeScript"),
    "zod": ("Zod", "TypeScript"),
}

GO_FRAMEWORKS = {
    "github.com/gin-gonic/gin": ("Gin", "Go"),
    "github.com/labstack/echo": ("Echo", "Go"),
    "github.com/gofiber/fiber": ("Fiber", "Go"),
    "github.com/gorilla/mux": ("Gorilla Mux", "Go"),
    "github.com/go-chi/chi": ("Chi", "Go"),
    "gorm.io/gorm": ("GORM", "Go"),
    "github.com/spf13/cobra": ("Cobra", "Go"),
    "github.com/spf13/viper": ("Viper", "Go"),
    "github.com/stretchr/testify": ("Testify", "Go"),
}

RUST_FRAMEWORKS = {
    "actix-web": ("Actix Web", "Rust"),
    "axum": ("Axum", "Rust"),
    "rocket": ("Rocket", "Rust"),
    "tokio": ("Tokio", "Rust"),
    "serde": ("Serde", "Rust"),
    "clap": ("Clap", "Rust"),
}


def _parse_package_json(path: Path) -> tuple[list[FrameworkInfo], Optional[str]]:
    """Parse package.json for frameworks and package manager."""
    frameworks: list[FrameworkInfo] = []
    pkg_manager: Optional[str] = None

    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return frameworks, pkg_manager

    # Detect package manager
    if (path.parent / "pnpm-lock.yaml").is_file():
        pkg_manager = "pnpm"
    elif (path.parent / "yarn.lock").is_file():
        pkg_manager = "yarn"
    elif (path.parent / "bun.lockb").is_file():
        pkg_manager = "bun"
    elif (path.parent / "package-lock.json").is_file():
        pkg_manager = "npm"
    else:
        pkg_manager = "npm"

    # Check dependencies and devDependencies
    all_deps: dict[str, str] = {}
    all_deps.update(data.get("dependencies", {}))
    all_deps.update(data.get("devDependencies", {}))

    for dep_name, version in all_deps.items():
        if dep_name in JS_FRAMEWORKS:
            fw_name, fw_lang = JS_FRAMEWORKS[dep_name]
            frameworks.append(
                FrameworkInfo(
                    name=fw_name,
                    language=fw_lang,
                    version=version.lstrip("^~>=<"),
                    evidence=f"package.json: {dep_name}",
                )
            )

    return frameworks, pkg_manager


def _parse_pyproject_toml(path: Path) -> tuple[list[FrameworkInfo], Optional[str]]:
    """Parse pyproject.toml for frameworks."""
    frameworks: list[FrameworkInfo] = []
    pkg_manager: Optional[str] = None

    try:
        with open(path, encoding="utf-8") as f:
            content = f.read()
    except (OSError, UnicodeDecodeError):
        return frameworks, pkg_manager

    # Simple TOML parsing for dependencies
    # Look for dependencies list
    deps_section = False
    for line in content.split("\n"):
        line = line.strip()
        if line in (
            "[project.dependencies]",
            "[tool.poetry.dependencies]",
        ):
            deps_section = True
            continue
        if line.startswith("[") and deps_section:
            deps_section = False
            continue

        # Check in dependencies array
        if "dependencies" in line and "=" in line:
            # Inline list: dependencies = ["fastapi>=0.100", ...]
            matches = re.findall(r'"([^"]+)"', line)
            for match in matches:
                dep_name = re.split(r"[><=!~\[]", match)[0].strip().lower()
                if dep_name in PYTHON_FRAMEWORKS:
                    fw_name, fw_lang = PYTHON_FRAMEWORKS[dep_name]
                    frameworks.append(
                        FrameworkInfo(
                            name=fw_name,
                            language=fw_lang,
                            evidence=f"pyproject.toml: {dep_name}",
                        )
                    )

    # Detect package manager
    if "tool.poetry" in content:
        pkg_manager = "poetry"
    elif (path.parent / "Pipfile").is_file():
        pkg_manager = "pipenv"
    else:
        pkg_manager = "pip"

    return frameworks, pkg_manager


def _parse_requirements_txt(path: Path) -> list[FrameworkInfo]:
    """Parse requirements.txt for frameworks."""
    frameworks: list[FrameworkInfo] = []

    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or line.startswith("-"):
                    continue
                dep_name = re.split(r"[><=!~\[]", line)[0].strip().lower()
                if dep_name in PYTHON_FRAMEWORKS:
                    fw_name, fw_lang = PYTHON_FRAMEWORKS[dep_name]
                    version_match = re.search(r"[><=!~]+(.+)", line)
                    version = version_match.group(1).strip() if version_match else None
                    frameworks.append(
                        FrameworkInfo(
                            name=fw_name,
                            language=fw_lang,
                            version=version,
                            evidence=f"requirements.txt: {dep_name}",
                        )
                    )
    except (OSError, UnicodeDecodeError):
        pass

    return frameworks


def _parse_go_mod(path: Path) -> tuple[list[FrameworkInfo], Optional[str]]:
    """Parse go.mod for frameworks."""
    frameworks: list[FrameworkInfo] = []

    try:
        with open(path, encoding="utf-8") as f:
            content = f.read()
    except (OSError, UnicodeDecodeError):
        return frameworks, "go"

    for module_path, (fw_name, fw_lang) in GO_FRAMEWORKS.items():
        if module_path in content:
            # Try to extract version
            pattern = rf"{re.escape(module_path)}\s+(v[\d.]+)"
            match = re.search(pattern, content)
            version = match.group(1) if match else None
            frameworks.append(
                FrameworkInfo(
                    name=fw_name,
                    language=fw_lang,
                    version=version,
                    evidence=f"go.mod: {module_path}",
                )
            )

    return frameworks, "go"


def _parse_cargo_toml(path: Path) -> tuple[list[FrameworkInfo], Optional[str]]:
    """Parse Cargo.toml for frameworks."""
    frameworks: list[FrameworkInfo] = []

    try:
        with open(path, encoding="utf-8") as f:
            content = f.read()
    except (OSError, UnicodeDecodeError):
        return frameworks, "cargo"

    for crate_name, (fw_name, fw_lang) in RUST_FRAMEWORKS.items():
        if crate_name in content:
            frameworks.append(
                FrameworkInfo(
                    name=fw_name,
                    language=fw_lang,
                    evidence=f"Cargo.toml: {crate_name}",
                )
            )

    return frameworks, "cargo"


class DependencyAnalyzer(BaseAnalyzer):
    """Analyze dependencies and detect frameworks."""

    def analyze(self, root: Path, profile: CodebaseProfile) -> None:
        """Detect frameworks and package manager from manifest files."""
        root = root.resolve()
        frameworks: list[FrameworkInfo] = []
        seen_frameworks: set[str] = set()

        # package.json (JS/TS)
        pkg_json = root / "package.json"
        if pkg_json.is_file():
            fws, pm = _parse_package_json(pkg_json)
            for fw in fws:
                if fw.name not in seen_frameworks:
                    frameworks.append(fw)
                    seen_frameworks.add(fw.name)
            if pm and not profile.package_manager:
                profile.package_manager = pm

        # pyproject.toml (Python)
        pyproject = root / "pyproject.toml"
        if pyproject.is_file():
            fws, pm = _parse_pyproject_toml(pyproject)
            for fw in fws:
                if fw.name not in seen_frameworks:
                    frameworks.append(fw)
                    seen_frameworks.add(fw.name)
            if pm and not profile.package_manager:
                profile.package_manager = pm

        # requirements.txt (Python)
        reqs = root / "requirements.txt"
        if reqs.is_file():
            fws = _parse_requirements_txt(reqs)
            for fw in fws:
                if fw.name not in seen_frameworks:
                    frameworks.append(fw)
                    seen_frameworks.add(fw.name)
            if not profile.package_manager:
                profile.package_manager = "pip"

        # setup.py (Python legacy)
        setup_py = root / "setup.py"
        if setup_py.is_file() and not profile.package_manager:
            profile.package_manager = "pip"

        # go.mod (Go)
        go_mod = root / "go.mod"
        if go_mod.is_file():
            fws, pm = _parse_go_mod(go_mod)
            for fw in fws:
                if fw.name not in seen_frameworks:
                    frameworks.append(fw)
                    seen_frameworks.add(fw.name)
            if pm and not profile.package_manager:
                profile.package_manager = pm

        # Cargo.toml (Rust)
        cargo = root / "Cargo.toml"
        if cargo.is_file():
            fws, pm = _parse_cargo_toml(cargo)
            for fw in fws:
                if fw.name not in seen_frameworks:
                    frameworks.append(fw)
                    seen_frameworks.add(fw.name)
            if pm and not profile.package_manager:
                profile.package_manager = pm

        profile.frameworks = frameworks
