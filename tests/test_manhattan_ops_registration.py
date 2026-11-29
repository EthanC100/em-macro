"""R04 / N2 finding 1: the pull request that sets the registration time must be the one that froze the batch.

Synthetic batches in local git repositories; no network, no real pull request.
"""
from __future__ import annotations

import json
import subprocess
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path

import pytest

import manhattan_attempt_fixtures as F
from manhattan.generate import parse_reply
from manhattan.ops import freeze_pr, mockgen
from manhattan.ops import registration as REG
from manhattan.ops import runner as R
from manhattan.ops import store as ST
from manhattan.ops import timing as TM

ROOT = Path(__file__).resolve().parents[1]
ID = ["-c", "user.name=synthetic", "-c", "user.email=synthetic@invalid", "-c", "commit.gpgsign=false"]


def git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *ID, *a], check=True, capture_output=True, text=True).stdout.strip()


def prepare(out_root: Path, number: int, n_families: int = 2):
    req = mockgen.blind_request(n_families=n_families, max_hypotheses=1, domains=("syn_daily",))
    fams, hyps = parse_reply(mockgen.mock_reply(req, n=n_families), "blind")
    return freeze_pr.prepare(number, fams, hyps, out_root=out_root, code_version="c" * 40,
                             protocol_path=ROOT / "docs/manhattan/PROTOCOL_v3.md", generator_model="mock",
                             template_hash=req.template_hash, fence={})


@pytest.fixture
def repo(tmp_path):
    b = tmp_path / "batches"
    prepare(b, 1)
    pr1 = REG.synthetic_freeze_merge(b, 1, merged_at="2026-11-13T15:00:00Z", pr_number=7)
    return b, pr1


def bind(b, n, pr, **kw):
    kw.setdefault("head", None)
    kw.setdefault("repository", "synthetic/em-macro")
    return REG.bind(b, n, pr, **kw)


def test_the_freeze_merge_binds_and_records_immutable_identities(repo):
    b, pr = repo
    x = bind(b, 1, pr)
    r = x.record
    assert x.merge_commit == pr["merge_commit_sha"] and x.merged == TM.parse_time("2026-11-13T15:00:00Z")
    assert r["pull_request"] == 7 and r["base_ref"] == "main" and r["batch_path"] == "AB-0001"
    assert r["batch_tree"] == git(b, "rev-parse", f"{pr['merge_commit_sha']}:AB-0001")
    assert r["manifest_blob"] == git(b, "hash-object", "AB-0001/manifest.json")
    assert r["merge_parent"] == git(b, "rev-parse", f"{pr['merge_commit_sha']}^1")


def test_an_earlier_unrelated_pull_request_cannot_set_the_time(repo):
    """N2 finding 1: before, any merged PR's merged_at could move R and the first observation back."""
    b, pr1 = repo
    prepare(b, 2)
    REG.synthetic_freeze_merge(b, 2, merged_at="2026-11-20T15:00:00Z", pr_number=8)
    with pytest.raises(REG.BindingError, match="differs"):
        bind(b, 2, pr1)                             # PR #7 (earlier merged_at) did not merge batch 2
    base = git(b, "rev-list", "--max-parents=0", "HEAD")
    with pytest.raises(REG.BindingError, match="differs"):
        bind(b, 1, {**pr1, "merge_commit_sha": base, "merged_at": "2026-11-01T00:00:00Z"})


def test_a_later_pull_request_that_edits_the_batch_is_refused(repo):
    b, pr1 = repo
    git(b, "checkout", "-q", "-b", "edit")
    p = b / "AB-0001/PR_BODY.md"
    p.write_text(p.read_text() + "\nedited after the freeze\n")
    git(b, "commit", "-q", "-am", "edit a frozen batch")
    git(b, "checkout", "-q", "main")
    git(b, "merge", "-q", "--no-ff", "edit", "-m", "Merge pull request #9")
    pr9 = {**pr1, "number": 9, "merge_commit_sha": git(b, "rev-parse", "HEAD")}
    with pytest.raises(REG.BindingError, match="did not freeze it"):
        bind(b, 1, pr9)                              # it touched the batch, but the batch existed before it
    with pytest.raises(REG.BindingError, match="differs"):
        bind(b, 1, pr1)                              # and the original merge no longer matches what is on main


def test_uncommitted_changes_to_the_batch_are_refused(repo):
    b, pr = repo
    (b / "AB-0001/specs/extra.json").write_text("{}")
    with pytest.raises(REG.BindingError, match="uncommitted"):
        bind(b, 1, pr)


@pytest.mark.parametrize("change,match", [
    ({"merged": False}, "not merged"),
    ({"merge_commit_sha": None}, "not merged"),
    ({"base": {"ref": "dev", "repo": {"full_name": "synthetic/em-macro"}}}, "not merged into main"),
    ({"base": {"ref": "main", "repo": {"full_name": "someone/else"}}}, "another repository"),
    ({"merge_commit_sha": "d" * 40}, "not in the checkout"),
    ({"merge_commit_sha": "D" * 40}, "full commit id"),
])
def test_pull_request_shape(repo, change, match):
    b, pr = repo
    with pytest.raises(REG.BindingError, match=match):
        bind(b, 1, {**pr, **change})


