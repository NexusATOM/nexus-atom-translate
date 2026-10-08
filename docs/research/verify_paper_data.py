"""Check current manuscript numbers and vector plots against immutable exports.

Run with the workspace packages installed: python docs/research/verify_paper_data.py
--geos ../nexus-atom-geos. No inference or numerical re-execution is performed.
The checks cover named data claims, not every sentence of the manuscript.
"""

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def verify(geos, base):
    module_spec = importlib.util.spec_from_file_location(
        "analyze_comparison", geos / "examples/research/analyze_comparison.py"
    )
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    artifacts = geos / "research_artifacts"
    studies = [
        ("fv3-role-comparison-v2", "role-comparison-v2-registration.json"),
        ("fv3-complexity-v1", "complexity-v1-registration.json"),
    ]
    analyses, inputs = [], {}
    for name, manifest in studies:
        registration = geos / "docs" / manifest
        analysis = module.analyze(registration, artifacts / name)
        assert analysis == read(artifacts / name / "analysis.json")
        analyses.append(analysis)
        inputs[f"{name}/analysis.json"] = sha(artifacts / name / "analysis.json")
        inputs[f"docs/{manifest}"] = sha(registration)
    rows = [row for analysis in analyses for row in analysis["trials"]]
    assert len(rows) == 28 and sum(r["accepted"] for r in rows) == 24
    assert sum(r["consumed_calls"] for r in rows) == 76
    assert sum(r["reported_tokens"] for r in rows) == 2128983
    assert sum(r["outcome"] == "supervision_timeout" for r in rows) == 2
    arms = ["one-shot", "single-repair", "self-review", "multi-agent"]
    tasks = ["fillz", "ppm", "pert_ppm", "fill_gfs", "fv_tp_2d"]
    totals = {}
    for arm, expected in zip(
        arms, [(3, 7, 190555), (7, 9, 265961), (7, 28, 755827), (7, 32, 916640)]
    ):
        group = [r for r in rows if r["condition"] == arm]
        actual = (
            sum(r["accepted"] for r in group),
            sum(r["consumed_calls"] for r in group),
            sum(r["reported_tokens"] for r in group),
        )
        assert actual == expected
        totals[arm] = dict(
            accepted=actual[0], trials=len(group), calls=actual[1], tokens=actual[2]
        )
    assert sum(a["primary"]["ties"] for a in analyses) == 7
    assert all(
        a["primary"]["team_wins"] == a["primary"]["team_losses"] == 0 for a in analyses
    )
    tex = (base / "paper.tex").read_text()
    labels = {
        "accepted": "P",
        "supervision_timeout": "S",
        "heldout_rejection": "N",
        "candidate_execution_failure": "C",
    }
    for r in rows:
        x, y = arms.index(r["condition"]), 4 - tasks.index(r["kernel"])
        if r["kernel"] in ("ppm", "fillz"):
            x += -0.14 if r["repeat"] == 1 else 0.14
        assert f"at (axis cs:{x},{y})" + "{" + labels[r["outcome"]] + "};" in tex
    for i, arm in enumerate(arms):
        coords = []
        for r in rows:
            if r["condition"] != arm:
                continue
            y = 4 - tasks.index(r["kernel"]) + (1.5 - i) * 0.16
            if r["kernel"] in ("ppm", "fillz"):
                y += -0.045 if r["repeat"] == 1 else 0.045
            coords.append(f"({r['reported_tokens'] / 1000},{y})")
        assert "coordinates {" + " ".join(coords) + "};" in tex
    for name in [
        "fv3-review-effect-audit",
        "fv3-delayed-inspection-audits",
        "fv3-transport-arithmetic-audit",
    ]:
        root = artifacts / name
        for relative, digest in read(root / "sha256.json").items():
            path = (root / relative).resolve()
            assert path.is_relative_to(root.resolve()) and sha(path) == digest
        inputs[name + "/sha256.json"] = sha(root / "sha256.json")
    review = read(artifacts / "fv3-review-effect-audit/summary.json")
    assert len(review["results"]) == 6
    assert all(r["before"] and r["after"] for r in review["results"])
    for r in review["results"]:
        audit = read(artifacts / "fv3-review-effect-audit" / r["trial"] / "audit.json")
        for version in audit["versions"].values():
            assert all(
                version["reports"][split]["passed"]
                for split in ("development", "heldout")
            )
    for kernel in ("ppm", "fillz"):
        delayed = read(artifacts / "fv3-delayed-inspection-audits" / (kernel + ".json"))
        assert not delayed["original_accepted"]
        assert delayed["development"]["passed"] and delayed["heldout"]["passed"]
    arithmetic = read(artifacts / "fv3-transport-arithmetic-audit/audit.json")[
        "reports"
    ]
    for split, failures in [("development", 2), ("heldout", 6)]:
        assert arithmetic["control"][split]["passed"]
        mutant = arithmetic["factored"][split]
        assert mutant["cases"] == 128 and len(mutant["failed_cases"]) == failures
        assert not mutant["physics_failures"]
    flux = read(artifacts / "fv3-transport-arithmetic-audit/flux-difference.json")
    assert flux["maximum_absolute_flux_difference"] == 0.002237170934677124
    assert flux["difference_in_global_scalar_increment"] == 0
    for k, key in enumerate(("initial_scalar", "delta_x_flux", "delta_y_flux")):
        for i, row in enumerate(flux[key]):
            for j, value in enumerate(row):
                color = (
                    f"teal!{max(0, min(100, round((value - 0.1) / 0.9 * 100)))}!white"
                    if k == 0
                    else ("red" if value > 0 else "blue")
                    + f"!{min(100, round(abs(value) / flux['maximum_absolute_flux_difference'] * 100))}!white"
                )
                assert f"\\fill[{color}] ({i},{j}) rectangle ({i + 1},{j + 1});" in tex
    record = dict(
        manuscript_sha256=sha(base / "paper.tex"),
        input_sha256=inputs,
        checks=[
            "28 exact generated-source and hash-checked exports",
            "registered outcomes, calls and tokens",
            "28 outcome symbols and 28 effort-plot coordinates",
            "six paired review replays on both splits",
            "two unchanged delayed candidates; original timeouts retained",
            "controlled arithmetic rejection and all flux figure cells",
        ],
        totals=totals,
        trials=rows,
        scope="Named data checks only, not a proof of prose completeness or statistical superiority. No new inference.",
    )
    (base / "paper-data-verification.json").write_text(
        json.dumps(record, indent=2) + "\n"
    )
    print(
        "Verified 28 trials, 76 calls, 2,128,983 tokens, six paired replays and three audit sets."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geos", type=Path, required=True)
    args = parser.parse_args()
    verify(args.geos, Path(__file__).resolve().parent)
