# Science validation and scale: expanded research design

Status: proposed on 2026-10-08; not a registration and not executed.
This expands the active ATOM-Translate goal following the owner's request for
GEOS-scale relevance and physical validation. The eight-trial prior study remains
an exploratory feasibility result. Do not begin a larger campaign merely by
multiplying its two kernels.

## Claims and required evidence

| Claim | Required evidence | Current evidence |
|---|---|---|
| Faithful routine translation | Pinned reference, held-out inputs, branch/shape/precision coverage | PPM and fillz only |
| Physical constraint preservation | Independent budgets, admissibility, analytic limits and negative controls | fillz pressure-weighted tracer mass and qualified nonnegativity checks |
| Model-level scientific fidelity | Coupled runs, standard idealized tests, restart/decomposition tests and expert-approved diagnostics | Not demonstrated |
| Computational improvement | Comparable hardware, workload, precision and scientific criteria; compile/transfer/run times separated | No speedup claim |
| Model-independent architecture | Provider-neutral interfaces and conformance tests | Injected NOOA clients and offline conformance checks |
| Multi-model/provider effectiveness | Controlled experiments with multiple authorized models/providers | Not demonstrated |
| New physical formulation | Explicit hypothesis, derivation, independent physical evidence, comparison with established schemes | No new physics discovered |

## Benchmark selection before trial registration

Provisional target: 12–20 independently selected routines or coherent kernel
groups spanning at least four numerical/process families, subject to expert
review and available reference fixtures. This is a planning range, not a power
calculation or a promise of sufficient coverage. Include transport/limiting,
vertical operators, thermodynamics or moist-process routines, and another
physics process with runnable references. Related xppm/yppm variants remain one
algorithm family. Record excluded/unbuildable tasks and selection rationale.

Start with a bounded NOOA integration pilot, then freeze a separate main study.
Use multiple generation repeats (initial planning range 3–5 per task/condition),
with final counts based on pilot variance, cost, and the prespecified effect of
interest. Randomize or block execution order. Compare a simple generation baseline,
bounded generate/repair, and selected specialist configurations under common
resource ceilings; report actual tokens, calls, elapsed time and interventions.
Include equal-realized-budget analysis where feasible. Count trials/tasks, not
array elements, as experimental units; account for clustering by kernel family.
Benchmark a relevant accessible contemporary method on identical tasks when
possible, or explicitly limit the comparative claim. No state-of-the-art claim
can follow from comparison against our own weakest baseline alone.

## Scientific acceptance ladder

1. **Code and numerical verification:** interfaces, precision, finite output,
   Fortran comparison, boundary/degenerate cases, refinement and analytic or
   manufactured solutions where appropriate.
2. **Independent physical constraints:** mass/tracer/water/energy budgets,
   positivity or other admissibility bounds with known exceptions, symmetry and
   limiting cases. Compare budget changes including forcing, sources, sinks and
   boundary fluxes; do not impose conservation on an open forced system blindly.
3. **Process and component tests:** approved single-column, transport or idealized
   dynamical-core cases, coupled tendencies, integration stability, restart and
   decomposition consistency. Held–Suarez tests dry dynamical-core behavior, not
   moist physics, radiation, chemistry or a complete coupled GEOS configuration.
4. **GEOS scientific assessment:** selected production-relevant configuration,
   spatial/temporal diagnostics, ensemble comparison where chaotic divergence
   makes trajectory agreement inappropriate, and observations/reference datasets
   with uncertainty. Model specialists approve variables, scales and thresholds
   before candidate results are inspected.

An agent may propose a validation policy or a physical hypothesis. Executable
checks and scientific review must determine acceptance. Physics validation is
scoped evidence, not a universal boolean certificate that a model is correct.

## Platform and HPC handoff

