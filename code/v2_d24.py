#!/usr/bin/env python3
"""v2 pilot, checks of D24 (blitz and rapid). Exploratory. Needs numpy, pandas, pyarrow, scikit-learn, threadpoolctl.
Run after v2_b12.py, v2_b34.py and v2_b67.py for the same month.

  python3 02_code/v2_d24.py --dir 03_work/chess_2026-09 --out 04_output/v2/d24_2026-09
  python3 02_code/v2_d24.py --summary 04_output/v2/d24_2026-0*.json --players 04_output/v2/b67_2026-0*.json --out 04_output/v2/d24_summary

(a) calibration of V_own by deciles of the opponent's S_pre (positions played on, risk set V_own <= 0.20);
(b) V_own+: V_own refitted (same settings and folds) with the player's and the opponent's S_pre added as features,
    and the stake model K4 of D22 refitted with log V_own+;
(c) positions with the player to move: share of resignations, and the rating gap at equal V_own;
(d), (e) in the summary step, from the player tables of v2_b67.py: the band gap in the individual propensity with and
    without activity, and the change of the propensity between consecutive months against activity."""
import os, sys, json, glob, math, argparse, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v2_b12 import VF, GB, CAP, BL, band, ebin
from v2_b5 import game_table, prior_stake, prev_month_dir, fit, logit

SPEEDS = ['blitz', 'rapid']; THR = 0.20; NG = 40; NREP = int(os.environ.get('V2_BOOT', '200'))
COLS = ['gid', 'player', 'opp', 'speed', 'samp', 'ply', 'cp', 'mate_against', 'mate_dist', 'elo', 'elo_diff', 'clk', 'clk_opp', 'inc', 'base',
        'stm', 'mat', 'mat_opp', 'drop2', 'dur', 'event', 'cls', 'y', 'prev']
VFP = VF + ['S_f', 'S_miss', 'So_f', 'So_miss']
K4 = ['band', 'logV', 'logV2', 'stm', 'logT', 'S_pre', 'sess', 'lact', 'So_pre', 'So_pre_pm']

def log(msg): print(f'[d24] {time.strftime("%H:%M:%S")} {msg}', file=sys.stderr, flush=True)
def fl(x): return None if x is None or not np.isfinite(x) else float(x)

def crossfit(d, train, feats, seed=29):
    from sklearn.ensemble import HistGradientBoostingRegressor
    rng = np.random.default_rng(seed); fold = pd.factorize(d.gid)[0] % 5; X = d[feats].to_numpy('float32'); y = d.y.values.astype('float32')
    v = np.zeros(len(d), dtype='float32')
    for k in range(5):
        tr = np.flatnonzero((fold != k) & train); te = np.flatnonzero(fold == k)
        if len(tr) > CAP: tr = np.sort(rng.choice(tr, CAP, replace=False))
        v[te] = np.clip(HistGradientBoostingRegressor(**GB).fit(X[tr], y[tr]).predict(X[te]), 0, 1)
    return v

def mh_boot(b, e, cell, K, grp):
    idx = (grp * 4 + b) * K + cell; n = np.bincount(idx, minlength=NG * 4 * K).reshape(NG, 4, K); ev = np.bincount(idx, weights=e, minlength=NG * 4 * K).reshape(NG, 4, K)
    def mh(w):
        nn = np.tensordot(w, n, 1); ee = np.tensordot(w, ev, 1); N = nn[3] + nn[0]; ok = N > 0
        num = (ee[3] * nn[0] / np.where(ok, N, 1))[ok].sum(); den = (ee[0] * nn[3] / np.where(ok, N, 1))[ok].sum(); return num / den if den > 0 else np.nan
    rng = np.random.default_rng(2026); W = [np.bincount(rng.integers(0, NG, NG), minlength=NG).astype(float) for _ in range(NREP)]
    bs = np.array([mh(w) for w in W]); return [fl(mh(np.ones(NG))), fl(np.percentile(bs, 2.5)), fl(np.percentile(bs, 97.5))]

