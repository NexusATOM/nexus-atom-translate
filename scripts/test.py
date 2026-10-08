"""Test each separately packaged library without pytest module-name collisions."""

import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
for name in ("core", "agents", "hpc", "science", "controller"):
    package = root / "packages" / f"nexus-atom-{name}"
    subprocess.run(
        [sys.executable, "-m", "pytest", "tests", "-q"], cwd=package, check=True
    )
