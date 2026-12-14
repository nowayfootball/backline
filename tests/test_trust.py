"""backline.trust on synthetic frames."""
import os

import numpy as np
import pandas as pd

from backline import trust


def _fake(mid, rng, bias=5.0, off_share=0.8, n=4000, team_effect=None):
    rows = []
    for team in (1, 2, 3, 4):
        base = -30.0 + (team_effect[team] if team_effect else rng.normal(0, 0.5))
        d = pd.DataFrame(dict(match_id=mid, frame=np.arange(n), period=np.repeat([1, 2], n // 2), phase_id=0,
                              block="low_block", team_id=team, ball_x=base + 10, ball_y=0.0))
        off = rng.random(n) < off_share
        for i in range(10):
            d[f"x{i}"] = base + 3 * i + rng.normal(0, 0.3, n) + np.where(off, bias, 0.0)
            d[f"y{i}"] = -20 + 4 * i + rng.normal(0, 0.3, n)
            d[f"d{i}"] = ~off
        rows.append(d)
    return pd.concat(rows, ignore_index=True)


def _run(monkeypatch, fakes):
    monkeypatch.setattr(trust, "_frames", lambda mid: fakes[mid])
    uses, fn = trust.METRICS["back-line height (m from goal)"]
    v = trust.team_values(fn, uses, matches=list(fakes), blocks=("low_block",))
    return v, trust.summarise(v).iloc[0]


def test_off_camera_error_is_found_at_any_coverage(monkeypatch):
    for off_share in (0.8, 0.5, 0.3):                      # coverage 20%, 50%, 70%
        rng = np.random.default_rng(0)
        v, s = _run(monkeypatch, {m: _fake(m, rng, off_share=off_share) for m in (1, 2, 3)})
        assert abs(s.gap_median - (-5.0)) < 0.3, off_share  # on-camera minus off-camera = -bias
        assert abs(s.coverage - (1 - off_share)) < 0.03


def test_team_effect_detected_and_absent_when_none(monkeypatch):
    rng = np.random.default_rng(1)
    eff = {1: -4.0, 2: -1.5, 3: 1.5, 4: 4.0}               # strong, stable team effect
    _, s = _run(monkeypatch, {m: _fake(m, rng, team_effect=eff, off_share=0.3) for m in range(1, 7)})
    assert s.r_cross > 0.8 and s.p_cross < 0.05
    rng = np.random.default_rng(2)
    _, s = _run(monkeypatch, {m: _fake(m, rng, off_share=0.3) for m in range(1, 7)})   # no team effect
    assert s.p_cross > 0.05


def test_trust_runs_from_an_empty_data_folder(tmp_path, monkeypatch):
    """The README path: no data, no cache -> trust.check downloads, builds the cache and returns a table."""
    if os.environ.get("BACKLINE_OFFLINE") == "1":
        return
    from backline import data
    monkeypatch.setattr(data, "data_dir", lambda: tmp_path)
    trust._frames.cache_clear()
    uses, fn = trust.METRICS["back-line height (m from goal)"]
    t = trust.check(fn, uses, matches=[1886347], blocks=("low_block",))
    assert (tmp_path / "_cache" / "team_frames_1886347.pkl").exists()
    assert t.iloc[0].team_matches == 2 and 0 < t.iloc[0].coverage <= 1
    trust._frames.cache_clear()


def _fake_ball(mid, rng, bias=0.0, n=24000):
    """Line height follows the ball; the camera loses players more often when the ball is high up the pitch."""
    rows = []
    for team in (1, 2, 3, 4):
        bx = rng.uniform(-40, 40, n)
        by = rng.uniform(-30, 30, n)
        off = rng.random(n) < np.where(bx > 0, 0.75, 0.25)          # selection: which moments are off camera
        d = pd.DataFrame(dict(match_id=mid, frame=np.arange(n), period=np.repeat([1, 2], n // 2), phase_id=0,
                              block="low_block", team_id=team, ball_x=bx, ball_y=by))
        for i in range(10):
            d[f"x{i}"] = -35 + 0.4 * (bx + 40) + 3 * i + rng.normal(0, 0.3, n) + np.where(off, bias, 0.0)
            d[f"y{i}"] = -20 + 4 * i + rng.normal(0, 0.3, n)
            d[f"d{i}"] = ~off
        rows.append(d)
    return pd.concat(rows, ignore_index=True)


def test_same_ball_position_removes_selection_only(monkeypatch):
    rng = np.random.default_rng(3)
    _, s = _run(monkeypatch, {m: _fake_ball(m, rng) for m in (1, 2, 3)})
    assert abs(s.gap_median) > 5                       # raw difference is all selection
    assert abs(s.matched_gap_median) < 0.5
    assert s.matched_gap_ci_lo < 0 < s.matched_gap_ci_hi


def test_same_ball_position_recovers_estimation_error(monkeypatch):
    rng = np.random.default_rng(4)
    _, s = _run(monkeypatch, {m: _fake_ball(m, rng, bias=3.0) for m in (1, 2, 3)})
    assert abs(s.matched_gap_median - (-3.0)) < 0.5    # on minus off = -bias at the same ball position
    assert s.matched_gap_ci_hi < 0


def test_own_matches_json_is_kept(tmp_path, monkeypatch):
    """A short user-made matches.json (other matches or leagues) must not be replaced by SkillCorner's list."""
    from backline import data
    monkeypatch.setenv("BACKLINE_DATA", str(tmp_path))
    (tmp_path / "matches.json").write_text('[{"id": 1996435}]')
    assert data.match_ids() == [1996435]


def test_own_frames_without_skillcorner_files():
    """trust.check on a user's own frame table (another provider), no download and no monkeypatching."""
    import pytest
    rng = np.random.default_rng(5)
    df = pd.concat([_fake(m, rng, off_share=0.5) for m in (1, 2, 3)], ignore_index=True)
    uses, fn = trust.METRICS["back-line height (m from goal)"]
    s = trust.check(fn, uses, blocks=("low_block",), frames=df).iloc[0]
    assert abs(s.gap_median - (-5.0)) < 0.3 and s.team_matches == 12
    with pytest.raises(ValueError, match="missing columns"):
        trust.check(fn, uses, frames=df.drop(columns="d3"))


def test_own_frames_are_validated():
    """A wrong on-camera flag used to read as 100% coverage (strings and None are truthy/falsy in surprising ways)."""
    import pytest
    rng = np.random.default_rng(6)
    df = pd.concat([_fake(m, rng, off_share=0.5) for m in (1, 2, 3)], ignore_index=True)
    uses, fn = trust.METRICS["back-line height (m from goal)"]
    ok = trust.check(fn, uses, blocks=("low_block",), frames=df).iloc[0]
    for bad in ("False", None, 2):
        with pytest.raises(ValueError, match="boolean"):
            trust.check(fn, uses, frames=df.assign(d0=bad))
    as_int = df.copy()                                       # 0/1 flags are accepted and mean the same
    for i in range(10):
        as_int[f"d{i}"] = as_int[f"d{i}"].astype(int)
    assert abs(trust.check(fn, uses, blocks=("low_block",), frames=as_int).iloc[0].coverage - ok.coverage) < 1e-12
    with pytest.raises(ValueError, match="block"):
        trust.check(fn, uses, frames=df.assign(block="mid"))
    with pytest.raises(ValueError, match="empty"):
        trust.check(fn, uses, frames=df.iloc[:0])
    dup = df.set_index(np.zeros(len(df), dtype=int))         # a concatenated table with a repeated index
    again = trust.check(fn, uses, blocks=("low_block",), frames=dup).iloc[0]
    assert abs(again.gap_median - ok.gap_median) < 1e-12 and again.team_matches == ok.team_matches


def test_fixed_sample_steps_and_pair_order(monkeypatch):
    """The same team-matches at every step: selection only goes from a large difference to ~0; a real off-camera
    error keeps its sign (no flips). Pair counting is checked on a known order."""
    rng = np.random.default_rng(3)
    v, s = _run(monkeypatch, {m: _fake_ball(m, rng) for m in (1, 2, 3)})
    assert s.fixed_n == s.team_matches_matched == len(v)
    assert abs(s.fixed_gap_median) > 5 and abs(s.fixed_matched_median) < 0.5
    assert s.fixed_matched_median == s.matched_gap_median   # same sample here, so the same number
    rng = np.random.default_rng(4)
    v, s = _run(monkeypatch, {m: _fake_ball(m, rng, bias=3.0) for m in (1, 2, 3)})
    assert s.fixed_sign_flips == 0 and s.fixed_gap_median < 0 and s.fixed_matched_median < 0
    assert 0 <= s.pairs_swapped <= s.pairs <= len(v) * (len(v) - 1) // 2
    a, b = np.array([1.0, 2.0, 3.0, 4.0]), np.array([1.0, 3.0, 2.0, 4.0])
    assert trust._swapped(a, b) == (1, 6) and trust._swapped(a, a) == (0, 6)


def _rows(n, **cols):
    """Team-match rows as `team_values` returns them, for exact checks of `summarise`."""
    base = dict(match_id=np.arange(n) // 2, team_id=np.arange(n) % 5, block="low_block", seconds=600.0,
                seconds_seen=300.0, seconds_off=300.0, seconds_matched=200.0, half1=np.nan, half2=np.nan)
    return pd.DataFrame({**base, **cols})


def test_fixed_rows_are_the_same_at_every_step():
    """Ten team-matches; one has no matched value, one no shared-cell value, one no off-camera value. The steps,
    the sign flips and the end point must all come from the seven that have everything."""
    seen = np.array([10.0, 11, 12, 13, 14, 15, 16, 17, 18, 19])
    off = seen + np.array([2.0, 2, 2, 2, -1, -1, 3, 3, 3, np.nan])       # on - off: -2 x4, +1 x2, -3 x3, NaN
    matched = np.array([1.0, 1, 1, -1, 1, -1, 0.0, np.nan, 2, 2])
    seen_sh = seen + 0.5
    off_sh = seen.copy(); off_sh[8] = np.nan                               # shared-cell step missing for row 8
    s = trust.summarise(_rows(10, seen=seen, off=off, matched=matched, seen_shared=seen_sh, off_shared=off_sh)).iloc[0]
    assert s.team_matches_compared == 9 and s.team_matches_matched == 9
    assert s.fixed_n == 7                                                  # rows 0-6
    assert s.fixed_gap_median == -2.0 and s.fixed_shared_median == 0.5 and s.fixed_matched_median == 1.0
    assert s.fixed_sign_flips == 4            # rows 0,1,2 (- to +) and 5 (+ to -); row 6 ends at exactly 0: not counted
    assert s.matched_gap_median == 1.0                                     # 9 rows: 1,1,1,-1,1,-1,0,2,2
    assert (s.pairs_swapped, s.pairs) == (3, 34)   # 9 compared rows: 36 pairs, 2 tied off camera, 3 in another order


def test_pairs_out_of_order_counts_ties_and_small_samples():
    seen = np.arange(7.0)
    s = trust.summarise(_rows(7, seen=seen, off=-seen, matched=np.nan, seen_shared=np.nan, off_shared=np.nan)).iloc[0]
    assert (s.pairs_swapped, s.pairs) == (21, 21) and np.isnan(s.rank_rho)   # 7 team-matches: counted, no rho
    assert s.fixed_n == 0 and np.isnan(s.fixed_matched_median) and s.fixed_sign_flips == 0
    off = seen.copy(); off[1] = off[0]                                     # one tie off camera
    s = trust.summarise(_rows(7, seen=seen, off=off, matched=np.nan, seen_shared=np.nan, off_shared=np.nan)).iloc[0]
    assert (s.pairs_swapped, s.pairs) == (0, 20)


def test_arguments_and_repeated_frames_are_refused():
    import pytest
    rng = np.random.default_rng(8)
    df = pd.concat([_fake(m, rng, off_share=0.5) for m in (1, 2, 3)], ignore_index=True)
    uses, fn = trust.METRICS["back-line height (m from goal)"]
    ok = trust.team_values(fn, uses, blocks=("low_block",), frames=df)
    once = trust.team_values(fn, iter([0, 1, 2, 3]), blocks=("low_block",), frames=df)   # an iterator is read once
    assert np.allclose(once.seconds_seen, ok.seconds_seen) and np.allclose(once.seen, ok.seen)
    for bad in ([], [10], [-1], [0.5]):
        with pytest.raises(ValueError, match="uses"):
            trust.team_values(fn, bad, frames=df)
    for bad in ((), ("mid",)):
        with pytest.raises(ValueError, match="blocks"):
            trust.team_values(fn, uses, blocks=bad, frames=df)
    with pytest.raises(ValueError, match="no rows in blocks"):
        trust.check(fn, uses, blocks=("high_block",), frames=df)
    with pytest.raises(ValueError, match="repeats"):                       # doubled frames would double the seconds
        trust.check(fn, uses, frames=pd.concat([df, df], ignore_index=True))


def test_quote_says_what_it_compares(monkeypatch):
    def fake(fn, uses, matches=None, **k):
        return pd.DataFrame([
            dict(team_id=1, block="low_block", seconds=300.0, seconds_seen=59.96, seen=np.nan, off=np.nan, matched=np.nan),
            dict(team_id=1, block="medium_block", seconds=500.0, seconds_seen=372.0, seen=36.34, off=41.33, matched=2.06),
            dict(team_id=1, block="high_block", seconds=400.0, seconds_seen=200.0, seen=50.0, off=52.0, matched=-0.03)])
    monkeypatch.setattr(trust, "team_values", fake)
    low, mid, high = trust.quote(1, 1, "Sydney FC")
    assert "60.0 s of 300 s - under 60 s" in low                           # never "60 s ... under 60 s"
    assert "at least one of the four estimated it reads 41.3 m" in mid and "on-camera line is 2.1 m higher" in mid
    assert "the two are level" in high and "deeper" not in high            # 0.0 m gets no direction
    assert trust.quote(1, 99) == []                                        # a team that did not play
