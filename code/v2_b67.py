#!/usr/bin/env python3
"""v2 pilot, steps B6 (cues) and B7 (stability of the individual propensity). Exploratory; see D23.
Needs numpy, pandas, pyarrow, scikit-learn, threadpoolctl. Run after v2_b12.py and v2_b34.py for the same month.

  python3 02_code/v2_b67.py --dir 03_work/chess_2026-09 --out 04_output/v2/b67_2026-09
  python3 02_code/v2_b67.py --summary 04_output/v2/b67_2026-0*.json --out 04_output/v2/b67_summary

B6, game sample, risk set V_own 0.20 or lower:
  (a) outcome: least squares of (final score - V_own) on the cues, positions played on, by band;
  (b) hazard: logistic model with log V_own, its square, side to move, log T_end and the cues, by band.
B7, player sample (player hash mod 10 = 0): V_own from v2_pred for positions also in the game sample, otherwise from
one model with the V_own settings trained on the game sample. Expected resignations from a logistic model without
rating bands fitted on the game sample (log V_own, its square, side to move, both clocks). Per player and month:
observed O and expected E, overall and in two halves of the games (crc32(gid + 'r') mod 2). Activity: the player's
losses in the month in the time control, from losses_sample.csv.gz (all rated games, with or without evaluation)."""
import os, sys, json, glob, math, argparse, time, zlib, gzip
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v2_b12 import SPEEDS, BL, band, VF, GB, CAP, LOAD

THR = 0.20; NMIN = int(os.environ.get('V2_MIN', '5000'))      # minimum positions per band (lowered only for tests)
CUES = ['l_opp_err', 'l_own_err', 'best_s', 'ogl_s', 'prevL', 'sess', 'ediff']
CUE_TXT = {'l_opp_err': 'opponent errors so far, log(1+n)', 'l_own_err': 'own errors so far, log(1+n)', 'best_s': 'best evaluation so far, pawns',
           'ogl_s': "change of winning chances by the opponent's last move, 10 points", 'prevL': 'previous game within 60 min lost',
           'sess': 'previous game within 60 min', 'ediff': 'rating difference, 400 points'}
EXTRA = ['own_err', 'opp_err', 'best', 'opp_gain_last', 'prev']

def log(msg): print(f'[b67] {time.strftime("%H:%M:%S")} {msg}', file=sys.stderr, flush=True)
def fl(x): return None if x is None or not np.isfinite(x) else float(x)

def logit(X, y, n_int, grp=None, maxit=30):
    n, k = X.shape; b = np.zeros(k); pm = y.mean(); b[:n_int] = math.log(pm / (1 - pm)); CH = 1_000_000
    for it in range(maxit):
        g = np.zeros(k); H = np.zeros((k, k))
        for s in range(0, n, CH):
            Xs = X[s:s + CH]; p = 1 / (1 + np.exp(-(Xs @ b))); g += Xs.T @ (y[s:s + CH] - p); H += (Xs * (p * (1 - p))[:, None]).T @ Xs
        step = np.linalg.solve(H, g); b = b + step
        if np.max(np.abs(step)) < 1e-7: break
    if grp is None: return b, None
    G = grp.max() + 1; S = np.zeros((G, k))
    for s in range(0, n, CH):
        Xs = X[s:s + CH]; p = 1 / (1 + np.exp(-(Xs @ b))); rr = y[s:s + CH] - p
        for j in range(k): S[:, j] += np.bincount(grp[s:s + CH], weights=Xs[:, j] * rr, minlength=G)
    Hi = np.linalg.inv(H); return b, Hi @ (S.T @ S) @ Hi * G / max(G - 1, 1)

def ols(X, y, grp):
    XtX = X.T @ X; b = np.linalg.solve(XtX, X.T @ y); e = y - X @ b; G = grp.max() + 1
    S = np.column_stack([np.bincount(grp, weights=X[:, j] * e, minlength=G) for j in range(X.shape[1])]); Hi = np.linalg.inv(XtX)
    return b, Hi @ (S.T @ S) @ Hi * G / max(G - 1, 1)

