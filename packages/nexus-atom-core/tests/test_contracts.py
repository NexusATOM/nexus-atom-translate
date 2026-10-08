import pytest
from pydantic import ValidationError

from nexus_atom_core import Artifact, Budget, Evaluation, Goal, Task, TaskGraph, Usage


def test_graph_detects_cycle_and_missing_dependencies():
    for tasks in [
        (Task(id="a", capability="x", depends_on=("b",)),),
        (
            Task(id="a", capability="x", depends_on=("b",)),
            Task(id="b", capability="x", depends_on=("a",)),
        ),
    ]:
        with pytest.raises(ValidationError):
            TaskGraph(tasks=tasks)
    graph = TaskGraph(
        tasks=(Task(id="b", capability="x", depends_on=("a",)), Task(id="a", capability="x"))
    )
    assert [t.id for t in graph.ready(set())] == ["a"]
    assert [t.id for t in graph.ready({"a"})] == ["b"]


def test_goals_fail_closed():
    goal = Goal(objective="speed", target={"speedup": 3}, constraints=("science",))
    assert not goal.satisfied(())
    assert not goal.satisfied((Evaluation(evaluator="science", passed=True),))
    assert not goal.satisfied(
        (Evaluation(evaluator="science", passed=False, metrics={"speedup": 4}),)
    )
    approved = Evaluation(evaluator="science", passed=True, metrics={"speedup": 3})
    assert goal.satisfied((approved,))
    assert not goal.satisfied((approved, approved))
    with pytest.raises(ValidationError):
        Evaluation(evaluator="science", passed=True, metrics={"speedup": float("nan")})


def test_artifact_tampering_and_budget(tmp_path):
    file = tmp_path / "output"
    file.write_text("evidence")
    artifact = Artifact.capture(file, tmp_path)
    assert artifact.verify(tmp_path)
    file.write_text("changed")
    assert not artifact.verify(tmp_path)
    assert Budget(max_tasks=1).exhausted(Usage(tasks=1))
    assert not Budget().exhausted(Usage())
