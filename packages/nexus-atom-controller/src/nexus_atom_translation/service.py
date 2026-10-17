"""Single-host durable component service over Nexus's verified experiment store.

No remote worker or model service is started. Plugins are operator-trusted Python.
"""

import hashlib
import json
import math
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path

from nexus_atom_core import (
    Budget,
    Capability,
    CapabilityRegistry,
    Evaluation,
    Evaluator,
    Goal,
    Plan,
    Plugin,
    Task,
    TaskGraph,
    TaskResult,
    canonical,
    uid,
)

from nexus_atom_controller.engine import Controller, SequencePlanner
from nexus_atom_controller.store import Store

from .contracts import Receipt, TranslationRequest, TranslationResult


def digest(data):
    return hashlib.sha256(data).hexdigest()


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".translation-")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


class _Translate(Capability):
    name = "translation.execute"

    def __init__(self, source, model, backend):
        self.source, self.model, self.backend = source, model, backend

    async def execute(self, task, context):
        root = context.directory
        for name in (self.model.source_name, self.backend.output_name):
            if Path(name).name != name or name in {".", ".."}:
                raise ValueError("Adapter file names must be single safe components")
        (root / self.model.source_name).write_bytes(self.source)
        if callable(getattr(self.backend, "translate_in_workspace", None)):
            candidate = await self.backend.translate_in_workspace(
                self.source.decode("utf-8"), root, self.model, context
            )
        else:
            candidate = self.backend.translate(self.source.decode("utf-8"))
        (root / self.backend.output_name).write_text(candidate)
        report = await self.model.validate(root, context.remaining.wall_seconds, self.backend)
        (root / "validation.json").write_bytes(canonical(report))
        return TaskResult(task_id=task.id, status="succeeded")


class _Numerical(Evaluator):
    name = "numerical"

    async def evaluate(self, goal, results, directory):
        report = json.loads((directory / "validation.json").read_text())
        return Evaluation(
            evaluator=self.name,
            passed=report["passed"] is True,
            metrics={"max_absolute_error": report["max_absolute_error"]},
            evidence=("validation.json", "observations.json", "reference.json", "cases.json"),
            reasons=() if report["passed"] else ("Compiled reference comparison failed",),
        )


class _Performance(Evaluator):
    name = "performance"

    def __init__(self, minimum_speedup):
        self.minimum_speedup = minimum_speedup

    async def evaluate(self, goal, results, directory):
        path = directory / "optimization.json"
        if not path.is_file():
            return Evaluation(
                evaluator=self.name, passed=False, reasons=("No optimization evidence",)
            )
        record = json.loads(path.read_text())
        speedup = record.get("speedup")
        measured = type(speedup) in (int, float) and math.isfinite(speedup)
        candidate = directory / "candidate.py"
        same_candidate = candidate.is_file() and record.get("candidate_sha256") == digest(
            candidate.read_bytes()
        )
        passed = (
            record.get("status") == "performance_accepted"
            and record.get("comparable") is True
            and measured
            and speedup >= self.minimum_speedup
            and record.get("minimum_speedup") == self.minimum_speedup
            and same_candidate
        )
        return Evaluation(
            evaluator=self.name,
            passed=passed,
            metrics={"speedup": speedup} if measured else {},
            evidence=("optimization.json",),
            reasons=() if passed else ("Measured acceleration target was not met",),
        )


class _Plugin(Plugin):
    name = "translation"

    def __init__(self, source, model, backend):
        self.source, self.model, self.backend = source, model, backend

    def capabilities(self):
        return [_Translate(self.source, self.model, self.backend)]

    def evaluators(self):
        evaluators = [_Numerical()]
        if getattr(self.backend, "optimization_objective", None):
            evaluators.append(_Performance(self.backend.minimum_speedup))
        return evaluators


