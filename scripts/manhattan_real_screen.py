#!/usr/bin/env python3
"""The historical real-data screen, end to end, as Ethan runs it on the iMac. One command.

    # the dry run: synthetic vendor-layout snapshots, every step of the real run, nothing licensed
    OPENBLAS_NUM_THREADS=1 python scripts/manhattan_real_screen.py --rehearsal --root ~/manhattan-private/rehearsal \\
        --target 20000 --workers 6

    # the real run (refused until the owner switch is on and an authorization file is given; REAL_DATA.md section 6)
    OPENBLAS_NUM_THREADS=1 python scripts/manhattan_real_screen.py --root ~/manhattan-private/screen-2027-01 \\
        --snapshot ~/data/em-macro-data/norgate/2026-11_futures --retrieved <commit time of that folder> \\
        --snapshot ~/data/em-macro-data/norgate/2026-11_financials --retrieved <commit time of that folder> \\
        --snapshot ~/data/em-macro-data/norgate/2026-12_additions --retrieved <commit time of that folder> \\
        --metadata ~/data/em-macro-data/norgate/2026-11_metadata/metadata.csv \\
        --metadata ~/data/em-macro-data/norgate/2026-12_additions_metadata/metadata.csv \\
        --instruments <reviewed instrument file> --authorization <authorization.json> --target <N> --workers 6

Steps (each timed; the report holds counts, hashes, states and timings, never a value or a return):

    1 preflight     Python and NumPy, BLAS threads, not GitHub Actions, root outside the repository, free disk,
                    the owner switch, the instrument and cost drafts, the git commit of this checkout
    2 snapshot      rehearsal: writes a 30-root synthetic snapshot in the vendor export layout to <root>/snapshot;
                    real: plans from the reviewed instrument file (``reference.norgate_plan``): roots, domains and
                    the Norgate market of each, read from whichever --snapshot folder delivers it
    3 ingest        ``python -m manhattan.marketdata ingest-norgate`` as a subprocess, the command a person would
                    type, into <root>/store (a licensed-capable store outside the repository); real: once per
                    --snapshot folder, with --metadata, all datasets read as one vintage set. Contracts come from
                    Norgate's per-contract metadata for the planned markets (never generated)
    4 panel         ``vendor_panel.build`` through PIT windows; the guard (``realdata.verify_panel``) must accept it
    5 register      the workload (rehearsal: HTE's synthetic families ``workload.build(target)``; real: the families
                    Ethan froze, --bundles: chat 02's converter output, whose manifest carries the panel layout it
                    was converted for and the modules that register its templates); rehearsal: only the panel's
                    domains are registered; submit and freeze in <root>/workspace
    6 screen        the lagged, contract-cost screen in a child process. Rehearsal: the child is killed with SIGKILL
                    once a third of pass A's chunks are done, then the run is resumed, as a crash on the iMac would
                    be; ``reconcile`` must report ``closed`` with no violation
    7 contract      the whole-contract stage on every computed representative, in ``--workers`` processes; each
                    result's hash is recorded
    8 report        <root>/report/report.json and report.md

Nothing here is evidence. In rehearsal mode every number is synthetic. In real mode the screen is exploration
material with evidential weight 0. Its use needs the pre-registration of 03-D7.
"""
from __future__ import annotations

import argparse
import json
import os
import pickle
import shutil
import signal
import subprocess
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

REHEARSAL_START, END = date(2010, 1, 4), date(2019, 12, 31)
# 03-D24 (decided by master under Ethan's delegation, 2026-12-21): H.10 is published weekly on Monday for the previous week, so a day's
# rate is public up to about 8 days later (adapters.fred_h10); the CBRT publishes at 15:30 Istanbul the same day, and
# 960 minutes is 03-D1's end-of-day delay, applied here too.
H10_DELAY_MINUTES, CBRT_DELAY_MINUTES = 8 * 24 * 60, 960
SPOT_DELAY_REFERENCE = "03-D24: H.10 weekly publication (8 days); CBRT 15:30 Istanbul plus 03-D1's 960 minutes"


def _now() -> float:
    return time.perf_counter()


