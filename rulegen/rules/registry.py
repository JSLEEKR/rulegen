"""Rule registry - generates rules from a CodebaseProfile."""

from __future__ import annotations

from rulegen.models import (
    CodebaseProfile,
    Rule,
    RuleCategory,
    RulePriority,
    RuleSet,
    Platform,
)


def generate_style_rules(profile: CodebaseProfile) -> list[Rule]:
    """Generate code style rules from the profile."""
    rules: list[Rule] = []
    conv = profile.conventions

    # Naming convention
    if conv.naming_style:
        rules.append(
            Rule(
                category=RuleCategory.STYLE,
                title=f"Use {conv.naming_style} naming convention",
                description=f"This codebase uses {conv.naming_style} for identifiers. "
                "Follow this convention for all new code.",
                priority=RulePriority.MUST,
                source="convention analysis",
            )
        )

    # Indentation
    if conv.indent_style:
        indent_desc = conv.indent_style
        if conv.indent_size:
            indent_desc = f"{conv.indent_size}-space"
        rules.append(
            Rule(
                category=RuleCategory.STYLE,
                title=f"Use {indent_desc} indentation",
                description=f"This project uses {indent_desc} indentation. "
                "Maintain consistent indentation in all files.",
                priority=RulePriority.MUST,
                source="convention analysis",
            )
        )

    # Line endings
    if conv.line_ending:
        ending_name = "LF (Unix)" if conv.line_ending == "lf" else "CRLF (Windows)"
        rules.append(
            Rule(
                category=RuleCategory.STYLE,
                title=f"Use {ending_name} line endings",
                description=f"This project uses {ending_name} line endings.",
                priority=RulePriority.SHOULD,
                source="convention analysis",
            )
        )

    # Type annotations
    if conv.type_annotations:
        lang = profile.primary_language or "this language"
        rules.append(
            Rule(
                category=RuleCategory.STYLE,
                title="Use type annotations",
                description=f"This codebase uses type annotations in {lang}. "
                "Add type annotations to all new functions and variables.",
                priority=RulePriority.SHOULD,
                source="convention analysis",
            )
        )

    # Docstring style
    if conv.docstring_style:
        rules.append(
            Rule(
                category=RuleCategory.STYLE,
                title=f"Use {conv.docstring_style}-style docstrings",
                description=f"Follow the {conv.docstring_style} docstring convention "
                "for all public functions and classes.",
                priority=RulePriority.SHOULD,
                source="convention analysis",
            )
        )

    # Max line length
    if conv.max_line_length:
        rules.append(
            Rule(
                category=RuleCategory.STYLE,
                title=f"Maximum line length: {conv.max_line_length}",
                description=f"Keep lines under {conv.max_line_length} characters.",
                priority=RulePriority.SHOULD,
                source="editorconfig",
            )
        )

    # Strict mode (TypeScript)
    if conv.strict_mode:
        rules.append(
            Rule(
                category=RuleCategory.STYLE,
                title="TypeScript strict mode enabled",
                description="This project uses TypeScript strict mode. "
                "Do not use `any` type. Handle all possible null/undefined values.",
                priority=RulePriority.MUST,
                source="tsconfig.json",
            )
        )

    # Linter-specific rules
    for linter in profile.linters:
        rules.append(
            Rule(
                category=RuleCategory.STYLE,
                title=f"Code must pass {linter}",
                description=f"All code must pass {linter} checks. "
                f"Run the {linter} command before committing.",
                priority=RulePriority.MUST,
                source=f"{linter} config detected",
            )
        )

    # Formatter-specific rules
    for formatter in profile.formatters:
        rules.append(
            Rule(
                category=RuleCategory.STYLE,
                title=f"Format code with {formatter}",
                description=f"Use {formatter} to format all code. "
                f"Run {formatter} before committing.",
                priority=RulePriority.MUST,
                source=f"{formatter} config detected",
            )
        )

    return rules


