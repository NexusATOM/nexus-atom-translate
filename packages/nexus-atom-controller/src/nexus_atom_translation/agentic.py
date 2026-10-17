"""Bounded proposal/review/repair backend. Model output never awards acceptance."""

from __future__ import annotations

import ast
import hashlib
import json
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
        optimization_objective: str | None = None,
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
        if optimization_objective is not None and (
            not optimization_objective.strip() or len(optimization_objective) > 4000
        ):
            raise ValueError("Optimization objective must be bounded and nonempty")
        self.name, self.runtime, self.interface = name, runtime, interface
        self.reviewers, self.max_candidates, self.max_source_bytes = (
            reviewers,
            max_candidates,
            max_source_bytes,
        )
        self.optimization_objective = optimization_objective
        config = dict(
            interface=interface,
            reviewers=reviewers,
            max_candidates=max_candidates,
            max_source_bytes=max_source_bytes,
            runtime=runtime.ledger.snapshot()["configuration"],
            optimization_objective=optimization_objective,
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
                id=f"{context.experiment_id}.{attempt}.{role}", capability=f"translation.{role}"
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
                    evidence={"source": source, "interface": self.interface, **evidence},
                    directory=root / "agent-records",
                    max_output_tokens=8192,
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

        for attempt in range(1, self.max_candidates + 1):
            evidence = {
                "previous_candidate": prior,
                "development_feedback": feedback,
                "required_output": {"source": "complete Python module"},
            }
            candidate = candidate_from(await call("generate", attempt, evidence))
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
                candidate = candidate_from(
                    await call(
                        "revise",
                        attempt,
                        {
                            "candidate": candidate,
                            "reviews": reviews,
                            "required_output": {"source": "complete Python module"},
                            "development_feedback": feedback,
                        },
                    )
                )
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
                "Development validation failed after the candidate budget was exhausted"
            )
        if self.optimization_objective:
            baseline = prior
            baseline_sha = hashlib.sha256(baseline.encode()).hexdigest()
            (root / "pre-optimization-candidate.py").write_text(baseline)
            optimization = {
                "baseline_sha256": baseline_sha,
                "status": "attempted",
                "objective": self.optimization_objective,
            }
            try:
                optimized = candidate_from(
                    await call(
                        "acceleration",
                        "optimization",
                        {
                            "candidate": baseline,
                            "baseline_sha256": baseline_sha,
                            "development_feedback": feedback,
                            "required_output": {"source": "complete optimized Python module"},
                        },
                    )
                )
                optimized_sha = hashlib.sha256(optimized.encode()).hexdigest()
                optimization["candidate_sha256"] = optimized_sha
                if optimized_sha == baseline_sha:
                    optimization["status"] = "unchanged"
                else:
                    attempt_root = root / "optimization-development"
                    attempt_root.mkdir(exist_ok=False)
                    (attempt_root / self.output_name).write_text(optimized)
                    (attempt_root / model.source_name).write_text(source)
                    report = await model.validate_development(
                        attempt_root, context.remaining.wall_seconds, self
                    )
                    (attempt_root / "validation.json").write_text(
                        json.dumps(report, allow_nan=False)
                    )
                    optimization["development_passed"] = report.get("passed") is True
                    optimization["status"] = (
                        "development_accepted" if report.get("passed") is True else "rejected"
                    )
                    if report.get("passed") is True:
                        prior = optimized
            except Exception as exc:
                optimization.update(
                    status="failed", error_type=type(exc).__name__, error=str(exc)[:1000]
                )
            (root / "optimization.json").write_text(
                json.dumps(optimization, indent=2, allow_nan=False)
            )
        return prior
