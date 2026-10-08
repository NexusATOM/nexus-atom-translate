"""APL's public async run(task) seam; no import or modification of APL source."""

from pydantic import BaseModel, Field

from .contracts import TranslationRequest


class TranslationState(BaseModel):
    translation_requests: dict[str, TranslationRequest] = Field(default_factory=dict)
    translation_receipts: dict[str, dict] = Field(default_factory=dict)
    translation_results: dict[str, dict] = Field(default_factory=dict)


class APLTranslationAgent:
    capabilities = (
        "Execute an approved bounded scientific translation request. "
        "Task must be exactly a request ID present in translation_requests. "
        "Return completion, rejection or failure evidence; never infer scientific certification."
    )

    def __init__(self, state, service):
        self.state, self.service = state, service

    async def run(self, task: str) -> str:
        request = TranslationRequest.model_validate(self.state.translation_requests[task])
        if task != request.request_id:
            raise ValueError("Request mapping identity mismatch")
        receipt = self.service.submit(request)
        self.state.translation_receipts[task] = receipt.model_dump(mode="json")
        result = await self.service.run(receipt.job_id)
        self.state.translation_receipts[task] = result.receipt.model_dump(mode="json")
        # Large source/log/array values stay in verified artifacts, not shared chat state.
        self.state.translation_results[task] = {
            "receipt": result.receipt.model_dump(mode="json"),
            "candidate_status": result.candidate_status,
            "target_met": result.target_met,
            "artifact_root": result.artifact_root,
            "evaluations": [e.model_dump(mode="json") for e in result.evaluations],
            "error": result.error,
            "limitations": list(result.limitations),
        }
        summary = f"{task}: execution={result.receipt.execution_status}; candidate={result.candidate_status}; target_met={result.target_met}"
        record = getattr(self.state, "record", None)
        if callable(record):
            record("translation.result", {"request_id": task, "job_id": receipt.job_id}, summary)
        return summary

    def require_completed(self, request_ids, *, require_validated=False):
        """Deterministic application guard; never trust model-written result fields."""
        if not request_ids:
            raise ValueError("Explicit required request IDs are necessary")
        results = []
        for request_id in request_ids:
            request = TranslationRequest.model_validate(self.state.translation_requests[request_id])
            receipt_data = self.state.translation_receipts.get(request_id)
            if receipt_data is None:
                raise ValueError(f"Required translation was not executed: {request_id}")
            receipt = self.service.status(receipt_data["job_id"])
            # Submit is idempotent and rejects changed policy/request content.
            expected = self.service.submit(request)
            if receipt.job_id != expected.job_id:
                raise ValueError("Receipt belongs to a different request")
            result = self.service.result(receipt.job_id)
            if result is None or result.receipt.execution_status not in {
                "completed",
                "failed",
                "cancelled",
            }:
                raise ValueError(f"Translation has no terminal result: {request_id}")
            if require_validated and (
                result.candidate_status != "validated" or not result.target_met
            ):
                raise ValueError(f"Translation was not validated: {request_id}")
            results.append(result)
        return tuple(results)
