#!/usr/bin/env python3
"""v2 pilot, steps B1 (scale of the evaluation) and B2 (decomposition of the rating gap). Exploratory; see D20.
Needs numpy, pandas, pyarrow, scikit-learn.

  python3 02_code/v2_b12.py --dir 03_work/chess_2026-09 --out 04_output/v2/b12_2026-09
  python3 02_code/v2_b12.py --summary 04_output/v2/b12_2026-06.json 04_output/v2/b12_2026-07.json ... --out 04_output/v2/b12_summary

Input: <dir>/v2_parts/v2_*.parquet (v2_extract.py), game sample only (samp bit 1).
Value models (cross-fitted over 5 folds of games, gradient boosting with the settings of the earlier study):
  V_own  value of playing on under the player's own later policy: trained on positions the player played on
         (event == 0), target = the player's final score (a later resignation counts as a loss).
  V_U    the earlier study's model: trained on positions from games the player did not lose by resignation.
Writes <out>.json, <out>.md, <out>_<speed>.json (per time control; a rerun skips finished time controls) and
<dir>/v2_pred_<speed>.parquet (gid, player, ply, V_own, V_U; reused by a rerun and by later steps)."""
import os, sys, json, glob, math, argparse
import numpy as np, pandas as pd

SPEEDS = ['bullet', 'blitz', 'rapid', 'classical']
BL = ['<1200', '1200-1599', '1600-1999', '2000+']
VF = ['cp', 'mate_against', 'mate_dist', 'elo', 'elo_diff', 'clk', 'clk_opp', 'clk_share', 'clk_opp_share', 'inc', 'base', 'ply', 'stm',
      'mat', 'mat_opp', 'drop2', 'dur']
LOAD = ['gid', 'player', 'speed', 'samp', 'ply', 'cp', 'mate_against', 'mate_dist', 'elo', 'elo_diff', 'clk', 'clk_opp', 'inc', 'base', 'stm',
        'mat', 'mat_opp', 'drop2', 'dur', 'event', 'cls', 'y']
GB = dict(max_iter=150, learning_rate=0.1, max_leaf_nodes=63, min_samples_leaf=200, l2_regularization=1.0, random_state=29)
CAP = 1200000; NG = 40; NREP = int(os.environ.get('V2_BOOT', '200')); SEED = 2026
EBL = ['-1.0 to -1.5', '-1.5 to -2', '-2 to -3', '-3 to -4', '-4 to -5', '-5 to -7', '-7 to -9', '-9 to -12', 'below -12 or mate']
RISK = {'eval3': 'evaluation -3.00 or worse (earlier study)', 'odds20': 'V_own 0.20 or lower', 'odds10': 'V_own 0.10 or lower',
        'odds30': 'V_own 0.30 or lower'}
STRATA = {'raw': 'none', 'eval': 'evaluation bins', 'Vown_dec': 'deciles of V_own', 'VU_dec': 'deciles of V_U',
          'state': 'V_own decile x own-clock tertile x side to move x ply bin'}

def band(e): return np.select([e < 1200, e < 1600, e < 2000], [0, 1, 2], 3)
def ebin(cp, ma): return np.select([(ma == 1) | (cp <= -1200), cp <= -900, cp <= -700, cp <= -500, cp <= -400, cp <= -300, cp <= -200, cp <= -150],
                                   [8, 7, 6, 5, 4, 3, 2, 1], 0)
def wp(cp): c = np.clip(cp, -1000, 1000); return 0.5 + 0.5 * (2 / (1 + np.exp(-0.00368208 * c)) - 1)
def ci(x, lo=2.5, hi=97.5): x = np.asarray(x, float); x = x[np.isfinite(x)]; return [float(np.percentile(x, lo)), float(np.percentile(x, hi))] if len(x) else [None, None]
def fl(x): return None if x is None or not np.isfinite(x) else float(x)

def load(dirp, sp):
    fs = sorted(glob.glob(os.path.join(dirp, 'v2_parts', 'v2_*.parquet')))
    d = pd.concat((pd.read_parquet(f, columns=LOAD, filters=[('speed', '==', sp), ('samp', 'in', [1, 3])]) for f in fs), ignore_index=True)
    bb = np.maximum(d.base.values, 1); d['clk_share'] = (d.clk.values / bb).astype('float32'); d['clk_opp_share'] = (d.clk_opp.values / bb).astype('float32')
    d['band'] = band(d.elo.values).astype('int8'); d['eb'] = ebin(d.cp.values, d.mate_against.values).astype('int8')
    d['grp'] = (d.player.values % np.uint64(NG)).astype('int16'); return d

