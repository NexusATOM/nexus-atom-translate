"""Opt-in macOS candidate runner with an explicit trusted-runtime read allowlist.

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
import signal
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
        if platform.system() != "Darwin":
            raise RuntimeError("macOS sandbox backend unavailable on this platform")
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
        profile = self.profile()
        bootstrap = (
            "import resource,runpy,sys; "
            "resource.setrlimit(resource.RLIMIT_CPU,(int(sys.argv[2]),int(sys.argv[2]))); "
            "sys.argv=[sys.argv[1],*sys.argv[3:]]; runpy.run_path(sys.argv[0],run_name='__main__')"
        )
        process = await asyncio.create_subprocess_exec(
            "/usr/bin/sandbox-exec",
            "-p",
            profile,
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
