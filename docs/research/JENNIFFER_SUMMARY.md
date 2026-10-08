# Nexus ATOM: current implementation and collaboration boundary

Prepared for discussion with Jenniffer; not sent or submitted. Evidence snapshot:
8 October 2026, registered exploratory study `fv3-exploratory-v1`.

Nexus ATOM implements the scientific code translation component intended to sit
under APL's Stateful-Orchestration. APL owns project planning and coordination.
Nexus accepts a scoped translation request, generates and optionally reviews a
candidate, runs bounded development repair, and returns an authoritative result
with numerical evidence and provenance. An agent's statement that work succeeded
cannot substitute for an executed validation result.

## Structure and ownership

| Repository | Responsibility |
| --- | --- |
| APL Stateful-Orchestration, external | Project orchestration and shared workflow state. The integration uses a pinned local checkout; no APL changes were pushed. |
| `NexusATOM/nexus-atom` | Shared contracts, runtime adapters, persistent translation service, bounded review/repair, execution controls, numerical utilities and APL adapter. Previously separate support packages live here. |
| `NexusATOM/nexus-atom-geos` | GEOS expertise, pinned FV3 reference cases, JAX interfaces, scientific evaluators, study registration and experimental evidence. |

The old support repositories remain archived. The existing standalone Nexus
controller remains available for compatibility and testing; adopting APL does not
require a competing top-level production planner. Model and backend interfaces
provide extension points for ECCO, ModelE, Julia and CUDA, but those combinations
have not been qualified by this study.

## What has actually run

The eight registered trials cover two FV3 algorithms—PPM (`xppm/yppm`) and
`fillz`—under single-agent, specialist-review, adversarial-review and combined
conditions. Candidate and reviewer inference used native Codex with ChatGPT
subscription authentication, requesting `gpt-6-sol` at medium reasoning.
The APL coordinator used scripted decisions through the real pinned APL runner.
This demonstrates the component integration, not an autonomous live-model APL
planner. The study does not use NOOA inference.

Four trials passed their development and held-out checks: single and combined
conditions for both algorithms. The PPM single-agent trial repaired 12 initial
development failures, then passed all 1,368 development and 1,368 held-out checks.
Accepted `fillz` trials each passed 14 development and 14 held-out checks,
including independent mass checks. The other four trials failed response
contracts before numerical acceptance; they were retained in the results.

All conditions had the same ceilings of eight calls, two evaluated candidates
and 600 seconds. Actual usage was 20 experimental role calls and 458,829 reported
input-plus-output tokens. Supervising-assistant and implementation usage is
excluded, dollar cost is unknown, and equal ceilings do not mean equal token
consumption. One trial per condition cannot establish a reviewer ranking.

Generated source was inspected by the supervising Codex assistant before
execution and was not edited. Exact prompts, responses, candidates, numerical
reports and artifact hashes are retained. A provider-free replay reproduced the
accepted PPM candidate's held-out results. Persistent receipts and call
reservations support auditing and prevent terminal work from being silently
repeated; interrupted generation is not automatically resumed by the study launcher.

## Publication scope and limitations

The defensible contribution is an auditable integration boundary for scientific
translation: APL coordination, bounded generation/review/repair, and independent
reference-based acceptance. Novelty relative to existing orchestration and code
generation systems still requires scholarly assessment. The initial evidence is
an exploratory systems case study, not proof of reviewer superiority or universal
translation accuracy.

The manuscript explicitly records a protected-path inventory deviation during
the PPM combined trial: a concurrent numerical replay temporarily placed a
candidate copy outside denied roots. Its path was not supplied to the model and
tools were disabled; no access was observed. Exhaustive filesystem withholding
is therefore not claimed. Public-source training contamination also remains
possible. The macOS execution boundary has tested controls, but a hard RAM bound
is unverified. This is not production security qualification.

There is no full GEOS science acceptance, acceleration result, CUDA/Discover run,
gradient validation, or ECCO/ModelE/Julia result. GEOS hosted CI currently cannot
reach its tests without a scoped read token for the private platform repository;
this is separate from the retained local experiment evidence.

## Proposed next collaboration step

Agree on APL request/result ownership, cancellation and recovery semantics, and
the scientific acceptance policy. Then replace the scripted APL coordinator in a
separately versioned study, retain the same authoritative completion gate, and
run repeated trials before making comparative claims. Improve response-contract
reliability under a new protocol version while preserving the original failures.
Add an independently referenced ECCO or ModelE kernel before claiming support
outside FV3. Confirm author contributions and the APL checkout's relationship to
published work before external submission.

Supporting artifacts: [architecture](../ARCHITECTURE.md),
[manuscript](paper.tex), [claim audit](CLAIM_AUDIT.md), and
[related work](RELATED_WORK.md). The GEOS repository contains `docs/FV3_RESULTS.md`,
`docs/REPLAY_RESEARCH_CANDIDATES.md` and the eight exact trial exports under
`research_artifacts/fv3-exploratory-v1/`.
