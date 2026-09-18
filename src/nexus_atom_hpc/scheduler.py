"""Job lifecycle shared by local and Slurm execution."""

from __future__ import annotations

import asyncio
import os
import signal
import time
from abc import ABC, abstractmethod

from nexus_atom_core import now, uid

from .jobs import Job, JobSpec, JobStatus
from .resources import ResourceInventory, ResourcePool


class Scheduler(ABC):
    @abstractmethod
    async def submit(self, spec: JobSpec) -> Job: ...
    @abstractmethod
    async def status(self, job: Job) -> JobStatus: ...
    @abstractmethod
    async def cancel(self, job: Job) -> None: ...
    @abstractmethod
    async def resources(self) -> ResourceInventory:
        """Discover descriptive inventory; never allocate or imply availability."""
        ...

    async def wait(
        self, job: Job, *, timeout: float | None = None, poll_seconds: float = 1
    ) -> JobStatus:
        if poll_seconds <= 0 or (timeout is not None and timeout <= 0):
            raise ValueError("Positive timeout and polling interval required")
        started = time.monotonic()
        try:
            while True:
                status = await self.status(job)
                if status.terminal:
                    return status
                if timeout is not None and time.monotonic() - started >= timeout:
                    await self.cancel(job)
                    return JobStatus(state="timed_out", detail="Client wait deadline exceeded")
                await asyncio.sleep(poll_seconds)
        except asyncio.CancelledError:
            await self.cancel(job)
            raise

    async def run(self, spec: JobSpec) -> tuple[Job, JobStatus]:
        job = await self.submit(spec)
        return job, await self.wait(job, timeout=spec.resources.seconds + 60)

    async def allocate(self, spec: JobSpec) -> Job:
        """Submit an allocation with a payload; no orphan interactive allocations."""
        return await self.submit(spec)

    def stdout(self, job: Job) -> str:
        return job.stdout_path.read_text(errors="replace") if job.stdout_path.exists() else ""

    def stderr(self, job: Job) -> str:
        return job.stderr_path.read_text(errors="replace") if job.stderr_path.exists() else ""

    async def usage(self, job: Job) -> dict:
        result = await self.status(job)
        return {"elapsed_seconds": result.elapsed_seconds, "gpu_seconds": result.gpu_seconds}


class LocalScheduler(Scheduler):
    def __init__(self):
        self.jobs = {}

    async def submit(self, spec: JobSpec) -> Job:
        if spec.resources.gpus or spec.resources.nodes != 1:
            raise ValueError(
                "Local scheduler supports one CPU node; use Slurm for GPU reservations"
            )
        if spec.environment.modules or spec.environment.module_init:
            raise ValueError("Load modules before local execution or use the Slurm environment")
        cwd = spec.cwd.resolve(strict=True)
        output = spec.output_directory.resolve()
        output.mkdir(parents=True, exist_ok=False)
        stdout, stderr = output / "stdout.log", output / "stderr.log"
        argv = list(spec.argv)
        if spec.environment.container_image:
            argv = [
                spec.environment.container_runtime,
                "exec",
                str(spec.environment.container_image),
                *argv,
            ]
        with stdout.open("wb") as out, stderr.open("wb") as err:
            process = await asyncio.create_subprocess_exec(
                *argv,
                cwd=cwd,
                env={**os.environ, **spec.environment.variables},
                stdin=asyncio.subprocess.DEVNULL,
                stdout=out,
                stderr=err,
                start_new_session=True,
            )
        job = Job(
            id=uid(),
            backend="local",
            stdout_path=stdout,
            stderr_path=stderr,
            submitted_at=now(),
            resources=spec.resources,
        )
        entry = {"process": process, "start": time.monotonic(), "status": None}
        self.jobs[job.id] = entry
        entry["watcher"] = asyncio.create_task(self._watch(job, spec, entry))
        return job

    async def _watch(self, job, spec, entry):
        process = entry["process"]
        while process.returncode is None:
            elapsed = time.monotonic() - entry["start"]
            limit = (
                sum(p.stat().st_size for p in (job.stdout_path, job.stderr_path))
                > spec.max_output_bytes
            )
            if elapsed >= spec.resources.seconds or limit:
                self._kill(process)
                await process.wait()
                entry["status"] = JobStatus(
                    state="failed" if limit else "timed_out",
                    returncode=process.returncode,
                    elapsed_seconds=elapsed,
                    detail="Output limit" if limit else "Walltime limit",
                )
                return
            await asyncio.sleep(0.02)
        # Reap descendants even if their parent exited before them.
        self._kill(process)
        if entry["status"] is None:
            entry["status"] = JobStatus(
                state="succeeded" if process.returncode == 0 else "failed",
                returncode=process.returncode,
                elapsed_seconds=time.monotonic() - entry["start"],
            )

    @staticmethod
    def _kill(process):
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

    async def status(self, job):
        entry = self.jobs[job.id]
        return entry["status"] or JobStatus(
            state="running", elapsed_seconds=time.monotonic() - entry["start"]
        )

    async def cancel(self, job):
        entry = self.jobs[job.id]
        if entry["status"] is None:
            self._kill(entry["process"])
            await entry["process"].wait()
            entry["status"] = JobStatus(
                state="cancelled",
                returncode=entry["process"].returncode,
                elapsed_seconds=time.monotonic() - entry["start"],
            )
        await entry["watcher"]

    async def resources(self) -> ResourceInventory:
        return ResourceInventory(
            backend="local",
            pools=(ResourcePool(name="local", nodes=1, cpus_per_node=os.cpu_count()),),
        )
