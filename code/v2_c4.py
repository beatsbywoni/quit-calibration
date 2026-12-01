#!/usr/bin/env python3
"""v2 pilot, checks C4 and precision C2 for the design of the new study (blitz and rapid). Exploratory; see D26.
Needs numpy, pandas, pyarrow, scikit-learn, threadpoolctl. Run after v2_b12.py, v2_b34.py, v2_b67.py and v2_d24.py
for the same month.

  python3 02_code/v2_c4.py --dir 03_work/chess_2026-09 --out 04_output/v2/c4_2026-09
  python3 02_code/v2_c4.py --summary 04_output/v2/c4_2026-0*.json --out 04_output/v2/c4_summary

Game sample, positions with the player to move and V_own+ 0.20 or lower (V_own+ from v2_predVplus, written by v2_d24.py):
  H1   Mantel-Haenszel ratio of the top (2000+) to the bottom (<1200) band within quantile strata of V_own+ (10, 20, 50);
       logistic model with a restricted cubic spline of logit V_own+; slope per 400 rating points. Bound: V_U+ (features
       of V_own+, trained on games the player did not lose by resignation, cross-fitted, saved to v2_predVUplus).
       Sensitivity sets (0.10, 0.30, both sides to move) and strata assignments with the top band's V_own+ shifted by
       0.01 or 0.02 (size of the ratio that a calibration error of that size could produce). Count arrays by player
       group (player hash mod 40), band and stratum are saved; ratios and bootstrap intervals are computed in the
       summary step, also for two consecutive months pooled.
  ON3  calibration of V_own+: mean of (score - V_own+) by band and decile, positions played on; slope of the score on V_own+.
  ON4  slope of the hazard on logit V_own+ within each band.
  H5   hazard model with band intercepts, the spline, both clocks and the cues (had been winning: best evaluation so far
       +2.00 or better; previous game within 60 minutes lost; previous game within 60 minutes; change of winning chances by
       the opponent's last move as positive control), and least squares of (score - V_own+) on the cues, positions played on.
Player sample (player hash mod 10 = 0), same risk set; V_own+ and V_U+ for its positions come from one model each trained
on the game sample (cross-fitted values for positions in both samples). Expected resignations from a logistic model
without bands fitted on the game sample (spline of logit V_own+, both clocks). Per player and month: O, E, halves,
median rating, losses in the month (losses_sample), and the mean of (score - V_U+) over the player's risk-set positions in
games not lost by the player's resignation (per game, then per player). The summary step computes split-half and
month-to-month correlations of log((O + 0.5) / (E + 0.5)), raw and partial on a spline of rating, by band, with the
residual score added, and the slope of the propensity on log(1 + losses in the previous month)."""
import os, sys, json, glob, math, argparse, time, zlib
from statistics import NormalDist
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v2_b12 import VF, GB, CAP, BL, band
from v2_b5 import game_table, prior_stake, prev_month_dir
from v2_b67 import logit, ols, losses_activity

SPEEDS = ['blitz', 'rapid']; THR = 0.20; NG = 40; NREP = int(os.environ.get('V2_BOOT', '1000'))
COLS = ['gid', 'player', 'opp', 'speed', 'samp', 'ply', 'cp', 'mate_against', 'mate_dist', 'elo', 'elo_diff', 'clk', 'clk_opp', 'inc', 'base',
        'stm', 'mat', 'mat_opp', 'drop2', 'dur', 'event', 'cls', 'y', 'prev', 'best', 'opp_gain_last']
VFP = VF + ['S_f', 'S_miss', 'So_f', 'So_miss']
CUES = ['revB', 'prevL', 'sess', 'ogl_s']
Z99 = NormalDist().inv_cdf(0.995); ZSEC = NormalDist().inv_cdf(1 - 0.01 / 6); PHI = NormalDist().cdf
SESOI = math.log(1.10)

def log(msg): print(f'[c4] {time.strftime("%H:%M:%S")} {msg}', file=sys.stderr, flush=True)
def fl(x):
    try: x = float(x)
    except (TypeError, ValueError): return None
    return x if np.isfinite(x) else None
def lgV(v): v = np.clip(np.asarray(v, float), 0.005, 0.995); return np.log(v / (1 - v))
def rcs_knots(x):
    q = np.unique(np.round(np.percentile(x, [5, 27.5, 50, 72.5, 95]), 6)); return [float(t) for t in q]
def rcs(x, t):
    t = np.asarray(t, float); k = len(t); s = (t[-1] - t[0]) ** 2; cols = [x]
    for j in range(k - 2):
        cols.append((np.maximum(x - t[j], 0) ** 3 - np.maximum(x - t[k - 2], 0) ** 3 * (t[k - 1] - t[j]) / (t[k - 1] - t[k - 2])
                     + np.maximum(x - t[k - 1], 0) ** 3 * (t[k - 2] - t[j]) / (t[k - 1] - t[k - 2])) / s)
    return np.column_stack(cols)
def spl(v, kn, use_floor):
    v = np.asarray(v, float); S = rcs(lgV(v), kn); return np.column_stack([S, (v <= 0.005).astype(float)]) if use_floor else S
