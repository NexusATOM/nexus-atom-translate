"""Verify the manuscript's sequential-memory claims from source-free exports."""

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path


def _read(path):
    return json.loads(path.read_text())


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(geos, paper):
    archive = geos / "research_artifacts/sequential-memory-20261103"
    first = _read(archive / "phase1-summary.json")
    second = _read(archive / "phase2-summary.json")
    receipts = [_read(archive / "lessons/curation-run.json"),
                _read(archive / "lessons/phase2-curation-run.json")]
    module_path = geos / "examples/research/analyze_compounding_memory.py"
    spec = importlib.util.spec_from_file_location("compounding_accounting", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    accounting = module.analyze(first, second, receipts)
    assert accounting == _read(archive / "compounding-accounting.json")
    assert (first["registered_trials"], second["registered_trials"]) == (9, 12)
    for summary in (first, second):
        assert summary["completed_trials"] == summary["registered_trials"]
        assert all(row["accepted"] and row["status"] == "terminal" for row in summary["rows"])
        assert all(len([e for e in row["evaluations"] if e["split"] == "heldout" and
                        e["passed"] and e["cases"] == 48]) == 1 for row in summary["rows"])
    assert accounting["memory_vs_neutral_cumulative_call_saving_after_curation"] == -2
    assert accounting["memory_vs_neutral_cumulative_token_saving_after_curation"] == -95057
    assert accounting["phase2_memory_vs_prior_call_saving_after_new_curation"] == 3
    assert accounting["phase2_memory_vs_prior_token_saving_after_new_curation"] == 110654
    tex = paper.read_text()
    for claim in (
        "85 controlled transfer trials across ten GEOS routines",
        "All 21 pilot trials passed held-out checks",
        "88,741 reported tokens",
        "95,057 \\emph{more} reported tokens",
        "110,654 tokens",
        "4, 4, 12 & 692",
        "4, 4, 8 & 542",
    ):
        assert claim in tex, f"Missing or changed manuscript claim: {claim}"
    return {
        "schema": "atom-translate-sequential-paper-verification-v1",
        "trial_counts": [first["registered_trials"], second["registered_trials"]],
        "accepted_trials": 21,
        "source_free_sha256": {
            p.name: _sha(p) for p in (
                archive / "phase1-summary.json", archive / "phase2-summary.json",
                archive / "compounding-accounting.json",
            )
        },
        "paper_sha256": _sha(paper),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geos", type=Path, required=True)
    parser.add_argument("--paper", type=Path, default=Path(__file__).with_name("paper.tex"))
    args = parser.parse_args()
    print(json.dumps(verify(args.geos, args.paper), indent=2))
