# ATOM ownership and structure

APL coordinates project goals, task delegation and shared workflow state. Nexus exposes a bounded scientific engineering component. The GEOS plugin supplies domain-specific source understanding, reference cases and acceptance policy. A specialist proposal never establishes correctness by itself.

```mermaid
flowchart TD
  U[Scientific objective and acceptance criteria] --> A[APL Stateful-Orchestration]
  A --> T[Nexus translation request / result boundary]
  T --> C[Bounded Controller execution and evidence store]
  C --> R[Optional agent runtime: proposals]
  C --> E[Local or site execution]
  E --> V[Deterministic numerical and software checks]
  G[GEOS model adapter and reference cases] --> C
  V --> S[(Verified artifacts, receipts and state)]
  S --> A
```

The platform packages share a repository and CI, not one monolithic Python API. Existing distribution/import names remain stable. The translation namespace currently resides in the Controller distribution; a package rename is unnecessary for integration. Its standalone planner remains for compatibility and local tests. APL owns project-level decisions when integrated.

Keep GEOS separate because it has distinct model expertise, upstream source/license provenance, scientific acceptance and users of its standalone agent CLI. Keep shared schedulers and diagnostics in the platform because ECCO, ModelE and future models will need them too. Existing non-GEOS toy plugins in GEOS remain compatibility examples, explicitly synthetic; new substantive cross-model work should use the platform interfaces and only gain a separate repository when it has real ownership and validation needs.

Do not merge APL source into Nexus. APL session state and Nexus component state are distinct, linked by request identity and evidence receipts. Single-host SQLite recovery is supported within its documented restrictions; this is not distributed transaction recovery or a multi-tenant service.

## Publication architecture: repository and execution boundaries

The original diagrams described a target architecture with six Nexus repositories
and seven GEOS agent roles. The repository consolidation changes ownership and
packaging; the research study uses a smaller, explicitly configured translation
workflow. Seven named GEOS roles are not seven independently validated research
agents and are not required to execute every translation.

```mermaid
flowchart TB
  objective[Objective, approved source, acceptance policy and limits]
  subgraph external[External APL repository]
    apl[Stateful-Orchestration: project coordination]
    shared[(APL workflow state)]
    apl <--> shared
  end
  subgraph platform[NexusATOM/nexus-atom-translate]
    seam[Approved request ID / authoritative terminal result]
    service[TranslationService: bounded component execution]
    agents[Agentic backend: generate, optional review, revise]
    calls[(Persistent call reservations and model receipts)]
    evidence[(Sealed artifacts and component state)]
    seam --> service --> agents
    agents <--> calls
    service --> evidence
  end
  subgraph geos[NexusATOM/nexus-atom-geos]
    source[Pinned FV3 Fortran: PPM and fillz]
    candidate[Unchanged generated JAX candidate]
    dev[Isolated development checks]
    held[Held-out checks: no repair feedback]
    source --> dev
    source --> held
    candidate --> dev
    dev -->|pass| held
  end
  objective --> apl --> seam
  source --> agents --> candidate
  dev -->|bounded failure feedback| agents
  held --> evidence --> seam --> apl
  future[Future qualified ECCO / ModelE cases and Julia backends]
  future -. separate reference and acceptance work required .-> service
```

**Measured boundary:** the current registered experiments run the pinned APL
runner with scripted FunctionModel dispatch and live subscription-backed candidate
inference. This demonstrates delegation through APL and authoritative result
handling. It does not demonstrate a live-model APL planner choosing objectives,
models or budgets. The legacy standalone Nexus planner remains available but
is not the project-level coordinator in these experiments.

## Candidate workflow and acceptance authority

```mermaid
flowchart LR
  source[Source-only context and target interface] --> generate[Generate proposal]
  generate --> choice{Configured review roles}
  choice -->|none| inspect[Recorded source inspection]
  choice -->|specialist and/or adversarial| critique[Bounded critique text]
  critique --> revise[Revise proposal]
  revise --> inspect
  inspect --> sandbox[Isolated execution against development cases]
  sandbox -->|fail and budget remains| generate
  sandbox -->|pass| final[One held-out evaluation]
  final --> result[Authoritative accepted or rejected result]
  sandbox -->|budget exhausted or execution failure| result
  generate -->|response contract failure| result
  revise -->|response contract failure| result
```

The inspection gate records the exact candidate hash and reviewer identity/type;
it is an intervention, not proof of numerical validity. The current macOS runner
has tested path/network/process restrictions and time/output bounds, but lacks a
verified hard RAM limit. Supervising-assistant review must not be described as
human scientific approval or as unattended execution. Deterministic checks remain
the acceptance authority after inspection.

Development results can drive bounded repairs. Held-out results cannot. APL
receives compact status and evidence receipts; source, arrays and detailed logs
remain in the component evidence store. Study ledgers consume failed calls and
unknown interrupted calls rather than refunding them. Component terminal replay
is supported; the current study launcher refuses duplicate trial directories and
does not resume a half-finished model-generation call.

| Component in the original diagrams | Current placement and status |
| --- | --- |
| Orchestration Agent, project flow and questions | APL ownership; scripted dispatch in the measured study |
| Code Translation Agent | Platform `nexus_atom_translation` bounded backend; GEOS source and validation adapters |
| Repository/Architecture/CUDA/Performance/Validation/Adversarial GEOS roles | Retained optional GEOS tooling; not all exercised by the registered JAX CPU study |
| Specialist/adversarial study review | Optional critique calls in the same bounded backend; same model alias, recorded separately |
| Native/JAX/Julia/CUDA execution | Original Fortran references and JAX CPU measured here; Julia/CUDA are not qualified by these results |
| Analysis and synthesis | Deterministic reports and evidence exports; broad autonomous scientific synthesis remains outside measured scope |
| State and history | APL workflow state plus Nexus component artifacts and call ledgers, linked by request identity |
| Six separate Nexus repositories | Two active repositories; shared packages retain their import APIs; superseded repositories stay archived |

The study is exploratory and uses two FV3 kernels. PPM's xppm/yppm routines are
related axes of one reconstruction family, not two independent models. Fillz
adds a different algorithm with mass-conservation checks, but does not establish
cross-model generalization. Use the GEOS study registration and exported actual
outcomes for result claims; architecture boxes alone do not prove qualification.