def crossfit(d, train, seed=29):
    from sklearn.ensemble import HistGradientBoostingRegressor
    rng = np.random.default_rng(seed); fold = pd.factorize(d.gid)[0] % 5; X = d[VF].to_numpy('float32'); y = d.y.values.astype('float32')
    v = np.zeros(len(d), dtype='float32'); ntr = []
    for k in range(5):
        tr = np.flatnonzero((fold != k) & train); te = np.flatnonzero(fold == k); ntr.append(len(tr))
        if len(tr) > CAP: tr = np.sort(rng.choice(tr, CAP, replace=False))
        m = HistGradientBoostingRegressor(**GB).fit(X[tr], y[tr]); v[te] = np.clip(m.predict(X[te]), 0, 1)
    return v, int(np.mean(ntr))

def boot_w(rng): return [np.bincount(rng.integers(0, NG, NG), minlength=NG).astype(float) for _ in range(NREP)]

# ---------------------------------------------------------------- B1
def b1(d, W):
    R = {}
    f = d[['gid', 'player', 'ply', 'eb', 'cls', 'y', 'grp', 'band', 'cp', 'mate_against']].sort_values(['gid', 'player', 'ply'], kind='stable')
    f = f.drop_duplicates(['gid', 'player', 'eb'])                                                         # first position per game, player and bin
    res_view = ((f.cls == 'resign') & (f.y == 0)).values
    for ver, m in (('all', np.ones(len(f), bool)), ('not_resigned', ~res_view)):
        g = f.grp.values[m]; b = f.band.values[m]; k = f.eb.values[m]; y = f.y.values[m].astype(float)
        idx = (g * 4 + b) * 9 + k; n = np.bincount(idx, minlength=NG * 36).reshape(NG, 4, 9); s = np.bincount(idx, weights=y, minlength=NG * 36).reshape(NG, 4, 9)
        def est(w): N = np.tensordot(w, n, 1); return np.tensordot(w, s, 1) / np.where(N > 0, N, np.nan)
        e0 = est(np.ones(NG)); bs = np.array([est(w) for w in W])
        diff = bs[:, 3, :] - bs[:, 0, :]
        R[ver] = {'score': [[fl(e0[bb, kk]) for kk in range(9)] for bb in range(4)],
                  'ci95': [[ci(bs[:, bb, kk]) for kk in range(9)] for bb in range(4)],
                  'n': [[int(n[:, bb, kk].sum()) for kk in range(9)] for bb in range(4)],
                  'top_minus_bottom': [fl(e0[3, kk] - e0[0, kk]) for kk in range(9)], 'top_minus_bottom_ci95': [ci(diff[:, kk]) for kk in range(9)]}
        R[ver]['bins_abs_diff_gt_0.05'] = int(sum(1 for x in R[ver]['top_minus_bottom'] if x is not None and abs(x) > 0.05))
    R['lichess_winpct_at_bin_mean'] = [fl(wp(np.where(f.mate_against.values[f.eb.values == kk] == 1, -1000, f.cp.values[f.eb.values == kk])).mean()) if (f.eb.values == kk).any() else None for kk in range(9)]
    R['n_first_positions'] = int(len(f))
    # calibration of V_own on held-out positions the player played on
    m = d.event.values == 0; v = d.V_own.values[m].astype(float); y = d.y.values[m].astype(float); b = d.band.values[m]; k = d.eb.values[m]
    dec = np.searchsorted(np.quantile(v, np.linspace(0.1, 0.9, 9)), v, side='right'); cal = {}
    for bb in range(4):
        mb = b == bb
        if mb.sum() < 50: cal[BL[bb]] = None; continue
        vb, yb = v[mb], y[mb]; X = np.c_[np.ones(mb.sum()), vb]; coef = np.linalg.lstsq(X, yb, rcond=None)[0]
        cal[BL[bb]] = {'n': int(mb.sum()), 'mean_y_minus_V': float((yb - vb).mean()), 'ols_slope_y_on_V': float(coef[1]), 'brier': float(((yb - vb) ** 2).mean()),
                       'by_decile': [[fl(vb[dec[mb] == q].mean()) if (dec[mb] == q).any() else None, fl(yb[dec[mb] == q].mean()) if (dec[mb] == q).any() else None, int((dec[mb] == q).sum())] for q in range(10)],
                       'by_eval_bin': [[fl(vb[k[mb] == q].mean()) if (k[mb] == q).any() else None, fl(yb[k[mb] == q].mean()) if (k[mb] == q).any() else None, int((k[mb] == q).sum())] for q in range(9)]}
    R['V_own_calibration'] = cal
    # where the same evaluation sits on the odds scale, and the reverse
    va = d.V_own.values.astype(float); ba = d.band.values; ka = d.eb.values
    R['V_own_quartiles_by_bin'] = [[([fl(x) for x in np.quantile(va[(ba == bb) & (ka == kk)], [0.25, 0.5, 0.75])] if ((ba == bb) & (ka == kk)).sum() >= 20 else None) for kk in range(9)] for bb in range(4)]
    cpm = np.where(d.mate_against.values == 1, -2000, d.cp.values).astype(float); dv = np.searchsorted(np.quantile(va, np.linspace(0.1, 0.9, 9)), va, side='right')
    R['V_own_decile_edges'] = [fl(x) for x in np.quantile(va, np.linspace(0.1, 0.9, 9))]
    R['mean_eval_by_V_own_decile'] = [[fl(cpm[(ba == bb) & (dv == q)].mean() / 100) if ((ba == bb) & (dv == q)).sum() >= 20 else None for q in range(10)] for bb in range(4)]
    return R

