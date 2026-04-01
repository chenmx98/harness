"""Tests for the generator modules."""
import json
from harness.analyzer import analyze
from harness.generators import makefile, mcp, state, tests as test_gen, context
from harness.models import ProjectInfo


def make_python_project(tmp_path) -> ProjectInfo:
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "myapp"\ndependencies = ["fastapi"]\n')
    (tmp_path / "main.py").write_text("from fastapi import FastAPI\napp = FastAPI()\n")
    return analyze(tmp_path)


def make_go_project(tmp_path) -> ProjectInfo:
    (tmp_path / "go.mod").write_text("module example.com/myapp\n\ngo 1.21\n")
    (tmp_path / "main.go").write_text('package main\n\nfunc main() {}\n')
    return analyze(tmp_path)


class TestMakefileGenerator:
    def test_creates_new_makefile(self, tmp_path):
        info = make_python_project(tmp_path)
        path, action = makefile.generate(info)
        assert path.exists()
        assert action == "created"
        content = path.read_text()
        assert "agent-verify" in content
        assert "agent-check" in content

    def test_merges_existing_makefile(self, tmp_path):
        info = make_python_project(tmp_path)
        # Create existing Makefile with custom target
        (tmp_path / "Makefile").write_text("my-custom-target:\n\techo custom\n")
        path, action = makefile.generate(info)
        content = path.read_text()
        assert "my-custom-target" in content
        assert "agent-verify" in content
        assert "merged" in action

    def test_go_makefile(self, tmp_path):
        info = make_go_project(tmp_path)
        path, action = makefile.generate(info)
        content = path.read_text()
        assert "go build" in content
        assert "go test" in content

    def test_dry_run(self, tmp_path):
        info = make_python_project(tmp_path)
        path, action = makefile.generate(info, dry_run=True)
        assert not (tmp_path / "Makefile").exists()


class TestMCPGenerator:
    def test_creates_mcp_json(self, tmp_path):
        info = make_python_project(tmp_path)
        path, action = mcp.generate(info)
        assert path.exists()
        assert action == "created"
        data = json.loads(path.read_text())
        assert "mcpServers" in data
        assert "filesystem" in data["mcpServers"]

    def test_skips_existing(self, tmp_path):
        info = make_python_project(tmp_path)
        (tmp_path / ".mcp.json").write_text('{"existing": true}')
        path, action = mcp.generate(info)
        assert "skipped" in action


class TestStateGenerator:
    def test_creates_harness_dir(self, tmp_path):
        info = make_python_project(tmp_path)
        state.generate(info)

        harness_dir = tmp_path / ".harness"
        assert harness_dir.is_dir()
        assert (harness_dir / "init.sh").exists()
        assert (harness_dir / "handoff.md").exists()
        assert (harness_dir / "spec.md").exists()

    def test_init_sh_is_executable(self, tmp_path):
        info = make_python_project(tmp_path)
        state.generate(info)
        init_sh = tmp_path / ".harness" / "init.sh"
        assert init_sh.stat().st_mode & 0o111


class TestTestGenerator:
    def test_creates_test_scaffold_python(self, tmp_path):
        info = make_python_project(tmp_path)
        test_gen.generate(info)

        tests_dir = tmp_path / "tests"
        assert tests_dir.is_dir()
        test_files = list(tests_dir.glob("test_*.py"))
        assert len(test_files) > 0

    def test_skips_substantial_tests(self, tmp_path):
        info = make_python_project(tmp_path)
        tests_dir = tmp_path / "tests"
        tests_dir.mkdir()
        for i in range(5):
            (tests_dir / f"test_module{i}.py").write_text(f"def test_{i}(): pass\n")
        # Re-analyze with tests
        info = analyze(tmp_path)
        results = test_gen.generate(info)
        assert any("skipped" in str(action) for _, action in results)


class TestContextGenerator:
    def test_creates_claude_md(self, tmp_path):
        info = make_python_project(tmp_path)
        context.generate(info, ai=False)

        claude_md = tmp_path / "CLAUDE.md"
        assert claude_md.exists()
        content = claude_md.read_text()
        assert "# " in content  # Has a heading

    def test_creates_agents_md(self, tmp_path):
        info = make_python_project(tmp_path)
        context.generate(info, ai=False)

        assert (tmp_path / "AGENTS.md").exists()

    def test_skips_existing_claude_md(self, tmp_path):
        info = make_python_project(tmp_path)
        (tmp_path / "CLAUDE.md").write_text("# Existing")
        results = context.generate(info, ai=False)

        skipped = [a for _, a in results if "skipped" in a]
        assert len(skipped) >= 1