def prep(d):
    bb = np.maximum(d.base.values, 1); d['clk_share'] = (d.clk.values / bb).astype('float32'); d['clk_opp_share'] = (d.clk_opp.values / bb).astype('float32')
    d['band'] = band(d.elo.values).astype('int8')
    return d

def cue_cols(d):
    d['logV'] = np.log(np.maximum(d.V_own.values, 0.005)); d['logV2'] = (d.logV - d.logV.mean()) ** 2
    d['lclk'] = np.log1p(d.clk.values); d['lclko'] = np.log1p(d.clk_opp.values)
    d['l_opp_err'] = np.log1p(d.opp_err.values); d['l_own_err'] = np.log1p(d.own_err.values); d['best_s'] = np.clip(d.best.values, -2000, 2000) / 100.0
    d['ogl_s'] = np.nan_to_num(d.opp_gain_last.values.astype(float)) / 10.0; d['prevL'] = (d.prev.values == 1).astype(float); d['sess'] = (d.prev.values >= 0).astype(float)
    d['ediff'] = d.elo_diff.values / 400.0
    return d

def b6(d):
    R = {}; e = d.event.values; b = d.band.values
    for bb in range(4):
        m = b == bb; mp = m & (e == 0)
        if mp.sum() < NMIN or e[m].sum() < 50: R[BL[bb]] = None; continue
        cu = [c for c in CUES if np.std(d[c].values[mp]) > 1e-9 and np.std(d[c].values[m]) > 1e-9]     # a cue constant in the band is dropped
        Xo = np.column_stack([np.ones(mp.sum())] + [d[c].values[mp].astype(float) for c in cu]); yo = (d.y.values[mp] - d.V_own.values[mp]).astype(float)
        bo, Vo = ols(Xo, yo, pd.factorize(d.player.values[mp])[0]); so = np.sqrt(np.diag(Vo))
        Xh = np.column_stack([np.ones(m.sum())] + [d[c].values[m].astype(float) for c in ['logV', 'logV2', 'stm', 'logT'] + cu]); yh = e[m].astype(float)
        bh, Vh = logit(Xh, yh, 1, pd.factorize(d.player.values[m])[0]); sh = np.sqrt(np.diag(Vh))
        R[BL[bb]] = {'n_played_on': int(mp.sum()), 'n_risk': int(m.sum()), 'events': int(yh.sum()), 'dropped': [c for c in CUES if c not in cu],
                     'outcome': {c: [fl(bo[1 + j]), fl(so[1 + j])] for j, c in enumerate(cu)},
                     'hazard': {c: [fl(bh[5 + j]), fl(sh[5 + j])] for j, c in enumerate(cu)},
                     'hazard_logV': [fl(bh[1]), fl(sh[1])], 'cue_sd': {c: fl(np.std(d[c].values[m])) for c in CUES}}
    return R

_LOSSES = {}
def losses_activity(dirp, sp):
    p = os.path.join(dirp, 'losses_sample.csv.gz')
    if not os.path.exists(p): return None
    if p not in _LOSSES:
        L = pd.read_csv(p, usecols=['loser', 'speed', 'cls'], dtype={'loser': 'uint64', 'speed': 'str', 'cls': 'str'}); L['res'] = (L.cls.values == 'resign').astype(float)
        _LOSSES.clear(); _LOSSES[p] = L
    L = _LOSSES[p]; L = L[L.speed.values == sp]; g = L.groupby('loser')
    return pd.DataFrame({'losses': g.size(), 'resign_share': g.res.mean()})