# ---------------------------------------------------------------- B2
def mh(n, e):
    """n, e: [4 bands, K strata]. Mantel-Haenszel ratio of the event proportion, top band (3) over bottom band (0)."""
    N = n[3] + n[0]; ok = N > 0
    num = (e[3] * n[0] / np.where(ok, N, 1))[ok].sum(); den = (e[0] * n[3] / np.where(ok, N, 1))[ok].sum()
    return num / den if den > 0 else np.nan

def stdz(n, e):
    """Direct standardisation of each band's hazard to the pooled distribution over strata (cells empty for a band are dropped and the weights renormalised)."""
    w = n.sum(0) / n.sum(); out = []
    for bb in range(4):
        ok = n[bb] > 0; out.append(float((w[ok] * e[bb][ok] / n[bb][ok]).sum() / w[ok].sum()) if ok.any() else np.nan)
    return out

def b2(d, W):
    R = {}
    va = d.V_own.values; cp = d.cp.values; ma = d.mate_against.values
    lite = d[['band', 'event', 'grp', 'V_own', 'V_U', 'clk_share', 'ply', 'stm', 'eb']]
    for rk in RISK:
        m = ((cp <= -300) | (ma == 1)) if rk == 'eval3' else (va <= {'odds20': 0.20, 'odds10': 0.10, 'odds30': 0.30}[rk])
        r = lite[m]; b = r.band.values; e = r.event.values.astype(float); g = r.grp.values
        if len(r) < 1000 or e.sum() < 50: R[rk] = None; continue
        qo = np.quantile(r.V_own.values, np.linspace(0.1, 0.9, 9)); do = np.searchsorted(qo, r.V_own.values, side='right')
        qu = np.quantile(r.V_U.values, np.linspace(0.1, 0.9, 9)); du = np.searchsorted(qu, r.V_U.values, side='right')
        qc = np.quantile(r.clk_share.values, [1 / 3, 2 / 3]); ct = np.searchsorted(qc, r.clk_share.values, side='right')
        pb = np.select([r.ply.values <= 40, r.ply.values <= 80], [0, 1], 2)
        cells = {'raw': (np.zeros(len(r), int), 1), 'eval': (r.eb.values.astype(int), 9), 'Vown_dec': (do, 10), 'VU_dec': (du, 10),
                 'state': (((do * 3 + ct) * 2 + r.stm.values) * 3 + pb, 180)}
        out = {'definition': RISK[rk], 'n': [int((b == bb).sum()) for bb in range(4)], 'events': [int(e[b == bb].sum()) for bb in range(4)]}
        for sk, (c, K) in cells.items():
            idx = (g.astype(int) * 4 + b) * K + c
            n = np.bincount(idx, minlength=NG * 4 * K).reshape(NG, 4, K); ev = np.bincount(idx, weights=e, minlength=NG * 4 * K).reshape(NG, 4, K)
            def one(w): nn = np.tensordot(w, n, 1); ee = np.tensordot(w, ev, 1); return [mh(nn, ee)] + stdz(nn, ee)
            e0 = one(np.ones(NG)); bs = np.array([one(w) for w in W])
            out[sk] = {'strata': STRATA[sk], 'ratio_top_bottom': fl(e0[0]), 'ratio_ci95': ci(bs[:, 0]),
                       'std_hazard_by_band': [fl(x) for x in e0[1:]], 'std_hazard_ci95': [ci(bs[:, 1 + bb]) for bb in range(4)]}
        lr0 = math.log(out['raw']['ratio_top_bottom']) if out['raw']['ratio_top_bottom'] else np.nan
        out['share_of_log_raw_ratio_removed'] = {sk: fl((lr0 - math.log(out[sk]['ratio_top_bottom'])) / lr0) if out[sk]['ratio_top_bottom'] and lr0 and np.isfinite(lr0) and lr0 != 0 else None
                                                 for sk in cells if sk != 'raw'}
        R[rk] = out
    return R

