import asyncio
import hashlib
import json
from pathlib import Path

import pytest

from nexus_atom_translation import (
    APLTranslationAgent,
    FortranAxpyFixture,
    JaxAxpyBackend,
    Source,
    TranslationRequest,
    TranslationService,
    TranslationState,
)
from nexus_atom_translation.backends import SOURCE


class FastModel:
    name = "fixture"
    policy = "test-v1"
    version = "1"
    source_name = "source.f90"
    calls = 0

    async def validate(self, directory, seconds, backend):
        self.calls += 1
        return {"passed": True, "max_absolute_error": 0.0}


@pytest.fixture
def setup(tmp_path):
    source = tmp_path / "inputs"
    source.mkdir()
    (source / "axpy.f90").write_text(SOURCE)
    model = FastModel()
    service = TranslationService(
        tmp_path / "state", source, models={"fixture": model}, backends={"jax": JaxAxpyBackend()}
    )
    request = TranslationRequest(
        request_id="r1",
        idempotency_key="key1",
        apl_run_id="apl1",
        model="fixture",
        backend="jax",
        source=Source(
            path="axpy.f90",
            sha256=hashlib.sha256(SOURCE.encode()).hexdigest(),
            revision="fixture-v1",
        ),
        validation_policy="test-v1",
    )
    yield service, request, model
    service.close()


async def test_idempotency_resume_and_policy_identity(setup):
    s, r, m = setup
    receipt = s.submit(r)
    assert s.submit(r) == receipt
    result = await s.run(receipt.job_id)
    assert result.target_met
    assert await s.run(receipt.job_id) == result
    assert m.calls == 1
    restarted = TranslationService(s.root, s.source_root, models=s.models, backends=s.backends)
    try:
        assert await restarted.run(receipt.job_id) == result
    finally:
        restarted.close()
    with pytest.raises(ValueError, match="different content"):
        s.submit(r.model_copy(update={"wall_seconds": 90}))


async def test_translation_request_without_wall_deadline(setup):
    service, request, model = setup

    async def validate(directory, seconds, backend):
        assert seconds is None
        return {"passed": True, "max_absolute_error": 0.0}

    model.validate = validate
    unlimited = TranslationRequest.model_validate(
        {**request.model_dump(mode="json"), "wall_seconds": None}
    )
    receipt = service.submit(unlimited)
    result = await service.run(receipt.job_id)
    assert result.target_met


@pytest.mark.parametrize(
    "update",
    [
        {"model": "ecco"},
        {"backend": "julia"},
        {"validation_policy": "relaxed"},
        {"source": Source(path="../axpy.f90", sha256="0" * 64, revision="bad")},
        {"source": Source(path="axpy.f90", sha256="0" * 64, revision="bad")},
    ],
)
def test_request_rejects_unapproved_inputs(setup, update):
    s, r, _ = setup
    with pytest.raises(ValueError):
        s.submit(r.model_copy(update=update))


async def test_apl_completion_is_independent_of_prose_and_mutable_state(setup):
    s, r, _ = setup
    state = TranslationState(translation_requests={"r1": r})
    adapter = APLTranslationAgent(state, s)
    state.translation_results["r1"] = {"target_met": True}
    with pytest.raises(ValueError, match="not executed"):
        adapter.require_completed(["r1"])
    await adapter.run("r1")
    assert adapter.require_completed(["r1"], require_validated=True)[0].target_met
    state.translation_results["r1"]["target_met"] = False
    assert adapter.require_completed(["r1"], require_validated=True)[0].target_met
    state.translation_requests["r1"] = r.model_copy(update={"validation_policy": "relaxed"})
    with pytest.raises(ValueError):
        adapter.require_completed(["r1"])


async def test_rejected_candidate_not_success(setup):
    s, r, m = setup

    async def reject(directory, seconds, backend):
        return {"passed": False, "max_absolute_error": 1.0}

    m.validate = reject
    state = TranslationState(translation_requests={"r1": r})
    adapter = APLTranslationAgent(state, s)
    await adapter.run("r1")
    result = adapter.require_completed(["r1"])[0]
    assert result.receipt.execution_status == "completed"
    assert result.candidate_status == "rejected" and not result.target_met
    with pytest.raises(ValueError, match="not validated"):
        adapter.require_completed(["r1"], require_validated=True)


async def test_corrupt_evidence_and_source_fail_closed(setup):
    s, r, _ = setup
    receipt = s.submit(r)
    result = await s.run(receipt.job_id)
    (Path(result.artifact_root) / "candidate.py").write_text("tampered")
    with pytest.raises(ValueError, match="corrupted"):
        s.result(receipt.job_id)