class TranslationService:
    """Explicit operator registry; requests cannot configure executables/providers."""

    def __init__(self, root: Path, source_root: Path, *, models, backends):
        self.root = Path(root).resolve()
        self.source_root = Path(source_root).resolve(strict=True)
        self.models, self.backends = dict(models), dict(backends)
        self.store = Store(self.root)
        self.store.db.execute("""CREATE TABLE IF NOT EXISTS translation_requests(
            job TEXT PRIMARY KEY, request_id TEXT UNIQUE NOT NULL, key TEXT UNIQUE NOT NULL,
            sha TEXT NOT NULL, spec TEXT NOT NULL, state TEXT NOT NULL, attempt INTEGER NOT NULL,
            result TEXT, result_sha TEXT)""")
        self.store.db.commit()

    def close(self):
        self.store.close()

    @contextmanager
    def _lock(self):
        import fcntl

        with (self.root / ".translation.lock").open("a") as stream:
            try:
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise RuntimeError("Translation worker is active; query status instead") from exc
            try:
                yield
            finally:
                fcntl.flock(stream, fcntl.LOCK_UN)

    def _row(self, job):
        row = self.store.db.execute(
            "SELECT * FROM translation_requests WHERE job=?", (job,)
        ).fetchone()
        if row is None:
            raise KeyError(job)
        if digest(row["spec"].encode()) != row["sha"]:
            raise ValueError("Request integrity check failed")
        return row

    def _receipt(self, row):
        return Receipt(
            job_id=row["job"],
            request_id=row["request_id"],
            request_sha256=row["sha"],
            execution_status=row["state"],
            attempt=row["attempt"],
        )

    def _source(self, job):
        path = self.root / "requests" / job / "source.f90"
        if path.is_symlink():
            raise ValueError("Symlinked source snapshot")
        data = path.read_bytes()
        request = TranslationRequest.model_validate_json(self._row(job)["spec"])
        if digest(data) != request.source.sha256:
            raise ValueError("Source snapshot integrity check failed")
        return data

    def submit(self, request: TranslationRequest):
        # Revalidate nested mutable values; frozen models are not a security sandbox.
        request = TranslationRequest.model_validate_json(request.model_dump_json())
        raw = canonical(request)
        with self._lock():
            existing = self.store.db.execute(
                "SELECT * FROM translation_requests WHERE key=? OR request_id=?",
                (request.idempotency_key, request.request_id),
            ).fetchall()
            if existing:
                if len(existing) != 1 or existing[0]["sha"] != digest(raw):
                    raise ValueError("Request identity reused with different content")
                return self.status(existing[0]["job"])
            model = self.models.get(request.model)
            backend = self.backends.get(request.backend)
            if model is None or backend is None:
                raise ValueError("Unsupported model/backend; no implicit fallback")
            if request.validation_policy != model.policy:
                raise ValueError("Unapproved validation policy")
            relative = Path(request.source.path)
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError("Source must be an approved relative path")
            path = self.source_root / relative
            if any(
                p.is_symlink() for p in (path, *path.parents)
            ) or not path.resolve().is_relative_to(self.source_root):
                raise ValueError("Source path escapes approved root or traverses a symlink")
            if path.stat().st_size > 262144:
                raise ValueError("Source exceeds 256 KiB")
            source = path.read_bytes()
            if digest(source) != request.source.sha256:
                raise ValueError("Stale source digest")
            job = uid()
            atomic(self.root / "requests" / job / "source.f90", source)
            # Pin implementation versions with the receipt, independently of the model-facing request.
            atomic(
                self.root / "requests" / job / "implementations.json",
                canonical(
                    {
                        "model": model.version,
                        "backend": backend.version,
                    }
                ),
            )
            with self.store.db:
                self.store.db.execute(
                    "INSERT INTO translation_requests VALUES(?,?,?,?,?,'queued',0,NULL,NULL)",
                    (job, request.request_id, request.idempotency_key, digest(raw), raw.decode()),
                )
            return self.status(job)

    def status(self, job):
        return self._receipt(self._row(job))

    def result(self, job):
        row = self._row(job)
        if row["result"] is None:
            return None
        if digest(row["result"].encode()) != row["result_sha"]:
            raise ValueError("Result integrity check failed")
        result = TranslationResult.model_validate_json(row["result"])
        self._source(job)
        if result.experiment_id:
            goal_id = f"{job}-{result.receipt.attempt}"
            history = self.store.history(goal_id)
            if (
                len(history) != 1
                or history[0].id != result.experiment_id
                or history[0].artifacts != result.artifacts
            ):
                raise ValueError("Result/experiment identity mismatch")
        return result

    def _finish(self, job, result):
        raw = canonical(result)
        with self.store.db:
            self.store.db.execute(
                "UPDATE translation_requests SET state=?,result=?,result_sha=? WHERE job=?",
                (result.receipt.execution_status, raw.decode(), digest(raw), job),
            )
        return self.result(job)

    async def run(self, job):
        with self._lock():
            row = self._row(job)
            if row["state"] in {"completed", "failed", "cancelled"}:
                return self.result(job)
            if row["state"] in {"running", "interrupted"}:
                raise ValueError(
                    "Interrupted worker requires explicit recovery; never replay silently"
                )
            request = TranslationRequest.model_validate_json(row["spec"])
            if row["attempt"] >= request.max_attempts:
                raise ValueError("Request attempt budget exhausted")
            source = self._source(job)
            model, backend = self.models[request.model], self.backends[request.backend]
            saved = json.loads((self.root / "requests" / job / "implementations.json").read_text())
            if saved != {"model": model.version, "backend": backend.version}:
                raise ValueError("Implementation changed; create a new request")
            attempt = row["attempt"] + 1
            with self.store.db:
                self.store.db.execute(
                    "UPDATE translation_requests SET state='running',attempt=?,result=NULL,result_sha=NULL WHERE job=?",
                    (attempt, job),
                )
            goal = Goal(
                id=f"{job}-{attempt}",
                objective=f"Bounded {request.model} to {request.backend}",
                constraints=(
                    ("translation.numerical", "translation.performance")
                    if getattr(backend, "optimization_objective", None)
                    else ("translation.numerical",)
                ),
                target=(
                    {"speedup": backend.minimum_speedup}
                    if getattr(backend, "optimization_objective", None)
                    else {}
                ),
            )
            registry = CapabilityRegistry()
            registry.register(_Plugin(source, model, backend))
            plan = Plan(
                hypothesis="Translate supported source and compare independently compiled reference",
                graph=TaskGraph(
                    tasks=(
                        Task(
                            id="translate",
                            capability="translation.execute",
                            parameters={
                                "request": request.model_dump(mode="json"),
                                "implementations": saved,
                            },
                            timeout_seconds=request.wall_seconds,
                        ),
                    )
                ),
            )
            try:
                state = await Controller(
                    registry,
                    SequencePlanner([plan]),
                    self.store,
                    Budget(max_experiments=1, max_tasks=1, wall_seconds=request.wall_seconds),
                    allowed_capabilities={"translation.execute"},
                ).run(goal)
                history = self.store.history(goal.id)
                experiment = history[-1] if history else None
                executed = bool(
                    experiment
                    and all(r.status == "succeeded" for r in experiment.results)
                    and len(experiment.results) == 1
                )
                status = "completed" if executed else "failed"
                numeric_valid = executed and any(
                    item.evaluator == "translation.numerical" and item.passed
                    for item in (experiment.evaluations if experiment else ())
                )
                valid = executed and goal.satisfied(experiment.evaluations if experiment else ())
                receipt = self.status(job).model_copy(update={"execution_status": status})
                errors = [r.error for r in experiment.results if r.error] if experiment else []
                proposed = bool(
                    experiment
                    and any(
                        artifact.path.endswith("/candidate.py")
                        or artifact.path == "candidate.py"
                        for artifact in experiment.artifacts
                    )
                )
                result = TranslationResult(
                    receipt=receipt,
                    candidate_status="validated"
                    if numeric_valid
                    else "rejected"
                    if executed or proposed
                    else "not_proposed",
                    target_met=valid,
                    experiment_id=experiment.id if experiment else None,
                    evaluations=experiment.evaluations if experiment else (),
                    artifacts=experiment.artifacts if experiment else (),
                    artifact_root=str(self.store.directory(experiment.id)) if experiment else None,
                    error="; ".join(errors) or (None if executed else state["status"]),
                )
                return self._finish(job, result)
            except BaseException:
                with self.store.db:
                    self.store.db.execute(
                        "UPDATE translation_requests SET state='interrupted' WHERE job=?", (job,)
                    )
                raise

    async def recover(self, job, *, previous_processes_stopped=False):
        """Reconcile recorded evidence; caller must confirm abandoned local processes stopped."""
        with self._lock():
            row = self._row(job)
            if row["state"] not in {"running", "interrupted"}:
                raise ValueError("Only interrupted/running receipts can be recovered")
            if not previous_processes_stopped:
                raise ValueError("Confirm previous local processes stopped before recovery")
            goal_id = f"{job}-{row['attempt']}"
            try:
                goal = self.store.load_goal(goal_id)
            except KeyError:
                pass
            else:
                # No new plan may execute during recovery. Preserve abandoned evidence.
                await Controller(CapabilityRegistry(), SequencePlanner([]), self.store).run(
                    goal, recover_interrupted=True
                )
                history = self.store.history(goal_id)
                if history and history[-1].status != "interrupted":
                    e = history[-1]
                    executed = len(e.results) == 1 and all(
                        r.status == "succeeded" for r in e.results
                    )
                    valid = executed and goal.satisfied(e.evaluations)
                    return self._finish(
                        job,
                        TranslationResult(
                            receipt=self.status(job).model_copy(
                                update={"execution_status": "completed" if executed else "failed"}
                            ),
                            candidate_status="validated"
                            if valid
                            else "rejected"
                            if executed
                            else "not_proposed",
                            target_met=valid,
                            experiment_id=e.id,
                            evaluations=e.evaluations,
                            artifacts=e.artifacts,
                            artifact_root=str(self.store.directory(e.id)),
                        ),
                    )
            request = TranslationRequest.model_validate_json(row["spec"])
            with self.store.db:
                self.store.db.execute(
                    "UPDATE translation_requests SET state=? WHERE job=?",
                    ("queued" if row["attempt"] < request.max_attempts else "interrupted", job),
                )
            return self.status(job)

    def cancel_queued(self, job):
        with self._lock():
            if self.status(job).execution_status != "queued":
                raise ValueError(
                    "Only queued jobs can be cancelled here; cancel the owning run coroutine for active local work"
                )
            return self._finish(
                job,
                TranslationResult(
                    receipt=self.status(job).model_copy(update={"execution_status": "cancelled"}),
                    candidate_status="not_proposed",
                    target_met=False,
                ),
            )
