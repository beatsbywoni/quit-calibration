#!/usr/bin/env python3
"""v2 pilot, steps B3 (value of time) and B4 (stake). Exploratory; see D21.
Needs numpy, pandas, pyarrow, scikit-learn, threadpoolctl. Run after v2_b12.py for the same month.

  python3 02_code/v2_b34.py --dir 03_work/chess_2026-09 --out 04_output/v2/b34_2026-09
  python3 02_code/v2_b34.py --summary 04_output/v2/b34_2026-0*.json --out 04_output/v2/b34_summary

Positions: game sample, as in v2_b12.py; V_own and V_U are read from <dir>/v2_pred_<speed>.parquet.
T_end: expected time left if the game is played to a natural end, log(1 + seconds), cross-fitted gradient boosting
(settings and folds of V_own) trained on positions played on in games not ended by a resignation (mate, time,
draw), target the realised seconds left. A model trained on all positions played on would carry the player's own
later resignations into the time measure, so that states with a high hazard would mechanically show short times.
S: Glicko factor c (rating points per unit of score) of the player in the month, mean of log c over the player's
other decisive games with |score - E| >= 0.25 (leave this game out; E from the rating difference, Elo form).
Hazard models: logistic regression on the positions of the risk set, band intercepts, standard errors clustered
by player. Writes <out>.json, <out>.md, <out>_<speed>.json and <dir>/v2_predT_<speed>.parquet."""
import os, sys, json, glob, math, argparse, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v2_b12 import VF, GB, CAP, SPEEDS, BL, band, ebin

COLS = ['gid', 'player', 'opp', 'speed', 'samp', 'ply', 'cp', 'mate_against', 'mate_dist', 'elo', 'elo_diff', 'clk', 'clk_opp', 'inc', 'base',
        'stm', 'mat', 'mat_opp', 'drop2', 'dur', 'event', 'cls', 'y', 'rd', 'rd_opp', 'sec_left', 'arena', 'ts']
RISK = {'odds20': 0.20, 'odds10': 0.10, 'odds30': 0.30}
PROV = math.log(63.0)          # c of about 63 corresponds to a rating deviation of about 110 (provisional rating on Lichess)
MODELS = {
    'T1': ['band', 'logV', 'logV2', 'stm', 'ldur'],
    'T2': ['band', 'logV', 'logV2', 'stm', 'ldur', 'logT'],
    'T3': ['band', 'logV', 'logV2', 'stm', 'ldur', 'logTxband'],
    'T4': ['band', 'logV', 'logV2', 'stm', 'ldur', 'lnom', 'lclk', 'lclko'],
    'T5': ['band', 'logV', 'logV2', 'stm', 'ldur', 'logT', 'arena', 'arena_pm'],
    'S0': ['band', 'logV', 'logV2', 'stm', 'ldur', 'logT'],
    'S1': ['band', 'logV', 'logV2', 'stm', 'ldur', 'logT', 'logS'],
    'S2': ['band', 'logV', 'logV2', 'stm', 'ldur', 'logT', 'logS', 'lnexp'],
    'S3': ['band', 'logV', 'logV2', 'stm', 'ldur', 'logT', 'logS', 'lnexp', 'logS_pm'],
    'S4': ['band', 'logV', 'logV2', 'stm', 'ldur', 'logT', 'logS', 'lnexp', 'logSopp'],
    'S5': ['band', 'logV', 'logV2', 'stm', 'ldur', 'logT', 'prov', 'lnexp'],
    'TH': ['band', 'logV', 'stm', 'ldur', 'logT', 'logS', 'lnexp'],
    'THU': ['band', 'logVU', 'stm', 'ldur', 'logT', 'logS', 'lnexp']}
SAMPLE = {'T1': 'all', 'T2': 'all', 'T3': 'all', 'T4': 'all', 'T5': 'arena', 'S0': 'stake', 'S1': 'stake', 'S2': 'stake', 'S3': 'stake',
          'S4': 'stake_opp', 'S5': 'stake', 'TH': 'stake', 'THU': 'stake'}
