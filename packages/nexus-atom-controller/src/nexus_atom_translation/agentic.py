"""Bounded proposal/review/repair backend. Model output never awards acceptance."""

from __future__ import annotations

import ast
import hashlib
import json
import math
from pathlib import Path

from nexus_atom_agents import AgentContext, BudgetedRuntime
from nexus_atom_core import Task


class AgenticTranslationBackend:
    output_name = "candidate.py"
    environment = {"JAX_PLATFORMS": "cpu", "JAX_ENABLE_X64": "1"}

    def __init__(
        self,
        name: str,
        runtime: BudgetedRuntime,
        *,
        interface: str,
        reviewers: tuple[str, ...] = (),
        max_candidates: int = 2,
        max_source_bytes: int = 262144,
        max_output_tokens: int = 8192,
        optimization_objective: str | None = None,
        minimum_speedup: float = 1.05,
        max_optimization_attempts: int = 1,
        require_measured_profile: bool = False,
        role_guidance: dict[str, str] | None = None,
        seed_candidate: str | None = None,
        seed_sha256: str | None = None,
    ):
        if not isinstance(runtime, BudgetedRuntime):
            raise ValueError("A durable BudgetedRuntime is required")
        if (
            not name
            or not interface
            or type(max_candidates) is not int
            or not 1 <= max_candidates <= 3
        ):
            raise ValueError("Explicit name/interface and 1..3 candidates required")
        if len(set(reviewers)) != len(reviewers) or set(reviewers) - {
            "specialist",
            "adversarial",
            "self_review",
            "self_review_second",
        }:
            raise ValueError("Select each supported review role at most once")
        if max_source_bytes <= 0:
            raise ValueError("Positive source byte bound required")
        if type(max_output_tokens) is not int or not 1024 <= max_output_tokens <= 32768:
            raise ValueError("max_output_tokens must be 1024..32768")
        if optimization_objective is not None and (
            not optimization_objective.strip() or len(optimization_objective) > 4000
        ):
            raise ValueError("Optimization objective must be bounded and nonempty")
        if not math.isfinite(minimum_speedup) or minimum_speedup <= 1:
            raise ValueError("Minimum speedup must be finite and greater than one")
        if type(max_optimization_attempts) is not int or not 1 <= max_optimization_attempts <= 5:
            raise ValueError("Optimization attempt budget must be 1..5")
        if type(require_measured_profile) is not bool:
            raise ValueError("require_measured_profile must be a boolean")
        role_guidance = dict(role_guidance or {})
        if any(
            not key or not value.strip() or len(value) > 4000
            for key, value in role_guidance.items()
        ):
            raise ValueError("Role guidance must contain bounded, nonempty text")
        if (seed_candidate is None) != (seed_sha256 is None):
            raise ValueError("A seed candidate requires its registered SHA-256 digest")
        if seed_candidate is not None:
            if optimization_objective is None:
                raise ValueError("A seed candidate is only supported for optimization")
            if not seed_candidate or len(seed_candidate.encode()) > max_source_bytes:
                raise ValueError("Seed candidate must contain bounded nonempty source")
            ast.parse(seed_candidate)
            if hashlib.sha256(seed_candidate.encode()).hexdigest() != seed_sha256:
                raise ValueError("Seed candidate digest differs from the registered digest")
        self.name, self.runtime, self.interface = name, runtime, interface
        self.reviewers, self.max_candidates, self.max_source_bytes = (
            reviewers,
            max_candidates,
            max_source_bytes,
        )
        self.max_output_tokens = max_output_tokens
        self.optimization_objective = optimization_objective
        self.minimum_speedup = minimum_speedup
        self.max_optimization_attempts = max_optimization_attempts
        self.require_measured_profile = require_measured_profile
        self.role_guidance = role_guidance
        self.seed_candidate, self.seed_sha256 = seed_candidate, seed_sha256
        config = dict(
            interface=interface,
            reviewers=reviewers,
            max_candidates=max_candidates,
            max_source_bytes=max_source_bytes,
            max_output_tokens=max_output_tokens,
            runtime=runtime.ledger.snapshot()["configuration"],
            optimization_objective=optimization_objective,
            minimum_speedup=minimum_speedup,
            max_optimization_attempts=max_optimization_attempts,
            require_measured_profile=require_measured_profile,
            role_guidance=role_guidance,
            seed_sha256=seed_sha256,
        )
        self.version = (
            "agentic-v1-" + hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()
        )

    async def translate_in_workspace(self, source: str, root: Path, model, context) -> str:
        if not callable(getattr(model, "validate_development", None)):
            raise ValueError("Agentic translation requires a separate development evaluator")
        history = []
        feedback = None
        prior = None

        async def call(role, attempt, evidence):
            (root / "agent-records").mkdir(exist_ok=True)
            task = Task(
                id=f"{context.experiment_id}.{attempt}.{role}",
                capability=f"translation.{role}",
                timeout_seconds=context.remaining.wall_seconds,
            )
            objective = (
                f"{role}: translate supplied scientific source to the specified JAX interface; "
                "do not claim validation"
            )
            if self.optimization_objective:
                objective += f"; performance objective: {self.optimization_objective}"
            result = await self.runtime.execute(
                task,
                AgentContext(
                    objective=objective,
                    evidence={
                        "source": source,
                        "interface": self.interface,
                        "curated_role_guidance": self.role_guidance.get(role),
                        **evidence,
                    },
                    directory=root / "agent-records",
                    max_output_tokens=self.max_output_tokens,
                ),
                [],
            )
            path = root / f"agent-{attempt}-{role}.json"
            path.write_text(result.model_dump_json(indent=2))
            return result.proposal

        def candidate_from(proposal):
            value = proposal.get("source")
            if (
                not isinstance(value, str)
                or not value
                or len(value.encode()) > self.max_source_bytes
            ):
                raise ValueError("Proposal must contain bounded nonempty Python source")
            ast.parse(value)  # Syntax only, never executed in this process.
            return value

        def candidate_or_feedback(proposal, attempt, review_roles):
            nonlocal prior, feedback
            try:
                return candidate_from(proposal)
            except SyntaxError as exc:
                # A model-generated syntax error is a failed candidate, not a
                # failed orchestration run. Preserve it as repair input while
                # leaving numerical evaluation and held-out cases untouched.
                prior = proposal["source"]
                feedback = {
                    "passed": False,
                    "failed_cases": [
                        f"candidate-syntax: {exc.msg} at line {exc.lineno}"
                    ],
                }
                history.append(
                    {
                        "attempt": attempt,
                        "candidate_sha256": hashlib.sha256(prior.encode()).hexdigest(),
                        "development": feedback,
                        "review_roles": list(review_roles),
                    }
                )
                (root / "agentic-history.json").write_text(
                    json.dumps(history, indent=2, allow_nan=False)
                )
                return None

        if self.seed_candidate is not None:
            prior = candidate_from({"source": self.seed_candidate})
            seed_root = root / "development-seed"
            seed_root.mkdir(exist_ok=False)
            (seed_root / self.output_name).write_text(prior)
            (seed_root / model.source_name).write_text(source)
            report = await model.validate_development(
                seed_root, context.remaining.wall_seconds, self
            )
            (seed_root / "validation.json").write_text(json.dumps(report, allow_nan=False))
            if report.get("passed") is not True:
                raise ValueError("Registered seed failed development validation")
            feedback = {"passed": True, "failed_cases": []}
            history.append(
                {
                    "origin": "registered-seed",
                    "candidate_sha256": self.seed_sha256,
                    "development": feedback,
                    "review_roles": [],
                }
            )
            (root / "agentic-history.json").write_text(
                json.dumps(history, indent=2, allow_nan=False)
            )
        for attempt in range(1, self.max_candidates + 1) if prior is None else ():
            evidence = {
                "previous_candidate": prior,
                "development_feedback": feedback,
                "required_output": {"source": "complete Python module"},
            }
            candidate = candidate_or_feedback(
                await call("generate", attempt, evidence), attempt, ()
            )
            if candidate is None:
                continue
            reviews = []
            for role in self.reviewers:
                proposal = await call(
                    role,
                    attempt,
                    {
                        "candidate": candidate,
                        "required_output": {
                            "review": "bounded critique; propose counterexamples without claiming they ran"
                        },
                        "development_feedback": feedback,
                    },
                )
                review = proposal.get("review")
                if not isinstance(review, str) or len(review.encode()) > 16384:
                    raise ValueError("Reviewer must return bounded review text")
                reviews.append({"role": role, "review": review})
            if reviews:
                candidate = candidate_or_feedback(
                    await call(
                        "revise",
                        attempt,
                        {
                            "candidate": candidate,
                            "reviews": reviews,
                            "required_output": {"source": "complete Python module"},
                            "development_feedback": feedback,
                        },
                    ),
                    attempt,
                    self.reviewers,
                )
                if candidate is None:
                    continue
            attempt_root = root / f"development-{attempt}"
            attempt_root.mkdir(exist_ok=False)
            (attempt_root / self.output_name).write_text(candidate)
            (attempt_root / model.source_name).write_text(source)
            # Only development results can enter a repair prompt. Held-out validation
            # remains in TranslationService after this method has returned.
            report = await model.validate_development(
                attempt_root, context.remaining.wall_seconds, self
            )
            (attempt_root / "validation.json").write_text(json.dumps(report, allow_nan=False))
            if type(report.get("passed")) is not bool:
                raise ValueError("Development evaluator must return a boolean passed value")
            feedback = {
                "passed": report["passed"],
                "failed_cases": report.get("failed_cases", [])[:20],
            }
            history.append(
                {
                    "attempt": attempt,
                    "candidate_sha256": hashlib.sha256(candidate.encode()).hexdigest(),
                    "development": feedback,
                    "review_roles": list(self.reviewers),
                }
            )
            (root / "agentic-history.json").write_text(
                json.dumps(history, indent=2, allow_nan=False)
            )
            prior = candidate
            if report["passed"]:
                break
        if not feedback["passed"]:
            raise ValueError(
                "Candidate syntax or development validation failed after the candidate budget was exhausted"
            )
        if self.optimization_objective:
            baseline = prior
            baseline_sha = hashlib.sha256(baseline.encode()).hexdigest()
            (root / "pre-optimization-candidate.py").write_text(baseline)
            optimization = {
                "baseline_sha256": baseline_sha,
                "status": "attempted",
                "objective": self.optimization_objective,
                "minimum_speedup": self.minimum_speedup,
                "max_optimization_attempts": self.max_optimization_attempts,
                "attempts": [],
            }
            try:
                profiler = getattr(model, "profile_development", None)
                benchmark = getattr(model, "benchmark_development", None)
                profile = None
                if callable(profiler):
                    profile = await profiler(
                        root / "development-profile", baseline, context.remaining.wall_seconds, self
                    )
                    if profile.get("candidate_sha256") != baseline_sha:
                        raise ValueError("Development profile does not match baseline candidate")
                    (root / "development-profile.json").write_text(
                        json.dumps(profile, indent=2, allow_nan=False)
                    )
                    if self.require_measured_profile:
                        numerical = profile.get("profiling_numerical_check")
                        if not isinstance(numerical, dict) or numerical.get("passed") is not True:
                            raise ValueError("Measured profile requires a passing numerical check")
                        measured = profile.get("fortran_jax_comparison") or profile.get(
                            "median_seconds_by_case"
                        )
                        if not isinstance(measured, dict) or not measured:
                            raise ValueError("Measured profile contains no timing evidence")
                    baseline_target = profile.get("baseline_target")
                    if baseline_target is not None:
                        if (
                            not isinstance(baseline_target, dict)
                            or baseline_target.get("candidate_sha256") != baseline_sha
                            or baseline_target.get("comparable") is not True
                            or type(baseline_target.get("speedup")) not in (int, float)
                            or not math.isfinite(baseline_target["speedup"])
                        ):
                            raise ValueError("Baseline performance evidence is invalid")
                        optimization["baseline_target"] = baseline_target
                        if baseline_target["speedup"] >= self.minimum_speedup:
                            optimization.update(
                                status="performance_accepted",
                                candidate_sha256=baseline_sha,
                                comparable=True,
                                speedup=baseline_target["speedup"],
                                accepted_origin="generated_baseline",
                            )
                            (root / "optimization.json").write_text(
                                json.dumps(optimization, indent=2, allow_nan=False)
                            )
                            return prior
                if self.require_measured_profile and profile is None:
                    raise ValueError("Acceleration requires a measured development profile")
                if profile is not None:
                    performance_review = await call(
                        "performance",
                        "optimization",
                        {
                            "candidate": baseline,
                            "baseline_sha256": baseline_sha,
                            "measured_development_profile": profile,
                            "required_output": {"review": "measured bottlenecks and uncertainties"},
                        },
                    )
                    review = performance_review.get("review")
                    if not isinstance(review, str) or len(review.encode()) > 16384:
                        raise ValueError("Performance review must contain bounded review text")
                    optimization["performance_review"] = review
                previous_optimized = None
                previous_feedback = None
                seen = {baseline_sha}
                for number in range(1, self.max_optimization_attempts + 1):
                    label = (
                        "optimization"
                        if self.max_optimization_attempts == 1
                        else f"optimization-{number}"
                    )
                    optimized = candidate_from(
                        await call(
                            "acceleration",
                            label,
                            {
                                "candidate": baseline,
                                "baseline_sha256": baseline_sha,
                                "development_feedback": feedback,
                                "measured_development_profile": profile,
                                "performance_review": optimization.get("performance_review"),
                                "previous_optimized_candidate": previous_optimized,
                                "previous_optimization_feedback": previous_feedback,
                                "remaining_optimization_attempts": self.max_optimization_attempts
                                - number,
                                "required_output": {"source": "complete optimized Python module"},
                            },
                        )
                    )
                    optimized_sha = hashlib.sha256(optimized.encode()).hexdigest()
                    record = {"attempt": number, "candidate_sha256": optimized_sha}
                    if optimized_sha in seen:
                        record["status"] = (
                            "unchanged" if optimized_sha == baseline_sha else "duplicate_rejected"
                        )
                    else:
                        seen.add(optimized_sha)
                        attempt_root = root / (
                            "optimization-development"
                            if self.max_optimization_attempts == 1
                            else f"optimization-development-{number}"
                        )
                        attempt_root.mkdir(exist_ok=False)
                        (attempt_root / self.output_name).write_text(optimized)
                        (attempt_root / model.source_name).write_text(source)
                        report = await model.validate_development(
                            attempt_root, context.remaining.wall_seconds, self
                        )
                        (attempt_root / "validation.json").write_text(
                            json.dumps(report, allow_nan=False)
                        )
                        record["development_passed"] = report.get("passed") is True
                        record["status"] = "numerical_rejected"
                        record["development_feedback"] = {
                            "passed": report.get("passed") is True,
                            "failed_cases": report.get("failed_cases", [])[:20],
                        }
                        if report.get("passed") is True:
                            if not callable(benchmark):
                                record["status"] = "unmeasured_rejected"
                            else:
                                comparison_root = root / (
                                    "performance-comparison"
                                    if self.max_optimization_attempts == 1
                                    else f"performance-comparison-{number}"
                                )
                                measurement = await benchmark(
                                    comparison_root,
                                    baseline,
                                    optimized,
                                    context.remaining.wall_seconds,
                                    self,
                                )
                                if (
                                    measurement.get("baseline_sha256") != baseline_sha
                                    or measurement.get("optimized_sha256") != optimized_sha
                                ):
                                    raise ValueError(
                                        "Performance measurement candidate hashes differ"
                                    )
                                (root / f"{comparison_root.name}.json").write_text(
                                    json.dumps(measurement, indent=2, allow_nan=False)
                                )
                                speedup = measurement.get("speedup")
                                comparable = measurement.get("comparable") is True
                                if type(speedup) not in (int, float) or not math.isfinite(speedup):
                                    raise ValueError(
                                        "Performance evaluator must return finite speedup"
                                    )
                                record["speedup"] = speedup
                                record["comparable"] = comparable
                                record["status"] = (
                                    "performance_accepted"
                                    if comparable and speedup >= self.minimum_speedup
                                    else "performance_rejected"
                                )
                    optimization["attempts"].append(record)
                    for field in ("speedup", "comparable", "development_passed"):
                        optimization.pop(field, None)
                    optimization.update({k: v for k, v in record.items() if k != "attempt"})
                    (root / "optimization.json").write_text(
                        json.dumps(optimization, indent=2, allow_nan=False)
                    )
                    if record["status"] == "performance_accepted":
                        prior = optimized
                        break
                    if record["status"] == "unmeasured_rejected":
                        break
                    previous_optimized = optimized
                    previous_feedback = record
            except Exception as exc:
                optimization.update(
                    status="failed", error_type=type(exc).__name__, error=str(exc)[:1000]
                )
            (root / "optimization.json").write_text(
                json.dumps(optimization, indent=2, allow_nan=False)
            )
        return prior
