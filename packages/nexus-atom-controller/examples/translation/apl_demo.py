"""Offline APL -> Nexus -> compiled Fortran/JAX demonstration; no provider calls.

Exports a pinned APL revision to the output directory so APL's artifact writers
never write inside the supplied checkout. APL source is not redistributed here.
"""

import argparse
import asyncio
import hashlib
import io
import json
import subprocess
import sys
import tarfile
from pathlib import Path

from pydantic import Field

from nexus_atom_translation import (
    APLTranslationAgent,
    FortranAxpyFixture,
    JaxAxpyBackend,
    Source,
    TranslationRequest,
    TranslationService,
    TranslationState,
)

APL_REVISION = "69623c4e7acaddea2e0f2db56873bf3bd81d621a"


def attach_geos_handoffs(state, runtime):
    """Forward content-free GEOS role records into APL's native event stream."""

    def forward(record):
        capability = state.event_capability
        if capability is None:
            raise RuntimeError("APL event capability is unavailable during a GEOS handoff")
        capability.emit_now(
            "geos.agent.handoff",
            agent_name=record["agent"],
            handoff=record,
        )

    runtime.handoff_sink = forward


def export_apl(checkout, output):
    destination = output / "apl-source"
    if destination.exists():
        raise ValueError("Choose a fresh --output directory; component resume is tested separately")
    # Read only Git objects; ignore working files, credentials and untracked content.
    archive = subprocess.check_output(["git", "-C", str(checkout), "archive", APL_REVISION])
    destination.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(archive)) as bundle:
        bundle.extractall(destination, filter="data")
    sys.path.insert(0, str(destination))
    return destination


async def main(
    checkout,
    output,
    *,
    request=None,
    source=None,
    models=None,
    backends=None,
    require_validated=True,
    candidate_runtime="reviewed-offline-backend",
    orchestration_objective=None,
    curation_factory=None,
    geos_handoff_runtime=None,
):
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    export_apl(checkout, output)
    from agents.orchestrator import create_stateful_runner
    from orchestration_state import OrchestrationState
    from pydantic_ai import ModelRetry
    from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart
    from pydantic_ai.models.function import DeltaToolCall, FunctionModel

    class State(TranslationState, OrchestrationState):
        curation_results: dict[str, dict] = Field(default_factory=dict)

    source = source or Path(__file__).with_name("axpy.f90")
    request = request or TranslationRequest(
        request_id="axpy-offline",
        idempotency_key="axpy-offline-v1",
        apl_run_id="offline-apl",
        model="fortran-axpy-fixture",
        backend="jax-axpy-v1",
        source=Source(
            path=source.name,
            sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
            revision="axpy-fixture-v1",
        ),
        validation_policy="axpy-f64-v1",
    )
    state = State(translation_requests={request.request_id: request})
    service = TranslationService(
        output / "component",
        source.parent,
        models=models or {"fortran-axpy-fixture": FortranAxpyFixture()},
        backends=backends or {"jax-axpy-v1": JaxAxpyBackend()},
    )
    adapter = APLTranslationAgent(state, service)
    curator = curation_factory(state) if curation_factory is not None else None
    turn = 0

    def scripted(messages, info):
        nonlocal turn
        turn += 1
        if turn == 1:
            # Deliberate unsupported success claim tests our added deterministic output gate.
            return ModelResponse(parts=[TextPart("Translation succeeded without execution")])
        if turn == 2:
            return ModelResponse(
                parts=[ToolCallPart("delegate_translation", {"task": request.request_id})]
            )
        if turn == 3:
            return ModelResponse(parts=[ToolCallPart("read_shared_state", {})])
        if curator is not None and turn == 4:
            return ModelResponse(
                parts=[ToolCallPart("delegate_evidence_curator", {"task": request.request_id})]
            )
        if curator is not None and turn == 5:
            return ModelResponse(parts=[ToolCallPart("read_shared_state", {})])
        return ModelResponse(
            parts=[TextPart("See the recorded component outcome and validation evidence.")]
        )

    async def stream(messages, info):
        for part in scripted(messages, info).parts:
            if isinstance(part, TextPart):
                yield part.content
            else:
                yield {
                    0: DeltaToolCall(
                        name=part.tool_name,
                        json_args=json.dumps(part.args),
                        tool_call_id=part.tool_call_id,
                    )
                }

    runner = create_stateful_runner(
        model=FunctionModel(scripted, stream_function=stream),
        state=state,
        agents={
            "translation": adapter,
            **({"evidence_curator": curator} if curator is not None else {}),
        },
        events_dir=output / "events",
    )
    if geos_handoff_runtime is not None:
        attach_geos_handoffs(state, geos_handoff_runtime)
    rejected_claims = 0

    @runner.resolve_agent().output_validator
    async def require_execution(ctx, text):
        nonlocal rejected_claims
        try:
            adapter.require_completed([request.request_id])
        except ValueError as exc:
            rejected_claims += 1
            raise ModelRetry(str(exc)) from exc
        return text

    try:
        prompt = (
            f"Execute the approved {request.request_id} request and return its recorded outcome."
        )
        if orchestration_objective:
            prompt += f" Objective: {orchestration_objective}"
        await runner.run(prompt)
        # Research trials must preserve terminal rejected/failed outcomes as data.
        # The original positive demonstration keeps its stricter default.
        result = adapter.require_completed(
            [request.request_id], require_validated=require_validated
        )[0]
        resumed = await service.run(result.receipt.job_id)
        assert resumed == result
        assert rejected_claims == 1
        report = {
            "apl_revision": APL_REVISION,
            "rejected_unexecuted_success_claims": rejected_claims,
            "completed_resume_unchanged": True,
            "result": result.model_dump(mode="json"),
            "coordinator_runtime": "scripted FunctionModel through pinned APL",
            "candidate_runtime": candidate_runtime,
            "orchestration_objective": orchestration_objective,
            "curation": state.curation_results.get(request.request_id),
            "limitations": "Scripted coordinator; CPU only; no gradient, GPU or full-model science qualification. Candidate runtime is recorded separately; terminal completion does not imply numerical acceptance.",
        }
        (output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
        print(
            json.dumps(
                {
                    "report": str(output / "report.json"),
                    "candidate_status": result.candidate_status,
                    "artifacts": len(result.artifacts),
                    "rejected_unexecuted_success_claims": rejected_claims,
                },
                indent=2,
            )
        )
        return report
    finally:
        service.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apl-checkout", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    asyncio.run(main(args.apl_checkout, args.output))
