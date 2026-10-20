"""Install the consolidated platform; optionally include a local GEOS checkout."""

import argparse
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--venv", type=Path, default=Path(".venv"))
    parser.add_argument(
        "--geos", type=Path, help="Existing canonical nexus-atom-geos checkout"
    )
    parser.add_argument("--dev", action="store_true")
    parser.add_argument("--jax", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.geos and not (args.geos / "pyproject.toml").is_file():
        parser.error("--geos must contain pyproject.toml")
    venv = args.venv.resolve()
    if not venv.exists():
        subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
    python = venv / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    argv = [str(python), "-m", "pip", "install"]
    if args.dev:
        argv += ["--constraint", str(root / "scripts/development-constraints.txt")]
    for name in ("core", "agents", "hpc", "science", "controller"):
        extras = ["dev"] if args.dev else []
        if args.dev and name == "agents":
            extras += ["nooa", "openai"]
        if args.dev and name == "science":
            extras += ["netcdf", "plots"]
        if args.jax and name == "controller":
            extras += ["translation", "apl-test"]
        suffix = "[" + ",".join(extras) + "]" if extras else ""
        argv += ["-e", str(root / "packages" / f"nexus-atom-{name}") + suffix]
    if args.geos:
        extras = ["dev", "nooa"] if args.dev else []
        if args.jax:
            extras += ["translation"]
        argv += [
            "-e",
            str(args.geos.resolve()) + ("[" + ",".join(extras) + "]" if extras else ""),
        ]
    subprocess.run(argv, check=True)


if __name__ == "__main__":
    main()
