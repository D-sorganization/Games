"""Retired supersession automation must not remain dispatchable (Games #891)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

pytestmark = [pytest.mark.unit, pytest.mark.headless_safe]

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"
RETIRED_NAME = "Jules Supersede Check"
RETIRED_REFERENCE = ".github/workflows/Jules-Supersede-Check.yml"
ROOT = WORKFLOWS.parents[1]
# Jules retirement slice 1: each entry maps a removed file to its workflow name.
RETIRED_FILES = {"Jules-Issue-Mention-Handler.yml": "Jules Issue Mention Handler"}
SCANNED_TREES = (".github", "docs", "scripts", "shared_scripts", "tests", "tools")
SCANNED_SUFFIXES = {".json", ".md", ".py", ".sh", ".toml", ".yaml", ".yml"}


def _definitions() -> list[tuple[str, dict[str, Any]]]:
    """Read only GitHub-discoverable definitions; never execute their steps."""
    paths = sorted([*WORKFLOWS.glob("*.yml"), *WORKFLOWS.glob("*.yaml")])
    assert paths, "workflow inventory must not pass vacuously"
    definitions = []
    for path in paths:
        definition = yaml.safe_load(path.read_text(encoding="utf-8"))
        # PyYAML's YAML 1.1 resolver reads GitHub's unquoted `on` as True.
        if True in definition:
            definition["on"] = definition.pop(True)
        definitions.append((path.name, definition))
    return definitions


def test_retired_superseder_has_no_event_entrypoint() -> None:
    """Neither push nor manual dispatch may start the retired closer."""
    offenders = [
        name
        for name, definition in _definitions()
        if definition.get("name") == RETIRED_NAME and definition.get("on")
    ]
    assert not offenders, f"retired closer remains dispatchable: {offenders}"


def test_no_workflow_calls_retired_superseder() -> None:
    """A reusable-workflow caller must not restore the retired entrypoint."""
    callers = [
        f"{name}:{job_name}"
        for name, definition in _definitions()
        for job_name, job in definition.get("jobs", {}).items()
        if RETIRED_REFERENCE in job.get("uses", "")
    ]
    assert not callers, f"retired closer still has callers: {callers}"


def test_primary_ci_still_accepts_push_and_pull_requests() -> None:
    """Retirement preserves the independent primary test workflow."""
    primary = dict(_definitions())["ci-standard.yml"]
    assert {"push", "pull_request"} <= primary["on"].keys()


def test_retired_workflow_files_are_absent() -> None:
    """A removed Jules-only workflow must not come back."""
    present = [name for name in RETIRED_FILES if (WORKFLOWS / name).exists()]
    assert not present, f"retired workflows restored: {present}"


def test_nothing_references_retired_workflow_files() -> None:
    """No caller, script, document or test may still point at a removed file."""
    paths = [
        *ROOT.glob("*"),
        *(p for t in SCANNED_TREES for p in ROOT.glob(f"{t}/**/*")),
    ]
    needles = [n for file, name in RETIRED_FILES.items() for n in (file[:-4], name)]
    offenders = sorted(
        str(path.relative_to(ROOT))
        for path in set(paths)
        if path.suffix in SCANNED_SUFFIXES
        and path.is_file()
        and path != Path(__file__).resolve()
        # SPEC.md is the retirement record and legitimately names the retired handler.
        and path != ROOT / "SPEC.md"
        and any(
            n in path.read_text(encoding="utf-8", errors="replace") for n in needles
        )
    )
    assert not offenders, f"retired workflows still referenced by: {offenders}"
