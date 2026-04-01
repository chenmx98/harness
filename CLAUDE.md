# harness

## Project Overview

`harness` is a standalone Python CLI that transforms any software project into an agent-ready environment. It analyzes a project's stack and generates scaffolding (CLAUDE.md, Makefile targets, .mcp.json, test harness, .harness/ state dir) that AI agents need for reliable, self-verified operation.

## Tech Stack & Architecture

- **Language**: Python 3.11+
- **Package Manager**: uv
- **CLI Framework**: Typer + Rich
- **Templates**: Jinja2
- **Models**: Pydantic v2
- **AI**: Anthropic SDK (claude-sonnet-4-6) for `--ai` mode
- **Test Framework**: pytest

## Feature List

**Does**:
- Analyze project stack (language, framework, package manager, test framework)
- Generate CLAUDE.md / AGENTS.md (template or AI-powered)
- Generate standardized Makefile with agent-verify targets
- Generate .mcp.json with policy-driven tool access
- Generate .harness/ state directory (init.sh, handoff.md, spec.md)
- Scaffold test harness
- Score harness completeness (0-100)

**Does not**:
- Modify existing tests or application code
- Push to git or run CI
- Manage secrets or credentials

## Directory Structure

```
src/harness/
├── cli.py           <- Typer app entry point
├── analyzer.py      <- Project detection logic
├── models.py        <- Pydantic models
├── generators/      <- One module per artifact type
│   ├── context.py   <- CLAUDE.md + AGENTS.md
│   ├── makefile.py  <- Makefile with agent targets
│   ├── mcp.py       <- .mcp.json
│   ├── state.py     <- .harness/ directory
│   └── tests.py     <- Test scaffold
└── templates/       <- Jinja2 templates per stack
    ├── claude_md/
    ├── makefile/
    ├── mcp/
    └── state/
```

## Key Commands

```bash
uv sync                        # Install dependencies
uv run pytest tests/ -v        # Run tests
make agent-verify              # lint + test (fast feedback)
make agent-check               # build + lint + test
uv tool install .              # Install harness globally
harness analyze <path>         # Analyze a project
harness init <path>            # Full harness init
harness check <path>           # Score harness completeness
```

## Critical Files

- `src/harness/analyzer.py` — detection logic, read before modifying detection
- `src/harness/models.py` — all Pydantic models, read before adding fields
- `src/harness/cli.py` — all CLI commands wired here
- `src/harness/generators/context.py` — most complex generator, AI mode lives here

## Reference Exemplars

- `analyzer.detect_language()` — pattern for file-based detection with lock file hints
- `makefile.generate()` — pattern for merge-aware file generation
- `context.generate_ai()` — pattern for context-budget-aware AI generation

## Testing Approach

Tests in `tests/` use pytest. Two test files:
- `test_analyzer.py` — unit tests using `tmp_path` fixture for isolated project dirs
- `test_generators.py` — integration tests that create real project structures and verify outputs

## Common Patterns & Gotchas

- All generators accept `dry_run=True` — test with this before writing
- `analyzer.analyze()` returns a `ProjectInfo` — pass this everywhere, don't re-detect
- Templates use `PackageLoader("harness", "templates")` — the package must be installed for this to work
- Language detection uses file counts + lock file hints; lock files get +100 weight to win ties
- Jinja2 templates for Makefiles must use tabs (not spaces) for recipe lines

## Agent Workflow Tips

1. Run `make agent-verify` after every change
2. When adding a new generator: add to `generators/`, wire in `cli.py`, add tests
3. When adding a new template: add `.j2` file, update the relevant generator's `_get_template_name()`
4. Test generators against real projects: `harness analyze ../some-project`

## Context Budget Guidance

**Read first**:
1. `src/harness/models.py` — understand the data model
2. `src/harness/analyzer.py` — understand what detection produces
3. The relevant generator for your task

**Skip**:
- `templates/` — only read if modifying template content
- `tests/` — only if debugging test failures