SENS = ['T2', 'S2']            # models refitted on the other risk sets

def log(msg): print(f'[b34] {time.strftime("%H:%M:%S")} {msg}', file=sys.stderr, flush=True)
def fl(x): return None if x is None or not np.isfinite(x) else float(x)

def load(dirp, sp):
    fs = sorted(glob.glob(os.path.join(dirp, 'v2_parts', 'v2_*.parquet')))
    d = pd.concat((pd.read_parquet(f, columns=COLS, filters=[('speed', '==', sp), ('samp', 'in', [1, 3])]) for f in fs), ignore_index=True)
    bb = np.maximum(d.base.values, 1); d['clk_share'] = (d.clk.values / bb).astype('float32'); d['clk_opp_share'] = (d.clk_opp.values / bb).astype('float32')
    d['band'] = band(d.elo.values).astype('int8'); return d, fs

def crossfit_reg(d, train, target, seed=29):
    from sklearn.ensemble import HistGradientBoostingRegressor
    rng = np.random.default_rng(seed); fold = pd.factorize(d.gid)[0] % 5; X = d[VF].to_numpy('float32')
    v = np.zeros(len(d), dtype='float32')
    for k in range(5):
        tr = np.flatnonzero((fold != k) & train); te = np.flatnonzero(fold == k)
        if len(tr) > CAP: tr = np.sort(rng.choice(tr, CAP, replace=False))
        m = HistGradientBoostingRegressor(**GB).fit(X[tr], target[tr]); v[te] = m.predict(X[te])
    return v

def stakes(fs, sp):
    """One row per (game, player) from every sample, both sides of each row: leave-one-game-out mean of log c."""
    t = pd.concat((pd.read_parquet(f, columns=['gid', 'player', 'opp', 'elo_diff', 'y', 'rd', 'rd_opp', 'samp', 'ts'], filters=[('speed', '==', sp)]) for f in fs), ignore_index=True)
    t = t.drop_duplicates(['gid', 'player'])
    gs = (t.samp.values & 1) > 0
    A = pd.DataFrame({'gid': t.gid.values, 'pl': t.player.values, 'd': t.elo_diff.values, 's': t.y.values, 'rd': t.rd.values, 'ts': t.ts.values, 'gs': gs})
    B = pd.DataFrame({'gid': t.gid.values, 'pl': t.opp.values, 'd': -t.elo_diff.values, 's': 1 - t.y.values, 'rd': t.rd_opp.values, 'ts': t.ts.values, 'gs': gs})
    del t
    G = pd.concat([A, B], ignore_index=True).drop_duplicates(['gid', 'pl']); del A, B
    E = 1 / (1 + 10 ** (-G.d.values / 400.0)); dif = G.s.values - E; rd = G.rd.values.astype(float)
    with np.errstate(divide='ignore', invalid='ignore'):
        c = rd / dif
        ok = np.isin(G.s.values, [0.0, 1.0]) & (np.abs(dif) >= 0.25) & np.isfinite(rd) & (rd != 0) & (c > 0)
        lc = np.where(ok, np.log(np.where(ok, c, 1.0)), 0.0)
    G['ok'] = ok; G['lc'] = lc
    code, uniq = pd.factorize(G.pl.values)
    ssum = np.bincount(code, weights=lc); nok = np.bincount(code, weights=ok.astype(float)); ngs = np.bincount(code, weights=G.gs.values.astype(float))
    den = nok[code] - ok
    with np.errstate(divide='ignore', invalid='ignore'):
        G['loo'] = np.where(den >= 2, (ssum[code] - lc) / np.where(den > 0, den, 1), np.nan)
    G['nexp'] = ngs[code]
    # reliability: consecutive decisive well-conditioned games of the same player
    H = G[ok].sort_values(['pl', 'ts'], kind='stable'); same = H.pl.values[1:] == H.pl.values[:-1]
    rel = float(np.corrcoef(H.lc.values[:-1][same], H.lc.values[1:][same])[0, 1]) if same.sum() > 100 else None
    diag = {'game_player_rows': int(len(G)), 'well_conditioned': int(ok.sum()), 'players': int(len(uniq)),
            'consecutive_pairs': int(same.sum()), 'corr_log_c_consecutive_games': rel,
            'log_c_quantiles': [fl(x) for x in np.quantile(lc[ok], [0.05, 0.25, 0.5, 0.75, 0.95])] if ok.any() else None}
    return G[['gid', 'pl', 'loo', 'nexp']], diag

