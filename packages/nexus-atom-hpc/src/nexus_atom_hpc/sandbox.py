"""Linux and macOS candidate runners with an explicit trusted-runtime read allowlist.

This is a local research boundary, not a portable VM or an audited hostile-code
service. Runtime directories are trusted input; never include a source checkout,
reference outputs, credentials or writable third-party code in the allowlist.
"""

from __future__ import annotations

import asyncio
import json
import math
import os
import platform
import shutil
import signal
import sys
from dataclasses import dataclass
from pathlib import Path


def _quote(path: Path) -> str:
    return json.dumps(str(path.resolve()), ensure_ascii=True)


class SandboxExecutionError(RuntimeError):
    """Retain bounded process output and its final diagnostic on nonzero exit."""

    def __init__(self, returncode: int, stdout: bytes, stderr: bytes):
        self.returncode, self.stdout, self.stderr = returncode, stdout, stderr
        super().__init__(
            f"Sandbox process exited {returncode}: {stderr.decode(errors='replace')[-2000:]}"
        )


@dataclass(frozen=True)
class MacOSCandidateSandbox:
    executable: Path
    runtime_roots: tuple[Path, ...]
    input_directory: Path
    import_directories: tuple[Path, ...] = ()
    protected_paths: tuple[Path, ...] = ()

    def profile(self) -> str:
        executable = self.executable.resolve(strict=True)
        roots = tuple(p.resolve(strict=True) for p in self.runtime_roots)
        inputs = self.input_directory.resolve(strict=True)
        if not inputs.is_dir() or not all(p.is_dir() for p in roots):
            raise ValueError("Runtime and input roots must be directories")
        if not any(executable.is_relative_to(p) for p in roots):
            raise ValueError("Executable must be inside a trusted runtime root")
        # OS libraries are part of the trusted computing base. Import-directory
        # listings expose names, not arbitrary module contents.
        reads = (Path("/System"), Path("/usr/lib"), *roots, inputs)
        listings = tuple(p.resolve(strict=True) for p in self.import_directories)
        if not all(p.is_dir() for p in listings):
            raise ValueError("Import listings must be directories")
        for protected in self.protected_paths:
            protected = protected.resolve()
            if any(protected.is_relative_to(root) for root in reads) or protected in listings:
                raise ValueError("Protected path overlaps a readable root")
        lines = [
            "(version 1)",
            "(allow default)",
            "(deny file-read* file-write*)",
            "(allow file-read-metadata)",
            '(allow file-read* (literal "/"))',
        ]
        lines += [f"(allow file-read* (subpath {_quote(p)}))" for p in reads]
        lines += [f"(allow file-read* (literal {_quote(p)}))" for p in listings]
        lines += [
            '(allow file-read* file-write* (literal "/dev/null"))',
            '(allow file-read* (literal "/dev/urandom") (literal "/dev/random"))',
            "(deny network*)",
            "(deny process-fork)",
            "(deny mach-lookup)",
            f"(deny process-exec (require-not (literal {_quote(executable)})))",
        ]
        return "\n".join(lines) + "\n"

    def command_prefix(self):
        if platform.system() != "Darwin":
            raise RuntimeError("macOS sandbox backend unavailable on this platform")
        return ["/usr/bin/sandbox-exec", "-p", self.profile()]

    async def run(
        self,
        script: Path,
        *,
        arguments: tuple[str, ...] = (),
        timeout: float = 60,
        max_bytes: int = 1_000_000,
        cpu_seconds: int = 60,
    ) -> tuple[bytes, bytes]:
        """Run one staged Python script; no shell, inherited env, files or stdin.

        Output is bounded per stream and process groups are killed on all exits.
        Candidate errors never imply numerical acceptance. Resource hardening
        beyond wall/output limits remains the study launcher's responsibility.
        """
        if (
            not math.isfinite(timeout)
            or timeout <= 0
            or max_bytes <= 0
            or type(cpu_seconds) is not int
            or cpu_seconds <= 0
        ):
            raise ValueError("Positive wall and output limits required")
        script = script.resolve(strict=True)
        if not script.is_relative_to(self.input_directory.resolve()):
            raise ValueError("Stage the script inside the input directory")
        prefix = self.command_prefix()
        bootstrap = (
            "import resource,runpy,sys; "
            "resource.setrlimit(resource.RLIMIT_CPU,(int(sys.argv[2]),int(sys.argv[2]))); "
            "sys.argv=[sys.argv[1],*sys.argv[3:]]; runpy.run_path(sys.argv[0],run_name='__main__')"
        )
        process = await asyncio.create_subprocess_exec(
            *prefix,
            str(self.executable.resolve()),
            "-I",
            "-S",
            "-c",
            bootstrap,
            str(script),
            str(cpu_seconds),
            *arguments,
            cwd=self.input_directory,
            env={"PATH": "/usr/bin:/bin", "JAX_PLATFORMS": "cpu"},
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            start_new_session=True,
            close_fds=True,
        )

        async def bounded(stream):
            data = bytearray()
            while chunk := await stream.read(65536):
                if len(data) + len(chunk) > max_bytes:
                    raise ValueError("Sandbox output limit exceeded")
                data.extend(chunk)
            return bytes(data)

        tasks = [
            asyncio.create_task(bounded(process.stdout)),
            asyncio.create_task(bounded(process.stderr)),
            asyncio.create_task(process.wait()),
        ]
        try:
            out, err, code = await asyncio.wait_for(asyncio.gather(*tasks), timeout)
            if code:
                raise SandboxExecutionError(code, out, err)
            return out, err
        finally:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            await process.wait()