def test_a_merge_off_the_first_parent_chain_is_refused(repo):
    b, pr = repo
    git(b, "checkout", "-q", "-b", "side", f"{pr['merge_commit_sha']}^1")
    prepare(b, 3)
    git(b, "add", "AB-0003")
    git(b, "commit", "-q", "-m", "side batch")
    side = git(b, "rev-parse", "HEAD")
    git(b, "checkout", "-q", "main")
    git(b, "merge", "-q", "--no-ff", "side", "-m", "merge side")
    with pytest.raises(REG.BindingError, match="first-parent"):
        bind(b, 3, {**pr, "merge_commit_sha": side})


def test_production_pins_the_checkout_to_the_runner_commit(repo):
    b, pr = repo
    head = git(b, "rev-parse", "HEAD")
    assert bind(b, 1, pr, head=head).record["checkout_pinned_to_runner_commit"] is True
    with pytest.raises(REG.BindingError, match="runner's commit"):
        bind(b, 1, pr, head="e" * 40)


def test_register_records_the_binding_and_refuses_an_unbound_pull_request(repo, tmp_path):
    b, pr = repo
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    t = [TM.parse_time("2026-11-13T16:45:00Z")]

    def clock():
        t[0] += timedelta(seconds=1)
        return t[0]

    def cfg(run, **kw):
        return R.RunConfig(ledger_dir=tmp_path / f"rt{run}/ledger", remote=str(remote), batches_dir=b,
                           asof=date(2026, 11, 13), run_id=str(run), private_dir=tmp_path / f"rt{run}/private",
                           commit=F.HEAD, **kw)

    # production mode: the repository must be named, and the checkout must be at the runner's commit
    assert R.register(cfg(1), 1, pr, clock=clock)["error_class"] == "BindingError"
    h = R.register(cfg(2, repository="synthetic/em-macro"), 1, pr, clock=clock)
    assert h["status"] == "failed" and h["error_class"] == "BindingError"          # F.HEAD is not the checkout
    head = git(b, "rev-parse", "HEAD")
    prod = replace(cfg(3), commit=head, repository="synthetic/em-macro")
    bad = R.register(prod, 1, {**pr, "merge_commit_sha": git(b, "rev-parse", "HEAD^1")}, clock=clock)
    assert bad["status"] == "failed" and bad["error_class"] == "BindingError"     # the base commit froze nothing
    led = ST.Store(workdir=tmp_path / "peek1", remote=str(remote)).open()
    assert led.of_type("registration") == []                                      # nothing recorded unbound
    ok = R.register(replace(cfg(4), commit=head, repository="synthetic/em-macro"), 1, pr, clock=clock)
    assert ok["status"] == "ok" and ok["binding"] == "bound" and ok["witness"] == "absent"
    led = ST.Store(workdir=tmp_path / "peek2", remote=str(remote)).open()
    regs = led.of_type("registration")
    assert regs and all(r["payload"]["binding"]["merge_commit"] == pr["merge_commit_sha"] for r in regs)
    assert all(r["payload"]["binding"]["checkout_head"] == head for r in regs)
    assert all(r["payload"]["sources"]["merge_commit"] == pr["merge_commit_sha"] for r in regs)
    manifest = json.loads((b / "AB-0001/manifest.json").read_text())
    assert all(r["payload"]["merkle_root"] == manifest["merkle_root"] for r in regs)
    assert {r["payload"]["spec_hash"] for r in regs} <= set(manifest["spec_hashes"])


def test_an_adaptive_batch_keeps_its_label_through_freeze_and_registration(tmp_path):
    """G02 is written outside the blind environment: its manifest and every registration must say adaptive, and
    freezing adaptive families as a blind batch is refused (FORWARD_RECORDING_CAMPAIGN section 2)."""
    req = mockgen.blind_request(n_families=2, max_hypotheses=1, domains=("syn_daily",))
    fams, hyps = parse_reply(mockgen.mock_reply(req, n=2), "adaptive")
    kw = dict(code_version="c" * 40, protocol_path=ROOT / "docs/manhattan/PROTOCOL_v3.md", generator_model="none",
              template_hash=req.template_hash, fence={})
    with pytest.raises(freeze_pr.FreezePRError, match="cannot be frozen in a blind batch"):
        freeze_pr.prepare(1, fams, hyps, out_root=tmp_path / "refused", **kw)
    b = tmp_path / "batches"
    freeze_pr.prepare(1, fams, hyps, out_root=b, channel="adaptive", **kw)
    assert json.loads((b / "AB-0001/manifest.json").read_text())["channel"] == "adaptive"
    pr = REG.synthetic_freeze_merge(b, 1, merged_at="2026-11-13T15:00:00Z")
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    t = [TM.parse_time("2026-11-13T16:45:00Z")]

    def clock():
        t[0] += timedelta(seconds=1)
        return t[0]

    cfg = R.RunConfig(ledger_dir=tmp_path / "rt/ledger", remote=str(remote), batches_dir=b, asof=date(2026, 11, 13),
                      private_dir=tmp_path / "rt/private", commit=F.HEAD, rehearsal=True)
    assert R.register(cfg, 1, pr, clock=clock)["status"] == "ok"
    regs = ST.Store(workdir=tmp_path / "peek", remote=str(remote)).open().of_type("registration")
    assert regs and {r["payload"]["channel"] for r in regs} == {"adaptive"}