def b7(a, sp, d_game):
    from sklearn.ensemble import HistGradientBoostingRegressor
    # reference hazard model without bands, game sample risk set
    r = d_game
    Xr = np.column_stack([np.ones(len(r))] + [r[c].values.astype(float) for c in ['logV', 'logV2', 'stm', 'lclk', 'lclko']]); br, _ = logit(Xr, r.event.values.astype(float), 1)
    # V_own model for the player sample, trained on the game sample (positions played on), settings of V_own
    fs = sorted(glob.glob(os.path.join(a.dir, 'v2_parts', 'v2_*.parquet')))
    g = pd.concat((pd.read_parquet(f, columns=LOAD, filters=[('speed', '==', sp), ('samp', 'in', [1, 3])]) for f in fs), ignore_index=True); g = prep(g)
    rng = np.random.default_rng(29); tr = np.flatnonzero(g.event.values == 0)
    if len(tr) > CAP: tr = np.sort(rng.choice(tr, CAP, replace=False))
    t0 = time.time(); mdl = HistGradientBoostingRegressor(**GB).fit(g[VF].to_numpy('float32')[tr], g.y.values[tr].astype('float32')); del g
    log(f'{sp}: V_own model for the player sample fitted ({time.time() - t0:.0f} s)')
    p = pd.concat((pd.read_parquet(f, columns=LOAD + ['prev'], filters=[('speed', '==', sp), ('samp', 'in', [2, 3])]) for f in fs), ignore_index=True); p = prep(p)
    p['V_own'] = np.clip(mdl.predict(p[VF].to_numpy('float32')), 0, 1)
    pr = pd.read_parquet(os.path.join(a.dir, f'v2_pred_{sp}.parquet'), columns=['gid', 'player', 'ply', 'V_own'])
    k = pd.MultiIndex.from_arrays([pr.gid.values, pr.player.values, pr.ply.values]); s = pd.Series(pr.V_own.values, index=k); del pr
    cf = s.reindex(pd.MultiIndex.from_arrays([p.gid.values, p.player.values, p.ply.values])).values; both = p.samp.values == 3
    p.loc[both & np.isfinite(cf), 'V_own'] = cf[both & np.isfinite(cf)]; del s, cf
    p = p[p.V_own.values <= THR].reset_index(drop=True)
    p['logV'] = np.log(np.maximum(p.V_own.values, 0.005)); p['logV2'] = (p.logV - r.logV.mean()) ** 2
    p['lclk'] = np.log1p(p.clk.values); p['lclko'] = np.log1p(p.clk_opp.values)
    Xp = np.column_stack([np.ones(len(p))] + [p[c].values.astype(float) for c in ['logV', 'logV2', 'stm', 'lclk', 'lclko']]); p['ehat'] = 1 / (1 + np.exp(-(Xp @ br)))
    code, ug = pd.factorize(p.gid.values); p['half'] = np.array([zlib.crc32((x + 'r').encode()) % 2 for x in ug], dtype=np.int8)[code]
    e = p.event.values.astype(float); h = p.half.values
    grp = p.groupby('player')
    T = pd.DataFrame({'O': grp.event.sum(), 'E': grp.ehat.sum(), 'n_pos': grp.size(), 'n_games': grp.gid.nunique(), 'elo': grp.elo.median()})
    for hh in (0, 1):
        q = p[h == hh].groupby('player'); T[f'O{hh + 1}'] = q.event.sum(); T[f'E{hh + 1}'] = q.ehat.sum()
    T = T.fillna({'O1': 0, 'O2': 0, 'E1': 0, 'E2': 0}); T['band'] = band(T.elo.values)
    act = losses_activity(a.dir, sp)
    if act is not None: T = T.join(act, how='left')
    T.index.name = 'player'
    return T, br

def reliab(T, emin=2.0):
    m = (T.E1 >= emin) & (T.E2 >= emin); x = np.log((T.O1[m] + 0.5) / (T.E1[m] + 0.5)); y = np.log((T.O2[m] + 0.5) / (T.E2[m] + 0.5))
    if m.sum() < 50: return {'n_players': int(m.sum())}
    r = float(np.corrcoef(x, y)[0, 1]); rs = float(pd.Series(x.values).rank().corr(pd.Series(y.values).rank()))
    return {'n_players': int(m.sum()), 'r_split': r, 'spearman_brown': 2 * r / (1 + r) if r > -1 else None, 'rho_split': rs}

