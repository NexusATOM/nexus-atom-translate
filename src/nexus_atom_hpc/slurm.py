"""Slurm CLI adapter with injectable transport and durable job receipts."""

from __future__ import annotations

import asyncio
import re
import shlex
from pathlib import Path

from nexus_atom_core import now

from .jobs import Job, JobSpec, JobStatus
from .resources import ResourceInventory, parse_slurm_resources
from .scheduler import Scheduler


async def command(argv: list[str]) -> str:
    process = await asyncio.create_subprocess_exec(
        *argv, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )
    try:
        out, err = await asyncio.wait_for(process.communicate(), 30)
    except BaseException:
        if process.returncode is None:
            process.kill()
        await process.wait()
        raise
    if process.returncode:
        raise RuntimeError(f"{argv[0]} failed: {err.decode(errors='replace')[:2000]}")
    return out.decode()


def job_id(value):
    if not re.fullmatch(r"\d+(?:_\d+)?", value):
        raise ValueError("Invalid Slurm job ID")
    return value


def render_script(spec: JobSpec) -> str:
    env = spec.environment
    lines = ["#!/bin/bash", "set -euo pipefail"]
    for name, value in env.variables.items():
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            raise ValueError("Invalid environment variable name")
        lines.append(f"export {name}={shlex.quote(value)}")
    if env.module_init:
        lines.append("source " + shlex.quote(str(env.module_init)))
    if env.modules:
        lines.append(
            'type module >/dev/null 2>&1 || { echo "module command unavailable" >&2; exit 1; }'
        )
        lines.append("module purge")
        lines += ["module load " + shlex.quote(module) for module in env.modules]
    argv = list(spec.argv)
    if env.container_image:
        argv = [env.container_runtime, "exec", str(env.container_image), *argv]
    lines += ["cd -- " + shlex.quote(str(spec.cwd.resolve())), "exec " + shlex.join(argv)]
    return "\n".join(lines) + "\n"


class SlurmScheduler(Scheduler):
    def __init__(self, transport=command):
        self.transport = transport

    async def submit(self, spec: JobSpec) -> Job:
        output = spec.output_directory.resolve()
        output.mkdir(parents=True, exist_ok=False)
        script = output / "job.sh"
        script.write_text(render_script(spec))
        r = spec.resources
        argv = [
            "sbatch",
            "--parsable",
            f"--nodes={r.nodes}",
            f"--cpus-per-task={r.cpus}",
            f"--mem={r.memory.removesuffix('B').removesuffix('i')}",
            f"--time={r.walltime}",
            f"--output={output / 'stdout.log'}",
            f"--error={output / 'stderr.log'}",
        ]
        if r.account:
            argv.append(f"--account={r.account}")
        if r.partition:
            argv.append(f"--partition={r.partition}")
        if r.gpus:
            argv.append(f"--gres=gpu:{r.gpu_type + ':' if r.gpu_type else ''}{r.gpus}")
        argv.append(str(script))
        response = (await self.transport(argv)).strip()
        identifier = job_id(response.split(";")[0])
        job = Job(
            id=identifier,
            backend="slurm",
            stdout_path=output / "stdout.log",
            stderr_path=output / "stderr.log",
            submitted_at=now(),
            resources=r,
        )
        (output / "job.json").write_text(job.model_dump_json(indent=2))
        return job

    async def status(self, job: Job) -> JobStatus:
        identifier = job_id(job.id)
        response = await self.transport(
            [
                "sacct",
                "--noheader",
                "--parsable2",
                "--allocations",
                "--jobs",
                identifier,
                "--format=JobIDRaw,State,ExitCode,ElapsedRaw",
            ]
        )
        for line in response.splitlines():
            fields = line.split("|")
            if len(fields) < 4 or fields[0] != identifier:
                continue
            raw = fields[1].split()[0].rstrip("+")
            code, signal = map(int, fields[2].split(":"))
            elapsed = float(fields[3])
            mapping = {
                "PENDING": "pending",
                "CONFIGURING": "pending",
                "RUNNING": "running",
                "COMPLETING": "running",
                "COMPLETED": "succeeded",
                "FAILED": "failed",
                "CANCELLED": "cancelled",
                "TIMEOUT": "timed_out",
                "OUT_OF_MEMORY": "failed",
                "NODE_FAIL": "failed",
                "PREEMPTED": "failed",
                "BOOT_FAIL": "failed",
                "DEADLINE": "timed_out",
            }
            state = mapping.get(raw, "unknown")
            if state == "succeeded" and (code or signal):
                state = "failed"
            return JobStatus(
                state=state,
                returncode=code or (-signal if signal else 0),
                elapsed_seconds=elapsed,
                gpu_seconds=elapsed * job.resources.gpus * job.resources.nodes,
                detail=raw,
            )
        queue = (
            await self.transport(["squeue", "--noheader", "--jobs", identifier, "--format=%T"])
        ).strip()
        return JobStatus(
            state="pending"
            if queue == "PENDING"
            else "running"
            if queue in {"RUNNING", "COMPLETING"}
            else "unknown",
            detail=queue or "Accounting not available yet",
        )

    async def cancel(self, job):
        await self.transport(["scancel", job_id(job.id)])

    async def resources(self) -> ResourceInventory:
        output = await self.transport(["sinfo", "--noheader", "--format=%P|%a|%l|%D|%G"])
        return parse_slurm_resources(output)

    @staticmethod
    def restore(receipt: Path) -> Job:
        job = Job.model_validate_json(receipt.read_text())
        job_id(job.id)
        if job.backend != "slurm":
            raise ValueError("Not a Slurm receipt")
        return job
