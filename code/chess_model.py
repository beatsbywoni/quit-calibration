#!/usr/bin/env python3
"""Study 1 analysis (preregistration v1.0, sections 3.3 to 3.7): outcome models, G, H1 to H5.
Needs numpy, pandas, pyarrow, scikit-learn.

  python3 02_code/chess_model.py --dir 03_work/chess_2026-09 --out 04_output/chess_2026-09 [--boot 2000]

G_L / G_U: cross-fitted (5 folds by game) expected score of the resigner at the final position, from gradient-boosted
models trained on one random position per game: L on all games, U on games that did not end by resignation.
Estimates are reweighted from evaluated games to all games by speed x rating band x ending class x game-length decile.
Implemented here: H1, H2, H3, H4a, H4b, H5 descriptives, calibration, secondary shares, and the secondary analyses:
  share of the forgone score that comes from wins on time (cross-fitted model of winning by time forfeit),
  implied price of time (forgone rating points per minute saved; exploratory),
  within-player selection check, sensitivity bound, and the local-engine validation comparison
  (the last one only if parts/engresign_*.parquet exists; see chess_stage_b.py --engine-sample)."""
import os, sys, json, glob, argparse
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.isotonic import IsotonicRegression
SPEEDS = ['bullet', 'blitz', 'rapid', 'classical']
FEATS = ['cp', 'mate_for', 'mate_against', 'mate_dist', 'elo', 'elo_diff', 'clk', 'clk_opp', 'clk_share', 'clk_opp_share', 'inc', 'base', 'ply', 'stm', 'mat', 'mat_opp']
ap = argparse.ArgumentParser(); ap.add_argument('--dir', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--boot', type=int, default=2000); ap.add_argument('--min-leaf', type=int, default=200); ap.add_argument('--iters', type=int, default=300)
a = ap.parse_args(); os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True); rng = np.random.default_rng(29)
def load(name, speed, cols=None):
    fs = sorted(glob.glob(os.path.join(a.dir, 'parts', f'{name}_*.parquet')))
    ds = [pd.read_parquet(f, columns=cols, filters=[('speed', '==', speed)]) for f in fs]
    ds = [d for d in ds if len(d)]
    return pd.concat(ds, ignore_index=True) if ds else pd.DataFrame(columns=cols or [])
def gbm(): return HistGradientBoostingClassifier(max_iter=a.iters, learning_rate=0.08, max_leaf_nodes=63, min_samples_leaf=a.min_leaf, l2_regularization=1.0, early_stopping=False, random_state=29)
def fit(df):
    w = df[df.y == 1]; l = df[df.y == 0]; d = df[df.y == 0.5]
    X = pd.concat([w[FEATS], l[FEATS], d[FEATS], d[FEATS]]); y = np.r_[np.ones(len(w)), np.zeros(len(l)), np.ones(len(d)), np.zeros(len(d))]
    sw = np.r_[np.ones(len(w) + len(l)), np.full(2 * len(d), 0.5)]
    return gbm().fit(X, y, sample_weight=sw)
def fit_time(df):          # probability that the player wins on time (model L: all games)
    return gbm().fit(df[FEATS], ((df.cls == 'time') & (df.y == 1)).astype(int))
def fit_rem(df):           # median clock time still used after the position, games played to the end
    d = df[(df.cls != 'resign') & df.rem_s.notna()]
    return HistGradientBoostingRegressor(loss='quantile', quantile=0.5, max_iter=a.iters, learning_rate=0.08, max_leaf_nodes=63, min_samples_leaf=a.min_leaf, random_state=29).fit(d[FEATS], d.rem_s)
def gamma_for(p, w, target=0.05):      # odds deflation needed to bring the weighted mean down to the target
    if np.average(p, weights=w) <= target: return 1.0
    lo, hi = 1.0, 1e6
    for _ in range(60):
        g = (lo * hi) ** 0.5
        if np.average(p / (p + g * (1 - p)), weights=w) > target: lo = g
        else: hi = g
    return float(g)
