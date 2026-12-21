"""Synthetic vendor-layout stores for the HTE real-data path (tests and benchmarks only; no licensed byte).

``fixture_store(root, ...)`` writes deliveries in the **real vendor layouts** (the Norgate export layout and the
Databento ``statistics`` CSV layout) for fictitious futures roots, ingests them with the real adapters into a
``DatasetStore`` under ``root`` (a temporary directory, never inside the repository for a licensed-layout source),
and returns what ``manhattan.hte.vendor_panel.build`` needs. Every settlement comes from
``adapters.fixture.synthetic_price`` (seeded SHA-256 numbers), so ``manhattan.hte.realdata.fixture_verified`` can
regenerate it.

The descriptors carry **synthetic test assumptions** for the publication delay (``delay_minutes``), marked as such:
they are not owner decisions and say nothing about any vendor (03-D1 is open).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timezone
from pathlib import Path

from manhattan import roles

from .adapters import fixture as FX
from .adapters.databento import DatabentoStatisticsAdapter, databento_source
from .adapters.norgate import NorgateExportAdapter, norgate_source
from .ingest import ingest
from .schema import Instrument
from .store import DatasetStore
from .timing import ResearchClock
from .vintages import VintageSet

UTC = timezone.utc
RETRIEVED = datetime(2026, 11, 19, 0, 0, tzinfo=UTC)
FENCE = roles.Fence(date(2019, 12, 31), {}, False)                      # main's default: no reserve
CLOCK = ResearchClock("America/New_York", time(17, 0))
ROOTS = {                       # fictitious roots: id, exchange zone, close, currency
    "XA": ("SYN_XA", "America/Chicago", time(13, 30), "USD"),
    "XB": ("SYN_XB", "Europe/Berlin", time(17, 15), "USD"),
    "XC": ("SYN_XC", "America/New_York", time(14, 30), "USD"),
    "XD": ("SYN_XD", "America/Chicago", time(13, 0), "USD"),
    "XE": ("SYN_XE", "Europe/London", time(16, 30), "USD"),
    "XF": ("SYN_XF", "America/Chicago", time(13, 15), "USD"),
}


_ZONES = (("America/Chicago", time(13, 30)), ("America/New_York", time(14, 30)), ("Europe/London", time(16, 30)),
          ("Europe/Berlin", time(17, 15)))


def production_roots(sizes=(("commodity", 12), ("rates", 8), ("fx", 10))) -> dict:
    """HTE domain -> fictitious roots, as many as HTE's synthetic panel has assets (12, 8, 10 by default), with
    closes spread over four zones. Registers them in ``ROOTS``."""
    out = {}
    for dom, k in sizes:
        out[dom] = []
        for i in range(k):
            r = f"X{dom[0].upper()}{i:02d}"
            tz, close = _ZONES[i % len(_ZONES)]
            ROOTS.setdefault(r, (f"SYN_{r}", tz, close, "USD"))
            out[dom].append(r)
    return out


def instruments(roots) -> dict:
    out = {}
    for r in roots:
        iid, tz, close, ccy = ROOTS[r]
        out[iid] = Instrument(iid, "future", "futures_daily", tz, close, ccy, "SYNX", root=r, multiplier=1000.0,
                              tick=0.01)
    return out


@dataclass(frozen=True)
class FixtureStore:
    store: DatasetStore
    vintages: VintageSet
    contracts: dict
    instruments: dict
    source_id: str
    dataset_ids: tuple


def fixture_store(root: Path, roots=("XA", "XB"), *, first_year: int = 2014, last_year: int = 2020,
                  asof: date = date(2019, 12, 31), seed: int = 0, layout: str = "export", delay_minutes: int = 600,
                  revise: dict | None = None, revise_final: dict | None = None, fence=FENCE,
                  clock: ResearchClock = CLOCK, start: date = date(2014, 1, 1)) -> FixtureStore:
    """One delivery per layout. ``layout``: ``export`` (backfilled snapshot, declared delay) or ``statistics``
    (receipt times: a preliminary one minute after the close, the final eleven hours after it).
    ``revise``/``revise_final``: {(contract, date): settle} (a value that is no longer the generator's)."""
    insts = instruments(roots)
    contracts = {}
    for r in roots:
        contracts.update(FX.synthetic_contracts(r, ROOTS[r][0], first_year, last_year))
    st = DatasetStore(Path(root), allow_licensed=True)
    if layout == "export":
        src = norgate_source(delay_minutes=delay_minutes, delay_reference="synthetic test assumption",
                             owner_approval="synthetic test (not an owner decision)")
        files = FX.synthetic_norgate_export(contracts, asof, seed, revise=revise)
        res = ingest(NorgateExportAdapter({r: ROOTS[r][0] for r in roots}, insts, src), files,
                     request={"snapshot": "synthetic"}, retrieved_utc=RETRIEVED, instruments=insts, store=st,
                     fence=fence, caller="session", policy="exclude")
        ids = (res.dataset_id,)
    elif layout == "statistics":
        src = databento_source()
        ids = []
        for r in roots:
            cs = {k: v for k, v in contracts.items() if k.startswith(r + "-")}
            data, symbol_map = FX.synthetic_databento_statistics(cs, insts[ROOTS[r][0]], start, asof, seed,
                                                                 revise_final=revise_final)
            req = {"ts_format": "ns", "price_format": "fixed_1e9", "symbol_map": symbol_map}
            res = ingest(DatabentoStatisticsAdapter(insts, src), {f"{r}.csv": data}, request=req,
                         retrieved_utc=RETRIEVED, instruments=insts, store=st, fence=fence, caller="session",
                         policy="exclude", contracts=cs)
            ids.append(res.dataset_id)
        ids = tuple(ids)
    else:
        raise ValueError("layout is 'export' or 'statistics'")
    vs = VintageSet(st, ids, insts, {src.source_id: src}, clock)
    return FixtureStore(st, vs, contracts, insts, src.source_id, ids)


__all__ = ["fixture_store", "instruments", "production_roots", "FixtureStore", "FENCE", "CLOCK", "RETRIEVED",
           "ROOTS"]


# ---------------------------------------------------------------- synthetic H.10 (FRED layout) spot FX

FX_PAIRS = {            # instrument id: (fictitious FRED id, base, quote)
    "SYN_EURUSD": ("SYNDEXUSEU", "EUR", "USD"),
    "SYN_USDJPY": ("SYNDEXJPUS", "USD", "JPY"),
    "SYN_GBPUSD": ("SYNDEXUSUK", "GBP", "USD"),
}


def fx_instruments(ids=tuple(FX_PAIRS)) -> dict:
    out = {}
    for iid in ids:
        _, b, q = FX_PAIRS[iid]
        out[iid] = Instrument(iid, "fx_spot", "fx_daily", "America/New_York", time(12, 0), q, "SYNFX", base=b,
                              quote=q)
    return out


def synthetic_fx_value(seed: int, iid: str, d: date) -> float:
    """A synthetic fixing: a slow sinusoid around a pair-specific level plus seeded noise, 4 decimals."""
    import math
    level = {"SYN_EURUSD": 1.2, "SYN_USDJPY": 110.0, "SYN_GBPUSD": 1.5}.get(iid, 1.0)
    t = (d - date(2000, 1, 3)).days
    x = 1.0 + 0.08 * math.sin(t / 250.0 + FX._synthetic_fraction(seed, iid) * 6) \
        + 0.01 * (FX._synthetic_fraction(seed, "fx", iid, d) - 0.5)
    return round(level * x, 4)


def synthetic_h10_csv(iid: str, start: date, end: date, seed: int = 0, *, drop=frozenset(),
                      header: str = "observation_date") -> bytes:
    from .schema import session_dates
    fid = FX_PAIRS[iid][0]
    lines = [f"{header},{fid}"]
    for d in session_dates(start, end):
        lines.append(f"{d.isoformat()},{'.' if d in drop else format(synthetic_fx_value(seed, iid, d), '.4f')}")
    return ("\n".join(lines) + "\n").encode()


def fx_fixture_store(root: Path, ids=("SYN_EURUSD", "SYN_USDJPY"), *, start: date = date(2014, 1, 1),
                     asof: date = date(2019, 12, 31), seed: int = 0, delay_minutes: int = 8 * 24 * 60,
                     drop=frozenset(), fence=FENCE, clock: ResearchClock = CLOCK,
                     join: FixtureStore | None = None) -> FixtureStore:
    """H.10-layout spot fixings for fictitious pairs, ingested by the real FRED H.10 adapter (public licence).
    ``join``: a futures fixture store to add them to (one store, one VintageSet over both sources)."""
    from .adapters.fred_h10 import FredH10Adapter, h10_source
    insts = fx_instruments(ids)
    src = h10_source(delay_minutes=delay_minutes, delay_reference="synthetic test assumption",
                     owner_approval="synthetic test (not an owner decision)")
    files = {f"{FX_PAIRS[i][0]}.csv": synthetic_h10_csv(i, start, asof, seed, drop=drop) for i in ids}
    st = join.store if join else DatasetStore(Path(root))
    res = ingest(FredH10Adapter({FX_PAIRS[i][0]: i for i in ids}, insts, src), files, request={"fred": "synthetic"},
                 retrieved_utc=RETRIEVED, instruments=insts, store=st, fence=fence, caller="session",
                 policy="exclude")
    if join is None:
        vs = VintageSet(st, [res.dataset_id], insts, {src.source_id: src}, clock)
        return FixtureStore(st, vs, {}, insts, src.source_id, (res.dataset_id,))
    all_insts = {**join.instruments, **insts}
    ids_ = tuple(join.dataset_ids) + (res.dataset_id,)
    srcs = {**_sources_of(join), src.source_id: src}
    vs = VintageSet(st, ids_, all_insts, srcs, clock)
    return FixtureStore(st, vs, join.contracts, all_insts, join.source_id, ids_)


def _sources_of(fs: FixtureStore) -> dict:
    """The source descriptors a fixture store's datasets were ingested with (read back from their manifests)."""
    from .provenance import SourceDescriptor
    out = {}
    for did in fs.dataset_ids:
        m = fs.store.load(did)["manifest"]
        out[m["source"]["source_id"]] = SourceDescriptor(**m["source"])
    return out


# ---------------------------------------------------------------- split snapshots and a draft-format file (03-D22)

def split_norgate_snapshots(base: Path, folders: dict, *, first_year: int = 2009, last_year: int = 2020,
                            asof: date = date(2019, 12, 31), seed: int = 0) -> dict:
    """The real export's arrangement in synthetic form: one Norgate export folder per group of fictitious roots
    (``folders``: name -> roots, e.g. ``{"futures": ["QA"], "financials": ["QR"]}``), each with its own manifest but
    **no** metadata, and one ``<base>/metadata/metadata.csv`` for every contract, as the real ``*_metadata``
    snapshot is kept. Returns {folder name: path, "metadata": file}."""
    import csv
    import io
    out, meta_rows, header = {}, [], None
    for name, roots in folders.items():
        contracts = {}
        for r in roots:
            contracts.update(FX.synthetic_contracts(r, f"REF_{r}", first_year, last_year))
        files = FX.synthetic_norgate_export(contracts, asof, seed, generated_utc=RETRIEVED)
        rows = list(csv.DictReader(io.StringIO(files.pop("metadata.csv").decode())))
        header = header or list(rows[0])
        meta_rows += rows
        for rel, data in files.items():
            p = Path(base) / name / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        out[name] = Path(base) / name
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=header, lineterminator="\n")
    w.writeheader()
    w.writerows(meta_rows)
    mp = Path(base) / "metadata" / "metadata.csv"
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(buf.getvalue())
    out["metadata"] = mp
    return out


