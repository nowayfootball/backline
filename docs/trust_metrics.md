# Trust check: metric definitions and changes

The seven built-in metrics and the two validation checks were written and committed in the development repository
before any result was computed (rules committed 2026-10-15 16:50 ET, first results written 16:52 ET; the public repository has a fresh history). Definitions (`backline/trust.py`, `METRICS`):

- back-line height: median over frames of the mean x of the 4 deepest outfield players, + 52.5 (metres from own goal)
- back-line width: median y-range of the 4 deepest; back-line spread: median standard deviation of their x
- ball in front of back line: median of ball x − mean x of the 4 deepest
- defence–midfield gap: median of mean x of depth ranks 5–8 − mean x of ranks 1–4
- team length: median of x(10th deepest) − x(deepest); team width: median y-range of all 10 outfield players

Validation fixed in advance: (1) the trust check must reproduce the match report's reliability values (it does, to two
decimals); (2) an error placed only on off-camera frames of synthetic data must be recovered (it is).

## Change after an independent audit
The first version compared on-camera values with values from all moments. Because "all moments" contains the
on-camera ones, that difference shrinks towards zero as coverage rises (synthetic: the same +5 m error read as −4.95 m
at 20% coverage but −0.09 m at 70%). It was replaced by on-camera versus off-camera moments (at least one needed
player off camera), which recovers the error at any coverage. This was a fix of the method, applied to every metric.

## Power of the match-to-match test
`audit/trust_power.py` simulates the real design per metric and block, using only the team-matches that had a value
(1,000 runs, 500 permutations each). Results: `audit/trust_power.csv` and the table below.

| Metric | Block | Team-matches | ICC 0 (false positive) | 0.2 | 0.4 | 0.6 |
|---|---|---|---|---|---|---|
| back-line height (m from goal) | low | 40 | 0.05 | 0.14 | 0.48 | 0.84 |
| back-line height (m from goal) | medium | 40 | 0.06 | 0.15 | 0.48 | 0.84 |
| back-line width (m) | low | 40 | 0.04 | 0.13 | 0.47 | 0.85 |
| back-line width (m) | medium | 40 | 0.04 | 0.15 | 0.48 | 0.85 |
| back-line spread (m) | low | 40 | 0.05 | 0.12 | 0.46 | 0.83 |
| back-line spread (m) | medium | 40 | 0.05 | 0.15 | 0.47 | 0.83 |
| ball in front of back line (m) | low | 40 | 0.06 | 0.12 | 0.46 | 0.84 |
| ball in front of back line (m) | medium | 40 | 0.04 | 0.12 | 0.48 | 0.85 |
| defence-midfield gap (m) | low | 37 | 0.04 | 0.13 | 0.44 | 0.81 |
| defence-midfield gap (m) | medium | 37 | 0.06 | 0.13 | 0.43 | 0.78 |
| team length (m) | low | 23 | 0.04 | 0.06 | 0.15 | 0.41 |
| team length (m) | medium | 25 | 0.06 | 0.07 | 0.19 | 0.46 |
| team width (m) | low | 23 | 0.05 | 0.05 | 0.14 | 0.41 |
| team width (m) | medium | 25 | 0.05 | 0.07 | 0.19 | 0.44 |
| all 40 team-matches | - | 40 | 0.06 | 0.15 | 0.49 | 0.83 |

So a team effect explaining 40% of the variance is detected 43–48% of the time for 4- and 8-player metrics and 14–19% for 10-player metrics (an earlier version quoted 43% for all; that assumed all 40 team-matches were measurable).

## Same-ball-position comparison (rules fixed 2026-10-22, before running)
An independent review found that matching on ball x flips the sign of the back-line height difference. To report this
properly for every metric, the following was fixed before any result was computed.

- **Matched difference.** Within each team-match and block, frames are split by ball position: ball x in 5 m bins ×
  ball y in three bands (|y| ≤ 11 m, left, right). In every cell with at least 5 s on camera and 5 s off camera, the
  metric is computed on each side; the matched difference is the average of cell differences weighted by on-camera
  time. A team-match needs 60 s of on-camera time in usable cells. Frames without a ball position are dropped.
- **Uncertainty.** For raw and matched medians: 95% interval from resampling teams (2,000 draws).
- **Reading, fixed in advance.** (a) If the matched interval contains 0 and |matched| < ½|raw|, the raw difference is
  reported as mostly *which moments the camera shows* (ball position). (b) If the matched interval excludes 0, the
  remaining difference is reported as *not explained by ball position*: it mixes estimation error with players leaving
  the picture because of where they stand, and the data cannot separate those two. No claim that the remainder is
  estimation error. (c) Otherwise: unresolved.
