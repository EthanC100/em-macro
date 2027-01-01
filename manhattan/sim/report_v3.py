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


def counted(reps: list[dict], need: int, deviations: list, where: str) -> list[dict]:
    """The records a v3 verdict may use (route A review F2, F6): made after adoption, not under a test label, with
    replication numbers 0 to ``need − 1``. Everything else on file is listed as a deviation and never used."""
    keep = [r for r in reps if r["rep"] < need and r.get("adopted") is True and r.get("label") not in run.TEST_LABELS]
    left = len(reps) - len(keep)
    if left:
        deviations.append(f"{where}: {left} records not counted (made before adoption, under a test label, or beyond "
                          f"the count {need})")
    return keep


def guard_line() -> tuple[bool, list[str], str]:
    from . import v3_guard
    bad = v3_guard.problems()
    return (not bad, bad, f"- Adoption record (`{v3_guard.RECORD}`): " + (
        "verifies: every guarded file matches." if not bad else
        "**does not verify: nothing here can be decided.** " + "; ".join(bad[:3])))


def build(out: Path = run.OUT) -> tuple[str, dict]:
    sections, summary, fails, missing = [], {"runs": {}}, [], 0
    complete = True
    deviations: list[str] = []
    for scenario, size in pipeline_v3.plan():
        need = run.replications(scenario, size)
        reps = counted(run.load_reps(scenario, size, seeds.DEVELOPMENT, out, run.code_hash(size, version="v3"), "v3"),
                       need, deviations, f"{scenario} {size}")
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
            f"- Code `{run.code_hash('STD', version='v3')}`.", guard_line()[2],
            "- " + ("Every run is at its count." if complete else "**Incomplete: verdicts are pilots or missing.**"),
            f"- Required checks failed: {len(fails)}." + ("" if not fails else " " + "; ".join(fails)),
            "- Deviations: " + ("none." if not deviations else "; ".join(deviations)), ""]
    ok = guard_line()[0]
    summary.update(complete=complete, failures=fails, adopted=ok, deviations=deviations,
                   all_required_pass=bool(ok and complete and not fails))
    return "\n".join(head + ["## Every run", ""] + sections) + "\n", summary




# ------------------------------------------------------------------ route B (SIM_PREREG_v3 §4, route B)

def rows_spa_b(reps: list[dict], scenario: str) -> list[Row]:
    """D11 and the twins: V3 decided on the one-sided prewhitened hedge-aware test; the 3.0 test on the true hedged
    returns (the oracle) reported beside it."""
    R = len(reps)
    pilot = R < run.replications(scenario, "STD")
    null = col(reps, "n_reserve_null")
    rows = []
    for k, name in (("pw", "prewhitened hedge-aware test (v4.0 C6)"), ("oracle", "3.0 test on the true hedged returns")):
        judged = k == "pw"
        for a in (0.20, 0.05):
            e, lo, hi = mean_ci(per_rep_share(reps, f"{k}_p{a}_num", "n_reserve_null"))
            lim = cr.V3_SIZE_MAX[a]
            rows.append(Row("M3", f"{name}: SPA size at {a}", e, lo, hi, R, "mean", "V3" if judged else "",
                            f"upper bound ≤ {lim:g}" if judged else "", judged,
                            metrics._verdict(hi, lim, True, True, pilot) if judged else "reported"))
        e, lo, hi = ratio_ci(col(reps, f"{k}_p0.001_num"), null)
        rows.append(Row("M3", f"{name}: SPA size at 0.001 (pooled)", e, lo, hi, int(null.sum()), "ratio",
                        "V3" if judged else "", "upper bound ≤ 0.0015" if judged else "", judged,
                        metrics._verdict(hi, cr.V3_SIZE_MAX[0.001], True, True, pilot) if judged else "reported"))
        e, lo, hi = mean_ci(per_rep_share(reps, f"{k}_rw_num", "m3_rw_den"))
        rows.append(Row("M3", f"{name}: Romano-Wolf FWER at 0.05", e, lo, hi, R, "mean", "V3" if judged else "",
                        "upper bound ≤ 0.06" if judged else "", judged,
                        metrics._verdict(hi, cr.V3_FWER_MAX, True, True, pilot) if judged else "reported"))
    rows.append(Row("info", "mean prewhitening coefficient φ⁺", float(col(reps, "mean_phi").mean()), None, None, R, "mean"))
    return rows


