"""Model adapter boundary and independent compiled-Fortran fixture oracle."""

import json
import math
import random
import sys
from pathlib import Path
from typing import Protocol

from nexus_atom_core import ResourceRequest
from nexus_atom_hpc import Environment, JobSpec, LocalScheduler


class ModelAdapter(Protocol):
    name: str
    policy: str
    version: str
    source_name: str

    async def validate(self, directory: Path, seconds: float, backend) -> dict: ...


DRIVER = """program reference
implicit none
integer :: n,i
real(kind=8) :: a
real(kind=8),allocatable :: x(:),y(:),out(:)
read(*,*) n,a
allocate(x(n),y(n),out(n))
read(*,*) x
read(*,*) y
call axpy(n,a,x,y,out)
do i=1,n
write(*,'(ES26.17E3)') out(i)
end do
end program reference
"""
# Harness is operator-owned, not returned by the translator. Fortran runs in the same bounded process tree.
REFERENCE_RUNNER = """import json,subprocess
from pathlib import Path
records=[]
for case in json.loads(Path("cases.json").read_text()):
    x,y,a=case["x"],case["y"],case["a"]
    data=f"{len(x)} {a}\\n"+" ".join(map(str,x))+"\\n"+" ".join(map(str,y))+"\\n"
    reference=subprocess.run(["./reference"],input=data,text=True,capture_output=True,check=True,timeout=10)
    records.append({"id":case["id"],"values":[float(v) for v in reference.stdout.split()]})
Path("reference.json").write_text(json.dumps(records,allow_nan=False))
"""


def cases():
    rng = random.Random(1741)
    data = [
        {"id": "zeros", "a": 0.0, "x": [0.0], "y": [-0.0]},
        {"id": "signs", "a": -2.0, "x": [-3.0, 0.0, 4.0], "y": [1.0, -5.0, 2.0]},
        {"id": "scale", "a": 0.125, "x": [1e-9, 1e6, -1e6], "y": [2e-9, -3e6, 4e6]},
    ]
    for n in (7, 31, 257):
        data.append(
            {
                "id": f"seeded-{n}",
                "a": 1.75,
                "x": [rng.uniform(-10, 10) for _ in range(n)],
                "y": [rng.uniform(-10, 10) for _ in range(n)],
            }
        )
    return data


class FortranAxpyFixture:
    name = "fortran-axpy-fixture"
    policy = "axpy-f64-v1"
    version = "1"
    source_name = "source.f90"

    def __init__(self, compiler="gfortran"):
        self.compiler = compiler

    async def validate(self, directory, seconds, backend):
        (directory / "driver.f90").write_text(DRIVER)
        (directory / "reference_runner.py").write_text(REFERENCE_RUNNER)
        (directory / "cases.json").write_text(json.dumps(cases(), allow_nan=False))
        scheduler = LocalScheduler()
        for step, argv in (
            ("compiler-version", (self.compiler, "--version")),
            (
                "build",
                (
                    self.compiler,
                    "-O2",
                    "-fno-fast-math",
                    "source.f90",
                    "driver.f90",
                    "-o",
                    "reference",
                ),
            ),
            ("reference", (sys.executable, "reference_runner.py")),
            ("validate", backend.validation_command(directory)),
        ):
            _, status = await scheduler.run(
                JobSpec(
                    argv=argv,
                    cwd=directory,
                    output_directory=directory / "jobs" / step,
                    resources=ResourceRequest(walltime="00:10:00"),
                    environment=Environment(variables=backend.environment),
                )
            )
            if status.state != "succeeded":
                raise ValueError(f"{step} failed: {status.state}; inspect job logs")
        observed = json.loads((directory / "observations.json").read_text())
        expected_cases = cases()
        rows = observed["cases"]
        reference_rows = json.loads((directory / "reference.json").read_text())
        good = len(rows) == len(expected_cases)
        max_error = 0.0
        for row, case, oracle in zip(rows, expected_cases, reference_rows, strict=True):
            a, b = oracle["values"], row["candidate"]
            good &= (
                row["id"] == case["id"] == oracle["id"]
                and row["dtype"] == "float64"
                and len(a) == len(b) == len(case["x"])
            )
            for x, y in zip(a, b, strict=True):
                if not (math.isfinite(x) and math.isfinite(y)):
                    good = False
                    continue
                error = abs(x - y)
                max_error = max(max_error, error)
                good &= error <= 1e-12 + 1e-12 * abs(x)
        return {
            "passed": bool(good),
            "cases": len(rows),
            "max_absolute_error": max_error,
            "policy": self.policy,
            "atol": 1e-12,
            "rtol": 1e-12,
            "reference": "independently compiled original Fortran",
            "gradient_validation": "not_run",
        }
