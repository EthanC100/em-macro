"""R04: the registration workflow draft is ready for review and is not installed (CLAUDE.md rules 2, 11, 16)."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DRAFT = ROOT / "docs/manhattan/ops/drafts/manhattan-ops-register.yml"


def wf():
    return yaml.safe_load(DRAFT.read_text())


def _body(text: str) -> str:
    return text[text.index("# What it enforces"):]


def test_an_installed_registration_workflow_is_exactly_the_reviewed_draft():
    """Today nothing is installed (a session never installs it). Once Ethan applies
    docs/manhattan/ops/patches/install-register-workflow.patch, the installed file must equal the reviewed draft
    below its header, so a later edit to one without the other fails here."""
    installed = [p for p in (ROOT / ".github/workflows").glob("*.y*ml") if "ops.runner register" in p.read_text()]
    assert [p.name for p in installed] in ([], ["manhattan-ops-register.yml"])
    for p in installed:
        assert _body(p.read_text()) == _body(DRAFT.read_text())


def test_the_install_patch_carries_the_reviewed_draft():
    patch = (ROOT / "docs/manhattan/ops/patches/install-register-workflow.patch").read_text()
    added = "\n".join(line[1:] for line in patch.split("+++ b/.github/workflows/manhattan-ops-register.yml", 1)[1]
                      .splitlines()[2:] if line.startswith("+"))
    assert _body(added + "\n") == _body(DRAFT.read_text())
    assert "+/config/manhattan_witness_policy.json @EthanC100" in patch


def test_dispatch_only_main_only_one_writer_in_the_ledger_environment():
    d = wf()
    on = d[True] if True in d else d["on"]                       # YAML 1.1 reads the key `on` as True
    assert set(on) == {"workflow_dispatch"}
    job = d["jobs"]["register"]
    assert job["if"] == "github.ref == 'refs/heads/main'" and job["environment"] == "manhattan-ledger"
    assert d["concurrency"] == {"group": "manhattan-ops-ledger", "cancel-in-progress": False}
    assert d["permissions"] == {"contents": "read", "pull-requests": "read"}


def test_binding_and_verification_inputs():
    steps = wf()["jobs"]["register"]["steps"]
    co = steps[0]["with"]
    # the checkout is the run's own commit with full history: `register` binds the PR to main's first parents
    assert co["fetch-depth"] == 0 and co["persist-credentials"] is False and "ref" not in co
    runs = "\n".join(s.get("run", "") for s in steps)
    assert "--require-hashes" in runs                                     # G-4
    assert '--repository "$GITHUB_REPOSITORY"' in runs and '--commit "$GITHUB_SHA"' in runs
    assert "--witness-policy" in runs and "config/manhattan_witness_policy.json" in DRAFT.read_text()
    assert "manhattan.ops.witness query" in runs and "manhattan.ops.witness evidence" in runs
    assert "--rehearsal" not in runs
    # inputs reach the shell through env only, and are checked as numbers before use
    assert "${{ inputs." not in runs
    assert "^[0-9]{1,4}$" in runs
