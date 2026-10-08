"""Verify and summarize the registered NOOA pilot, retaining missing/failed trials.

Usage: python docs/research/analyze_nooa_pilot.py --geos ../nexus-atom-geos
Writes a derived summary beside this script; never changes trial evidence.
"""

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--geos", type=Path, required=True)
args = parser.parse_args()
manifest = args.geos / "docs/nooa-pilot-registration.json"
envelope = json.loads(manifest.read_text())
evidence = args.geos / "research_artifacts/fv3-nooa-pilot-v1"
module_spec = importlib.util.spec_from_file_location(
    "results_table", args.geos / "examples/research/results_table.py"
)
module = importlib.util.module_from_spec(module_spec)
module_spec.loader.exec_module(module)
rows = module.rows(manifest, evidence)  # Registration, file hashes and acceptance.
summaries = {}
for path in evidence.glob("*/summary.json"):
    summary = json.loads(path.read_text())
    summaries[summary["trial"]["id"]] = (summary, path.parent)
for trial, row in zip(envelope["specification"]["trials"], rows, strict=True):
    row.update(trial_id=trial["id"], repeat=trial["repeat"])
    if trial["id"] not in summaries:
        continue
    summary, directory = summaries[trial["id"]]
    receipts = summary["inference"]
    if len(receipts) != summary["consumed_calls"]:
        raise ValueError("Physical call count differs from retained receipts")
    known_tokens = 0
    unknown = 0
    sources = set()
    for receipt in receipts:
        usage = receipt.get("observed_completion_usage") or receipt.get("usage")
        if usage is None:
            unknown += 1
        else:
            known_tokens += usage["input_tokens"] + usage["output_tokens"]
    if (
        known_tokens != summary["reported_tokens"]
        or unknown != summary["calls_with_unknown_usage"]
    ):
        raise ValueError("Usage totals differ from physical receipts")
    for path in (directory / "responses").glob("*.txt"):
        response = json.loads(path.read_text())
        proposal = response.get("proposal_json")
        if proposal:
            source = json.loads(proposal).get("source")
            if source:
                sources.add(hashlib.sha256(source.encode()).hexdigest())
    developments = []
    for name, digest in summary["artifact_sha256"].items():
        if name.endswith("candidate.py") and digest not in sources:
            raise ValueError("Evaluated source differs from retained model response")
        if name.startswith("development-") and name.endswith("/validation.json"):
            report = json.loads((directory / name).read_text())
            developments.append(
                {
                    "artifact": name,
                    "cases": report["cases"],
                    "failed": len(report["failed_cases"]),
                    "passed": report["passed"],
                }
            )
    row.update(
        unknown_usage_calls=unknown,
        error_type=summary["error_type"],
        error=summary["error"],
        failure_category=(
            "TimeoutError"
            if (summary["error"] or "").startswith("TimeoutError:")
            else summary["error_type"]
        ),
        elapsed_seconds_including_inspection=summary[
            "elapsed_seconds_including_inspection"
        ],
        development=sorted(developments, key=lambda x: x["artifact"]),
    )
record = {
    "registration_sha256": envelope["sha256"],
    "trials": rows,
    "exported": len(summaries),
    "registered": len(rows),
    "accepted": sum(r["outcome"] == "accepted" for r in rows),
    "reported_tokens": sum(r["tokens"] or 0 for r in rows),
    "physical_calls": sum(r["calls"] or 0 for r in rows),
    "unknown_usage_calls": sum(r.get("unknown_usage_calls", 0) for r in rows),
    "interpretation": "Two algorithms, two repeats per configuration. Missing trials are not failures. Tokens exclude unknown interrupted usage; elapsed time is not kernel performance. No pooled comparison with the earlier runtime.",
}
out = Path(__file__).with_name("nooa-pilot-analysis.json")
out.write_text(json.dumps(record, indent=2) + "\n")
print(
    json.dumps(
        {k: v for k, v in record.items() if k not in ("trials", "interpretation")},
        indent=2,
    )
)
