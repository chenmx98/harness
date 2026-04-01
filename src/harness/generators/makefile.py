from __future__ import annotations
import re
from pathlib import Path
from jinja2 import Environment, PackageLoader, select_autoescape
from ..models import ProjectInfo, Language


def _get_env() -> Environment:
    return Environment(
        loader=PackageLoader("harness", "templates"),
        autoescape=select_autoescape([]),
        keep_trailing_newline=True,
    )


def _template_vars(project: ProjectInfo) -> dict:
    return {
        "project_name": project.name,
        "framework": project.stack.framework.value,
        "pkg_manager": project.stack.package_manager.value,
        "test_framework": project.stack.test_framework.value,
        "has_docker": project.stack.has_docker_compose,
    }


def _get_template_name(project: ProjectInfo) -> str:
    lang = project.stack.primary_language
    if lang == Language.PYTHON:
        return "makefile/python.mk.j2"
    elif lang == Language.GO:
        return "makefile/go.mk.j2"
    elif lang in (Language.TYPESCRIPT, Language.JAVASCRIPT):
        return "makefile/typescript.mk.j2"
    return "makefile/python.mk.j2"


HARNESS_TARGETS = {
    "help", "install", "build", "test", "lint", "run", "clean",
    "agent-verify", "agent-check", "agent-context"
}

HARNESS_MARKER_START = "# === HARNESS TARGETS (generated) ===\n"
HARNESS_MARKER_END = "# === END HARNESS TARGETS ===\n"


def generate(project: ProjectInfo, dry_run: bool = False) -> tuple[Path, str]:
    """Generate or merge Makefile. Returns (path, action)."""
    env = _get_env()
    template = env.get_template(_get_template_name(project))
    new_content = template.render(**_template_vars(project))

    makefile_path = project.path / "Makefile"

    if not makefile_path.exists():
        if not dry_run:
            makefile_path.write_text(new_content)
        return makefile_path, "created"

    # Existing Makefile — merge: add missing targets only
    existing = makefile_path.read_text()

    # If we already injected harness targets, replace just that section
    if HARNESS_MARKER_START in existing:
        start = existing.index(HARNESS_MARKER_START)
        end = existing.index(HARNESS_MARKER_END) + len(HARNESS_MARKER_END)
        new_section = HARNESS_MARKER_START + new_content + "\n" + HARNESS_MARKER_END
        merged = existing[:start] + new_section + existing[end:]
    else:
        # Find which harness targets are already defined
        existing_targets = set(re.findall(r'^([a-zA-Z][a-zA-Z0-9_-]*):', existing, re.MULTILINE))
        missing = HARNESS_TARGETS - existing_targets

        if not missing:
            return makefile_path, "no-changes"

        # Append the whole section with a marker
        merged = existing.rstrip() + "\n\n" + HARNESS_MARKER_START + new_content + "\n" + HARNESS_MARKER_END

    if not dry_run:
        makefile_path.write_text(merged)
    return makefile_path, "merged"