def run_speed(a, sp):
    fs = sorted(glob.glob(os.path.join(a.dir, 'v2_parts', 'v2_*.parquet')))
    d = pd.concat((pd.read_parquet(f, columns=COLS, filters=[('speed', '==', sp), ('samp', 'in', [1, 3])]) for f in fs), ignore_index=True)
    log(f'{sp}: {len(d):,} positions loaded')
    for nm, cols in (('v2_pred', ['V_own']), ('v2_predT', ['logT'])):
        p = pd.read_parquet(os.path.join(a.dir, f'{nm}_{sp}.parquet'))
        assert len(p) == len(d) and (p.gid.values == d.gid.values).all() and (p.player.values == d.player.values).all() and (p.ply.values == d.ply.values).all()
        for c in cols: d[c] = p[c].values
        del p
    bb = np.maximum(d.base.values, 1); d['clk_share'] = (d.clk.values / bb).astype('float32'); d['clk_opp_share'] = (d.clk_opp.values / bb).astype('float32')
    d['band'] = band(d.elo.values).astype('int8')
    pdir = prev_month_dir(a.dir); G = game_table([(a.dir, True)] + ([(pdir, False)] if pdir else []), sp); G['S_pre'], _ = prior_stake(G)
    cur = G[G.cur.values]; ngs = cur[cur.gs.values].groupby('pl').size()
    k = pd.MultiIndex.from_arrays([cur.gid.values, cur.pl.values]); s = pd.Series(cur.S_pre.values, index=k); del G, cur
    d['S_pre'] = s.reindex(pd.MultiIndex.from_arrays([d.gid.values, d.player.values])).values; d['So_pre'] = s.reindex(pd.MultiIndex.from_arrays([d.gid.values, d.opp.values])).values; del s
    d['lact'] = np.log1p(ngs.reindex(d.player.values).fillna(0).values)
    med = np.nanmedian(d.S_pre.values)
    for c, cm in (('S_pre', 'S'), ('So_pre', 'So')):
        ok = np.isfinite(d[c].values); d[f'{cm}_miss'] = (~ok).astype('float32'); d[f'{cm}_f'] = np.where(ok, d[c].values, med).astype('float32')
    log(f'{sp}: stakes merged')
    O = {}
    # (b) V_own+ (cross-fitted, all positions of the game sample)
    t0 = time.time(); d['V_plus'] = crossfit(d, d.event.values == 0, VFP); log(f'{sp}: V_own+ fitted ({time.time() - t0:.0f} s)')
    d[['gid', 'player', 'ply', 'V_plus']].to_parquet(os.path.join(a.dir, f'v2_predVplus_{sp}.parquet'), index=False)
    r = d[d.V_own.values <= THR].reset_index(drop=True)
    r['sess'] = (r.prev.values >= 0).astype(float); r['S_pre_pm'] = r.groupby('player').S_pre.transform('mean'); r['So_pre_pm'] = r.groupby('player').So_pre.transform('mean')
    b = r.band.values; e = r.event.values.astype(float); pl = r.player.values; grp_all = (pl % np.uint64(NG)).astype(int)
    # (a) calibration by deciles of the opponent's S_pre, positions played on
    m0 = (e == 0) & np.isfinite(r.So_pre.values); q = np.quantile(r.So_pre.values[m0], np.linspace(0.1, 0.9, 9)); dq = np.searchsorted(q, r.So_pre.values, side='right')
    cal = {'decile_edges_log_c': [fl(x) for x in q], 'by_band': {}}
    for vk in ('V_own', 'V_plus'):
        res = r.y.values - r[vk].values; out = {}
        for bi in range(4):
            rows = []
            for qq in range(10):
                mm = m0 & (b == bi) & (dq == qq)
                rows.append([int(mm.sum()), fl(res[mm].mean()) if mm.sum() else None, fl(res[mm].std() / math.sqrt(mm.sum())) if mm.sum() > 1 else None])
            out[BL[bi]] = rows
        cal['by_band'][vk] = out
    O['calibration_by_opponent_S_pre'] = cal
    # (b) stake models with log V_own+ in place of log V_own
    O['stake'] = {}
    for vk in ('V_own', 'V_plus'):
        A = {'band': b, 'event': e, 'logV': np.log(np.maximum(r[vk].values, 0.005)), 'stm': r.stm.values.astype(float), 'logT': r.logT.values.astype(float),
             'S_pre': r.S_pre.values, 'sess': r.sess.values, 'lact': r.lact.values, 'So_pre': r.So_pre.values, 'So_pre_pm': r.So_pre_pm.values}
        A['logV2'] = (A['logV'] - A['logV'].mean()) ** 2
        mm = np.isfinite(A['S_pre']) & np.isfinite(A['So_pre'])
        sub = {c: x[mm] for c, x in A.items()}; O['stake'][vk] = fit(sub, K4, True, pd.factorize(pl[mm])[0])
        Af = {c: A[c] for c in ('band', 'event', 'logV', 'logV2')}; O['stake'][vk + '_V_only'] = fit(Af, ['band', 'logV', 'logV2'], True, pd.factorize(pl)[0])
    log(f'{sp}: stake models done')
    # (c) side to move
    st = r.stm.values == 1; O['own_turn'] = {'share_of_resignations_at_own_turn_by_band': [fl(e[(b == bi) & st].sum() / max(e[b == bi].sum(), 1)) for bi in range(4)],
                                             'share_of_positions_at_own_turn_by_band': [fl(st[b == bi].mean()) for bi in range(4)]}
    lv = np.log(np.maximum(r.V_own.values, 0.005)); lv2 = (lv - lv.mean()) ** 2
    for nm, mm in (('own_turn', st), ('opponent_turn', ~st)):
        sub = {'band': b[mm], 'event': e[mm], 'logV': lv[mm], 'logV2': lv2[mm]}
        dq2 = np.searchsorted(np.quantile(r.V_own.values[mm], np.linspace(0.1, 0.9, 9)), r.V_own.values[mm], side='right')
        O['own_turn'][nm] = {'logit_V_only': fit(sub, ['band', 'logV', 'logV2'], True, pd.factorize(pl[mm])[0]),
                             'MH_V_own_deciles': mh_boot(b[mm], e[mm], dq2, 10, grp_all[mm]), 'MH_raw': mh_boot(b[mm], e[mm], np.zeros(mm.sum(), int), 1, grp_all[mm])}
    log(f'{sp}: side-to-move checks done')
    return O