def keep_var(X, names, n_fixed):
    k = [j for j in range(X.shape[1]) if j < n_fixed or np.std(X[:, j]) > 1e-9]; return X[:, k], [names[j] for j in k]

def crossfit(d, train, feats, seed=29):
    from sklearn.ensemble import HistGradientBoostingRegressor
    rng = np.random.default_rng(seed); fold = pd.factorize(d.gid)[0] % 5; X = d[feats].to_numpy('float32'); y = d.y.values.astype('float32')
    v = np.zeros(len(d), dtype='float32')
    for k in range(5):
        tr = np.flatnonzero((fold != k) & train); te = np.flatnonzero(fold == k)
        if len(tr) > CAP: tr = np.sort(rng.choice(tr, CAP, replace=False))
        v[te] = np.clip(HistGradientBoostingRegressor(**GB).fit(X[tr], y[tr]).predict(X[te]), 0, 1)
    return v

def fitone(d, train, feats, seed=29):
    from sklearn.ensemble import HistGradientBoostingRegressor
    rng = np.random.default_rng(seed); tr = np.flatnonzero(train)
    if len(tr) > CAP: tr = np.sort(rng.choice(tr, CAP, replace=False))
    return HistGradientBoostingRegressor(**GB).fit(d[feats].to_numpy('float32')[tr], d.y.values[tr].astype('float32'))

def load(a, sp, samps):
    fs = sorted(glob.glob(os.path.join(a.dir, 'v2_parts', 'v2_*.parquet')))
    d = pd.concat((pd.read_parquet(f, columns=COLS, filters=[('speed', '==', sp), ('samp', 'in', samps)]) for f in fs), ignore_index=True)
    bb = np.maximum(d.base.values, 1); d['clk_share'] = (d.clk.values / bb).astype('float32'); d['clk_opp_share'] = (d.clk_opp.values / bb).astype('float32')
    d['band'] = band(d.elo.values).astype('int8'); return d

def attach(d, path, cols):
    p = pd.read_parquet(path)
    assert len(p) == len(d) and (p.gid.values == d.gid.values).all() and (p.player.values == d.player.values).all() and (p.ply.values == d.ply.values).all(), path
    for c in cols: d[c] = p[c].values

def add_stakes(d, s, med=None):
    d['S_pre'] = s.reindex(pd.MultiIndex.from_arrays([d.gid.values, d.player.values])).values
    d['So_pre'] = s.reindex(pd.MultiIndex.from_arrays([d.gid.values, d.opp.values])).values
    if med is None: med = float(np.nanmedian(d.S_pre.values))
    for c, cm in (('S_pre', 'S'), ('So_pre', 'So')):
        ok = np.isfinite(d[c].values); d[f'{cm}_miss'] = (~ok).astype('float32'); d[f'{cm}_f'] = np.where(ok, d[c].values, med).astype('float32')
    return med

def coef_out(b, V, names, idx):
    sd = np.sqrt(np.diag(V)); return {names[j]: [fl(b[j]), fl(sd[j])] for j in idx}

