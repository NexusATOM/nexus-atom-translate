import hashlib
import json
from pathlib import Path

import pytest
from nexus_atom_agents import AgentResult, BudgetedRuntime, CallLedger

from nexus_atom_translation import (
    APLTranslationAgent,
    Source,
    TranslationRequest,
    TranslationService,
    TranslationState,
)
from nexus_atom_translation.agentic import AgenticTranslationBackend
from nexus_atom_translation.backends import SOURCE


class Scripted:
    def __init__(self):
        self.requests = []
        self.tasks = []

    async def execute(self, task, context, capabilities):
        self.tasks.append(task)
        self.requests.append(context.model_dump(mode="json"))
        attempt, role = task.id.split(".")[-2:]
        proposal = {"source": f"def compute(): return {attempt}\n", "passed": True}
        if role in {
            "specialist",
            "adversarial",
            "self_review",
            "self_review_second",
            "performance",
        }:
            proposal = {"review": "Scripted critique; no tests executed", "passed": True}
        return AgentResult(proposal=proposal, rationale="scripted offline fixture", runtime="fake")


class SplitEvaluator:
    name, policy, version, source_name = "split", "split-v1", "1", "source.f90"

    def __init__(self):
        self.development_calls = self.heldout_calls = 0

    async def validate_development(self, directory, seconds, backend):
        self.development_calls += 1
        passed = "return 2" in (directory / "candidate.py").read_text()
        return {
            "passed": passed,
            "failed_cases": [] if passed else ["development-case"],
            "oracle": "must-not-be-forwarded",
        }

    async def validate(self, directory, seconds, backend):
        self.heldout_calls += 1
        return {"passed": False, "max_absolute_error": 1.0, "oracle": "heldout-never-forwarded"}


def setup(
    tmp_path,
    reviewers=(),
    calls=8,
    optimization_objective=None,
    role_guidance=None,
    max_optimization_attempts=1,
    minimum_speedup=1.05,
    require_measured_profile=False,
    seed_candidate=None,
    seed_sha256=None,
    max_output_tokens=8192,
    wall_seconds=120,
):
    provider = Scripted()
    ledger = CallLedger(
        tmp_path / "calls.sqlite", max_calls=calls, configuration={"runtime": "scripted"}
    )
    backend = AgenticTranslationBackend(
        "agentic",
        BudgetedRuntime(provider, ledger),
        interface="compute() -> scalar",
        reviewers=reviewers,
        optimization_objective=optimization_objective,
        max_optimization_attempts=max_optimization_attempts,
        minimum_speedup=minimum_speedup,
        require_measured_profile=require_measured_profile,
        role_guidance=role_guidance,
        seed_candidate=seed_candidate,
        seed_sha256=seed_sha256,
        max_output_tokens=max_output_tokens,
    )
    source = tmp_path / "source"
    source.mkdir()
    (source / "source.f90").write_text(SOURCE)
    model = SplitEvaluator()
    service = TranslationService(
        tmp_path / "state", source, models={"split": model}, backends={"agentic": backend}
    )
    request = TranslationRequest(
        request_id="trial1",
        idempotency_key="trial1",
        apl_run_id="apl",
        model="split",
        backend="agentic",
        validation_policy="split-v1",
        wall_seconds=wall_seconds,
        source=Source(
            path="source.f90",
            sha256=hashlib.sha256(SOURCE.encode()).hexdigest(),
            revision="fixture",
        ),
    )
    state = TranslationState(translation_requests={"trial1": request})
    return service, APLTranslationAgent(state, service), provider, ledger, model


@pytest.mark.asyncio
@pytest.mark.parametrize("wall_seconds", [None, 120])
async def test_agent_tasks_inherit_outer_deadline_without_hidden_default(tmp_path, wall_seconds):
    service, adapter, provider, _, _ = setup(tmp_path, wall_seconds=wall_seconds)
    try:
        await adapter.run("trial1")
        assert provider.tasks
        if wall_seconds is None:
            assert all(task.timeout_seconds is None for task in provider.tasks)
        else:
            assert all(0 < task.timeout_seconds <= wall_seconds for task in provider.tasks)
    finally:
        service.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("invalid_role,reviewers", [("generate", ()), ("revise", ("specialist",))])