def draft_instrument_file(path: Path, roots: dict, extra=()) -> Path:
    """A file in the instrument draft's format (``reference.load``) for fictitious roots: ``roots`` maps root ->
    hte_domain. ``extra``: further records as given (to test what the plan leaves out)."""
    import json
    recs = [{"id": f"FUT_{r}", "kind": "future", "root": r, "hte_domain": dom, "exchange": "SYNX",
             "currency": "USD", "exchange_tz": "America/Chicago", "session_close": "13:30", "tick": 0.01,
             "multiplier": 1000, "fence_domain": "futures_daily", "fully_verified": True, "verified": {}}
            for r, dom in roots.items()]
    Path(path).write_text(json.dumps({"schema": "synthetic draft-format instrument file",
                                      "instruments": recs + list(extra)}, indent=1))
    return Path(path)


# ---------------------------------------------------------------- spot capture fixtures (03 task: spot FX as a run source)

SPOT_RECORDS = (            # draft-format fx_spot records for fictitious series (no real identifier is fetched)
    {"id": "FX_SYNEURUSD", "kind": "fx_spot", "base": "EUR", "quote": "USD", "fred_series_id": "SYNDEXUSEU",
     "fixing": "H.10 noon buying rate, New York", "session_close": "12:00", "exchange_tz": "America/New_York",
     "fence_domain": "fx_daily", "hte_domain": "fx"},
    {"id": "FX_SYNUSDJPY", "kind": "fx_spot", "base": "USD", "quote": "JPY", "fred_series_id": "SYNDEXJPUS",
     "fixing": "H.10 noon buying rate, New York", "session_close": "12:00", "exchange_tz": "America/New_York",
     "fence_domain": "fx_daily", "hte_domain": "fx"},
    {"id": "FX_SYNUSDTRY", "kind": "fx_spot", "base": "USD", "quote": "TRY", "fred_series_id": None,
     "fixing": "CBRT indicative rate (synthetic)", "session_close": "15:30", "exchange_tz": "Europe/Istanbul",
     "fence_domain": "fx_daily", "hte_domain": "fx"},
    {"id": "FX_SYNUSDPLN", "kind": "fx_spot", "base": "USD", "quote": "PLN", "fred_series_id": None,
     "fixing": "no free fixing in the project", "session_close": None, "exchange_tz": "America/New_York",
     "fence_domain": "fx_daily", "hte_domain": "fx"},
)


