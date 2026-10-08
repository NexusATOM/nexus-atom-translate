"""Evidence-producing collaboration with common tools and shared starting source.

This is separate from the frozen v1 study backend. It never receives final-test
results and never treats an agent's assertion as an acceptance decision.
"""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
from typing import Literal

from nexus_atom_agents import AgentContext, BudgetedRuntime
from nexus_atom_core import Task
from pydantic import BaseModel, ConfigDict, Field


class EvidenceAction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rationale: str = Field(max_length=12000)
    constraints: list[str] = Field(default_factory=list, max_length=12)
    probes: list[dict] = Field(default_factory=list, max_length=4)
    source: str | None = Field(default=None, max_length=262144)


ARM_ROLES = {
    "repair": ("general",) * 4,
    "checklist": ("general",) * 4,
    "independent": ("general",) * 4,
    "team": ("architecture", "validation", "adversarial", "repository"),
}
CHECKLIST = (
    "Establish source dependencies, shape, precision and update-order constraints.",
    "Request executable checks of numerical behavior and applicable physical invariants.",
    "Seek counterexamples, boundary errors, and scientifically invalid apparent successes.",
    "Reconcile executed evidence and return a complete corrected candidate if needed.",
)


def digest(source):
    return hashlib.sha256(source.encode()).hexdigest()


def feedback(report):
    """An explicit allowlist, shared by every arm; no oracle arrays or paths."""
    if type(report.get("passed")) is not bool:
        raise ValueError("Evaluator must supply a boolean passed value")
    return {
        key: report[key]
        for key in (
            "passed",
            "cases",
            "failed_cases",
            "numerical_failures",
            "physics_failures",
            "max_absolute_error",
            "failure_kind",
            "diagnostic",
        )
        if key in report
    }


class EvidenceTranslationBackend:
    output_name = "candidate.py"
    environment = {"JAX_PLATFORMS": "cpu", "JAX_ENABLE_X64": "1"}

    def __init__(
        self,
        name: str,
        runtime: BudgetedRuntime,
        *,
        initial_source: str,
        interface: str,
        arm: Literal["repair", "checklist", "independent", "team"],
        rounds: int = 1,
    ):
        if not isinstance(runtime, BudgetedRuntime) or arm not in ARM_ROLES:
            raise ValueError("A durable runtime and registered arm are required")
        if type(rounds) is not int or rounds not in (1, 2):
            raise ValueError("Use one or two four-action rounds")
        if not initial_source or len(initial_source.encode()) > 262144 or not interface:
            raise ValueError("Bounded initial source and explicit interface required")
        self.name, self.runtime, self.interface = name, runtime, interface
        self.initial_source, self.arm, self.rounds = initial_source, arm, rounds
        self.version = "evidence-v1-" + digest(
            json.dumps(
                dict(
                    initial_sha256=digest(initial_source),
                    arm=arm,
                    rounds=rounds,
                    interface=interface,
                    runtime=runtime.ledger.snapshot()["configuration"],
                ),
                sort_keys=True,
            )
        )

    async def translate_in_workspace(self, source: str, root: Path, model, context) -> str:
        for method in ("validate_development", "probe_development", "probe_schema"):
            if not callable(getattr(model, method, None)):
                raise ValueError("Evidence workflow requires explicit development/probe tools")
        history, accumulated_probes = [], []

        async def evaluate(candidate, label, probes):
            directory = root / label
            directory.mkdir(exist_ok=False)
            (directory / self.output_name).write_text(candidate)
            (directory / model.source_name).write_text(source)
            try:
                ast.parse(candidate)
            except SyntaxError as exc:
                report = dict(
                    passed=False,
                    failure_kind="candidate_syntax",
                    diagnostic=f"{exc.msg}; line {exc.lineno}",
                )
            else:
                report = feedback(
                    await model.validate_development(
                        directory, context.remaining.wall_seconds, self
                    )
                )
            if probes and report.get("failure_kind") != "candidate_syntax":
                probe_report = feedback(
                    await model.probe_development(
                        directory, context.remaining.wall_seconds, self, probes
                    )
                )
            else:
                probe_report = None
            result = dict(
                candidate_sha256=digest(candidate), development=report, probes=probe_report
            )
            result["passed"] = report["passed"] and (probe_report is None or probe_report["passed"])
            (directory / "evidence.json").write_text(json.dumps(result, indent=2, allow_nan=False))
            return result

        initial = await evaluate(self.initial_source, "initial", [])
        current, current_report = self.initial_source, initial
        # Independent sampling selects the first passing proposal, not a candidate
        # selected using final-test outcomes. Other arms select their last proposal.
        independent_selection = None
        for step in range(4 * self.rounds):
            role = ARM_ROLES[self.arm][step % 4]
            independent = self.arm == "independent"
            candidate = self.initial_source if independent else current
            evidence = dict(
                source=source,
                interface=self.interface,
                candidate=candidate,
                initial_candidate_sha256=digest(self.initial_source),
                development_feedback=initial if independent else current_report,
                tool_schema=model.probe_schema(),
                checklist=list(CHECKLIST),
                history=[] if independent else history,
                instruction=CHECKLIST[step % 4]
                if self.arm in ("team", "checklist")
                else "Inspect, request executable probes, and repair using the same checklist and tools. Return a complete candidate for independent sampling.",
            )
            result = await self.runtime.execute(
                Task(
                    id=f"{context.experiment_id}.action-{step + 1}", capability=f"evidence.{role}"
                ),
                AgentContext(
                    objective="Improve scientific translation through executed development evidence; never claim final acceptance.",
                    evidence=evidence,
                    directory=root / "agent-records",
                    max_output_tokens=8192,
                ),
                [],
            )
            action = EvidenceAction.model_validate(result.proposal)
            # Limit serialized requests before the model-specific validator sees them.
            if len(json.dumps(action.probes, allow_nan=False).encode()) > 16384:
                raise ValueError("Probe request byte budget exceeded")
            path = root / f"action-{step + 1}.json"
            path.write_text(result.model_dump_json(indent=2))
            if independent and action.source is None:
                raise ValueError("Independent sampling must produce a complete candidate")
            current = action.source if action.source is not None else candidate
            if not current or len(current.encode()) > 262144:
                raise ValueError("Bounded nonempty candidate required")
            probes = action.probes if independent else accumulated_probes + action.probes
            current_report = await evaluate(current, f"step-{step + 1}", probes)
            if not independent:
                accumulated_probes = probes
            elif independent_selection is None and current_report["passed"]:
                independent_selection = current
            history.append(
                dict(
                    step=step + 1,
                    role=role,
                    constraints=action.constraints,
                    rationale=action.rationale,
                    requested_probes=action.probes,
                    evidence=current_report,
                    usage=result.usage.model_dump(mode="json"),
                )
            )
            (root / "evidence-history.json").write_text(
                json.dumps(history, indent=2, allow_nan=False)
            )
        if self.arm == "independent":
            if independent_selection is None:
                raise ValueError("No independent proposal passed development checks")
            return independent_selection
        if not current_report["passed"]:
            raise ValueError("Final proposal failed development checks")
        return current
