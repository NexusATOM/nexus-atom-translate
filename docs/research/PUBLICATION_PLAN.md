# Publication-readiness goal and evaluation plan

Status: active development; no live-agent study result yet. A completed paper draft is not evidence of completed scientific evaluation. Publication acceptance or novelty is not guaranteed.

## Research claim to test

Does bounded orchestration with specialist/adversarial review improve the probability of obtaining a numerically valid scientific translation, under a matched resource budget, compared with a single translation agent? Which failures are caught by deterministic gates, and how much intervention remains necessary?

The current reviewed PPM port is a comparison artifact, not an agent-generated result. Existing APL demonstrations use scripted decisions. Neither is evidence that autonomous agents translate successfully.

## Deliverables

1. A source-to-candidate agent path, bounded repair/revalidation loop, and explicit specialist/adversarial configurations using the APL component boundary.
2. An evaluator that keeps candidate execution separate from authoritative reference evidence and denies access to the existing target implementation. Untrusted generated Python must not run unrestricted in the host workspace.
3. Pinned Fortran references, development cases and held-out evaluation cases for FV3 PPM and an additional independently selected kernel. xppm/yppm are related routines and must not be counted as independent model generalization. The second kernel is to be selected after dependency/provenance review; ECCO/ModelE support will not be invented from toy examples.
4. Matched-budget single-agent, specialist-review, adversarial-review and combined conditions; immutable run manifests and complete failure/usage records. Dry-run tests exercise these conditions without model calls.
5. Reproducible result tables/figures, updated APL/two-repository architecture diagrams, a related-work and claim audit, and an evidence-grounded IEEE-style manuscript and summary for Jenniffer.

## Model and authorization

The owner delegated model choice. The recommended initial API model is `gpt-6.1-sol`, using the same fixed reasoning setting across conditions. Official documentation inspected on 2026-10-07 describes complex coding support and Standard short-context pricing of $2/M input and $10/M output tokens. Verify pricing/account access before execution and record the requested and returned model identifiers, settings, timestamps and SDK version; no dated immutable snapshot is assumed from the model alias.

Source: https://developers.openai.com/api/docs/models/gpt-6.1-sol

A $25 or $50 pilot cap has been proposed, not yet authorized. Paid calls remain disabled until the owner supplies an explicit total cap. A pilot does not guarantee the full study fits that budget. Missing credentials must be configured locally, never pasted into chat or committed. CUDA and Discover remain outside scope.

## Leakage and execution controls

- Agent-visible material: frozen Fortran source/dependencies, the target interface, allowed JAX version/precision, and designated development feedback.
- Withhold the checked-in JAX solution, its source path, existing generated candidate artifacts, held-out cases, and reference outputs from the agent runtime and candidate filesystem.
- Disable agent filesystem/web tools for the initial text-proposal study. Use fresh source-only context per trial. Record all prompts and context hashes.
- A clean-context prompt is not proof against training-data contamination: the upstream Fortran is public. State this limitation; independent additional kernels and withheld inputs strengthen but do not eliminate it.
- Freeze development/evaluation splits and configuration before confirmatory trials. Evaluate final candidates on held-out cases without feeding held-out failures into repair. Changes after inspecting those failures require a new, clearly exploratory study version.
- Candidate execution must have a tested isolation boundary. The current reviewed-code local runner is insufficient for arbitrary model-generated Python. A deny-by-default execution profile, timeout, resource bounds, network restrictions and minimal file mounts are implementation gates, not existing guarantees.

## Experimental design

Begin with a small pilot to validate the machinery and estimate cost. Final trial counts and matched budgets are frozen after the pilot and before confirmatory runs. Do not choose configurations based on favorable held-out results.

Each condition uses the same base model, source context, per-trial token/cost/wall/candidate bounds and development cases. Specialist/reviewer calls consume that same budget. Record actual usage and budget exhaustion. Model/API failures, invalid JSON, compile errors and execution failures count as observed outcomes, not silently excluded trials. Archive manual interventions and separate assisted runs from unattended runs.

Report initial and final acceptance, incorrect-candidate rejection, held-out failures, repairs, calls/tokens/cost, wall time and intervention. Treat numerical test cases as checks within a trial, not thousands of independent agent successes. Group uncertainty by task/trial, disclose the small task count and avoid claims of broad model generalization. Include explicit negative controls and baseline-ablation comparisons.

Performance is secondary: JAX compilation, transfers and synchronized steady execution must be separated, with equivalent Fortran timing scope before reporting speedup. Forward-value agreement does not establish gradient fidelity or full GEOS science acceptance.

## Completion gates

Offline infrastructure and tests can finish while API authorization is pending. The overall goal remains incomplete until the authorized live trials run, results/failures are retained, the claims and manuscript match that evidence, and another person can reproduce the documented examples. Null or negative findings are valid results; success cannot be manufactured by substituting the reviewed port for a failed agent output.