def rows_d12(reps: list[dict]) -> list[Row]:
    """D12 (SIM_PREREG_v3 §5): V1, V4 and V3 required; power and the forward test by each enrolment reported,
    E-ALL among them as the comparison arm."""
    R = len(reps)
    pilot = R < run.replications("D12", "CAMP")
    rows = []

    def add(metric, what, est, kind, n, criterion="", limit=None, required=False, upper=True, evaluated=True):
        e, lo, hi = est
        thr = (("upper bound ≤ " if upper else "lower bound ≥ ") + f"{limit:g}") if limit is not None else ""
        verdict = metrics._verdict(hi if upper else lo, limit, upper, required, pilot, evaluated) if limit is not None else "reported"
        rows.append(Row(metric, what, e, lo, hi, n, kind, criterion if limit is not None else "", thr, required, verdict))

    checkpoints = sorted({int(k.split("_b")[1]) for k in reps[0] if k.startswith("m1_i_b")})
    for cand, name in (("i", "candidate (i)"), ("ii", "candidate (ii)")):
        for k in checkpoints:
            add("M1", f"screening FDR, {name}, batch {k}", mean_ci(col(reps, f"m1_{cand}_b{k}")), "mean", R, "V1",
                cr.V1_FDR_MAX, True)
        n_pass = int(col(reps, f"m4_n_{cand}").sum())
        add("M4", f"linked average error, {name} ({n_pass} families passed)", mean_ci(col(reps, f"m4_{cand}")), "mean",
            R, "V4", cr.V4_LINK_MAX, True, evaluated=n_pass >= cr.SMALL_GROUP)
        add("M6", f"screening power, {name}", ratio_ci(col(reps, f"m6_scr_num_{cand}"), col(reps, "m6_scr_den")),
            "ratio", int(col(reps, "m6_scr_den").sum()))
        add("info", f"families passed per replication, {name}", mean_ci(col(reps, f"scr_rej_{cand}_b{checkpoints[-1]}")),
            "mean", R)
    for a in (0.20, 0.05):
        add("M3", f"SPA size at {a} (prewhitened)", mean_ci(per_rep_share(reps, f"m3_p{a}_num", "n_reserve_null")), "mean",
            R, "V3", cr.V3_SIZE_MAX[a], True)
    add("M3", "SPA size at 0.001 (pooled, prewhitened)", ratio_ci(col(reps, "m3_p0.001_num"), col(reps, "n_reserve_null")),
        "ratio", int(col(reps, "n_reserve_null").sum()), "V3", cr.V3_SIZE_MAX[0.001], True)
    add("M3", "Romano-Wolf FWER at 0.05", mean_ci(per_rep_share(reps, "m3_rw_num", "m3_rw_den")), "mean", R, "V3",
        cr.V3_FWER_MAX, True)
    for key, name in (("i", "candidate (i)"), ("ii", "candidate (ii)"), ("all", "E-ALL (comparison arm)")):
        if f"m2_{key}_y10" in reps[0]:
            add("M2", f"forward FDR, enrolment by {name}, year 10", mean_ci(col(reps, f"m2_{key}_y10")), "mean", R,
                "V2", cr.V2_FDR_MAX, False)
            add("M6", f"forward power by the end, enrolment by {name}",
                ratio_ci(col(reps, f"m6_fwd_num_{key}"), col(reps, f"m6_fwd_den_{key}")), "ratio",
                int(col(reps, f"m6_fwd_den_{key}").sum()))
    rows.append(Row("cost", "seconds per replication", float(col(reps, "seconds").mean()), None, None, R, "mean"))
    return rows


def build_b(out: Path = run.OUT) -> tuple[str, dict]:
    sections, summary, fails = [], {"runs": {}}, []
    complete = True
    from . import pipeline_v2
    deviations: list[str] = []
    for scenario, size in pipeline_v3.plan_b():
        need = run.replications(scenario, size)
        reps = counted(run.load_reps(scenario, size, seeds.DEVELOPMENT, out, run.code_hash(size, version="v3b"), "v3b"),
                       need, deviations, f"{scenario} {size}")
        if not reps:
            sections += [f"### {scenario} at {size}", "", f"No records on file (0 of {need}).", ""]
            complete = False
            continue
        complete &= len(reps) >= need
        if scenario in pipeline_v2.TWINS:
            rows = rows_spa_b(reps, scenario)
        elif scenario == "D12":
            rows = rows_d12(reps)
        else:
            rows = metrics.summarise(reps, scenario, size)
            if scenario == "D11":
                rows += rows_spa_b(reps, scenario)
        fails += [f"{scenario} {size}: {r.what}" for r in rows if r.verdict == "FAIL"]
        sections += [f"### {scenario} at {size} ({len(reps)} of {need} replications)", "", table(rows), ""]
        summary["runs"][f"{scenario}_{size}"] = {"replications": len(reps), "rows": [r.as_dict() for r in rows]}
    head = ["# Manhattan simulation, pre-registration v3: route B development report", "",
            f"Written {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC by `python -m manhattan.sim.report_v3 --route-b`. "
            "**Synthetic data only.** The SPA test of record is the one-sided prewhitened test of Protocol v4.0 draft C6.", "",
            f"- Code `{run.code_hash('STD', version='v3b')}`.", guard_line()[2],
            "- " + ("Every run is at its count." if complete else "**Incomplete: verdicts are pilots or missing.**"),
            f"- Required checks failed: {len(fails)}." + ("" if not fails else " " + "; ".join(fails)),
            "- Deviations: " + ("none." if not deviations else "; ".join(deviations)), ""]
    ok = guard_line()[0]
    summary.update(complete=complete, failures=fails, adopted=ok, deviations=deviations,
                   all_required_pass=bool(ok and complete and not fails))
    return "\n".join(head + ["## Every run", ""] + sections) + "\n", summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m manhattan.sim.report_v3", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=run.OUT)
    ap.add_argument("--route-b", action="store_true", help="route B's records (results/manhattan_sim/v3b)")
    a = ap.parse_args(argv)
    text, summary = build_b(a.out) if a.route_b else build(a.out)
    folder = a.out / ("v3b" if a.route_b else "v3")
    name = "REPORT_route_B" if a.route_b else "REPORT_route_A"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.md").write_text(text, encoding="utf-8")
    (folder / f"summary_{name[7:]}.json").write_text(json.dumps(summary, indent=1, default=float) + "\n", encoding="utf-8")
    print(f"wrote {folder / (name + '.md')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
