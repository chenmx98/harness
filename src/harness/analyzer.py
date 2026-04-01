from __future__ import annotations
import re
from pathlib import Path
from .models import (
    Language, Framework, PackageManager, TestFramework, ProjectType,
    DetectedStack, HarnessArtifacts, ProjectInfo
)


def detect_language(path: Path) -> tuple[list[Language], Language]:
    counts: dict[Language, int] = {}

    extensions = {
        '.py': Language.PYTHON,
        '.go': Language.GO,
        '.ts': Language.TYPESCRIPT,
        '.tsx': Language.TYPESCRIPT,
        '.js': Language.JAVASCRIPT,
        '.jsx': Language.JAVASCRIPT,
        '.swift': Language.SWIFT,
    }

    # Also check lock files / config files for language hints
    if (path / 'go.mod').exists():
        counts[Language.GO] = counts.get(Language.GO, 0) + 100
    if (path / 'pyproject.toml').exists() or (path / 'setup.py').exists() or (path / 'requirements.txt').exists():
        counts[Language.PYTHON] = counts.get(Language.PYTHON, 0) + 100
    if (path / 'package.json').exists():
        counts[Language.TYPESCRIPT] = counts.get(Language.TYPESCRIPT, 0) + 50

    # Count source files
    for p in path.rglob('*'):
        if p.is_file() and not any(part.startswith('.') for part in p.parts[len(path.parts):]):
            lang = extensions.get(p.suffix)
            if lang:
                counts[lang] = counts.get(lang, 0) + 1

    if not counts:
        return [Language.UNKNOWN], Language.UNKNOWN

    sorted_langs = sorted(counts.items(), key=lambda x: x[1], reverse=True)
    languages = [lang for lang, _ in sorted_langs if lang != Language.UNKNOWN]
    primary = languages[0] if languages else Language.UNKNOWN
    return languages, primary


def detect_framework(path: Path, primary_lang: Language) -> Framework:
    if primary_lang == Language.PYTHON:
        # Check pyproject.toml or requirements
        for fname in ['pyproject.toml', 'requirements.txt', 'setup.py']:
            f = path / fname
            if f.exists():
                content = f.read_text(errors='ignore').lower()
                if 'fastapi' in content:
                    return Framework.FASTAPI
                if 'flask' in content:
                    return Framework.FLASK
                if 'django' in content:
                    return Framework.DJANGO

    elif primary_lang == Language.GO:
        gomod = path / 'go.mod'
        if gomod.exists():
            content = gomod.read_text(errors='ignore').lower()
            if 'gin-gonic' in content or 'gin' in content:
                return Framework.GIN
            if 'gofiber' in content:
                return Framework.FIBER

    elif primary_lang in (Language.TYPESCRIPT, Language.JAVASCRIPT):
        pkg = path / 'package.json'
        if pkg.exists():
            content = pkg.read_text(errors='ignore').lower()
            if 'next' in content:
                return Framework.NEXTJS
            if 'react' in content:
                return Framework.REACT
            if 'express' in content:
                return Framework.EXPRESS

    return Framework.NONE


def detect_package_manager(path: Path, primary_lang: Language) -> PackageManager:
    if (path / 'uv.lock').exists() or (path / '.python-version').exists():
        if (path / 'pyproject.toml').exists():
            return PackageManager.UV
    if (path / 'poetry.lock').exists():
        return PackageManager.POETRY
    if (path / 'pyproject.toml').exists() or (path / 'requirements.txt').exists():
        return PackageManager.PIP
    if (path / 'go.mod').exists():
        return PackageManager.GO_MOD
    if (path / 'pnpm-lock.yaml').exists():
        return PackageManager.PNPM
    if (path / 'yarn.lock').exists():
        return PackageManager.YARN
    if (path / 'package-lock.json').exists() or (path / 'package.json').exists():
        return PackageManager.NPM
    return PackageManager.UNKNOWN


