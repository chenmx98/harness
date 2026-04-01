from __future__ import annotations
from pathlib import Path
from ..models import ProjectInfo, Language


PYTEST_SCAFFOLD = '''"""
Tests for {project_name}

Add your tests here. Run with: make test (or make agent-verify for fast feedback)
"""


def test_placeholder():
    """Replace this with real tests."""
    assert True
'''

GO_TEST_SCAFFOLD = '''package {package_name}_test

import (
\t"testing"
)

func TestPlaceholder(t *testing.T) {{
\t// Replace this with real tests
\tt.Log("placeholder test")
}}
'''

JEST_SCAFFOLD = '''/**
 * Tests for {project_name}
 * Run with: make test (or make agent-verify for fast feedback)
 */

describe('{project_name}', () => {{
  it('placeholder test', () => {{
    // Replace this with real tests
    expect(true).toBe(true);
  }});
}});
'''

PYTEST_INI = '''[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py", "*_test.py"]
python_classes = ["Test*"]
python_functions = ["test_*"]
addopts = "-v --tb=short"
'''


def generate(project: ProjectInfo, dry_run: bool = False) -> list[tuple[Path, str]]:
    """Generate test scaffold. Returns list of (path, action)."""
    results = []

    if project.stack.has_tests and len(project.test_files) > 3:
        return [(project.path / "tests", "skipped (substantial tests already exist)")]

    lang = project.stack.primary_language
    tests_dir = project.path / "tests"

    if lang == Language.PYTHON:
        if not dry_run:
            tests_dir.mkdir(exist_ok=True)

        init_file = tests_dir / "__init__.py"
        if not init_file.exists():
            if not dry_run:
                init_file.write_text("")
            results.append((init_file, "created"))

        test_file = tests_dir / f"test_{project.name.replace('-', '_').replace(' ', '_')}.py"
        if not test_file.exists():
            content = PYTEST_SCAFFOLD.format(project_name=project.name)
            if not dry_run:
                test_file.write_text(content)
            results.append((test_file, "created"))

        # Add pytest config to pyproject.toml if it exists and doesn't have it
        pyproject = project.path / "pyproject.toml"
        if pyproject.exists():
            existing = pyproject.read_text()
            if 'pytest.ini_options' not in existing:
                if not dry_run:
                    pyproject.write_text(existing.rstrip() + "\n\n" + PYTEST_INI)
                results.append((pyproject, "updated (added pytest config)"))

    elif lang == Language.GO:
        # Go tests live next to source files
        pkg_name = project.name.replace('-', '_').replace(' ', '_')
        test_file = project.path / f"{pkg_name}_test.go"
        if not test_file.exists():
            content = GO_TEST_SCAFFOLD.format(package_name=pkg_name)
            if not dry_run:
                test_file.write_text(content)
            results.append((test_file, "created"))

    elif lang in (Language.TYPESCRIPT, Language.JAVASCRIPT):
        if not dry_run:
            tests_dir.mkdir(exist_ok=True)

        test_file = tests_dir / f"{project.name.replace('-', '_')}.test.ts"
        if not test_file.exists():
            content = JEST_SCAFFOLD.format(project_name=project.name)
            if not dry_run:
                test_file.write_text(content)
            results.append((test_file, "created"))

    return results
