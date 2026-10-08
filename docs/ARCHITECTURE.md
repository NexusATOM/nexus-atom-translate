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
