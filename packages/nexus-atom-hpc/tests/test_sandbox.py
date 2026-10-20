import json
import os
import platform
import sys
from pathlib import Path

import pytest

from nexus_atom_hpc.sandbox import MacOSCandidateSandbox, candidate_sandbox, native_python


def test_policy_rejects_reference_inside_allowed_input(tmp_path):
    sandbox = MacOSCandidateSandbox(
        Path(sys.executable),
        (Path(sys.base_prefix),),
        tmp_path,
        protected_paths=(tmp_path / "oracle.json",),
    )
    with pytest.raises(ValueError, match="overlaps"):
        sandbox.profile()


def test_symlink_cannot_hide_protected_overlap(tmp_path):
    source = tmp_path / "reference"
    source.mkdir()
    link = tmp_path / "link"
    link.symlink_to(source)
    sandbox = MacOSCandidateSandbox(
        Path(sys.executable),
        (Path(sys.base_prefix),),
        link,
        protected_paths=(source / "oracle.json",),
    )
    with pytest.raises(ValueError, match="overlaps"):
        sandbox.profile()


@pytest.mark.skipif(
    not (
        (platform.system() == "Darwin" and os.environ.get("ATOM_TEST_MACOS_SANDBOX") == "1")
        or (platform.system() == "Linux" and os.environ.get("ATOM_TEST_LINUX_SANDBOX") == "1")
    ),
    reason="Explicit opt-in required for macOS sandbox integration test",
)
@pytest.mark.asyncio
async def test_real_boundary_and_bounded_execution(tmp_path):
    outside = tmp_path / "withheld"
    outside.write_text("not visible")
    inside = tmp_path / "input"
    inside.mkdir()
    (inside / "link").symlink_to(outside)
    driver = inside / "probe.py"
    driver.write_text("""import json, socket, subprocess
from pathlib import Path
results = {}
for key, action in [
 ('read', lambda: Path('../withheld').read_text()),
 ('symlink', lambda: Path('link').read_text()),
 ('write', lambda: Path('new-file').write_text('bad')),
 ('network', lambda: socket.socket().connect(('127.0.0.1', 1))),
 ('spawn', lambda: subprocess.run(['/usr/bin/true'], check=True)),
]:
 try:
  action()
  results[key] = 'allowed'
 except OSError:
  results[key] = 'denied'
print(json.dumps(results))
""")
    native = native_python()
    sandbox = candidate_sandbox(
        native,
        (Path(sys.base_prefix),),
        inside,
        protected_paths=(outside,),
    )
    out, _ = await sandbox.run(driver)
    results = json.loads(out)
    for key in ("read", "symlink", "write", "network"):
        assert results[key] == "denied"
    if platform.system() == "Darwin":
        assert results["spawn"] == "denied"
    driver.write_text("while True: pass")
    with pytest.raises(TimeoutError):
        await sandbox.run(driver, timeout=0.2)
    with pytest.raises(RuntimeError, match="Sandbox process exited"):
        await sandbox.run(driver, timeout=10, cpu_seconds=1)
    driver.write_text('print("x" * 20000)')
    with pytest.raises(ValueError, match="output limit"):
        await sandbox.run(driver, max_bytes=100)


def test_failure_exception_keeps_bounded_streams_and_final_cause():
    from nexus_atom_hpc.sandbox import SandboxExecutionError

    stderr = b"context\n" * 500 + b"PermissionError: denied\n"
    error = SandboxExecutionError(1, b"partial output", stderr)
    assert error.returncode == 1 and error.stdout == b"partial output"
    assert error.stderr == stderr
    assert str(error).endswith("PermissionError: denied\n")
    assert len(str(error)) < 2100
