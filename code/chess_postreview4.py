"""Third set of post-review sensitivity analyses (deviations log D12). Exploratory, not preregistered; the registered tests are not altered.

  python 02_code/chess_postreview4.py --dir 03_work/chess_2026-07 --out 04_output/postreview4_2026-07

A. Quitting by abandonment. A loss on time is classed as an abandonment when, at the final position of the game, the player still had
   a large share of the starting time (definition 1: at least 25% and at least 10 seconds; definition 2: at least 50% and at least 10 seconds).
   The event is then "resignation or abandonment"; the value model is refitted without the games the player resigned or abandoned.
   Reported: level ratio (K1), slope difference (K2), standardised share (K4), players without any such event (K5), endings of lost games by band.
B. Same value, same state? Composition of positions near V = 0.05 and V = 0.40 by rating band, and the top-to-bottom hazard ratio within
   cells of engine evaluation, both clocks and side to move (Mantel-Haenszel rate ratio).
C. Selection into evaluated games. Positions are reweighted by the inverse share of evaluated games in cells of time control, rating band of the
   game, ending and game length (from cell_counts.csv, all games of the month); K1, K2 and K4 are recomputed with these weights.
Intervals: bootstrap over 40 player groups, 500 replications, conditional on the fitted values (as registered)."""
import os, sys, glob, json, math, argparse
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chess_hazard import VF, BL, band
from chess_postreview import fit_vu, logit_fit, sig, NB

NG = 40; CAP = 1200000; NREP = int(os.environ.get('HAZARD_BOOT', '500'))
GB = dict(max_iter=150, learning_rate=0.1, max_leaf_nodes=63, min_samples_leaf=200, l2_regularization=1.0, random_state=29)
ci = lambda x: [float(z) for z in np.percentile(x, [0.5, 99.5])]

def fit(d, own, seed=29):
    from sklearn.ensemble import HistGradientBoostingRegressor
    X = d[VF].astype('float32'); y = d.y.values; fold = pd.factorize(d.gid)[0] % 5; v = np.zeros(len(d)); rng = np.random.default_rng(seed)
    for k in range(5):
        tr = np.flatnonzero((fold != k) & ~own); te = np.flatnonzero(fold == k)
        if len(tr) > CAP: tr = rng.choice(tr, CAP, replace=False)
        v[te] = np.clip(HistGradientBoostingRegressor(**GB).fit(X.iloc[tr], y[tr]).predict(X.iloc[te]), 0, 1)
    return v

def profile(v, b, e, grp, wp=None, rng=None):
    """K1, K2, K4 with optional position weights; group bootstrap on aggregated cells."""
    wp = np.ones(len(v)) if wp is None else wp; rng = rng or np.random.default_rng(2026); lv = np.log(v + 0.02)
    vb = np.searchsorted(np.quantile(v, np.linspace(0, 1, NB + 1)[1:-1]), v, side='right'); dec = np.searchsorted(np.quantile(v, np.linspace(0.1, 0.9, 9)), v, side='right')
    i1 = (grp * 4 + b) * NB + vb; i2 = (grp * 4 + b) * 10 + dec; sh = (NG, 4, NB); s2 = (NG, 4, 10)
    N = np.bincount(i1, wp, NG * 4 * NB).reshape(sh); E = np.bincount(i1, wp * e, NG * 4 * NB).reshape(sh); SX = np.bincount(i1, wp * lv, NG * 4 * NB).reshape(sh)
    DN = np.bincount(i2, wp, NG * 40).reshape(s2); DE = np.bincount(i2, wp * e, NG * 40).reshape(s2)
    def one(w, init=None):
        n = np.tensordot(w, N, 1); ee = np.tensordot(w, E, 1); x = np.tensordot(w, SX, 1) / np.maximum(n, 1e-9); t = logit_fit(n, ee, x, init)
        hr = lambda vv: float(sig(t[3] + t[7] * math.log(vv + 0.02)) / sig(t[0] + t[4] * math.log(vv + 0.02)))
        dn = np.tensordot(w, DN, 1); de = np.tensordot(w, DE, 1); wts = dn.sum(0) / dn.sum(); hz = de / np.maximum(dn, 1e-9); s = (hz[:, 5:] * wts[5:]).sum(1) / np.maximum((hz * wts).sum(1), 1e-12)
        rd = [float(hz[3, k] / max(hz[0, k], 1e-12)) for k in (0, 3, 6, 9)]
        return t, [hr(0.05), hr(0.40), float(t[7] - t[4]), float(s[0] - s[3])] + rd
    t0, est = one(np.ones(NG)); B = np.array([one(np.bincount(rng.integers(0, NG, NG), minlength=NG).astype(float), t0)[1] for _ in range(NREP)])
    names = ['K1_ratio_V0.05', 'K1_ratio_V0.40', 'K2_slope_top_minus_bottom', 'K4_share_bottom_minus_top', 'raw_ratio_decile_1', 'raw_ratio_decile_4', 'raw_ratio_decile_7', 'raw_ratio_decile_10']
    return {k: {'est': est[i], 'ci99': ci(B[:, i])} for i, k in enumerate(names)}