- **Validation (synthetic, fixed in advance).** (1) Selection only: off-camera frames have a different ball position and
  the metric depends on the ball, no estimation error → raw difference ≠ 0, matched difference ≈ 0. (2) Error only:
  a bias on off-camera frames at the same ball positions → matched difference recovers the bias. Both must pass before
  real results are reported.

Also fixed: across-match r gets n and a 95% Fisher interval; first- vs second-half r goes into the table; the 14
across-match tests get Benjamini–Hochberg q; power is simulated per metric and block at the team-matches that were
actually measurable (1,000 runs); the permutation p uses (k+1)/(n+1).

### Results (2026-10-22)
Synthetic validation passed first (`tests/test_trust.py`: selection only → matched difference ≈ 0; error only → bias
recovered). Real data, on- minus off-camera, median over team-matches [95% interval from resampling teams]:

| Metric | Low: all moments → same ball position | Mid: all moments → same ball position | Reading |
|---|---|---|---|
| Back-line height | −2.8 [−4.2, −1.6] → +0.8 [0.4, 0.9] | −3.2 [−4.2, −1.6] → +3.0 [1.6, 4.8] | (b), sign reverses |
| Back-line width | −3.4 [−4.3, −2.6] → −0.9 [−2.1, −0.8] | −1.7 [−2.0, −1.5] → −0.6 [−0.9, −0.2] | (b): shrinks by about 70%, interval still excludes 0 |
| Back-line spread | 0.1 [−0.1, 0.2] → 0.0 [−0.2, 0.1] | 0.5 [0.3, 0.6] → 0.3 [0.0, 0.5] | low: no difference; mid (b) |
| Ball in front of line | −6.7 [−7.6, −5.5] → −1.0 [−1.3, −0.6] | −12.8 [−14.3, −11.3] → −3.0 [−5.1, −2.0] | (b): shrinks by about 80%, interval still excludes 0 |
| Defence–midfield gap | −1.3 [−1.8, −0.9] → −1.5 [−2.1, −0.7] | −1.0 [−1.3, −0.6] → −0.2 [−0.9, 0.1] | low (b); mid (a) |
| Team length | −7.6 [−11.0, −5.7] → −6.4 [−9.5, −4.5] | −3.3 [−4.1, −2.2] → −2.5 [−3.7, −1.9] | (b), not ball position |
| Team width | 0.1 [−0.8, 0.5] → 0.0 [−1.2, 0.1] | −0.2 [−1.1, 0.5] → 0.3 [−1.0, 1.2] | no difference |

Team-matches with enough time at matched ball positions: 11–28 of 40 (`team_matches_matched` in
`backline/trust_table.csv`). Reading (b) means the remainder is not explained by ball position; it is not claimed to
be estimation error.

## Changes after a second review (2026-10-23)
- The 95% Fisher interval for the match-to-match r (fixed above) was dropped: team-matches repeat the same 13 teams
  and share "other matches", so treating them as independent gave intervals that excluded 0 where the permutation p
  did not (e.g. back-line height, low block: p = 0.09). A team bootstrap did not agree with the permutation either.
  r is reported with n, permutation p and Benjamini–Hochberg q only; `audit/trust_power.py` gives the sensitivity.
- The "Use for" column in the README (✓ when coverage ≥ 50%; *ranking* when ρ ≥ 0.7) was defined after the results
  were seen. It is a reading aid, not a test.
- The same-ball-position rules above were fixed before running, but after an independent review had already seen
  the sign flip of back-line height with a simpler ball-x match. The full rules (two-dimensional cells, all metrics,
  synthetic validation) were new; the direction for height was not.


## December 2026 additions (after the results were known: exploratory)
A mock review (a GPT model asked to judge the submission, 2026-12-13) raised the points below; each was re-checked
on the data before anything changed. The numbers in the sections above are unchanged (the old columns of
`trust_table.csv` agree to 1e-15).