def detect_test_framework(path: Path, primary_lang: Language) -> tuple[TestFramework, bool]:
    if primary_lang == Language.PYTHON:
        # Check for pytest
        for fname in ['pyproject.toml', 'pytest.ini', 'setup.cfg']:
            f = path / fname
            if f.exists() and 'pytest' in f.read_text(errors='ignore').lower():
                has_tests = any(path.rglob('test_*.py')) or any(path.rglob('*_test.py'))
                return TestFramework.PYTEST, has_tests
        # Check if pytest is in deps even without explicit config
        for fname in ['pyproject.toml', 'requirements.txt', 'requirements-dev.txt']:
            f = path / fname
            if f.exists() and 'pytest' in f.read_text(errors='ignore').lower():
                has_tests = any(path.rglob('test_*.py')) or any(path.rglob('*_test.py'))
                return TestFramework.PYTEST, has_tests
        # Check for test files
        has_tests = any(path.rglob('test_*.py')) or any(path.rglob('*_test.py'))
        if has_tests:
            return TestFramework.PYTEST, True
        return TestFramework.NONE, False

    elif primary_lang == Language.GO:
        has_tests = any(path.rglob('*_test.go'))
        return (TestFramework.GO_TEST, has_tests) if has_tests else (TestFramework.GO_TEST, False)

    elif primary_lang in (Language.TYPESCRIPT, Language.JAVASCRIPT):
        pkg = path / 'package.json'
        if pkg.exists():
            content = pkg.read_text(errors='ignore').lower()
            if 'vitest' in content:
                has_tests = any(path.rglob('*.test.ts')) or any(path.rglob('*.spec.ts'))
                return TestFramework.VITEST, has_tests
            if 'jest' in content:
                has_tests = any(path.rglob('*.test.ts')) or any(path.rglob('*.test.js'))
                return TestFramework.JEST, has_tests

    return TestFramework.NONE, False


def detect_makefile(path: Path) -> tuple[bool, list[str]]:
    makefile = path / 'Makefile'
    if not makefile.exists():
        return False, []
    content = makefile.read_text(errors='ignore')
    targets = re.findall(r'^([a-zA-Z][a-zA-Z0-9_-]*):', content, re.MULTILINE)
    return True, targets


def detect_project_type(path: Path, primary_lang: Language, framework: Framework) -> ProjectType:
    if framework in (Framework.FASTAPI, Framework.FLASK, Framework.DJANGO, Framework.GIN, Framework.FIBER, Framework.EXPRESS):
        return ProjectType.API
    if framework in (Framework.NEXTJS, Framework.REACT):
        return ProjectType.FRONTEND

    # Check for CLI indicators
    if primary_lang == Language.PYTHON:
        for fname in ['pyproject.toml']:
            f = path / fname
            if f.exists():
                content = f.read_text(errors='ignore')
                if '[project.scripts]' in content or 'typer' in content.lower() or 'click' in content.lower():
                    return ProjectType.CLI

    if primary_lang == Language.GO:
        main_go = path / 'main.go'
        cmd_dir = path / 'cmd'
        if main_go.exists() or cmd_dir.exists():
            return ProjectType.CLI

    # Check for monorepo
    for dir_name in ['packages', 'apps', 'services']:
        if (path / dir_name).is_dir():
            return ProjectType.MONOREPO

    return ProjectType.UNKNOWN


def detect_artifacts(path: Path, makefile_targets: list[str]) -> HarnessArtifacts:
    harness_dir = path / '.harness'
    return HarnessArtifacts(
        has_claude_md=(path / 'CLAUDE.md').exists(),
        has_agents_md=(path / 'AGENTS.md').exists(),
        has_mcp_json=(path / '.mcp.json').exists(),
        has_harness_dir=harness_dir.is_dir(),
        has_init_sh=(harness_dir / 'init.sh').exists(),
        has_handoff_md=(harness_dir / 'handoff.md').exists(),
        has_spec_md=(harness_dir / 'spec.md').exists(),
        has_agent_verify='agent-verify' in makefile_targets,
    )


