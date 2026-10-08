from types import SimpleNamespace

import pytest
from nexus_atom_agents import AgentResult, BudgetedRuntime, CallLedger
from pydantic import ValidationError

from nexus_atom_translation.evidence_workflow import EvidenceAction, EvidenceTranslationBackend


class Worker:
    def __init__(self, independent=False):
        self.requests = []
        self.independent = independent

    async def execute(self, task, context, capabilities):
        self.requests.append(context.evidence)
        step = len(self.requests)
        return AgentResult(
            proposal=dict(
                rationale="Scripted qualification, not model reasoning",
                constraints=[],
                probes=[{"test": "nonconstant"}] if step == 1 else [],
                source="def compute(): return 1\n" if step >= 2 or self.independent else None,
            ),
            runtime="fixture",
            rationale="offline",
        )


class Model:
    source_name = "source.f90"

    def probe_schema(self):
        return {"test": "nonconstant"}

    async def validate_development(self, directory, seconds, backend):
        return dict(passed=True, cases=1, oracle="NEVER_FORWARD")

    async def probe_development(self, directory, seconds, backend, probes):
        return dict(
            passed="return 1" in (directory / backend.output_name).read_text(),
            cases=len(probes),
            oracle="NEVER_FORWARD",
        )

    async def validate(self, *args):
        raise AssertionError("Backend must not invoke final evaluation")


@pytest.mark.asyncio
@pytest.mark.parametrize("arm", ["repair", "checklist", "independent", "team"])
async def test_common_tools_executed_feedback_and_no_final_leakage(tmp_path, arm):
    worker = Worker(arm == "independent")
    ledger = CallLedger(tmp_path / "calls.sqlite", max_calls=4, configuration={"arm": arm})
    backend = EvidenceTranslationBackend(
        "evidence",
        BudgetedRuntime(worker, ledger),
        initial_source="def compute(): return 0\n",
        interface="compute",
        arm=arm,
    )
    context = SimpleNamespace(experiment_id="fixture", remaining=SimpleNamespace(wall_seconds=30))
    result = await backend.translate_in_workspace("original source", tmp_path, Model(), context)
    assert "return 1" in result
    assert ledger.snapshot()["consumed_calls"] == 4
    assert len(worker.requests) == 4
    assert all(r["tool_schema"] == {"test": "nonconstant"} for r in worker.requests)
    assert "NEVER_FORWARD" not in str(worker.requests)
    if arm == "independent":
        assert all(r["history"] == [] for r in worker.requests)
        assert all("return 0" in r["candidate"] for r in worker.requests)
    else:
        assert worker.requests[1]["development_feedback"]["probes"]["passed"] is False


def test_agent_cannot_award_acceptance():
    with pytest.raises(ValidationError):
        EvidenceAction.model_validate(dict(rationale="Trust me", passed=True))


@pytest.mark.asyncio
@pytest.mark.parametrize("arm", ["repair", "checklist", "independent", "team"])
async def test_null_source_explicitly_retains_valid_input_in_every_arm(tmp_path, arm):
    class RetainWorker:
        async def execute(self, task, context, capabilities):
            return AgentResult(
                proposal=dict(
                    rationale="Retain supplied source", constraints=[], probes=[], source=None
                ),
                runtime="fixture",
                rationale="offline",
            )

    initial = "def compute(): return 1\n"
    ledger = CallLedger(tmp_path / "calls.sqlite", max_calls=4, configuration={"arm": arm})
    backend = EvidenceTranslationBackend(
        "retain",
        BudgetedRuntime(RetainWorker(), ledger),
        initial_source=initial,
        interface="compute",
        arm=arm,
    )
    context = SimpleNamespace(experiment_id="retain", remaining=SimpleNamespace(wall_seconds=30))
    assert await backend.translate_in_workspace("original", tmp_path, Model(), context) == initial
    assert ledger.snapshot()["consumed_calls"] == 4