def run(a):
    import sklearn.ensemble
    from threadpoolctl import threadpool_limits
    nthr = int(os.environ.get('V2_THREADS', '1')); threadpool_limits(nthr)
    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    R = {'note': 'v2 pilot, checks of D24 (exploratory).', 'dir': a.dir, 'threads': nthr, 'speeds': {}}
    for sp in SPEEDS:
        part = f'{a.out}_{sp}.json'
        if os.path.exists(part): R['speeds'][sp] = json.load(open(part)); log(f'{sp}: results found, skipped'); continue
        O = run_speed(a, sp); R['speeds'][sp] = O; json.dump(O, open(part, 'w'), indent=1)
    json.dump(R, open(a.out + '.json', 'w'), indent=1)

def cf(m, k):
    if not m or 'coef' not in m or k not in m['coef']: return ''
    x, s = m['coef'][k]; return f'{x:+.3f} (z {x / s:+.1f})'
def orx(m): return '' if not m else f'{m["OR_top_bottom"][0]:.2f} [{m["OR_top_bottom"][1]:.2f}, {m["OR_top_bottom"][2]:.2f}]'
def f3(x): return '' if x is None else f'{x:.3f}'

def players_checks(paths):
    """(d) band gap in log(O/E) with and without activity; (e) change between consecutive months against activity."""
    from v2_b5 import logit as _l
    def ols(X, y):
        b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ b; XtX = np.linalg.inv(X.T @ X); V = XtX @ (X.T * e ** 2) @ X @ XtX; return b, np.sqrt(np.diag(V))
    L = ['## (d) Individual propensity log(O/E) by band, without and with log(1 + losses) (players with E of at least 2); coefficients relative to <1200', '',
         '| speed | month | n | 1200-1599 | 1600-1999 | 2000+ | with activity: 1200-1599 | 1600-1999 | 2000+ | log losses |', '|' + '---|' * 10]
    tabs = {}
    for sp in ['blitz', 'rapid']:
        for p in sorted(paths):
            f = p[:-5] + f'_players_{sp}.parquet'
            if not os.path.exists(f): continue
            T = pd.read_parquet(f); tabs.setdefault(sp, []).append((os.path.basename(p), T))
            T = T[(T.E >= 2) & T.losses.notna()]; y = np.log((T.O + 0.5) / (T.E + 0.5)).values; D = np.column_stack([np.ones(len(T))] + [(T.band.values == k).astype(float) for k in (1, 2, 3)])
            b1, s1 = ols(D, y); b2, s2 = ols(np.column_stack([D, np.log1p(T.losses.values)]), y)
            L.append(f'| {sp} | {os.path.basename(p)} | {len(T):,} | ' + ' | '.join(f'{b1[j]:+.3f} ({s1[j]:.3f})' for j in (1, 2, 3)) + ' | ' + ' | '.join(f'{b2[j]:+.3f} ({s2[j]:.3f})' for j in (1, 2, 3, 4)) + ' |')
    L += ['', '## (e) Change of log(O/E) from month t to t+1 (players with E of at least 2 in both months), least squares with robust standard errors', '',
          '| speed | months | n | log losses in t | change of log losses |', '|---|---|---|---|---|']
    for sp, tl in tabs.items():
        for (n1, t1), (n2, t2) in zip(tl[:-1], tl[1:]):
            j = t1[['O', 'E', 'losses', 'band']].join(t2[['O', 'E', 'losses']], lsuffix='1', rsuffix='2', how='inner'); j = j[(j.E1 >= 2) & (j.E2 >= 2) & j.losses1.notna() & j.losses2.notna()]
            if len(j) < 100: continue
            dy = (np.log((j.O2 + 0.5) / (j.E2 + 0.5)) - np.log((j.O1 + 0.5) / (j.E1 + 0.5))).values
            X = np.column_stack([np.ones(len(j)), np.log1p(j.losses1.values), np.log1p(j.losses2.values) - np.log1p(j.losses1.values)] + [(j.band.values == k).astype(float) for k in (1, 2, 3)])
            bb, ss = ols(X, dy)
            L.append(f'| {sp} | {n1} to {n2} | {len(j):,} | {bb[1]:+.3f} (z {bb[1] / ss[1]:+.1f}) | {bb[2]:+.3f} (z {bb[2] / ss[2]:+.1f}) |')
    return L