class Report:
    def __init__(self, root: Path, mode: str):
        self.root, self.mode = root, mode
        self.data = {"mode": mode, "started_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                     "steps": {}, "use_restriction": "counts, hashes, states and timings only; no value, no return"}

    def step(self, name, seconds, **kw):
        self.data["steps"][name] = {"seconds": round(seconds, 2), **kw}
        print(json.dumps({"step": name, "seconds": round(seconds, 2), **{k: v for k, v in kw.items()
                                                                        if not isinstance(v, (dict, list))}}),
              flush=True)

    def write(self):
        d = self.root / "report"
        d.mkdir(parents=True, exist_ok=True)
        self.data["finished_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        self.data["total_seconds"] = round(sum(s["seconds"] for s in self.data["steps"].values()), 2)
        (d / "report.json").write_text(json.dumps(self.data, indent=1, default=str) + "\n")
        lines = [f"# HTE real-data screen: {self.mode}", "", f"Started {self.data['started_utc']}, finished "
                 f"{self.data['finished_utc']}; total {self.data['total_seconds']} s.", "",
                 "| step | seconds | facts |", "|---|---|---|"]
        for k, v in self.data["steps"].items():
            facts = "; ".join(f"{a}={b}" for a, b in v.items() if a != "seconds" and not isinstance(b, (dict, list)))
            lines.append(f"| {k} | {v['seconds']} | {facts} |")
        (d / "report.md").write_text("\n".join(lines) + "\n")
        return d


# -- step 1 ---------------------------------------------------------------------------------------------------------

def preflight(a, rep: Report) -> dict:
    import numpy as np
    from manhattan.hte import realdata
    from manhattan.marketdata import reference as REF
    t = _now()
    problems, facts = [], {}
    facts["python"] = sys.version.split()[0]
    facts["numpy"] = np.__version__
    facts["openblas_threads"] = os.environ.get("OPENBLAS_NUM_THREADS")
    if facts["openblas_threads"] != "1":
        problems.append("set OPENBLAS_NUM_THREADS=1 (results are pinned to the numerical environment)")
    if os.environ.get("GITHUB_ACTIONS", "").lower() == "true":
        problems.append("running inside GitHub Actions: licensed data never goes there")
    if realdata._inside_repo(a.root):
        problems.append("--root is inside the repository (hard rule 7)")
        rep.step("1_preflight", _now() - t, problems=problems, **facts)
        raise SystemExit("preflight refused:\n- " + "\n- ".join(problems))      # nothing is created there
    a.root.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(a.root).free / 2 ** 30
    facts["free_disk_gib"] = round(free, 1)
    need = 2 + a.target * 2e3 / 2 ** 30 * 3
    if free < need:
        problems.append(f"free disk {free:.1f} GiB below the {need:.1f} GiB this target needs")
    facts["real_data_enabled"] = realdata.REAL_DATA_ENABLED
    facts["instrument_draft_sha256"] = REF.sha256()
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    facts["commit"], facts["checkout_clean"] = commit, not dirty
    if not a.rehearsal:
        if not realdata.REAL_DATA_ENABLED:
            problems.append("the owner switch is off (realdata.REAL_DATA_ENABLED, 03-D6): real mode refuses")
        problems += real_inputs_problems(a)
    rep.step("1_preflight", _now() - t, problems=problems, **facts)
    if problems:
        raise SystemExit("preflight refused:\n- " + "\n- ".join(problems))
    return facts


def real_inputs_problems(a) -> list:
    """The real-mode inputs, checked before anything is created: one --retrieved per --snapshot, metadata for
    every folder, and the instrument file the owner reviewed (its SHA-256 equals the authorization's)."""
    from manhattan.hte import realdata
    from manhattan.marketdata import reference as REF
    out = []
    if not (a.snapshot and a.instruments and a.authorization):
        return ["real mode needs --snapshot, --instruments and --authorization"]
    if not a.bundles:
        out.append("real mode needs --bundles (the frozen families); HTE's synthetic workload is for rehearsals")
    elif not (Path(a.bundles) / "bundles.json").is_file() or not (Path(a.bundles) / "manifest.json").is_file():
        out.append(f"{a.bundles}: needs bundles.json and manifest.json")
    if len(a.retrieved or []) != len(a.snapshot):
        out.append("give one --retrieved (the commit time that added the folder) per --snapshot, in the same order")
    for s in a.snapshot:
        if not (Path(s) / "manifest.csv").is_file():
            out.append(f"{s}: no manifest.csv (not a Norgate export folder)")
        elif not (Path(s) / "metadata.csv").is_file() and not a.metadata:
            out.append(f"{s}: no metadata.csv and no --metadata file: contracts are never guessed")
    for f in a.metadata or []:
        if not Path(f).is_file():
            out.append(f"--metadata {f}: no such file")
    auth = realdata.RealDataAuthorization(**json.loads(Path(a.authorization).read_text()))
    out += auth.problems()
    if Path(a.instruments).is_file() and REF.sha256(Path(a.instruments)) != auth.instrument_file_sha256:
        out.append("the instrument file's SHA-256 is not the one in the authorization (03-D2: the reviewed file)")
    return out


# -- steps 2-4 ----------------------------------------------------------------------------------------------------

def _instrument_file(roots: dict, insts: dict, path: Path) -> Path:
    rows = []
    for dom, rs in roots.items():
        for r in rs:
            i = insts[f"SYN_{r}"]
            d = i.to_dict()
            d["norgate_market"] = r
            rows.append(d)
    path.write_text(json.dumps(rows, indent=1, default=str))
    return path


def _ingest(a, snap: Path, inst_file: Path, store: Path, retrieved: str, markets=(), metadata=None) -> dict:
    cmd = [sys.executable, "-m", "manhattan.marketdata", "ingest-norgate", "--snapshot", str(snap), "--store",
           str(store), "--instruments", str(inst_file), "--retrieved", retrieved,
           "--delay-minutes", str(600 if a.rehearsal else a.delay_minutes),
           "--delay-reference", "synthetic test assumption" if a.rehearsal else a.delay_reference,
           "--owner-approval", "rehearsal (not an owner decision)" if a.rehearsal else a.owner_approval]
    if markets:
        cmd += ["--markets", ",".join(markets)]
    if metadata is not None:
        cmd += ["--metadata", str(metadata)]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if p.returncode:
        raise SystemExit("ingest failed:\n" + p.stderr[-3000:])
    return json.loads(p.stdout)


def merged_metadata(files, out: Path) -> Path | None:
    """One metadata file from the --metadata files (one per *_metadata export, e.g. November's and the December
    additions'), in the private root. The headers must match; a contract listed twice must have identical rows."""
    import csv
    import io
    files = [Path(f) for f in files or []]
    if not files:
        return None
    if len(files) == 1:
        return files[0]
    header, rows = None, {}
    for f in files:
        rd = csv.DictReader(io.StringIO(f.read_bytes().decode("utf-8-sig")))
        if header is None:
            header = rd.fieldnames
        elif rd.fieldnames != header:
            raise SystemExit(f"--metadata {f}: columns differ from {files[0]}")
        for r in rd:
            k = (r["market"], r["contract"])
            if k in rows and rows[k] != r:
                raise SystemExit(f"--metadata: {k} differs between files")
            rows[k] = r
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=header, lineterminator="\n")
    w.writeheader()
    w.writerows(rows.values())
    out.write_text(buf.getvalue(), encoding="utf-8")
    return out


def real_snapshot_and_ingest(a, rep: Report) -> dict:
    """Real mode (03-D22): roots and domains from the reviewed instrument file, every --snapshot folder ingested
    into one store, contracts from Norgate's per-contract metadata. Counts only in the report."""
    from manhattan.marketdata import reference as REF
    from manhattan.marketdata.adapters.norgate import NorgateExportAdapter
    t = _now()
    plan = REF.norgate_plan(Path(a.instruments), a.snapshot)
    if not plan["instruments"]:
        raise SystemExit("the instrument file plans no instrument that any snapshot delivers")
    inst_file = REF.write_ingest_instruments(plan, a.root / "ingest_instruments.json")
    rep.step("2_plan", _now() - t, instruments=len(plan["instruments"]),
             domains={d: len(v) for d, v in plan["domains"].items()},
             spreads={d: [x[0] for x in v] for d, v in plan["spreads"].items()}, left_out=plan["left_out"],
             markets_by_snapshot=plan["markets_by_snapshot"], instrument_file_sha256=plan["instrument_file_sha256"])
    t = _now()
    store, ids, rows, contracts = a.root / "store", [], 0, {}
    shared = merged_metadata(a.metadata, a.root / "metadata_merged.csv")
    for snap, retrieved in zip(a.snapshot, a.retrieved):
        markets = plan["markets_by_snapshot"][str(Path(snap))]
        if not markets:
            continue
        own = Path(snap) / "metadata.csv"
        meta = own if own.is_file() else shared
        out = _ingest(a, Path(snap), inst_file, store, retrieved, markets, None if own.is_file() else meta)
        ids.append(out["dataset_id"])
        rows += out["rows"]
        wanted = {m: plan["market_map"][m] for m in markets}
        contracts.update(NorgateExportAdapter(wanted, plan["instruments"]).contracts_from_metadata(meta.read_bytes()))
    missing = sorted(iid for iid in plan["instruments"] if not any(c.instrument_id == iid for c in contracts.values()))
    if missing:
        raise SystemExit(f"no contract metadata for {missing}: contracts are never guessed")
    rep.step("3_ingest", _now() - t, datasets=list(ids), rows=rows, contracts=len(contracts))
    ing = {"domains": dict(plan["domains"]), "insts": dict(plan["instruments"]), "contracts": contracts,
           "store": store, "dataset_ids": ids, "start": REHEARSAL_START, "sources": {}, "domain_sources": {},
           "spreads": dict(plan.get("spreads", {}))}
    if a.spot:
        ingest_spot(a, rep, ing)
    return ing


def ingest_spot(a, rep: Report, ing: dict) -> None:
    """Spot FX from the capture folder (``python -m manhattan.marketdata capture-spot``): H.10 pairs and CBRT TRY
    in one ``fx`` domain, each pair read from its own public source."""
    from manhattan.marketdata import reference as REF
    from manhattan.marketdata import spot_capture as SC
    from manhattan.marketdata.store import DatasetStore
    t = _now()
    if "fx" in ing["domains"]:
        raise SystemExit("the instrument file plans fx futures and --spot gives spot pairs: one fx domain only")
    plan = REF.spot_plan(Path(a.instruments))
    if not plan["instruments"]:
        raise SystemExit("--spot: the instrument file has no spot pair with a free fixing")
    srcs = SC.sources(a.h10_delay_minutes, a.cbrt_delay_minutes, a.spot_delay_reference, a.owner_approval)
    res = SC.ingest_capture(Path(a.spot), plan, DatasetStore(ing["store"], allow_licensed=True), srcs)
    h10_id, cbrt_id = srcs["h10"].source_id, srcs["cbrt"].source_id
    ing["dataset_ids"] += res["dataset_ids"]
    ing["insts"].update(plan["instruments"])
    ing["sources"].update(res["sources"])
    ing["domains"]["fx"] = plan["order"]
    ing["domain_sources"]["fx"] = (h10_id if plan["h10"] else cbrt_id,
                                   tuple((iid, cbrt_id) for iid in plan["cbrt"].values()) if plan["h10"] else ())
    rep.step("3b_spot", _now() - t, pairs=len(plan["instruments"]), h10_series=len(plan["h10"]),
             cbrt_currencies=len(plan["cbrt"]), left_out=plan["left_out"], datasets=res["dataset_ids"],
             rows=res["rows"], h10_delay_minutes=a.h10_delay_minutes, cbrt_delay_minutes=a.cbrt_delay_minutes)


def snapshot_and_ingest(a, rep: Report) -> dict:
    if not a.rehearsal:
        return real_snapshot_and_ingest(a, rep)
    from manhattan.marketdata import fixture_panels as FP
    from manhattan.marketdata.adapters import fixture as FX
    t = _now()
    roots = FP.production_roots()
    allr = [r for rs in roots.values() for r in rs]
    insts = FP.instruments(allr)
    contracts = {}
    for r in allr:
        contracts.update(FX.synthetic_contracts(r, f"SYN_{r}", 2009, 2020))
    snap = a.root / "snapshot"
    if not snap.exists():
        files = FX.synthetic_norgate_export(contracts, END, 0, generated_utc=FP.RETRIEVED)
        for rel, data in files.items():
            p = snap / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
    inst_file = _instrument_file(roots, insts, a.root / "instruments.json")
    rep.step("2_snapshot", _now() - t, files=sum(1 for _ in snap.rglob("*") if _.is_file()), roots=len(allr))
    t = _now()
    store = a.root / "store"
    out = _ingest(a, snap, inst_file, store, FP.RETRIEVED.isoformat())
    rep.step("3_ingest", _now() - t, dataset_id=out["dataset_id"], rows=out["rows"], created=out["created"])
    return {"domains": {d: tuple(f"SYN_{r}" for r in rs) for d, rs in roots.items()}, "insts": insts,
            "contracts": contracts, "store": store, "dataset_ids": [out["dataset_id"]], "start": REHEARSAL_START}


def _fixed_months(domain: str, iids, insts) -> tuple:
    """The rates domain's Dec-next-year ZQ column for sep_dots_gap (hte.derived.SEP_FIXED_MONTH), when ZQ is in it."""
    from manhattan.hte import derived as DV
    name, root, month, ahead = DV.SEP_FIXED_MONTH
    zq = [i for i in iids if getattr(insts.get(i), "root", i) == root or i == root]
    return ((name, zq[0], month, ahead),) if domain == "rates" and zq else ()


def build_panel(a, rep: Report, ing: dict):
    from manhattan.hte import realdata
    from manhattan.hte import vendor_panel as VP
    from manhattan.marketdata.adapters.norgate import norgate_source
    from manhattan.marketdata.fence import default_fence
    from manhattan.marketdata.store import DatasetStore
    from manhattan.marketdata.timing import ResearchClock
    from manhattan.marketdata.vintages import VintageSet
    from datetime import time as dtime
    t = _now()
    src = norgate_source(delay_minutes=600 if a.rehearsal else a.delay_minutes,
                         delay_reference="synthetic test assumption" if a.rehearsal else a.delay_reference,
                         owner_approval="rehearsal (not an owner decision)" if a.rehearsal else a.owner_approval)
    st = DatasetStore(ing["store"], allow_licensed=True)
    vs = VintageSet(st, list(ing["dataset_ids"]), ing["insts"], {src.source_id: src, **ing.get("sources", {})},
                    ResearchClock("America/New_York", dtime(17, 0)))
    ds_src, spr = ing.get("domain_sources", {}), ing.get("spreads", {})
    spec = VP.VendorPanelSpec(src.source_id, tuple(VP.DomainSpec(
        d, tuple(iids), *((ds_src[d][0], None, ds_src[d][1]) if d in ds_src else (None, None, ())),
        spreads=tuple(VP.SpreadSpec(nm, legs) for nm, legs in spr.get(d, ())),
        fixed_months=_fixed_months(d, iids, ing["insts"]))
        for d, iids in ing["domains"].items()),
                              ing["start"], END, fixture_seed=0 if a.rehearsal else None)
    panel = VP.build(vs, spec, contracts=ing["contracts"], fence=default_fence())
    with open(a.root / "panel.pkl", "wb") as f:
        pickle.dump(panel, f)
    h = realdata.verify_panel(panel, None if a.rehearsal else _auth(a))
    rep.step("4_panel", _now() - t, data_hash=h, rows=int(panel.dates.size), fence=panel.fence,
             data_class=realdata.data_class(panel), reads=panel.provenance["reads"],
             timing={d: x.as_dict() for d, x in panel.timing.items()},
             rolls={d: int(panel.rolls(d).sum()) for d in panel.domains()},
             cost_template_roots=cost_template_roots(panel))
    return panel


def _auth(a):
    from manhattan.hte import realdata
    return realdata.RealDataAuthorization(**json.loads(Path(a.authorization).read_text()))


def load_panel(root: Path):
    from manhattan.hte import realdata
    with open(root / "panel.pkl", "rb") as f:
        panel = pickle.load(f)                      # our own file in the private root; its hash is re-checked
    if panel.recompute_hash() != panel.data_hash:
        raise SystemExit("the stored panel does not match its data hash")
    return panel


def cost_template_roots(panel) -> list:
    """Roots with no draft cost terms of their own, priced by their domain's template (rehearsal: all)."""
    from manhattan.hte import cost_reference as CR
    by = dict(CR.cost_model()[0].terms)
    return sorted(m.root for metas in panel.meta.values() for m in metas if m.root not in by)


def cost_model(panel):
    """The draft cost sources (03-D8): each fictitious root takes the draft terms of a template root of its domain
    (rates: ZN; commodity: CL; FX futures: ZN, a USD schedule, so fees and prices share a currency). Real mode
    maps real roots to their own terms."""
    from manhattan.execution_realism.costs import CostModel
    from manhattan.hte import cost_reference as CR
    cm, _ = CR.cost_model()
    by = dict(cm.terms)
    tmpl = {"rates": "ZN", "commodity": "CL", "fx": "ZN"}
    terms = []
    for dom, metas in panel.meta.items():
        for m in metas:
            terms.append((m.root, by[tmpl[dom]] if m.root not in by else by[m.root]))
    return CostModel("draft costs mapped to rehearsal roots", tuple(terms))


# -- steps 5-7 ----------------------------------------------------------------------------------------------------

def load_template_modules(bundles_dir) -> list:
    """Import the modules that register the bundles' templates (``manifest.json`` ``template_modules``). Every
    process that evaluates the bundles calls this: the parent, the screen child and each contract worker."""
    import importlib
    if not bundles_dir:
        return []
    man = json.loads((Path(bundles_dir) / "manifest.json").read_text())
    mods = list(man.get("template_modules") or [])
    for m in mods:
        importlib.import_module(m)
    return mods


def read_bundles(bundles_dir, panel) -> tuple[list, dict]:
    """The frozen families (``--bundles``: a folder with ``bundles.json`` and ``manifest.json``, as written by
    chat 02's converter). Refused unless the manifest's ``layout`` (domain -> roots in column order) is exactly the
    panel's: a bundle addresses roots by column, so another layout would trade other markets. Every template must
    be registered (``template_modules``)."""
    from manhattan.hte import registry as R
    from manhattan.hte import templates as TP
    d = Path(bundles_dir)
    man = json.loads((d / "manifest.json").read_text())
    layout = {k: list(v) for k, v in (man.get("layout") or {}).items()}
    have = {k: [m.root for m in metas] for k, metas in panel.meta.items()}
    if not layout:
        raise SystemExit("--bundles: manifest.json has no 'layout' (domain -> roots in column order)")
    if layout != have:
        raise SystemExit(f"--bundles: the bundles were converted for layout {layout}, the panel's is {have}")
    load_template_modules(d)
    rows = json.loads((d / "bundles.json").read_text())
    bundles = [R.Bundle(x["family"], x["hypothesis"], x["spec"]) for x in rows]
    missing = sorted({b.spec["template"] for b in bundles} - set(TP.TEMPLATES))
    if missing:
        raise SystemExit(f"--bundles: templates {missing} are not registered (manifest template_modules)")
    bad = [p for b in bundles for p in R.validate_bundle(b)]
    if bad:
        raise SystemExit(f"--bundles: {len(bad)} invalid records, e.g. {bad[:3]}")
    import hashlib
    return bundles, {"bundles_sha256": hashlib.sha256((d / "bundles.json").read_bytes()).hexdigest(),
                     "manifest_sha256": hashlib.sha256((d / "manifest.json").read_bytes()).hexdigest()}


def attach_declared(a, rep: Report) -> None:
    """The bundles' declared inputs (manifest ``declared_names``, ``needs_activity``, chat 02's converter).
    Rehearsal: deterministic synthetic declared arrays are attached to the panel (``hte.declared.synthetic``,
    inside its data hash), so declared-reading bundles run end to end. Real mode: declared series must come from
    capture-built vintages (``hte.declared.build``), which the real run does not wire yet, so it refuses."""
    import numpy as np
    if not a.bundles:
        return
    man = json.loads((Path(a.bundles) / "manifest.json").read_text())
    names = sorted(set(man.get("declared_names") or []))
    t = _now()
    panel = load_panel(a.root)
    facts = {"declared_names": len(names)}
    if names:
        have = set(panel.declared_names())
        if have:
            missing = sorted(set(names) - have)
            if missing:
                raise SystemExit(f"the panel carries declared arrays without {missing[:5]}: rebuild the panel")
        elif not a.rehearsal:
            raise SystemExit("real mode: these bundles read declared series, and the real run does not yet build "
                             "them from captured vintages (hte.declared.build); remove those bundles or wire it")
        else:
            from manhattan.hte import declared as DC
            panel = panel.with_declared(DC.synthetic(panel, names))
            with open(a.root / "panel.pkl", "wb") as f:
                pickle.dump(panel, f)
            facts["declared"] = "synthetic (rehearsal)"
        facts["data_hash"] = panel.data_hash
    if man.get("needs_activity"):
        doms = sorted(d for d in panel.domains() if np.isfinite(panel.activity(d)["volume"]).any())
        if not doms:
            raise SystemExit("the bundles need volume and open interest, and no panel domain serves them")
        facts["activity_domains"] = doms
    rep.step("4b_declared", _now() - t, **facts)


def register(a, rep: Report) -> None:
    from manhattan.hte import workload as WL
    from manhattan.hte.runner import Workspace
    t = _now()
    panel = load_panel(a.root)
    ws = Workspace(a.root / "workspace")
    reg = ws.registry()
    facts = {"workload": "frozen families (--bundles)" if a.bundles else "HTE synthetic benchmark families"}
    if a.bundles:
        bundles, h = read_bundles(a.bundles, panel)
        facts.update(h)
    if len(reg) == 0:
        if not a.bundles:
            doms = tuple(d for d in WL.D.DOMAINS if d in panel.domains())
            bundles, _ = WL.build(a.target, domains=doms)
        reg.submit(bundles)
        fr = reg.freeze()
        n = fr["n_candidates"]
    else:
        n = len(reg.frozen())
    a.candidates = n
    rep.step("5_register", _now() - t, candidates=n, domains=sorted(panel.domains()), **facts,
             registry_synthetic_flag="HTE's record schema (a workload label inside every HF/HH/HS hash); the data "
                                     "claim is the run identity's data_class")


def _policy():
    from manhattan.hte.policy import Policy
    return Policy(capital=1e6)


def screen_child(a) -> int:
    """The screen itself (run as a child process so that it can be killed and resumed)."""
    from manhattan.hte.runner import Runner, Workspace
    load_template_modules(a.bundles)
    panel = load_panel(a.root)
    r = Runner(Workspace(a.root / "workspace"), panel, _policy(), chunk_size=a.chunk, workers=a.workers,
               contract_costs=cost_model(panel), real_data=None if a.rehearsal else _auth(a))
    out = r.run()
    print(json.dumps({"run_id": out["run_id"], "closed": out.get("closed")}), flush=True)
    return 0


def _completed(ws_log: Path) -> int:
    if not ws_log.exists():
        return 0
    return sum(1 for ln in ws_log.read_text(errors="ignore").splitlines() if '"attempt_completed"' in ln)


def screen(a, rep: Report) -> dict:
    from manhattan.hte.runner import Workspace, reconcile
    child = [sys.executable, str(Path(__file__).resolve()), "--_screen-child", "--root", str(a.root),
             "--workers", str(a.workers), "--chunk", str(a.chunk), "--target", str(a.target)]
    if a.rehearsal:
        child.append("--rehearsal")
    else:
        child += ["--authorization", a.authorization]
    if a.bundles:
        child += ["--bundles", str(a.bundles)]
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1")
    ws = Workspace(a.root / "workspace")
    killed = None
    t = _now()
    if a.rehearsal and not a.no_kill:
        expected_chunks = max(1, getattr(a, "candidates", a.target) // a.chunk)   # the registered count
        p = subprocess.Popen(child, cwd=ROOT, env=env, start_new_session=True, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True)
        while p.poll() is None and _completed(ws.log_path) < max(1, expected_chunks // 3):
            time.sleep(0.5)
        if p.poll() is None:
            os.killpg(p.pid, signal.SIGKILL)                     # the parent and its workers, as a power cut
            p.wait()
            killed = {"after_completed_attempts": _completed(ws.log_path), "signal": "SIGKILL (process group)"}
        rep.step("6a_screen_until_killed", _now() - t, **(killed or {"note": "finished before the kill"}))
        t = _now()
    p = subprocess.run(child, cwd=ROOT, env=env, capture_output=True, text=True)
    if p.returncode:
        raise SystemExit("screen failed:\n" + p.stderr[-4000:])
    out = json.loads(p.stdout.strip().splitlines()[-1])
    rec = reconcile(ws, out["run_id"])
    log = [json.loads(ln) for ln in ws.log_path.read_text().splitlines() if ln.strip()]
    types = {}
    for r in log:
        types[r["type"]] = types.get(r["type"], 0) + 1
    rep.step("6_screen" if not killed else "6b_screen_resumed", _now() - t, run_id=out["run_id"], state=rec["state"],
             violations=len(rec["violations"]), log_records=types,
             attempts_interrupted=types.get("attempt_interrupted", 0),
             accounting="HTE hash-chained attempt log + reconcile; PR #86 bridge dormant (D-10, A-1, A-2 open)")
    if rec["state"] != "closed" or rec["violations"]:
        raise SystemExit(f"reconcile: {rec['state']} with {len(rec['violations'])} violations")
    return out


def screen_stages(a, rep: Report, out: dict) -> dict:
    """Chat 01's stages (a)-(c) over the closed run (``hte.screen_stages``): one Terminal per executable in the
    attempt log. They replace HTE's stage-1 gates as the pre-screen decision; the contract stage runs on the primary
    executables that passed."""
    from manhattan.hte import screen_stages as SS
    from manhattan.hte.runner import Runner, Workspace
    t = _now()
    load_template_modules(a.bundles)
    panel = load_panel(a.root)
    r = Runner(Workspace(a.root / "workspace"), panel, _policy(), contract_costs=cost_model(panel),
               real_data=None if a.rehearsal else _auth(a))
    if r.run_id != out["run_id"]:
        raise SystemExit(f"screen stages: rebuilt run {r.run_id} is not the screened run {out['run_id']}")
    summ = SS.screen(r, out["run_id"])
    rep.step("6c_screen_stages", _now() - t, module="manhattan.screen.stages (chat 01, 6f52767c)",
             census=summ["census"], families_passed=len(summ["families_passed"]),
             passed_primary=len(summ["passed_primary_indices"]), terminals_sha256=summ["terminals_sha256"])
    return summ


def _contract_worker(args):
    root, rehearsal, idxs, bundles = args
    load_template_modules(bundles)
    import hashlib
    from manhattan.hte import contract_stage as CS
    from manhattan.hte.runner import Runner, Workspace
    panel = load_panel(Path(root))
    costs = cost_model(panel)
    r = Runner(Workspace(Path(root) / "workspace"), panel, _policy(), contract_costs=costs, disk_cache=False)
    markets, out = {}, []
    for i in idxs:
        dom = r.view.describe(int(i))["domain"]
        if dom not in markets:
            try:
                markets[dom] = CS.settlement_panel(panel, dom)
            except ValueError:                              # a spot domain: no contracts to execute
                markets[dom] = None
        if markets[dom] is None:
            out.append((int(i), "spot_no_contracts", None, None, 0.0, None))
            continue
        t = time.perf_counter()
        try:
            res = CS.evaluate(r, int(i), markets[dom], costs)
            out.append((int(i), "ok", res.result_hash, res.summary["label"], time.perf_counter() - t,
                        hashlib.sha256(res.window_net.tobytes()).hexdigest()))
        except CS.SpreadNotExecuted:                        # a spread candidate: screen costs (both legs) only
            out.append((int(i), "spread_no_contracts", None, None, 0.0, None))
        except Exception as e:                              # recorded, never hidden
            out.append((int(i), type(e).__name__, None, None, time.perf_counter() - t, None))
    return out


def contract(a, rep: Report, out: dict) -> None:
    import multiprocessing as mp
    import numpy as np
    from manhattan.hte import store
    from manhattan.hte.runner import S3, Workspace
    t = _now()
    ws = Workspace(a.root / "workspace")
    run_dir = ws.run_dir(out["run_id"])
    rec = [json.loads(ln) for ln in ws.log_path.read_text().splitlines() if '"run_closed"' in ln]
    tab = store.read_arrays(run_dir / "results.bin", rec[-1]["payload"]["results_sha256"])
    reps = np.asarray(out["stages"]["passed_primary_indices"], dtype=np.int64) if out.get("stages") else \
        np.flatnonzero(tab["s3"] == S3["computed"])
    if reps.size == 0:
        rep.step("7_contract_stage", _now() - t, representatives=0, note="no primary executable passed stages (a)-(c)")
        return
    if a.contract_limit:
        reps = reps[np.linspace(0, reps.size - 1, min(a.contract_limit, reps.size)).astype(int)]
    parts = [reps[k::a.workers].tolist() for k in range(a.workers)]
    with mp.get_context("fork").Pool(a.workers) as pool:
        res = [x for part in pool.map(_contract_worker, [(str(a.root), a.rehearsal, p, a.bundles) for p in parts]) for x in part]
    res.sort()
    d = a.root / "contract"
    d.mkdir(exist_ok=True)
    (d / "results.json").write_text(json.dumps([{"i": i, "status": s, "result_hash": h, "label": lab,
                                                 "seconds": round(sec, 4), "net_sha256": nh}
                                                for i, s, h, lab, sec, nh in res]) + "\n")
    secs = np.array([x[4] for x in res if x[1] not in ("spot_no_contracts", "spread_no_contracts")] or [0.0])
    status = {}
    for x in res:
        status[x[1]] = status.get(x[1], 0) + 1
    labels = {}
    for x in res:
        if x[3]:
            labels[x[3]] = labels.get(x[3], 0) + 1
    rep.step("7_contract_stage", _now() - t, representatives=int(reps.size), status=status, labels=labels,
             cpu_s_per_candidate_mean=round(float(secs.mean()), 4), workers=a.workers,
             results_sha256=__import__("hashlib").sha256((d / "results.json").read_bytes()).hexdigest(),
             note="not yet in the attempt log (REAL_DATA.md section 10)")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--rehearsal", action="store_true")
    ap.add_argument("--target", type=int, default=20000)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--chunk", type=int, default=256)
    ap.add_argument("--contract-limit", type=int, default=0, help="0: every representative")
    ap.add_argument("--no-kill", action="store_true", help="rehearsal without the kill-and-resume step")
    ap.add_argument("--snapshot", action="append", help="real: a Norgate export folder (repeat for each)")
    ap.add_argument("--retrieved", action="append", help="real: one per --snapshot, in the same order")
    ap.add_argument("--metadata", action="append", help="real: Norgate's per-contract metadata.csv (a *_metadata "
                                                        "snapshot; repeat for each)")
    ap.add_argument("--instruments"), ap.add_argument("--authorization")
    ap.add_argument("--spot", help="real: a spot-FX capture folder (python -m manhattan.marketdata capture-spot); adds "
                                   "the fx domain from H.10 and CBRT fixings")
    ap.add_argument("--h10-delay-minutes", type=int, default=H10_DELAY_MINUTES)
    ap.add_argument("--cbrt-delay-minutes", type=int, default=CBRT_DELAY_MINUTES)
    ap.add_argument("--spot-delay-reference", default=SPOT_DELAY_REFERENCE)
    ap.add_argument("--bundles", help="the frozen families: a folder with bundles.json and manifest.json (required "
                                      "in real mode; optional in a rehearsal)")
    ap.add_argument("--delay-minutes", type=int)
    ap.add_argument("--delay-reference", default=""), ap.add_argument("--owner-approval", default="")
    ap.add_argument("--_screen-child", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    a.root = a.root.expanduser().resolve()
    if a.bundles:
        a.bundles = str(Path(a.bundles).expanduser().resolve())
    if a._screen_child:
        return screen_child(a)
    rep = Report(a.root, "rehearsal" if a.rehearsal else "real")
    t0 = _now()
    preflight(a, rep)
    ing = snapshot_and_ingest(a, rep)
    if not (a.root / "panel.pkl").exists():
        build_panel(a, rep, ing)
    attach_declared(a, rep)
    register(a, rep)
    out = screen(a, rep)
    out["stages"] = screen_stages(a, rep, out)
    contract(a, rep, out)
    rep.data["wall_seconds"] = round(_now() - t0, 1)
    d = rep.write()
    print(json.dumps({"report": str(d / "report.md"), "wall_seconds": rep.data["wall_seconds"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
