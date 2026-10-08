"""Durable call reservations; failures and unknown outcomes never refund a call."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

from .runtime import AgentRuntime, payload


class CallBudgetExhausted(RuntimeError):
    pass


class CallAlreadyReserved(RuntimeError):
    pass


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


class CallLedger:
    """A local SQLite call budget shared across processes and restarts.

    Operator configuration is immutable for a ledger. A reservation is consumed
    before inference, including failed/cancelled/crashed attempts. This is not a
    token/dollar limiter and is not tamper-proof against its filesystem owner.
    """

    def __init__(self, path: Path, *, max_calls: int, configuration: dict):
        if type(max_calls) is not int or max_calls <= 0:
            raise ValueError("max_calls must be a positive integer")
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        config = canonical(configuration)
        with self._transaction() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS settings (id INTEGER PRIMARY KEY CHECK(id=1), max_calls INTEGER NOT NULL, configuration TEXT NOT NULL)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS calls (call_key TEXT PRIMARY KEY, reservation_id TEXT UNIQUE NOT NULL, request_sha256 TEXT NOT NULL, status TEXT NOT NULL, started REAL NOT NULL, finished REAL, result_sha256 TEXT, usage TEXT, error_type TEXT)"
            )
            row = db.execute("SELECT max_calls, configuration FROM settings WHERE id=1").fetchone()
            if row is None:
                db.execute("INSERT INTO settings VALUES(1,?,?)", (max_calls, config))
            elif tuple(row) != (max_calls, config):
                raise ValueError("Existing ledger budget/configuration cannot change")
        self.max_calls = max_calls

    @contextmanager
    def _transaction(self):
        db = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def reserve(self, call_key: str, request_sha256: str) -> str:
        if not call_key or len(call_key) > 256:
            raise ValueError("A bounded nonempty call key is required")
        if len(request_sha256) != 64 or any(c not in "0123456789abcdef" for c in request_sha256):
            raise ValueError("A SHA-256 request digest is required")
        with self._transaction() as db:
            if db.execute("SELECT 1 FROM calls WHERE call_key=?", (call_key,)).fetchone():
                raise CallAlreadyReserved("Call key already consumed; inspect its recorded outcome")
            maximum = db.execute("SELECT max_calls FROM settings WHERE id=1").fetchone()[0]
            if db.execute("SELECT COUNT(*) FROM calls").fetchone()[0] >= maximum:
                raise CallBudgetExhausted("Durable model-call budget exhausted")
            reservation = uuid.uuid4().hex
            db.execute(
                "INSERT INTO calls(call_key,reservation_id,request_sha256,status,started) VALUES(?,?,?,'reserved',?)",
                (call_key, reservation, request_sha256, time.time()),
            )
            return reservation

    def finish(self, reservation: str, *, result=None, error_type=None):
        if (result is None) == (error_type is None):
            raise ValueError("Supply exactly one result or error type")
        result_json = canonical(result.model_dump(mode="json")) if result is not None else None
        status = (
            "completed"
            if result is not None
            else ("cancelled" if error_type == "CancelledError" else "failed")
        )
        with self._transaction() as db:
            updated = db.execute(
                "UPDATE calls SET status=?,finished=?,result_sha256=?,usage=?,error_type=? WHERE reservation_id=? AND status='reserved'",
                (
                    status,
                    time.time(),
                    hashlib.sha256(result_json.encode()).hexdigest() if result_json else None,
                    canonical(result.usage.model_dump(mode="json")) if result is not None else None,
                    error_type,
                    reservation,
                ),
            )
            if updated.rowcount != 1:
                raise ValueError("Reservation missing or already terminal")

    def mark_interrupted(self, reservation: str, *, confirmed_process_stopped: bool):
        if confirmed_process_stopped is not True:
            raise ValueError(
                "Confirm the process has stopped before classifying an unknown outcome"
            )
        with self._transaction() as db:
            updated = db.execute(
                "UPDATE calls SET status='interrupted',finished=? WHERE reservation_id=? AND status='reserved'",
                (time.time(), reservation),
            )
            if updated.rowcount != 1:
                raise ValueError("Reservation missing or already terminal")

    def snapshot(self):
        with self._transaction() as db:
            rows = [
                dict(row)
                for row in db.execute("SELECT * FROM calls ORDER BY started,reservation_id")
            ]
            config = dict(db.execute("SELECT * FROM settings WHERE id=1").fetchone())
        return {
            "max_calls": config["max_calls"],
            "configuration": json.loads(config["configuration"]),
            "consumed_calls": len(rows),
            "remaining_calls": max(0, config["max_calls"] - len(rows)),
            "calls": rows,
        }


class BudgetedRuntime(AgentRuntime):
    """Reserve task.id once before dispatch; persisted failure is never replayed."""

    def __init__(self, runtime: AgentRuntime, ledger: CallLedger):
        self.runtime, self.ledger = runtime, ledger

    async def execute(self, task, context, capabilities):
        request = payload(task, context, capabilities)
        request["max_output_tokens"] = context.max_output_tokens
        digest = hashlib.sha256(canonical(request).encode()).hexdigest()
        reservation = self.ledger.reserve(task.id, digest)
        try:
            result = await self.runtime.execute(task, context, capabilities)
        except BaseException as exc:
            # Unknown partial usage stays unknown. The reserved call is consumed.
            self.ledger.finish(reservation, error_type=type(exc).__name__)
            raise
        self.ledger.finish(reservation, result=result)
        return result