def compute_gaps(artifacts: HarnessArtifacts) -> list[str]:
    gaps = []
    if not artifacts.has_claude_md:
        gaps.append("CLAUDE.md missing — run: harness generate context .")
    if not artifacts.has_agents_md:
        gaps.append("AGENTS.md missing — run: harness generate context .")
    if not artifacts.has_mcp_json:
        gaps.append(".mcp.json missing — run: harness generate mcp .")
    if not artifacts.has_agent_verify:
        gaps.append("make agent-verify target missing — run: harness generate makefile .")
    if not artifacts.has_harness_dir:
        gaps.append(".harness/ directory missing — run: harness generate state .")
    return gaps


def find_entry_points(path: Path, primary_lang: Language) -> list[Path]:
    entry_points = []
    if primary_lang == Language.PYTHON:
        for candidate in ['main.py', 'app.py', 'server.py', 'src/main.py']:
            p = path / candidate
            if p.exists():
                entry_points.append(p)
        # Also find src/ packages
        src_dir = path / 'src'
        if src_dir.exists():
            for p in src_dir.glob('*/'):
                init = p / '__init__.py'
                if init.exists():
                    entry_points.append(init)
    elif primary_lang == Language.GO:
        for p in path.rglob('main.go'):
            entry_points.append(p)
    elif primary_lang in (Language.TYPESCRIPT, Language.JAVASCRIPT):
        pkg = path / 'package.json'
        if pkg.exists():
            import json
            try:
                data = json.loads(pkg.read_text())
                main = data.get('main') or data.get('module')
                if main:
                    entry_points.append(path / main)
            except Exception:
                pass
    return entry_points


def analyze(path: Path) -> ProjectInfo:
    path = path.resolve()
    name = path.name

    languages, primary_lang = detect_language(path)
    framework = detect_framework(path, primary_lang)
    package_manager = detect_package_manager(path, primary_lang)
    test_framework, has_tests = detect_test_framework(path, primary_lang)
    has_makefile, makefile_targets = detect_makefile(path)
    has_docker = (path / 'docker-compose.yml').exists() or (path / 'docker-compose.yaml').exists()
    has_ci = (path / '.github' / 'workflows').is_dir() or (path / '.gitlab-ci.yml').exists()
    ci_type = None
    if (path / '.github' / 'workflows').is_dir():
        ci_type = 'github-actions'
    elif (path / '.gitlab-ci.yml').exists():
        ci_type = 'gitlab-ci'

    project_type = detect_project_type(path, primary_lang, framework)
    artifacts = detect_artifacts(path, makefile_targets)
    gaps = compute_gaps(artifacts)
    entry_points = find_entry_points(path, primary_lang)

    test_files = []
    if primary_lang == Language.PYTHON:
        test_files = list(path.rglob('test_*.py'))[:10] + list(path.rglob('*_test.py'))[:10]
    elif primary_lang == Language.GO:
        test_files = list(path.rglob('*_test.go'))[:10]
    elif primary_lang in (Language.TYPESCRIPT, Language.JAVASCRIPT):
        test_files = list(path.rglob('*.test.ts'))[:10] + list(path.rglob('*.test.js'))[:10]

    stack = DetectedStack(
        languages=languages,
        primary_language=primary_lang,
        framework=framework,
        package_manager=package_manager,
        test_framework=test_framework,
        has_tests=has_tests,
        has_makefile=has_makefile,
        makefile_targets=makefile_targets,
        has_docker_compose=has_docker,
        has_ci=has_ci,
        ci_type=ci_type,
    )

    return ProjectInfo(
        path=path,
        name=name,
        project_type=project_type,
        stack=stack,
        artifacts=artifacts,
        entry_points=entry_points,
        test_files=test_files,
        gaps=gaps,
    )
