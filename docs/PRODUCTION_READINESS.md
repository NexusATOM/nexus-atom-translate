# Production readiness

**Current assessment: ready for a supervised offline pilot; not ready for unattended production scientific translation.** A percentage would conceal the remaining qualitative gates.

| Area | Evidence now | Production gate still needed |
|---|---|---|
| Integration | Actual local APL classes delegate bounded requests; false completion claim rejected; persisted result reuse | Agree API/lifecycle ownership with APL and qualify non-scripted orchestration |
| Translation | Reviewed, pinned-source FV3 xppm/yppm JAX port; AXPY fixture | Provider-driven generation/repair evaluated on held-out real kernels; measured failure rate and budget behavior |
| Numerical correctness | 2,736 original-Fortran/JAX comparisons for a documented full-tile interface, float32/64, limiter and edge cases | Owner-approved production precision/tolerances, representative GEOS inputs, subdomains/halos and full transport science diagnostics |
| Other models/backends | Model/backend interfaces and synthetic examples | Real ECCO/ModelE acceptance cases and additional backends; no claim of current production support |
| Persistence | Receipts, source hashes, artifacts, idempotency, controlled local recovery tests | Operational restart/cancellation/backup/restore qualification; site-specific jobs if HPC is used |
| Performance | Synchronized JAX diagnostics on small tiles | Equivalent resident-data Fortran/JAX benchmark on representative workloads; no current speedup claim |
| Deployment | Python packaging and local tests; shared packages consolidated into one CI checkout | GEOS CI read credential, coordinated release and dependency constraints, reproducible installation and operator runbook |
| Agent support | Source context tools, optional specialists, proposal and evidence contracts | Demonstrated specialist quality and usefulness under real model runs; profiles alone are not validated reasoning |

For the current single-operator offline use, start with one approved source case, its frozen oracle and explicit limits. Candidate code remains operator-reviewed code, not a hostile-code sandbox. A shared unattended deployment would additionally need execution isolation and an access-control model appropriate to its users; those are not established by local tests.

## Next release gates in order

1. Repository migration and green platform CI are complete; the tracked backlog is transferred. The owner chose archival retirement. Finish GEOS CI credential setup and pilot release packaging.
2. Have GEOS/APL owners approve the PPM support matrix and request/result behavior; add captured representative inputs and full-tile/subdomain coverage required by the intended use.
3. In a separately authorized budget, evaluate actual translation/repair agents against frozen and held-out checks. Report acceptance, incorrect-candidate rejection, attempts, cost and human intervention.
4. Qualify installation, interrupted execution and evidence recovery in the target deployment; then cut a coordinated pilot release.

Discover and GPUs are not prerequisites for a CPU-only pilot. They become separate qualification gates only when the deployment needs them. No paid-provider or Discover work is implied by this consolidation.
