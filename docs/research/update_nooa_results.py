"""Insert the complete, verified NOOA pilot table and figure into paper.tex.

Run analyze_nooa_pilot.py first; this script checks its rows against a fresh audit.
No inference or candidate execution occurs. The original study remains unchanged.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--geos", required=True, type=Path)
args = parser.parse_args()
base = Path(__file__).resolve().parent
subprocess.run(
    [sys.executable, str(base / "analyze_nooa_pilot.py"), "--geos", str(args.geos)],
    check=True,
)
data = json.loads((base / "nooa-pilot-analysis.json").read_text())
if data["exported"] != data["registered"] or data["registered"] != 8:
    raise SystemExit("Pilot incomplete: manuscript results not changed")
rows = data["trials"]
by_id = {r["trial_id"]: r for r in rows}
repair = by_id["fv3-nooa-pilot-v1-ppm-single-1"]
assert [d["failed"] for d in repair["development"]] == [216, 0]
assert repair["heldout_cases_passed"] == 1368
assert by_id["fv3-nooa-pilot-v1-ppm-single-2"]["heldout_cases_passed"] == 1368
assert all(r["heldout_cases_passed"] == 14 for r in rows if r["kernel"] == "fillz")
assert by_id["fv3-nooa-pilot-v1-ppm-combined-1"]["failure_category"] == "TimeoutError"
precision_report = json.loads(
    (
        args.geos
        / "research_artifacts/fv3-nooa-pilot-v1/ppm-combined-2/development-1/validation.json"
    ).read_text()
)
assert len(precision_report["failed_cases"]) == 402
assert all("float64" in name for name in precision_report["failed_cases"])
assert precision_report["max_error_by_precision"]["float32"] == 0
assert by_id["fv3-nooa-pilot-v1-ppm-combined-2"]["failure_category"] == "TimeoutError"
lines, accepted, failed = [], [], []
for index, row in enumerate(rows, 1):
    if row["outcome"] == "accepted":
        repaired = any(not d["passed"] for d in row["development"])
        outcome = "Accepted after repair" if repaired else "Accepted"
        accepted.append(f"({index},{row['tokens'] / 1000:.3f})")
    else:
        outcome = row["failure_category"] or "Rejected"
        failed.append(f"({index},{row['tokens'] / 1000:.3f})")
    unknown = r"$^{\dagger}$" if row["unknown_usage_calls"] else ""
    lines.append(
        f"{row['kernel'].upper()} & {row['condition'].capitalize()} {row['repeat']} & {outcome} & {row['calls']} & {row['tokens']:,}{unknown} "
        + r"\\"
    )
single = sum(r["outcome"] == "accepted" for r in rows if r["condition"] == "single")
combined = sum(r["outcome"] == "accepted" for r in rows if r["condition"] == "combined")
text = r"""% BEGIN VERIFIED NOOA RESULTS
\subsection{Repeated NOOA Integration Pilot}
The separately registered NOOA pilot completed all eight trials. ACCEPTED of eight trials satisfied their development and held-out acceptance policies. The single configuration accepted SINGLE of four trials and the combined configuration accepted COMBINED of four (Table~\ref{tab:nooa}). These are observations from two algorithms and two repeats, not estimates of GEOS-wide reliability or evidence of a causal reviewer advantage.

\begin{table*}[t]
\centering\small
\caption{Complete NOOA integration pilot. Repeat labels identify execution blocks, not common model seeds. Reported tokens are input plus output; $\dagger$ marks a trial with unknown usage for an interrupted call.}
\label{tab:nooa}
\begin{tabular}{llllr}
\toprule
Kernel & Configuration/repeat & Terminal outcome & Calls & Reported tokens\\
\midrule
ROWS
\bottomrule
\end{tabular}
\end{table*}

The first single-agent PPM trial failed 216 of 1,368 development cases (Fig.~\ref{fig:spatial-repair}). A second, unedited model proposal reduced that count to zero and passed all 1,368 held-out cases. The second single-agent repeat passed both splits on its first candidate. This contrast illustrates why numerical feedback and repeated generation answer different questions: repair demonstrates correction within a run, whereas repeats expose variation between runs. Both single and combined \code{fillz} repeats passed all 14 development and 14 held-out cases, including the registered mass and nonnegativity criteria.

The first combined PPM trial timed out during its adversarial review. Its initial proposal and completed review are retained, but neither establishes numerical acceptance; the proposed source was not evaluated. The interrupted call has unknown token usage and remains part of the trial's consumed-call count. Additional reasoning therefore creates both an opportunity for critique and an additional failure point under bounded execution.