# ---------------------------------------------------------------- run, report
def run(a):
    import time
    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    R = {'note': 'v2 pilot, exploratory (D20). Data were analysed under the earlier registration; no confirmatory claim rests on them.',
         'dir': a.dir, 'n_boot': NREP, 'groups': NG, 'speeds': {}}
    rng = np.random.default_rng(SEED); W = boot_w(rng)
    def log(msg): print(f'[b12] {time.strftime("%H:%M:%S")} {msg}', file=sys.stderr, flush=True)
    try:
        import sklearn.ensemble; from threadpoolctl import threadpool_info; log('thread pools: ' + ', '.join(f"{x['internal_api']}={x['num_threads']}" for x in threadpool_info()))
    except Exception: pass
    for sp in SPEEDS:
        part = f'{a.out}_{sp}.json'
        if os.path.exists(part): R['speeds'][sp] = json.load(open(part)); log(f'{sp}: results found, skipped'); continue
        t = time.time(); d = load(a.dir, sp); log(f'{sp}: {len(d):,} positions loaded ({time.time() - t:.0f} s)')
        if len(d) < 5000 or d.event.sum() < 100: R['speeds'][sp] = None; json.dump(None, open(part, 'w')); continue
        pred = os.path.join(a.dir, f'v2_pred_{sp}.parquet')
        if os.path.exists(pred):                                    # saved predictions of an earlier run of the same models
            p = pd.read_parquet(pred)
            assert len(p) == len(d) and (p.gid.values == d.gid.values).all() and (p.player.values == d.player.values).all() and (p.ply.values == d.ply.values).all()
            d['V_own'] = p.V_own.values; d['V_U'] = p.V_U.values; n1 = n2 = None; del p; log(f'{sp}: saved predictions reused')
        else:
            t = time.time(); d['V_own'], n1 = crossfit(d, d.event.values == 0); log(f'{sp}: V_own fitted ({time.time() - t:.0f} s)')
            t = time.time(); d['V_U'], n2 = crossfit(d, ~((d.cls.values == 'resign') & (d.y.values == 0))); log(f'{sp}: V_U fitted ({time.time() - t:.0f} s)')
            d[['gid', 'player', 'ply', 'V_own', 'V_U']].to_parquet(pred, index=False)
        t = time.time(); B1 = b1(d, W); log(f'{sp}: B1 done ({time.time() - t:.0f} s)')
        t = time.time(); B2 = b2(d, W); log(f'{sp}: B2 done ({time.time() - t:.0f} s)')
        R['speeds'][sp] = {'n_positions': int(len(d)), 'n_events': int(d.event.sum()), 'n_players': int(d.player.nunique()), 'n_games': int(d.gid.nunique()),
                           'train_rows_mean': {'V_own': n1, 'V_U': n2}, 'B1': B1, 'B2': B2}
        json.dump(R['speeds'][sp], open(part, 'w'), indent=1)
        del d
    json.dump(R, open(a.out + '.json', 'w'), indent=1); open(a.out + '.md', 'w').write(report([R]))

def f3(x): return '' if x is None else f'{x:.3f}'
def fci(c): return '' if c is None or c[0] is None else f'[{c[0]:.3f}, {c[1]:.3f}]'

