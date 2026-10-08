# Related-work notes for the research manuscript

Primary sources checked on 2026-10-08. These notes support a bounded systems
contribution; they are not an exhaustive novelty search or a claim of priority.

| Work | Established overlap | Implication for Nexus ATOM |
| --- | --- | --- |
| [KernelBench, Ouyang et al. (2025)](https://arxiv.org/abs/2502.10517) | Evaluates generated GPU kernels using functional correctness and performance, including iterative execution/profiling feedback. | Do not claim correctness-gated generation, feedback-driven refinement or speedup thresholds as new. Our study instead uses pinned Fortran scientific kernels and JAX CPU checks and makes no speedup claim. |
| [OpenHands, Wang et al. (2025 version)](https://arxiv.org/abs/2407.16741v3) | Provides general software-agent infrastructure, sandbox interaction, multi-agent coordination and benchmark integration. | Agent tooling, coordination and sandboxing are prior infrastructure ideas. Our measured boundary is a separately owned APL coordinator delegating a bounded reference-checked component. |
| [AiiDA 1.0, Huber et al. (2020)](https://www.nature.com/articles/s41597-020-00638-4) | Scientific workflow automation and data provenance are central design goals. | Persistent workflow state and provenance are not new. State the narrower contribution of linking proposal receipts, unchanged candidates, reference checks and terminal outcomes across the APL/Nexus boundary. |
| [PETSCAgent-Bench, Zhang et al. (2026, v2)](https://arxiv.org/abs/2603.15976v2) | Uses deterministic checks and LLM assessments for multidimensional evaluation of generated PETSc code, with compatible-agent evaluation interfaces. | Scientific-agent evaluation and separating code execution from assessment have close prior work. Our finite FV3 numerical and conservation checks cover a narrower domain and do not replace library-convention or performance evaluation. |

| [State Machine Structured Agents, Millison et al. (2026)](https://ojs.aaai.org/index.php/AAAI-SS/article/view/42579) | Uses explicit structured state and typed tool interfaces for physical-science reasoning, with an ocean-circulation case study. | Cite structured scientific orchestration as prior work. Our translation component is intended to complement that coordination layer; repository-version correspondence still requires provenance confirmation. |

## Proposed positioning, subject to the final evidence audit

Nexus ATOM is a research prototype for an auditable scientific translation
component that an external orchestration system can invoke. Its case study links
APL delegation, bounded optional review and repair, pinned original-Fortran
references, separated development/held-out checks, persistent call reservations,
and failure-inclusive evidence exports. The paper should explain and measure
that integration, including its failures and intervention requirements.

This framing is an interpretation of our implementation and these sources, not
a finding that no prior system integrates the same features. A comparative
performance or reliability claim requires an appropriate baseline and enough
independent trials; the present one-trial-per-condition design does not supply
that evidence. Reference fidelity on two FV3 algorithms is not generalization
across Earth-system models.

## Citation checks still required

The publisher record for Millison et al., “State Machine Structured Agents for
Physical Science Reasoning,” was retrieved after the DOI resolver failed. It
confirms Proceedings of the AAAI Symposium Series 8(1), 474–483, published
2026-05-18, DOI 10.1609/aaaiss.v8i1.42579, and includes Jennifer Sleeman among the
authors. Verify the precise relationship between that published architecture
and the pinned APL checkout before describing them as the identical artifact.
Do not infer implementation provenance solely from matching authors or terminology.
Confirm contributions and citation preferences before external submission;
no submission is authorized by this work.