def never(d, b, e, grp, rng):
    pl = pd.DataFrame({'p': d.player.values, 'b': b, 'e': e, 'g': grp}).groupby('p').agg(ev=('e', 'sum'), n=('e', 'size'), b=('b', 'first'), g=('g', 'first')); pl = pl[pl.n >= 100]; o = {}
    z = np.zeros((NG, 4)); m = np.zeros((NG, 4)); np.add.at(z, (pl.g.values, pl.b.values), (pl.ev.values == 0).astype(float)); np.add.at(m, (pl.g.values, pl.b.values), 1.0)
    f = lambda w: (w @ z) / np.maximum(w @ m, 1e-9); s0 = f(np.ones(NG)); B = np.array([f(np.bincount(rng.integers(0, NG, NG), minlength=NG).astype(float)) for _ in range(NREP)])
    for k in range(4): o[BL[k]] = {'players': int(m[:, k].sum()), 'share_without_event': float(s0[k]), 'ci99': ci(B[:, k])}
    o['bottom_minus_top'] = {'d': float(s0[0] - s0[3]), 'ci99': ci(B[:, 0] - B[:, 3])}; return o

def run(a):
    fs = sorted(glob.glob(os.path.join(a.dir, 'hazard_parts', 'hazard_*.parquet'))); R = {'note': __doc__.split('\n')[0], 'dir': a.dir, 'boot': NREP, 'speeds': {}}
    cc = pd.read_csv(os.path.join(a.dir, 'cell_counts.csv')); cc = cc.pivot_table(index=['speed', 'band', 'cls', 'len_bin10'], columns='has_eval', values='n', aggfunc='sum', fill_value=0)
    for sp in ['bullet', 'blitz', 'rapid']:
        d = pd.concat((pd.read_parquet(f, filters=[('speed', '==', sp)]) for f in fs), ignore_index=True); b = band(d.elo.values).astype(int); e = d.event.values.astype(float); grp = (d.player.values % np.uint64(NG)).astype(int)
        own = ((d.cls == 'resign') & (d.y == 0)).values; rng = np.random.default_rng(2026); v, _ = fit_vu(d, 29); v = v.astype(float); S = {'n_positions': int(len(d)), 'registered_event': profile(v, b, e, grp, rng=rng)}
        # ---------- A. abandonment
        final = (d.plies_left.values == 0); tl = ((d.cls == 'time') & (d.y == 0)).values; A = {}
        gk = pd.factorize(d.gid.values.astype(str) + '|' + d.player.values.astype(str))[0]
        for name, thr in (('def1_share25', 0.25), ('def2_share50', 0.50)):
            ab_pos = final & tl & (d.clk_share.values >= thr) & (d.clk.values >= 10); gflag = np.zeros(gk.max() + 1, bool); gflag[gk[ab_pos]] = True; ab_game = gflag[gk]
            e2 = np.maximum(e, ab_pos.astype(float)); own2 = own | ab_game; o = {'abandonment_events': int(ab_pos.sum()), 'resignation_events': int(e.sum()), 'by_band': {}}
            lostg = pd.DataFrame({'k': gk, 'b': b, 'cls': d.cls.values, 'y': d.y.values, 'ab': ab_game, 'fin_tl': final & tl}).groupby('k').agg(b=('b', 'first'), cls=('cls', 'first'), y=('y', 'first'), ab=('ab', 'first'), fin=('fin_tl', 'max')); lostg = lostg[lostg.y == 0]
            for k in range(4):
                q = lostg[lostg.b == k]; n_ = max(len(q), 1); tlq = q[q.cls == 'time']
                o['by_band'][BL[k]] = {'lost_player_games_with_at_risk_position': int(len(q)), 'share_resigned': float((q.cls == 'resign').mean()), 'share_mated': float((q.cls == 'mate').mean()), 'share_lost_on_time': float(len(tlq) / n_), 'share_abandoned': float(q.ab.sum() / n_),
                                       'share_resigned_or_abandoned': float(((q.cls == 'resign') | q.ab).mean()), 'time_losses_with_final_position_at_risk': int(tlq.fin.sum()), 'of_these_abandoned': float(tlq.ab.sum() / max(tlq.fin.sum(), 1))}
            o['broad_event_registered_VU'] = profile(v, b, e2, grp, rng=rng); v2 = fit(d, own2); o['broad_event_refitted_VU'] = profile(v2, b, e2, grp, rng=rng)
            o['players_without_event_100plus'] = never(d, b, e2, grp, rng); A[name] = o
        S['A_abandonment'] = A; S['players_without_resignation_100plus'] = never(d, b, e, grp, rng)
        # ---------- B. composition and within-cell ratio
        Bo = {}; cpb = np.digitize(d.cp.values, [-1200, -900, -700, -500]); ocb = np.digitize(d.clk_opp_share.values, [0.1, 0.25, 0.5]); wcb = np.digitize(d.clk_share.values, [0.1, 0.25, 0.5])
        for lab, lo, hi in (('V_0.03_0.07', .03, .07), ('V_0.30_0.50', .30, .50)):
            m = (v >= lo) & (v <= hi); comp = {}
            for k in range(4):
                q = d[m & (b == k)]
                comp[BL[k]] = {'positions': int(len(q)), 'hazard': float(q.event.mean()) if len(q) else None, 'mean_evaluation_pawns': float(q.cp.mean() / 100), 'share_forced_mate': float(q.mate_against.mean()), 'mean_own_clock_share': float(q.clk_share.mean()), 'mean_opponent_clock_share': float(q.clk_opp_share.mean()),
                               'share_opponent_clock_below_10pct': float((q.clk_opp_share < 0.1).mean()), 'share_own_clock_below_10pct': float((q.clk_share < 0.1).mean()), 'mean_rating_difference': float(q.elo_diff.mean()), 'mean_ply': float(q.ply.mean()), 'share_player_to_move': float(q.stm.mean())}
            mm = m & ((b == 0) | (b == 3)); st = ((cpb * 4 + ocb) * 4 + wcb) * 2 + d.stm.values.astype(int); st = (st * 2 + d.mate_against.values.astype(int))[mm]; ns = int(st.max()) + 1 if mm.any() else 1; top = (b[mm] == 3).astype(int); g_ = grp[mm]; e_ = e[mm]
            idx = (g_ * ns + st) * 2 + top; Nn = np.bincount(idx, minlength=NG * ns * 2).reshape(NG, ns, 2); Ee = np.bincount(idx, e_, NG * ns * 2).reshape(NG, ns, 2)
            def mh(w):
                n = np.tensordot(w, Nn, 1); ee = np.tensordot(w, Ee, 1); T = np.maximum(n.sum(1), 1e-9); return float((ee[:, 1] * n[:, 0] / T).sum() / max((ee[:, 0] * n[:, 1] / T).sum(), 1e-12))
            r0 = mh(np.ones(NG)); Bm = [mh(np.bincount(rng.integers(0, NG, NG), minlength=NG).astype(float)) for _ in range(NREP)]
            n_all = Nn.sum(0); raw = float((Ee[:, :, 1].sum() / max(Nn[:, :, 1].sum(), 1)) / max(Ee[:, :, 0].sum() / max(Nn[:, :, 0].sum(), 1), 1e-12))
            Bo[lab] = {'composition_by_band': comp, 'raw_ratio_top_vs_bottom': raw, 'within_cell_ratio_top_vs_bottom': {'est': r0, 'ci99': ci(Bm)}, 'cells_with_both_bands': int(((n_all[:, 0] > 0) & (n_all[:, 1] > 0)).sum()), 'cells': 'evaluation (5 bins) x opponent clock share (4) x own clock share (4) x side to move x forced mate'}
        S['B_same_value_same_state'] = Bo
        # ---------- C. inverse-probability weights for selection into evaluated games
        gb = band(d.elo.values - d.elo_diff.values / 2).astype(int); lb = np.minimum((d.ply.values + d.plies_left.values) // 10, 30).astype(int); key = pd.MultiIndex.from_arrays([np.full(len(d), sp), np.array(BL)[gb], d.cls.values, lb])
        c1 = cc.reindex(key); tot = (c1[0] + c1[1]).values.astype(float); ev = c1[1].values.astype(float); okw = np.isfinite(tot) & (ev > 0); wp = np.where(okw, tot / np.maximum(ev, 1), np.nan); cap = np.nanpercentile(wp, 99); wp = np.where(okw, np.minimum(wp, cap), np.nanmedian(wp))
        S['C_reweighted_to_all_games'] = {'profile': profile(v, b, e, grp, wp=wp, rng=rng), 'weights': {'share_positions_matched_to_a_cell': float(okw.mean()), 'median': float(np.median(wp)), 'p01_p99': [float(x) for x in np.percentile(wp, [1, 99])], 'capped_at_p99': float(cap),
                                          'mean_weight_by_band': {BL[k]: float(wp[b == k].mean()) for k in range(4)}, 'mean_weight_by_ending': {str(c): float(wp[d.cls.values == c].mean()) for c in pd.unique(d.cls.values)}}}
        R['speeds'][sp] = S; json.dump(R, open(a.out + '.json', 'w'), indent=1); print(f'[postreview4] {sp} done ({len(d):,} positions)', file=sys.stderr, flush=True)
    f2 = lambda q: f"{q['est']:.3f} [{q['ci99'][0]:.3f}, {q['ci99'][1]:.3f}]"; L = ['# Post-review sensitivity, third set (exploratory, D12)\n']
    for sp, S in R['speeds'].items():
        L += [f'## {sp}\n', '| analysis | K1 at 0.05 | K1 at 0.40 | K2 | K4 | raw ratio deciles 1, 4, 7, 10 |', '|---|---|---|---|---|---|']
        rows = [('registered event', S['registered_event'])] + [(f'resignation or abandonment, {n}, registered V_U', A['broad_event_registered_VU']) for n, A in S['A_abandonment'].items()] + [(f'resignation or abandonment, {n}, refitted V_U', A['broad_event_refitted_VU']) for n, A in S['A_abandonment'].items()] + [('reweighted to all games', S['C_reweighted_to_all_games']['profile'])]
        for lab, p in rows: L.append(f"| {lab} | {f2(p['K1_ratio_V0.05'])} | {f2(p['K1_ratio_V0.40'])} | {f2(p['K2_slope_top_minus_bottom'])} | {f2(p['K4_share_bottom_minus_top'])} | " + ', '.join(f"{p[f'raw_ratio_decile_{k}']['est']:.2f}" for k in (1, 4, 7, 10)) + ' |')
        L += ['', '| definition | band | lost games | resigned | abandoned | resigned or abandoned | lost on time | mated | players 100+ without event |', '|---|---|---|---|---|---|---|---|---|']
        for n, A in S['A_abandonment'].items():
            for k in BL: q = A['by_band'][k]; L.append(f"| {n} | {k} | {q['lost_player_games_with_at_risk_position']:,} | {q['share_resigned']:.3f} | {q['share_abandoned']:.3f} | {q['share_resigned_or_abandoned']:.3f} | {q['share_lost_on_time']:.3f} | {q['share_mated']:.3f} | {A['players_without_event_100plus'][k]['share_without_event']:.3f} |")
            dd = A['players_without_event_100plus']['bottom_minus_top']; L.append(f"| {n} | bottom minus top | | | | | | | {dd['d']:.3f} [{dd['ci99'][0]:.3f}, {dd['ci99'][1]:.3f}] |")
        L += ['', '| value window | raw ratio | within-cell ratio | band | evaluation | forced mate | own clock share | opp clock share | opp clock <10% | rating diff | ply |', '|---|---|---|---|---|---|---|---|---|---|---|']
        for lab, Bq in S['B_same_value_same_state'].items():
            for k in BL: q = Bq['composition_by_band'][k]; L.append(f"| {lab} | {Bq['raw_ratio_top_vs_bottom']:.2f} | {f2(Bq['within_cell_ratio_top_vs_bottom'])} | {k} | {q['mean_evaluation_pawns']:.2f} | {q['share_forced_mate']:.3f} | {q['mean_own_clock_share']:.3f} | {q['mean_opponent_clock_share']:.3f} | {q['share_opponent_clock_below_10pct']:.3f} | {q['mean_rating_difference']:.0f} | {q['mean_ply']:.0f} |")
        L.append('')
    open(a.out + '.md', 'w').write('\n'.join(L)); print(f'[postreview4] wrote {a.out}.json and .md', file=sys.stderr)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--dir', required=True); ap.add_argument('--out', required=True); run(ap.parse_args())
