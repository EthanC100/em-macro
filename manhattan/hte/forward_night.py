"""One night's HTE panel for a frozen screen member, read only through its forward attempt's window (chat 01's
``VendorEngine(build_night)`` for ``manhattan.ops.hte_forward``; chat 03, 23 December 2026).

    store = forward_night.merged_store(vendor_vintages, ops_vintages, names=...)
    ...                                  # register the member's hte_forward_observation attempt on store.data_hash()
    win = <the attempt's own forward window on store>   # opened by the runner stage (chat 01), never here
    night = forward_night.build_night(win, store, day, started_utc=..., vintages=vendor_vintages, spec=...,
                                      contracts=..., declared=..., series_cutoffs=settlement.source_cutoffs(...))
    night.panel, night.fence_row, night.first_seen_by_row, night.late

**One window, one store.** An attempt declares one evaluation window over one data identity (``access``), so the
vendor marks (the iMac's first-seen captures, ``marketdata.vintages``) and the declared series (``ops.vintages``
captures) go into one ``PitStore`` (``merged_store``, built by each vintage set's own ``pit_store``: a series in two sets is refused). Every read
of the panel (``vendor_panel.build(windows=...)``) and of its declared series (``declared.build(window=...)``) goes
through the attempt's window, so nothing is read outside the registered forward attempt and its one computation. A
multi-domain panel reads its other domains through the same window; ``build_night`` refuses one whose other domains
have a configured reserve window (the attempt's role checks cover its own domain only).

**First seen by row.** ``first_seen_by_row[t]`` is the latest availability day among the latest values known at row
``t`` of every series in the window's store: each vendor mark and each declared input. Built from a store restricted
to the member's own series (``merged_store(names=...)``), it is the day the row's inputs were all first seen; a store
with extra series makes it later, never earlier (conservative). Events (``declared`` events) add their known day.
"""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from datetime import date

import numpy as np

from manhattan.engine import pit


@dataclass(frozen=True)
class NightPanel:
    panel: object                     # hte.vendor_panel.VendorPanel, with declared arrays when a spec was given
    fence_row: int                    # rows the night may mark (panel.fence)
    first_seen_by_row: np.ndarray     # datetime64[D], one per panel row (NaT where nothing was known yet)
    late: tuple = ()                  # roots / declared series whose settlement for the night was not final at start


def merged_store(*vintage_sets, names=None) -> pit.PitStore:
    """One ``PitStore`` holding the series of every vintage set (a ``marketdata.vintages`` set and an
    ``ops.vintages.Vintages``; only ``names`` when given), built by each set's own ``pit_store(store=...)``. A series
    in two sets is refused."""
    seen: set = set()
    for v in vintage_sets:
        mine = set(v.names()) if hasattr(v, "names") else {k[0] for k in v.versions}
        if names is not None:
            mine &= set(names)
        clash = seen & mine
        if clash:
            raise pit.PitError(f"{sorted(clash)[0]}: in two stores")
        seen |= mine
    out = pit.PitStore()
    for v in vintage_sets:
        v.pit_store(store=out, names=names)
    return out


def _first_seen(window, store: pit.PitStore, dates: np.ndarray, extra=None) -> np.ndarray:
    out = np.full(len(dates), np.datetime64("NaT"), dtype="datetime64[D]")
    for name in store.names():
        for t, d in enumerate(dates):
            p, _, a = window.as_of_with_availability(name, d.astype(object))
            if p.size:
                a = a[-1].astype("datetime64[D]")
                if np.isnat(out[t]) or a > out[t]:
                    out[t] = a
    if extra is not None:
        both = np.where(np.isnat(out), extra, np.where(np.isnat(extra), out, np.maximum(out, extra)))
        out = both.astype("datetime64[D]")
    return out


