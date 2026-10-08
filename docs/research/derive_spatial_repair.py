"""Recompute the spatial figure from retained private numerical observations.

No inference or candidate execution. Raw reference arrays are never exported.
Usage: python derive_spatial_repair.py --experiment /path/to/033374...
"""

import argparse
import hashlib
import json
import math
from pathlib import Path


def derive(experiment: Path) -> dict:
    names = [
        "development-1/reference.json",
        "development-1/cases.json",
        "development-1/observations.json",
        "development-2/observations.json",
    ]
    reference = {
        item["id"]: item["values"]
        for item in json.loads((experiment / names[0]).read_text())
    }
    cases = json.loads((experiment / names[1]).read_text())
    assert len(cases) == len(reference) == 1368
    profiles = []
    for name in names[2:]:
        payload = json.loads((experiment / name).read_text())
        lists = [value for value in payload.values() if isinstance(value, list)]
        assert len(lists) == 1
        observations = {item["id"]: item["candidate"] for item in lists[0]}
        assert set(observations) == set(reference)
        worst = [0.0] * 9
        for case in cases:
            assert case["precision"] in {"float32", "float64"}
            assert case["axis"] in {0, 1}
            tolerance = 2e-12 if case["precision"] == "float64" else 3e-6
            actual, expected = observations[case["id"]], reference[case["id"]]
            assert len(actual) == len(expected)
            for i, row in enumerate(actual):
                assert len(row) == len(expected[i])
                for j, value in enumerate(row):
                    face = i if case["axis"] == 0 else j
                    ratio = abs(value - expected[i][j]) / (
                        tolerance + tolerance * abs(expected[i][j])
                    )
                    assert math.isfinite(ratio)
                    worst[face] = max(worst[face], ratio)
        profiles.append(worst)
    assert max(profiles[0]) > 1 and max(profiles[1]) == 0
    return {
        "study": "fv3-nooa-pilot-v1",
        "trial": "ppm-single-1",
        "aggregation": "Maximum elementwise error/tolerance per reconstructed face across all 1368 development cases, both axes and precisions. Not an additional generation trial.",
        "input_sha256": {
            name: hashlib.sha256((experiment / name).read_bytes()).hexdigest()
            for name in names
        },
        "initial_max_ratio_per_face": profiles[0],
        "repaired_max_ratio_per_face": profiles[1],
        "acceptance_threshold": 1,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", type=Path, required=True)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).with_name("repair-spatial-evidence.json"),
    )
    args = parser.parse_args()
    args.output.write_text(json.dumps(derive(args.experiment), indent=2) + "\n")
