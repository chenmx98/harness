from __future__ import annotations
from pathlib import Path
from typing import Annotated, Optional
import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from . import analyzer
from .models import ProjectInfo, HarnessReport, HarnessCheckItem
from .generators import context, makefile, mcp, state, tests

app = typer.Typer(
    name="harness",
    help="Engineer the environment around AI agents.",
    no_args_is_help=True,
)
generate_app = typer.Typer(help="Generate individual harness artifacts.")
app.add_typer(generate_app, name="generate")

console = Console()
err_console = Console(stderr=True)


def _resolve_path(path: Optional[Path]) -> Path:
    return Path(path).resolve() if path else Path.cwd()


def _print_project_info(info: ProjectInfo) -> None:
    console.print(f"\n[bold cyan]Project:[/] {info.name}")
    console.print(f"[bold]Type:[/] {info.project_type.value}")
    console.print(f"[bold]Language:[/] {info.stack.primary_language.value}")
    console.print(f"[bold]Framework:[/] {info.stack.framework.value}")
    console.print(f"[bold]Package Manager:[/] {info.stack.package_manager.value}")
    console.print(f"[bold]Test Framework:[/] {info.stack.test_framework.value}")
    console.print(f"[bold]Has Tests:[/] {'✓' if info.stack.has_tests else '✗'}")
    console.print(f"[bold]Has Makefile:[/] {'✓' if info.stack.has_makefile else '✗'}")
    if info.stack.makefile_targets:
        console.print(f"[bold]Makefile Targets:[/] {', '.join(info.stack.makefile_targets[:8])}")
    console.print(f"[bold]Has CI:[/] {'✓' if info.stack.has_ci else '✗'}")


def _print_artifacts(info: ProjectInfo) -> None:
    a = info.artifacts
    items = [
        ("CLAUDE.md", a.has_claude_md),
        ("AGENTS.md", a.has_agents_md),
        (".mcp.json", a.has_mcp_json),
        (".harness/", a.has_harness_dir),
        (".harness/init.sh", a.has_init_sh),
        (".harness/handoff.md", a.has_handoff_md),
        (".harness/spec.md", a.has_spec_md),
        ("make agent-verify", a.has_agent_verify),
    ]
    console.print("\n[bold]Harness Artifacts:[/]")
    for name, present in items:
        icon = "[green]✓[/]" if present else "[red]✗[/]"
        console.print(f"  {icon} {name}")


def _run_check(info: ProjectInfo) -> HarnessReport:
    a = info.artifacts
    checks = [
        HarnessCheckItem(
            name="CLAUDE.md",
            description="CLAUDE.md exists",
            passed=a.has_claude_md,
            points=10 if a.has_claude_md else 0,
            max_points=10,
            fix_command="harness generate context .",
        ),
        HarnessCheckItem(
            name="AGENTS.md",
            description="AGENTS.md exists",
            passed=a.has_agents_md,
            points=5 if a.has_agents_md else 0,
            max_points=5,
            fix_command="harness generate context .",
        ),
        HarnessCheckItem(
            name="Tests",
            description="Runnable test command exists",
            passed=info.stack.has_tests or info.stack.test_framework.value != "none",
            points=20 if (info.stack.has_tests or info.stack.test_framework.value != "none") else 0,
            max_points=20,
            fix_command="harness generate tests .",
        ),
        HarnessCheckItem(
            name="agent-verify",
            description="make agent-verify target works",
            passed=a.has_agent_verify,
            points=20 if a.has_agent_verify else 0,
            max_points=20,
            fix_command="harness generate makefile .",
        ),
        HarnessCheckItem(
            name=".mcp.json",
            description=".mcp.json with explicit tool boundaries",
            passed=a.has_mcp_json,
            points=15 if a.has_mcp_json else 0,
            max_points=15,
            fix_command="harness generate mcp .",
        ),
        HarnessCheckItem(
            name=".harness/init.sh",
            description=".harness/init.sh initializer exists",
            passed=a.has_init_sh,
            points=10 if a.has_init_sh else 0,
            max_points=10,
            fix_command="harness generate state .",
        ),
        HarnessCheckItem(
            name=".harness/handoff.md",
            description=".harness/handoff.md template exists",
            passed=a.has_handoff_md,
            points=10 if a.has_handoff_md else 0,
            max_points=10,
            fix_command="harness generate state .",
        ),
        HarnessCheckItem(
            name=".harness/spec.md",
            description=".harness/spec.md template exists",
            passed=a.has_spec_md,
            points=10 if a.has_spec_md else 0,
            max_points=10,
            fix_command="harness generate state .",
        ),
    ]

    score = sum(c.points for c in checks)
    max_score = sum(c.max_points for c in checks)
    return HarnessReport(project=info, score=score, max_score=max_score, checks=checks)


@app.command()
def init(
    path: Annotated[Optional[Path], typer.Argument(help="Project path")] = None,
    ai: Annotated[bool, typer.Option("--ai", help="Use Claude API for richer CLAUDE.md")] = False,
):
    """Full init: analyze + generate all artifacts."""
    project_path = _resolve_path(path)

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("Analyzing project...", total=None)
        info = analyzer.analyze(project_path)
        progress.update(task, description="Analysis complete")

    _print_project_info(info)
    console.print()

    actions = []

    # Generate all artifacts
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        t = progress.add_task("Generating context (CLAUDE.md, AGENTS.md)...", total=None)
        results = context.generate(info, ai=ai)
        actions.extend(results)

        progress.update(t, description="Generating Makefile...")
        path_, action = makefile.generate(info)
        actions.append((path_, action))

        progress.update(t, description="Generating .mcp.json...")
        path_, action = mcp.generate(info)
        actions.append((path_, action))

        progress.update(t, description="Generating .harness/ state...")
        results = state.generate(info)
        actions.extend(results)

        progress.update(t, description="Generating test scaffold...")
        results = tests.generate(info)
        actions.extend(results)

        progress.update(t, description="Done!")

    console.print("\n[bold]Generated:[/]")
    for file_path, action in actions:
        try:
            rel = Path(file_path).relative_to(project_path)
        except ValueError:
            rel = file_path
        icon = "[green]✓[/]" if "created" in str(action) else "[yellow]~[/]"
        console.print(f"  {icon} {rel} — {action}")

    # Final score
    info = analyzer.analyze(project_path)
    report = _run_check(info)
    console.print(f"\n[bold]Harness Score: {report.score}/{report.max_score}[/]")


