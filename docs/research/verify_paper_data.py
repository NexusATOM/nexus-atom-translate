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
        totals[arm] = {
            "accepted": actual[0],
            "trials": len(group),
            "calls": actual[1],
            "tokens": actual[2],
        }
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
    pilot_root = artifacts / "fv3-mechanism-v1"
    for relative, digest in read(pilot_root / "sha256.json").items():
        path = (pilot_root / relative).resolve()
        assert path.is_relative_to(pilot_root.resolve()) and sha(path) == digest
    pilot = read(pilot_root / "analysis.json")
    assert pilot["completed"] == 8 and pilot["accepted"] == 3
    assert sum(r["calls"] for r in pilot["trials"]) == 28
    assert sum(r["tokens"] for r in pilot["trials"]) == 986000
    assert sum(r["failure_category"] == "probe_contract" for r in pilot["trials"]) == 4
    assert (
        sum(r["failure_category"] == "proposal_contract" for r in pilot["trials"]) == 1
    )
    trace = read(pilot_root / "mechanism-v1-B-team/evidence-history.json")
    assert [a["role"] for a in trace] == [
        "architecture",
        "validation",
        "adversarial",
        "repository",
    ]
    assert [a["evidence"]["probes"]["cases"] for a in trace] == [4, 8, 9, 13]
    assert [len(a["evidence"]["probes"]["failed_cases"]) for a in trace] == [1, 1, 0, 0]
    assert (
        trace[0]["evidence"]["probes"]["failed_cases"]
        == trace[1]["evidence"]["probes"]["failed_cases"]
    )
    assert trace[0]["evidence"]["probes"]["max_absolute_error"] == 0.00797128677368164
    assert all(a["evidence"]["development"]["passed"] for a in trace)
    assert all(not a["evidence"]["probes"]["physics_failures"] for a in trace)
    assert (
        trace[2]["evidence"]["candidate_sha256"]
        == trace[3]["evidence"]["candidate_sha256"]
    )
    final = read(pilot_root / "mechanism-v1-B-team/validation.json")
    assert final["passed"] and final["cases"] == 128
    for text in (
        "1/4 fails numerically",
        "1/8 fails",
        "0/9 fails",
        "0/13 fails",
        "128/128 pass",
        "986,000",
    ):
        assert text in tex
    inputs["fv3-mechanism-v1/sha256.json"] = sha(pilot_root / "sha256.json")
    from verify_followup_data import verify_followups

    followups, followup_inputs = verify_followups(geos, base, tex)
    inputs.update(followup_inputs)
    offline = read(base / "offline-integration-reproduction.json")
    assert offline["schema"] == "atom-translate-preprint-offline-replay-v1"
    assert offline["model_calls"] == 0
    assert offline["counts_as_geos_translation_trial"] is False
    assert (
        offline["orchestration_revision"] == "69623c4e7acaddea2e0f2db56873bf3bd81d621a"
    )
    assert offline["rejected_unexecuted_success_claims"] == 1
    assert offline["completed_resume_unchanged"] is True
    assert offline["execution_status"] == "completed"
    assert offline["candidate_status"] == "validated"
    assert offline["numerical_passed"] is True
    assert offline["maximum_absolute_error"] == 0.0
    inputs["offline-integration-reproduction.json"] = sha(
        base / "offline-integration-reproduction.json"
    )
    summary_spec = importlib.util.spec_from_file_location(
        "summarize_fortran_goal", geos / "examples/research/summarize_fortran_goal.py"
    )
    summary_module = importlib.util.module_from_spec(summary_spec)
    summary_spec.loader.exec_module(summary_module)
    parity_root = artifacts / "ppm-fresh-fortran-precision-20261017c"
    parity = summary_module.summarize(parity_root)
    assert parity == read(geos / "docs/ppm-fresh-fortran-precision-20261017c-metrics.json")
    assert parity["accepted"] and parity["heldout"]["passed"]
    assert parity["heldout"]["cases"] == 1368
    assert parity["physical_inference_calls"] == 7
    assert parity["reported_tokens"] == 254748
    assert parity["minimum_primary_speedup"] >= 1.526
    assert parity["minimum_required_speedup"] == 1.01
    assert all(row["optimized"]["maximum"] < 1 for row in parity["case_rows"] if not row["primary"])
    parity_export = read(parity_root / "summary.json")
    curator = summary_module.verified(
        parity_root, parity_export, "curation/staged-lesson.json"
    )
    assert parity_export["curation"]["status"] == "staged_unapproved"
    assert curator["proposal"]["target_role"] == "generate"
    assert set(curator["proposal"]["evidence_ids"]) == {
        "optimization",
        "numerical_validation",
    }
    for item in curator["evidence"].values():
        assert item["sha256"] == parity_export["artifact_sha256"][item["path"]]
    handoffs = read(geos / "docs/ppm-fresh-fortran-precision-20261017c-handoffs.json")
    assert len(handoffs["events"]) == 14 and handoffs["apl_orchestration"]
    methods = [
        event["executor"]["method"]
        for event in handoffs["events"]
        if event["executor"]["kind"] == "agent"
    ]
    assert methods == [
        "RepositoryAgent.translate",
        "ValidationAgent.review_translation",
        "AdversarialAgent.review_translation",
        "RepositoryAgent.translate",
        "PerformanceAgent.review_translation_performance",
        "AccelerationAgent.optimize_translation",
        "EvidenceCuratorAgent.propose_lesson",
    ]
    assert "ArchitectureAgent" in handoffs["inactive_geos_specialists"]
    assert not any(event["worker"] == "GEOSAgent" for event in handoffs["events"])
    for fragment in ("1.526", "254,748", "449.6", "1,368 held-out", "256$\\times$64"):
        assert fragment in tex
    for fragment in (
        "EvidenceCuratorAgent.propose",
        "Fortran",
        "staged, unapproved lesson",
        "four contributions",
    ):
        assert fragment in tex
    first_root = artifacts / "ppm-fresh-fortran-20261017a"
    first_summary = read(first_root / "summary.json")
    first_failures = []
    for number in (1, 2):
        report = summary_module.verified(
            first_root, first_summary, f"development-{number}/validation.json"
        )
        first_failures.append(len(report["failed_cases"]))
    assert first_failures == [416, 402] and not first_summary["accepted"]
    interrupted = read(artifacts / "ppm-fresh-fortran-precision-20261017b/summary.json")
    assert interrupted["status"] == "driver_failed" and interrupted["consumed_calls"] == 5
    inputs["ppm-fresh-fortran-precision-20261017c/summary.json"] = sha(parity_root / "summary.json")
    inputs["docs/ppm-fresh-fortran-precision-20261017c-metrics.json"] = sha(
        geos / "docs/ppm-fresh-fortran-precision-20261017c-metrics.json"
    )
    inputs["docs/ppm-fresh-fortran-precision-20261017c-handoffs.json"] = sha(
        geos / "docs/ppm-fresh-fortran-precision-20261017c-handoffs.json"
    )
    inputs["ppm-fresh-fortran-precision-20261017c/curation/staged-lesson.json"] = sha(
        parity_root / "curation/staged-lesson.json"
    )
    inputs["ppm-fresh-fortran-20261017a/summary.json"] = sha(first_root / "summary.json")
    inputs["ppm-fresh-fortran-precision-20261017b/summary.json"] = sha(
        artifacts / "ppm-fresh-fortran-precision-20261017b/summary.json"
    )
    record = {
        "manuscript_sha256": sha(base / "paper.tex"),
        "input_sha256": inputs,
        "checks": [
            "28 exact generated-source and hash-checked exports",
            "registered outcomes, calls and tokens",
            "28 outcome symbols and 28 effort-plot coordinates",
            "six paired review replays on both splits",
            "two unchanged delayed candidates; original timeouts retained",
            "controlled arithmetic rejection and archived flux-difference values",
            "eight separate pilot outcomes and exact counterexample-to-repair trace",
            "eight corrected-interface trials and eight compound-defect trials, paired outcomes and source identity",
            "offline state-machine integration replay with zero model calls",
            "failed no-seed PPM trial, interrupted profiler dispatch and outcome-informed Fortran-parity follow-up",
            "hash-bound GEOS role attribution and staged, unapproved curator lesson",
        ],
        "offline_integration": offline,
        "fortran_parity_followup": parity,
        "fortran_parity_predecessors": {
            "failed_development_cases": first_failures,
            "interrupted_calls": interrupted["consumed_calls"],
        },
        "followups": followups,
        "pilot": pilot,
        "totals": totals,
        "trials": rows,
        "scope": "Named data checks only, not a proof of prose completeness or statistical superiority. No new inference.",
    }
    (base / "paper-data-verification.json").write_text(
        json.dumps(record, indent=2) + "\n"
    )
    print(
        "Verified 28 trials, 76 calls, 2,128,983 tokens, six paired replays, three audit sets, the original eight-trial pilot, both eight-trial follow-ups, and the separate Fortran-parity PPM sequence."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geos", type=Path, required=True)
    args = parser.parse_args()
    verify(args.geos, Path(__file__).resolve().parent)
