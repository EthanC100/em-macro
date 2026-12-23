"""``hte_forward.load_frozen``: chat 02's hte_members.json resolved against a synthetic frozen HTE registry view,
failing closed on every mismatch (count, digest, census and candidates digests, view root, describe)."""
from __future__ import annotations

import hashlib
import json

import pytest

from manhattan.hte import fixtures as X
from manhattan.hte import log as L
from manhattan.hte import registry as R
from manhattan.ops import hte_forward as HF

INDICES = (0, 5, 17, 119)


@pytest.fixture
def frozen(tmp_path):
    reg = R.Registry(tmp_path / "registry", L.AttemptLog(tmp_path / "attempts.jsonl"))
    reg.submit(X.small_bundles())
    reg.freeze()
    view = reg.frozen()
    return reg, view


def write(tmp_path, fv, *, rows=None, **over):
    rows = rows if rows is not None else [
        {"id": f"XB-{i:04d}", "family": "AF-1", "key": "B1-F01", "universe": "U", "hypothesis": "AH-1",
         "describe": {**fv.describe(i), "view": fv.root, "index": i}, "sources": ["synthetic"]}
        for i in INDICES]
    ids = sorted(r["id"] for r in rows)
    doc = {"members": rows, "n_enrolled": len(rows), "members_sha256": hashlib.sha256("\n".join(ids).encode()).hexdigest(),
           "view": fv.root, "candidates_sha256": "c" * 64, "census_executables_sha256": "e" * 64, **over}
    p = tmp_path / "AB-0008" / "hte_members.json"
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(doc))
    return p


def test_members_resolve_in_their_frozen_view(tmp_path, frozen):
    reg, view = frozen
    out = HF.load_frozen(write(tmp_path, view), reg, census_executables_sha256="e" * 64,
                         candidates_sha256="c" * 64)
    assert [f.index for f in out] == list(INDICES) and all(f.view.root == view.root for f in out)
    assert out[1].member.describe == view.describe(5) and out[1].member.sources == ("synthetic",)


@pytest.mark.parametrize("case,match", [
    ("count", "count or digest"), ("digest", "count or digest"), ("census", "census"),
    ("candidates", "candidates"), ("root", "does not resolve"), ("describe", "describe is not"),
    ("index", "view or index"), ("duplicate", "twice")])
def test_every_mismatch_refuses(tmp_path, frozen, case, match):
    reg, view = frozen
    kw = dict(census_executables_sha256="e" * 64, candidates_sha256="c" * 64)
    if case == "count":
        p = write(tmp_path, view, n_enrolled=99)
    elif case == "digest":
        p = write(tmp_path, view, members_sha256="0" * 64)
    elif case == "census":
        p, kw["census_executables_sha256"] = write(tmp_path, view), "f" * 64
    elif case == "candidates":
        p, kw["candidates_sha256"] = write(tmp_path, view), "f" * 64
    elif case == "root":
        p = write(tmp_path, view, view="ab" * 32)
    else:
        rows = [{"id": f"XB-{i:04d}", "family": "AF-1",
                 "describe": {**view.describe(i), "view": view.root, "index": i}, "sources": ["synthetic"]}
                for i in INDICES]
        if case == "describe":
            rows[1]["describe"]["params"] = {**rows[1]["describe"]["params"], "x": 1}
        elif case == "index":
            rows[2]["describe"]["index"] = 10_000
        else:
            rows.append(dict(rows[0]))
        p = write(tmp_path, view, rows=rows)
    with pytest.raises(HF.NightRefused, match=match):
        HF.load_frozen(p, reg, **kw)