def run_speed(a, sp):
    O = {}; t00 = time.time()
    d = load(a, sp, [1, 3]); log(f'{sp}: {len(d):,} positions of the game sample loaded')
    if len(d) < 5000 or d.event.sum() < 100: return None
    pv = os.path.join(a.dir, f'v2_pred_{sp}.parquet'); has_vown = os.path.exists(pv)
    if has_vown: attach(d, pv, ['V_own'])
    pdir = prev_month_dir(a.dir); G = game_table([(a.dir, True)] + ([(pdir, False)] if pdir else []), sp); G['S_pre'], _ = prior_stake(G)
    cur = G[G.cur.values]; s = pd.Series(cur.S_pre.values, index=pd.MultiIndex.from_arrays([cur.gid.values, cur.pl.values])); del G, cur
    med = add_stakes(d, s); O['previous_month_used'] = pdir; log(f'{sp}: stakes merged')
    pp = os.path.join(a.dir, f'v2_predVplus_{sp}.parquet')
    if os.path.exists(pp): attach(d, pp, ['V_plus'])
    else:
        t0 = time.time(); d['V_plus'] = crossfit(d, d.event.values == 0, VFP); O['time_Vplus_fit_s'] = fl(time.time() - t0)
        d[['gid', 'player', 'ply', 'V_plus']].to_parquet(pp, index=False); log(f'{sp}: V_own+ fitted')
    notres = ~((d.cls.values == 'resign') & (d.y.values == 0))
    pu = os.path.join(a.dir, f'v2_predVUplus_{sp}.parquet')
    if os.path.exists(pu): attach(d, pu, ['V_UP'])
    else:
        t0 = time.time(); d['V_UP'] = crossfit(d, notres, VFP); O['time_VUplus_fit_s'] = fl(time.time() - t0)
        d[['gid', 'player', 'ply', 'V_UP']].to_parquet(pu, index=False); log(f'{sp}: V_U+ fitted ({time.time() - t0:.0f} s)')
    t0 = time.time(); mdl_p = fitone(d, d.event.values == 0, VFP); mdl_u = fitone(d, notres, VFP); O['time_player_models_s'] = fl(time.time() - t0)
    log(f'{sp}: models for the player sample fitted ({time.time() - t0:.0f} s)')
    both = d[d.samp.values == 3]; lk = pd.DataFrame({'V_plus': both.V_plus.values, 'V_UP': both.V_UP.values},
                                                    index=pd.MultiIndex.from_arrays([both.gid.values, both.player.values, both.ply.values])); del both
    # ---------------------------------------------------------------- H1 count arrays
    st = d.stm.values == 1; vp = d.V_plus.values.astype(float); vu = d.V_UP.values.astype(float); b_all = d.band.values.astype(np.int64)
    e_all = d.event.values.astype(float); grp_all = (d.player.values % np.uint64(NG)).astype(np.int64); MH = {}
    def add(name, mask, v, K, shift=None):
        if mask.sum() < 100: log(f'{name}: fewer than 100 positions, skipped'); return
        vv = v[mask]; edges = np.quantile(vv, np.linspace(0, 1, K + 1)[1:-1])
        if shift is not None: vv = vv + shift[mask]
        idx = (grp_all[mask] * 4 + b_all[mask]) * K + np.searchsorted(edges, vv, side='right')
        MH[name + '_n'] = np.bincount(idx, minlength=NG * 4 * K).reshape(NG, 4, K).astype(np.int64)
        MH[name + '_e'] = np.bincount(idx, weights=e_all[mask], minlength=NG * 4 * K).reshape(NG, 4, K)
    R0 = st & (vp <= THR)
    for K in (10, 20, 50): add(f'Vplus_K{K}', R0, vp, K)
    if has_vown: add('Vown_K10_D24', st & (d.V_own.values <= THR), d.V_own.values.astype(float), 10)
    add('VUplus_K20_sameRisk', R0, vu, 20); add('VUplus_K20_VUrisk', st & (vu <= THR), vu, 20)
    add('Vplus_K20_thr10', st & (vp <= 0.10), vp, 20); add('Vplus_K20_thr30', st & (vp <= 0.30), vp, 20); add('Vplus_K20_bothTurns', vp <= THR, vp, 20)
    for dl in (0.01, 0.02):
        add(f'Vplus_K20_topminus{int(round(dl * 100)):02d}', R0, vp, 20, np.where(b_all == 3, -dl, 0.0))
        add(f'Vplus_K20_topplus{int(round(dl * 100)):02d}', R0, vp, 20, np.where(b_all == 3, dl, 0.0))
    np.savez_compressed(f'{a.out}_{sp}_mh.npz', **MH)
    O['counts_risk_set'] = {BL[k]: {'positions': int((R0 & (b_all == k)).sum()), 'resignations': int(e_all[R0 & (b_all == k)].sum())} for k in range(4)}
    O['share_resignations_in_risk_set_among_own_turn_resignations'] = fl(e_all[R0].sum() / max(e_all[st].sum(), 1))
    # ON3 over all positions with the player to move, played on
    cal_all = {}
    for k in range(4):
        m = st & (e_all == 0) & (b_all == k); x = vp[m]; y = d.y.values[m].astype(float)
        cal_all[BL[k]] = {'n': int(m.sum()), 'mean_resid': fl((y - x).mean()), 'slope': fl(np.cov(x, y)[0, 1] / np.var(x, ddof=1)) if m.sum() > 2 else None}
    O['ON3_all_own_turn_positions'] = cal_all
    r = d.loc[R0, ['player', 'band', 'event', 'V_plus', 'V_UP', 'clk', 'clk_opp', 'elo', 'y', 'best', 'prev', 'opp_gain_last']].reset_index(drop=True)
    del d, vp, vu, b_all, e_all, grp_all, st, R0, MH; log(f'{sp}: count arrays saved, {len(r):,} positions in the risk set')
    # ---------------------------------------------------------------- logistic models
    vr = r.V_plus.values.astype(float); x = lgV(vr); use_floor = bool((vr <= 0.005).mean() > 0.001); kn = rcs_knots(x[vr > 0.005])
    S = spl(vr, kn, use_floor); SN = [f'sp{j}' for j in range(S.shape[1])]
    lclk = np.log1p(r.clk.values.astype(float)); lclko = np.log1p(r.clk_opp.values.astype(float))
    e = r.event.values.astype(float); b = r.band.values; g = pd.factorize(r.player.values)[0]
    Bd = np.column_stack([(b == k).astype(float) for k in range(4)])
    bt, Vt = logit(np.column_stack([Bd, S]), e, 4, g); dd = bt[3] - bt[0]; vv = Vt[3, 3] + Vt[0, 0] - 2 * Vt[3, 0]
    O['H1_logistic_spline'] = {'log_ratio_top_bottom': fl(dd), 'se': fl(math.sqrt(vv)), 'OR': fl(math.exp(dd)),
                               'OR_99': [fl(math.exp(dd - Z99 * math.sqrt(vv))), fl(math.exp(dd + Z99 * math.sqrt(vv)))],
                               'log_OR_by_band_vs_bottom': [fl(bt[k] - bt[0]) for k in range(4)], 'knots_logitV': kn, 'floor_indicator': use_floor,
                               'share_V_at_floor': fl((vr <= 0.005).mean())}
    X = np.column_stack([np.ones(len(r)), (r.elo.values.astype(float) - 1600) / 400.0, S]); bs, Vs = logit(X, e, 1, g)
    O['H1_slope_per_400'] = {'coef': fl(bs[1]), 'se': fl(math.sqrt(Vs[1, 1]))}
    Xr = np.column_stack([np.ones(len(r)), S, lclk, lclko]); br, _ = logit(Xr, e, 1); O['reference_model'] = {'coef': [fl(c) for c in br], 'knots': kn, 'floor_indicator': use_floor}
    on4 = {}
    for k in range(4):
        m = b == k
        if m.sum() < 1000 or e[m].sum() < 20: continue
        bb4, V4 = logit(np.column_stack([np.ones(m.sum()), x[m]]), e[m], 1, pd.factorize(r.player.values[m])[0]); on4[BL[k]] = [fl(bb4[1]), fl(math.sqrt(V4[1, 1]))]
    O['ON4_slope_logitV_by_band'] = on4; log(f'{sp}: logistic models done')
    # ---------------------------------------------------------------- ON3 in the risk set
    m0 = e == 0; res = r.y.values.astype(float) - r.V_plus.values.astype(float)
    dq = np.searchsorted(np.quantile(r.V_plus.values, np.linspace(0.1, 0.9, 9)), r.V_plus.values, side='right'); cal = {}
    for k in range(4):
        rows = []
        for q in range(10):
            mm = m0 & (b == k) & (dq == q); n = int(mm.sum())
            rows.append([n, fl(res[mm].mean()) if n else None, fl(res[mm].std() / math.sqrt(n)) if n > 1 else None])
        mm = m0 & (b == k); xx = r.V_plus.values[mm].astype(float); yy = r.y.values[mm].astype(float)
        cal[BL[k]] = {'deciles': rows, 'mean_resid': fl(res[mm].mean()), 'slope': fl(np.cov(xx, yy)[0, 1] / np.var(xx, ddof=1)) if mm.sum() > 2 else None}
    O['ON3_risk_set'] = cal
    # ---------------------------------------------------------------- H5
    C = {'revB': (r.best.values >= 200).astype(float), 'prevL': (r.prev.values == 1).astype(float), 'sess': (r.prev.values >= 0).astype(float),
         'ogl_s': np.nan_to_num(r.opp_gain_last.values.astype(float)) / 10.0}
    names = [f'band_{k}' for k in range(4)] + SN + ['lclk', 'lclko'] + CUES
    Xh, nh = keep_var(np.column_stack([Bd, S, lclk, lclko] + [C[c] for c in CUES]), names, 4); bh, Vh = logit(Xh, e, 4, g)
    H5 = {'pooled': {'hazard': coef_out(bh, Vh, nh, [j for j, n in enumerate(nh) if n in CUES])}, 'share': {c: [fl(C[c][b == k].mean()) for k in range(4)] for c in CUES}}
    Xo, no = keep_var(np.column_stack([Bd[m0]] + [C[c][m0] for c in CUES]), [f'band_{k}' for k in range(4)] + CUES, 4)
    bo, Vo = ols(Xo, res[m0], pd.factorize(r.player.values[m0])[0]); H5['pooled']['outcome'] = coef_out(bo, Vo, no, [j for j, n in enumerate(no) if n in CUES])
    H5['by_band'] = {}
    for k in range(4):
        m = b == k; mp = m & m0
        if m.sum() < 5000 or e[m].sum() < 50: continue
        Xb, nb = keep_var(np.column_stack([np.ones(m.sum()), S[m], lclk[m], lclko[m]] + [C[c][m] for c in CUES]), ['c'] + SN + ['lclk', 'lclko'] + CUES, 1)
        b5, V5 = logit(Xb, e[m], 1, pd.factorize(r.player.values[m])[0])
        Xq, nq = keep_var(np.column_stack([np.ones(mp.sum())] + [C[c][mp] for c in CUES]), ['c'] + CUES, 1)
        bq, Vq = ols(Xq, res[mp], pd.factorize(r.player.values[mp])[0])
        H5['by_band'][BL[k]] = {'hazard': coef_out(b5, V5, nb, [j for j, n in enumerate(nb) if n in CUES]), 'outcome': coef_out(bq, Vq, nq, [j for j, n in enumerate(nq) if n in CUES])}
    O['H5'] = H5; log(f'{sp}: H5 done'); del r, S, Bd, Xh, Xo, X, Xr
    # ---------------------------------------------------------------- player sample
    p = load(a, sp, [2, 3]); add_stakes(p, s, med); del s
    Xp = p[VFP].to_numpy('float32'); p['Vp'] = np.clip(mdl_p.predict(Xp), 0, 1); p['Vu'] = np.clip(mdl_u.predict(Xp), 0, 1); del Xp, mdl_p, mdl_u
    cf = lk.reindex(pd.MultiIndex.from_arrays([p.gid.values, p.player.values, p.ply.values])); bo3 = (p.samp.values == 3) & np.isfinite(cf.V_plus.values)
    p.loc[bo3, 'Vp'] = cf.V_plus.values[bo3]; p.loc[bo3, 'Vu'] = cf.V_UP.values[bo3]; O['player_sample_crossfitted_share'] = fl(bo3.mean()); del cf, lk
    p = p[(p.stm.values == 1) & (p.Vp.values <= THR)].reset_index(drop=True)
    Xq = np.column_stack([np.ones(len(p)), spl(p.Vp.values, kn, use_floor), np.log1p(p.clk.values.astype(float)), np.log1p(p.clk_opp.values.astype(float))])
    p['ehat'] = 1 / (1 + np.exp(-(Xq @ br))); del Xq
    code, ug = pd.factorize(p.gid.values); p['half'] = np.array([zlib.crc32((u + 'r').encode()) % 2 for u in ug], dtype=np.int8)[code]
    gp = p.groupby('player')
    T = pd.DataFrame({'O': gp.event.sum(), 'E': gp.ehat.sum(), 'n_pos': gp.size(), 'n_games': gp.gid.nunique(), 'elo': gp.elo.median()})
    for hh in (0, 1):
        q = p[p.half.values == hh].groupby('player'); T[f'O{hh + 1}'] = q.event.sum(); T[f'E{hh + 1}'] = q.ehat.sum()
    T = T.fillna({'O1': 0, 'O2': 0, 'E1': 0, 'E2': 0}); T['band'] = band(T.elo.values)
    nr = p[~((p.cls.values == 'resign') & (p.y.values == 0))]
    rg = pd.DataFrame({'player': nr.player.values, 'gid': nr.gid.values, 'res': nr.y.values.astype(float) - nr.Vu.values.astype(float)}).groupby(['player', 'gid']).res.mean()
    rp = rg.groupby(level=0); T['res_mean'] = rp.mean(); T['res_games'] = rp.size(); T['res_games'] = T.res_games.fillna(0)
    act = losses_activity(a.dir, sp)
    if act is not None: T = T.join(act, how='left')
    T.index.name = 'player'; T.to_parquet(f'{a.out}_players_{sp}.parquet')
    O['player_table'] = {'players': int(len(T)), 'E_at_least_2': int((T.E >= 2).sum()), 'both_halves_E_at_least_2': int(((T.E1 >= 2) & (T.E2 >= 2)).sum())}
    O['time_total_s'] = fl(time.time() - t00); log(f'{sp}: player table saved, {len(T):,} players')
    return O

