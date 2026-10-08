"""Explicit backend registry. The first translator accepts one small Fortran grammar."""

import re
import sys
from pathlib import Path
from typing import Protocol


class TranslationBackend(Protocol):
    name: str
    version: str
    output_name: str
    environment: dict[str, str]

    def validation_command(self, directory: Path) -> tuple[str, ...]: ...

    def translate(self, source: str) -> str: ...


# Full-match grammar, not a search/replace on arbitrary Fortran. Comments/spacing are ignored.
SOURCE = """subroutine axpy(n,a,x,y,out)
implicit none
integer,intent(in)::n
real(kind=8),intent(in)::a,x(n),y(n)
real(kind=8),intent(out)::out(n)
integer::i
do i=1,n
out(i)=a*x(i)+y(i)
end do
end subroutine axpy
"""


def normalized(source):
    return re.sub(
        r"\s+", "", "\n".join(line.split("!", 1)[0] for line in source.splitlines())
    ).lower()


class JaxAxpyBackend:
    name = "jax-axpy-v1"
    version = "1"
    output_name = "candidate.py"
    environment = {"JAX_PLATFORMS": "cpu", "JAX_ENABLE_X64": "true"}

    def validation_command(self, directory):
        (directory / "candidate_runner.py").write_text(JAX_RUNNER)
        return (sys.executable, "candidate_runner.py")

    def translate(self, source: str) -> str:
        if normalized(source) != normalized(SOURCE):
            raise ValueError(
                "Unsupported Fortran: jax-axpy-v1 accepts only the documented AXPY routine"
            )
        return '''"""Generated from the supported Fortran AXPY routine; float64 CPU only."""
import jax
jax.config.update("jax_enable_x64", True)
import jax.numpy as jnp

@jax.jit
def compute(a, x, y):
    return jnp.asarray(a, dtype=jnp.float64) * x + y
'''


JAX_RUNNER = """import importlib.util,json,time,platform
from pathlib import Path
import jax
jax.config.update("jax_enable_x64", True)
import jax.numpy as jnp
spec=importlib.util.spec_from_file_location("candidate", "candidate.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
records=[]
for case in json.loads(Path("cases.json").read_text()):
    x,y,a=case["x"],case["y"],case["a"]
    dx=jnp.asarray(x,dtype=jnp.float64); dy=jnp.asarray(y,dtype=jnp.float64)
    start=time.perf_counter(); value=m.compute(a,dx,dy); value.block_until_ready(); first=time.perf_counter()-start
    samples=[]
    for _ in range(5):
        start=time.perf_counter(); value=m.compute(a,dx,dy); value.block_until_ready(); samples.append(time.perf_counter()-start)
    records.append({"id":case["id"],"candidate":value.tolist(),"dtype":str(value.dtype),
        "first_call_seconds":first,"steady_seconds":samples})
Path("observations.json").write_text(json.dumps({"cases":records,"jax_version":jax.__version__,
    "device":str(jax.devices()[0]),"python":platform.python_version(),
    "timing_scope":"JAX CPU dispatch plus completed execution; first call includes compilation; no reference timing comparison"},allow_nan=False))
"""
