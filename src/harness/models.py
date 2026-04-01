from __future__ import annotations
from enum import Enum
from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field


class Language(str, Enum):
    PYTHON = "python"
    GO = "go"
    TYPESCRIPT = "typescript"
    JAVASCRIPT = "javascript"
    SWIFT = "swift"
    UNKNOWN = "unknown"


class Framework(str, Enum):
    FASTAPI = "fastapi"
    FLASK = "flask"
    DJANGO = "django"
    GIN = "gin"
    FIBER = "fiber"
    NEXTJS = "nextjs"
    REACT = "react"
    EXPRESS = "express"
    NONE = "none"
    UNKNOWN = "unknown"


class PackageManager(str, Enum):
    UV = "uv"
    POETRY = "poetry"
    PIP = "pip"
    GO_MOD = "go_mod"
    NPM = "npm"
    YARN = "yarn"
    PNPM = "pnpm"
    UNKNOWN = "unknown"


class TestFramework(str, Enum):
    PYTEST = "pytest"
    GO_TEST = "go_test"
    JEST = "jest"
    VITEST = "vitest"
    UNITTEST = "unittest"
    NONE = "none"


class ProjectType(str, Enum):
    API = "api"
    FRONTEND = "frontend"
    CLI = "cli"
    LIBRARY = "library"
    MONOREPO = "monorepo"
    IOS = "ios"
    FULLSTACK = "fullstack"
    UNKNOWN = "unknown"


class DetectedStack(BaseModel):
    languages: list[Language] = Field(default_factory=list)
    primary_language: Language = Language.UNKNOWN
    framework: Framework = Framework.UNKNOWN
    package_manager: PackageManager = PackageManager.UNKNOWN
    test_framework: TestFramework = TestFramework.NONE
    has_tests: bool = False
    has_makefile: bool = False
    makefile_targets: list[str] = Field(default_factory=list)
    has_docker_compose: bool = False
    has_ci: bool = False
    ci_type: Optional[str] = None


class HarnessArtifacts(BaseModel):
    has_claude_md: bool = False
    has_agents_md: bool = False
    has_mcp_json: bool = False
    has_harness_dir: bool = False
    has_init_sh: bool = False
    has_handoff_md: bool = False
    has_spec_md: bool = False
    has_agent_verify: bool = False


class ProjectInfo(BaseModel):
    path: Path
    name: str
    project_type: ProjectType = ProjectType.UNKNOWN
    stack: DetectedStack = Field(default_factory=DetectedStack)
    artifacts: HarnessArtifacts = Field(default_factory=HarnessArtifacts)
    entry_points: list[Path] = Field(default_factory=list)
    test_files: list[Path] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)


class HarnessCheckItem(BaseModel):
    name: str
    description: str
    passed: bool
    points: int
    max_points: int
    fix_command: Optional[str] = None


class HarnessReport(BaseModel):
    project: ProjectInfo
    score: int
    max_score: int
    checks: list[HarnessCheckItem] = Field(default_factory=list)

    @property
    def percentage(self) -> int:
        if self.max_score == 0:
            return 0
        return round(self.score / self.max_score * 100)