async def test_generated_syntax_error_is_repaired_within_candidate_budget(
    tmp_path, invalid_role, reviewers
):
    service, adapter, provider, ledger, model = setup(tmp_path, reviewers=reviewers)
    original_execute = provider.execute

    async def syntax_then_valid(task, context, capabilities):
        attempt, role = task.id.split(".")[-2:]
        if attempt == "1" and role == invalid_role:
            provider.tasks.append(task)
            provider.requests.append(context.model_dump(mode="json"))
            return AgentResult(
                proposal={"source": "def compute(): return )"},
                rationale="scripted syntax error",
                runtime="fake",
            )
        return await original_execute(task, context, capabilities)

    provider.execute = syntax_then_valid
    try:
        await adapter.run("trial1")
        result = adapter.require_completed(["trial1"])[0]
        root = Path(result.artifact_root)
        history = json.loads((root / "agentic-history.json").read_text())
        assert len(history) == 2
        assert history[0]["development"]["failed_cases"][0].startswith("candidate-syntax:")
        assert history[0]["review_roles"] == list(reviewers)
        assert history[1]["development"]["passed"] is True
        assert model.development_calls == 1 and model.heldout_calls == 1
        assert ledger.snapshot()["consumed_calls"] == len(provider.requests)
        assert any(
            failure.startswith("candidate-syntax:")
            for request in provider.requests
            for failure in (request["evidence"].get("development_feedback") or {}).get(
                "failed_cases", []
            )
        )
    finally:
        service.close()


@pytest.mark.asyncio
async def test_large_source_can_request_bounded_generation_output(tmp_path):
    service, adapter, provider, _, _ = setup(tmp_path, max_output_tokens=16384)
    try:
        await adapter.run("trial1")
        assert provider.requests
        assert all(request["max_output_tokens"] == 16384 for request in provider.requests)
    finally:
        service.close()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reviewers",
    [
        (),
        ("specialist",),
        ("adversarial",),
        ("specialist", "adversarial"),
        ("self_review", "self_review_second"),
    ],
)
async def test_apl_agentic_repair_review_and_heldout_rejection(tmp_path, reviewers):
    service, adapter, provider, ledger, model = setup(tmp_path, reviewers)
    try:
        await adapter.run("trial1")
        result = adapter.require_completed(["trial1"])[0]
        assert result.candidate_status == "rejected" and not result.target_met
        assert model.development_calls == 2 and model.heldout_calls == 1
        count = 2 * (1 + len(reviewers) + bool(reviewers))
        assert len(provider.requests) == ledger.snapshot()["consumed_calls"] == count
        assert "must-not-be-forwarded" not in str(provider.requests)
        assert "heldout-never-forwarded" not in str(provider.requests)
        second = [r for r in provider.requests if r["evidence"].get("development_feedback")]
        assert second and second[0]["evidence"]["development_feedback"]["passed"] is False
        await adapter.run("trial1")
        assert len(provider.requests) == count  # Completed runs are not replayed.
        with pytest.raises(ValueError, match="not validated"):
            adapter.require_completed(["trial1"], require_validated=True)
    finally:
        service.close()


@pytest.mark.asyncio
async def test_exhausted_shared_budget_does_not_reach_heldout(tmp_path):
    service, adapter, provider, ledger, model = setup(tmp_path, calls=1)
    try:
        await adapter.run("trial1")
        result = adapter.require_completed(["trial1"])[0]
        assert result.receipt.execution_status == "failed"
        assert not result.target_met
        assert len(provider.requests) == ledger.snapshot()["consumed_calls"] == 1
        assert model.heldout_calls == 0
    finally:
        service.close()


@pytest.mark.asyncio
async def test_development_failure_cannot_be_overridden_by_heldout(tmp_path):
    service, adapter, provider, ledger, model = setup(tmp_path)

    async def reject(*args):
        model.development_calls += 1
        return {"passed": False, "failed_cases": ["dev"]}

    model.validate_development = reject
    try:
        await adapter.run("trial1")
        result = adapter.require_completed(["trial1"])[0]
        assert result.receipt.execution_status == "failed" and not result.target_met
        assert result.candidate_status == "rejected"
        assert model.development_calls == 2 and model.heldout_calls == 0
        assert len(provider.requests) == 2
    finally:
        service.close()