The Mac is suitable for CPU/JAX development, bounded routine studies, fixture
construction and lightweight verification. Existing macOS limits concern an
unverified hard RAM cap for generated-code execution, a host-specific sandbox,
and absence of representative distributed/accelerator performance evidence.
They are not a numerical prohibition on local scientific tests.

For credible distributed GEOS and performance claims, use a configured Linux/HPC
execution environment. Verify memory/CPU/time limits and candidate isolation on
that host; Slurm allocation alone is not a sandbox. Record compiler/MPI/JAX,
architecture, decomposition, resolution, timesteps and all data/initial-state
identities. Separate queue delay, compilation, transfers and synchronized run
cost. Compare against an appropriately optimized reference and report run spread.
The orchestrator need not reside on a login node: it may submit bounded jobs
through site-approved access. Site network and inference policies must be checked.

Before execution, obtain the allocation/partition, supported hardware, approved
checkout/build, model configuration, baseline datasets, storage layout, and the
scientific reviewer responsible for acceptance. Discover execution and CUDA are
not newly authorized by a question about whether HPC would help; prepare the
handoff but do not start jobs until the owner supplies the required access/scope.

## Translation versus scientific discovery

Current translations seek equivalent numerical behavior. No new physical law,
parameterization or numerical scheme has been discovered. A new implementation,
vectorization or differentiation capability can still be impactful, but does not
constitute new physics.

A future innovation track must be separate from the equivalence track. Specify
an actual hypothesis (for example, a more efficient conservative discretization,
a verified differentiable formulation, or a bounded mixed-precision strategy),
freeze its scientific accuracy criteria, and measure its error–cost tradeoff
against established alternatives. A different physical approximation must be
validated independently; neither source agreement nor agent confidence proves it.
For branchy limiters, forward-value agreement does not establish gradient quality.

## Modeling-community presentation

Lead with which scientific processes can be modernized, what properties are
preserved, and what errors are detected. Explain xppm/yppm as reconstruction for
transport and fillz as tracer-mass redistribution before naming functions. Add
scientific figures when measurements exist: conservation residuals, field/error
maps, convergence, coupled diagnostics and error-versus-runtime curves. Keep
agent message formats, authentication and repository mechanics in implementation
or reproducibility material. Never replace missing measurements with illustrative
curves that resemble experimental results.


## Primary scientific context

- [Pace v0.2](https://gmd.copernicus.org/articles/16/2719/2023/) demonstrates a
  Python/DSL FV3 dynamical core and cloud microphysics with at-scale measurements;
  it sets a relevant scope comparison, not a benchmark already reproduced here.
- [Ensemble-based executable comparison](https://gmd.copernicus.org/articles/15/3183/2022/)
  provides scientific context for comparing weather/climate executables beyond
  exact trajectory agreement.
- [Fortran-to-Python/JAX proof of concept](https://arxiv.org/abs/2405.00018)
  shows why translation alone is not a sufficient novelty claim.
- [Fortran General-Purpose Transpiler](https://arxiv.org/abs/2608.00130) is a
  recent alternative approach to assess for an applicable comparative baseline.

## Precision semantics exposed by the NOOA pilot

During the second reviewed PPM trial, the first evaluated proposal failed 402
float64 development cases while passing the float32 cases. Its coefficient helper
rounds through float32 before casting to the input dtype. The actual float64
Fortran reference uses `-fdefault-real-8 -fdefault-double-8`; its effective
constant semantics therefore differ from an unqualified reading of default-real
source declarations. The registered interface specifies float32/64 preservation
but does not state those compiler switches. Reviews explicitly noted the missing
precision policy. This is an observed context gap, not proof that review alone
caused the failure, and not a new physical method.

A follow-on study should bind compiler, flags, preprocessing definitions and
effective kind/constant rules to the translation request alongside source hashes.
Register this context intervention separately, hold the reference and numerical
criteria fixed, and compare repeated matched tasks without replacing the original
pilot outcomes. Do not modify the frozen pilot driver to retrofit this information.
