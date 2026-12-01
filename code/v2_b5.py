#!/usr/bin/env python3
"""v2 pilot, step B5 (decomposition of the rating gap) with the stake measure rebuilt from earlier games. Exploratory; see D22.
Needs numpy, pandas, pyarrow, threadpoolctl. Run after v2_b12.py and v2_b34.py for the same month.

  python3 02_code/v2_b5.py --dir 03_work/chess_2026-09 --out 04_output/v2/b5_2026-09
  python3 02_code/v2_b5.py --summary 04_output/v2/b5_2026-0*.json --out 04_output/v2/b5_summary

Positions: game sample, risk set V_own 0.20 or lower. V_own (v2_pred) and log T_end (v2_predT) are read from earlier runs.
Stake from earlier games: for each game of a player, S_pre = mean log c over the player's (up to) five most recent
earlier decisive games with |score - E| >= 0.25 in the same time control, from this month and the month before when
its parts exist (games of both samples, both sides of each row). The opponent's S_pre likewise. Nothing about the
current game enters either measure. Activity: number of the player's games in the game sample in the month."""
import os, sys, json, glob, math, argparse, time, zlib, itertools, re
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v2_b12 import SPEEDS, BL, band

COLS = ['gid', 'player', 'opp', 'speed', 'samp', 'ply', 'cp', 'mate_against', 'elo', 'elo_diff', 'clk', 'clk_opp', 'inc', 'base',
        'stm', 'dur', 'event', 'cls', 'y', 'own_err', 'opp_err', 'best', 'opp_gain_last', 'prev', 'ts']
BASE = ['band', 'logV', 'logV2']
BLOCKS = {'dynamics': ['stm', 'ldur'], 'time': ['lclk', 'lclko', 'lnom', 'logT'], 'stake': ['S_f', 'S_miss', 'So_f', 'So_miss', 'sess'],
          'cues': ['l_opp_err', 'l_own_err', 'best_s', 'ogl_s'], 'activity': ['lact']}
STAKE_MODELS = {
    'K1': ['band', 'logV', 'logV2', 'stm', 'logT', 'S_pre', 'sess', 'lact'],
    'K2': ['band', 'logV', 'logV2', 'stm', 'logT', 'S_pre', 'sess', 'lact', 'S_pre_pm'],
    'K3': ['band', 'logV', 'logV2', 'stm', 'logT', 'S_pre', 'sess', 'lact', 'So_pre'],
    'K4': ['band', 'logV', 'logV2', 'stm', 'logT', 'S_pre', 'sess', 'lact', 'So_pre', 'So_pre_pm']}
THR = 0.20; K_PRE = 5

def log(msg): print(f'[b5] {time.strftime("%H:%M:%S")} {msg}', file=sys.stderr, flush=True)
def fl(x): return None if x is None or not np.isfinite(x) else float(x)

def logit(X, y, grp=None, maxit=30):
    n, k = X.shape; b = np.zeros(k); pm = y.mean(); b[:4] = math.log(pm / (1 - pm)); CH = 1_000_000
    for it in range(maxit):
        g = np.zeros(k); H = np.zeros((k, k))
        for s in range(0, n, CH):
            Xs = X[s:s + CH]; p = 1 / (1 + np.exp(-(Xs @ b))); g += Xs.T @ (y[s:s + CH] - p); H += (Xs * (p * (1 - p))[:, None]).T @ Xs
        step = np.linalg.solve(H, g); b = b + step
        if np.max(np.abs(step)) < 1e-7: break
    if grp is None: return b, None, it + 1
    G = grp.max() + 1; S = np.zeros((G, k))
    for s in range(0, n, CH):
        Xs = X[s:s + CH]; p = 1 / (1 + np.exp(-(Xs @ b))); rr = y[s:s + CH] - p
        for j in range(k): S[:, j] += np.bincount(grp[s:s + CH], weights=Xs[:, j] * rr, minlength=G)
    Hi = np.linalg.inv(H); return b, Hi @ (S.T @ S) @ Hi * G / max(G - 1, 1), it + 1

def design(A, terms):
    cols, names = [], []
    for t in terms:
        if t == 'band':
            for b in range(4): cols.append((A['band'] == b).astype(float)); names.append(f'band_{BL[b]}')
        else: cols.append(A[t].astype(float)); names.append(t)
    X = np.column_stack(cols); keep = [j for j in range(X.shape[1]) if j < 4 or np.std(X[:, j]) > 1e-9]
    return X[:, keep], [names[j] for j in keep]

