# harness

Engineer the environment around AI agents.

`harness` analyzes any software project and generates the scaffolding that AI coding agents need to operate reliably:

- **CLAUDE.md / AGENTS.md** — machine-readable project context
- **Makefile** with `agent-verify` / `agent-check` targets
- **.mcp.json** — MCP tool boundary policy
- **.harness/** — session state: `init.sh`, `handoff.md`, `spec.md`
- **Test scaffold** — pytest/go test/jest baseline

## Install

```bash
# requires Python 3.11+
uv tool install harness
```

Or from source:

```bash
git clone https://github.com/harness-eng/harness
cd harness
uv sync
uv tool install .
```

## Usage

```bash
# Analyze a project (no writes)
harness analyze /path/to/project

# Full init — generate all artifacts
harness init /path/to/project

# Score harness completeness (0-100)
harness check /path/to/project

# Generate individual artifacts
harness generate context /path/to/project      # CLAUDE.md + AGENTS.md
harness generate makefile /path/to/project     # Makefile
harness generate mcp /path/to/project          # .mcp.json
harness generate state /path/to/project        # .harness/
harness generate tests /path/to/project        # test scaffold

# Use Claude API for richer, project-specific CLAUDE.md
ANTHROPIC_API_KEY=sk-... harness init --ai /path/to/project

# Upgrade existing harness (merge-safe)
harness upgrade /path/to/project
```

## What Gets Generated

### CLAUDE.md

A machine-readable specification that agents read before making changes. Covers: tech stack, key commands, critical files, patterns, testing approach, context budget guidance.

### Makefile targets

```makefile
make agent-verify    # FAST: lint + test (primary feedback loop)
make agent-check     # FULL: build + lint + test (pre-handoff)
make agent-context   # Print project summary for handoffs
```

### .mcp.json

MCP server config with explicit tool boundaries — filesystem access scoped to the project root, shell limited to `make` targets.

### .harness/

```
.harness/
├── init.sh       # Environment setup script
├── handoff.md    # Session handoff template
└── spec.md       # Task specification template
```

## Supported Stacks

| Language   | Frameworks                | Package Managers        | Test Frameworks     |
|------------|---------------------------|-------------------------|---------------------|
| Python     | FastAPI, Flask, Django    | uv, poetry, pip         | pytest              |
| Go         | Gin, Fiber                | go mod                  | go test             |
| TypeScript | Next.js, React, Express   | npm, yarn, pnpm         | jest, vitest        |

## Development

```bash
uv sync
uv run pytest tests/ -v
```

## License

MIT