def build_night(window, store: pit.PitStore, night: date, *, started_utc, vintages, spec, contracts: dict,
                declared=None, events=None, calendars: dict | None = None, fence=None,
                series_cutoffs: dict | None = None) -> NightPanel:
    """The member's panel through ``night``, read through ``window`` only. ``vintages``: the vendor
    ``marketdata.vintages`` set (instruments and the decision clock; its data are read through ``window``);
    ``spec``: the member's ``VendorPanelSpec`` (its end is set to ``night``); ``declared``: its
    ``hte.declared.DeclaredSpec`` (``events``: the ``ops.vintages`` EventTable, ledger-derived).

    ``started_utc`` (chat 04's V1, with chat 01): the attempt's actual start, the runner's clock recorded in the
    attempt's subject (ISO 8601 with Z, or an aware datetime). Any included root whose settlement for ``night`` is
    final after it (``hte.settlement.root_cutoff``), or any declared series (``series_cutoffs``: {name: (tz, time)},
    ``settlement.source_cutoffs``) holding a value dated ``night`` released after it, withholds the night: the fence
    is built as if it ended at the previous session (no row reads a value dated ``night``; ``late`` names them).
    Never the previous value."""
    from manhattan.marketdata.fence import default_fence
    from . import declared as DC
    from . import settlement as SE
    from . import vendor_panel as VP
    fence = fence or default_fence()
    started = SE.as_utc(started_utc)
    if started.date() < night:
        raise pit.AccessError(f"started_utc {started:%Y-%m-%dT%H:%MZ} is before the night {night}")
    if not hasattr(window, "as_of_with_availability") or window.data_hash() != store.data_hash():
        raise pit.AccessError("build_night reads through the attempt's window over this store")
    end = getattr(window, "end", None)
    if end is None or end > night:
        # chat 01's requirement (master, 23 December 2026): marks are read as known at the window's end, so a window
        # past the night would let values revised after the night into it
        raise pit.AccessError("build_night needs a window that ends at the night, never after")
    insts = {vintages.instruments[iid] for ds in spec.domains for iid in ds.instruments}
    late = sorted({i.root or i.instrument_id for i in insts if SE.root_cutoff(i, night) > started})
    for name, (tz, at) in sorted((series_cutoffs or {}).items()):
        if name in store.names() and SE.series_cutoff(tz, at, night) > started:
            p, _, a = window.as_of_with_availability(name, night)
            if p.size and a[-1].astype("datetime64[D]") == np.datetime64(night, "D"):
                late.append(name)
    end = night
    if late:
        # the night's settlements are not all final: build as if the panel ended at the previous session, so no row
        # reads a value dated the night (the last return before the night needs the night's settlement)
        prev = [d for d in VP.session_dates(spec.start, night) if d < night]
        if not prev:
            raise pit.AccessError("the night's settlements are not final and there is no earlier session")
        end = prev[-1]
    spec = dataclasses.replace(spec, end=end)
    domains = sorted({vintages.instruments[iid].domain for ds in spec.domains for iid in ds.instruments})
    for d in domains:
        if d != window.domain and isinstance(fence.reserve, dict) and fence.reserve.get(d):
            raise pit.AccessError(f"domain {d} has a reserve window; read it through its own attempt")
    panel = VP.build(vintages, spec, contracts=contracts, caller=window.caller, fence=fence,
                     windows={d: window for d in domains})
    ev_seen = None
    if declared is not None:
        dec = DC.build(panel, store, declared, events=events, caller=window.caller, fence=fence, calendars=calendars,
                       window=window)
        panel = panel.with_declared(dec)
        if events is not None and declared.events:
            ev_seen = _event_seen(panel.dates, declared, events)
    seen = _first_seen(window, store, panel.dates, ev_seen)
    return NightPanel(panel, int(panel.fence), seen, tuple(late))


def _event_seen(dates: np.ndarray, declared, events) -> np.ndarray:
    """Per row, the latest day on which a version of a declared event that is known at that row became known
    (``EventTable.versions``: a later version, such as an ECB pace change, counts from its own day)."""
    out = np.full(len(dates), np.datetime64("NaT"), dtype="datetime64[D]")
    wanted = {(ev[0], ev[1]) for ev in declared.events}
    for (src, typ, _), vs in events.versions.items():
        if (src, typ) not in wanted:
            continue
        days = np.array([np.datetime64(d, "D") for d, _, _ in vs])
        for t, d in enumerate(dates):
            k = days[days <= d.astype("datetime64[D]")]
            if k.size and (np.isnat(out[t]) or k.max() > out[t]):
                out[t] = k.max()
    return out
