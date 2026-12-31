"""Q041: no parametrize value in tests/test_q019_explorer_data_loader.py may become a huge test id.

pytest puts each parametrize value without an explicit id into the test id, and the test id into the
PYTEST_CURRENT_TEST environment variable. Linux refuses to exec a program when one environment string is over
128 KB (MAX_ARG_STRLEN), so a 2.2 MB parametrize value made every git subprocess in that test's fixtures fail with
"OSError: [Errno 7] Argument list too long" (pytest 9.1.1 in the cloud container).

This test imports the module and reads its parametrize marks: it measures the EVALUATED length of each value (the
source text of "1\\n" * 1_100_000 is about 20 characters), runs no subprocess and no test from that file.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "tests/test_q019_explorer_data_loader.py"
LIMIT = 1_000      # characters (or bytes) a value may have when it is its own test id


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.modules.pop(name, None)
    return mod


def _explicit_id(ids, i, value_set) -> str | None:
    """The explicit id pytest would use for the i-th value set, or None when it falls back to the values."""
    if getattr(value_set, "id", None) is not None:          # pytest.param(..., id=...)
        return str(value_set.id)
    if ids is None:
        return None
    if callable(ids):
        return None                                           # a callable id is applied per value: check each value
    ids = list(ids)
    if i < len(ids) and ids[i] is not None:
        return str(ids[i])
    return None


def oversized_params(mod) -> list[str]:
    """Every parametrize value in `mod` that would make a test id over LIMIT characters."""
    bad = []
    for fname, fn in sorted(vars(mod).items()):
        for mark in getattr(fn, "pytestmark", []) or []:
            if mark.name != "parametrize":
                continue
            argvalues = mark.kwargs.get("argvalues", mark.args[1] if len(mark.args) > 1 else [])
            ids = mark.kwargs.get("ids", mark.args[2] if len(mark.args) > 2 else None)
            for i, value_set in enumerate(argvalues):
                values = value_set.values if hasattr(value_set, "values") else value_set
                if not isinstance(values, (tuple, list)):
                    values = (values,)
                explicit = _explicit_id(ids, i, value_set)
                if explicit is not None:
                    if len(explicit) > LIMIT:
                        bad.append(f"{fname}[{i}]: explicit id of {len(explicit)} characters")
                    continue
                for v in values:
                    shown = ids(v) if callable(ids) else None
                    if shown is not None:
                        if len(str(shown)) > LIMIT:
                            bad.append(f"{fname}[{i}]: id from ids() of {len(str(shown))} characters")
                    elif isinstance(v, (str, bytes)) and len(v) > LIMIT:
                        bad.append(f"{fname}[{i}]: {type(v).__name__} value of {len(v):,} without a short id")
    return bad


def test_q041_param_ids_small():
    mod = _load(TARGET, "_q041_target_q019")
    bad = oversized_params(mod)
    assert bad == [], ("parametrize values that become test ids (and PYTEST_CURRENT_TEST) over "
                       f"{LIMIT} characters: {bad}")


def test_q041_checker_flags_a_big_value_and_accepts_short_ids(tmp_path):
    """The checker itself: a big evaluated value is flagged; the same value with a short explicit id is not."""
    src = tmp_path / "fake_q041_module.py"
    src.write_text(
        "import pytest\n"
        "@pytest.mark.parametrize('name, body', [('big', 'x' * 5000), ('ok', 'y')])\n"
        "def test_big(name, body): pass\n"
        "@pytest.mark.parametrize('name, body', [('big', b'x' * 5000)], ids=['big'])\n"
        "def test_with_ids(name, body): pass\n"
        "@pytest.mark.parametrize('body', [pytest.param('z' * 5000, id='big')])\n"
        "def test_with_param_id(body): pass\n")
    bad = oversized_params(_load(src, "_q041_fake"))
    assert len(bad) == 1 and bad[0].startswith("test_big[0]: str value of 5,000"), bad


def test_q041_oversized_table_case_still_covers_the_over_branch():
    """The rebuilt big table must stay over MAX_BYTES['table'] so the 'over' refusal is still exercised."""
    SB = pytest.importorskip("nightshift.explore_sandbox")
    mod = _load(TARGET, "_q041_target_q019_size")
    build = getattr(mod, "_big_table", None)
    assert build is not None, "tests/test_q019_explorer_data_loader.py builds no big table inside the test (_big_table)"
    assert len(build().encode()) > SB.MAX_BYTES["table"]
