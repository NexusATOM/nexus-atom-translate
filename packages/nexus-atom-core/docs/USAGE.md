# Using the Core protocol

Core is the shared language between packages. It uses **Pydantic for structured data validation**, not for LLM reasoning. NOOA lives in the Agents/GEOS layers and may use these same data contracts for structured proposals.

## Define a goal and dependency graph

```python
from nexus_atom_core import Goal, Task, TaskGraph, Plan

goal = Goal(objective="Preserve outputs while improving runtime",
            constraints=("example.correctness", "example.performance"),
            target={"speedup": 3})
plan = Plan(hypothesis="Remove repeated work", graph=TaskGraph(tasks=(
    Task(id="build", capability="example.build"),
    Task(id="run", capability="example.run", depends_on=("build",)),
)))
assert [task.id for task in plan.graph.ready(set())] == ["build"]
assert Goal.model_validate_json(goal.model_dump_json()) == goal
```

IDs must match the documented identifier pattern. Tasks cannot reference absent dependencies or form cycles. Goal constraints are evaluator names; target values are minimum thresholds. Duplicate evaluator names or conflicting metric values cannot establish success.

## Capture evidence

```python
from pathlib import Path
from nexus_atom_core import Artifact

root = Path("example-evidence")
root.mkdir(exist_ok=True)
(root / "result.txt").write_text("measured result\n")
artifact = Artifact.capture(root / "result.txt", root)
assert artifact.verify(root)
```

Artifact paths are relative to their experiment root. Verification checks containment, file size and SHA-256. Controller stores snapshots and checks them before trusting history. A hash provides integrity checking, not independent scientific validity or adversarial tamper-proof storage.

## Extension contracts

`Capability.execute(Task, ExecutionContext)` performs work and returns a TaskResult. `Evaluator.evaluate(Goal, results, directory)` checks its evidence. `Plugin.capabilities()` and `.evaluators()` expose implementations to a registry. Evaluators are registered under `plugin_name.evaluator_name`; capability names are already fully qualified.

Pydantic validates types, required fields, extra-field rejection and finite metric values. It does **not** prove that a patch is correct, a measured speedup is reproducible, or a scientific model is valid. Those require explicit execution and trusted evaluators. Frozen models do not recursively freeze nested dictionaries.

## Resources and budgets

ResourceRequest describes nodes, CPUs, GPUs, memory, walltime, allocation and partition. HPC translates these into scheduler requests. Budget contains total experiment/task/wall/token/cost/GPU limits. Usage records consumed quantities; `budget.exhausted(usage)` reports whether any limit was reached. The controller owns enforcement, and runtime accounting completeness depends on the adapters.

See [API](API.md) for every public field/signature and [the extension tutorial](https://github.com/NexusATOM/nexus-atom-translate/blob/main/packages/nexus-atom-controller/docs/EXTENDING.md) for a complete executable plugin. Schemas are available through standard Pydantic `Model.model_json_schema()`; the generated examples under `schemas/` document the shipped version.


`ExecutionContext.parent_experiment` optionally carries the controller-selected
best accepted experiment. It defaults to `None` for existing callers. This is
execution evidence, not a planner-controlled task parameter; capabilities must
verify referenced artifacts before reusing source or data from that experiment.