class LinuxCandidateSandbox(MacOSCandidateSandbox):
    """Bubblewrap allowlist: read-only inputs/runtime, private PID and network.

    Children inherit the namespace; fork is not disabled. CPU limits apply per
    process and no aggregate memory bound is claimed. Never fall back to a plain
    subprocess if user namespaces or bubblewrap are unavailable.
    """

    def mounts(self):
        executable = self.executable.resolve(strict=True)
        roots = tuple(p.resolve(strict=True) for p in self.runtime_roots)
        inputs = self.input_directory.resolve(strict=True)
        if not inputs.is_dir() or not all(p.is_dir() for p in roots):
            raise ValueError("Runtime and input roots must be directories")
        if not any(executable.is_relative_to(p) for p in roots):
            raise ValueError("Executable must be inside a trusted runtime root")
        libraries = tuple(
            p
            for p in (Path("/lib"), Path("/lib64"), Path("/usr/lib"), Path("/etc/ld.so.cache"))
            if p.exists()
        )
        reads = (*libraries, *roots, inputs)
        for protected in self.protected_paths:
            protected = protected.resolve()
            if any(
                protected.is_relative_to(p.resolve()) or p.resolve().is_relative_to(protected)
                for p in reads
            ):
                raise ValueError("Protected path overlaps a readable root")
        return tuple(dict.fromkeys(reads))

    def profile(self):
        return json.dumps(
            {
                "backend": "linux-bubblewrap",
                "read_only": [str(p) for p in self.mounts()],
                "network": False,
                "private_pid_namespace": True,
            },
            sort_keys=True,
        )

    def command_prefix(self):
        if platform.system() != "Linux":
            raise RuntimeError("Linux sandbox backend unavailable on this platform")
        bwrap = shutil.which("bwrap")
        if bwrap is None:
            raise RuntimeError("Linux candidate isolation requires bubblewrap (bwrap)")
        argv = [
            bwrap,
            "--unshare-all",
            "--die-with-parent",
            "--new-session",
            "--cap-drop",
            "ALL",
            "--clearenv",
            "--setenv",
            "PATH",
            "/usr/bin:/bin",
            "--setenv",
            "JAX_PLATFORMS",
            "cpu",
            "--proc",
            "/proc",
            "--dev",
            "/dev",
        ]
        for path in self.mounts():
            argv += ["--ro-bind", str(path), str(path)]
        argv += ["--chdir", str(self.input_directory.resolve()), "--"]
        return argv


def candidate_sandbox(*args, **kwargs):
    """Select an enforced host backend; unsupported hosts fail closed."""
    if platform.system() == "Linux":
        return LinuxCandidateSandbox(*args, **kwargs)
    if platform.system() == "Darwin":
        return MacOSCandidateSandbox(*args, **kwargs)
    raise RuntimeError("Candidate isolation requires Linux/bubblewrap or macOS")


def native_python():
    """Base interpreter, without assuming a macOS framework on Linux."""
    base = Path(sys.base_prefix)
    if platform.system() == "Darwin":
        executable = base / "Resources/Python.app/Contents/MacOS/Python"
    else:
        executable = Path(getattr(sys, "_base_executable", sys.executable))
    return executable.resolve(strict=True)


async def check_candidate_sandbox():
    """Exercise the host boundary before spending any inference calls."""
    import tempfile

    with tempfile.TemporaryDirectory(prefix="atom-sandbox-check-") as temporary:
        root = Path(temporary)
        secret = root / "withheld"
        secret.write_text("withheld")
        inputs = root / "input"
        inputs.mkdir()
        script = inputs / "probe.py"
        script.write_text(
            "from pathlib import Path\n"
            "try: Path('../withheld').read_text()\n"
            "except OSError: print('isolated')\n"
            "else: raise RuntimeError('Sandbox exposed protected data')\n"
        )
        sandbox = candidate_sandbox(
            native_python(), (Path(sys.base_prefix),), inputs, protected_paths=(secret,)
        )
        stdout, _ = await sandbox.run(script, timeout=15)
        if stdout.strip() != b"isolated":
            raise RuntimeError("Sandbox preflight failed")
