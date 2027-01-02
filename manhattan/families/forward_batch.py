"""The first forward-recording batch, chosen by a rule fixed before the first freeze that reads no returns (chat 04's
route-A review, v4.0 C2 / F14; it supersedes 02-D5's hand-picked 15).

    python -m manhattan.families.forward_batch [--n 15]

Rule: a family is eligible when all its sources are served at the freeze, that is when every one of its
hypothesis-universes converts on the panel the freeze uses (``hte_bundles.convert``: data served, roots held, a
template). Eligible families enter in registration order (catalogue batch, then their order in the batch) up to the
batch size. Nothing here reads a return, a result or a statistic: only the census and the served status.
"""
from __future__ import annotations

import argparse

from . import catalogue as C
from . import census as N
from . import hte_bundles as HB

BATCH_SIZE = 15


def eligible(layout: dict = HB.EXPORT_2026_11_LAYOUT, root_map: dict = HB.DRAFT_NORGATE_ROOTS, *,
             density: str = "dense") -> list[str]:
    """Family keys whose every hypothesis-universe converts, in registration order."""
    _, man = HB.convert(HB.LATEST, layout, root_map, density=density)
    ok: dict = {}
    for r in man["rows"]:
        ok[r["key"]] = ok.get(r["key"], True) and r["converted"]
    order = [f["key"] for f in N.merged(C.load(HB.LATEST))["families"]]
    return [k for k in order if ok.get(k)]


def first_batch(n: int = BATCH_SIZE, **kw) -> list[str]:
    return eligible(**kw)[:n]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--n", type=int, default=BATCH_SIZE)
    a = ap.parse_args(argv)
    e = eligible()
    print(f"{len(e)} eligible families; first batch ({a.n}): {', '.join(e[: a.n])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