def design(r, terms):
    cols = []; names = []
    for t in terms:
        if t == 'band':
            for b in range(4): cols.append((r['band'] == b).astype(float)); names.append(f'band_{BL[b]}')
        elif t == 'logTxband':                                   # centred, so that the band intercepts refer to the mean time
            lt = r['logT'] - r['logT'].mean()
            for b in range(4): cols.append(lt * (r['band'] == b)); names.append(f'logT_x_{BL[b]}')
        else: cols.append(r[t].astype(float)); names.append(t)
    return np.column_stack(cols), names

def logit(X, y, grp, maxit=30):
    n, k = X.shape; b = np.zeros(k); pm = y.mean(); b[:4] = math.log(pm / (1 - pm))      # the first four columns are the band intercepts
    CH = 1_000_000
    for it in range(maxit):
        g = np.zeros(k); H = np.zeros((k, k)); ll = 0.0
        for s in range(0, n, CH):
            Xs = X[s:s + CH]; eta = Xs @ b; p = 1 / (1 + np.exp(-eta)); w = p * (1 - p)
            g += Xs.T @ (y[s:s + CH] - p); H += (Xs * w[:, None]).T @ Xs
            ll += float(np.sum(y[s:s + CH] * np.log(np.clip(p, 1e-300, 1)) + (1 - y[s:s + CH]) * np.log(np.clip(1 - p, 1e-300, 1))))
        step = np.linalg.solve(H, g); b = b + step
        if np.max(np.abs(step)) < 1e-7: break
    G = grp.max() + 1; S = np.zeros((G, k))
    for s in range(0, n, CH):
        Xs = X[s:s + CH]; p = 1 / (1 + np.exp(-(Xs @ b))); rr = y[s:s + CH] - p
        for j in range(k): S[:, j] += np.bincount(grp[s:s + CH], weights=Xs[:, j] * rr, minlength=G)
    Hi = np.linalg.inv(H); V = Hi @ (S.T @ S) @ Hi * G / max(G - 1, 1)
    return b, V, it + 1, ll

def fit(r, mk, grp):
    X, names = design(r, MODELS[mk]); y = r['event'].astype(float)
    keep = [j for j in range(X.shape[1]) if j < 4 or np.nanstd(X[:, j]) > 1e-9]           # a covariate constant in the sample is dropped
    dropped = [names[j] for j in range(X.shape[1]) if j not in keep]; X = X[:, keep]; names = [names[j] for j in keep]
    b, V, it, ll = logit(X, y, grp)
    se = np.sqrt(np.diag(V)); out = {'n': int(len(y)), 'events': int(y.sum()), 'iterations': it, 'loglik': ll,
                                     'coef': {nm: [fl(b[j]), fl(se[j])] for j, nm in enumerate(names)}}
    i0, i3 = 0, 3; dlt = b[i3] - b[i0]; vd = V[i3, i3] + V[i0, i0] - 2 * V[i3, i0]
    ex = lambda x: math.exp(x) if abs(x) < 700 else float('nan')
    out['OR_top_bottom'] = [fl(ex(dlt)), fl(ex(dlt - 1.96 * math.sqrt(max(vd, 0)))), fl(ex(dlt + 1.96 * math.sqrt(max(vd, 0))))]
    out['OR_by_band_vs_bottom'] = [fl(ex(b[j] - b[0])) for j in range(4)]; out['dropped'] = dropped
    if mk in ('TH', 'THU'):
        j = {nm: i for i, nm in enumerate(names)}; vn = 'logV' if mk == 'TH' else 'logVU'
        def wald(a, bb, sign):
            if a not in j or bb not in j: return [None, None, None]
            est = b[j[a]] - sign * b[j[bb]]; var = V[j[a], j[a]] + V[j[bb], j[bb]] - 2 * sign * V[j[a], j[bb]]; return [fl(est), fl(math.sqrt(var)), fl(est / math.sqrt(var))]
        out['test_beta_minus_delta'] = wald(vn, 'logS', 1); out['test_beta_plus_gamma'] = wald(vn, 'logT', -1)
    return out

