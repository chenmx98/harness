from __future__ import annotations
from pathlib import Path
from jinja2 import Environment, PackageLoader, select_autoescape
from ..models import ProjectInfo


def _get_env() -> Environment:
    return Environment(
        loader=PackageLoader("harness", "templates"),
        autoescape=select_autoescape([]),
        keep_trailing_newline=True,
    )


def _template_vars(project: ProjectInfo) -> dict:
    return {
        "project_name": project.name,
        "pkg_manager": project.stack.package_manager.value,
        "framework": project.stack.framework.value,
    }


def generate(project: ProjectInfo, dry_run: bool = False) -> list[tuple[Path, str]]:
    """Generate .harness/ directory. Returns list of (path, action)."""
    env = _get_env()
    vars_ = _template_vars(project)

    harness_dir = project.path / ".harness"
    results = []

    files = {
        "init.sh": "state/init.sh.j2",
        "handoff.md": "state/handoff.md.j2",
        "spec.md": "state/spec.md.j2",
    }

    if not dry_run:
        harness_dir.mkdir(exist_ok=True)

    for filename, template_name in files.items():
        file_path = harness_dir / filename
        if file_path.exists():
            results.append((file_path, "skipped (already exists)"))
            continue

        template = env.get_template(template_name)
        content = template.render(**vars_)

        if not dry_run:
            file_path.write_text(content)
            if filename == "init.sh":
                file_path.chmod(0o755)
        results.append((file_path, "created"))

    return results
