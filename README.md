# backline — can you trust this defensive metric from broadcast tracking?

**Short answer, for 20 A-League 24/25 matches: say how long the camera saw the players, quote on-camera values
as on-camera only, and call nothing a team trait yet.** `backline.trust` runs these checks on any frame-wise
defensive metric before it reaches an opposition report.

- **The high block is out of sight.** All four deepest defenders are on camera 3% of the time; whole-team shape 2%.
- **What the camera misses is different football.** In the mid block the back line reads 3.4 m *deeper* on camera
  than with at least one of the four off camera. Keep only ball positions seen both ways and it is 1.1 m *higher*; compare
  cell by cell, 3.0 m higher. The sign flips in 23 of 28 team-matches (low block: 14 of 16). Team length stays
  2.5–6.4 m shorter on camera after matching.
- **Order is fragile.** On and off camera, 19–41% of team-match pairs swap order.
- **No repeatability test survived correction**; with 1–7 matches per team a moderate effect is usually missed.

## Why

Defensive shape needs several players at once; the camera follows the ball. Known: broadcast visibility limits
(Bassek et al., 2025), position error in team-shape metrics (Corsie & Swinton, 2023), metric repeatability (Franks
et al., 2016), filling in off-screen players (the author's arXiv:2607.11548; none of its code, data or models is
used). New: a per-block check, on real broadcast data, for any frame-wise defensive metric.

## Quickstart

```bash
git clone https://github.com/nowayfootball/backline && cd backline
python3.11 -m venv .venv && source .venv/bin/activate   # 3.11 or 3.12
pip install -e ".[test]" -c constraints.txt
pytest                                               # 20 tests (~1 min)
python -m backline.trust                             # Table 1 (20 matches, 2 GB)
python -m backline.trust_figure                      # Figure 1
```

Data (not included): a pinned SkillCorner open-data commit, saved to `~/.cache/backline` (`BACKLINE_DATA`).

## Check your own metric

```python
from backline import trust
gap = lambda d: ((d.x4 + d.x5 + d.x6 + d.x7) - (d.x0 + d.x1 + d.x2 + d.x3)).median() / 4
print(trust.check(gap, uses=range(8)))     # needs the 8 deepest players
```

It gets one team's organised-defence frames from one match: `x0..x9`, `y0..y9` (outfield players by depth, own
goal at x = −52.5), `d0..d9` (on camera?), `ball_x`, `ball_y`. `check` returns every Table 1 number per block
(SkillCorner's phase tags), with intervals and n. Other providers: add `frames=df` (10 fps, columns
`trust.FRAME_COLUMNS`, boolean on-camera flags).

## Results

![Figure 1](figures/fig1_trust.png)

**Figure 1.** A: share of organised-defence time with every needed player on camera. B: on- minus off-camera value
on the same team-matches (ball cells: 5 m along × three bands across).

**Table 1.** Low / mid block. Brackets: team-matches at both ends of the arrow. Pairs: team-match pairs ranked
differently on and off camera (23–40 team-matches). r: 36–39 team-matches (18–20 for 10-player metrics).

| Metric (players needed) | On camera | On − off: all moments→same ball position | Pairs out of order | Repeat across matches (r) |
|---|---|---|---|---|
| Back-line height (4) | 71% / 31% | −2.8→+0.8 / −3.4→+3.0 m [16/28] | 38% / 28% | 0.39 / 0.27 |
| Back-line width (4) | 71% / 31% | −3.4→−0.9 / −1.5→−0.6 m [16/28] | 22% / 19% | 0.08 / −0.01 |
| Back-line spread (4) | 71% / 31% | +0.1→0.0 / +0.2→+0.3 m [16/28] | 29% / 30% | 0.22 / 0.40 |
| Ball in front of line (4) | 71% / 31% | −6.4→−1.0 / −11.0→−3.0 m [16/28] | 30% / 41% | 0.44 / 0.08 |
| Defence–midfield gap (8) | 54% / 26% | −1.2→−1.5 / −0.9→−0.2 m [21/24] | 31% / 22% | 0.21 / 0.26 |
| Team length (10) | 25% / 18% | −6.8→−6.4 / −3.8→−2.5 m [11/17] | 26% / 31% | 0.52 / −0.20 |
| Team width (10) | 25% / 18% | +0.1→0.0 / −0.2→+0.3 m [11/17] | 35% / 22% | −0.34 / 0.40 |

- **Sign**: negative means smaller on camera (deeper line, narrower, ball closer, shorter team).
- **Same ball position** takes out most of *which* moments the camera shows (some can remain inside a cell). The
  rest mixes estimation error with players off camera *because of where they stand*. Read a direction, not a
  correction: mid-block height is +1.5 to +4.2 m with 2.5–10 m cells (`audit/cell_size.py`).
- **Team trait**: no r survived false-discovery correction (lowest p = 0.051, q = 0.34). A team effect explaining
  40% of the variance would be detected 14–48% of the time before correction (`audit/trust_power.py`).
- **Fixed when**: the cell-by-cell rule before running (a review had already seen the flip), checked on synthetic
  data; same-team-matches steps and pair counts after the results ([docs](docs/trust_metrics.md)).

## In a match report

`python -m backline 1996435 --team 869` draws a report and prints:

> Sydney FC, mid block: all four deepest players on camera for 372 s of 513 s; over those seconds the line sat
> 36.3 m from goal (median). With at least one of the four estimated it reads 41.3 m; compared within the same
> ball zones the on-camera line is 2.1 m higher.

Write "in the 372 s we saw", not "Sydney defend at 36 m".

## Scene cards

`--scenes` adds a card per completed opponent pass tagged as breaking the last line (113 in all;
[example](figures/fig_scenes_en.png)). Cards blame no one: replaying offside calls puts 6 of 62 receivers offside
([how](audit/README.md)), and a "usual line" overlay did not single out broken scenes ([test](docs/usual_line_test.md)).

## Notes

- Other SkillCorner-format matches (tested on these 20 only): `matches.json` and `<id>/` folders in `BACKLINE_DATA`,
  `python -m backline.league --out my_league`, then `BACKLINE_LEAGUE=my_league python -m backline <id>`.
- CI: Python 3.10–3.12 (3.10 unpinned).
- Licence: MIT (`LICENSE.md`). Data: only the SkillCorner × PySport open data (A-League 24/25).
- AI use: Claude (Anthropic) helped write and review the code; a GPT model (OpenAI Codex) ran a mock review.
  Study design, judgements and final review are the author's.