def generate_architecture_rules(profile: CodebaseProfile) -> list[Rule]:
    """Generate architecture rules from the profile."""
    rules: list[Rule] = []
    struct = profile.structure

    # Source directory structure
    if struct.source_dirs:
        dirs = ", ".join(struct.source_dirs)
        rules.append(
            Rule(
                category=RuleCategory.ARCHITECTURE,
                title="Follow existing directory structure",
                description=f"Source code is organized in: {dirs}. "
                "Place new source files in the appropriate existing directory.",
                priority=RulePriority.MUST,
                source="structure analysis",
            )
        )

    # Monorepo
    if profile.monorepo:
        rules.append(
            Rule(
                category=RuleCategory.ARCHITECTURE,
                title="Monorepo: respect package boundaries",
                description="This is a monorepo. Each package/workspace should be "
                "self-contained. Do not create cross-package imports without "
                "declaring explicit dependencies.",
                priority=RulePriority.MUST,
                source="monorepo detection",
            )
        )

    # Language-specific architecture
    primary = profile.primary_language
    if primary == "Python":
        rules.append(
            Rule(
                category=RuleCategory.ARCHITECTURE,
                title="Python package structure",
                description="Use proper Python package structure with __init__.py files. "
                "Use relative imports within the package.",
                priority=RulePriority.SHOULD,
                source="Python project",
            )
        )
    elif primary == "Go":
        rules.append(
            Rule(
                category=RuleCategory.ARCHITECTURE,
                title="Follow Go project layout conventions",
                description="Follow standard Go project layout. "
                "Use internal/ for private packages, cmd/ for executables, "
                "pkg/ for public libraries.",
                priority=RulePriority.SHOULD,
                source="Go project",
            )
        )
    elif primary in ("TypeScript", "JavaScript"):
        rules.append(
            Rule(
                category=RuleCategory.ARCHITECTURE,
                title="Module structure",
                description="Use ES module imports/exports. "
                "Keep module boundaries clean with index files for public APIs.",
                priority=RulePriority.SHOULD,
                source="JS/TS project",
            )
        )

    # Framework-specific architecture
    for fw in profile.frameworks:
        if fw.name == "Next.js":
            rules.append(
                Rule(
                    category=RuleCategory.ARCHITECTURE,
                    title="Follow Next.js conventions",
                    description="Use the app/ or pages/ directory for routes. "
                    "Server components by default, 'use client' only when needed.",
                    priority=RulePriority.MUST,
                    source=f"Next.js detected ({fw.evidence})",
                )
            )
        elif fw.name == "FastAPI":
            rules.append(
                Rule(
                    category=RuleCategory.ARCHITECTURE,
                    title="Follow FastAPI patterns",
                    description="Use dependency injection for services. "
                    "Define Pydantic models for request/response schemas. "
                    "Use APIRouter for route organization.",
                    priority=RulePriority.SHOULD,
                    source=f"FastAPI detected ({fw.evidence})",
                )
            )
        elif fw.name == "Django":
            rules.append(
                Rule(
                    category=RuleCategory.ARCHITECTURE,
                    title="Follow Django conventions",
                    description="Use Django's app structure. Models in models.py, "
                    "views in views.py, URLs in urls.py. Use class-based views "
                    "for complex logic.",
                    priority=RulePriority.MUST,
                    source=f"Django detected ({fw.evidence})",
                )
            )
        elif fw.name in ("React", "Vue", "Svelte"):
            rules.append(
                Rule(
                    category=RuleCategory.ARCHITECTURE,
                    title=f"Follow {fw.name} component patterns",
                    description=f"Use {fw.name} component architecture. "
                    "Keep components small and focused. "
                    "Extract reusable logic into custom hooks/composables.",
                    priority=RulePriority.SHOULD,
                    source=f"{fw.name} detected ({fw.evidence})",
                )
            )
        elif fw.name in ("Gin", "Echo", "Fiber", "Chi"):
            rules.append(
                Rule(
                    category=RuleCategory.ARCHITECTURE,
                    title=f"Follow {fw.name} patterns",
                    description=f"Use {fw.name} middleware and handler patterns. "
                    "Group routes logically. Use middleware for cross-cutting concerns.",
                    priority=RulePriority.SHOULD,
                    source=f"{fw.name} detected ({fw.evidence})",
                )
            )

    return rules