def synthetic_spot_fetch(seed: int = 0, *, absent=frozenset(), calls: list | None = None):
    """A fetcher with ``spot_capture.http_fetch``'s contract serving synthetic files in the FRED and CBRT layouts:
    the FRED CSV honours ``cosd``/``coed``; a CBRT day in ``absent`` returns None (no bulletin). ``calls`` records
    every URL asked for."""
    import math
    from urllib.parse import parse_qs, urlparse
    from .adapters.cbrt import synthetic_bulletin
    from .schema import session_dates

    def value(key, d, level):
        t = (d - date(2000, 1, 3)).days
        return round(level * (1 + 0.05 * math.sin(t / 200 + FX._synthetic_fraction(seed, key) * 6)
                              + 0.004 * (FX._synthetic_fraction(seed, key, d) - 0.5)), 4)

    def fetch(url):
        if calls is not None:
            calls.append(url)
        u = urlparse(url)
        if "fredgraph" in u.path:
            q = parse_qs(u.query)
            fid, a, b = q["id"][0], date.fromisoformat(q["cosd"][0]), date.fromisoformat(q["coed"][0])
            level = 110.0 if "JP" in fid else 1.2
            rows = [f"observation_date,{fid}"] + [f"{d.isoformat()},{value(fid, d, level):.4f}"
                                                  for d in session_dates(a, b)]
            return ("\n".join(rows) + "\n").encode()
        d = datetime.strptime(u.path.rsplit("/", 1)[1][:8], "%d%m%Y").date()
        if d in absent:
            return None
        mid = value("TRY", d, 3.0)
        return synthetic_bulletin(d, {"USD": (1, round(mid - 0.005, 4), round(mid + 0.005, 4))})
    return fetch
