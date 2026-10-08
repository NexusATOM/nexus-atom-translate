**NexusATOM and APL Stateful-Orchestration: implementation comparison and integration plan**

Prepared October 7, 2026. Scope: the checked-in implementations, their documented examples, current upstream revisions, and a small offline integration experiment. Intended division of responsibility: Jennifer/APL owns project orchestration; NexusATOM supplies the code translation/modernization component and its engineering evidence.

**Recommendation**

Use APL Stateful-Orchestration as the project’s top-level coordinator. Register a bounded NexusATOM translation component with it. Preserve NexusATOM’s source isolation, checked proposals, execution, evaluators, and durable engineering evidence behind that interface. Keep one authority for project planning and one authority for each component’s execution state. Do not combine both autonomous planning loops into a single uncontrolled loop, and do not replace deterministic acceptance with an LLM summary.

The immediate integration is feasible with the existing interfaces. An offline probe executed an actual NexusATOM toy optimization workflow through APL’s coordinator, rejected an incorrect candidate, accepted a correct candidate, and reused the saved result on resume. This is interface evidence, not a production adapter, a model-quality evaluation, or a GEOS translation demonstration.

Our code currently provides an **agent-assisted modernization and validation framework**. It is not yet a qualified general-purpose Fortran-to-GPU translator. Adopting APL orchestration would establish the intended ownership boundary; it would not by itself supply the missing translation strategy, GEOS validation datasets, or Discover qualification.

**1. What was inspected and how to interpret this report**

All seven local checkouts matched their remote default-branch HEAD when checked on October 7. They were clean before this analysis. The older `nexus-geos-agent` checkout was excluded because its maintained implementation lives in `NexusATOM/nexus-atom-geos`.

