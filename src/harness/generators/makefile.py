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

# These are the agent-critical targets; without them agents can't operate
AGENT_TARGETS = {"agent-verify", "agent-check", "agent-context"}

HARNESS_MARKER_START = "# === HARNESS TARGETS (generated) ===\n"
HARNESS_MARKER_END = "# === END HARNESS TARGETS ===\n"

# Minimal fallback recipes for individual missing agent targets
_AGENT_TARGET_RECIPES: dict[str, str] = {
    "agent-verify": (
        "agent-verify: ## FAST: lint + test (primary agent feedback loop)\n"
        "\t{lint_cmd}\n"
        "\t{test_cmd}\n"
    ),
    "agent-check": (
        "agent-check: ## FULL: build + lint + test (pre-handoff check)\n"
        "\t{build_cmd}\n"
        "\t{lint_cmd}\n"
        "\t{test_cmd}\n"
    ),
    "agent-context": (
        "agent-context: ## Print structured project summary for handoffs\n"
        "\t@echo \"=== Project: {project_name} ===\"\n"
        "\t@echo \"Language: {lang} | Framework: {framework} | PM: {pkg_manager}\"\n"
        "\t@echo \"=== Recent Changes ===\"\n"
        "\t@git log --oneline -10 2>/dev/null || echo \"Not a git repo\"\n"
    ),
}


def _recipe_vars(project: ProjectInfo) -> dict:
    lang = project.stack.primary_language.value
    pm = project.stack.package_manager.value
    fw = project.stack.framework.value
    if pm == "uv":
        test_cmd = "uv run pytest tests/ -q"
        lint_cmd = "uv run ruff check ."
        build_cmd = "uv build"
    elif pm == "go_mod":
        test_cmd = "go test ./..."
        lint_cmd = "go vet ./..."
        build_cmd = "go build ./..."
    elif pm in ("npm", "yarn", "pnpm"):
        runner = pm if pm != "npm" else "npm run"
        test_cmd = f"{runner} test"
        lint_cmd = f"{runner} lint"
        build_cmd = f"{runner} build"
    else:
        test_cmd = "python -m pytest tests/ -q"
        lint_cmd = "ruff check ."
        build_cmd = "python -m build"
    return {
        "project_name": project.name,
        "lang": lang,
        "framework": fw,
        "pkg_manager": pm,
        "test_cmd": test_cmd,
        "lint_cmd": lint_cmd,
        "build_cmd": build_cmd,
    }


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
        if not dry_run:
            makefile_path.write_text(merged)
        return makefile_path, "merged"

    # Find which targets are already defined
    existing_targets = set(re.findall(r'^([a-zA-Z][a-zA-Z0-9_-]*):', existing, re.MULTILINE))
    missing_agent = AGENT_TARGETS - existing_targets

    if not missing_agent:
        return makefile_path, "no-changes"

    # Only add the specific missing agent targets (not the full template)
    rv = _recipe_vars(project)
    additions = ["\n# === HARNESS AGENT TARGETS (generated) ==="]
    for target in sorted(missing_agent):
        recipe = _AGENT_TARGET_RECIPES[target].format(**rv)
        additions.append(recipe)
    additions.append("# === END HARNESS AGENT TARGETS ===")
    merged = existing.rstrip() + "\n" + "\n".join(additions) + "\n"

    if not dry_run:
        makefile_path.write_text(merged)
    return makefile_path, f"merged (added: {', '.join(sorted(missing_agent))})"
