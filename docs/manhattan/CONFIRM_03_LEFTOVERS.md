# Confirm: chat 03's H1b, Z4 and AU history (claude/m03-data-fills @ 3ba3a6f)

Chat 04, 22 December 2026, at master's request. Commits:
- 3f3cb58 (H1b);
- d5ee778 (Z4, Norway's 2-year);
- 3ba3a6f (AU 2-year history 1995-2013, the panel-root check, the `fx_pair` mapping, the G0 test).

At 3ba3a6f, chat 03's e-process step and rate-differential tests, and my fix-review file, pass: 25 tests.

The publication rules were read from the agencies' pages on 22 December 2026, by a web reader:
- RBA: frequency-statistical-releases, historical-data and changes-to-tables;
- Norges Bank: the zero-coupon-yields page.

Test: `tests/test_manhattan_confirm_03_refresh.py`, one strict xfail (K5, on chat 02's converter). It skips here, and
fails on its own assertion at 02's 94eb0f7.

**K1 (H1b): correct, and nothing sensitive is published.**
- `config_problems` names every enrolled member that is missing from tonight's manifests or needs a source that
  the configuration omits. The runner then refuses the night, and the freeze-night computation refuses the freeze.
- The health field `eprocess_config_missing` ("words") holds only the **executable ids**. Those are already public
  in every freeze record (`P_f`: each family's members, their hypotheses and weights).
- The reasons (missing manifest, the source names) go only to the exception text, not to the public field. No
  value, date or outcome is involved.
- Note: refusing the night also stops that night's observations for every prediction. That is the intended
  operator-visible stop, since a missed night is re-run, not lost.

**K2 (Z4): correct.**
- `rate_diff_2y:NO` comes from Norges Bank's zero-coupon 2-year, from 2015-01-02. Norges Bank's page says: "Data is
  published daily after 9.00 a.m." It does not say for which date.
- The next-day lag at 18:00 New York is therefore conservative either way: 9:00 Oslo is 3:00 New York.
- The page states no revision policy. This is a fitted curve, like the BoE's (A3), so small refits are possible.
  That is low risk.
- No pre-2015 history and no interpolation: as master ruled.

**K3 (medium, unverified). AU history 1995-2013: the 12- and 16-day lags are not shown to hold before 2013.**
- A1's lag rests on the RBA's **current** release schedule for F2: weekly, on Fridays, for yields up to 2 business
  days earlier. No RBA page states how often F2 was published from 1995 to 2013. The historical-data page only
  lists "Capital Market Yields – Government Bonds – Daily – 1995 to 17 May 2013 – F2".
- If F2 was updated monthly then, a value early in a month was public only 4-6 weeks later. A 12-day lag would then
  be up to a month of look-ahead in B1-F11's **change** signal against AUD. That is A1's mechanism, larger.
- The RBA's changes log also records that "historical data prior to 1 January 2021 in a number of interest rate
  series published in Statistical Tables F2 ... have been deleted" and that "the calculation methodology ... has
  also been changed" (31 March 2023). So the 1995-2013 file is not what was published at the time. Its values are
  a later file, which the source's reference already says: "History is reconstructed, not as issued".

**Fix:** until the RBA's pre-2013 release practice is confirmed (an archived copy of its statistical release
calendar, or the RBA directly), use a conservative release rule for `rba_2y_hist`: the 10th business day after the
month's end. No test, because the rule is not confirmed.

**K4 (low). The stitch gap.** `rba_2y_hist` ends on 2013-05-17, and `rba_2y` starts on 2013-09-02.
- During the gap, the 5-day `max_age_days` makes B1-F11 flat, which is correct.
- But for the first `lookback` observations after the gap, chat 02's `obs_transform` "change" compares values across
  the gap as if they were consecutive: a 3.5-month change, read as an L-observation change.
- Not look-ahead, but a stale comparison. Suggest a break rule: no change across a gap of more than N calendar
  days.

**K5 (high, latent; chat 02's converter). Chat 03's typed H.10 characteristics turn into the plain spot level.**
- Since 6f09419, chat 03 types `h10_logfx:<char>:<ccy>` as `{"kind": "panel", "domain": "fx", "root": "FX_EURUSD",
  "view": "cum", "characteristic": "coskew252", ...}`.
- Chat 02's converter (94eb0f7) computes these characteristics itself only when `misparsed_char` fires. That check
  needs a `:` in the root, which 03's old typing had.
- With 03's new typing, `feature_name` maps the ref to `feat:cum:fx:FX_EURUSD`, the spot **level**. I simulated
  chat 02's snapshot refreshed to 03's form, on B8-F292 and B7-F278. The converter then routed the
  characteristics to `fam_series` on `cum`, with the pair prefixed twice (`FX_USDFX_AUDUSD`).
- It stopped only because `declared_sets.json` was stale. Regenerating that file (`write_series_sets`) would make
  every H.10 characteristic family rank on spot levels, silently: B7-F278/F279/F281/F285/F288, B8-F290 to F293,
  and so on.
- The two chats also describe `coskew252` differently. Chat 03's catalogue says "coskewness with the H.10 basket";
  chat 02's R3 computes coskewness with ES.

**Fix:**
- chat 02: any served ref carrying a `characteristic` goes to the characteristic templates, never to
  `feature_name`; use 03's root as given;
- chat 03: align `coskew252`'s description with R3 (ES returns).

Test: `test_k5_a_typed_characteristic_ref_is_never_read_as_the_plain_cum_view`.

**K6: `fx_pair` and the panel-root check are correct.**
- `fx_pair` maps EUR, GBP, AUD and NZD to `FX_<ccy>USD` and every other code to `FX_USD<ccy>`, matching the fx
  panel's roots (EURUSD, USDJPY, GBPUSD, USDCHF, AUDUSD, NZDUSD, USDCAD, USDSEK, USDNOK and the EM USDxxx). It leaves
  a pair id unchanged.
- The panel-root test checks every chat 02 ref (pinned at 601d746) against the panel layout.
- The G0 test (an unknown first-seen day counts as seen tonight) is in, and passes.

**Verdict.** H1b and Z4 are confirmed.
- K3 needs a conservative release rule for the 1995-2013 AU history, or proof of the RBA's historical release
  practice, before B1-F11 is screened on AU before 2013.
- K5 must be fixed in chat 02's converter before chat 02 refreshes its served-refs snapshot to chat 03's typed form.
