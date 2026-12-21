"""FRED H.10 daily dollar exchange rates (public): the spot FX adapter of the market-data layer.

Input: FRED CSV downloads, one series per file (``fredgraph.csv?id=DEXUSEU`` and the like). The header is
``DATE,<ID>`` in older files and ``observation_date,<ID>`` in newer ones; ``.`` or an empty value is a gap (no row).
Each FRED id maps to one ``fx_spot`` instrument whose price convention the instrument states (``base``/``quote``):
``DEXUSEU`` is USD per EUR (base EUR, quote USD), ``DEXJPUS`` is JPY per USD (base USD, quote JPY). The value is
stored as published, in the instrument's quote, field ``fixing`` (the H.10 noon buying rate in New York).

**Timing.** The Federal Reserve publishes H.10 weekly (Monday afternoon, for the previous week). FRED's DEX series
follow that, so a day's rate is public up to about eight days after it. The source is ``declared_delay`` with a
conservative delay that the owner must state (``h10_source(delay_minutes=...)``, decision 03-D1 for this source).
Without it, the descriptor is valid but not availability-ready, and ``VintageSet`` refuses it. A capture of the
FRED file records ``first_seen``, so a monitored series becomes genuinely first-seen.

**Licence.** H.10 is a public Federal Reserve release. FRED's terms apply to the download. The rates are not
licensed vendor data (``licence="public"``).

Nothing here fetches (``fetch`` refuses). ``manhattan.ops.data.fetch_fred`` is the existing fetcher, run only where
authorized.
"""
from __future__ import annotations

import csv
import io

from ..errors import SchemaError
from ..provenance import SourceDescriptor
from ..schema import Observation, as_date
from .base import Adapter, ParseResult

H10_REFERENCE = "Federal Reserve Statistical Release H.10 (federalreserve.gov/releases/h10/), via FRED"


def h10_source(*, delay_minutes: int | None = None, delay_reference: str = "", owner_approval: str = "",
               grace_minutes: int = 3 * 24 * 60) -> SourceDescriptor:
    return SourceDescriptor(source_id="fred_h10", vendor="Federal Reserve Board via FRED",
                            dataset="H.10 daily noon buying rates in New York", licence="public",
                            redistribution=True, timestamp_semantics="declared_delay",
                            declared_delay_minutes=delay_minutes, delay_reference=delay_reference,
                            owner_approval=owner_approval, grace_minutes=grace_minutes,
                            licence_reference=H10_REFERENCE + "; FRED terms of use (fred.stlouisfed.org)")


class FredH10Adapter(Adapter):
    name, version = "fred_h10_csv", "1"

    def __init__(self, series_map: dict, instruments: dict, source: SourceDescriptor | None = None):
        """``series_map``: FRED id -> instrument id (an ``fx_spot`` instrument whose base/quote match the series)."""
        self.source = source or h10_source()
        for fid, iid in series_map.items():
            inst = instruments.get(iid)
            if inst is None or inst.asset_class != "fx_spot":
                raise SchemaError(f"{fid}: maps to {iid!r}, which is not an fx_spot instrument")
        self.series_map, self.instruments = dict(series_map), instruments

    def parse(self, files, request, retrieved_utc, gate) -> ParseResult:
        out = []
        for name in sorted(files):
            rows = list(csv.reader(io.StringIO(files[name].decode("utf-8-sig"))))
            if not rows or len(rows[0]) != 2 or rows[0][0].strip() not in ("DATE", "observation_date"):
                raise SchemaError(f"{name}: not a FRED single-series CSV")
            fid = rows[0][1].strip()
            iid = self.series_map.get(fid)
            if iid is None:
                raise SchemaError(f"{name}: FRED series {fid!r} is not mapped to an instrument")
            for r in rows[1:]:
                if len(r) != 2:
                    raise SchemaError(f"{name}: a row without exactly two fields")
                d = as_date(r[0].strip(), "date")
                if not gate.admit(iid, d):                      # the fence decides before the value is read
                    continue
                v = r[1].strip()
                if v in ("", "."):
                    continue
                out.append(Observation(instrument_id=iid, contract_id=None, session_date=d, field="fixing",
                                       value=float(v), settlement_status="not_applicable",
                                       first_seen_utc=retrieved_utc, source_id=self.source.source_id))
        return ParseResult(out, notes=[f"{len(files)} FRED file(s); gaps are no rows"])
