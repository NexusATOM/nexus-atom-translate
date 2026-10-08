# Publication-readiness goal and evaluation plan

Status: all eight registered trials are terminal; the manuscript and evidence
audit are prepared for collaborator review. See [the completion audit](COMPLETION_AUDIT.md)
for executed verification and operational limitations. Publication acceptance or
novelty is not guaranteed.

## Research claim to test

Does bounded orchestration with specialist/adversarial review improve the probability of obtaining a numerically valid scientific translation, under a matched resource budget, compared with a single translation agent? Which failures are caught by deterministic gates, and how much intervention remains necessary?

The current reviewed PPM port is a comparison artifact, not an agent-generated result. Existing APL demonstrations use scripted decisions. Neither is evidence that autonomous agents translate successfully.

## Deliverables

1. A source-to-candidate agent path, bounded repair/revalidation loop, and explicit specialist/adversarial configurations using the APL component boundary.
2. An evaluator that keeps candidate execution separate from authoritative reference evidence and denies access to the existing target implementation. Untrusted generated Python must not run unrestricted in the host workspace.
3. Pinned Fortran references, development cases and held-out evaluation cases for FV3 PPM and an additional independently selected kernel. xppm/yppm are related routines and must not be counted as independent model generalization. The additional kernel is pinned FV3 fillz, with independent mass checks and separate frozen splits; ECCO/ModelE support will not be invented from toy examples.
4. Matched-budget single-agent, specialist-review, adversarial-review and combined conditions; immutable run manifests and complete failure/usage records. Dry-run tests exercise these conditions without model calls.
5. Reproducible result tables/figures, updated APL/two-repository architecture diagrams, a related-work and claim audit, and an evidence-grounded IEEE-style manuscript and summary for Jenniffer.

## Model and authorization

The owner delegated model choice and requested use of the existing ChatGPT/Codex subscription instead of a separate API budget. Local `codex login status` confirmed ChatGPT login on 2026-10-07. Use native subscription-backed Codex for the initial pilot, with no API-key fallback, purchases or automatic limit resets. Direct paid API calls remain unauthorized. CUDA and Discover remain outside scope.

Use one explicitly selected subscription-available model and fixed reasoning setting across conditions. The earlier proposed API model/cost cap is superseded as the initial runtime route; `gpt-6-sol` access was confirmed by the initial native-subscription transport response; freeze its settings and record the alias before study trials. Record requested and returned model identifiers separately; do not invent an immutable snapshot when only an alias is available. Subscription token usage is measurable when reported, but dollar cost is unknown, not a zero-cost performance claim.

The experimental `CodexRuntime` transport has a per-instance two-call default, time/output bounds and failure receipts. These are not durable experiment budgets or hard token limits. A SQLite `CallLedger` now provides persistent call reservations across restarts and concurrent workers. Before live study execution, bind it into the study launcher, verify tool/context isolation, and test the actual CLI protocol. Begin with a bounded two-call transport/source-proposal smoke test, not the full study. The two-call pilot is exhausted and preserved: transport smoke plus a PPM proposal rejected on development cases. The separately registered fillz single-agent trial passed 14 development and 14 held-out checks on one native subscription call; the full eight-trial study is now terminal. APL dispatch was scripted and a supervising Codex assistant inspected the unchanged candidate before execution. See [runtime limitations](../../packages/nexus-atom-agents/docs/CODEX_RUNTIME.md).

Official authentication source: https://learn.chatgpt.com/docs/auth

## Leakage and execution controls