def report(Rs):
    L = ['# v2 pilot B1 and B2 (exploratory, D20)', '', 'Game sample, positions at evaluation -1.00 or worse. Intervals: 95% percentile bootstrap over 40 player groups, conditional on the fitted value models.', '']
    for R in Rs:
        L += [f'## {R["dir"]}', '']
        for sp, S in R['speeds'].items():
            if S is None: L += [f'### {sp}: too few positions', '']; continue
            L += [f'### {sp}', '', f'{S["n_positions"]:,} positions, {S["n_events"]:,} resignations, {S["n_players"]:,} players, {S["n_games"]:,} games.', '']
            B = S['B1']
            for ver in ('all', 'not_resigned'):
                L += [f'B1 realised score of the player at the first position in each evaluation bin ({ver}; Lichess formula in the last column)', '',
                      '| bin | ' + ' | '.join(BL) + ' | top - bottom [95% CI] | Lichess |', '|' + '---|' * 7]
                for k in range(9):
                    L.append(f'| {EBL[k]} | ' + ' | '.join(f3(B[ver]['score'][bb][k]) for bb in range(4)) + f' | {f3(B[ver]["top_minus_bottom"][k])} {fci(B[ver]["top_minus_bottom_ci95"][k])} | {f3(B["lichess_winpct_at_bin_mean"][k])} |')
                L += ['', f'Bins with an absolute top-bottom difference above 0.05: {B[ver]["bins_abs_diff_gt_0.05"]} of 9.', '']
            L += ['B1 calibration of V_own (held-out positions played on)', '', '| band | n | mean(y - V) | slope y on V | Brier |', '|---|---|---|---|---|']
            for bl, c in B['V_own_calibration'].items():
                if c: L.append(f'| {bl} | {c["n"]:,} | {c["mean_y_minus_V"]:+.4f} | {c["ols_slope_y_on_V"]:.3f} | {c["brier"]:.4f} |')
            L += ['', 'B1 median V_own by evaluation bin', '', '| bin | ' + ' | '.join(BL) + ' |', '|' + '---|' * 5]
            for k in range(9):
                L.append(f'| {EBL[k]} | ' + ' | '.join(('' if B['V_own_quartiles_by_bin'][bb][k] is None else f3(B['V_own_quartiles_by_bin'][bb][k][1])) for bb in range(4)) + ' |')
            L += ['', 'B1 mean evaluation (pawns) by decile of V_own', '', '| decile | ' + ' | '.join(BL) + ' |', '|' + '---|' * 5]
            for q in range(10):
                L.append(f'| {q + 1} | ' + ' | '.join(('' if B['mean_eval_by_V_own_decile'][bb][q] is None else f'{B["mean_eval_by_V_own_decile"][bb][q]:.2f}') for bb in range(4)) + ' |')
            L += ['']
            for rk, O in S['B2'].items():
                if O is None: continue
                L += [f'B2 risk set {rk} ({O["definition"]}): positions ' + ', '.join(f'{x:,}' for x in O['n']) + '; resignations ' + ', '.join(f'{x:,}' for x in O['events']), '',
                      '| adjustment | ratio top/bottom [95% CI] | share of log raw ratio removed | standardised hazard by band |', '|---|---|---|---|']
                for sk in STRATA:
                    o = O[sk]; sh = O['share_of_log_raw_ratio_removed'].get(sk)
                    L.append(f'| {o["strata"]} | {f3(o["ratio_top_bottom"])} {fci(o["ratio_ci95"])} | {"" if sh is None else f"{sh:.2f}"} | ' + ', '.join(f3(x) for x in o['std_hazard_by_band']) + ' |')
                L += ['']
    return '\n'.join(L) + '\n'

def summary(a):
    Rs = [json.load(open(p)) for p in a.summary]
    L = ['# v2 pilot B1 and B2 across months (exploratory, D20)', '', '| month | speed | B1 bins with abs diff > 0.05 (all) | eval3 raw | eval3 eval | eval3 V_own | eval3 state | odds20 raw | odds20 V_own | odds20 state |', '|' + '---|' * 10]
    for R in Rs:
        for sp, S in R['speeds'].items():
            if S is None: continue
            g = lambda rk, sk: f3(S['B2'][rk][sk]['ratio_top_bottom']) if S['B2'].get(rk) else ''
            L.append(f'| {os.path.basename(R["dir"])} | {sp} | {S["B1"]["all"]["bins_abs_diff_gt_0.05"]} | {g("eval3", "raw")} | {g("eval3", "eval")} | {g("eval3", "Vown_dec")} | {g("eval3", "state")} | {g("odds20", "raw")} | {g("odds20", "Vown_dec")} | {g("odds20", "state")} |')
    open(a.out + '.md', 'w').write('\n'.join(L) + '\n\n' + report(Rs))

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--dir'); ap.add_argument('--out', required=True); ap.add_argument('--summary', nargs='*')
    a = ap.parse_args()
    summary(a) if a.summary else run(a)