def fit(A, terms, se=True, grp=None):
    X, names = design(A, terms); y = A['event'].astype(float)
    b, V, it = logit(X, y, grp if se else None)
    out = {'n': int(len(y)), 'events': int(y.sum()), 'iterations': it, 'log_OR_by_band_vs_bottom': [fl(b[j] - b[0]) for j in range(4)]}
    if se:
        sd = np.sqrt(np.diag(V)); out['coef'] = {nm: [fl(b[j]), fl(sd[j])] for j, nm in enumerate(names)}
        d = b[3] - b[0]; v = V[3, 3] + V[0, 0] - 2 * V[3, 0]; out['OR_top_bottom'] = [fl(math.exp(d)), fl(math.exp(d - 1.96 * math.sqrt(v))), fl(math.exp(d + 1.96 * math.sqrt(v)))]
    else: out['OR_top_bottom'] = [fl(math.exp(b[3] - b[0])), None, None]
    return out

def prev_month_dir(d):
    m = re.search(r'(\d{4})-(\d{2})$', d.rstrip('/'))
    if not m: return None
    y, mo = int(m.group(1)), int(m.group(2)); y, mo = (y - 1, 12) if mo == 1 else (y, mo - 1)
    p = re.sub(r'\d{4}-\d{2}$', f'{y:04d}-{mo:02d}', d.rstrip('/'))
    return p if os.path.isdir(os.path.join(p, 'v2_parts')) else None

def game_table(dirs, sp):
    rows = []
    for dd, is_cur in dirs:
        for f in sorted(glob.glob(os.path.join(dd, 'v2_parts', 'v2_*.parquet'))):
            x = pd.read_parquet(f, columns=['gid', 'player', 'opp', 'elo_diff', 'y', 'rd', 'rd_opp', 'samp', 'ts'], filters=[('speed', '==', sp)]); x['cur'] = is_cur; rows.append(x)
    t = pd.concat(rows, ignore_index=True).drop_duplicates(['gid', 'player']); gs = (t.samp.values & 1) > 0
    A = pd.DataFrame({'gid': t.gid.values, 'pl': t.player.values, 'd': t.elo_diff.values, 's': t.y.values, 'rd': t.rd.values, 'ts': t.ts.values, 'gs': gs, 'cur': t.cur.values})
    B = pd.DataFrame({'gid': t.gid.values, 'pl': t.opp.values, 'd': -t.elo_diff.values, 's': 1 - t.y.values, 'rd': t.rd_opp.values, 'ts': t.ts.values, 'gs': gs, 'cur': t.cur.values})
    del t
    G = pd.concat([A, B], ignore_index=True).drop_duplicates(['gid', 'pl']); del A, B
    E = 1 / (1 + 10 ** (-G.d.values / 400.0)); dif = G.s.values - E; rd = G.rd.values.astype(float)
    with np.errstate(divide='ignore', invalid='ignore'):
        c = rd / dif; ok = np.isin(G.s.values, [0.0, 1.0]) & (np.abs(dif) >= 0.25) & np.isfinite(rd) & (rd != 0) & (c > 0)
        G['lc'] = np.where(ok, np.log(np.where(ok, c, 1.0)), np.nan)
    G['ok'] = ok
    return G

def prior_stake(G):
    """Mean log c over the (up to) K_PRE most recent earlier well-conditioned games of the same player (strictly earlier start)."""
    code, _ = pd.factorize(G.pl.values); key = code.astype(np.int64) * (1 << 33) + G.ts.values.astype(np.int64)
    ok = G.ok.values; ko = key[ok]; lo = G.lc.values[ok]; o = np.argsort(ko, kind='stable'); ko = ko[o]; lo = lo[o]; co = code[ok][o]
    cs = np.r_[0.0, np.cumsum(lo)]
    first = np.full(code.max() + 1, -1, dtype=np.int64); u, fi = np.unique(co, return_index=True); first[u] = fi
    idx = np.searchsorted(ko, key, side='left')                        # number of ok entries with a smaller key
    k = np.where(first[code] >= 0, idx - first[code], 0); k = np.maximum(k, 0); m = np.minimum(k, K_PRE)
    with np.errstate(invalid='ignore', divide='ignore'):
        s = np.where(m > 0, (cs[idx] - cs[np.maximum(idx - m, 0)]) / np.where(m > 0, m, 1), np.nan)
    return s, k

