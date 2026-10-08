"""Opt-in test against a user-provided private APL checkout; never fetch credentials."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest


def test_real_apl_delegation_and_completion_gate(tmp_path):
    checkout = os.environ.get("NEXUS_APL_CHECKOUT")
    if not checkout:
        pytest.skip("Private APL checkout required: set NEXUS_APL_CHECKOUT")
    pytest.importorskip("pydantic_ai")
    script = Path(__file__).resolve().parents[2] / "examples" / "translation" / "apl_demo.py"
    before = subprocess.check_output(["git", "-C", checkout, "status", "--porcelain"])
    subprocess.run(
        [
            sys.executable,
            str(script),
            "--apl-checkout",
            checkout,
            "--output",
            str(tmp_path / "demo"),
        ],
        check=True,
        timeout=120,
    )
    assert subprocess.check_output(["git", "-C", checkout, "status", "--porcelain"]) == before
    report = json.loads((tmp_path / "demo" / "report.json").read_text())
    assert report["rejected_unexecuted_success_claims"] == 1
    assert report["completed_resume_unchanged"]
    assert report["result"]["candidate_status"] == "validated"
