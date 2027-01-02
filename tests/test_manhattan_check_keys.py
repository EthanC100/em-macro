"""scripts/manhattan_check_keys.py with every service mocked: OK, MISSING, REJECTED and UNREACHABLE verdicts, the
unlock counts from chat 02's per-source counts, and no key ever printed."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("check_keys", Path(__file__).parents[1] / "scripts" /
                                              "manhattan_check_keys.py")
K = importlib.util.module_from_spec(SPEC)
sys.modules["check_keys"] = K                       # dataclasses resolve the module through sys.modules
SPEC.loader.exec_module(K)

SECRET = "sekrit-123"


def _service(good=True):
    calls = []

    def get(url, headers=None):
        calls.append((url, headers or {}))
        if "bcentral" in url:
            return 200, json.dumps({"Codigo": 0 if good else -5}).encode()
        if "nass" in url:
            return (200, b'{"count": 12}') if good else (401, b"unauthorized")
        if "inegi" in url:
            return (200, b'{"Series": []}') if good else (400, b"error")
        return (200, b"{}") if good else (403, b"forbidden")
    return get, calls


ALL = {e: SECRET for k in K.KEYS for e in k.env}


def test_all_keys_ok_and_counts_come_from_chat02(capsys):
    get, calls = _service()
    assert K.main(env=ALL, get=get) == 0
    out = capsys.readouterr().out
    assert SECRET not in out
    assert "EIA       OK        24,768 (eia_wpsr 17,280 + eia_storage 7,488)" in out
    assert "NASS      OK        11,136" in out and "usda_esr 8,160" in out and "usda_ams 5,568" in out
    assert "cpi_yoy:CL" in out and "rate_diff_2y:MX" in out
    assert len(calls) == len(K.KEYS)
    fas = [h for u, h in calls if "fas.usda" in u][0]
    assert fas == {"API_KEY": SECRET}                                         # FAS takes the key as a header


def test_missing_keys_are_allowed_and_rejected_ones_fail(capsys):
    get, calls = _service(good=False)
    env = {"EIA_API_KEY": SECRET, "BCCH_USER": "u"}                           # BCCh needs both variables
    assert K.main(env=env, get=get) == 1
    out = capsys.readouterr().out
    assert "EIA       REJECTED" in out and "FRED      MISSING" in out
    assert "set BCCH_PASS" in out and SECRET not in out
    assert len(calls) == 1                                                     # no call without a key
    get_ok, _ = _service()
    assert K.main(env={}, get=get_ok) == 0                                    # all optional


def test_an_unreachable_service_is_reported(capsys):
    def get(url, headers=None):
        raise OSError("timed out")
    assert K.main(env={"AMS_API_KEY": SECRET}, get=get) == 1
    out = capsys.readouterr().out
    assert "AMS       UNREACHABLE" in out and SECRET not in out


def test_every_free_keys_entry_is_checked():
    doc = (Path(__file__).parents[1] / "docs" / "manhattan" / "hte" / "ETHAN_FREE_KEYS.md").read_text()
    for k in K.KEYS:
        for e in k.env:
            assert e in doc, f"{e} is not documented in ETHAN_FREE_KEYS.md"
