# Chat 04: review of chat 03's forward capture (2de80919) and its look-ahead fixes

Reviewer: chat 04, on master's request of 23 December 2026, at claude/m03-data-fills @ 0b7d10e0. Scope:
- `manhattan/ops/forward_capture.py`;
- `docs/manhattan/ops/drafts/runner-forward-capture.patch`;
- the replay in `ops.vintages.vintages` that stamps what is captured;
- the fixes to snb_2y, imf_ctot and the FRED ids.

Test: `tests/test_manhattan_forward_capture_review.py` (P1, strict xfail). It skips on this branch. On 0b7d10e0 it
xfails, and under `--runxfail` it fails as stated.

| # | severity | finding | test |
|---|---|---|---|
| P1 | medium (high for late publishers) | a row absent from a source's first capture is stamped with its declared release when that is before the first capture, although it was first seen later | strict xfail |
| — | ok | the forward path itself: every value is available at max(declared release, first-seen capture) | |

## P1: the reconstructed branch overrides first-seen evidence

`vintages()` stamps each row as follows. When the declared release (`nominal`) falls before the source's first
capture day, the row is "reconstructed" and available at `nominal`. This holds even when the row was absent from that
first capture and appeared only later. Only rows whose `nominal` is on or after the first capture get
`max(nominal, seen)`.

Test case, using ICE COT:
- the first capture, 30 April 2016, holds the week of 22 March only;
- the week of 29 March first appears on 1 June 2016;
- its declared release (Tuesday + 7) is 5 April, before the first capture, so it is stamped **6 April**;
- but the 30 April capture shows it was not available then.

Master's criterion is that a value stamped from its reference date is not fine. This is that case.

Where it bites: latest-only sources with publishers later than the declared lag. Examples are IMF reserves for CO
and PE (M1: 11 months behind), ICE's COTHist file (7 weeks behind on 22 December), and CTOT. When their late months
arrive in a later forward capture, they are back-dated to the rule.

Fix: a row's availability is at least the `seen` of the first capture that holds it. Keep `nominal` only for rows
present in the source's first capture, which is the reconstructed history the design intends. Test:
`test_p1_a_row_first_seen_later_is_never_available_before_it_was_seen`.

## Checked and correct

- **Forward path.** For rows with a declared release on or after the first capture, availability is max(declared
  release, the capture's first-seen time). A nightly capture cannot see a value before it is published, so these are
  never early.
- **FRED conversion.** `fredgraph_to_realtime` stamps every row first seen on the capture day, or on its own date
  when it is dated ahead (IORB). History fetched this way is therefore usable only from the capture day, which is
  conservative; history comes from ALFRED.
- **Fails closed.**
  - A layout error, no rows, or a missing mapped series raises `ForwardCaptureError` and is recorded as
    `forward_capture_failed`, with the reason class only and no values.
  - A stale newest period is still captured, but reported as `forward_stale` in the health record.
  - A failure never aborts the night.
- **Runner patch (unapplied).** It adds four public health fields, which hold counts and source ids only, plus
  `--forward-sources`. It touches no protected path: `nightshift.protected` passes `runner.py` and `blinding.py`.
- **snb_2y:** month end + 5 sessions, never under 12 days.
- **Other SNB sources.** `snb_bs` is monthly at 1 month + 1 session, which matches the live `PublishingDate`
  (30 November for October). `snb_sight` is **not** monthly: the `snbgwdzid` cube was published on Monday
  21 December for Friday 18 December, so its 3-day lag holds.
- **imf_ctot.** On 23 December 2026 the newest month on the API is still July 2026, about 4.7 months behind. There is
  no evidence for a tighter cadence; 6 months + 5 business days leaves one month of margin.
- **FRED ids.** Both are the headline indices intended:
  - `GACDISA066MSFRBNY` (Empire State, general business conditions, SA) runs from 2001-07 to 2026-12;
  - `GACDFSA066MSFRBPHI` (Philadelphia, current general activity, SA) runs from 1968-05 to 2026-12.

  The starts match each survey's history.
- **ice_cot staleness.** On 22 December, COTHist's newest week was 3 November. Forward rows are stamped with the
  capture day, so that is conservative; the one risk is P1's back-dating.