def run_speed(a, sp, R):
    d, fs = load(a.dir, sp); log(f'{sp}: {len(d):,} positions loaded')
    if len(d) < 5000 or d.event.sum() < 100: return None
    p = pd.read_parquet(os.path.join(a.dir, f'v2_pred_{sp}.parquet'))
    assert len(p) == len(d) and (p.gid.values == d.gid.values).all() and (p.player.values == d.player.values).all() and (p.ply.values == d.ply.values).all()
    d['V_own'] = p.V_own.values; d['V_U'] = p.V_U.values; del p
    pt = os.path.join(a.dir, f'v2_predT_{sp}.parquet'); tgt = np.log1p(np.maximum(d.sec_left.values.astype(float), 0)).astype('float32')
    train = (d.event.values == 0) & (d.cls.values != 'resign') & np.isfinite(tgt)
    if os.path.exists(pt):
        q = pd.read_parquet(pt); assert len(q) == len(d) and (q.gid.values == d.gid.values).all() and (q.ply.values == d.ply.values).all() and (q.player.values == d.player.values).all()
        d['logT'] = q.logT.values; del q; log(f'{sp}: saved T_end reused')
    else:
        t0 = time.time(); d['logT'] = crossfit_reg(d, train, np.where(np.isfinite(tgt), tgt, 0).astype('float32')); log(f'{sp}: T_end fitted ({time.time() - t0:.0f} s)')
        d[['gid', 'player', 'ply', 'logT']].to_parquet(pt, index=False)
    O = {'n_positions': int(len(d)), 'n_train_T_end': int(train.sum())}
    # T_end diagnostics on held-out positions of games played to a natural end
    res = tgt - d.logT.values; cal = {}
    for b in range(4):
        m = train & (d.band.values == b)
        if m.sum() > 100: cal[BL[b]] = {'n': int(m.sum()), 'mean_resid': fl(res[m].mean()), 'r2': fl(1 - res[m].var() / tgt[m].var())}
    O['T_end_calibration'] = cal
    # risk sets
    v = d.V_own.values
    d['logV'] = np.log(np.maximum(v, 0.005)); d['logVU'] = np.log(np.maximum(d.V_U.values, 0.005)); d['logV2'] = (d.logV - d.logV.mean()) ** 2; d['ldur'] = np.log1p(d.dur.values)
    d['lnom'] = np.log(d.base.values + 40.0 * d.inc.values + 1.0); d['lclk'] = np.log1p(d.clk.values); d['lclko'] = np.log1p(d.clk_opp.values)
    G, sdiag = stakes(fs, sp); O['stake_diagnostics'] = sdiag; log(f'{sp}: stakes computed')
    k1 = pd.MultiIndex.from_arrays([G.gid.values, G.pl.values]); s_loo = pd.Series(G.loo.values, index=k1); s_n = pd.Series(G.nexp.values, index=k1); del G
    k2 = pd.MultiIndex.from_arrays([d.gid.values, d.player.values]); k3 = pd.MultiIndex.from_arrays([d.gid.values, d.opp.values])
    d['logS'] = s_loo.reindex(k2).values; d['lnexp'] = np.log1p(s_n.reindex(k2).fillna(0).values); d['logSopp'] = s_loo.reindex(k3).values
    del s_loo, s_n, k1, k2, k3
    d['prov'] = (d.logS.values >= PROV).astype(float)
    for rk, thr in RISK.items():
        r = d[v <= thr].copy(); r.reset_index(drop=True, inplace=True)
        r['arena_pm'] = r.groupby('player').arena.transform('mean'); r['logS_pm'] = r.groupby('player').logS.transform('mean')
        Q = {'n': [int((r.band.values == b).sum()) for b in range(4)], 'events': [int(r.event.values[r.band.values == b].sum()) for b in range(4)]}
        # identification: spread of logT within V_own decile x band cells
        dec = np.searchsorted(np.quantile(r.V_own.values, np.linspace(0.1, 0.9, 9)), r.V_own.values, side='right'); cell = dec * 4 + r.band.values
        cm = pd.Series(r.logT.values).groupby(cell).transform('mean').values
        Q['logT_sd_total'] = fl(r.logT.std()); Q['logT_sd_within_Vdecile_band'] = fl(np.sqrt(np.mean((r.logT.values - cm) ** 2)))
        st = np.isfinite(r.logS.values); Q['stake_coverage_by_band'] = [fl(st[r.band.values == b].mean()) for b in range(4)]
        Q['median_c_by_band'] = [fl(math.exp(np.median(r.logS.values[st & (r.band.values == b)]))) if (st & (r.band.values == b)).any() else None for b in range(4)]
        Q['provisional_share_by_band'] = [fl(r.prov.values[st & (r.band.values == b)].mean()) if (st & (r.band.values == b)).any() else None for b in range(4)]
        Q['models'] = {}
        need = ['band', 'event', 'logV', 'logVU', 'logV2', 'stm', 'ldur', 'logT', 'lnom', 'lclk', 'lclko', 'arena', 'arena_pm', 'logS', 'lnexp', 'logS_pm', 'logSopp', 'prov']
        A = {c: r[c].values for c in need}; pl = r.player.values
        masks = {'all': np.ones(len(r), bool), 'arena': A['arena'] >= 0, 'stake': np.isfinite(A['logS'])}
        masks['stake_opp'] = masks['stake'] & np.isfinite(A['logSopp'])
        for mk in MODELS:
            if rk != 'odds20' and mk not in SENS: continue
            smp = SAMPLE[mk]; m = masks[smp]
            if m.sum() < 5000 or A['event'][m].sum() < 100 or (smp == 'arena' and A['arena'][m].std() == 0): Q['models'][mk] = None; continue
            sub = A if smp == 'all' else {c: x[m] for c, x in A.items()}; gg = pd.factorize(pl[m])[0]
            t0 = time.time(); Q['models'][mk] = fit(sub, mk, gg); log(f'{sp} {rk} {mk}: n={m.sum():,} ({time.time() - t0:.0f} s)')
            del sub
        O[rk] = Q
        del r
    return O