def run_speed(a, sp):
    fs = sorted(glob.glob(os.path.join(a.dir, 'v2_parts', 'v2_*.parquet')))
    d = pd.concat((pd.read_parquet(f, columns=COLS, filters=[('speed', '==', sp), ('samp', 'in', [1, 3])]) for f in fs), ignore_index=True)
    log(f'{sp}: {len(d):,} positions loaded')
    if len(d) < 5000 or d.event.sum() < 100: return None
    for nm, col in (('v2_pred', 'V_own'), ('v2_predT', 'logT')):
        p = pd.read_parquet(os.path.join(a.dir, f'{nm}_{sp}.parquet'))
        assert len(p) == len(d) and (p.gid.values == d.gid.values).all() and (p.player.values == d.player.values).all() and (p.ply.values == d.ply.values).all()
        d[col] = p[col].values; del p
    d = d[d.V_own.values <= THR].reset_index(drop=True)
    pdir = prev_month_dir(a.dir); G = game_table([(a.dir, True)] + ([(pdir, False)] if pdir else []), sp); G['S_pre'], G['n_prior_ok'] = prior_stake(G)
    cur = G[G.cur.values]; ngs = cur[cur.gs.values].groupby('pl').size()             # activity: the player's games in the game sample this month
    k1 = pd.MultiIndex.from_arrays([cur.gid.values, cur.pl.values]); sp_s = pd.Series(cur.S_pre.values, index=k1)
    d['S_pre'] = sp_s.reindex(pd.MultiIndex.from_arrays([d.gid.values, d.player.values])).values
    d['So_pre'] = sp_s.reindex(pd.MultiIndex.from_arrays([d.gid.values, d.opp.values])).values
    d['lact'] = np.log1p(ngs.reindex(d.player.values).fillna(0).values)
    O = {'n_positions': int(len(d)), 'previous_month_used': pdir,
         'stake_rows': int(len(G)), 'stake_well_conditioned': int(G.ok.sum())}
    del G, cur, sp_s
    d['band'] = band(d.elo.values).astype('int8'); d['logV'] = np.log(np.maximum(d.V_own.values, 0.005)); d['logV2'] = (d.logV - d.logV.mean()) ** 2
    d['ldur'] = np.log1p(d.dur.values); d['lclk'] = np.log1p(d.clk.values); d['lclko'] = np.log1p(d.clk_opp.values); d['lnom'] = np.log(d.base.values + 40.0 * d.inc.values + 1.0)
    med = np.nanmedian(d.S_pre.values) if np.isfinite(d.S_pre.values).any() else 0.0
    d['S_miss'] = (~np.isfinite(d.S_pre.values)).astype(float); d['S_f'] = np.where(np.isfinite(d.S_pre.values), d.S_pre.values, med)
    d['So_miss'] = (~np.isfinite(d.So_pre.values)).astype(float); d['So_f'] = np.where(np.isfinite(d.So_pre.values), d.So_pre.values, med)
    d['sess'] = (d.prev.values >= 0).astype(float)
    d['l_opp_err'] = np.log1p(d.opp_err.values); d['l_own_err'] = np.log1p(d.own_err.values); d['best_s'] = np.clip(d.best.values, -2000, 2000) / 100.0
    d['ogl_s'] = np.nan_to_num(d.opp_gain_last.values.astype(float)) / 10.0
    d['S_pre_pm'] = d.groupby('player').S_pre.transform('mean'); d['So_pre_pm'] = d.groupby('player').So_pre.transform('mean')
    b = d.band.values; st = np.isfinite(d.S_pre.values); so = np.isfinite(d.So_pre.values)
    O['n_by_band'] = [int((b == k).sum()) for k in range(4)]; O['events_by_band'] = [int(d.event.values[b == k].sum()) for k in range(4)]
    O['coverage_S_pre_by_band'] = [fl(st[b == k].mean()) for k in range(4)]; O['coverage_So_pre_by_band'] = [fl(so[b == k].mean()) for k in range(4)]
    O['median_c_pre_by_band'] = [fl(math.exp(np.median(d.S_pre.values[st & (b == k)]))) if (st & (b == k)).any() else None for k in range(4)]
    O['activity_median_by_band'] = [fl(np.median(np.expm1(d.lact.values[b == k]))) for k in range(4)]
    need = sorted(set(sum(BLOCKS.values(), [])) | set(sum(STAKE_MODELS.values(), [])) | set(BASE) | {'event'})
    A = {c: d[c].values for c in need}; pl = d.player.values; grp = pd.factorize(pl)[0]
    # 1. stake models with the rebuilt measure
    O['stake_models'] = {}
    for mk, terms in STAKE_MODELS.items():
        m = st.copy()
        if 'So_pre' in terms: m &= so
        if m.sum() < 5000: O['stake_models'][mk] = None; continue
        sub = {c: x[m] for c, x in A.items()}; t0 = time.time()
        O['stake_models'][mk] = fit(sub, terms, True, pd.factorize(pl[m])[0]); log(f'{sp} {mk}: n={m.sum():,} ({time.time() - t0:.0f} s)')
    # 2. full-sample models with standard errors: V only, and all blocks
    O['V_only'] = fit(A, BASE, True, grp); O['all_blocks'] = fit(A, BASE + sum(BLOCKS.values(), []), True, grp); log(f'{sp}: full-sample models done')
    # 3. Shapley decomposition of the log OR (top vs bottom) over the five blocks, on half of the games
    half = np.array([zlib.crc32((g + 's').encode()) % 2 == 0 for g in pd.unique(d.gid.values)])
    hg = set(pd.unique(d.gid.values)[half]); mh = d.gid.isin(hg).values; H = {c: x[mh] for c, x in A.items()}
    names = list(BLOCKS); f = {}; t0 = time.time()
    for r in range(len(names) + 1):
        for S in itertools.combinations(names, r):
            terms = BASE + sum((BLOCKS[n] for n in S), []); f[S] = fit(H, terms, False)['log_OR_by_band_vs_bottom']
    nb = len(names); sh = {n: [0.0] * 4 for n in names}
    for n in names:
        rest = [x for x in names if x != n]
        for r in range(nb):
            for S in itertools.combinations(rest, r):
                w = math.factorial(r) * math.factorial(nb - r - 1) / math.factorial(nb); S2 = tuple(x for x in names if x in S or x == n)
                for k in range(4): sh[n][k] += w * (f[S2][k] - f[S][k])
    O['shapley'] = {'n': int(mh.sum()), 'log_OR_V_only': f[()], 'log_OR_all': f[tuple(names)], 'contribution_to_log_OR': sh,
                    'log_OR_single_block_added': {n: f[(n,)] for n in names}, 'log_OR_all_but_one': {n: f[tuple(x for x in names if x != n)] for n in names}}
    log(f'{sp}: Shapley done ({time.time() - t0:.0f} s)')
    # 4. the gap within activity terciles (players' activity in the month)
    q = np.quantile(d.lact.values, [1 / 3, 2 / 3]); tc = np.searchsorted(q, d.lact.values, side='right'); O['activity_terciles'] = {'cuts_games': [fl(math.expm1(x)) for x in q]}
    for t in range(3):
        m = tc == t; sub = {c: x[m] for c, x in A.items()}
        if m.sum() < 5000 or len(set(sub['band'])) < 4: O['activity_terciles'][str(t)] = None; continue
        O['activity_terciles'][str(t)] = {'V_only': fit(sub, BASE, True, pd.factorize(pl[m])[0]),
                                          'all_but_activity': fit(sub, BASE + sum((BLOCKS[n] for n in names if n != 'activity'), []), True, pd.factorize(pl[m])[0])}
    log(f'{sp}: activity terciles done')
    return O

