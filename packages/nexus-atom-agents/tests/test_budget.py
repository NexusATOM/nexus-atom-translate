import asyncio
from concurrent.futures import ThreadPoolExecutor

import pytest
from nexus_atom_core import Task

from nexus_atom_agents import AgentContext, AgentResult
from nexus_atom_agents.budget import (
    BudgetedRuntime,
    CallAlreadyReserved,
    CallBudgetExhausted,
    CallLedger,
)

CONFIG = {"model": "test", "condition": "single", "reasoning": "medium"}
DIGEST = "a" * 64


def ledger(tmp_path, calls=2, config=None):
    return CallLedger(tmp_path / "budget.sqlite", max_calls=calls, configuration=config or CONFIG)


def test_restart_unknown_outcome_and_no_refund(tmp_path):
    first = ledger(tmp_path, 1)
    reservation = first.reserve("trial1.translate", DIGEST)
    restarted = ledger(tmp_path, 1)
    assert restarted.snapshot()["calls"][0]["status"] == "reserved"
    with pytest.raises(CallAlreadyReserved):
        restarted.reserve("trial1.translate", DIGEST)
    with pytest.raises(CallBudgetExhausted):
        restarted.reserve("trial2.translate", DIGEST)
    with pytest.raises(ValueError, match="Confirm"):
        restarted.mark_interrupted(reservation, confirmed_process_stopped=False)
    restarted.mark_interrupted(reservation, confirmed_process_stopped=True)
    assert restarted.snapshot()["remaining_calls"] == 0
    with pytest.raises(CallBudgetExhausted):
        restarted.reserve("trial2.translate", DIGEST)


def test_budget_and_configuration_immutable(tmp_path):
    ledger(tmp_path)
    with pytest.raises(ValueError, match="cannot change"):
        ledger(tmp_path, 3)
    with pytest.raises(ValueError, match="cannot change"):
        ledger(tmp_path, config={"model": "different"})


def test_concurrent_connections_never_overbook(tmp_path):
    ledger(tmp_path, 3)

    def reserve(index):
        try:
            ledger(tmp_path, 3).reserve(f"trial-{index}", DIGEST)
            return True
        except CallBudgetExhausted:
            return False

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert sum(pool.map(reserve, range(20))) == 3
    assert ledger(tmp_path, 3).snapshot()["consumed_calls"] == 3


class Stub:
    def __init__(self, outcome):
        self.calls, self.outcome = 0, outcome

    async def execute(self, *args):
        self.calls += 1
        if isinstance(self.outcome, BaseException):
            raise self.outcome
        return self.outcome


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "outcome,status",
    [
        (AgentResult(proposal={}, rationale="fake", runtime="fake"), "completed"),
        (RuntimeError("fake failure"), "failed"),
        (asyncio.CancelledError(), "cancelled"),
    ],
)
async def test_wrapper_reserves_before_dispatch_and_retains_outcomes(tmp_path, outcome, status):
    store = ledger(tmp_path, 1)
    stub = Stub(outcome)
    runtime = BudgetedRuntime(stub, store)
    task = Task(id="trial1.generate", capability="translate")
    context = AgentContext(objective="test", directory=tmp_path)
    if isinstance(outcome, BaseException):
        with pytest.raises(type(outcome)):
            await runtime.execute(task, context, [])
    else:
        assert await runtime.execute(task, context, []) == outcome
    row = store.snapshot()["calls"][0]
    assert row["status"] == status
    assert bool(row["result_sha256"]) == (status == "completed")
    assert bool(row["usage"]) == (status == "completed")
    with pytest.raises(CallAlreadyReserved):
        await BudgetedRuntime(stub, ledger(tmp_path, 1)).execute(task, context, [])
    assert stub.calls == 1
    with pytest.raises(ValueError, match="terminal"):
        store.finish(row["reservation_id"], error_type="Failure")
