import sys

import pytest
from nexus_atom_core import ResourceRequest

from nexus_atom_hpc import Environment, JobSpec, LocalScheduler, SlurmScheduler, render_script


@pytest.mark.asyncio
async def test_real_local_success_failure_cancel(tmp_path):
    scheduler = LocalScheduler()
    for code, status in [('print("evidence")', "succeeded"), ("raise SystemExit(2)", "failed")]:
        spec = JobSpec(
            argv=(sys.executable, "-c", code), cwd=tmp_path, output_directory=tmp_path / status
        )
        job, result = await scheduler.run(spec)
        assert result.state == status
        if status == "succeeded":
            assert "evidence" in scheduler.stdout(job)
    job = await scheduler.submit(
        JobSpec(
            argv=(sys.executable, "-c", "import time; time.sleep(10)"),
            cwd=tmp_path,
            output_directory=tmp_path / "cancel",
        )
    )
    await scheduler.cancel(job)
    assert (await scheduler.status(job)).state == "cancelled"


@pytest.mark.asyncio
async def test_slurm_submission_accounting_and_restore(tmp_path):
    calls = []

    async def transport(argv):
        calls.append(argv)
        return "42;discover\n" if argv[0] == "sbatch" else "42|COMPLETED|0:0|10|\n"

    scheduler = SlurmScheduler(transport)
    spec = JobSpec(
        argv=("echo", "a; touch unwanted"),
        cwd=tmp_path,
        output_directory=tmp_path / "job",
        resources=ResourceRequest(gpus=1, account="science", gpu_type="a100"),
    )
    job = await scheduler.submit(spec)
    assert "--gres=gpu:a100:1" in calls[0]
    assert (await scheduler.status(job)).gpu_seconds == 10
    assert scheduler.restore(tmp_path / "job/job.json") == job
    assert "'a; touch unwanted'" in render_script(spec)


@pytest.mark.asyncio
async def test_slurm_nonzero_completed_is_failure(tmp_path):
    async def transport(argv):
        return "5" if argv[0] == "sbatch" else "5|COMPLETED|0:9|2|"

    scheduler = SlurmScheduler(transport)
    job = await scheduler.submit(
        JobSpec(argv=("true",), cwd=tmp_path, output_directory=tmp_path / "job")
    )
    assert (await scheduler.status(job)).state == "failed"


@pytest.mark.asyncio
async def test_memory_and_module_initialization(tmp_path):
    calls = []

    async def transport(argv):
        calls.append(argv)
        return "7"

    spec = JobSpec(
        argv=("true",),
        cwd=tmp_path,
        output_directory=tmp_path / "job",
        resources=ResourceRequest(memory="128GiB"),
        environment=Environment(module_init=tmp_path / "module init.sh", modules=("compiler/1.0",)),
    )
    await SlurmScheduler(transport).submit(spec)
    assert "--mem=128G" in calls[0]
    assert "source " in render_script(spec)