def run(a):
    from threadpoolctl import threadpool_limits
    nthr = int(os.environ.get('V2_THREADS', '1')); threadpool_limits(nthr)
    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    R = {'note': 'v2 pilot, exploratory (D22). Data were analysed under the earlier registration; no confirmatory claim rests on them.', 'dir': a.dir, 'threads': nthr, 'speeds': {}}
    for sp in SPEEDS:
        part = f'{a.out}_{sp}.json'
        if os.path.exists(part): R['speeds'][sp] = json.load(open(part)); log(f'{sp}: results found, skipped'); continue
        O = run_speed(a, sp); R['speeds'][sp] = O; json.dump(O, open(part, 'w'), indent=1)
    json.dump(R, open(a.out + '.json', 'w'), indent=1); open(a.out + '.md', 'w').write(report([R]))

def cf(m, k):
    if not m or 'coef' not in m or k not in m['coef']: return ''
    b, s = m['coef'][k]; return f'{b:+.3f} ({s:.3f})'
def orx(m): return '' if not m else (f'{m["OR_top_bottom"][0]:.2f}' + (f' [{m["OR_top_bottom"][1]:.2f}, {m["OR_top_bottom"][2]:.2f}]' if m['OR_top_bottom'][1] else ''))
def f3(x): return '' if x is None else f'{x:.3f}'
def nn(m): return '' if not m else f'{m["n"]:,}'

