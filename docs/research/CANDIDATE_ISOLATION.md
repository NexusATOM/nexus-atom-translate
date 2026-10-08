# Candidate isolation: macOS research runner

Status: implemented and exercised with JAX CPU and explicit negative controls; not a complete security audit, portable backend, or live-agent study.

`nexus_atom_hpc.sandbox.MacOSCandidateSandbox` stages a single Python script in a designated input directory. A macOS Seatbelt profile denies file reads/writes, then permits the input directory and explicitly trusted runtime libraries for reads. It denies networking, process forks and Mach-service lookup, and limits executable replacement to the selected interpreter. The parent supplies no inherited environment, stdin or extra descriptors, sets an OS hard CPU-time limit before loading candidate code, bounds stdout/stderr separately, and kills the process group on timeout/cancellation. Python uses `-I -S` to avoid user paths and site startup hooks; the trusted driver explicitly adds the selected dependency search directory.

The OS dynamic loader needs to read the root directory itself. Python imports need to list the selected dependency directory. These literal permissions expose directory entry names, not recursive contents. File metadata is readable. Required third-party package trees are explicitly listed; listing a site-packages directory does not permit reading every installed package. Reference files and existing solutions must stay outside every allowed tree. Symlink targets are checked by the OS boundary, and the policy builder rejects known protected paths that overlap a readable root.

For Python.org framework builds, select the native `Resources/Python.app/Contents/MacOS/Python` binary. The `bin/python3.13` wrapper launches that second executable and is correctly rejected by the single-executable policy. Other Python installations need their own tested runtime layout. Do not work around failures by granting the entire workspace or home directory.

## Reproduce the offline probe

From an installed platform checkout on macOS, select independently trusted Python/JAX runtime paths and run:

```sh
python examples/research/sandbox_probe.py \
  --python /path/to/native/python \
  --python-base /path/to/python/runtime \
  --site-packages /path/to/jax/environment/site-packages \
  --output /tmp/atom-sandbox-validation.json
```

The driver computes `[2, 4]` with JIT-compiled JAX CPU operations and then tries to read a withheld canary directly and through a symlink, connect to a loopback socket, spawn a process, and write a file. All five must raise `PermissionError`; successful JAX output alone is insufficient. The probe is deterministic infrastructure validation, not a translation-quality experiment.

Run unit and real boundary tests with:

```sh
python -m pytest packages/nexus-atom-hpc/tests -q
ATOM_TEST_MACOS_SANDBOX=1 python -m pytest packages/nexus-atom-hpc/tests/test_sandbox.py -q
```

The integration test is explicitly opt-in because nested sandbox setup may be prohibited by the caller's host policy. If sandbox setup fails, stop; do not rerun candidate code outside it. During development in Codex the nested sandbox was unavailable in ordinary tool execution; an approved host invocation was required for the negative-control tests. The recorded run used macOS 26.6.2, Python 3.13 and JAX 0.8.0. All three sandbox tests passed, including timeout and output-overflow checks, and the JAX probe passed all five controls. See [probe evidence](sandbox-probe.json).

## Integration responsibilities and remaining limits

- Bind candidate bytes, staged inputs, driver, policy, runtime dependencies and outputs into immutable experiment evidence. A filesystem owner can alter inputs or libraries; this runner does not defend against a malicious host operator.
- Keep authoritative expected outputs outside the candidate process. Never accept a candidate-produced `passed` flag or numerical score. The parent evaluator must compare bounded raw outputs to independently computed reference values.
- Hard CPU time, wall time and output size are enforced. A hard RAM cap remains unverified: this macOS host rejects `RLIMIT_AS` and `RLIMIT_DATA` limits, including outside the enclosing tool sandbox. Do not claim memory isolation or unattended hostile-code readiness. A backend with validated memory limits is needed for that guarantee.
- The registered PPM/fillz study integrates this runner with source generation
  and repair, and separately applies protected paths to the model runtime.
  Candidate isolation does not prove that Codex cannot read a checked-in solution.
  The PPM combined trial records a transient candidate copy outside those paths;
  that limitation must accompany the reported outcome.
- Add and validate another backend for Linux/Discover before claiming portability. There is no fallback to unrestricted execution.

This boundary reduces accidental access and blocks the tested negative controls. OS vulnerabilities, side channels, untested IPC avenues and overly broad trusted-runtime selection remain outside the evidence. Do not present it as a production multi-tenant execution service.