**Same team-matches at every step.** In the first table the "all moments" difference used every team-match with 60 s
on and off camera (40 for mid-block height) and the "same ball position" difference only those with enough shared
ball cells (28), so two things changed at once. `fixed_*` columns now follow the difference on the team-matches that
have a value at every step: all moments → only ball cells seen both on and off camera, pooled → cell by cell, weighted by on-camera
time (the pre-fixed matched difference). `fixed_sign_flips` counts team-matches whose sign differs between the
first and last step (a difference of exactly 0 is not counted). Figure 1B and Table 1 of the README use these,
end point and its interval included. Pairs = team-match pairs ordered differently
on and off camera / pairs without ties, among team-matches with both values.

| Metric | Low: steps | Low: pairs out of order | Mid: steps | Mid: pairs out of order |
|---|---|---|---|---|
| Back-line height | −2.8 → −0.1 → +0.8 (n 16, flips 14) | 125/325 = 38% | −3.4 → +1.1 → +3.0 (n 28, flips 23) | 221/780 = 28% |
| Back-line width | −3.4 → −1.6 → −0.9 (n 16, flips 3) | 71/324 = 22% | −1.5 → −0.7 → −0.6 (n 28, flips 7) | 150/780 = 19% |
| Back-line spread | +0.1 → +0.1 → +0.0 (n 16, flips 4) | 95/325 = 29% | +0.2 → +0.3 → +0.3 (n 28, flips 6) | 236/780 = 30% |
| Ball in front of line | −6.4 → −2.3 → −1.0 (n 16, flips 1) | 97/325 = 30% | −11.0 → −5.7 → −3.0 (n 28, flips 2) | 317/780 = 41% |
| Defence–midfield gap | −1.2 → −0.8 → −1.5 (n 21, flips 3) | 176/561 = 31% | −0.9 → −0.4 → −0.2 (n 24, flips 6) | 148/666 = 22% |
| Team length | −6.8 → −6.6 → −6.4 (n 11, flips 1) | 66/253 = 26% | −3.8 → −2.8 → −2.5 (n 17, flips 0) | 94/300 = 31% |
| Team width | +0.1 → −0.6 → +0.0 (n 11, flips 3) | 87/252 = 35% | −0.2 → +0.0 → +0.3 (n 17, flips 3) | 66/299 = 22% |

For back-line height the sign already turns in the mid block when only shared ball cells are kept (−3.4 → +1.1 m),
before any weighting. This does not make +3.0 m an estimation error or a correction: ball position is matched only to
a cell, so selection can remain inside a cell (a synthetic case with no estimation error, players following the ball
and the camera losing them only at one end of each 5 m cell keeps its full difference through all three steps);
pressure and movement are not controlled; and there is no ground truth for off-camera players. Two of the 28
mid-block team-matches still end negative, and the 28 come from 13 teams and 15 matches, not 28 independent games.

**Cell length (`audit/cell_size.py`).** Back-line height, same ball position, with 2.5 / 5 / 10 m cells: low block
+0.5 / +0.8 / +0.5 m (n 8 / 16 / 22), mid block +1.5 / +3.0 / +4.2 m (n 14 / 28 / 34); on the team-matches present at
all three lengths: low +0.5 / +0.7 / +0.4 (n 8), mid +1.5 / +1.8 / +1.6 (n 14). Leaving one team out at 5 m: low
+0.65 to +0.81, mid +2.65 to +3.30. The direction is stable; the size depends on the cell and the sample.

**"Use for" column removed.** The earlier README gave each metric a verdict (✓ when the needed players were on camera
at least half the time, "ranking" when ρ ≥ 0.7). Those thresholds were set after the results and never validated, and
they disagreed with the evidence next to them (low-block height had ✓ with ρ = 0.33 and 38% of pairs out of order).
The table now shows the evidence, and `trust.quote` / the command line print a sentence that carries its seconds.

**Smaller corrections.** Lowest permutation p is 0.051 (reported as 0.05 before), q = 0.34; the power figures are
per test before that correction. `trust.check(frames=...)` now refuses on-camera flags that are not True/False or
1/0 (a column of strings or None read as 100% coverage), unknown blocks, empty tables, depth ranks outside 0–9 and,
when a `frame` column is given, repeated frames (they would count as extra seconds); it no longer depends on the
index. `trust.quote` says "at least one of the four estimated" and gives the same-ball-zone difference as a separate
number (it is a weighted difference over cells, not the difference of the two medians). Scene cards built with
`include_failed=True` count attempts and completions in the title, also when only the first cards are drawn, and
mark the passes that were not completed. "Any defensive metric" means any metric computed frame by frame: one that
differences neighbouring frames has to do so before the frames are split. The offside replay number (6 of 62) can be reproduced from the
package: see `audit/README.md`.
