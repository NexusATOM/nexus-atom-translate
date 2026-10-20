# Readiness and deployment scope

**Ready for supervised technical evaluation after repository access is arranged.**
This is research infrastructure; unattended production translation and full-model
scientific equivalence are not qualified. See the current
[GEOS handoff audit](https://github.com/NexusATOM/nexus-atom-geos/blob/main/docs/HANDOFF_AUDIT.md)
and [manual demo](https://github.com/NexusATOM/nexus-atom-geos/blob/main/examples/README.md).

| Area | Evidence available | Remaining qualification |
|---|---|---|
| APL integration | Actual pinned APL classes delegate bounded requests; offline Fortran/JAX demo rejects false completion and persists evidence | Agree interface/lifecycle ownership with APL; qualify any newer APL revision |
| Translation | Reviewed PPM port plus model-generated from-source GEOS component trials and a 28-trial workflow comparison | Broader kernels, models, inputs, and independent replications |
| Numerical correctness | 2,736-case reviewed-port matrix; separate generated candidate passed 1,368 held-out cases | Science-owner criteria and representative full-model/subdomain/halo coverage |
| Performance | Generated PPM revision passed the registered larger-tile CPU gate, minimum reported ratio 1.526; smaller tiles were slower | Target-host reproduction, full GEOS workloads, GPUs and distributed execution |
| Continual learning | Evidence-backed lesson staging, human approval, and paired-replay qualification machinery | Archived lesson was not activated; measurable subsequent-run gains remain untested |
| Persistence | Receipts, source hashes, sealed artifacts, idempotency and local recovery checks | Site-level interruption, cancellation, backup and restore qualification |
| Installation | Source bootstrap, local tests, wheel builds and green platform hosted CI at the reviewed checkpoint | GEOS CI needs scoped platform read access; collaborator permissions must be arranged |
| Live execution | Operator inspection and macOS candidate sandbox in the research runner | Portable backend, target-site isolation/resource qualification and live transport provisioning |
| Other models | Synthetic ECCO/ModelE/LIS/ISSM plugin-contract examples | Real model integrations and owner-approved acceptance cases |

## Handoff gates

1. Give collaborators read access to both private Nexus repositories and arrange
   authorized APL checkout access. Configure GEOS's `ATOM_PLATFORM_READ_TOKEN`
   with contents:read on the platform repository, then obtain a green GEOS CI run.
2. Publish/review the handoff changes and record the two Nexus commit IDs and
   agreed APL pin. Execute the manual demo from a clean environment.
3. For a live translation, provision the explicitly pinned numerical environment
   and approved inference transport. Use a fresh registration and a named operator
   for candidate inspection. Do not infer permission for paid runs from setup.
4. Broader deployment requires representative science inputs, owner-approved
   tolerances, independent replication and operational/site checks.

The standalone GEOS agent sessions and Controller experiment store are separate
interfaces. Candidate inspection is not an audited hostile-code boundary. The
macOS runner has additional isolation but does not establish portable memory
limits or a production multi-user access-control model. Discover and GPU access
are unnecessary for the offline CPU demo and require separate qualification.
