---
name: generate
description: Analyze the current codebase and generate AI coding rules. Use when starting a new project, onboarding to an existing codebase, or updating rules after major changes.
---

# Generate AI Coding Rules

Analyze the current project and generate appropriate AI coding rules.

## Usage
Run the rulegen CLI on the current directory to detect languages, frameworks, conventions, and generate rules.

## Steps
1. Detect project language and framework from manifest files
2. Analyze naming conventions, indentation, docstring patterns
3. Generate rules in the requested format (default: CLAUDE.md)

## Commands
```bash
# Generate CLAUDE.md (default)
python -m rulegen .

# Generate for specific format
python -m rulegen . --platform cursor
python -m rulegen . --platform codex
python -m rulegen . --platform cline

# Generate all formats
python -m rulegen . --platform all

# Analyze only (no file generation)
python -m rulegen . --analyze-only

# Dry run (preview without writing)
python -m rulegen . --dry-run
```
