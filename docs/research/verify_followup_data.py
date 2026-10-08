"""Verify separately registered follow-ups and their embedded manuscript claims."""

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_followups(geos, base, tex):
    sys.path.insert(0, str(geos / "examples/research"))
    from export_mechanism import analyze
    from nexus_atom_geos.research_study import load

    records, inputs = {}, {}
    for study, manifest, prefix in (
        ("fv3-mechanism-v2", "mechanism-v2-registration.json", "Corrected"),
        ("fv3-compound-v2", "compound-v2-registration.json", "Compound"),
    ):
        root = geos / "research_artifacts" / study
        spec = load(geos / "docs" / manifest)
        calculated = analyze(geos / "docs" / manifest, root)
        exported = read(root / "analysis.json")
        assert calculated["trials"] == exported["trials"]
        assert calculated["completed"] == exported["completed"] == 8
        assert calculated["accepted"] == exported["accepted"]
        assert len(calculated["trials"]) == len(spec["trials"]) == 8
        for relative, digest in read(root / "sha256.json").items():
            path = (root / relative).resolve()
            assert path.is_relative_to(root.resolve()) and sha(path) == digest
        values = {
            "Accepted": exported["accepted"],
            "Calls": sum(r["calls"] for r in exported["trials"]),
            "Tokens": sum(r["tokens"] for r in exported["trials"]),
        }
        for key, value in values.items():
            formatted = f"{value:,}" if key == "Tokens" else str(value)
            assert f"\\newcommand{{\\{prefix}{key}}}{{{formatted}}}" in tex
        records[study] = exported
        inputs[f"{study}/sha256.json"] = sha(root / "sha256.json")
        inputs[f"docs/{manifest}"] = sha(geos / "docs" / manifest)
    original = read(geos / "research_artifacts/fv3-mechanism-v1/analysis.json")
    corrected = records["fv3-mechanism-v2"]
    for arm, label in (
        ("repair", "General repair"),
        ("checklist", "Checklist"),
        ("independent", "Independent"),
        ("team", "Role team"),
    ):
        old = [r for r in original["trials"] if r["arm"] == arm]
        new = [r for r in corrected["trials"] if r["arm"] == arm]
        expected = (
            f"{label} & {sum(r['accepted'] for r in old)}/2 & "
            f"{sum(r['accepted'] for r in new)}/2 & "
            f"{sum(r['tokens'] for r in new):,}"
        )
        assert expected in tex
    compound = records["fv3-compound-v2"]
    paired = {"team_wins": 0, "repair_wins": 0, "ties": 0, "incomplete": 0}
    for case in "CDEF":
        rows = {r["arm"]: r for r in compound["trials"] if r["case"] == case}
        assert set(rows) == {"team", "repair"}
        if rows["team"]["accepted"] == rows["repair"]["accepted"]:
            paired["ties"] += 1
        else:
            paired["team_wins" if rows["team"]["accepted"] else "repair_wins"] += 1
    assert compound["paired"] == paired
    for arm, expected in (("repair", 597235), ("team", 598351)):
        assert (
            sum(r["tokens"] for r in compound["trials"] if r["arm"] == arm) == expected
        )
        assert f"{expected:,}" in tex
    for row in compound["trials"]:
        history = read(
            geos
            / "research_artifacts/fv3-compound-v2"
            / row["id"]
            / "evidence-history.json"
        )
        assert row["accepted"]
        assert (
            history[0]["evidence"]["candidate_sha256"] == row["final_candidate_sha256"]
        )
        assert all(
            item["evidence"]["candidate_sha256"] == row["final_candidate_sha256"]
            for item in history
        )
    qualification = read(
        geos / "research_artifacts/fv3-compound-v1-starts/qualification.json"
    )
    for case, expected in zip("CDEF", [64, 16, 72, 75]):
        row = qualification["cases"][case]
        assert row["smoke"]["passed"] and not row["final"]["passed"]
        assert row["final"]["cases"] == 128
        assert not row["final"]["physics_failures"]
        assert len(row["final"]["failed_cases"]) == expected
    with tempfile.TemporaryDirectory() as directory:
        snippet = Path(directory) / "figure.tex"
        subprocess.run(
            [
                sys.executable,
                str(base / "followup_figure.py"),
                "--geos",
                str(geos),
                "--output",
                str(snippet),
            ],
            check=True,
        )
        assert snippet.read_text().strip() in tex
    return records, inputs
