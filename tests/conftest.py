"""Shared test fixtures for rulegen."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest


@pytest.fixture
def tmp_project(tmp_path: Path) -> Path:
    """Create a minimal temporary project directory."""
    return tmp_path


@pytest.fixture
def python_project(tmp_path: Path) -> Path:
    """Create a Python project fixture."""
    root = tmp_path / "pyproject"
    root.mkdir()

    # pyproject.toml
    (root / "pyproject.toml").write_text(
        '[project]\nname = "myapp"\nversion = "1.0.0"\n'
        'dependencies = ["fastapi>=0.100", "pydantic>=2.0"]\n\n'
        "[tool.pytest.ini_options]\ntestpaths = [\"tests\"]\n\n"
        "[tool.ruff]\nline-length = 88\n\n"
        "[tool.black]\nline-length = 88\n",
        encoding="utf-8",
    )

    # Source files
    src = root / "src"
    src.mkdir()
    (src / "__init__.py").write_text("", encoding="utf-8")
    (src / "main.py").write_text(
        'from fastapi import FastAPI\n\napp = FastAPI()\n\n\n'
        'def get_user_name(user_id: int) -> str:\n'
        '    """Get user name by ID.\n\n'
        '    Args:\n        user_id: The user ID.\n\n'
        '    Returns:\n        The user name.\n    """\n'
        '    return f"user_{user_id}"\n\n\n'
        'def calculate_total_price(items: list) -> float:\n'
        '    """Calculate total price.\n\n'
        '    Args:\n        items: List of items.\n\n'
        '    Returns:\n        Total price.\n    """\n'
        '    return sum(i.price for i in items)\n',
        encoding="utf-8",
    )
    (src / "models.py").write_text(
        "from pydantic import BaseModel\n\n\n"
        "class UserModel(BaseModel):\n"
        "    name: str\n"
        "    email: str\n"
        "    age: int = 0\n",
        encoding="utf-8",
    )

    # Tests
    tests = root / "tests"
    tests.mkdir()
    (tests / "__init__.py").write_text("", encoding="utf-8")
    (tests / "test_main.py").write_text(
        "def test_get_user_name():\n    assert True\n",
        encoding="utf-8",
    )

    # Requirements
    (root / "requirements.txt").write_text(
        "fastapi>=0.100\npydantic>=2.0\nuvicorn>=0.20\n",
        encoding="utf-8",
    )

    return root


@pytest.fixture
def typescript_project(tmp_path: Path) -> Path:
    """Create a TypeScript project fixture."""
    root = tmp_path / "tsproject"
    root.mkdir()

    # package.json
    pkg = {
        "name": "myapp",
        "version": "1.0.0",
        "dependencies": {
            "next": "^14.0.0",
            "react": "^18.0.0",
            "zod": "^3.22.0",
        },
        "devDependencies": {
            "typescript": "^5.3.0",
            "jest": "^29.7.0",
            "@types/react": "^18.0.0",
            "eslint": "^8.50.0",
            "prettier": "^3.1.0",
        },
    }
    (root / "package.json").write_text(
        json.dumps(pkg, indent=2), encoding="utf-8"
    )

    # tsconfig.json
    tsconfig = {
        "compilerOptions": {
            "target": "ES2022",
            "module": "ESNext",
            "strict": True,
            "esModuleInterop": True,
            "jsx": "react-jsx",
        }
    }
    (root / "tsconfig.json").write_text(
        json.dumps(tsconfig, indent=2), encoding="utf-8"
    )

    # Source files
    src = root / "src"
    src.mkdir()
    (src / "index.ts").write_text(
        'export function getUserName(userId: number): string {\n'
        '  return `user_${userId}`;\n'
        '}\n\n'
        'export const calculateTotalPrice = (items: Item[]): number => {\n'
        '  return items.reduce((sum, item) => sum + item.price, 0);\n'
        '};\n',
        encoding="utf-8",
    )

    # Test files
    (src / "index.test.ts").write_text(
        "describe('getUserName', () => {\n"
        "  it('should return user name', () => {\n"
        "    expect(true).toBe(true);\n"
        "  });\n"
        "});\n",
        encoding="utf-8",
    )

    # Configs
    (root / ".eslintrc.json").write_text('{"extends": "next"}', encoding="utf-8")
    (root / ".prettierrc").write_text('{"semi": true}', encoding="utf-8")

    # CI
    github = root / ".github" / "workflows"
    github.mkdir(parents=True)
    (github / "ci.yml").write_text(
        "name: CI\non: push\njobs:\n  test:\n    runs-on: ubuntu-latest\n",
        encoding="utf-8",
    )

    return root