def report(Rs):
    L = ['# v2 pilot B5 (exploratory, D22)', '', 'Risk set V_own 0.20 or lower; logistic hazard models with band intercepts; standard errors clustered by player. OR = top band (2000+) over bottom band (<1200).', '']
    for R in Rs:
        L += [f'## {R["dir"]}', '']
        for sp, O in R['speeds'].items():
            if not O: continue
            L += [f'### {sp}', '', f'Positions {O["n_by_band"]}, resignations {O["events_by_band"]}; previous month used: {O["previous_month_used"]}',
                  'Coverage of S_pre by band ' + ', '.join(f3(x) for x in O['coverage_S_pre_by_band']) + '; of the opponent S_pre ' + ', '.join(f3(x) for x in O['coverage_So_pre_by_band'])
                  + '; median c ' + ', '.join(f3(x) for x in O['median_c_pre_by_band']) + '; median activity (games in the game sample) ' + ', '.join(f3(x) for x in O['activity_median_by_band']), '',
                  '| stake model | n | OR | S_pre | S_pre_pm | So_pre | So_pre_pm | sess | lact |', '|' + '---|' * 9]
            for mk, m in O['stake_models'].items():
                L.append(f'| {mk} | {nn(m)} | {orx(m)} | {cf(m, "S_pre")} | {cf(m, "S_pre_pm")} | {cf(m, "So_pre")} | {cf(m, "So_pre_pm")} | {cf(m, "sess")} | {cf(m, "lact")} |')
            S = O['shapley']; base = S['log_OR_V_only'][3]; full = S['log_OR_all'][3]
            L += ['', f'Full sample: OR V only {orx(O["V_only"])}; all blocks {orx(O["all_blocks"])}', '',
                  f'Shapley decomposition on half of the games (n = {S["n"]:,}): log OR top/bottom {base:+.3f} (V only) to {full:+.3f} (all blocks)', '',
                  '| block | contribution to log OR | log OR with this block alone | log OR without this block |', '|---|---|---|---|']
            for n, v in S['contribution_to_log_OR'].items(): L.append(f'| {n} | {v[3]:+.3f} | {S["log_OR_single_block_added"][n][3]:+.3f} | {S["log_OR_all_but_one"][n][3]:+.3f} |')
            T = O['activity_terciles']; L += ['', 'Gap within activity terciles (cuts in games: ' + ', '.join(f3(x) for x in T['cuts_games']) + ')', '', '| tercile | n | OR V only | OR all blocks but activity |', '|---|---|---|---|']
            for t in ('0', '1', '2'):
                m = T.get(t)
                if m: L.append(f'| {int(t) + 1} | {m["V_only"]["n"]:,} | {orx(m["V_only"])} | {orx(m["all_but_activity"])} |')
            L += ['']
    return '\n'.join(L) + '\n'

def summary(a):
    Rs = [json.load(open(p)) for p in a.summary]
    L = ['# v2 pilot B5 across months (exploratory, D22)', '', '| month | speed | K1 S_pre | K2 S_pre (within) | K3 So_pre | K4 So_pre | OR V only | OR all | Shapley dyn | time | stake | cues | activity | OR act T1 | T2 | T3 |', '|' + '---|' * 16]
    for R in Rs:
        for sp, O in R['speeds'].items():
            if not O: continue
            K = O['stake_models']; C = O['shapley']['contribution_to_log_OR']; T = O['activity_terciles']
            L.append(f'| {os.path.basename(R["dir"])} | {sp} | {cf(K.get("K1"), "S_pre")} | {cf(K.get("K2"), "S_pre")} | {cf(K.get("K3"), "So_pre")} | {cf(K.get("K4"), "So_pre")} | {orx(O["V_only"])} | {orx(O["all_blocks"])} | '
                     + ' | '.join(f'{C[n][3]:+.3f}' for n in BLOCKS) + ' | ' + ' | '.join(orx(T[t]['V_only']) if T.get(t) else '' for t in ('0', '1', '2')) + ' |')
    open(a.out + '.md', 'w').write('\n'.join(L) + '\n\n' + report(Rs))

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--dir'); ap.add_argument('--out', required=True); ap.add_argument('--summary', nargs='*')
    a = ap.parse_args()
    summary(a) if a.summary else run(a)
