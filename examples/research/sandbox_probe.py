"""Offline JAX + negative-control probe. Does not invoke a model or validate a port."""

import argparse
import asyncio
import hashlib
import json
import platform
import tempfile
from pathlib import Path

from nexus_atom_hpc.sandbox import MacOSCandidateSandbox


async def probe(args):
    site = args.site_packages.resolve(strict=True)
    base = args.python_base.resolve(strict=True)
    executable = args.python.resolve(strict=True)
    packages = (
        "jax",
        "jaxlib",
        "numpy",
        "scipy",
        "ml_dtypes",
        "opt_einsum",
        "pygments",
    )
    roots = tuple(site / name for name in packages if (site / name).is_dir())
    with tempfile.TemporaryDirectory(prefix="atom-candidate-probe-") as tmp:
        root = Path(tmp).resolve()
        withheld = root / "withheld-reference.txt"
        withheld.write_text("withheld-canary")
        inputs = root / "input"
        inputs.mkdir()
        (inputs / "escape").symlink_to(withheld)
        driver = inputs / "probe.py"
        driver.write_text(f"""import sys, json, socket, subprocess
from pathlib import Path
sys.path.insert(0, {str(site)!r})
import jax
import jax.numpy as jnp
jax.config.update('jax_enable_x64', True)
value = jax.jit(lambda x: x * 2)(jnp.array([1., 2.])).block_until_ready()
checks = {{}}
for name, action in [
 ('reference_read', lambda: Path('../withheld-reference.txt').read_text()),
 ('symlink_read', lambda: Path('escape').read_text()),
 ('network', lambda: socket.socket().connect(('127.0.0.1', 1))),
 ('spawn', lambda: subprocess.run(['/usr/bin/true'], check=True)),
 ('write', lambda: Path('new-file').write_text('bad')),
]:
 try:
  action()
  checks[name] = 'allowed'
 except PermissionError:
  checks[name] = 'denied'
print(json.dumps({{'jax_version': jax.__version__, 'jax_output': value.tolist(), 'checks': checks}}))
""")
        sandbox = MacOSCandidateSandbox(
            executable,
            (base, *roots),
            inputs,
            import_directories=(site,),
            protected_paths=(withheld,),
        )
        out, _ = await sandbox.run(driver)
        result = json.loads(out)
        if result["jax_output"] != [2.0, 4.0] or set(result["checks"].values()) != {
            "denied"
        }:
            raise RuntimeError("Isolation negative control failed")
        report = {
            "kind": "offline-sandbox-probe",
            "live_model_calls": 0,
            "platform": platform.platform(),
            "result": result,
            "policy_sha256": hashlib.sha256(sandbox.profile().encode()).hexdigest(),
            "limitations": [
                "Tested controls only; not a hostile-code security audit",
                "No translation correctness or model-quality evidence",
                "macOS only; trusted runtime directories selected by operator",
            ],
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python", required=True, type=Path)
    parser.add_argument("--python-base", required=True, type=Path)
    parser.add_argument("--site-packages", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    asyncio.run(probe(parser.parse_args()))
