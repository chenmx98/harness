from __future__ import annotations
from pathlib import Path
from jinja2 import Environment, PackageLoader, select_autoescape, Undefined
from ..models import ProjectInfo, Language


class _DebugUndefined(Undefined):
    def __str__(self):
        return f"<!-- TODO: {self._undefined_name} -->"


def _get_env() -> Environment:
    return Environment(
        loader=PackageLoader("harness", "templates"),
        autoescape=select_autoescape([]),
        keep_trailing_newline=True,
        undefined=_DebugUndefined,
    )


def _get_template_name(project: ProjectInfo) -> str:
    lang = project.stack.primary_language
    if lang == Language.PYTHON:
        return "claude_md/python.md.j2"
    elif lang == Language.GO:
        return "claude_md/go.md.j2"
    elif lang in (Language.TYPESCRIPT, Language.JAVASCRIPT):
        return "claude_md/typescript.md.j2"
    return "claude_md/base.md.j2"


def _template_vars(project: ProjectInfo) -> dict:
    return {
        "project": project,
        "project_name": project.name,
        "project_type": project.project_type.value,
        "primary_lang": project.stack.primary_language.value,
        "framework": project.stack.framework.value,
        "pkg_manager": project.stack.package_manager.value,
        "test_framework": project.stack.test_framework.value,
    }


AGENTS_MD_CONTENT = '''# Agent Guide: {project_name}

## Quick Start

1. Read `CLAUDE.md` fully before starting any task
2. Check `.harness/spec.md` for task specification
3. Run `make agent-verify` to confirm baseline state

## Feedback Loop

```bash
# After every change:
make agent-verify    # fast: lint + test
make agent-check     # full: build + lint + test (before handoff)
```

## Key Principles

- **Scope**: Only modify files in the project directory
- **Verification**: `make agent-verify` must pass before considering work complete
- **Handoffs**: Write `.harness/handoff.md` before ending a session
- **Specs**: Work against `.harness/spec.md` — do not expand scope

## Tool Boundaries

Per `.mcp.json`:
- File access: scoped to project root
- Shell: `make` targets only (explicit allowlist)

## Common Commands

```bash
make help            # See all available targets
make agent-context   # Print project summary
```

## When Stuck

1. Check `.harness/handoff.md` for context from previous session
2. Run `make agent-verify` to understand current state
3. Re-read `CLAUDE.md` for relevant patterns/gotchas
'''


def generate_template(project: ProjectInfo, dry_run: bool = False) -> list[tuple[Path, str]]:
    """Generate CLAUDE.md + AGENTS.md using templates."""
    results = []

    env = _get_env()
    vars_ = _template_vars(project)

    # CLAUDE.md
    claude_path = project.path / "CLAUDE.md"
    if claude_path.exists():
        results.append((claude_path, "skipped (already exists)"))
    else:
        try:
            template = env.get_template(_get_template_name(project))
            content = template.render(**vars_)
        except Exception:
            # Fall back to base template
            template = env.get_template("claude_md/base.md.j2")
            content = template.render(**vars_)

        if not dry_run:
            claude_path.write_text(content)
        results.append((claude_path, "created"))

    # AGENTS.md
    agents_path = project.path / "AGENTS.md"
    if agents_path.exists():
        results.append((agents_path, "skipped (already exists)"))
    else:
        content = AGENTS_MD_CONTENT.format(project_name=project.name)
        if not dry_run:
            agents_path.write_text(content)
        results.append((agents_path, "created"))

    return results


def generate_ai(project: ProjectInfo, dry_run: bool = False) -> list[tuple[Path, str]]:
    """Generate CLAUDE.md using Claude API for richer, project-specific content."""
    import anthropic

    results = []
    claude_path = project.path / "CLAUDE.md"

    if claude_path.exists():
        results.append((claude_path, "skipped (already exists)"))
    else:
        # Collect context budget: README + entry points + test samples
        context_parts = []

        readme = project.path / "README.md"
        if readme.exists():
            context_parts.append(f"# README.md\n{readme.read_text()[:3000]}")

        for ep in project.entry_points[:3]:
            if ep.exists():
                context_parts.append(f"# {ep.relative_to(project.path)}\n{ep.read_text()[:2000]}")

        for tf in project.test_files[:2]:
            if tf.exists():
                context_parts.append(f"# {tf.relative_to(project.path)}\n{tf.read_text()[:1500]}")

        context_str = "\n\n---\n\n".join(context_parts) if context_parts else "No source files found."

        prompt = f"""You are generating a CLAUDE.md file for a software project. This file is a machine-readable specification that AI agents use to understand the project before making changes.

Project details:
- Name: {project.name}
- Type: {project.project_type.value}
- Language: {project.stack.primary_language.value}
- Framework: {project.stack.framework.value}
- Package manager: {project.stack.package_manager.value}
- Test framework: {project.stack.test_framework.value}

Source code context:
{context_str}

Generate a comprehensive CLAUDE.md with these exact sections:
1. ## Project Overview (2-3 sentences)
2. ## Tech Stack & Architecture (bullet list)
3. ## Feature List (what this project does/doesn't do — scope boundaries)
4. ## Directory Structure (key dirs/files)
5. ## Key Commands (bash commands for install, test, run, agent-verify)
6. ## Critical Files (files agents must read before changes)
7. ## Reference Exemplars (concrete good patterns from the actual code)
8. ## Testing Approach (how tests are organized, what they cover)
9. ## Common Patterns & Gotchas (non-obvious things, derived from the code)
10. ## Agent Workflow Tips (project-specific tips)
11. ## Context Budget Guidance (what to read first, what to skip)

Be specific and concrete. Reference actual files and patterns from the source code. Do not be generic.
Output ONLY the markdown content, no preamble."""

        client = anthropic.Anthropic()
        message = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=4000,
            messages=[{"role": "user", "content": prompt}],
        )
        content = message.content[0].text

        if not dry_run:
            claude_path.write_text(content)
        results.append((claude_path, "created (AI-generated)"))

    # Always use template for AGENTS.md
    agents_path = project.path / "AGENTS.md"
    if agents_path.exists():
        results.append((agents_path, "skipped (already exists)"))
    else:
        content = AGENTS_MD_CONTENT.format(project_name=project.name)
        if not dry_run:
            agents_path.write_text(content)
        results.append((agents_path, "created"))

    return results


def generate(project: ProjectInfo, ai: bool = False, dry_run: bool = False) -> list[tuple[Path, str]]:
    if ai:
        return generate_ai(project, dry_run=dry_run)
    return generate_template(project, dry_run=dry_run)