| Repository | Reviewed revision | Role in the comparison |
|---|---|---|
| [APL Stateful-Orchestration](https://github.com/JHUAPL-ATOM/Stateful-Orchestration/tree/69623c4e7acaddea2e0f2db56873bf3bd81d621a) | `69623c4` | Stateful Pydantic AI runner, coordinator, example agents/skills, research tutorial |
| [Nexus Core](https://github.com/NexusATOM/nexus-atom-core/tree/a0c115958555884bc5eaf15bf6f345250c3e9d46) | `a0c1159` | Typed contracts, DAGs, budgets, artifacts, evaluator/plugin interfaces |
| [Nexus Controller](https://github.com/NexusATOM/nexus-atom-controller/tree/f57c7c8c207e0fa514dd034b7c8885dc4103a9b3) | `f57c7c8` | Experiment execution, planning, ledger, recovery, CLI, inspection API |
| [Nexus GEOS](https://github.com/NexusATOM/nexus-atom-geos/tree/3e4410be4c499dde7e2c37aa4f9acda4c3368274) | `3e4410b` | GEOS repository tooling, specialists, proposals, workflows and evaluators |
| [Nexus Agents](https://github.com/NexusATOM/nexus-atom-agents/tree/ada79d81a39693bdbfd14b1187441087612c1b84) | `ada79d8` | NOOA, OpenAI and local proposal runtimes |
| [Nexus HPC](https://github.com/NexusATOM/nexus-atom-hpc/tree/ec72d662cbf64f8852296bf3e3c1421b020fcbb2) | `ec72d66` | Local/Slurm jobs, resource discovery, environment and accounting |
| [Nexus Science](https://github.com/NexusATOM/nexus-atom-science/tree/7e52eec095148aeeb02ee8ea353b2c88298b5008) | `7e52eec` | Numerical comparisons, diagnostics, scientific data and plots |

“Present” below means code exists at these revisions. “Not present” means no implementation was found in the inspected repositories; it does not imply APL has no additional private work or that the underlying Pydantic AI library cannot support it. Tutorial code is distinguished from importable modules. An API being asynchronous does not establish parallel workflow execution. Passing synthetic tests does not establish GEOS scientific correctness.

I read APL’s runtime modules, all included agent/skill/state implementations, packaging and full tutorial; compared the six Nexus packages’ relevant execution, state, runtime, GEOS, HPC and science code and tests; checked remote HEADs and CI; and ran 16 offline behavioral observations in APL’s locked environment. No hosted model was called. The integration probe uses current Nexus source imports and scripted Pydantic AI routing, with actual local execution and actual Nexus evaluators.

The previously recorded Nexus workspace suite had 162 passing tests. It was not rerun in full for this analysis. Current GitHub CI is successful at each reviewed Nexus HEAD: [Core](https://github.com/NexusATOM/nexus-atom-core/actions/runs/35623105389), [Controller](https://github.com/NexusATOM/nexus-atom-controller/actions/runs/35623072260), [GEOS](https://github.com/NexusATOM/nexus-atom-geos/actions/runs/35623042517), [Agents](https://github.com/NexusATOM/nexus-atom-agents/actions/runs/35623176411), [HPC](https://github.com/NexusATOM/nexus-atom-hpc/actions/runs/35623135380), and [Science](https://github.com/NexusATOM/nexus-atom-science/actions/runs/35623208649). APL’s inspected checkout contains no automated test suite or CI workflow, and GitHub returned no workflow runs. The offline observations here supplement that evidence; they are not an exhaustive test suite.

**2. The systems operate at different levels**

APL has two related layers. `StatefulOrchestrator` runs caller-provided Pydantic AI agents with shared Pydantic state, conversation history, events and transcripts. `agents.orchestrator.Orchestrator` builds a model-driven coordinator with one delegation tool per registered agent. It delegates to ordinary objects exposing `async run(task: str)`. Thus a delegated component does not itself have to be a Pydantic AI agent: its included MathAgent calls deterministic Python directly. This is the simplest integration seam for Nexus. [APL runner][A1]; [APL coordinator][A2]; [MathAgent][A5].

Nexus has several execution surfaces, and they should not be conflated:

| Surface | What it actually does | Integration consequence |
|---|---|---|
| `geos_agents.WorkflowRunner` / `GEOSAgent.solve` | Inspects selected repositories, invokes typed NOOA specialists, checks citation identifiers and optionally proposes changes. Does not itself build, apply patches, or certify science. | Useful for a proposal-only or investigation capability. |
| `geos_agents.EngineeringRunner.work` | Isolates a repository federation; runs baseline checks/measurements, applies proposals, validates and optionally repairs. | A standalone bounded engineering workflow is already available, with a different policy model from the ATOM plugin. |
| `geos_agents.GEOSSession` / `SessionStore` | Durable task blackboard, dependencies, decisions, findings and explicitly promoted memory. | Existing standalone persistence; do not make this a second authoritative store for the same ATOM execution. |
| `nexus_atom_geos.GEOSPlugin` | Exposes individual engineering capabilities and evaluators, default task plans, specialist review tasks, regression/debug workflows and candidate continuation. | Best current route to the richer ATOM HPC/science/evidence pipeline. |
| `nexus_atom_controller.Controller` | Repeatedly plans, executes, evaluates, records candidates and stops under goal/budget policy. | Overlaps APL if used as another open-ended project planner. Can be retained internally as a bounded engineering executor. |

These distinctions matter: the ATOM plugin does not automatically run the complete legacy NOOA specialist sequence. It constructs a proposal runtime and can insert configured optional specialist review tasks. The two paths reuse GEOS tooling but are not identical. [GEOS reasoning][N7]; [engineering][N8]; [sessions][N9]; [plugin][N6]; [specialist adapter][N10].

**3. Features APL has that Nexus does not have in the same form**

| Feature | APL implementation | Nexus comparison | How to use it |
|---|---|---|---|
| General conversational agent coordinator | Model selects registered agents from capability descriptions and delegates bounded text tasks. | Nexus has an optional model-backed plan generator, but its default execution is a validated task graph, not ongoing conversational handoffs. | Let APL choose which project component to invoke. |
| Required shared-state read after handoff | A control flag, sequential tool registration and output validator require `read_shared_state` after a delegated result/error before another delegation or final answer. | Nexus passes structured results/history into tasks/planners; no corresponding conversational read barrier. | Preserve APL’s barrier; put a concise component receipt/result in state. |
| Per-agent conversational continuity | Runner keeps `_messages_by_agent`; example wrappers also keep their own message histories. | Generic Nexus proposal runtimes use explicit evidence per call; standalone GEOS intentionally does not persist or share private NOOA conversations. | Use APL continuity for project dialogue; use explicit evidence for reproducible translation requests. |
| Generic mutable workflow state | Accepts a plain `BaseModel` or `OrchestrationState` subclass with arbitrary domain fields. | Nexus uses prescribed Goal/Plan/Experiment/TaskResult contracts and separate GEOS session state. | Define a small APL state extension containing typed translation references/results. |
| Native Pydantic AI tool integration | Agent tools receive `RunContext.deps`, and skills operate on that shared state. | Nexus’s `AgentRuntime` interface supplies proposals; capability descriptions are not an executable Pydantic AI toolset. | Wrap our component as an APL agent/tool without rewriting the translator in Pydantic AI. |
| Live model/tool event capture | Captures function calls/results, output parts, provider-emitted thinking parts, agent labels and optional nested skill relationships as JSON files. | Nexus has task/experiment events and GEOS trace spans; no equivalent generic live Pydantic AI event hook. | Project-level observability can use APL events plus bridged component event references. |
| Streamed terminal interaction | `run_stream` streams text and falls back before tracked tools start when streaming fails. | Nexus offers CLI progress and reports, not a general conversational streaming runner. | Keep APL as the interactive front end. |
| Human follow-up example | CLI asks for missing numeric input and supports interactive turns; `awaiting_user` is available. | Nexus requires explicit config/targets and has no comparable general interactive clarification workflow. | APL can collect missing translation inputs before submitting an approved request. |
| Model-based chart/summary agents | Plotting agent selects chart form; SummaryAgent summarizes current-request state/history. | Nexus produces deterministic engineering reports and scientific comparison plots rather than generic conversational summarization. | APL can present returned evidence, preserving evaluator verdicts and caveats. |
| Included hosted web-search agent | `WebSearchAgent` uses Pydantic AI’s hosted search and optional domain/context configuration. It is not registered by the main numeric demo. | No first-party equivalent in the inspected Nexus packages. | Use for project research, not as a substitute for source/runtime evidence. |
| Explicit model/gateway factory | Example factory configures an OpenAI Responses model and Portkey routing via environment variables. Generic runner accepts caller-injected models. | Nexus has its own OpenAI/NOOA/local abstractions; no matching APL factory or Pydantic AI adapter. | Keep provider configuration at each runtime boundary; no mandatory NOOA migration. |
| Research question/evidence/revision example | Detailed tutorial with phase-checked skills, sources, hypothesis revision and confidence-based completion. | Nexus focuses on engineering hypotheses and numerical acceptance, not a general literature-research workflow. | APL should own this broader scientific investigation pattern. |
| Simple custom skill contract | `Skill.run(state, typed_inputs) -> str`; independent of the LLM, usable directly. | Nexus Capability/Evaluator are more structured and asynchronous, requiring execution context/results. | Adapt coarse component operations; avoid making long HPC work a synchronous skill. |
| Conversation reset and history controls | Clear one/all runner conversations without resetting workflow state; configurable state-event retention. | No matching generic conversational interface. | Useful for the user-facing session, with explicit distinction between chat and durable experiment state. |

Sources: [runner][A1], [coordinator][A2], [state][A3], [events][A4], [example agents][A5], [CLI][A6], [tutorial][A7], [skills][A8], [model factory][A9], [Nexus runtimes][N4], [Nexus planner][N5].

The tutorial’s research-specific modules are instructions/code blocks for the user to create; `states/research_state.py`, `skills/research_skills.py`, `agents/research_agents.py` and `tutorial/run_research.py` are not shipped as modules in this checkout. Its “strong” confidence is model-proposed, not a numerical acceptance test. The tutorial explicitly recommends Python-enforced stopping policies for guarantees. It is evidence of an extensibility pattern, not a completed tipping-point analysis system.

**4. Features Nexus has that APL does not implement in this checkout**

| Feature | Nexus implementation | APL comparison | Keep or adapt |
|---|---|---|---|
| Typed engineering goals | Immutable Goal with explicit constraints and metric targets; conflicting persisted goal specs rejected. | Free-form goal text in shared state. | Preserve typed component requests beneath APL intent. |
| Validated dependency graph | TaskGraph rejects cycles, duplicate IDs and unknown dependencies. | Sequential conversational delegation; no explicit persisted task DAG contract. | Keep for bounded engineering stages or transfer into an APL-owned durable execution layer later. |
| Explicit capability allowlist | Registry resolves exact implementations; Controller can reject forbidden capabilities. | Registration selects available agents/tools, but there is no equivalent versioned engineering execution policy. | Backend must enforce allowed repositories, commands and edits. |
| Deterministic evaluator authority | Registered evaluators decide success; task/model verdicts cannot substitute for them. | Output validator checks state-read sequencing, not scientific/software success. | Essential part of component contract. |
| Multiple resource budgets | Experiments, tasks, wall time, tokens, cost and GPU-seconds tracked/enforced with adapter limitations. | No project-specific run budget/accounting layer exposed by runner. Underlying model/SDK limits remain possible. | Keep component limits; add APL aggregate limits. |
| Task deadlines/retries | Per-task timeout/retry fields, dependency gating and remaining-budget checks. | Delegation catches exceptions; no generic scheduled retry/backoff/deadline policy in wrapper. | Preserve bounded retries; define ownership to avoid duplicate retry loops. |
| Durable engineering checkpoints | SQLite WAL, goal state, events and experiment ledger. | In-memory state/message history, JSON events and human transcript. No built-in checkpoint loader/resume API. | Retain current durable store until an equivalent exists. |
| Journaled experiment sealing | Pending-seal journal reconciles file/ledger publication; recovery tests exercise failure boundaries. | Atomic event/transcript writes, but no corresponding multi-resource transaction/reconciliation. | Preserve sealing and expose immutable references. |
| Integrity-checked evidence | Metadata/content hashes and artifact verification on history/resume. | Paths and state snapshots; no artifact checksum manifest/read verification. | Return hashes and verify content on import. |
| Explicit interrupted-work handling | Avoids silently replaying active work; can seal an interrupted attempt and start a new one. | No built-in reattachment to interrupted component/HPC work. | Expose interrupted/unknown states and a deliberate recovery operation. |
| Candidate lineage/selection | Baseline/latest/best-valid pointers; opt-in reconstruction of accepted cumulative proposals. | No engineering candidate model or source lineage. | Keep within translation component. |
| Immutable acceptance history | Saved goals and sealed experiment records; GEOS rejects config drift against available sealed policy history. | Mutable shared state; no equivalent policy pinning/revalidation. | Pin complete request/input identity at the adapter. |
| GEOS federation understanding | Curated repositories/aliases/relationships, mepo workspace binding and repository ownership boundaries. | Domain-neutral agents/state. | Retain as GEOS-specific expertise. |
| Bounded source context | Lexical retrieval, source excerpts, Git fingerprints, current evidence IDs and truncation notices. | No included codebase inspection/indexing. | Translation component should own code retrieval. |
| GEOS specialist reasoning | Repository, architecture, CUDA, validation, performance and coordinator roles; optional scoped profiles. | General agent registration but no GEOS-specific roles. | Keep specialists behind the component initially. |
| Repository/objective scoped reviews | Profile filtering, per-role local/NOOA routing, checked citation IDs and source-change guards. | Capability descriptions route tasks; no built-in GEOS evidence scoping policy. | Preserve scopes; expose only summaries to project state. |
| Structured edit proposals | Whole-file replacements with repository/path/before-hash, rationale and validation requirements. | No code-edit proposal contract. | Reuse PatchProposal; add target-language/backend metadata in new request contract. |
| Guarded patch application | Reject stale/duplicate/out-of-scope/nested-repo targets, bounded UTF-8 replacements, diff/backups, rollback on write failure. | No patch engine. | Retain as deterministic code tooling. |
| Source isolation | Detached worktrees preserving nested repository layout and original checkout contents. | Output path confinement, not source worktree isolation. | Retain; worktrees are not a process security sandbox. |
| Configured build/test/sanitizer stages | Explicit command policies and software evaluators. | Skills could call these, but none are included. | Wrap the existing execution service. |
| Baseline/candidate runs | Fresh generated outputs, baseline/candidate artifacts and repeated measurement. | Numeric example analyzes supplied lists, not compiled model variants. | Keep with translation validation. |
| Performance evidence | Warmups/repeated trials, matched benchmark identities, timing artifacts, speedup metric and candidate profiles. | Descriptive input-data statistics, not code benchmarking. | Keep measurement and comparability checks. |
| Numerical comparison | Aligned fields, units, shape/coordinates/metadata, tolerance or float-level bitwise comparison. | No baseline/candidate numerical acceptance framework. | Preserve; qualify actual GEOS restart/output formats separately. |
| Scientific diagnostics | Configured RMSE/bias/weighted conservation; time-series/distribution comparison and bootstrap utility. | Generic descriptive statistics and research tutorial. | Keep diagnostics; approved GEOS policy remains domain-owner work. |
| Scientific data/plot artifacts | JSON/NetCDF utilities and aligned reference/candidate/difference plots, sealed as evidence. | General Matplotlib line/scatter/bar SVG skills. | Complementary plotting roles. |
| Verified debug/repair lifecycle | Required failure signature/exit status, protected harness, hashed reference dataset, repair recheck. | Exception records only; no source-repair workflow. | Keep as component capability. |
| Regression workflow | Prepared patch or repeat-run comparison with required gates. | No regression workflow. | Expose separately from speculative code generation. |
| Local process execution | Controlled argv, time/output bounds and process-group cleanup. | No general subprocess/job execution layer. | Retain. |
| Slurm lifecycle | Submit/status/cancel/wait, saved receipts, restore, accounting interpretation. | No scheduler integration. | Retain; site validation still outstanding. |
| HPC environment/resources | Nodes/CPUs/GPUs, account/partition, modules, containers and descriptive inventory. | No HPC contracts. | Keep as execution policy chosen from approved site profiles. |
| Explicit multi-runtime proposal routing | NOOA/OpenAI/local runtime interfaces and AgentRouter. | Injected Pydantic AI models and arbitrary wrapped agents, not Nexus’s proposal protocol. | Adapt at boundary; avoid provider lock-in. |
| Offline engineering demonstrations | Prepared/scripted candidates plus real build/run/evaluation and saved resume. | Numeric skills run without a model, but full included coordinator examples require model routing. | Use for initial integration acceptance. |
| Read-only inspection service | Loopback goal/experiment/health endpoints and CLI ledger/events. | Event files; no included inspection HTTP service or viewer. | Reuse locally; it is not a remote submission API. |
| Standalone durable findings/decisions | GEOS sessions store dependencies, decisions, historical findings and explicit memory promotion. | Shared live state/history; no comparable cross-session memory store. | Reuse only where needed, without duplicating ATOM job authority. |
| Packaged/plugin ecosystem and CI | Six wheels/sdists, plugin entry points, documented schemas and Python 3.12/3.13 CI. | Flat source layout, uv project with `package=false`, Python 3.11–3.13, no inspected tests/CI. | Define a supported installation boundary before deployment. |

Sources: [Core][N1], [Controller][N2], [Store][N3], [runtimes][N4], [GEOS plugin][N6], [reasoning][N7], [engineering][N8], [sessions][N9], [specialists][N10], [patches][N11], [workspace][N12], [HPC][N13], [Slurm][N14], [Science][N15], [I/O][N16], [inspection service][N17].

This table identifies reusable capabilities; it does not mean Nexus should remain the project orchestrator. Most of these are exactly the capabilities a code translation component needs in order to return defensible results to someone else’s orchestrator.

**5. Important overlaps and things neither system currently guarantees**

| Area | Actual overlap or limitation | Integration decision |
|---|---|---|
| Pydantic | Both use Pydantic models. APL additionally uses Pydantic AI as its agent runtime. Nexus uses Pydantic contracts and optional NOOA/runtime adapters. | Shared validation technology helps, but their schemas and lifecycle semantics are different. |
| Planning | APL chooses conversational handoffs; Nexus RuntimePlanner can propose a task graph, and GEOS supplies fixed workflow plans. | APL owns project planning. Keep inner engineering plans bounded and explicit. |
| State | Both record state, but APL live conversation state, Nexus experiment state and GEOS session state have different meanings. | Do not synchronize all three databases/objects as peers. |
| Agent extensibility | Both allow additional specialists. | Expose one GEOS translation component first; expose selected subroles only if APL needs that control. |
| Events | Both have event records. | Bridge identifiers and summaries instead of rewriting every event into a common mutable state. |
| Validation | APL skills can enforce domain rules; Nexus already implements engineering gates. | Reuse Nexus gates; APL consumes structured verdicts. |
| Concurrency | APL serializes delegation with a lock and sequential tools. Nexus selects the first ready DAG task. | Neither inspected engine is a distributed parallel workflow scheduler. Introduce bounded worker concurrency deliberately. |
| Parallel safety | APL shares mutable state and a coordinator flag; Nexus takes a single writer lock per state directory. | Do not concurrently call one runner/state or share one component store between uncontrolled workers. |
| Long-lived jobs | Nexus has stronger local persistence and Slurm receipts; APL has no durable external-job manager. | Neither supplies the complete end-to-end APL→worker→Slurm recovery protocol yet. |
| Exactly-once behavior | Neither guarantees exactly-once model billing or remote job submission under every crash/network failure. | Add idempotency, reconciliation and honest unknown-outcome states. |
| Natural language to executable science | APL can converse and route; Nexus requires explicit site config/criteria. | Neither can safely infer accepted GEOS datasets, policies or allocations from “get me 3×.” |
| Real code translation quality | Nexus has proposal mechanisms and checks; APL has no translator. | No measured representative GEOS translation success rate, coverage or production GPU benefit established. |
| Full scientific validity | Neither checked-out system establishes domain-approved GEOS climate/science validity. | Domain owners must define data, metrics, tolerances and acceptance scope. |
| Multi-model physical coupling | Nexus secondary models are toy plugin examples; APL research scope names tipping elements. | Neither repository demonstrates a production coupled Earth-system digital twin by itself. |
| Security boundary | Configured tools execute trusted code. Worktrees and path checks are not an OS/container security boundary; containers are configured execution aids. | Keep permissions/site restrictions outside model prose. Do not advertise a sandbox guarantee. |
| Authentication / remote service | Nexus service is read-only and loopback-only; APL has local runner/event files. | A remote submission/worker service, authentication and artifact transfer are new integration work if needed. |
| Human approval | APL has interactive input and an awaiting-user flag; Nexus has explicit config/execution options. | Neither is a complete durable approval/signoff workflow for deployment or upstream merges. |
| UI and visualization | APL events are suitable for a viewer, but no graph-viewer application is included. Nexus has reports and inspection endpoints. | Avoid claiming a shipped shared dashboard. |
| Context compression | APL truncates recorded state history; Nexus bounds selected evidence/history. | Neither inspected code implements Headroom integration. GEOS issue #6 is currently only a link, not implementation evidence. |

**6. Findings that materially affect the integration**

**6.1 APL “stateful” does not currently mean restartable execution.**

The runner keeps `_messages_by_agent` in memory. `save_results()` creates a human-readable `run.log`; JSON events are emitted as the run progresses. There is no loader that reconstructs a runner, child message histories, pending operations and side-effect receipts after process restart. Serializing an `OrchestrationState` manually is possible, but it does not serialize these runner/child histories or private runtime hooks. The probe recreated a state from JSON and constructed a new runner: state fields survived, runner conversation history did not. [Runner][A1]; [state][A3].

Nexus’s Controller store does have durable experiment recovery, but it does not resume arbitrary machine instructions or automatically reconnect every active GEOS task. An interrupted attempt can be recorded and replaced; outstanding scheduler jobs still need reconciliation. APL session restart and Nexus job restart must be designed separately, with stable IDs connecting them. [Store][N3]; [engine recovery][N2].

**6.2 The read barrier is valuable, but it is not an execution/success guarantee.**

APL’s flag becomes true after a delegated task finishes or raises. Reading state clears it. The output validator checks that flag; it does not require that any delegation occurred, that a requested operation ran, or that evaluators passed. A scripted model returned a final answer with zero delegated calls and the runner accepted it. This verifies a control-flow property, not the frequency of such behavior in a real model. [Coordinator][A2].

Add an application-level completion check: a translation request is complete only when the corresponding component receipt has a terminal execution status and the required validation fields. The final answer may describe rejection/failure, but it must not convert it into success.

**6.3 APL errors can leave partial state changes.**

Delegation catches exceptions, records an error, and returns an acknowledgment instead of raising through the coordinator. It does not roll back state mutations made before the error. The probe verified a child’s state mutation remained after it failed. The runner’s `current_step="done"` describes completion of the conversational invocation, not success of every delegated operation. A later delegation also clears the shared `error` field before starting. Use per-request typed results with durable error/status records, not a single mutable `error` field as the authoritative job status. [Coordinator][A2]; [runner][A1].

**6.4 History retention is not context budgeting or a durable ledger.**

APL keeps the latest five recorded state events by default. That cap does not bound per-agent model message histories. The coordinator serializes current state plus retained events, so a large dataset or growing result field can still create large prompts. Prior results can fall out of the five-event history. The example’s new-input path resets numeric arrays but does not clear every prior result field. For integration, store results by request ID and keep large source, logs and arrays in referenced artifacts. Do not rely on the current-request history filter alone to isolate all prior mutable fields. [State][A3]; [coordinator][A2]; [CLI][A6].

**6.5 Event correlation needs an explicit bridge.**

APL events include thread/run/message IDs, agent names and a sequence counter local to the capability instance. Nexus uses goal/experiment/task/job IDs and separate event sequences. APL’s nested skill parent linkage depends on a supplied `parent_tool` matching an active call; ordinary nested skill calls do not automatically get a parent ID. The probe observed null parent IDs without that input. Preserve both namespaces and use a correlation/request ID, rather than assuming the two event streams already form one execution graph. Provider-emitted thinking/output records are diagnostic text, not acceptance evidence. [Events][A4].

**6.6 The existing Nexus HTTP service cannot submit translation work.**

It only implements loopback GET inspection. APL cannot call an existing `POST /translate`, cancel a job through this server, or safely use it as a shared remote worker API. Start in-process for a bounded demonstration; design a worker interface if APL and Discover run in different environments. [Service][N17].

**6.7 Our translation layer is incomplete even though much of its engineering support is present.**

`gpu_port_plan` and `optimize_plan` are aliases of `modernization_plan`. The pipeline can accept model-generated whole-file proposals and evaluate them, but no dedicated Fortran parsing/IR transformation engine, demonstrated CUDA/OpenACC/OpenMP-target lowering strategy, or GEOS GPU translation corpus was found. The CUDA specialist is an advisory reasoning role. Citation-ID checks establish that an ID was supplied, not that the conclusion semantically follows from it. [Workflow plans][N18]; [specialist roles][N19]; [reasoning][N7].

Before treating this as the project’s code translation deliverable, define the supported source/target boundary, representative kernels, unsupported constructs, build integration and science-preservation tests. An AST/IR engine may or may not be needed for the chosen scope; it is not a prerequisite to every LLM-assisted edit, but the current implementation must not be described as an already validated compiler/transpiler.

**6.8 Budgets and job recovery remain incomplete across the combined system.**

Nexus checks recorded usage, but LocalRuntime deliberately ignores subprocess-reported money/token claims; OpenAIRuntime records response tokens without computing cost; NOOARuntime accepts usage on its returned typed result rather than providing a complete independent billing ledger. Failures/cancellation can lose usage before a result reaches the controller. APL’s wrapper does not aggregate usage from coordinator plus child agents. Count APL reasoning and Nexus reasoning/execution against an explicit project policy; distinguish measured usage from estimates/unavailable values. [Runtimes][N4]; [engine][N2].

Slurm has saved receipts and restoration, but there is still a crash window between scheduler submission and writing a receipt. GPU-seconds are allocation-time estimates from elapsed seconds × allocated GPUs × nodes, not sampled utilization. LocalScheduler process ownership is in memory. These are reasons for a reconciliation protocol and a Discover test, not grounds for saying the existing schedulers are unusable. [Slurm][N14]; [scheduler][N13].

**6.9 Installation and public API boundaries need work.**

APL is a flat source checkout with imports such as `agents`, `skills`, and `orchestration`; uv marks it as a non-package project. Nexus is a set of namespaced distributions. The probe used explicit source paths, which proves a local call boundary but not a supported combined installation. Package/namespace APL or isolate it behind a process/service boundary. The current common declared Python range is 3.12–3.13. APL’s lock resolves Pydantic AI 2.42.0 and Pydantic 2.13.5; use a tested lock rather than assuming arbitrary newer agent-library versions remain compatible. NOOA/Pydantic AI coexistence with live providers was not exercised in the probe. [APL packaging][A10]; [Nexus GEOS packaging][N20].

**7. Recommended architecture and ownership**

```mermaid
flowchart TD
    U[User and project science objectives] --> A[APL Stateful-Orchestration]
    A --> R[Research and other project agents]
    A --> W[GEOS translation adapter]
    W --> Q[Validated bounded translation request]
    Q --> N[Nexus engineering executor]
    N --> P[Source context and proposal specialists]
    N --> H[Local or Discover worker]
    H --> E[Build numerical science and performance gates]
    P --> N
    E --> S[Durable experiment store and artifacts]
    S --> T[Typed component result]
    T --> W
    W --> A
```

This is a proposed production boundary. The audit probe validates only the in-process APL→Nexus call path with a toy workload; there is no shipped `GEOSTranslationAdapter` yet.

| Decision or data | Authoritative owner | Other side’s access |
|---|---|---|
| User conversation, project objective, which component to call next | APL | Nexus receives the specific bounded request. |
| Project-level planning and scientific investigation loop | APL | Nexus may return recommendations/unknowns; it does not invent a new project agenda. |
| Translation target, allowed repositories/files, transformation scope | Explicit request/policy agreed with component owner | APL proposes/selects approved options; Nexus validates them. |
| Translation method and repository expertise | Nexus translation component | APL can request a supported operation or inspect capabilities. |
| Candidate source, patch application, builds and measurements | Nexus execution worker | APL receives receipts/progress and can request cancellation through the defined API. |
| Numerical/scientific acceptance thresholds and reference data | Named domain/site owners, expressed in pinned policy | APL and Nexus cannot silently weaken them. Nexus runs the checks. |
| Whether a candidate passes the configured checks | Deterministic evaluators and their verified evidence | APL reports the verdict; prose cannot overwrite it. |
| Overall project success | APL workflow’s explicit completion policy | A component’s “validated” result is one input, not universal science certification. |
| Model/tool usage | Each runtime reports its own measured/estimated usage | APL aggregates project budget; Nexus enforces its delegated budget. |
| Component restart/job identity | Durable worker/component store | APL stores IDs and queries; does not recreate jobs from a remembered sentence. |
| Publication/upstream merge | Separate authorized release/review action | A validated candidate is not automatically merged or deployed. |

Keep the retained Controller behind the component API as an implementation detail initially. Disable its use as an independent project-level RuntimePlanner. Use a fixed, validated workflow and a finite request budget. This is legitimate internal execution logic for a translator, like a compiler/build/test pipeline. If the project requires APL to own every stage transition, move the same stage contracts and evaluators into APL-owned tools after APL has durable execution/recovery support. Do not discard those safeguards merely to remove the word “controller.”

**8. Integration options and tradeoffs**

| Option | What APL calls | Advantages | Limitations | Recommendation |
|---|---|---|---|---|
| A. Bounded workflow component | One async wrapper around a finite Nexus engineering request | Smallest change; keeps existing tests, evaluator authority and state/evidence; compatible with APL’s existing `run(task)` seam | Internal engineering sequencing remains; long calls hold APL’s delegation lock unless work is submitted separately | Start here. Make scope and limits visible. |
| B. Fine-grained GEOS tools | Inspect/propose/build/test/run/profile/validate tools individually | APL directly chooses stage transitions; finer project observability/control | Must enforce prerequisite DAG, source identity, evaluator completeness, budgets, restart and policy invariants outside model discretion | Later, if APL needs this granularity. |
| C. Proposal-only component | Typed investigation/translation request → PatchProposal and rationale | Cleanest narrow responsibility; easiest reuse of WorkflowRunner/NOOA agents | APL or another worker must implement source isolation/execution/acceptance; current APL repo does not provide these | Valid if the agreed deliverable is explicitly proposal generation. Keep our validation toolkit available. |
| D. Merge both frameworks into one repository/loop | Combined state, planners and agents | Could eventually simplify deployment | High refactoring cost, duplicate authority, subtle recovery and budget conflicts; no immediate translation benefit | Do not start with a repository or database merger. |

Avoid giving both APL and Nexus unrestricted authority to retry indefinitely. For example, one APL request could allow one candidate and at most one repair, with a hard execution budget. Nexus returns the evidence and a terminal outcome. APL then decides whether a new bounded request is justified. The current Controller is a goal loop, not a dedicated `execute_one` API; narrowing it should be explicit and tested. A one-experiment budget is usable initially, but `budget_exhausted` must be mapped honestly to a stopped attempt rather than mislabeled as execution failure or successful translation.

Initially keep the NOOA specialists inside the translation component. APL’s delegated objects need only expose `async run(task)`, so there is no requirement to rewrite them as Pydantic AI agents. Later, selected specialist roles can be exposed individually if their requests, evidence scopes and results are stable. Exposing all internal specialists immediately would create extra model calls and transfer our local workflow sequencing into APL before the contract is settled.

**9. The interface to agree with Jennifer**

The following contracts are proposed, not existing public APIs. Reuse Core/GEOS types where they fit; introduce a small versioned boundary rather than exporting all internal Python objects.

| Request field/group | Required meaning |
|---|---|
| `schema_version`, `request_id`, `idempotency_key` | Stable request identity, including retries of the same submission. Reusing a key with different content must fail. |
| `apl_run_id`, `apl_task_id` or equivalent | Correlation to APL’s conversation/workflow; keep separate from Nexus goal/experiment/job IDs. |
| `operation` | Explicit supported operation: investigate, propose translation, execute bounded modernization, regression, or debug repair. |
| `objective` and optional tags | Human intent plus explicit specialist selectors. Text alone cannot authorize paths/commands. |
| Source manifest | Canonical repo IDs, commits, selected files and digests; a workspace/site profile ID, not arbitrary model-selected host paths. |
| Translation specification | Source language, target language/backend, supported transformation class and explicitly unsupported constructs. Not currently a first-class Nexus contract. |
| Execution policy | Allowed commands/capabilities, resource profile, limits, protected files, repair allowance and candidate continuation policy. |
| Validation policy | Immutable reference data identifiers/hashes, numerical tolerance/bitwise policy, required tests/sanitizers/science checks and performance target. |
| Budget | Component-level task/attempt/time/model/GPU limits; clarify treatment of queue time and unavailable billing usage. |
| Input artifacts | References with content hashes, media/schema types and authorized access; keep data/source blobs out of APL shared chat state. |
| Required permissions | Named approved execution/publication policies enforced by the backend; not a model-generated approval boolean. |

Pin the content of workspace profiles and reference inputs as well as their path strings. GEOS currently records configuration and source evidence, but a path-valued field by itself does not guarantee the referenced file’s contents remain unchanged. Scope claims must match what was actually hashed/verified.

| Result field/group | Required meaning |
|---|---|
| Identity and receipt | Request ID, component job ID, attempt/experiment IDs, source manifest and implementation/runtime versions. |
| `execution_status` | Distinguish queued/running/completed/failed/cancelled/interrupted/unknown; failed execution is different from a scientifically rejected candidate. |
| `candidate_status` | Not proposed/proposed/rejected/validated under named policy. Do not overload a string such as “done.” |
| `target_met` | Explicit deterministic result; a numerically valid candidate can still miss the performance target. |
| Proposal/diff references | Checked PatchProposal, diff and cumulative lineage where applicable, with hashes. |
| Evaluations | Named checks, pass/fail, reasons, measured values, thresholds, units, evidence refs and skipped/not-run checks. |
| Performance | Comparable baseline/candidate identities, raw samples, timing scope and measured ratio; uncertainty where actually estimated. |
| Usage | Values with measured/estimated/unavailable attribution, covering execution and model calls without double counting. |
| Errors and recovery | Structured error type, failed stage, external job IDs, whether retry is safe and what reconciliation is required. |
| Scientific scope/limitations | Exact case/resolution/data/MPI layout tested; explicit lack of broader certification. |
| Artifact manifest | Stable accessible URIs or controlled relative paths, hashes, sizes and retention policy. Absolute Discover paths alone are not portable access. |

For the first adapter, an APL wrapper can read a typed request from a dedicated state field and call the existing Python workflow. Its `run(task: str)` text is a delegation cue, not the authoritative specification. It writes the typed result into `state.translation_results[request_id]`, calls `state.record(...)` with a bounded summary, and returns a short acknowledgment. APL then reads shared state using its existing mechanism.

For long jobs, add a durable submission interface: `submit(request) -> receipt`, `status(id)`, `result(id)`, `cancel(id)`, and explicit `recover(id, policy)`. These do not exist as one unified public API today. Submission should return promptly; polling should be paced or event-driven, not repeated model-generated status calls. APL’s current delegation lock otherwise remains held for the entire awaited HPC operation. Keep Discover credentials, provider keys, modules and filesystem configuration out of prompts and shared serialized state.

Cancellation needs a precise definition: a cancellation request is not proof a remote process stopped. Report `cancel_requested`/unknown status until scheduler reconciliation confirms it. Retried submissions should find the existing receipt; an ambiguous submission should trigger lookup/reconciliation rather than blind resubmission. Do not promise exactly-once behavior until crash-window tests support it.

**10. What to retain, narrow, transfer, and defer**

| Repository/surface | Proposed next role |
|---|---|
| `nexus-atom-geos` | Main code translation/modernization component: context, specialists, proposals, source management, engineering stages, domain adapters and component-facing documentation. Retain canonical home. |
| `nexus-atom-agents` | Provider/proposal-runtime library. Keep NOOA/local support; add a Pydantic AI runtime only if a concrete need arises. APL registration does not require one. |
| `nexus-atom-hpc` | Execution library or Discover worker backend. Qualify status/recovery/accounting and expose durable receipts. |
| `nexus-atom-science` | Deterministic comparison/diagnostics library. Separate generic mechanisms from domain-approved GEOS acceptance policy. |
| `nexus-atom-core` | Shared engineering contracts. Publish a small adapter contract instead of requiring APL to adopt all Nexus orchestration types. |
| `nexus-atom-controller` | Retain as standalone engineering CLI/test harness and initially as a bounded internal executor. Transfer project-level routing/conversation/planning ownership to APL. |
| APL Stateful-Orchestration | Authoritative project coordination, dialogue, inter-component agent registration, research loop and project-facing progress/results. |
| New adapter location | Start as a small documented adapter/example in the GEOS repo or APL integration module, with agreed ownership. A seventh production repository is not yet necessary. |

Do not maintain both GEOS SessionStore and Controller Store as authoritative for the same new request. For the recommended ATOM-backed path, Controller Store owns engineering attempts; APL stores references and concise outcomes. Standalone GEOS sessions can remain supported for independent CLI users. Migrating their historical data is a separate decision, not a prerequisite for an adapter.

Keep prior standalone APIs working while establishing the new boundary. Change project documentation to state the division of responsibility and distinguish old standalone orchestration from the integrated deployment. Renaming packages immediately would introduce migration work without improving translation. The main documentation can point users to APL for the overall workflow and GEOS for the translation component.

**11. Phased next steps with concrete completion criteria**

| Phase | Work | Primary owner to agree | Exit criteria |
|---|---|---|---|
| 0. Responsibility and interface agreement | Choose bounded workflow vs proposal-only scope; choose supported translation target; freeze request/result schemas and success semantics. | You + Jennifer + science/site representatives | One worked request/result example; written ownership table; supported operations and non-goals. |
| 1. Offline integration harness | Replace audit-only path injection/scripted wrapper with a supported adapter; one APL delegate invokes a bounded existing Nexus workflow. | Component adapter: you; APL registration/completion checks: Jennifer | Correct candidate accepted, incorrect fast candidate rejected; no-delegation answer cannot report success; structured result visible through `read_shared_state`; no paid calls needed for CI. |
| 2. Durable handoff | Idempotency, receipt persistence, source/policy hashes, worker lifecycle, status/cancel/recover, event IDs and artifact access. | Shared interface; APL session owner + execution worker owner | Restart either side without silently duplicating work; reconcile ambiguous jobs; corrupted/missing artifacts fail closed; changed policy requires a new request. |
| 3. Translation quality on a small real target | Select a representative GEOS/Fortran kernel and a supported backend; construct fixtures/oracle and compiler integration; compare prompted translation strategies. | You, with domain reviewer | Compiles/runs from clean inputs; real output equivalence under approved policy; target transformation actually present; unsupported constructs rejected honestly; reproducible artifacts. |
| 4. Discover qualification | Approved host/allocation/modules/compiler/MPI/GPU/data; scheduler failure/accounting tests and matched performance runs. | You + Discover/site operator; domain owner signs acceptance | Reproducible GEOS case; correct job recovery/cancel behavior; numerical/scientific checks passed; measured performance with exact scope and resource identity. |
| 5. Release and documentation | Supported Python/dependency lock, packaged integration, user guide, full integration CI, versions and installation path. | Both teams | Clean installation and documented APL-driven example; bounded cost behavior; release notes distinguish proven capabilities from future work. |

Phase 1 and defining the Phase 3 benchmark can proceed together after Phase 0. Production work on Discover should wait for the durable handoff and a defined validation policy; it need not wait for broad cross-model features. Do not spend the next iteration building another general-purpose coordinator or adding many specialist prompts before measuring one real translation task.

A useful first demonstration is **one small Fortran kernel**, an explicit translation target (for example one agreed accelerator programming model), a CPU reference, checked numerical outputs, a build command and a repeatable timing harness. A Python synthetic example proves integration plumbing; a small real Fortran case starts proving the actual responsibility you described. A full GEOS application speedup is a later claim.

**12. Integration acceptance tests to plan**

These are proposed requirements, not assertions that all already pass.

| Boundary | Required test |
|---|---|
| Routing and completion | APL can register the component and read its result; a direct ungrounded final answer cannot count as completed translation. |
| Request validation | Unknown operation, malformed schema, wrong repo/path, stale source, missing policy/dataset and unsupported target fail before execution. |
| Policy immutability | Changes to tolerance, targets, file scope, runtime route, source commit or reference data cannot reuse an old request identity. |
| Deterministic acceptance | Faster wrong results fail; correct slower results remain distinguishable from target success; absent mandatory tests are not treated as passes. |
| Editing | Unauthorized files/harness edits, stale before-hashes and nested repository mistakes are rejected; partial writes do not leave accepted inconsistent candidates. |
| Evidence scope | Source text cannot become policy; specialists see only approved evidence; fabricated citation IDs fail; summaries retain limitations. |
| Retry/idempotency | Repeated APL tool call with the same key returns the same receipt/result; incompatible key reuse fails; rejected candidate does not trigger unlimited retry. |
| Crash windows | Crash before/after submission, before/after receipt persistence, during result import and during evidence sealing; restart/reconcile without blind replay. |
| Cancellation | Queued/running jobs, process descendants, scheduler lag and APL disconnect; report confirmed vs requested cancellation distinctly. |
| Budget | APL+component usage, nested model calls, tool retries, GPU allocations and queue time follow explicit limits; missing usage remains unknown. |
| State | New APL turn/restart retains request references; old results cannot satisfy a new task accidentally; short chat history does not delete durable job evidence. |
| Events | Stable cross-system IDs, duplicate-event handling, ordering, bounded payloads and parent correlation; events do not leak credentials. |
| Artifacts | Integrity verified locally and after transfer; paths authorized; large logs/source/data are referenced; retention supports later reproduction. |
| Parallel use | Independent jobs cannot mutate each other’s state/worktrees or contend silently for one store; per-run limits enforced. |
| Installation | Supported Python versions and exact runtime dependencies; no accidental generic-module import collision; offline CI and separate opt-in live evaluation. |
| Translation/science | Representative actual source constructs, integration builds, MPI/layout/restart cases, sanitizer failures, approved fields/units and performance scope. |

**13. Existing issues and how the changed responsibility affects them**

No issues were changed during this analysis.

| Existing issue | Relevance now |
|---|---|
| [Controller #1: natural-language goals/site profiles](https://github.com/NexusATOM/nexus-atom-controller/issues/1) | Redirect project-level language interpretation toward APL. Keep component-side validation and approved profile resolution; do not duplicate a conversational coordinator. |
| [Controller #2: coordinated release](https://github.com/NexusATOM/nexus-atom-controller/issues/2) | Still needed, but release scope should include the agreed APL adapter and supported component role. |
| [Controller #3: broader multi-model workflows](https://github.com/NexusATOM/nexus-atom-controller/issues/3) | Project orchestration responsibility belongs with APL. Defer Nexus production model plugins unless required by the code translation scope. |
| [Controller #4: completion tracker](https://github.com/NexusATOM/nexus-atom-controller/issues/4) | Revise success criteria after the joint ownership decision; the original broad plan is no longer the sole definition of your deliverable. |
| [GEOS #1: Discover qualification](https://github.com/NexusATOM/nexus-atom-geos/issues/1) | Remains a component acceptance milestone. |
| [GEOS #2: scientific acceptance](https://github.com/NexusATOM/nexus-atom-geos/issues/2) | Essential, with named domain ownership and real reference inputs. |
| [GEOS #3: GPU modernization strategy](https://github.com/NexusATOM/nexus-atom-geos/issues/3) | Most directly aligned with your stated code translation responsibility; prioritize a bounded representative target. |
| [GEOS #4: optional specialists](https://github.com/NexusATOM/nexus-atom-geos/issues/4) | Implementation is present at the reviewed HEAD and CI is now green; live usefulness/qualification remains. Avoid confusing its open status with absence of the adapter code. |
| [GEOS #5: real failures/regression](https://github.com/NexusATOM/nexus-atom-geos/issues/5) | Needed for reliable translation/repair evaluation. |
| [GEOS #6: Headroom integration](https://github.com/NexusATOM/nexus-atom-geos/issues/6) | Currently a link-only request. Decide whether context-management ownership is APL-wide or translation-specific before adding another dependency. |
| [Agents #1: live runtime/specialist evaluation](https://github.com/NexusATOM/nexus-atom-agents/issues/1) | Measure translation quality, useful review contribution and cost; interface tests alone are insufficient. |
| [HPC #1: Discover recovery/accounting](https://github.com/NexusATOM/nexus-atom-hpc/issues/1) | Direct prerequisite for robust external orchestration of long-running jobs. |

Suggested new work items after agreement: a versioned translation request/result contract; an APL registration adapter and deterministic completion check; a durable worker handoff/idempotency protocol; a shared event/artifact mapping; and an APL+Nexus integration test suite. Their scope should follow the ownership agreement rather than creating more autonomous orchestration infrastructure by default.

**14. Questions to settle with Jennifer and the science/site team**

1. Is this APL commit the intended integration baseline, or is a newer/private branch already implementing persistence, jobs, budgets or a service interface?
2. Should the component return only a proposed translation, or a built/tested candidate with numerical/science/performance evidence? Who owns execution if it is proposal-only?
3. What is the first source/target transformation: a specific Fortran kernel to CUDA, OpenACC, OpenMP target, or another agreed form? What constructs and interfaces must it preserve?
4. Must APL choose every engineering stage, or can it delegate one bounded modernization transaction with internal deterministic sequencing?
5. Where will APL run relative to Discover? Can its process reach the worker and artifacts? Which credentials/network rules and scheduler allocations are available?
6. Who approves scientific thresholds and reference datasets? Which fields, units, MPI layouts, restart checks, resolutions and integration durations define acceptance?
7. What is the performance target’s scope: kernel, timestep, coupled application, throughput, energy or cost? What must remain comparable between baseline and candidate?
8. Which IDs and persistence formats does APL intend to make stable? What should happen after process restart, user cancellation or ambiguous submission?
9. How are project and component budgets allocated, and are coordinator/specialist model calls allowed on the target environment?
10. What artifact-sharing/retention mechanism and release/installation process should both teams support?
11. Which specialist decisions need to be visible to APL, and which can remain internal implementation details?
12. Is a validated patch handed to a human reviewer, exported to another workflow, or proposed as a PR? That step needs its own explicit policy.

**15. Offline experiment and reproducibility**

The audit installed APL’s exact locked dependencies in `/tmp/nexus-apl-audit-venv` using uv with a temporary cache. It did not modify either project’s dependency configuration. Python was 3.13. The probe is saved in the workspace at `output/apl-integration-audit/probe.py`, with results under `output/apl-integration-audit/verified-run/` and the terminal log at `output/apl-integration-audit/probe.log`.

It verified 16 observations:

- The post-delegation read barrier blocks another delegation, blocks final output, and is cleared by `read_shared_state`.
- A direct final answer with zero delegations is accepted by the current coordinator.
- Recreating shared state does not recreate runner conversation history.
- Default state history retains five entries; a zero-history setting still retains the latest output field; resetting conversation leaves state intact.
- A failing delegated agent records its error but does not roll back its earlier state mutation.
- The numeric statistics skill runs without a model.
- Nested events need explicit parent-tool correlation; run-artifact traversal is rejected.
- APL can delegate to a real Nexus local workflow; the incorrect fast candidate is rejected; completed resume reuses identical experiment IDs/results; 39 experiment artifacts verify across three experiments.

The coordinator model in the probe is a local `FunctionModel`, with scripted routing. It does not establish real model planning ability. The delegated workload is the prepared Python integer-sum toy example, not GEOS, Fortran, GPU execution or an LLM-generated translation. Its very large toy speedups are not meaningful GEOS performance claims. The probe demonstrates compatibility of delegation with independent deterministic acceptance.

To repeat from the workspace root, choose a fresh output directory:

```bash
UV_PROJECT_ENVIRONMENT=/tmp/nexus-apl-audit-venv \
UV_CACHE_DIR=/tmp/nexus-apl-uv-cache \
uv sync --frozen --project Stateful-Orchestration

/tmp/nexus-apl-audit-venv/bin/python \
  output/apl-integration-audit/probe.py "$PWD" \
  "$PWD/output/apl-integration-audit/repeat-run"
```

The probe uses private Pydantic AI tool metadata for a few direct control-flow observations; it is pinned to this audit’s dependency lock and is not a production testing API. Its end-to-end delegation uses the public runner. Generated artifacts are redirected to the audit output directory. Product implementation code was not changed, no integration was published, and the previously stopped broad development goal was not resumed.

**Source reference index — pinned to reviewed commits**

[A1]: https://github.com/JHUAPL-ATOM/Stateful-Orchestration/blob/69623c4e7acaddea2e0f2db56873bf3bd81d621a/orchestration.py
[A2]: https://github.com/JHUAPL-ATOM/Stateful-Orchestration/blob/69623c4e7acaddea2e0f2db56873bf3bd81d621a/agents/orchestrator.py
[A3]: https://github.com/JHUAPL-ATOM/Stateful-Orchestration/blob/69623c4e7acaddea2e0f2db56873bf3bd81d621a/orchestration_state.py
[A4]: https://github.com/JHUAPL-ATOM/Stateful-Orchestration/blob/69623c4e7acaddea2e0f2db56873bf3bd81d621a/event_stream.py
[A5]: https://github.com/JHUAPL-ATOM/Stateful-Orchestration/tree/69623c4e7acaddea2e0f2db56873bf3bd81d621a/agents
[A6]: https://github.com/JHUAPL-ATOM/Stateful-Orchestration/blob/69623c4e7acaddea2e0f2db56873bf3bd81d621a/__main__.py
[A7]: https://github.com/JHUAPL-ATOM/Stateful-Orchestration/blob/69623c4e7acaddea2e0f2db56873bf3bd81d621a/tutorial/tutorial.md
[A8]: https://github.com/JHUAPL-ATOM/Stateful-Orchestration/tree/69623c4e7acaddea2e0f2db56873bf3bd81d621a/skills
[A9]: https://github.com/JHUAPL-ATOM/Stateful-Orchestration/blob/69623c4e7acaddea2e0f2db56873bf3bd81d621a/agents/language_model.py
[A10]: https://github.com/JHUAPL-ATOM/Stateful-Orchestration/blob/69623c4e7acaddea2e0f2db56873bf3bd81d621a/pyproject.toml
[N1]: https://github.com/NexusATOM/nexus-atom-core/blob/a0c115958555884bc5eaf15bf6f345250c3e9d46/src/nexus_atom_core/contracts.py
[N2]: https://github.com/NexusATOM/nexus-atom-controller/blob/f57c7c8c207e0fa514dd034b7c8885dc4103a9b3/src/nexus_atom_controller/engine.py
[N3]: https://github.com/NexusATOM/nexus-atom-controller/blob/f57c7c8c207e0fa514dd034b7c8885dc4103a9b3/src/nexus_atom_controller/store.py
[N4]: https://github.com/NexusATOM/nexus-atom-agents/blob/ada79d81a39693bdbfd14b1187441087612c1b84/src/nexus_atom_agents/runtime.py
[N5]: https://github.com/NexusATOM/nexus-atom-controller/blob/f57c7c8c207e0fa514dd034b7c8885dc4103a9b3/src/nexus_atom_controller/planning.py
[N6]: https://github.com/NexusATOM/nexus-atom-geos/blob/3e4410be4c499dde7e2c37aa4f9acda4c3368274/src/nexus_atom_geos/plugin.py
[N7]: https://github.com/NexusATOM/nexus-atom-geos/blob/3e4410be4c499dde7e2c37aa4f9acda4c3368274/src/geos_agents/workflows.py
[N8]: https://github.com/NexusATOM/nexus-atom-geos/blob/3e4410be4c499dde7e2c37aa4f9acda4c3368274/src/geos_agents/engineering.py
[N9]: https://github.com/NexusATOM/nexus-atom-geos/blob/3e4410be4c499dde7e2c37aa4f9acda4c3368274/src/geos_agents/sessions.py
[N10]: https://github.com/NexusATOM/nexus-atom-geos/blob/3e4410be4c499dde7e2c37aa4f9acda4c3368274/src/nexus_atom_geos/specialist_adapter.py
[N11]: https://github.com/NexusATOM/nexus-atom-geos/blob/3e4410be4c499dde7e2c37aa4f9acda4c3368274/src/geos_agents/patches.py
[N12]: https://github.com/NexusATOM/nexus-atom-geos/blob/3e4410be4c499dde7e2c37aa4f9acda4c3368274/src/geos_agents/workspace.py
[N13]: https://github.com/NexusATOM/nexus-atom-hpc/blob/ec72d662cbf64f8852296bf3e3c1421b020fcbb2/src/nexus_atom_hpc/scheduler.py
[N14]: https://github.com/NexusATOM/nexus-atom-hpc/blob/ec72d662cbf64f8852296bf3e3c1421b020fcbb2/src/nexus_atom_hpc/slurm.py
[N15]: https://github.com/NexusATOM/nexus-atom-science/blob/7e52eec095148aeeb02ee8ea353b2c88298b5008/src/nexus_atom_science/fields.py
[N16]: https://github.com/NexusATOM/nexus-atom-science/blob/7e52eec095148aeeb02ee8ea353b2c88298b5008/src/nexus_atom_science/io.py
[N17]: https://github.com/NexusATOM/nexus-atom-controller/blob/f57c7c8c207e0fa514dd034b7c8885dc4103a9b3/src/nexus_atom_controller/service.py
[N18]: https://github.com/NexusATOM/nexus-atom-geos/blob/3e4410be4c499dde7e2c37aa4f9acda4c3368274/src/nexus_atom_geos/workflows.py
[N19]: https://github.com/NexusATOM/nexus-atom-geos/blob/3e4410be4c499dde7e2c37aa4f9acda4c3368274/src/geos_agents/agents.py
[N20]: https://github.com/NexusATOM/nexus-atom-geos/blob/3e4410be4c499dde7e2c37aa4f9acda4c3368274/pyproject.toml