def b7_summary(T):
    R = {'players': int(len(T)), 'overall': reliab(T)}
    R['by_band'] = {BL[b]: reliab(T[T.band == b]) for b in range(4)}
    m = T.E >= 2; lo = np.log((T.O + 0.5) / (T.E + 0.5))
    R['log_OE_by_band'] = {BL[b]: {'n': int((m & (T.band == b)).sum()), 'mean': fl(lo[m & (T.band == b)].mean()), 'median': fl(lo[m & (T.band == b)].median())} for b in range(4)}
    if 'losses' in T:
        ok = m & T.losses.notna(); R['activity'] = {}
        for b in range(4):
            mm = ok & (T.band == b)
            if mm.sum() < 50: continue
            X = np.column_stack([np.ones(mm.sum()), np.log1p(T.losses[mm].values)]); y = lo[mm].values
            bo, Vo = ols(X, y, np.arange(mm.sum())); R['activity'][BL[b]] = {'n': int(mm.sum()), 'slope_logOE_on_log_losses': [fl(bo[1]), fl(math.sqrt(Vo[1, 1]))],
                                                                              'median_losses': fl(T.losses[mm].median()), 'corr_with_raw_resign_share': fl(np.corrcoef(lo[mm], T.resign_share[mm])[0, 1])}
    return R

def run_speed(a, sp):
    fs = sorted(glob.glob(os.path.join(a.dir, 'v2_parts', 'v2_*.parquet')))
    d = pd.concat((pd.read_parquet(f, columns=LOAD + EXTRA[:-1] + ['prev'], filters=[('speed', '==', sp), ('samp', 'in', [1, 3])]) for f in fs), ignore_index=True)
    log(f'{sp}: {len(d):,} positions loaded')
    if len(d) < 5000 or d.event.sum() < 100: return None
    for nm, col in (('v2_pred', 'V_own'), ('v2_predT', 'logT')):
        q = pd.read_parquet(os.path.join(a.dir, f'{nm}_{sp}.parquet'))
        assert len(q) == len(d) and (q.gid.values == d.gid.values).all() and (q.player.values == d.player.values).all() and (q.ply.values == d.ply.values).all()
        d[col] = q[col].values; del q
    d = prep(d); d = d[d.V_own.values <= THR].reset_index(drop=True); d = cue_cols(d)
    O = {'n_risk_positions': int(len(d))}
    t0 = time.time(); O['B6'] = b6(d); log(f'{sp}: B6 done ({time.time() - t0:.0f} s)')
    T, br = b7(a, sp, d); del d
    O['B7'] = b7_summary(T); O['B7']['reference_model_coef'] = [fl(x) for x in br]
    T.to_parquet(f'{a.out}_players_{sp}.parquet'); log(f'{sp}: B7 done, {len(T):,} players')
    return O

def run(a):
    import sklearn.ensemble
    from threadpoolctl import threadpool_limits
    nthr = int(os.environ.get('V2_THREADS', '1')); threadpool_limits(nthr)
    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    R = {'note': 'v2 pilot, exploratory (D23). Data were analysed under the earlier registration; no confirmatory claim rests on them.', 'dir': a.dir, 'threads': nthr, 'speeds': {}}
    for sp in SPEEDS:
        part = f'{a.out}_{sp}.json'
        if os.path.exists(part): R['speeds'][sp] = json.load(open(part)); log(f'{sp}: results found, skipped'); continue
        O = run_speed(a, sp); R['speeds'][sp] = O; json.dump(O, open(part, 'w'), indent=1)
    json.dump(R, open(a.out + '.json', 'w'), indent=1); open(a.out + '.md', 'w').write(report([R]))

def cz(v):
    if not v or v[0] is None: return 'dropped' if v is None else ''
    return f'{v[0]:+.3f} (z {v[0] / v[1]:+.1f})' if v[1] else f'{v[0]:+.3f}'