def run(a):
    import sklearn.ensemble
    from threadpoolctl import threadpool_limits
    nthr = int(os.environ.get('V2_THREADS', '1')); threadpool_limits(nthr)
    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    R = {'note': 'v2 pilot, checks C4 and C2 (exploratory, D26). Data were analysed under the earlier registration; no confirmatory claim rests on them.',
         'dir': a.dir, 'threads': nthr, 'speeds': {}}
    for sp in SPEEDS:
        part = f'{a.out}_{sp}.json'
        if os.path.exists(part): R['speeds'][sp] = json.load(open(part)); log(f'{sp}: results found, skipped'); continue
        O = run_speed(a, sp); R['speeds'][sp] = O; json.dump(O, open(part, 'w'), indent=1)
    json.dump(R, open(a.out + '.json', 'w'), indent=1)

# ==================================================================== summary
def mh_stat(n, e, hi, lo, kind):
    a = e[:, hi]; c = e[:, lo]; n1 = n[:, hi]; n0 = n[:, lo]; N = n1 + n0; ok = N > 0; Ns = np.where(ok, N, 1)
    if kind == 'rr': num = (a * n0 / Ns * ok).sum(1); den = (c * n1 / Ns * ok).sum(1)
    else: num = (a * (n0 - c) / Ns * ok).sum(1); den = (c * (n1 - a) / Ns * ok).sum(1)
    with np.errstate(divide='ignore', invalid='ignore'): return num / den