@pytest.mark.asyncio
async def test_acceleration_proposal_is_separately_gated_and_retained(tmp_path):
    service, adapter, provider, ledger, model = setup(
        tmp_path, calls=4, optimization_objective="Improve CPU execution after correctness"
    )

    async def accept_baseline_and_optimized(directory, seconds, backend):
        model.development_calls += 1
        return {"passed": True, "failed_cases": []}

    model.validate_development = accept_baseline_and_optimized

    async def profile(directory, baseline, seconds, backend):
        return {
            "baseline_seconds": 1.0,
            "scope": "scripted development",
            "candidate_sha256": hashlib.sha256(baseline.encode()).hexdigest(),
        }

    async def benchmark(directory, baseline, optimized, seconds, backend):
        return {
            "speedup": 1.2,
            "comparable": True,
            "baseline_sha256": hashlib.sha256(baseline.encode()).hexdigest(),
            "optimized_sha256": hashlib.sha256(optimized.encode()).hexdigest(),
        }

    model.profile_development = profile
    model.benchmark_development = benchmark
    try:
        await adapter.run("trial1")
        result = adapter.require_completed(["trial1"])[0]
        root = Path(result.artifact_root)
        record = json.loads((root / "optimization.json").read_text())
        assert record["status"] == "performance_accepted"
        assert (root / "pre-optimization-candidate.py").read_text() == "def compute(): return 1\n"
        assert (root / "candidate.py").read_text() == "def compute(): return optimization\n"
        assert model.development_calls == 2 and model.heldout_calls == 1
        assert len(provider.requests) == ledger.snapshot()["consumed_calls"] == 3
        assert "performance objective" in provider.requests[0]["objective"]
        assert (
            provider.requests[1]["evidence"]["measured_development_profile"]["baseline_seconds"]
            == 1.0
        )
        assert provider.requests[2]["evidence"]["performance_review"]
    finally:
        service.close()


@pytest.mark.asyncio
async def test_hash_pinned_seed_continues_at_acceleration_without_retranslation(tmp_path):
    seed = "def compute(): return 2\n"
    service, adapter, provider, ledger, model = setup(
        tmp_path,
        calls=2,
        optimization_objective="Reach measured speedup from a verified baseline",
        seed_candidate=seed,
        seed_sha256=hashlib.sha256(seed.encode()).hexdigest(),
    )

    async def profile(directory, baseline, seconds, candidate_backend):
        return {"candidate_sha256": hashlib.sha256(baseline.encode()).hexdigest()}

    async def benchmark(directory, baseline, optimized, seconds, candidate_backend):
        return {
            "speedup": 1.1,
            "comparable": True,
            "baseline_sha256": hashlib.sha256(baseline.encode()).hexdigest(),
            "optimized_sha256": hashlib.sha256(optimized.encode()).hexdigest(),
        }

    model.profile_development = profile
    model.benchmark_development = benchmark
    try:
        await adapter.run("trial1")
        result = adapter.require_completed(["trial1"])[0]
        root = Path(result.artifact_root)
        assert (root / "pre-optimization-candidate.py").read_text() == seed
        assert (
            json.loads((root / "agentic-history.json").read_text())[0]["origin"]
            == "registered-seed"
        )
        assert [request["objective"].split(":")[0] for request in provider.requests] == [
            "performance",
            "acceleration",
        ]
        assert model.development_calls == 2
        assert ledger.snapshot()["consumed_calls"] == 2
    finally:
        service.close()


@pytest.mark.asyncio
async def test_fresh_translation_can_meet_measured_fortran_goal_before_optimization(tmp_path):
    service, adapter, provider, ledger, model = setup(
        tmp_path,
        calls=1,
        optimization_objective="Beat compiled Fortran after translating from source",
        minimum_speedup=1.01,
    )

    async def accept(directory, seconds, backend):
        model.development_calls += 1
        return {"passed": True, "failed_cases": []}

    async def accept_heldout(directory, seconds, backend):
        model.heldout_calls += 1
        return {"passed": True, "max_absolute_error": 0.0}

    async def profile(directory, baseline, seconds, backend):
        digest = hashlib.sha256(baseline.encode()).hexdigest()
        return {
            "candidate_sha256": digest,
            "baseline_target": {
                "candidate_sha256": digest,
                "comparable": True,
                "speedup": 1.2,
            },
        }

    model.validate_development = accept
    model.validate = accept_heldout
    model.profile_development = profile
    try:
        await adapter.run("trial1")
        result = adapter.require_completed(["trial1"])[0]
        root = Path(result.artifact_root)
        record = json.loads((root / "optimization.json").read_text())
        assert result.candidate_status == "validated" and result.target_met
        assert record["accepted_origin"] == "generated_baseline"
        assert record["status"] == "performance_accepted"
        assert len(provider.requests) == ledger.snapshot()["consumed_calls"] == 1
        assert json.loads((root / "agentic-history.json").read_text())[0]["attempt"] == 1
    finally:
        service.close()


