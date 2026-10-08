"""Generate an embedded vector figure from completed, exported study evidence."""

import argparse
import json
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--geos", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
root = args.geos / "research_artifacts"
read = lambda p: json.loads(p.read_text())
analysis = read(root / "fv3-compound-v2/analysis.json")
assert analysis["completed"] == 8
rows = {(r["case"], r["arm"]): r for r in analysis["trials"]}
qualification = read(root / "fv3-compound-v1-starts/qualification.json")["cases"]
pre = []
repair = []
team = []
effort = {"repair": [], "team": []}
for i, case in enumerate("CDEF"):
    pre.append((i, len(qualification[case]["final"]["failed_cases"])))
    for arm, coords in [("repair", repair), ("team", team)]:
        row = rows[case, arm]
        report = root / "fv3-compound-v2" / row["id"] / "validation.json"
        assert report.exists(), (
            "Terminal contract failures need an explicit distinct chart symbol"
        )
        d = read(report)
        assert d["cases"] == 128
        coords.append((i, len(d["failed_cases"])))
        effort[arm].append((i, row["tokens"] / 1000))


def series(coords):
    return " ".join(f"({x},{y})" for x, y in coords)


s = r"""\begin{figure*}[t]
\centering
\begin{tikzpicture}
\begin{axis}[name=compounderrors,width=7.7cm,height=6.0cm,ybar,bar width=9pt,ymin=0,ymax=88,xmin=-.5,xmax=3.5,xtick={0,1,2,3},xticklabels={Mass,Order,Mass+order,Combined},ylabel={Failed reference cases / 128},title={A. Starting defects and final outcomes},nodes near coords,every node near coord/.append style={font=\scriptsize},legend style={at={(.5,-.22)},anchor=north,legend columns=3,font=\scriptsize,draw=none},ymajorgrids=true,tick label style={font=\scriptsize}]
"""
for color, label, coords in [
    ("amber", "Starting source", pre),
    ("teal", "General repair", repair),
    ("purple", "Role team", team),
]:
    s += f"\\addplot[fill={color},draw={color}] coordinates {{{series(coords)}}};\n\\addlegendentry{{{label}}}\n"
s += r"""\end{axis}
\begin{axis}[at={(compounderrors.east)},anchor=west,xshift=1.3cm,width=7.5cm,height=6.0cm,ybar,bar width=13pt,ymin=0,xmin=-.5,xmax=3.5,xtick={0,1,2,3},xticklabels={Mass,Order,Mass+order,Combined},ylabel={Reported tokens (thousands)},title={B. Effort under four-call ceilings},legend style={at={(.5,-.22)},anchor=north,legend columns=2,font=\scriptsize,draw=none},ymajorgrids=true,tick label style={font=\scriptsize}]
"""
for arm, color, label in [
    ("repair", "teal", "General repair"),
    ("team", "purple", "Role team"),
]:
    s += f"\\addplot[fill={color},draw={color}] coordinates {{{series(effort[arm])}}};\n\\addlegendentry{{{label}}}\n"
s += r"""\end{axis}
\end{tikzpicture}
\caption{Prospectively registered repair challenges with controlled, interacting defects. Each pair starts from identical source and uses the same model, tools and four-call ceiling. ``Combined'' adds two arithmetic reassociations to the mass and order defects. The reference split is reused from earlier studies and withheld from inference. All starting mutations pass the existing physical-invariant checks. These are four correlated mutations of one transport implementation, not four new translations or independent GEOS algorithms; defect count is not a validated difficulty scale.}
\label{fig:compound-outcomes}
\end{figure*}
"""
args.output.write_text(s)