async def test_corrupt_source_snapshot_before_execution(setup):
    s, r, m = setup
    receipt = s.submit(r)
    (s.root / "requests" / receipt.job_id / "source.f90").write_text("tampered")
    with pytest.raises(ValueError, match="integrity"):
        await s.run(receipt.job_id)
    assert m.calls == 0


def test_unsupported_fortran_never_silently_translates():
    b = JaxAxpyBackend()
    with pytest.raises(ValueError, match="Unsupported"):
        b.translate(SOURCE.replace("a*x(i)+y(i)", "a*x(i)-y(i)"))
    assert "jax.jit" in b.translate("! comment\n" + SOURCE)


async def test_timeout_and_duplicate_worker(setup):
    s, r, m = setup
    entered = asyncio.Event()

    async def slow(directory, seconds, backend):
        entered.set()
        await asyncio.sleep(60)

    m.validate = slow
    receipt = s.submit(r.model_copy(update={"wall_seconds": 0.15}))
    task = asyncio.create_task(s.run(receipt.job_id))
    await entered.wait()
    with pytest.raises(RuntimeError, match="active"):
        await s.run(receipt.job_id)
    result = await task
    assert result.receipt.execution_status == "failed" and not result.target_met


async def test_cancel_and_recover_requires_confirmation_and_budget(setup):
    s, r, m = setup
    entered = asyncio.Event()
    original = m.validate

    async def slow(directory, seconds, backend):
        entered.set()
        await asyncio.sleep(60)

    m.validate = slow
    receipt = s.submit(r.model_copy(update={"max_attempts": 2}))
    task = asyncio.create_task(s.run(receipt.job_id))
    await entered.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert s.status(receipt.job_id).execution_status == "interrupted"
    with pytest.raises(ValueError, match="Confirm"):
        await s.recover(receipt.job_id)
    await s.recover(receipt.job_id, previous_processes_stopped=True)
    history = s.store.history(f"{receipt.job_id}-1")
    assert len(history) == 1 and history[0].status == "interrupted"
    m.validate = original
    result = await s.run(receipt.job_id)
    assert result.target_met and result.receipt.attempt == 2


async def test_receipt_publication_crash_reconciles_without_rerunning(setup, monkeypatch):
    s, r, m = setup
    receipt = s.submit(r)
    finish = s._finish

    def crash(*args):
        raise RuntimeError("simulated receipt commit crash")

    monkeypatch.setattr(s, "_finish", crash)
    with pytest.raises(RuntimeError, match="commit crash"):
        await s.run(receipt.job_id)
    monkeypatch.setattr(s, "_finish", finish)
    result = await s.recover(receipt.job_id, previous_processes_stopped=True)
    assert result.target_met and m.calls == 1
    assert await s.run(receipt.job_id) == result


async def test_queued_cancel_and_implementation_pin(setup):
    s, r, _ = setup
    receipt = s.submit(r)
    s.backends["jax"].version = "2"
    with pytest.raises(ValueError, match="Implementation changed"):
        await s.run(receipt.job_id)
    cancelled = s.cancel_queued(receipt.job_id)
    assert cancelled.receipt.execution_status == "cancelled"
    assert await s.run(receipt.job_id) == cancelled


@pytest.mark.parametrize("wrong", [False, True])
async def test_real_fortran_jax_reference_and_negative_control(tmp_path, wrong):
    import shutil

    pytest.importorskip("jax")
    if not shutil.which("gfortran"):
        pytest.skip("GNU Fortran required")
    source = tmp_path / "inputs"
    source.mkdir()
    (source / "axpy.f90").write_text(SOURCE)

    class WrongBackend(JaxAxpyBackend):
        def translate(self, source):
            return super().translate(source).replace("* x + y", "* x - y")

    backend = WrongBackend() if wrong else JaxAxpyBackend()
    s = TranslationService(
        tmp_path / "state",
        source,
        models={"fixture": FortranAxpyFixture()},
        backends={"jax": backend},
    )
    try:
        r = TranslationRequest(
            request_id="real",
            idempotency_key="real",
            apl_run_id="offline",
            model="fixture",
            backend="jax",
            source=Source(
                path="axpy.f90",
                sha256=hashlib.sha256(SOURCE.encode()).hexdigest(),
                revision="fixture-v1",
            ),
            validation_policy="axpy-f64-v1",
        )
        result = await s.run(s.submit(r).job_id)
        assert result.receipt.execution_status == "completed", result.error
        assert result.target_met is (not wrong)
        assert result.candidate_status == ("rejected" if wrong else "validated")
        observations = json.loads((Path(result.artifact_root) / "observations.json").read_text())
        assert len(observations["cases"]) == 6
        assert all(len(c["steady_seconds"]) == 5 for c in observations["cases"])
    finally:
        s.close()