def test_seed_requires_matching_digest_and_optimization(tmp_path):
    ledger = CallLedger(tmp_path / "calls.sqlite", max_calls=1, configuration={"test": True})
    runtime = BudgetedRuntime(Scripted(), ledger)
    seed = "def compute(): return 2\n"
    with pytest.raises(ValueError, match="digest"):
        AgenticTranslationBackend(
            "agentic",
            runtime,
            interface="compute()",
            optimization_objective="accelerate",
            seed_candidate=seed,
            seed_sha256="0" * 64,
        )
    with pytest.raises(ValueError, match="only supported for optimization"):
        AgenticTranslationBackend(
            "agentic",
            runtime,
            interface="compute()",
            seed_candidate=seed,
            seed_sha256=hashlib.sha256(seed.encode()).hexdigest(),
        )


@pytest.mark.asyncio
async def test_numerically_valid_but_unmeasured_optimization_keeps_baseline(tmp_path):
    service, adapter, provider, ledger, model = setup(
        tmp_path, calls=3, optimization_objective="Improve measured CPU execution"
    )

    async def accept(directory, seconds, backend):
        return {"passed": True, "failed_cases": []}

    model.validate_development = accept
    try:
        await adapter.run("trial1")
        root = Path(adapter.require_completed(["trial1"])[0].artifact_root)
        assert (
            json.loads((root / "optimization.json").read_text())["status"] == "unmeasured_rejected"
        )
        assert (root / "candidate.py").read_text() == (
            root / "pre-optimization-candidate.py"
        ).read_text()
    finally:
        service.close()


@pytest.mark.asyncio
async def test_measured_regression_keeps_baseline(tmp_path):
    service, adapter, provider, ledger, model = setup(
        tmp_path, calls=3, optimization_objective="Improve measured CPU execution"
    )

    async def accept(directory, seconds, backend):
        return {"passed": True, "failed_cases": []}

    async def benchmark(directory, baseline, optimized, seconds, backend):
        return {
            "speedup": 0.95,
            "comparable": True,
            "baseline_sha256": hashlib.sha256(baseline.encode()).hexdigest(),
            "optimized_sha256": hashlib.sha256(optimized.encode()).hexdigest(),
        }

    model.validate_development = accept
    model.benchmark_development = benchmark
    try:
        await adapter.run("trial1")
        root = Path(adapter.require_completed(["trial1"])[0].artifact_root)
        assert (
            json.loads((root / "optimization.json").read_text())["status"] == "performance_rejected"
        )
        assert (root / "candidate.py").read_text() == (
            root / "pre-optimization-candidate.py"
        ).read_text()
    finally:
        service.close()


@pytest.mark.asyncio
async def test_mismatched_timing_record_cannot_promote_candidate(tmp_path):
    service, adapter, provider, ledger, model = setup(
        tmp_path, calls=3, optimization_objective="Improve measured CPU execution"
    )

    async def accept(directory, seconds, backend):
        return {"passed": True, "failed_cases": []}

    async def benchmark(directory, baseline, optimized, seconds, backend):
        return {
            "speedup": 10.0,
            "comparable": True,
            "baseline_sha256": "0" * 64,
            "optimized_sha256": hashlib.sha256(optimized.encode()).hexdigest(),
        }

    model.validate_development = accept
    model.benchmark_development = benchmark
    try:
        await adapter.run("trial1")
        root = Path(adapter.require_completed(["trial1"])[0].artifact_root)
        record = json.loads((root / "optimization.json").read_text())
        assert record["status"] == "failed"
        assert record["error_type"] == "ValueError"
        assert (root / "candidate.py").read_text() == (
            root / "pre-optimization-candidate.py"
        ).read_text()
    finally:
        service.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("second_speedup,goal_met", [(3.2, True), (1.1, False)])
