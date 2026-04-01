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


def generate(project: ProjectInfo, dry_run: bool = False) -> tuple[Path, str]:
    """Generate .mcp.json. Returns (path, action)."""
    mcp_path = project.path / ".mcp.json"

    if mcp_path.exists():
        return mcp_path, "skipped (already exists)"

    env = _get_env()
    template = env.get_template("mcp/config.json.j2")
    content = template.render(
        project_path=str(project.path),
        has_docker=project.stack.has_docker_compose,
        project_name=project.name,
    )

    if not dry_run:
        mcp_path.write_text(content)
    return mcp_path, "created"