@pytest.fixture
def go_project(tmp_path: Path) -> Path:
    """Create a Go project fixture."""
    root = tmp_path / "goproject"
    root.mkdir()

    # go.mod
    (root / "go.mod").write_text(
        "module github.com/example/myapp\n\ngo 1.21\n\n"
        "require (\n"
        "\tgithub.com/gin-gonic/gin v1.9.1\n"
        "\tgithub.com/stretchr/testify v1.8.4\n"
        ")\n",
        encoding="utf-8",
    )

    # Source files
    cmd = root / "cmd"
    cmd.mkdir()
    (cmd / "main.go").write_text(
        'package main\n\nimport "fmt"\n\n'
        "func main() {\n\tfmt.Println(\"hello\")\n}\n",
        encoding="utf-8",
    )

    internal = root / "internal"
    internal.mkdir()
    (internal / "handler.go").write_text(
        'package internal\n\n'
        'func GetUserName(userID int) string {\n'
        '\treturn fmt.Sprintf("user_%d", userID)\n'
        '}\n',
        encoding="utf-8",
    )

    # Test files
    (internal / "handler_test.go").write_text(
        'package internal\n\nimport "testing"\n\n'
        'func TestGetUserName(t *testing.T) {\n'
        '\tresult := GetUserName(1)\n'
        '\tif result != "user_1" {\n'
        '\t\tt.Errorf("expected user_1, got %s", result)\n'
        '\t}\n'
        '}\n',
        encoding="utf-8",
    )

    # CI
    github = root / ".github" / "workflows"
    github.mkdir(parents=True)
    (github / "ci.yml").write_text(
        "name: CI\non: push\njobs:\n  test:\n    runs-on: ubuntu-latest\n",
        encoding="utf-8",
    )

    return root


@pytest.fixture
def monorepo_project(tmp_path: Path) -> Path:
    """Create a monorepo project fixture."""
    root = tmp_path / "monorepo"
    root.mkdir()

    # Root package.json with workspaces
    pkg = {
        "name": "monorepo",
        "private": True,
        "workspaces": ["packages/*"],
    }
    (root / "package.json").write_text(
        json.dumps(pkg, indent=2), encoding="utf-8"
    )

    # Sub-packages
    packages = root / "packages"
    packages.mkdir()

    web = packages / "web"
    web.mkdir()
    (web / "package.json").write_text(
        json.dumps({"name": "@mono/web", "version": "1.0.0"}, indent=2),
        encoding="utf-8",
    )
    web_src = web / "src"
    web_src.mkdir()
    (web_src / "index.ts").write_text(
        "export const hello = () => 'hello';\n", encoding="utf-8"
    )

    api = packages / "api"
    api.mkdir()
    (api / "package.json").write_text(
        json.dumps({"name": "@mono/api", "version": "1.0.0"}, indent=2),
        encoding="utf-8",
    )
    api_src = api / "src"
    api_src.mkdir()
    (api_src / "index.ts").write_text(
        "export const serve = () => 'serving';\n", encoding="utf-8"
    )

    return root


@pytest.fixture
def empty_project(tmp_path: Path) -> Path:
    """Create an empty project directory."""
    root = tmp_path / "empty"
    root.mkdir()
    return root


@pytest.fixture
def mixed_project(tmp_path: Path) -> Path:
    """Create a project with multiple languages."""
    root = tmp_path / "mixed"
    root.mkdir()

    # Python files
    (root / "app.py").write_text(
        "def hello():\n    return 'hello'\n", encoding="utf-8"
    )
    (root / "utils.py").write_text(
        "def add(a, b):\n    return a + b\n", encoding="utf-8"
    )

    # JavaScript files
    (root / "index.js").write_text(
        "const hello = () => 'hello';\n", encoding="utf-8"
    )

    # Shell script
    (root / "deploy.sh").write_text(
        "#!/bin/bash\necho 'deploying'\n", encoding="utf-8"
    )

    return root