@app.command()
def analyze(
    path: Annotated[Optional[Path], typer.Argument(help="Project path")] = None,
):
    """Show detected stack + harness gaps (no writes)."""
    project_path = _resolve_path(path)
    info = analyzer.analyze(project_path)

    _print_project_info(info)
    _print_artifacts(info)

    if info.gaps:
        console.print("\n[bold red]Gaps:[/]")
        for gap in info.gaps:
            console.print(f"  [red]✗[/] {gap}")
    else:
        console.print("\n[bold green]No gaps detected — project is fully harnessed![/]")


@app.command()
def check(
    path: Annotated[Optional[Path], typer.Argument(help="Project path")] = None,
):
    """Score harness completeness (0-100) + gap report."""
    project_path = _resolve_path(path)
    info = analyzer.analyze(project_path)
    report = _run_check(info)

    pct = report.percentage
    color = "green" if pct >= 80 else "yellow" if pct >= 50 else "red"

    console.print(f"\n[bold {color}]Harness Score: {report.score}/{report.max_score} ({pct}%)[/]")
    console.print()

    for c in report.checks:
        icon = "[green]✓[/]" if c.passed else "[red]✗[/]"
        pts = f"[dim]{c.points}/{c.max_points}pts[/]"
        line = f"  {icon} {c.name} {pts}"
        if not c.passed and c.fix_command:
            line += f"\n    [dim]Fix: {c.fix_command}[/]"
        console.print(line)

    console.print()
    if pct >= 80:
        console.print("[bold green]Project is well-harnessed for agent use.[/]")
    else:
        console.print("[bold yellow]Run [cyan]harness init .[/] to fill gaps.[/]")


@app.command()
def upgrade(
    path: Annotated[Optional[Path], typer.Argument(help="Project path")] = None,
):
    """Refresh artifacts; preserve custom sections."""
    project_path = _resolve_path(path)
    info = analyzer.analyze(project_path)

    console.print(f"[bold]Upgrading harness for {info.name}...[/]")

    # Re-generate Makefile (merges)
    path_, action = makefile.generate(info)
    console.print(f"  Makefile: {action}")

    # State files (skips existing)
    results = state.generate(info)
    for file_path, action in results:
        try:
            rel = Path(file_path).relative_to(project_path)
        except ValueError:
            rel = file_path
        console.print(f"  {rel}: {action}")

    console.print("\n[bold green]Upgrade complete.[/]")


# generate sub-commands
@generate_app.command("context")
def generate_context(
    path: Annotated[Optional[Path], typer.Argument(help="Project path")] = None,
    ai: Annotated[bool, typer.Option("--ai", help="Use Claude API")] = False,
):
    """Generate CLAUDE.md + AGENTS.md."""
    project_path = _resolve_path(path)
    info = analyzer.analyze(project_path)
    results = context.generate(info, ai=ai)
    for file_path, action in results:
        try:
            rel = Path(file_path).relative_to(project_path)
        except ValueError:
            rel = file_path
        console.print(f"  {rel}: {action}")


@generate_app.command("makefile")
def generate_makefile(
    path: Annotated[Optional[Path], typer.Argument(help="Project path")] = None,
):
    """Generate standardized Makefile."""
    project_path = _resolve_path(path)
    info = analyzer.analyze(project_path)
    file_path, action = makefile.generate(info)
    try:
        rel = Path(file_path).relative_to(project_path)
    except ValueError:
        rel = file_path
    console.print(f"  {rel}: {action}")


@generate_app.command("mcp")
def generate_mcp(
    path: Annotated[Optional[Path], typer.Argument(help="Project path")] = None,
):
    """Generate .mcp.json policy config."""
    project_path = _resolve_path(path)
    info = analyzer.analyze(project_path)
    file_path, action = mcp.generate(info)
    try:
        rel = Path(file_path).relative_to(project_path)
    except ValueError:
        rel = file_path
    console.print(f"  {rel}: {action}")


@generate_app.command("tests")
def generate_tests(
    path: Annotated[Optional[Path], typer.Argument(help="Project path")] = None,
):
    """Generate test harness scaffold."""
    project_path = _resolve_path(path)
    info = analyzer.analyze(project_path)
    results = tests.generate(info)
    for file_path, action in results:
        try:
            rel = Path(file_path).relative_to(project_path)
        except ValueError:
            rel = file_path
        console.print(f"  {rel}: {action}")


@generate_app.command("state")
def generate_state(
    path: Annotated[Optional[Path], typer.Argument(help="Project path")] = None,
):
    """Generate .harness/ state directory."""
    project_path = _resolve_path(path)
    info = analyzer.analyze(project_path)
    results = state.generate(info)
    for file_path, action in results:
        try:
            rel = Path(file_path).relative_to(project_path)
        except ValueError:
            rel = file_path
        console.print(f"  {rel}: {action}")


if __name__ == "__main__":
    app()
