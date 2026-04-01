# Agent Guide: harness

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