async def test_acceleration_retries_with_measured_feedback_and_truthful_goal(
    tmp_path, second_speedup, goal_met
):
    service, adapter, provider, ledger, model = setup(
        tmp_path,
        calls=4,
        optimization_objective="Reach 3x resident-input speedup",
        max_optimization_attempts=2,
        minimum_speedup=3.0,
    )
    original_execute = provider.execute

    async def propose(task, context, capabilities):
        if task.capability == "translation.acceleration":
            provider.requests.append(context.model_dump(mode="json"))
            number = int(task.id.split(".")[-2].split("-")[-1])
            return AgentResult(
                proposal={"source": f"def compute(): return optimized_{number}\n"},
                rationale="scripted optimization",
                runtime="fake",
            )
        return await original_execute(task, context, capabilities)

    provider.execute = propose

    async def development(directory, seconds, candidate_backend):
        return {"passed": True, "failed_cases": []}

    async def heldout(directory, seconds, candidate_backend):
        return {"passed": True, "max_absolute_error": 0.0}

    async def profile(directory, baseline, seconds, candidate_backend):
        return {"candidate_sha256": hashlib.sha256(baseline.encode()).hexdigest()}

    async def benchmark(directory, baseline, optimized, seconds, candidate_backend):
        return {
            "speedup": 0.8 if "optimized_1" in optimized else second_speedup,
            "comparable": True,
            "baseline_sha256": hashlib.sha256(baseline.encode()).hexdigest(),
            "optimized_sha256": hashlib.sha256(optimized.encode()).hexdigest(),
        }

    model.validate_development = development
    model.validate = heldout
    model.profile_development = profile
    model.benchmark_development = benchmark
    try:
        await adapter.run("trial1")
        result = adapter.require_completed(["trial1"])[0]
        root = Path(result.artifact_root)
        record = json.loads((root / "optimization.json").read_text())
        assert [item["status"] for item in record["attempts"]] == [
            "performance_rejected",
            "performance_accepted" if goal_met else "performance_rejected",
        ]
        assert provider.requests[-1]["evidence"]["previous_optimization_feedback"]["speedup"] == 0.8
        assert result.candidate_status == "validated"
        assert result.target_met is goal_met
        assert (root / "candidate.py").read_text() == (
            "def compute(): return optimized_2\n" if goal_met else "def compute(): return 1\n"
        )
        assert ledger.snapshot()["consumed_calls"] == 4
        if not goal_met:
            with pytest.raises(ValueError, match="not validated"):
                adapter.require_completed(["trial1"], require_validated=True)
    finally:
        service.close()


@pytest.mark.asyncio
async def test_approved_future_role_guidance_is_visible_and_versioned(tmp_path):
    service, adapter, provider, ledger, model = setup(
        tmp_path, role_guidance={"generate": "Check the source boundary indices."}
    )
    original = AgenticTranslationBackend(
        "control",
        adapter.service.backends["agentic"].runtime,
        interface="compute() -> scalar",
    )
    try:
        assert original.version != adapter.service.backends["agentic"].version
        await adapter.run("trial1")
        assert provider.requests[0]["evidence"]["curated_role_guidance"] == (
            "Check the source boundary indices."
        )
    finally:
        service.close()


def test_longer_translation_deadline_is_explicit_and_bounded():
    from pydantic import ValidationError

    request = dict(
        request_id="deadline",
        idempotency_key="deadline",
        apl_run_id="a",
        model="m",
        backend="b",
        validation_policy="p",
        source=Source(path="x", revision="r", sha256="0" * 64),
    )
    assert TranslationRequest(**request, wall_seconds=3600).wall_seconds == 3600
    assert TranslationRequest(**request, wall_seconds=None).wall_seconds is None
    assert TranslationRequest(**request, wall_seconds=3601).wall_seconds == 3601
    with pytest.raises(ValidationError):
        TranslationRequest(**request, wall_seconds=0)


@pytest.mark.asyncio
async def test_required_profile_prevents_unmeasured_acceleration(tmp_path):
    service, adapter, provider, ledger, model = setup(
        tmp_path,
        calls=3,
        optimization_objective="Improve a measured baseline",
        require_measured_profile=True,
    )
    try:
        await adapter.run("trial1")
        result = adapter.require_completed(["trial1"])[0]
        record = json.loads((Path(result.artifact_root) / "optimization.json").read_text())
        assert record["status"] == "failed"
        assert "requires a measured" in record["error"]
        assert all("acceleration" not in request["objective"] for request in provider.requests)
        assert ledger.snapshot()["consumed_calls"] == 2
    finally:
        service.close()
