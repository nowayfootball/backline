"""How much does the same-ball-position result for back-line height depend on the ball cell length?

    python audit/cell_size.py          # after `python -m backline.trust` (uses the cached frames)

Exploratory (written 2026-12-13, after the results were known). The main analysis keeps 5 m, fixed in advance.
Prints, per block and cell length: team-matches, the three fixed-sample steps, sign flips; then the same on the
team-matches that have a value at every cell length, and the range when one team at a time is left out (5 m).
"""
import numpy as np
import pandas as pd

from backline import trust

uses, fn = trust.METRICS["back-line height (m from goal)"]
blocks = ("low_block", "medium_block")
vals = {}
for metres in (2.5, 5, 10):
    trust.CELL_METRES = metres
    vals[metres] = trust.team_values(fn, uses, blocks=blocks)
    s = trust.summarise(vals[metres]).set_index("block")
    for b in blocks:
        r = s.loc[b]
        print(f"{b:13s} {metres:>4} m  n={r.fixed_n:2.0f}  all {r.fixed_gap_median:+.2f} -> shared {r.fixed_shared_median:+.2f}"
              f" -> same ball {r.fixed_matched_median:+.2f}   sign flips {r.fixed_sign_flips:.0f}")
trust.CELL_METRES = 5
key = ["match_id", "team_id", "block"]
m = pd.concat([v.set_index(key).matched.rename(k) for k, v in vals.items()], axis=1).dropna()
for b in blocks:
    c = m.xs(b, level="block")
    print(f"{b:13s} common to all three: n={len(c)}  " + "  ".join(f"{k} m {c[k].median():+.2f}" for k in c))
v = vals[5].dropna(subset=["matched"])
for b in blocks:
    g = v[v.block == b]
    loo = [g[g.team_id != t].matched.median() for t in g.team_id.unique()]
    print(f"{b:13s} leave one team out (5 m): {min(loo):+.2f} to {max(loo):+.2f}")