The second combined PPM trial reached the overall 600-second limit during its repair sequence. Before that timeout, its reviewed proposal failed 402 development cases, all in float64, while matching the float32 reference outputs (Fig.~\ref{fig:precision-gap}). The candidate explicitly rounded coefficients to float32 before conversion to the input dtype. The float64 reference instead compiles with \code{-fdefault-real-8} and \code{-fdefault-double-8}. The registered translation interface requested preservation of float32/64 but omitted those switches, and the specialist review explicitly noted the missing precision policy. This observation identifies a source-versus-build context gap; it does not isolate the causal effect of review, because the pre-review proposal was not numerically evaluated. Effective precision, preprocessing and compiler settings should therefore accompany source identity in future translation contracts.

\begin{figure}[t]
\centering
\begin{tikzpicture}
\begin{axis}[width=\columnwidth,height=4.7cm,ybar,bar width=28pt,
 ymin=0,ymax=470,ytick={0,100,200,300,400},
 ylabel={Failing development cases},xtick={1,2},xticklabels={float32,float64},
 xmin=0.4,xmax=2.6,ymajorgrids=true,nodes near coords]
\addplot[fill=amber,draw=amber] coordinates {(1,0) (2,402)};
\end{axis}
\end{tikzpicture}
\caption{Precision-specific failure in the first evaluated proposal of the second combined PPM trial. Across 1,368 development cases, all 402 failures occur in float64. Numerical evaluation exposes a discrepancy left unresolved by source review; the trial subsequently times out during repair.}
\label{fig:precision-gap}
\end{figure}

Across the pilot, PHYSICAL physical calls reported at least TOKENS tokens; UNKNOWN call(s) have unknown usage. Figure~\ref{fig:nooa-resources} displays each trial separately. Counts exclude implementation and supervising-assistant usage. These observations support explicit accounting of review overhead and failed work, not a billing estimate or kernel-performance result. The earlier direct-runtime study and this NOOA pilot use different interfaces and sequential execution periods; their outcomes cannot isolate the effect of NOOA or establish a controlled improvement in accuracy.

\begin{figure}[t]
\centering
\begin{tikzpicture}
\begin{axis}[width=\columnwidth,height=5.4cm,ybar,bar width=8pt,ymin=0,
 ylabel={Reported tokens (thousands)},
 xtick={1,2,3,4,5,6,7,8},
 xticklabels={F-C1,F-S1,P-C1,P-S1,F-S2,F-C2,P-S2,P-C2},
 x tick label style={rotate=40,anchor=east},
 enlarge x limits=0.1,ymajorgrids=true,
 legend style={at={(0.5,1.02)},anchor=south,legend columns=2,draw=none,font=\scriptsize}]
\addplot[fill=teal,draw=teal,bar shift=0pt] coordinates {ACCEPTEDCOORD};
\addplot[fill=amber,draw=amber,bar shift=0pt] coordinates {FAILEDCOORD};
\legend{Accepted,Failed/rejected}
\end{axis}
\end{tikzpicture}
\caption{NOOA pilot resource use in registered trial order. F: \code{fillz}; P: PPM; S: single; C: combined; numeral: repeat. Bars show observed token totals, with missing interrupted-call usage excluded. Successful numerical acceptance and workflow failure remain distinct outcomes.}
\label{fig:nooa-resources}
\end{figure}
% END VERIFIED NOOA RESULTS
"""
for key, value in [
    ("ACCEPTEDCOORD", " ".join(accepted)),
    ("FAILEDCOORD", " ".join(failed)),
    ("ACCEPTED", data["accepted"]),
    ("SINGLE", single),
    ("COMBINED", combined),
    ("ROWS", "\n".join(lines)),
    ("PHYSICAL", data["physical_calls"]),
    ("TOKENS", f"{data['reported_tokens']:,}"),
    ("UNKNOWN", data["unknown_usage_calls"]),
]:
    text = text.replace(key, str(value))
paper = base / "paper.tex"
source = paper.read_text()
start, end = "% BEGIN VERIFIED NOOA RESULTS", "% END VERIFIED NOOA RESULTS"
if start in source:
    before, rest = source.split(start, 1)
    _, after = rest.split(end, 1)
    source = before + text.rstrip() + after
else:
    marker = r"\section{Discussion}\label{sec:discussion}"
    assert source.count(marker) == 1
    source = source.replace(marker, text + "\n" + marker)
paper.write_text(source)
print("Inserted complete verified pilot results into the existing manuscript")
