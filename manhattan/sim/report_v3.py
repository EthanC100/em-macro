"""Route A's development report under simulation pre-registration v3 (draft until adopted).

    python -m manhattan.sim.report_v3 [--out results/manhattan_sim]

Reads the records of route A's plan (``pipeline_v3.plan()``) made by the version 3 code now checked out, and writes
``results/manhattan_sim/v3/REPORT_route_A.md`` and its summary. It reports:

- component **F/E** (SIM_PREREG_v3 §2), the forward test with every family enrolled at freeze and simultaneous
  enrolments sharing γ equally: **V2** (forward FDR, enrolment E-ALL, years 3, 5, 10) where version 1 requires V2
  (every STD and LONG scenario; H08x is held-out) and in D13 and D13null; **V5** where version 1 requires it;
  forward power (M6) reported;
- candidate (ii)'s screening FDR and its enrolment's forward FDR, **reported only** (not decided before set 2).

Intervals and verdict rules are version 1's (``metrics.mean_ci``, ``ratio_ci``, ``_verdict``), called, not copied.
A run below its count is a pilot and decides nothing. Synthetic data only.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from . import criteria as cr
from . import metrics, pipeline, pipeline_v3, run, seeds
from .metrics import Row, col, mean_ci, per_rep_share, ratio_ci
from .report import table

CAMPAIGN_V2 = {"D13", "D13null"}             # V2 required there by SIM_PREREG_v3 §2


def v2_required(scenario: str, size: str) -> bool:
    return scenario in CAMPAIGN_V2 or cr.required("V2", scenario, size)


def rows_for(reps: list[dict], scenario: str, size: str) -> list[Row]:
    R = len(reps)
    pilot = R < run.replications(scenario, size)
    rows: list[Row] = []

    def add(metric, what, est, kind, n, criterion="", limit=None, required=False, upper=True):
        e, lo, hi = est
        thr, verdict = "", "reported"
        if limit is not None:
            thr = ("upper bound ≤ " if upper else "lower bound ≥ ") + f"{limit:g}"
            verdict = metrics._verdict(hi if upper else lo, limit, upper, required, pilot)
        rows.append(Row(metric, what, e, lo, hi, n, kind, criterion if limit is not None else "", thr, required, verdict))

    for y in pipeline.YEAR_CHECKPOINTS:
        add("M2", f"forward FDR, enrolment E-ALL (equal γ split), year {y}", mean_ci(col(reps, f"m2_all_y{y}")), "mean", R,
            "V2", cr.V2_FDR_MAX, v2_required(scenario, size))
    for c in (20, 100):
        add("M5", f"null component wealth ever reaches {c}", mean_ci(per_rep_share(reps, f"m5_{c}_num", "m5_den")), "mean",
            R, "V5", cr.V5_CROSS_MAX[c], cr.required("V5", scenario, size))
    den = col(reps, "m6_fwd_den_all")
    add("M6", "forward power by the end (first-quarter families), enrolment E-ALL",
        ratio_ci(col(reps, "m6_fwd_num_all"), den), "ratio", int(den.sum()))
    years = [y for r in reps for y in r["m6_fwd_years_all"]]
    rows.append(Row("M6", "median years from freeze to formal support, enrolment E-ALL",
                    float(sorted(years)[len(years) // 2]) if years else None, None, None, len(years), "median"))
    last = max(int(k.split("_b")[1]) for k in reps[0] if k.startswith("m1_ii_b"))
    add("M1", f"screening FDR, candidate (ii), batch {last} (reported only before set 2)",
        mean_ci(col(reps, f"m1_ii_b{last}")), "mean", R, "V1", cr.V1_FDR_MAX, False)
    add("M2", "forward FDR, enrolment by candidate (ii), year 10 (reported only)", mean_ci(col(reps, "m2_ii_y10")), "mean",
        R, "V2", cr.V2_FDR_MAX, False)
    rows.append(Row("info", "families enrolled, E-ALL / by candidate (ii) (means)", None, None, None, R, "text",
                    verdict=f"{col(reps, 'fwd_enrolled_all').mean():.1f} / {col(reps, 'fwd_enrolled_ii').mean():.1f}"))
    rows.append(Row("cost", "seconds per replication", float(col(reps, "seconds").mean()), None, None, R, "mean"))
    return rows


def build(out: Path = run.OUT) -> tuple[str, dict]:
    sections, summary, fails, missing = [], {"runs": {}}, [], 0
    complete = True
    for scenario, size in pipeline_v3.plan():
        reps = run.load_reps(scenario, size, seeds.DEVELOPMENT, out, run.code_hash(size, version="v3"), "v3")
        need = run.replications(scenario, size)
        if not reps:
            sections += [f"### {scenario} at {size}", "", f"No records on file (0 of {need}).", ""]
            complete, missing = False, missing + need
            continue
        complete &= len(reps) >= need
        rows = rows_for(reps, scenario, size)
        fails += [f"{scenario} {size}: {r.what}" for r in rows if r.verdict == "FAIL"]
        sections += [f"### {scenario} at {size} ({len(reps)} of {need} replications)", "", table(rows), ""]
        summary["runs"][f"{scenario}_{size}"] = {"replications": len(reps), "rows": [r.as_dict() for r in rows]}
    head = ["# Manhattan simulation, pre-registration v3: route A development report", "",
            f"Written {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC by `python -m manhattan.sim.report_v3`. "
            "**Synthetic data only.**", "",
            f"- Code `{run.code_hash('STD', version='v3')}`; SIM_PREREG_v3 and Protocol v4.0 "
            + ("adopted." if pipeline_v3.adopted() else "**not adopted: nothing here can be decided**."),
            "- " + ("Every run is at its count." if complete else "**Incomplete: verdicts are pilots or missing.**"),
            f"- Required checks failed: {len(fails)}." + ("" if not fails else " " + "; ".join(fails)), ""]
    summary.update(complete=complete, failures=fails, adopted=pipeline_v3.adopted())
    return "\n".join(head + ["## Every run", ""] + sections) + "\n", summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m manhattan.sim.report_v3", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=run.OUT)
    a = ap.parse_args(argv)
    text, summary = build(a.out)
    folder = a.out / "v3"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "REPORT_route_A.md").write_text(text, encoding="utf-8")
    (folder / "summary_route_A.json").write_text(json.dumps(summary, indent=1, default=float) + "\n", encoding="utf-8")
    print(f"wrote {folder / 'REPORT_route_A.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
