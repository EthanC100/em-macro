"""CBRT indicative exchange rates (public): the TRY spot adapter (02-D14, decided: use the CBRT).

Input: the CBRT's daily bulletin XML, one file per business day. Today's is at ``tcmb.gov.tr/kurlar/today.xml``;
past days are at ``kurlar/YYYYMM/DDMMYYYY.xml`` (that path pattern is in wide public use but UNVERIFIED here). The
layout was checked on 2026-12-21 against the live file:

    <Tarih_Date Tarih="21.12.2026" Date="12/21/2026" Bulten_No="2026/240">
      <Currency CrossOrder="0" Kod="USD" CurrencyCode="USD">
        <Unit>1</Unit> ... <ForexBuying>51.3481</ForexBuying> <ForexSelling>51.4406</ForexSelling> ...

The stored value is the **mid of ForexBuying and ForexSelling**, in TRY per unit of the currency divided by
``Unit``, as field ``fixing`` of an ``fx_spot`` instrument (base = the currency, quote TRY).

**Timing.** The CBRT publishes the indicative rates each business day at 15:30 Turkey time (its data release
calendar). The USD rate averages six hourly interbank snapshots taken from 10:00 to 15:00. The source is
``declared_delay`` from the instrument's 15:30 Europe/Istanbul close, with the owner-delegated assumption
recorded in ``owner_approval``. A bulletin seen later than nominal plus grace is ``late`` (first-seen rules).

**Licence.** A public central-bank publication (``licence="public"``). Nothing here fetches (``fetch`` refuses).
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime

from ..errors import SchemaError
from ..provenance import SourceDescriptor
from ..schema import Observation
from .base import Adapter, ParseResult

CBRT_REFERENCE = ("CBRT indicative exchange rates, daily bulletin XML (tcmb.gov.tr/kurlar); published 15:30 Turkey "
                  "time (CBRT data release calendar)")


def cbrt_source(*, delay_minutes: int | None = None, delay_reference: str = "", owner_approval: str = "",
                grace_minutes: int = 3 * 24 * 60) -> SourceDescriptor:
    return SourceDescriptor(source_id="cbrt_indicative", vendor="Central Bank of the Republic of Turkiye",
                            dataset="indicative exchange rates (daily bulletin)", licence="public", redistribution=True,
                            timestamp_semantics="declared_delay", declared_delay_minutes=delay_minutes,
                            delay_reference=delay_reference, owner_approval=owner_approval,
                            grace_minutes=grace_minutes, licence_reference=CBRT_REFERENCE)


class CbrtAdapter(Adapter):
    name, version = "cbrt_xml", "1"

    def __init__(self, currency_map: dict, instruments: dict, source: SourceDescriptor | None = None):
        """``currency_map``: CBRT currency code (``USD``) -> instrument id of an fx_spot pair quoted in TRY."""
        self.source = source or cbrt_source()
        for code, iid in currency_map.items():
            inst = instruments.get(iid)
            if inst is None or inst.asset_class != "fx_spot" or inst.quote != "TRY" or inst.base != code:
                raise SchemaError(f"{code}: {iid!r} is not an fx_spot {code}/TRY instrument")
        self.currency_map = dict(currency_map)

    def parse(self, files, request, retrieved_utc, gate) -> ParseResult:
        out, seen = [], set()
        for name in sorted(files):
            try:
                root = ET.fromstring(files[name])
            except ET.ParseError as e:
                raise SchemaError(f"{name}: not XML ({e})") from None
            if root.tag != "Tarih_Date" or "Date" not in root.attrib:
                raise SchemaError(f"{name}: not a CBRT bulletin (root Tarih_Date with a Date attribute)")
            d = datetime.strptime(root.attrib["Date"], "%m/%d/%Y").date()
            if d in seen:
                raise SchemaError(f"two bulletins for {d}")
            seen.add(d)
            for cur in root.findall("Currency"):
                code = cur.attrib.get("CurrencyCode")
                iid = self.currency_map.get(code)
                if iid is None or not gate.admit(iid, d):
                    continue
                try:
                    unit = float(cur.findtext("Unit"))
                    buy, sell = float(cur.findtext("ForexBuying")), float(cur.findtext("ForexSelling"))
                except (TypeError, ValueError):
                    continue                                       # an empty rate is no row
                if unit <= 0 or buy <= 0 or sell <= 0 or sell < buy:
                    raise SchemaError(f"{name}: {code} rates are not a valid buying/selling pair")
                out.append(Observation(instrument_id=iid, contract_id=None, session_date=d, field="fixing",
                                       value=round((buy + sell) / 2.0 / unit, 8), settlement_status="not_applicable",
                                       first_seen_utc=retrieved_utc, source_id=self.source.source_id))
        return ParseResult(out, notes=[f"{len(files)} CBRT bulletin(s); value = mid of ForexBuying and ForexSelling"])


def synthetic_bulletin(d, rates: dict, bulletin_no: str = "2019/1") -> bytes:
    """A bulletin in the CBRT layout for tests: ``rates``: code -> (unit, buying, selling)."""
    parts = [f'<Tarih_Date Tarih="{d:%d.%m.%Y}" Date="{d:%m/%d/%Y}" Bulten_No="{bulletin_no}">']
    for k, (code, (unit, b, s)) in enumerate(sorted(rates.items())):
        parts.append(f'<Currency CrossOrder="{k}" Kod="{code}" CurrencyCode="{code}"><Unit>{unit}</Unit>'
                     f"<Isim>-</Isim><CurrencyName>{code}</CurrencyName><ForexBuying>{b}</ForexBuying>"
                     f"<ForexSelling>{s}</ForexSelling><BanknoteBuying/><BanknoteSelling/><CrossRateUSD/>"
                     "<CrossRateOther/></Currency>")
    parts.append("</Tarih_Date>")
    return "".join(parts).encode()