def run(a):
    import sklearn.ensemble                                     # load the OpenMP runtime before the limit is set
    from threadpoolctl import threadpool_limits
    nthr = int(os.environ.get('V2_THREADS', '1')); threadpool_limits(nthr)
    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    R = {'note': 'v2 pilot, exploratory (D21). Data were analysed under the earlier registration; no confirmatory claim rests on them.', 'dir': a.dir, 'threads': nthr, 'speeds': {}}
    log(f'threads limited to {nthr}')
    for sp in SPEEDS:
        part = f'{a.out}_{sp}.json'
        if os.path.exists(part): R['speeds'][sp] = json.load(open(part)); log(f'{sp}: results found, skipped'); continue
        O = run_speed(a, sp, R); R['speeds'][sp] = O; json.dump(O, open(part, 'w'), indent=1)
    json.dump(R, open(a.out + '.json', 'w'), indent=1); open(a.out + '.md', 'w').write(report([R]))

def cf(m, k):
    if not m or k not in m['coef']: return ''
    b, s = m['coef'][k]; return f'{b:+.3f} ({s:.3f})'
def orx(m): return '' if not m else f'{m["OR_top_bottom"][0]:.2f} [{m["OR_top_bottom"][1]:.2f}, {m["OR_top_bottom"][2]:.2f}]'