def mh_boot(n, e, W, hi=3, lo=0, kind='rr'):
    pt = mh_stat(n.sum(0)[None].astype(float), e.sum(0)[None], hi, lo, kind)[0]
    bs = mh_stat(np.einsum('rg,gbk->rbk', W, n.astype(float)), np.einsum('rg,gbk->rbk', W, e), hi, lo, kind); bs = bs[np.isfinite(bs) & (bs > 0)]
    if len(bs) < 10 or not np.isfinite(pt): return None
    q = np.percentile(bs, [0.5, 2.5, 97.5, 99.5]); return {'est': fl(pt), 'ci95': [fl(q[1]), fl(q[2])], 'ci99': [fl(q[0]), fl(q[3])], 'sd_log': fl(np.log(bs).std(ddof=1))}

def power_h1(se):
    out = {f'P(lower 99% > 1.10 | true {t:.2f})': fl(PHI((math.log(t) - SESOI) / se - Z99)) for t in (1.15, 1.20, 1.30, 1.50)}
    u = SESOI / se - Z99; out['P(99% interval inside 0.909 to 1.10 | true 1.00)'] = fl(max(0.0, PHI(u) - PHI(-u)) if u > 0 else 0.0); return out

def resid_on(Y, X):
    bb = np.linalg.lstsq(X, Y, rcond=None)[0]; return Y - X @ bb
def pcorr(x, y, X):
    rx = resid_on(x, X); ry = resid_on(y, X); return float(np.corrcoef(rx, ry)[0, 1])
def fz(r, n, q=0, z=Z99):
    se = 1 / math.sqrt(max(n - 3 - q, 1)); zz = math.atanh(r); return [fl(math.tanh(zz - z * se)), fl(math.tanh(zz + z * se))]