def generate_testing_rules(profile: CodebaseProfile) -> list[Rule]:
    """Generate testing rules from the profile."""
    rules: list[Rule] = []

    if profile.test_framework:
        rules.append(
            Rule(
                category=RuleCategory.TESTING,
                title=f"Use {profile.test_framework} for tests",
                description=f"This project uses {profile.test_framework}. "
                "Write tests using this framework for all new features.",
                priority=RulePriority.MUST,
                source=f"{profile.test_framework} detected",
            )
        )

    # Test directory
    if profile.structure.test_dirs:
        dirs = ", ".join(profile.structure.test_dirs)
        rules.append(
            Rule(
                category=RuleCategory.TESTING,
                title=f"Place tests in {dirs}",
                description=f"Test files should be placed in: {dirs}. "
                "Follow the existing test file naming convention.",
                priority=RulePriority.MUST,
                source="structure analysis",
            )
        )

    # Language-specific test patterns
    primary = profile.primary_language
    if primary == "Python":
        rules.append(
            Rule(
                category=RuleCategory.TESTING,
                title="Python test naming",
                description="Name test files test_*.py or *_test.py. "
                "Name test functions test_*. Use descriptive test names.",
                priority=RulePriority.SHOULD,
                source="Python conventions",
            )
        )
    elif primary == "Go":
        rules.append(
            Rule(
                category=RuleCategory.TESTING,
                title="Go test naming",
                description="Name test files *_test.go. "
                "Place tests in the same package. Use table-driven tests.",
                priority=RulePriority.SHOULD,
                source="Go conventions",
            )
        )
    elif primary in ("TypeScript", "JavaScript"):
        rules.append(
            Rule(
                category=RuleCategory.TESTING,
                title="JS/TS test naming",
                description="Name test files *.test.ts or *.spec.ts. "
                "Use describe/it blocks. Mock external dependencies.",
                priority=RulePriority.SHOULD,
                source="JS/TS conventions",
            )
        )

    # General testing rules
    rules.append(
        Rule(
            category=RuleCategory.TESTING,
            title="Write tests for new features",
            description="Every new feature or bug fix should include tests. "
            "Aim for meaningful test coverage, not just high percentage.",
            priority=RulePriority.MUST,
            source="best practice",
        )
    )

    return rules


def generate_dependency_rules(profile: CodebaseProfile) -> list[Rule]:
    """Generate dependency management rules."""
    rules: list[Rule] = []

    if profile.package_manager:
        rules.append(
            Rule(
                category=RuleCategory.DEPENDENCIES,
                title=f"Use {profile.package_manager} for dependency management",
                description=f"This project uses {profile.package_manager}. "
                f"Add new dependencies via {profile.package_manager}. "
                "Do not manually edit lock files.",
                priority=RulePriority.MUST,
                source=f"{profile.package_manager} detected",
            )
        )

    # Language-specific dependency rules
    primary = profile.primary_language
    if primary == "Python":
        rules.append(
            Rule(
                category=RuleCategory.DEPENDENCIES,
                title="Pin dependency versions",
                description="Pin exact versions in requirements.txt or use "
                "version constraints in pyproject.toml. Avoid using '*' versions.",
                priority=RulePriority.SHOULD,
                source="Python best practice",
            )
        )
    elif primary in ("TypeScript", "JavaScript"):
        rules.append(
            Rule(
                category=RuleCategory.DEPENDENCIES,
                title="Keep dependencies minimal",
                description="Prefer standard library and existing dependencies. "
                "Evaluate bundle size impact before adding new packages.",
                priority=RulePriority.SHOULD,
                source="JS/TS best practice",
            )
        )

    return rules


