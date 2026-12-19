"""Device README pages must match scripts/readme_from_template.py."""

from __future__ import annotations

import importlib.util
import io
import sys
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "readme_from_template.py"
WORKFLOW = ROOT / ".github" / "workflows" / "validate.yml"
PRE_COMMIT = ROOT / ".pre-commit-config.yaml"


def _load_writer():
    spec = importlib.util.spec_from_file_location(
        "readme_from_template_under_test", SCRIPT
    )
    module = importlib.util.module_from_spec(spec)
    if spec.loader is None:
        raise RuntimeError("could not load readme_from_template")
    spec.loader.exec_module(module)
    return module


def expect(ok: object, detail: object = "") -> None:
    """Fail the test without a bare assert (bandit)."""
    if not ok:
        raise AssertionError(detail or "expected condition failed")


def test_device_readmes_match_the_writer() -> None:
    writer = _load_writer()
    output = io.StringIO()
    with (
        patch.object(sys, "argv", ["readme_from_template.py"]),
        redirect_stdout(output),
    ):
        code = writer.main()
    text = output.getvalue()
    expect(code == 0, text)
    expect("0 unmarked, 0 differ" in text, text)
    expect("no page" not in text, text)


def test_writer_check_is_in_the_gate_and_pre_commit() -> None:
    workflow = WORKFLOW.read_text(encoding="utf-8")
    pre_commit = PRE_COMMIT.read_text(encoding="utf-8")
    expect("scripts/readme_from_template.py" in workflow, "validate.yml")
    expect("readme-from-template" in pre_commit, "pre-commit hook")
    expect("scripts/readme_from_template.py" in pre_commit, "pre-commit entry")


def test_check_fails_when_a_template_has_no_page() -> None:
    writer = _load_writer()
    with (
        patch.object(writer, "pages_by_path", return_value=({}, ["ghost_device"])),
        patch.object(sys, "argv", ["readme_from_template.py"]),
    ):
        expect(writer.main() == 1, "missing page fails the check")