def report(Rs):
    L = ['# v2 pilot B6 and B7 (exploratory, D23)', '']
    for R in Rs:
        L += [f'## {R["dir"]}', '']
        for sp, O in R['speeds'].items():
            if not O: continue
            L += [f'### {sp}', '', 'B6: outcome = least squares of (score - V_own) on the cues, positions played on; hazard = logistic model with log V_own, its square, side to move, log T_end and the cues. Coefficient (z).', '',
                  '| cue | ' + ' | '.join(f'{b} outcome | {b} hazard' for b in BL) + ' |', '|' + '---|' * 9]
            B = O['B6']
            for c in CUES:
                L.append(f'| {CUE_TXT[c]} | ' + ' | '.join((f'{cz(B[b]["outcome"].get(c))} | {cz(B[b]["hazard"].get(c))}' if B.get(b) else ' | ') for b in BL) + ' |')
            S = O['B7']; L += ['', f'B7: {S["players"]:,} players. Split-half reliability of log(O/E), players with E of at least 2 in both halves:', '']
            ov = S['overall']; L.append(f'- all: n {ov.get("n_players")}, r {fl3(ov.get("r_split"))}, Spearman-Brown {fl3(ov.get("spearman_brown"))}, rank r {fl3(ov.get("rho_split"))}')
            for b in BL:
                x = S['by_band'][b]; L.append(f'- {b}: n {x.get("n_players")}, r {fl3(x.get("r_split"))}, Spearman-Brown {fl3(x.get("spearman_brown"))}')
            L += ['', 'Mean log(O/E) by band (players with E of at least 2): ' + ', '.join(f'{b} {fl3(v["mean"])} (n {v["n"]})' for b, v in S['log_OE_by_band'].items())]
            if S.get('activity'):
                L += ['', 'Slope of log(O/E) on log(1 + losses in the month), by band: ' + ', '.join(f'{b} {cz(v["slope_logOE_on_log_losses"])} (median losses {fl3(v["median_losses"])}, corr with raw resignation share {fl3(v["corr_with_raw_resign_share"])})' for b, v in S['activity'].items())]
            L += ['']
    return '\n'.join(L) + '\n'
def fl3(x): return '' if x is None else f'{x:.3f}'

def summary(a):
    Rs = [json.load(open(p)) for p in a.summary]
    L = ['# v2 pilot B6 and B7 across months (exploratory, D23)', '']
    # test-retest between consecutive months, from the player tables
    outs = sorted(a.summary); L += ['## Month-to-month correlation of log(O/E) (players with E of at least 2 in both months)', '', '| speed | months | n | r [95% CI] |', '|---|---|---|---|']
    for sp in SPEEDS:
        tabs = []
        for p in outs:
            f = p[:-5] + f'_players_{sp}.parquet'
            if os.path.exists(f): tabs.append((os.path.basename(p), pd.read_parquet(f)))
        for (n1, t1), (n2, t2) in zip(tabs[:-1], tabs[1:]):
            j = t1[['O', 'E']].join(t2[['O', 'E']], lsuffix='1', rsuffix='2', how='inner'); j = j[(j.E1 >= 2) & (j.E2 >= 2)]
            if len(j) < 50: continue
            x = np.log((j.O1 + 0.5) / (j.E1 + 0.5)); y = np.log((j.O2 + 0.5) / (j.E2 + 0.5)); r = float(np.corrcoef(x, y)[0, 1]); z = math.atanh(r); se = 1 / math.sqrt(len(j) - 3)
            L.append(f'| {sp} | {n1} to {n2} | {len(j):,} | {r:.3f} [{math.tanh(z - 1.96 * se):.3f}, {math.tanh(z + 1.96 * se):.3f}] |')
    open(a.out + '.md', 'w').write('\n'.join(L) + '\n\n' + report(Rs))

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--dir'); ap.add_argument('--out', required=True); ap.add_argument('--summary', nargs='*')
    a = ap.parse_args()
    summary(a) if a.summary else run(a)