- Agent-visible material: frozen Fortran source/dependencies, the target interface, allowed JAX version/precision, and designated development feedback.
- Withhold the checked-in JAX solution, its source path, existing generated candidate artifacts, held-out cases, and reference outputs from the agent runtime and candidate filesystem.
- Disable agent filesystem/web tools for the initial text-proposal study. Use fresh source-only context per trial. Record all prompts and context hashes.
- A clean-context prompt is not proof against training-data contamination: the upstream Fortran is public. State this limitation; independent additional kernels and withheld inputs strengthen but do not eliminate it.
- Freeze development/evaluation splits and configuration before confirmatory trials. Evaluate final candidates on held-out cases without feeding held-out failures into repair. Changes after inspecting those failures require a new, clearly exploratory study version.
- Candidate execution must have a tested isolation boundary. The [macOS research runner](CANDIDATE_ISOLATION.md) now passes JAX CPU and direct-read/symlink/network/spawn/write negative controls; study integration is exercised; a hard RAM bound remains unverified. The current reviewed-code local runner is insufficient for arbitrary model-generated Python. A deny-by-default execution profile, timeout, resource bounds, network restrictions and minimal file mounts are implementation gates, not existing guarantees.

## Experimental design

Begin with a small pilot to validate the machinery and estimate cost. Final trial counts and matched budgets are frozen after the pilot and before confirmatory runs. Do not choose configurations based on favorable held-out results.

The executed exploratory conditions use the same requested model, source context,
development cases, and call/wall/candidate ceilings. Hard token and dollar bounds
are not established for the subscription runtime. Specialist/reviewer calls
consume the same per-trial call allowance. Record actual usage and budget
exhaustion. Model failures, invalid JSON, compile errors and execution failures
count as observed outcomes, not silently excluded trials. Archive interventions
and separate assisted runs from unattended runs.

Report initial and final acceptance, incorrect-candidate rejection, held-out failures, repairs, calls/tokens/cost, wall time and intervention. Treat numerical test cases as checks within a trial, not thousands of independent agent successes. Group uncertainty by task/trial, disclose the small task count and avoid claims of broad model generalization. Include explicit negative controls and baseline-ablation comparisons.

Performance is secondary: JAX compilation, transfers and synchronized steady execution must be separated, with equivalent Fortran timing scope before reporting speedup. Forward-value agreement does not establish gradient fidelity or full GEOS science acceptance.

## Completion gates

Offline infrastructure and tests can finish while live-runtime isolation and trial-budget gates are being implemented. The overall goal remains incomplete until the authorized live trials run, results/failures are retained, the claims and manuscript match that evidence, and another person can reproduce the documented examples. Null or negative findings are valid results; success cannot be manufactured by substituting the reviewed port for a failed agent output.

## Registered study and current evidence

The GEOS repository now contains `docs/FV3_STUDY.md` and an immutable-by-convention
registration digest `833710fd228ffd293ade71c66d66eb678792c54fa23fc80d0fbb3a53d5b1e2d6`.
It specifies eight exploratory kernel/condition trials, with equal ceilings of
eight calls, two evaluated candidates and 600 seconds each. These are not equal
consumed-token budgets; the native CLI has no verified hard token bound. Actual
usage and interventions must be reported separately. The completed comparison consumed 20 experimental role calls and 458,829 reported
input-plus-output tokens; supervising-assistant usage is excluded and dollar cost remains unknown.

Evidence lives in eight trial directories under
`research_artifacts/fv3-exploratory-v1/` in the GEOS repository. Accepted trials
include the exact request, unchanged generated candidate, numerical reports and
hash-bound supervising-assistant inspection; failed trials retain their failure
evidence. APL source
and raw oracle outputs remain private. Do not describe the scripted APL
coordinator as a live-model planner or this inspected trial as unattended.


## Completed experiment snapshot

Four registered trials passed finite development/held-out checks; four failed
response contracts before numerical acceptance. PPM/single demonstrated one real
repair (12 initial development failures, then all 1,368 development and 1,368
held-out checks passed). Both algorithms passed in single and combined conditions;
there is no statistical reviewer-ranking claim from one trial per condition.

All eight exports and the generated figure/table are in the GEOS repository.
A fixed-candidate replay reproduced PPM held-out results with no model calls.
PPM/combined carries a recorded protected-path inventory deviation from a temporary
replay copy; tools were disabled and its path was not supplied, but exhaustive
filesystem withholding is not claimed. The manuscript discloses this limitation.
The completion audit records the checked artifacts, claims and reproduction
instructions. Final repository delivery and merge status must also be verified;
external submission still requires collaborator review.