def generate_security_rules(profile: CodebaseProfile) -> list[Rule]:
    """Generate security rules."""
    rules: list[Rule] = []

    # Universal security rules
    rules.append(
        Rule(
            category=RuleCategory.SECURITY,
            title="Never commit secrets",
            description="Do not commit API keys, passwords, tokens, or credentials. "
            "Use environment variables or secret management tools.",
            priority=RulePriority.MUST,
            source="security best practice",
        )
    )

    rules.append(
        Rule(
            category=RuleCategory.SECURITY,
            title="Validate all inputs",
            description="Validate and sanitize all user inputs. "
            "Never trust data from external sources.",
            priority=RulePriority.MUST,
            source="security best practice",
        )
    )

    # Framework-specific security
    for fw in profile.frameworks:
        if fw.name in ("Express", "Fastify", "Hono"):
            rules.append(
                Rule(
                    category=RuleCategory.SECURITY,
                    title="Use security middleware",
                    description="Use helmet, cors, and rate-limiting middleware. "
                    "Validate request bodies with a schema validator.",
                    priority=RulePriority.SHOULD,
                    source=f"{fw.name} security",
                )
            )
        elif fw.name in ("FastAPI", "Django", "Flask"):
            rules.append(
                Rule(
                    category=RuleCategory.SECURITY,
                    title="Use framework security features",
                    description=f"Use {fw.name}'s built-in security features. "
                    "Enable CSRF protection, secure cookies, and proper CORS settings.",
                    priority=RulePriority.SHOULD,
                    source=f"{fw.name} security",
                )
            )

    return rules


def generate_documentation_rules(profile: CodebaseProfile) -> list[Rule]:
    """Generate documentation rules."""
    rules: list[Rule] = []

    rules.append(
        Rule(
            category=RuleCategory.DOCUMENTATION,
            title="Document public APIs",
            description="All public functions, classes, and methods must have "
            "documentation comments/docstrings.",
            priority=RulePriority.SHOULD,
            source="best practice",
        )
    )

    if profile.structure.doc_dirs:
        dirs = ", ".join(profile.structure.doc_dirs)
        rules.append(
            Rule(
                category=RuleCategory.DOCUMENTATION,
                title=f"Keep documentation in {dirs}",
                description=f"Project documentation lives in: {dirs}. "
                "Update docs when changing public APIs.",
                priority=RulePriority.SHOULD,
                source="structure analysis",
            )
        )

    return rules


def generate_workflow_rules(profile: CodebaseProfile) -> list[Rule]:
    """Generate workflow rules."""
    rules: list[Rule] = []

    if profile.ci_system:
        rules.append(
            Rule(
                category=RuleCategory.WORKFLOW,
                title=f"CI/CD: {profile.ci_system}",
                description=f"This project uses {profile.ci_system} for CI/CD. "
                "Ensure all CI checks pass before merging.",
                priority=RulePriority.MUST,
                source=f"{profile.ci_system} detected",
            )
        )

    return rules


def generate_rules(profile: CodebaseProfile, platform: Platform) -> RuleSet:
    """Generate a complete rule set from a codebase profile.

    Args:
        profile: The analyzed codebase profile.
        platform: Target platform for the rules.

    Returns:
        A RuleSet containing all generated rules.
    """
    all_rules: list[Rule] = []

    all_rules.extend(generate_style_rules(profile))
    all_rules.extend(generate_architecture_rules(profile))
    all_rules.extend(generate_testing_rules(profile))
    all_rules.extend(generate_dependency_rules(profile))
    all_rules.extend(generate_security_rules(profile))
    all_rules.extend(generate_documentation_rules(profile))
    all_rules.extend(generate_workflow_rules(profile))

    return RuleSet(
        profile=profile,
        rules=all_rules,
        platform=platform,
    )