def summary(a):
    Rs = [json.load(open(p)) for p in a.summary]
    L = ['# v2 pilot checks of D24 (exploratory)', '']
    for R in Rs:
        L += [f'## {R["dir"]}', '']
        for sp, O in R['speeds'].items():
            if not O: continue
            C = O['calibration_by_opponent_S_pre']; L += [f'### {sp}', '', '(a) mean of (score - V) by decile of the opponent S_pre, positions played on (max |mean| over deciles by band):']
            for vk in ('V_own', 'V_plus'):
                L.append(f'- {vk}: ' + ', '.join(f'{b} {max(abs(x[1]) for x in v if x[1] is not None):.4f}' for b, v in C['by_band'][vk].items()))
            S = O['stake']; L += ['', '(b) stake model K4: ' + '; '.join(f'{vk}: So_pre {cf(S[vk], "So_pre")}, S_pre {cf(S[vk], "S_pre")}, OR {orx(S[vk])}' for vk in ('V_own', 'V_plus')),
                                  'V only: ' + '; '.join(f'{vk}: OR {orx(S[vk + "_V_only"])}' for vk in ('V_own', 'V_plus'))]
            T = O['own_turn']; L += ['', '(c) share of resignations at own turn by band ' + ', '.join(f3(x) for x in T['share_of_resignations_at_own_turn_by_band']) + '; share of positions ' + ', '.join(f3(x) for x in T['share_of_positions_at_own_turn_by_band'])]
            for nm in ('own_turn', 'opponent_turn'):
                t = T[nm]; L.append(f'- {nm}: logit OR {orx(t["logit_V_only"])}, MH by V_own deciles {f3(t["MH_V_own_deciles"][0])} [{f3(t["MH_V_own_deciles"][1])}, {f3(t["MH_V_own_deciles"][2])}], raw {f3(t["MH_raw"][0])}')
            L.append('')
    if a.players: L += players_checks(a.players)
    open(a.out + '.md', 'w').write('\n'.join(L) + '\n')

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--dir'); ap.add_argument('--out', required=True); ap.add_argument('--summary', nargs='*'); ap.add_argument('--players', nargs='*')
    a = ap.parse_args()
    summary(a) if a.summary else run(a)
