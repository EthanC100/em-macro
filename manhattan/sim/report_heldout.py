"""The report of a confirmation run: every held-out run of set ``k`` with its metrics, intervals, thresholds and
verdicts, and the verdict of every component (SIM_PREREG §5, §7, §8; SIM_PREREG_v2 §5).

    python -m manhattan.sim.report_heldout --set 1 [--out results/manhattan_sim]

It reads only records of the held-out code now checked out (``run.code_hash(..., version="heldout")``) on seed
branch ``k``. The rows are the development metrics, called and not copied: ``metrics.summarise`` for STD and LONG
runs (``criteria.required`` already lists where each criterion is required in a held-out scenario) and
``metrics_v2.summarise_spa`` for H12, where V3 is decided on the hedge-aware test. Added here: M10 in H08m and H08x
(V9; reported without a threshold, SIM_PREREG §5), and two summaries:

- **by component**, so the report serves a single gate and a gate split by component alike (owner decision
  01-D6): screening candidate (i) (V1, V4 for (i), and V3, which its inputs need), screening candidate (ii) (V1, V4
  for (ii)), the forward test for each enrolment (V2, V5), and the within-family SPA test (V3);
- **§7 eligibility on the held-out half**: whether each candidate meets V1 and V4 in every held-out run that
  requires them (and V3 for (i)). The development half is in ``SIM_DEV_EVALUATION.md``.

A run below its replication count reads "pilot: not decided", as in the development reports. A criterion "not
evaluated" under the small-groups rule is listed separately; how §7 treats it is owner decision 01-D7. HB held-out
runs are listed as not built until their runner exists. Nothing here runs a replication. Synthetic data only.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from . import criteria as cr
from . import metrics, metrics_v2, pipeline_heldout, run, seeds
from .metrics import Row, col, ratio_ci
from .report import table

COMPONENTS = ("screening, candidate (i)", "screening, candidate (ii)", "forward test, enrolment by candidate (i)",
              "forward test, enrolment by candidate (ii)", "forward test, E-ALL", "within-family SPA test")


def components_of(row: Row) -> list[str]:
    """The components a required row decides."""
    if row.criterion in ("V1", "V4"):           # "candidate (i)" is not a substring of "candidate (ii)"
        return [c for c in COMPONENTS[:2] if c.split(", ")[1] in row.what]
    if row.criterion == "V2" and "E-ALL" in row.what and "equal" in row.what:
        return ["forward test, E-ALL"]
    if row.criterion == "V2":
        return [c for c in COMPONENTS[2:5] if "enrolment by " + c.split(", ")[-1].replace("enrolment by ", "") in row.what]
    if row.criterion == "V5":
        return list(COMPONENTS[2:5])
    if row.criterion == "V3":
        return ["screening, candidate (i)", "within-family SPA test"]
    return []


def rows_for(scenario: str, size: str, reps: list[dict]) -> list[Row]:
    rows = metrics.summarise(reps, scenario, size)
    if scenario == "H12":
        rows = [r for r in rows if r.metric != "M3"] + metrics_v2.summarise_spa(reps, scenario)
    if "m10_den" in reps[0]:
        den = col(reps, "m10_den")
        for key, name in (("i", "candidate (i)"), ("ii", "candidate (ii)"), ("all", "E-ALL")):
            if f"m10_num_{key}" in reps[0]:
                e, lo, hi = ratio_ci(col(reps, f"m10_num_{key}"), den)
                rows.append(Row("M10", f"rare-event null families formally supported by the end, enrolment by {name}",
                                e, lo, hi, int(den.sum()), "ratio", "V9", "", False,
                                "reported (SIM_PREREG §5, V9: no threshold)"))
    return rows


def rows_route_b(scenario: str, size: str, reps: list[dict]) -> list[Row]:
    """Route B's rows on set 2: version 1's rows with the prewhitened SPA as the test of record (its keys are the
    ``m3_`` keys), and in H12 V3 decided on the prewhitened hedge-aware test (``report_v3.rows_spa_b``), the 3.0
    test on the true hedged returns reported beside it."""
    from . import report_v3
    rows = metrics.summarise(reps, scenario, size)
    if scenario == "H12":
        rows = [r for r in rows if r.metric != "M3"] + report_v3.rows_spa_b(reps, scenario)
    else:
        rows.append(Row("info", "mean prewhitening coefficient φ⁺", float(col(reps, "mean_phi").mean()), None, None,
                        len(reps), "mean"))
    if "m10_den" in reps[0]:
        den = col(reps, "m10_den")
        for key, name in (("i", "candidate (i)"), ("ii", "candidate (ii)"), ("all", "E-ALL")):
            if f"m10_num_{key}" in reps[0]:
                e, lo, hi = ratio_ci(col(reps, f"m10_num_{key}"), den)
                rows.append(Row("M10", f"rare-event null families formally supported by the end, enrolment by {name}",
                                e, lo, hi, int(den.sum()), "ratio", "V9", "", False,
                                "reported (SIM_PREREG §5, V9: no threshold)"))
    return rows


def rows_route_a(scenario: str, size: str, reps: list[dict]) -> list[Row]:
    """Route A's rows (``report_v3.rows_for``), with V2 required where version 1 requires it in a held-out scenario
    (every STD and LONG run but H08x), plus M10. Every V2 and V5 row decides the component F/E."""
    from . import report_v3
    rows = report_v3.rows_for(reps, scenario, size)
    for r in rows:
        if r.criterion == "V2" and "E-ALL" in r.what:
            r.required = cr.required("V2", scenario, size)
            if not r.required and r.verdict in ("pass", "FAIL"):
                r.verdict = "reported (" + ("within" if r.verdict == "pass" else "outside") + ")"
    if "m10_den" in reps[0]:
        den = col(reps, "m10_den")
        e, lo, hi = ratio_ci(col(reps, "m10_num_all"), den)
        rows.append(Row("M10", "rare-event null families formally supported by the end, enrolment E-ALL", e, lo, hi,
                        int(den.sum()), "ratio", "V9", "", False, "reported (SIM_PREREG §5, V9: no threshold)"))
    return rows


def _state(verdict: str) -> str:
    if verdict == "pass" or verdict == "FAIL":
        return verdict
    if verdict.startswith("not evaluated"):
        return "not evaluated"
    if verdict.startswith("pilot"):
        return "pilot"
    return "no data"


NOMINAL = {0.22: 0.20, 0.06: 0.05, 0.0015: 0.001, 0.015: 0.01}     # threshold -> nominal level (SIM_PREREG §8.3)


def _counted(reps: list[dict], need: int, deviations: list | None, where: str) -> list[dict]:
    """The records a verdict may use (route A review F2, F6): replication numbers 0 to ``need − 1``, not made under a
    test label. Everything else on file is listed as a deviation, never used."""
    keep = [r for r in reps if r["rep"] < need and r.get("label") not in run.TEST_LABELS]
    if deviations is not None:
        extra = [r["rep"] for r in reps if r["rep"] >= need]
        tests = [r["rep"] for r in reps if r["rep"] < need and r.get("label") in run.TEST_LABELS]
        if extra:
            deviations.append(f"{where}: {len(extra)} replications beyond the count {need} on file "
                              f"(first {min(extra)}), not used")
        if tests:
            deviations.append(f"{where}: {len(tests)} replications made under a test label, not used")
    return keep


def collect(k: int, out: Path = run.OUT, version: str = "heldout", deviations: list | None = None) -> dict:
    """``{(scenario, size): records}`` of set ``k`` for the held-out code now checked out (``version``:
    ``"heldout"``, ``"heldout-a"`` or ``"heldout-b"``). Only replications 0 to count − 1 of seed branch ``k`` count;
    where SIM_PREREG §8.3's pooled re-run exists (branch ``10 + k``, its replications 0 to 3 × count − 1), its
    records are pooled with them (F5). Extra or test records go to ``deviations``."""
    branch, pooled = seeds.confirmation_branch(k), seeds.confirmation_branch(k, pooled_rerun=True)
    found = {}
    for scenario, size in pipeline_heldout.plan():
        if (scenario, size) not in pipeline_heldout.READY:
            continue
        need, code = run.replications(scenario, size), run.code_hash(size, version=version)
        reps = _counted(run.load_reps(scenario, size, branch, out, code, version), need, deviations,
                        f"{scenario} {size} set {k}")
        extra = _counted(run.load_reps(scenario, size, pooled, out, code, version), run.POOLED_FACTOR * need,
                         deviations, f"{scenario} {size} set {k} pooled re-run")
        if extra:
            for r in extra:
                r["pooled_rerun"] = True
            reps = reps + extra
        if reps:
            found[(scenario, size)] = reps
    return found


def _rows(version: str):
    return {"heldout-a": rows_route_a, "heldout-b": rows_route_b}.get(version, rows_for)


def pooled_rerun_eligible(k: int, scenario: str, size: str, version: str, out: Path = run.OUT) -> tuple[bool, str]:
    """SIM_PREREG §8.3: may ``scenario`` at ``size`` of set ``k`` have its one pooled re-run? Only if the original run
    is at its count and some required rate criterion failed with its point estimate above its nominal level and at
    or below its threshold. Returns (eligible, reason)."""
    need = run.replications(scenario, size)
    reps = _counted(run.load_reps(scenario, size, seeds.confirmation_branch(k), out,
                                  run.code_hash(size, version=version), version), need, None, "")
    if len(reps) < need:
        return False, f"the original run has {len(reps)} of its {need} replications"
    for r in _rows(version)(scenario, size, reps):
        if not (r.required and r.verdict == "FAIL" and r.threshold.startswith("upper bound")):
            continue
        limit = float(r.threshold.rsplit(" ", 1)[1])
        nominal = NOMINAL.get(limit)
        if nominal is not None and r.estimate is not None and nominal < r.estimate <= limit:
            return True, f"{r.criterion} {r.what}: estimate {r.estimate:.4f} above {nominal:g}, at or below {limit:g}"
    return False, "no required rate criterion failed with its estimate between its nominal level and its threshold"


def confirmed(tally: dict, complete: bool, adopted: bool) -> dict:
    """SIM_PREREG v3 §3 (route A review F4): a component is **confirmed** on a set only if the pre-registration is
    adopted, every held-out run of the set is at its count, the component has at least one required row, and every
    one of its required rows reads ``pass``. No FAIL, no pilot, no "not evaluated", no "no data", no missing run."""
    return {c: bool(adopted and complete and t.get("pass", 0) > 0 and sum(t.values()) == t.get("pass", 0))
            for c, t in tally.items()}


def build(k: int, out: Path = run.OUT, route_a: bool = False, route_b: bool = False) -> tuple[str, dict]:
    """``route_a``: SIM_PREREG_v3's set 1. Only component F/E is decided (V2 on E-ALL enrolment, V5, V9's M10
    reported); candidate (ii) is reported; nothing of the SPA exists to report. ``route_b``: set 2, every
    component, with the prewhitened SPA of record; its §7 eligibility table is the input of the selection report."""
    if route_a and route_b:
        raise ValueError("a held-out report is of route A or route B, not both")
    version = "heldout-a" if route_a else ("heldout-b" if route_b else "heldout")
    deviations: list[str] = []
    found = collect(k, out, version, deviations)
    tally = {c: Counter() for c in COMPONENTS}
    failures: list[str] = []
    elig = {"i": Counter(), "ii": Counter()}
    sections, summary = [], {"set": k, "code": run.code_hash("STD", version=version), "runs": {}}
    for scenario, size in pipeline_heldout.plan():
        need = cr.REPLICATIONS[size]
        head = f"### {scenario} at {size}"
        if (scenario, size) not in pipeline_heldout.READY:
            sections += [head, "", "Not built: the held-out runner at HB does not exist yet "
                         "(docs/manhattan/CONFIRMATION_RUN_1.md §3).", ""]
            continue
        reps = found.get((scenario, size))
        if not reps:
            sections += [head, "", f"No records on file (0 of {need}).", ""]
            continue
        rows = _rows(version)(scenario, size, reps)
        req = pipeline_heldout.required_criteria(scenario, size)
        sections += [f"{head} ({len(reps)} of {need} replications)", "",
                     f"Criteria required here: {', '.join(req) or 'none'}.", "", table(rows), ""]
        summary["runs"][f"{scenario}_{size}"] = {"replications": len(reps), "rows": [r.as_dict() for r in rows]}
        for r in rows:
            if not r.required:
                continue
            st = _state(r.verdict)
            for c in components_of(r):
                tally[c][st] += 1
                if c.startswith("screening, candidate"):
                    elig["i" if c.endswith("(i)") else "ii"][st] += 1
            if st == "FAIL":
                failures.append(f"| {scenario} | {size} | {r.criterion} | {r.what} | {r.estimate:.4f} | "
                                f"{r.lo:.4f} to {r.hi:.4f} | {r.threshold} |")
    def at_count(v, z):
        n0 = sum(1 for r in v if not r.get("pooled_rerun"))
        n1 = len(v) - n0
        need = cr.REPLICATIONS[z]
        return n0 >= need and n1 in (0, run.POOLED_FACTOR * need)
    complete = len(found) == len(pipeline_heldout.READY) and all(at_count(v, z) for (s, z), v in found.items())
    from . import v3_guard
    v3 = version in ("heldout-a", "heldout-b")
    guard = v3_guard.problems() if v3 else []
    is_adopted = (not guard) if v3 else True
    conf = confirmed(tally, complete, is_adopted)
    L = [f"# Manhattan simulation, confirmation run {k}: held-out report", "",
         f"Written {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC by `python -m manhattan.sim.report_heldout --set {k}`. "
         "**Synthetic data only: nothing in this file is market evidence.**", "",
         f"- Held-out set {k}, seed branch {seeds.confirmation_branch(k)}; held-out code `{summary['code']}`.",
         f"- Runs with records: {len(found)} of the {len(pipeline_heldout.READY)} STD and LONG runs; the "
         f"{len(pipeline_heldout.plan()) - len(pipeline_heldout.READY)} HB runs are not built.",
         "- " + ("Every STD and LONG run is at its pre-registered count." if complete else
                 "**Incomplete: verdicts below are pilots or missing. Nothing is decided until every run is at its count.**"),
         *(["- Adoption record (`" + v3_guard.RECORD + "`): " + ("verifies: every guarded file matches." if is_adopted
            else "**does not verify: nothing in this report can be decided.** " + "; ".join(guard[:3]))] if v3 else []),
         "- Deviations: " + ("none." if not deviations else "; ".join(deviations)),
         "", "## Components", "",
         "| component | pass | FAIL | not evaluated (small groups) | pilot | no data |", "|---|---|---|---|---|---|"]
    for c in COMPONENTS:
        t = tally[c]
        L.append(f"| {c} | {t['pass']} | {t['FAIL']} | {t['not evaluated']} | {t['pilot']} | {t['no data']} |")
    L += ["", "**Confirmed** (SIM_PREREG v3 §3): " + ", ".join(f"{c}: {'yes' if v else 'no'}" for c, v in conf.items()
                                                                if c in ("forward test, E-ALL",) or not route_a),
          "", "A component is confirmed only if every run is at its count and every one of its required rows reads "
          "pass: no FAIL, no pilot, no \"not evaluated\", no \"no data\".", "",
          "## SIM_PREREG §7: eligibility on the held-out half", "",
          "| candidate | required rows | FAIL | not evaluated | pilot |", "|---|---|---|---|---|"]
    for cand in ("i", "ii"):
        t = elig[cand]
        L.append(f"| ({cand}) | {sum(t.values())} | {t['FAIL']} | {t['not evaluated']} | {t['pilot']} |")
    L += ["", "## Failures", ""]
    L += (["| scenario | size | criterion | metric | estimate | 95% interval | threshold |", "|---|---|---|---|---|---|---|"]
          + failures) if failures else ["None."]
    L += ["", "## Every run", ""] + sections
    summary.update(components={c: dict(t) for c, t in tally.items()}, eligibility={c: dict(t) for c, t in elig.items()},
                   complete=complete, failures=len(failures), confirmed=conf, deviations=deviations,
                   adopted=is_adopted, guard_problems=guard)
    return "\n".join(L) + "\n", summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m manhattan.sim.report_heldout", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", type=int, choices=[1, 2, 3], required=True, dest="k")
    ap.add_argument("--out", type=Path, default=run.OUT)
    ap.add_argument("--route-a", action="store_true", help="SIM_PREREG_v3's route A records (set 1, no SPA)")
    ap.add_argument("--route-b", action="store_true", help="SIM_PREREG_v3's route B records (set 2, prewhitened SPA)")
    a = ap.parse_args(argv)
    if a.route_a and a.route_b:
        ap.error("--route-a and --route-b exclude each other")
    text, summary = build(a.k, a.out, a.route_a, a.route_b)
    folder = a.out / "heldout"
    folder.mkdir(parents=True, exist_ok=True)
    tag = "_route_A" if a.route_a else ("_route_B" if a.route_b else "")
    (folder / f"REPORT_set{a.k}{tag}.md").write_text(text, encoding="utf-8")
    (folder / f"summary_set{a.k}{tag}.json").write_text(json.dumps(summary, indent=1, default=float) + "\n", encoding="utf-8")
    print(f"wrote {folder / f'REPORT_set{a.k}{tag}.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
