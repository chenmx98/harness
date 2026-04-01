"""Tests for the analyzer module."""
from harness.analyzer import analyze, detect_language
from harness.models import Language


def test_analyze_self(tmp_path):
    """Test analyzing a simple Python project."""
    # Create a minimal Python project
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "myproj"\n\n[tool.pytest.ini_options]\n')
    (tmp_path / "main.py").write_text("def main(): pass\n")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_main.py").write_text("def test_main(): pass\n")

    info = analyze(tmp_path)

    assert info.name == tmp_path.name
    assert info.stack.primary_language == Language.PYTHON
    assert info.stack.has_tests is True


def test_analyze_go_project(tmp_path):
    """Test analyzing a Go project."""
    (tmp_path / "go.mod").write_text("module example.com/myapp\n\ngo 1.21\n")
    (tmp_path / "main.go").write_text('package main\n\nfunc main() {}\n')
    (tmp_path / "main_test.go").write_text('package main\n\nimport "testing"\n\nfunc TestMain(t *testing.T) {}\n')

    info = analyze(tmp_path)

    assert info.stack.primary_language == Language.GO
    assert info.stack.has_tests is True


def test_detect_language_python(tmp_path):
    (tmp_path / "app.py").write_text("x = 1")
    (tmp_path / "utils.py").write_text("y = 2")

    langs, primary = detect_language(tmp_path)
    assert primary == Language.PYTHON


def test_detect_language_go(tmp_path):
    (tmp_path / "go.mod").write_text("module test")
    (tmp_path / "main.go").write_text("package main")

    langs, primary = detect_language(tmp_path)
    assert primary == Language.GO


def test_gaps_empty_project(tmp_path):
    """Empty project should have all gaps."""
    (tmp_path / "main.py").write_text("x = 1")
    info = analyze(tmp_path)

    assert len(info.gaps) > 0


def test_no_gaps_fully_harnessed(tmp_path):
    """A fully harnessed project should have no gaps."""
    # Create all required artifacts
    (tmp_path / "CLAUDE.md").write_text("# CLAUDE")
    (tmp_path / "AGENTS.md").write_text("# AGENTS")
    (tmp_path / ".mcp.json").write_text("{}")
    (tmp_path / "Makefile").write_text("agent-verify:\n\techo done\n")
    harness_dir = tmp_path / ".harness"
    harness_dir.mkdir()
    (harness_dir / "init.sh").write_text("#!/bin/bash\n")
    (harness_dir / "handoff.md").write_text("# Handoff\n")
    (harness_dir / "spec.md").write_text("# Spec\n")
    (tmp_path / "main.py").write_text("x = 1")

    info = analyze(tmp_path)
    assert len(info.gaps) == 0
