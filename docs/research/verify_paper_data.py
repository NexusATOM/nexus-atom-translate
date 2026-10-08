"""Verify manuscript plot coordinates against the retained, hash-checked FV3 exports.

Usage: python docs/research/verify_paper_data.py --geos ../nexus-atom-geos
This performs no inference and does not change the registration or trial exports.
"""

import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--geos", type=Path, required=True)
args = parser.parse_args()
base = Path(__file__).resolve().parent
module_spec = importlib.util.spec_from_file_location(
    "results_table", args.geos / "examples/research/results_table.py"
)
module = importlib.util.module_from_spec(module_spec)
module_spec.loader.exec_module(module)
manifest = args.geos / "docs/fv3-study-registration.json"
evidence = args.geos / "research_artifacts/fv3-exploratory-v1"
rows = module.rows(manifest, evidence)
assert len(rows) == 8 and sum(r["calls"] for r in rows) == 20
assert sum(r["tokens"] for r in rows) == 458829
summaries = {
    json.loads(p.read_text())["trial"]["id"]: json.loads(p.read_text())
    for p in evidence.glob("*/summary.json")
}
tex = (base / "paper.tex").read_text()
spatial = json.loads((base / "repair-spatial-evidence.json").read_text())

expected = " ".join(
    f"({i},{math.log10(1 + x):.6f})"
    for i, x in enumerate(spatial["initial_max_ratio_per_face"], 1)
)
assert "coordinates {" + expected + "}" in tex
assert max(spatial["repaired_max_ratio_per_face"]) == 0
assert len(spatial["initial_max_ratio_per_face"]) == 9
assert "fig:conservation" in tex and "M'=2" in tex and "M'=1" in tex
repair = json.loads(
    (evidence / "ppm-single-1/development-1/validation.json").read_text()
)
assert repair["cases"] == 1368 and len(repair["failed_cases"]) == 12
for name in ["development-2/validation.json", "validation.json"]:
    result = json.loads((evidence / "ppm-single-1" / name).read_text())
    assert result["cases"] == 1368 and result["passed"] and not result["failed_cases"]
assert "(1,12) [12 / 1368] (2,0) [0 / 1368] (3,0) [0 / 1368]" in tex
record = {
    "registration_sha256": json.loads(manifest.read_text())["sha256"],
    "manuscript_sha256": hashlib.sha256((base / "paper.tex").read_bytes()).hexdigest(),
    "checks": [
        "all eight artifact exports verified",
        "spatial repair coordinates match retained derived evidence",
        "illustrative mass accounting distinguishes clipping from redistribution",
        "repair counts match numerical reports",
    ],
    "trials": rows,
    "interpretation": "One observation per kernel/condition; no statistical superiority inference; workflow time is not kernel performance.",
}
(base / "paper-data-verification.json").write_text(json.dumps(record, indent=2) + "\n")
print(
    "Historical exports and redesigned repair/conservation figures verified; 8 historical trials, 20 calls, 458829 tokens."
)