def pw_h2(n, q):
    se = 1 / math.sqrt(max(n - 3 - q, 1)); return {f'P(lower 99% >= 0.50 | true {t:.2f})': fl(PHI((math.atanh(t) - math.atanh(0.5)) / se - Z99)) for t in (0.55, 0.60, 0.70)}
def prop(O, E): return np.log((O + 0.5) / (E + 0.5))
def eknots(e): return [float(t) for t in np.percentile(e, [5, 27.5, 50, 72.5, 95])]
def f3(x, k=3): return '' if x is None else f'{x:.{k}f}'
def ci3(v): return '' if not v else f'[{f3(v[0])}, {f3(v[1])}]'

def summary(a):
    paths = sorted(a.summary); names = [os.path.basename(p)[:-5] for p in paths]; Rs = [json.load(open(p)) for p in paths]
    W = np.stack([np.bincount(rr, minlength=NG) for rr in np.random.default_rng(2026).integers(0, NG, (NREP, NG))]).astype(float)
    OUT = {'n_boot': NREP, 'H1_month': {}, 'H1_pooled_pairs': {}, 'calibration_shift': {}, 'H2': {}, 'H4': {}, 'within_month': {}}
    L = ['# v2 pilot C4 and C2 (exploratory, D26)', '', f'Bootstrap over {NG} player groups, {NREP} replications. Ratio = Mantel-Haenszel risk ratio of the top (2000+) to the bottom (<1200) band, positions with the player to move and V_own+ 0.20 or lower unless stated.', '']
    VAR = ['Vown_K10_D24', 'Vplus_K10', 'Vplus_K20', 'Vplus_K50', 'VUplus_K20_sameRisk', 'VUplus_K20_VUrisk', 'Vplus_K20_thr10', 'Vplus_K20_thr30', 'Vplus_K20_bothTurns']
    for sp in SPEEDS:
        Z = {}
        for nm, p in zip(names, paths):
            f = p[:-5] + f'_{sp}_mh.npz'
            if os.path.exists(f): Z[nm] = dict(np.load(f))
        if not Z: continue
        L += [f'## {sp}', '', '### H1 by month (risk ratio; odds ratio in the last column for 20 strata of V_own+)', '', '| month | ' + ' | '.join(VAR) + ' | OR, 20 strata |', '|' + '---|' * (len(VAR) + 2)]
        OUT['H1_month'][sp] = {}
        for nm, z in Z.items():
            row = {}; cells = []
            for v in VAR:
                if v + '_n' not in z: cells.append(''); continue
                m = mh_boot(z[v + '_n'], z[v + '_e'], W); row[v] = m; cells.append('' if not m else f'{f3(m["est"])} {ci3(m["ci99"])}')
            mo = mh_boot(z['Vplus_K20_n'], z['Vplus_K20_e'], W, kind='or'); row['Vplus_K20_OR'] = mo
            row['bands_vs_bottom_K20'] = [mh_boot(z['Vplus_K20_n'], z['Vplus_K20_e'], W, hi=k) for k in (1, 2, 3)]
            OUT['H1_month'][sp][nm] = row; L.append(f'| {nm} | ' + ' | '.join(cells) + f' | {"" if not mo else f3(mo["est"]) + " " + ci3(mo["ci99"])} |')
        L += ['', 'Bands against <1200 (20 strata): ' + '; '.join(f'{nm}: ' + ', '.join(f'{BL[k + 1]} {f3(x["est"])}' for k, x in enumerate(OUT['H1_month'][sp][nm]['bands_vs_bottom_K20']) if x) for nm in Z), '']
        # calibration shifts
        L += ['### Size of ratio a calibration error of the top band could produce (ratio as analysed / ratio with the top band\'s V_own+ shifted)', '', '| month | shift -0.01 | shift -0.02 | shift +0.01 | shift +0.02 |', '|---|---|---|---|---|']
        OUT['calibration_shift'][sp] = {}
        for nm, z in Z.items():
            base = mh_stat(z['Vplus_K20_n'].sum(0)[None].astype(float), z['Vplus_K20_e'].sum(0)[None], 3, 0, 'rr')[0]; row = {}
            for tag in ('topminus01', 'topminus02', 'topplus01', 'topplus02'):
                k = f'Vplus_K20_{tag}'; rr = mh_stat(z[k + '_n'].sum(0)[None].astype(float), z[k + '_e'].sum(0)[None], 3, 0, 'rr')[0]; row[tag] = fl(base / rr)
            OUT['calibration_shift'][sp][nm] = row; L.append(f'| {nm} | ' + ' | '.join(f3(row[t]) for t in ('topminus01', 'topminus02', 'topplus01', 'topplus02')) + ' |')
        # two consecutive months pooled
        L += ['', '### Two consecutive months pooled (strata = month x stratum), precision and power', '', '| months | model | ratio [99%] | SE of log | power and equivalence |', '|---|---|---|---|---|']
        OUT['H1_pooled_pairs'][sp] = {}; ks = list(Z)
        for m1, m2 in zip(ks[:-1], ks[1:]):
            for v in ('Vplus_K20', 'VUplus_K20_sameRisk', 'VUplus_K20_VUrisk'):
                if v + '_n' not in Z[m1] or v + '_n' not in Z[m2]: continue
                n = np.concatenate([Z[m1][v + '_n'], Z[m2][v + '_n']], axis=2); ev = np.concatenate([Z[m1][v + '_e'], Z[m2][v + '_e']], axis=2)
                m = mh_boot(n, ev, W)
                if not m: continue
                m['power'] = power_h1(m['sd_log']); OUT['H1_pooled_pairs'][sp][f'{m1}+{m2}:{v}'] = m
                L.append(f'| {m1} + {m2} | {v} | {f3(m["est"])} {ci3(m["ci99"])} | {f3(m["sd_log"], 4)} | ' + '; '.join(f'{k} {f3(x)}' for k, x in m['power'].items()) + ' |')
        # per-month json items
        L += ['', '### Logistic models, calibration (ON3), slope on logit V_own+ (ON4), counts', '']
        for nm, R in zip(names, Rs):
            O = R['speeds'].get(sp)
            if not O: continue
            h = O['H1_logistic_spline']; sl = O['H1_slope_per_400']
            L.append(f'- {nm}: spline logistic OR {f3(h["OR"])} {ci3(h["OR_99"])}; slope per 400 points {sl["coef"]:+.3f} (se {sl["se"]:.3f}, OR {math.exp(sl["coef"]):.3f})')
            c = O['ON3_risk_set']; L.append('  - ON3 risk set, max |mean(score - V_own+)| over deciles: ' + ', '.join(f'{b} {max(abs(x[1]) for x in c[b]["deciles"] if x[1] is not None):.4f} (slope {f3(c[b]["slope"])})' for b in BL if c.get(b)))
            ca = O['ON3_all_own_turn_positions']; L.append('  - ON3 all own-turn positions: ' + ', '.join(f'{b} mean {f3(ca[b]["mean_resid"], 4)} slope {f3(ca[b]["slope"])}' for b in BL))
            L.append('  - ON4 slope on logit V_own+: ' + ', '.join(f'{b} {v[0]:+.3f} (z {v[0] / v[1]:+.1f})' for b, v in O['ON4_slope_logitV_by_band'].items()))
            cn = O['counts_risk_set']; L.append('  - risk set: ' + ', '.join(f'{b} {cn[b]["positions"]:,} positions, {cn[b]["resignations"]:,} resignations' for b in BL) + f'; share of own-turn resignations in the risk set {f3(O["share_resignations_in_risk_set_among_own_turn_resignations"])}')
            L.append(f'  - run time: total {f3(O.get("time_total_s"), 0)} s, V_U+ fit {f3(O.get("time_VUplus_fit_s"), 0)} s')
        L += ['', '### H5 cues (pooled model with band intercepts; hazard coefficient and outcome coefficient on score - V_own+, with z)', '', '| month | cue | hazard | outcome | share by band |', '|---|---|---|---|---|']
        for nm, R in zip(names, Rs):
            O = R['speeds'].get(sp)
            if not O: continue
            H = O['H5']['pooled']
            for c in CUES:
                hz = H['hazard'].get(c); oc = H['outcome'].get(c)
                L.append(f'| {nm} | {c} | ' + ('' if not hz else f'{hz[0]:+.3f} (z {hz[0] / hz[1]:+.1f}, OR {math.exp(hz[0]):.3f})') + ' | ' + ('' if not oc else f'{oc[0]:+.4f} (z {oc[0] / oc[1]:+.1f})') + ' | ' + ', '.join(f3(x) for x in O['H5']['share'][c]) + ' |')
        L += ['']
        # ---------------------------------------------------------------- players
        tabs = []
        for nm, p in zip(names, paths):
            f = p[:-5] + f'_players_{sp}.parquet'
            if os.path.exists(f): tabs.append((nm, pd.read_parquet(f)))
        L += ['### H2 split-half within month (players with E of at least 2 in both halves)', '', '| month | n | r | Spearman-Brown | partial r on rating spline | Spearman-Brown of partial | by band (Spearman-Brown) |', '|---|---|---|---|---|---|---|']
        OUT['within_month'][sp] = {}
        for nm, T in tabs:
            m = (T.E1 >= 2) & (T.E2 >= 2); t = T[m]
            if len(t) < 50: continue
            x = prop(t.O1.values, t.E1.values); y = prop(t.O2.values, t.E2.values); r = float(np.corrcoef(x, y)[0, 1])
            ek = eknots(t.elo.values); Xc = np.column_stack([np.ones(len(t)), rcs(t.elo.values.astype(float), ek)]); rp = pcorr(x, y, Xc)
            bb = {}
            for k in range(4):
                mm = t.band.values == k
                if mm.sum() >= 50: rb = float(np.corrcoef(x[mm], y[mm])[0, 1]); bb[BL[k]] = fl(2 * rb / (1 + rb))
            OUT['within_month'][sp][nm] = {'n': int(len(t)), 'r': fl(r), 'sb': fl(2 * r / (1 + r)), 'partial': fl(rp), 'sb_partial': fl(2 * rp / (1 + rp)), 'by_band_sb': bb,
                                           'E_at_least_2': int((T.E >= 2).sum())}
            L.append(f'| {nm} | {len(t):,} | {f3(r)} | {f3(2 * r / (1 + r))} | {f3(rp)} | {f3(2 * rp / (1 + rp))} | ' + ', '.join(f'{b} {f3(v)}' for b, v in bb.items()) + ' |')
        L += ['', '### H2 month to month (players with E of at least 2 in both months; 99% Fisher intervals)', '',
              '| months | n | raw r | partial r on rating spline [99%] | power at n | by band r | n with residual score | partial r adding residual scores [99%] |', '|---|---|---|---|---|---|---|---|']
        OUT['H2'][sp] = {}; OUT['H4'][sp] = {}
        for (n1, t1), (n2, t2) in zip(tabs[:-1], tabs[1:]):
            j = t1[['O', 'E', 'elo', 'res_mean', 'res_games', 'losses']].join(t2[['O', 'E', 'elo', 'res_mean', 'res_games', 'losses', 'band']], lsuffix='1', rsuffix='2', how='inner')
            jj = j[(j.E1 >= 2) & (j.E2 >= 2)]
            if len(jj) < 50: continue
            x = prop(jj.O1.values, jj.E1.values); y = prop(jj.O2.values, jj.E2.values); em = (jj.elo1.values + jj.elo2.values) / 2.0
            Xc = np.column_stack([np.ones(len(jj)), rcs(em, eknots(em))]); r0 = float(np.corrcoef(x, y)[0, 1]); rp = pcorr(x, y, Xc); q = Xc.shape[1] - 1
            bb = {}
            for k in range(4):
                mm = jj.band.values == k
                if mm.sum() >= 50: bb[BL[k]] = fl(np.corrcoef(x[mm], y[mm])[0, 1])
            mr = (jj.res_games1.values >= 3) & (jj.res_games2.values >= 3) & np.isfinite(jj.res_mean1.values) & np.isfinite(jj.res_mean2.values)
            rr = None
            if mr.sum() >= 50:
                Xr = np.column_stack([Xc[mr], jj.res_mean1.values[mr], jj.res_mean2.values[mr]]); rr = pcorr(x[mr], y[mr], Xr)
            H = {'n': int(len(jj)), 'raw_r': fl(r0), 'partial_r': fl(rp), 'partial_ci99': fz(rp, len(jj), q), 'power': pw_h2(len(jj), q), 'by_band_r': bb,
                 'n_residual': int(mr.sum()), 'partial_r_with_residual': fl(rr), 'partial_with_residual_ci99': fz(rr, int(mr.sum()), q + 2) if rr is not None else None,
                 'corr_propensity_residual_month1': fl(np.corrcoef(x[mr], jj.res_mean1.values[mr])[0, 1]) if mr.sum() >= 50 else None}
            OUT['H2'][sp][f'{n1}->{n2}'] = H
            L.append(f'| {n1} to {n2} | {len(jj):,} | {f3(r0)} | {f3(rp)} {ci3(H["partial_ci99"])} | ' + ', '.join(f'r {k.split("true ")[1].rstrip(")")}: {f3(v)}' for k, v in H['power'].items()) + ' | '
                     + ', '.join(f'{b} {f3(v)}' for b, v in bb.items()) + f' | {int(mr.sum()):,} | {f3(rr)} {ci3(H["partial_with_residual_ci99"])} |')
            # H4: propensity in month 2 on log(1 + losses in month 1), rating spline of month 2
            h4 = j[(j.E2 >= 2) & j.losses1.notna()]
            if len(h4) >= 100:
                y4 = prop(h4.O2.values, h4.E2.values); e2 = h4.elo2.values.astype(float)
                X4 = np.column_stack([np.ones(len(h4)), np.log1p(h4.losses1.values), rcs(e2, eknots(e2))]); b4, V4 = ols(X4, y4, np.arange(len(h4))); s4 = math.sqrt(V4[1, 1])
                X5 = np.column_stack([np.ones(len(h4)), np.log1p(h4.losses2.fillna(0).values), rcs(e2, eknots(e2))]); b5, V5 = ols(X5, y4, np.arange(len(h4)))
                OUT['H4'][sp][f'{n1}->{n2}'] = {'n': int(len(h4)), 'slope_prev_month': fl(b4[1]), 'se': fl(s4), 'ci_bonferroni': [fl(b4[1] - ZSEC * s4), fl(b4[1] + ZSEC * s4)],
                                               'slope_same_month': fl(b5[1]), 'se_same_month': fl(math.sqrt(V5[1, 1]))}
        L += ['', '### H4 slope of the propensity on log(1 + losses in the previous month), rating spline (robust SE; interval at alpha .01/3)', '', '| months | n | slope [interval] | same-month slope |', '|---|---|---|---|']
        for k, v in OUT['H4'][sp].items():
            L.append(f'| {k} | {v["n"]:,} | {v["slope_prev_month"]:+.3f} {ci3(v["ci_bonferroni"])} | {v["slope_same_month"]:+.3f} (se {v["se_same_month"]:.3f}) |')
        L += ['']
    json.dump(OUT, open(a.out + '.json', 'w'), indent=1); open(a.out + '.md', 'w').write('\n'.join(L) + '\n')

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--dir'); ap.add_argument('--out', required=True); ap.add_argument('--summary', nargs='*')
    a = ap.parse_args()
    summary(a) if a.summary else run(a)