def band(e): return np.select([e < 1200, e < 1600, e < 2000], ['<1200', '1200-1599', '1600-1999'], '2000+')
# reweighting cells from stage A
cc = pd.read_csv(os.path.join(a.dir, 'cell_counts.csv')); tot = cc.groupby('len_bin10').n.sum().sort_index()
mid = (tot.cumsum() - tot / 2) / tot.sum(); dec = (mid * 10).astype(int).clip(0, 9); cc['dec'] = cc.len_bin10.map(dec)
cw = cc.groupby(['speed', 'band', 'cls', 'dec', 'has_eval']).n.sum().unstack('has_eval').fillna(0)
cw['w'] = (cw.get(0, 0) + cw.get(1, 0)) / cw.get(1, np.nan); wmap = cw['w'].to_dict()
def weights(df):
    avg = df.elo.values - df.elo_diff.values / 2.0; d = (df.last_ply.values // 10).clip(max=30)
    keys = zip(df.speed.values, band(avg), df.cls.values, pd.Series(d).map(dec).values)
    w = np.array([wmap.get(k, np.nan) for k in keys]); return np.where(np.isfinite(w), w, np.nanmedian(w) if np.isfinite(w).any() else 1.0)
def reli(p, y):
    b = np.minimum((p * 10).astype(int), 9); return [[int(k), int((b == k).sum()), float(p[b == k].mean()), float(y[b == k].mean())] for k in range(10) if (b == k).any()]
def cidx(player): u, inv = np.unique(player, return_inverse=True); return inv, len(u)
def boot(inv, C, cols, stat, B):
    agg = [np.bincount(inv, weights=c, minlength=C) for c in cols]; out = np.empty(B)
    for b in range(B):
        cnt = np.bincount(rng.integers(0, C, C), minlength=C); out[b] = stat(*[cnt @ g for g in agg])
    return [float(v) for v in np.nanpercentile(out, [0.5, 99.5])]
R = {'speeds': {}, 'calibration': {}, 'notes': []}; allres = []; pers = {}
for sp in SPEEDS:
    tr = load('train', sp)
    if len(tr) < 1000: R['notes'].append(f'{sp}: too few training positions ({len(tr)})'); continue
    rs = load('resign', sp); th = load('trail', sp, cols=['gid', 'speed', 'fold', 'ply'] + [c for c in FEATS if c != 'ply']); er = load('engresign', sp); er2 = load('engresignscaled', sp)
    if not len(er): er = rs.iloc[:0].copy()          # month without an engine sample: empty frame with the same columns
    if not len(er2): er2 = rs.iloc[:0].copy()
    for d in (rs, er, er2): d['GL'] = np.nan; d['GU'] = np.nan; d['TL'] = np.nan; d['rem_med'] = np.nan
    th['GL'] = np.float32(np.nan)
    print(f'[model] {sp}: {len(tr):,} training positions, {len(rs):,} resignations, {len(th):,} trailing positions loaded', file=sys.stderr, flush=True)
    oof = pd.DataFrame({'y': tr.y.values, 'cls': tr.cls.values, 'pL': np.nan, 'pU': np.nan})
    for k in range(5):
        trk = tr[tr.fold != k]; mL = fit(trk); mU = fit(trk[trk.cls != 'resign'])
        i = (tr.fold == k).values
        oof.loc[i, 'pL'] = mL.predict_proba(tr.loc[i, FEATS])[:, 1]; oof.loc[i, 'pU'] = mU.predict_proba(tr.loc[i, FEATS])[:, 1]
        mT = fit_time(trk); mR = fit_rem(trk)
        for d in (rs, th, er, er2):
            j = np.flatnonzero((d.fold == k).values)
            for b0 in range(0, len(j), 2000000):          # predict in batches to bound memory
                jb = j[b0:b0 + 2000000]; Xb = d.iloc[jb][FEATS]
                d.iloc[jb, d.columns.get_loc('GL')] = mL.predict_proba(Xb)[:, 1].astype(d['GL'].dtype)
                if d is not th: d.iloc[jb, d.columns.get_loc('GU')] = mU.predict_proba(Xb)[:, 1]
        for d in (rs, er):
            j = (d.fold == k).values
            if j.any(): d.loc[j, 'TL'] = mT.predict_proba(d.loc[j, FEATS])[:, 1]; d.loc[j, 'rem_med'] = mR.predict(d.loc[j, FEATS])
        print(f'[model] {sp} fold {k} done ({len(trk):,} training positions)', file=sys.stderr, flush=True)
    po = oof[oof.cls != 'resign']; calU = reli(po.pU.values, po.y.values); calL = reli(oof.pL.values, oof.y.values)
    recal = any(n >= 1000 and abs(p - o) > 0.02 for _, n, p, o in calU)
    if recal:
        iso = IsotonicRegression(y_min=0, y_max=1, out_of_bounds='clip').fit(po.pU.values, po.y.values)
        rs['GU'] = iso.predict(rs.GU.values)
        if len(er): er['GU'] = iso.predict(er.GU.values)
    R['calibration'][sp] = {'model_U_played_on_games': calU, 'model_L_all_games': calL, 'isotonic_recalibration_applied_to_U': bool(recal)}
    rs['w'] = weights(rs); inv, C = cidx(rs.player.values); w = rs.w.values; x = rs.elo.values / 400.0
    ratio = lambda n, d: n / d
    r = {'n_resignations': len(rs), 'n_players': C, 'n_training_positions': len(tr)}
    for c, lab in (('GL', 'mean_GL'), ('GU', 'mean_GU'), ('lichess_win', 'mean_benchmark')):
        r[lab] = float(np.average(rs[c], weights=w)); r[lab + '_ci99'] = boot(inv, C, [w * rs[c].values, w], ratio, a.boot)
    r['unweighted_mean_GL'] = float(rs.GL.mean())
    gap = rs.GL.values - rs.lichess_win.values
    r['H1_gap'] = float(np.average(gap, weights=w)); r['H1_gap_ci99'] = boot(inv, C, [w * gap, w], ratio, a.boot)
    r['H1_supported'] = bool(r['H1_gap_ci99'][0] > 0.01 and r['mean_GL_ci99'][0] > 0.05)
    sl = lambda sw, sx, sy, sxx, sxy: (sw * sxy - sx * sy) / (sw * sxx - sx * sx)
    cols = [w, w * x, w * rs.GL.values, w * x * x, w * x * rs.GL.values]
    r['H2_slope_per_400'] = float(sl(*[c.sum() for c in cols])); r['H2_slope_ci99'] = boot(inv, C, cols, sl, a.boot)
    r['H2_supported'] = bool(r['H2_slope_ci99'][1] < -0.005)
    for t in (0.10, 0.20):
        r[f'share_GL>={t}'] = float(np.average(rs.GL >= t, weights=w)); r[f'share_GU>={t}'] = float(np.average(rs.GU >= t, weights=w))
    r['share_eval>=-1.00'] = float(np.average((rs.cp >= -100) & (rs.mate_against == 0), weights=w))
    r['by_band_mean_GL'] = {b: [int(m.sum()), float(np.average(rs.GL[m], weights=w[m]))] for b in ['<1200', '1200-1599', '1600-1999', '2000+'] for m in [band(rs.elo.values) == b] if m.any()}
    # H4b: within player, G_L after a lost previous game versus a non-lost one
    d = rs[rs.prev.isin(['L', 'N'])].copy(); d['x'] = (d.prev == 'L').astype(float)
    g = d.groupby('player'); d['xd'] = d.x - g.x.transform('mean'); d['yd'] = d.GL - g.GL.transform('mean')
    if (d.xd != 0).any():
        inv4, C4 = cidx(d.player.values); c4 = [(d.xd * d.yd).values, (d.xd * d.xd).values]
        r['H4b_delta_GL_after_loss'] = float(c4[0].sum() / c4[1].sum()); r['H4b_ci99'] = boot(inv4, C4, c4, ratio, a.boot)
        r['H4b_supported'] = bool(r['H4b_ci99'][0] > 0.005); r['H4b_n'] = int(len(d))
    # H5: hopeless persistence among losses ending by mate or time forfeit
    if len(th):
        th = th.sort_values(['gid', 'ply'], ascending=[True, False]); ok = (th.GL <= 0.02).values
        brk = (~ok).astype(int); run = th.assign(brk=brk).groupby('gid').brk.cumsum().values == 0
        own = th[run & (th.stm.values == 0)].groupby('gid').size()
        den = int(cc[(cc.speed == sp) & (cc.has_eval == 1) & cc.cls.isin(['mate', 'time'])].n.sum())
        pers[sp] = {'evaluated_losses_by_mate_or_time': den, 'with>=10_own_moves_at_GL<=0.02': int((own >= 10).sum()), 'share': float((own >= 10).sum() / den) if den else None}
    r['H5_early_share_GL>=0.20'] = r['share_GL>=0.2']; r['H5_persistence'] = pers.get(sp)
    # --- secondary analyses (section 3.4 and 3.6) ---
    S = {}
    tl = np.minimum(rs.TL.values, rs.GL.values)
    S['share_of_GL_from_time_wins'] = float(np.average(tl, weights=w) / np.average(rs.GL, weights=w))
    S['share_of_GL_from_time_wins_ci99'] = boot(inv, C, [w * tl, w * rs.GL.values], ratio, a.boot)
    S['sensitivity_gamma_to_reach_0.05'] = gamma_for(rs.GL.values, w)
    ok = (rs.rdiff.notna() & rs.rem_med.notna() & (rs.rem_med > 0)).values
    if ok.any():
        E = np.clip(1 / (1 + 10 ** (-rs.elo_diff.values / 400.0)), 0.05, 0.95); K = np.abs(rs.rdiff.values) / E
        pts = np.where(ok, K * rs.GL.values, 0.0); mins = np.where(ok, rs.rem_med.values / 60.0, 0.0); wk = w * ok
        S['implied_price_rating_points_per_minute'] = float((wk * pts).sum() / (wk * mins).sum())
        S['implied_price_ci99'] = boot(inv, C, [wk * pts, wk * mins], ratio, a.boot)
        S['mean_forgone_rating_points'] = float((wk * pts).sum() / wk.sum()); S['mean_minutes_saved'] = float((wk * mins).sum() / wk.sum()); S['n_price'] = int(ok.sum())
    # within-player selection check: own played-on positions with a model score in the same 0.02-wide bin
    own = pd.DataFrame({'player': tr.player.values, 'bin': np.floor(oof.pL.values / 0.02).astype(int), 'y': tr.y.values})[(tr.cls != 'resign').values]
    og = own.groupby(['player', 'bin']).y.agg(['sum', 'count']).rename(columns={'sum': 'ysum', 'count': 'n_own'})
    rg = pd.DataFrame({'player': rs.player.values, 'bin': np.floor(rs.GL.values / 0.02).astype(int), 'GL': rs.GL.values}).groupby(['player', 'bin']).GL.agg(['sum', 'count']).rename(columns={'sum': 'glsum', 'count': 'n_res'})
    mg = rg.join(og, how='inner').reset_index()
    if len(mg):
        mg['ybar'] = mg.ysum / mg.n_own; inv5, C5 = cidx(mg.player.values)
        c5 = [(mg.n_res * mg.ybar).values, mg.glsum.values, mg.n_res.values.astype(float)]
        S['selection_check'] = {'n_resignations_matched': int(mg.n_res.sum()), 'n_players': C5, 'mean_GL_matched': float(mg.glsum.sum() / mg.n_res.sum()),
                                'mean_own_played_on_score': float((mg.n_res * mg.ybar).sum() / mg.n_res.sum()),
                                'difference_own_minus_GL_ci99': boot(inv5, C5, c5, lambda ny, gl, n: ny / n - gl / n, a.boot)}
    w0 = np.maximum(w - 1.0, 0.0)                # reweights evaluated resignations to the unevaluated population
    for key, ee in (('engine_validation', er), ('engine_validation_bridge_scaled_exploratory', er2)):
        if len(ee):                              # local-engine validation: resignations without server evaluation
            S[key] = {'n_engine_sample': int(len(ee)), 'mean_GL_engine_sample': float(ee.GL.mean()),
                      'mean_GL_evaluated_reweighted_to_unevaluated': float(np.average(rs.GL, weights=w0)) if w0.sum() > 0 else None,
                      'share_GL>=0.10_engine_sample': float((ee.GL >= 0.10).mean()), 'share_GL>=0.10_reweighted': float(np.average(rs.GL >= 0.10, weights=w0)) if w0.sum() > 0 else None,
                      'mate_against_share_engine_sample': float(ee.mate_against.mean()), 'mate_against_share_evaluated_reweighted': float(np.average(rs.mate_against, weights=w0)) if w0.sum() > 0 else None}
    r['secondary'] = S
    pd.DataFrame({'gid': tr.gid.values, 'player': tr.player.values, 'cls': tr.cls.values, 'y': tr.y.values, 'pL': oof.pL.values, 'pU': oof.pU.values}).to_parquet(f'{a.out}_train_oof_{sp}.parquet', index=False)
    R['speeds'][sp] = r
    allres.append(rs[['gid', 'player', 'speed', 'elo', 'elo_diff', 'prev', 'cp', 'mate_against', 'clk', 'clk_opp', 'ply', 'lichess_win', 'GL', 'GU', 'TL', 'rem_med', 'rdiff', 'w']])
A = pd.concat(allres, ignore_index=True); A.to_parquet(a.out + '_resign_scores.parquet', index=False)
# H3: ordering of speeds, bootstrap over players across speeds
inv, C = cidx(A.player.values); H3 = {}; order = [s for s in SPEEDS if s in R['speeds']]
for s1, s2 in zip(order, order[1:]):
    m1 = (A.speed == s1).values; m2 = (A.speed == s2).values; w = A.w.values; g = A.GL.values
    st = lambda n1, d1, n2, d2: n1 / d1 - n2 / d2
    cols = [w * g * m1, w * m1, w * g * m2, w * m2]
    H3[f'{s1}-{s2}'] = {'diff': float(st(*[c.sum() for c in cols])), 'ci99': boot(inv, C, cols, st, a.boot)}
R['H3'] = {'adjacent_differences': H3, 'supported': bool(all(v['ci99'][0] > 0 for v in H3.values())) if H3 else None}
# H4a: within player, probability that a loss ends by resignation after a lost previous game (10% player sample, all games)
lp = os.path.join(a.dir, 'losses_sample.csv.gz')
if os.path.exists(lp):
    d = pd.read_csv(lp, dtype={'loser': 'uint64'}); d = d[d.prev.isin(['L', 'N'])].copy(); d['x'] = (d.prev == 'L').astype(float); d['y'] = (d.cls == 'resign').astype(float)
    d['g'] = d.loser.astype(str) + d.speed; gg = d.groupby('g'); d['xd'] = d.x - gg.x.transform('mean'); d['yd'] = d.y - gg.y.transform('mean')
    inv, C = cidx(d.loser.values); c = [(d.xd * d.yd).values, (d.xd * d.xd).values]
    R['H4a'] = {'delta_P_resign_after_loss': float(c[0].sum() / c[1].sum()), 'ci99': boot(inv, C, c, lambda n, dd: n / dd, a.boot), 'n_losses': int(len(d)), 'n_players': C,
                'raw': {k: float(v) for k, v in d.groupby('prev').y.mean().items()}}
    R['H4a']['supported'] = bool(R['H4a']['ci99'][0] > 0.005)
json.dump(R, open(a.out + '.json', 'w'), indent=1)
L = ['# Study 1 (chess) results\n', '| speed | n | mean G_L [99% CI] | mean G_U | benchmark | H1 gap [99% CI] | H1 | H2 slope/400 [99% CI] | H2 | G_L>=0.10 | G_L>=0.20 | eval>=-1.00 |', '|---|---|---|---|---|---|---|---|---|---|---|---|']
for sp, r in R['speeds'].items():
    L.append(f"| {sp} | {r['n_resignations']:,} | {r['mean_GL']:.4f} [{r['mean_GL_ci99'][0]:.4f}, {r['mean_GL_ci99'][1]:.4f}] | {r['mean_GU']:.4f} | {r['mean_benchmark']:.4f} | {r['H1_gap']:.4f} [{r['H1_gap_ci99'][0]:.4f}, {r['H1_gap_ci99'][1]:.4f}] | {r['H1_supported']} | {r['H2_slope_per_400']:.4f} [{r['H2_slope_ci99'][0]:.4f}, {r['H2_slope_ci99'][1]:.4f}] | {r['H2_supported']} | {r['share_GL>=0.1']:.4f} | {r['share_GL>=0.2']:.4f} | {r['share_eval>=-1.00']:.4f} |")
L += ['\n## H3 (speed ordering)\n', '```', json.dumps(R['H3'], indent=1), '```', '\n## H4a (10% player sample, all games)\n', '```', json.dumps(R.get('H4a'), indent=1), '```', '\n## H4b, H5, by rating band\n', '```',
      json.dumps({sp: {k: v for k, v in r.items() if k.startswith(('H4b', 'H5', 'by_band'))} for sp, r in R['speeds'].items()}, indent=1), '```',
      '\n## Secondary analyses (time wins, sensitivity bound, implied price, selection check, engine validation)\n', '```', json.dumps({sp: r.get('secondary') for sp, r in R['speeds'].items()}, indent=1), '```', '\n## Calibration (bin, n, mean predicted, observed)\n', '```', json.dumps(R['calibration'], indent=1), '```']
if R['notes']: L += ['\n## Notes\n'] + R['notes']
open(a.out + '.md', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L[:12]))
