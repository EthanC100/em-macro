# The timing witness, verified by code (readiness item R05)

Session N1 (continuation), 29 November 2026. Paper only. Code: `manhattan/ops/witness.py`, its call in
`manhattan/ops/runner.py` (`register`), and the auditor's re-verification in `manhattan/ops/audit.py`. Tests:
`tests/test_manhattan_ops_witness.py`, the R04/R05 tests in `tests/test_manhattan_ops_entrypoint.py`, and
`tests/test_manhattan_ops_runner.py::test_a_supplied_verification_flag_is_never_believed`.

## 1. What changed

Before: `runner register --witness-json F` built the witness from a JSON file and **believed its `verified`
flag** (N2's review, finding 2). The rehearsal, the app demo and the benchmark set that flag by hand, so the app
showed "witnessed" for a witness nobody had checked.

Now `register` takes *evidence* (an RFC 3161 time-stamp response) and a *trust policy*, and computes the verdict
itself. The evidence file cannot carry a verdict: any `verified`, `verdict`, `verification` or `attested_utc` field
is refused as `verdict_supplied`. Only an `accepted` verdict makes a registration `witnessed`.

| verdict | when | registration | recorded |
|---|---|---|---|
| `accepted` | every check in section 2 passes | `witnessed`; R = max(merge time, genTime + accuracy) | the evidence, the verifier's record (policy hash, TSA policy OID, genTime, accuracy, synthetic flag) and the response bytes |
| `absent` | no `--witness-json` | `provisional` (weight 0), as before | `sources.witness: null` |
| `rejected` | any check fails | `provisional` (weight 0) | `verified: false` and one reason code; the health record carries `witness: rejected` and `witness_reason` |

A rejection never blocks registration and never moves R: R stays GitHub's merge time. A later registration with an
accepted witness supersedes the provisional one (the runner's existing rule: witnessed beats provisional).

## 2. What the verifier verifies

For `kind: rfc3161`, in this order (`witness.verify`):

1. the evidence is exactly `{kind, digest, response_b64}` and `digest` is the manifest hash being registered
   (`digest_mismatch` otherwise);
2. a trust policy is configured (`no_trust_policy`: nothing is trusted by default);
3. the response decodes (at most 64 kB), its PKIStatus is granted (`not_granted`), the token is CMS SignedData
   carrying a TSTInfo;
4. the TSTInfo's hash algorithm is SHA-256 and its message imprint is SHA-256 of the manifest hash's 64 ASCII hex
   characters (`hash_algorithm`, `imprint_mismatch`);
5. **OpenSSL's RFC 3161 verifier** (`openssl ts -verify`, with no configuration file and no system store) accepts
   the token: the CMS signature, the ESS signing-certificate binding, the chain to the **pinned CA only**, validated
   at the token's genTime, the signer's critical `timeStamping` extended key usage, and the imprint
   (`signature_invalid`). A forged signer, a tampered genTime and a response from another CA all fail here (tests);
6. the TSA's policy OID is in the policy's allow-list, when the list is not empty (`policy_oid`);
7. the stated accuracy (or the policy's `unspecified_accuracy_seconds` when the token states none) is at most
   `max_accuracy_seconds` (`accuracy_too_coarse`);
8. genTime is not later than the runner's clock plus `max_future_seconds` (`future_time`).

`attested` = genTime + accuracy, rounded up to the second: the latest time at which, by the TSA's statement, the
manifest hash existed.

**What it does not verify.** Revocation (no CRL or OCSP); the TSA's clock and key custody (trusted by choosing the
TSA); anything about GitHub. It proves "a TSA the owner trusts signed this hash at this time", nothing more.
OpenTimestamps (Bitcoin-anchored, no trusted third party) would need a block-header source and is not built; `kind`
leaves room for it.

**Long-term re-verification.** Each witnessed registration keeps the response bytes. `python -m manhattan.ops.audit
--remote R --anchor A.json --witness-policy P.json` re-verifies every witnessed registration from the ledger alone
and fails the audit if one does not re-verify (`registration_checks.witness_not_reverified`). It also counts
registrations without the R04 binding (`unbound`).

## 3. Test evidence (synthetic CA and TSA; no network)

The synthetic TSA (`witness.SyntheticTSA`) is made with the OpenSSL CLI and signs responses with any genTime by
building the CMS structure itself; every accepted response is still checked by `openssl ts -verify`, and a response
made by OpenSSL's own TSA (`openssl ts -reply`) is accepted too, so the issuer does not grade its own work. Its
policy carries `synthetic: true`, which the runner accepts **only in a rehearsal** (refused at the entry point before
any clone, and again inside `register`).

- accepted: `test_accepted_response_gives_a_verified_witness_with_its_attested_time`,
  `test_openssl_issued_responses_are_accepted`, and through the real CLI
  `test_cli_registration_is_witnessed_only_by_a_verified_response_and_bound_to_its_merge` (separate process;
  every registration `witnessed` at 16:30:01Z, the stored response re-verifies);
- absent: `test_absent_evidence_is_provisional` and the CLI case `absent` (registration at the merge time, weight 0);
- invalid: one test per reason code (`test_each_invalid_attestation_has_its_reason`,
  `test_a_tampered_time_breaks_the_signature`, `test_a_response_from_an_unpinned_ca_is_refused`,
  `test_a_supplied_verdict_is_refused`) and, through the real CLI, `supplied_flag`, `other_manifest`, `forged` and
  `no_policy` (`test_cli_registration_with_an_absent_or_invalid_witness_is_provisional`);
- the auditor: `test_audit_reverifies_every_stored_witness_against_the_approved_policy` (approved policy passes,
  another CA fails the audit).

## 4. Production trust settings: Ethan's approval

Nothing below is set by a session. Until `config/manhattan_witness_policy.json` exists on main, every registration
is `provisional` with reason `no_trust_policy`: recording can start, but no forward observation can carry weight.

| setting | what Ethan decides | consequence |
|---|---|---|
| the TSA | which RFC 3161 authority to trust (a public commercial TSA, or an eIDAS-qualified one). Independence from GitHub is the point; a TSA run by the ledger's writer would not be independent (D-7) | the witness is exactly as trustworthy as this TSA's clock and key custody |
| `ca_pem` | the root (and intermediate) certificate(s) of that TSA, fetched and checked by him | a response chaining elsewhere is `signature_invalid` |
| `policy_oids` | optionally, the TSA policy OID(s) to accept | empty: any policy of that CA |
| `max_accuracy_seconds`, `unspecified_accuracy_seconds` | the coarsest accuracy accepted (default 60 s) | coarser tokens are refused |
| `max_future_seconds` | clock tolerance (default 300 s) | |
| file and protection | create `config/manhattan_witness_policy.json` from `drafts/manhattan_witness_policy.template.json` and add `/config/manhattan_witness_policy.json @EthanC100` to CODEOWNERS (protected path: his edit) | a session cannot change what is trusted |
| route | A: stamp the manifest hash before merging and commit `AB-NNNN/witness.json` in the freeze PR (R = merge time); or B: set repository variable `MANHATTAN_TSA_URL` and let the registration workflow stamp at registration (R = stamp time, minutes after the merge) | A needs one manual step per freeze; B needs outbound HTTPS from the runner to the TSA |
| who runs the verifier | the registration workflow (in `register`); the auditor re-runs it from the ledger | |

Route A commands (Ethan, on any machine with OpenSSL, before merging the freeze PR):

    python -m manhattan.ops.witness query    --manifest-hash H --out request.tsq
    curl --data-binary @request.tsq -H 'Content-Type: application/timestamp-query' TSA_URL > response.tsr
    python -m manhattan.ops.witness evidence --manifest-hash H --response response.tsr --out data/manhattan/batches/AB-NNNN/witness.json
    python -m manhattan.ops.witness verify   --manifest-hash H --evidence data/manhattan/batches/AB-NNNN/witness.json --policy config/manhattan_witness_policy.json

(H is the `manifest_hash` printed by `freeze_pr.prepare`; `witness.json` is outside `spec_hashes`, so it does not
change the manifest, and it is part of the batch tree the R04 binding checks.)
