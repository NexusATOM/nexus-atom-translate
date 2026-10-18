"""Opt-in test against a user-provided private APL checkout; never fetch credentials."""

import asyncio
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest


def test_geos_handoff_bridge_uses_apl_event_capability():
    script = Path(__file__).resolve().parents[2] / "examples" / "translation" / "apl_demo.py"
    module_spec = importlib.util.spec_from_file_location("apl_demo_bridge_test", script)
    demo = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(demo)
    emitted = []

    class Capability:
        def emit_now(self, event_type, **payload):
            emitted.append((event_type, payload))

    class State:
        event_capability = Capability()

    class Runtime:
        handoff_sink = None

    runtime = Runtime()
    demo.attach_geos_handoffs(State(), runtime)
    runtime.handoff_sink({"agent": "ValidationAgent", "task_id": "ppm.1.specialist"})
    assert emitted == [
        (
            "geos.agent.handoff",
            {
                "agent_name": "ValidationAgent",
                "handoff": {"agent": "ValidationAgent", "task_id": "ppm.1.specialist"},
            },
        )
    ]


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


def test_apl_delegates_optional_curator_after_translation(tmp_path):
    checkout = os.environ.get("NEXUS_APL_CHECKOUT")
    if not checkout:
        pytest.skip("Private APL checkout required: set NEXUS_APL_CHECKOUT")
    pytest.importorskip("pydantic_ai")
    script = Path(__file__).resolve().parents[2] / "examples" / "translation" / "apl_demo.py"
    module_spec = importlib.util.spec_from_file_location("apl_demo_curator_test", script)
    demo = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(demo)

    class Curator:
        capabilities = "Stage a lesson after a completed translation."

        def __init__(self, state):
            self.state = state

        async def run(self, task):
            assert (
                self.state.translation_results[task]["receipt"]["execution_status"] == "completed"
            )
            self.state.curation_results[task] = {"status": "staged_unapproved"}
            return "Lesson staged; current acceptance unchanged"

    report = asyncio.run(
        demo.main(Path(checkout), tmp_path / "with-curator", curation_factory=Curator)
    )
    assert report["curation"] == {"status": "staged_unapproved"}
    assert report["result"]["candidate_status"] == "validated"