def report(Rs):
    L = ['# v2 pilot B3 and B4 (exploratory, D21)', '', 'Logistic hazard models on the risk set, band intercepts, standard errors clustered by player (in parentheses). OR = odds ratio of the top band (2000+) to the bottom band (<1200).', '']
    for R in Rs:
        L += [f'## {R["dir"]}', '']
        for sp, S in R['speeds'].items():
            if not S: continue
            L += [f'### {sp}', '', 'T_end held-out calibration (games played to a natural end): ' + '; '.join(f'{k} resid {v["mean_resid"]:+.3f}, R2 {v["r2"]:.2f}' for k, v in S['T_end_calibration'].items()), '',
                  'Stakes: ' + json.dumps(S['stake_diagnostics']), '']
            for rk in RISK:
                Q = S.get(rk)
                if not Q: continue
                L += [f'Risk set {rk}: positions {Q["n"]}, resignations {Q["events"]}; sd of logT {Q["logT_sd_total"]:.3f}, within V decile x band {Q["logT_sd_within_Vdecile_band"]:.3f}; stake coverage ' + ', '.join(f3(x) for x in Q['stake_coverage_by_band']) + '; median c ' + ', '.join(f1(x) for x in Q['median_c_by_band']) + '; provisional share ' + ', '.join(f3(x) for x in Q['provisional_share_by_band']), '',
                      '| model | n | OR top/bottom | logV | logT | lnom | arena | logS | logS_pm | logSopp | prov |', '|' + '---|' * 11]
                for mk, m in Q['models'].items():
                    if m is None: L.append(f'| {mk} | not fitted |' + ' |' * 9); continue
                    L.append(f'| {mk} | {m["n"]:,} | {orx(m)} | {cf(m, "logV")} | {cf(m, "logT")} | {cf(m, "lnom")} | {cf(m, "arena")} | {cf(m, "logS")} | {cf(m, "logS_pm")} | {cf(m, "logSopp")} | {cf(m, "prov")} |')
                for tk in ('TH', 'THU'):
                    th = Q['models'].get(tk)
                    if th and th['test_beta_minus_delta'][0] is not None:
                        L += ['', f'Threshold model {tk}: beta {cf(th, "logV" if tk == "TH" else "logVU")}, gamma {cf(th, "logT")}, delta {cf(th, "logS")}; beta - delta {th["test_beta_minus_delta"][0]:+.3f} (z {th["test_beta_minus_delta"][2]:.1f}); beta + gamma {th["test_beta_plus_gamma"][0]:+.3f} (z {th["test_beta_plus_gamma"][2]:.1f})']
                t3 = Q['models'].get('T3')
                if t3: L += ['', 'T3 logT by band: ' + ', '.join(f'{BL[b]} {cf(t3, "logT_x_" + BL[b])}' for b in range(4))]
                L += ['']
    return '\n'.join(L) + '\n'
def f3(x): return '' if x is None else f'{x:.3f}'
def f1(x): return '' if x is None else f'{x:.1f}'

def summary(a):
    Rs = [json.load(open(p)) for p in a.summary]
    L = ['# v2 pilot B3 and B4 across months (exploratory, D21)', '', '| month | speed | T2 gamma | T4 lnom | T5 arena | S2 delta | S3 delta | S3 logS_pm | OR T1 | OR T2 | OR S0 | OR S2 |', '|' + '---|' * 12]
    for R in Rs:
        for sp, S in R['speeds'].items():
            if not S or not S.get('odds20'): continue
            M = S['odds20']['models']; g = lambda mk, k: cf(M.get(mk), k)
            L.append(f'| {os.path.basename(R["dir"])} | {sp} | {g("T2", "logT")} | {g("T4", "lnom")} | {g("T5", "arena")} | {g("S2", "logS")} | {g("S3", "logS")} | {g("S3", "logS_pm")} | {orx(M.get("T1"))} | {orx(M.get("T2"))} | {orx(M.get("S0"))} | {orx(M.get("S2"))} |')
    open(a.out + '.md', 'w').write('\n'.join(L) + '\n\n' + report(Rs))

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--dir'); ap.add_argument('--out', required=True); ap.add_argument('--summary', nargs='*')
    a = ap.parse_args()
    summary(a) if a.summary else run(a)
