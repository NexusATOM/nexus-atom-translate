"""Compatibility entry point for the consolidated platform installer."""

import runpy
from pathlib import Path

if __name__ == "__main__":
    runpy.run_path(
        str(Path(__file__).resolve().parents[3] / "scripts/bootstrap.py"), run_name="__main__"
    )
