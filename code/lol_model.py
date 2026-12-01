#!/usr/bin/env python3
"""Study 2 analysis (preregistration v1.0, section 4): state model, P_surr, H6, H7. Needs numpy, pandas, pyarrow, scikit-learn.

  python3 02_code/lol_model.py --dir 03_work/lol_main --out 04_output/lol_main [--boot 2000]

Model L: gradient-boosted trees on all usable matches (surrendered matches are losses).
Model U: the same model on matches played to the end. Both are cross-fitted in 5 folds by match.
P_surr = model win probability of the surrendering team at the last timeline frame."""
import os, sys, json, argparse, zlib
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
STRATA = ['IRON', 'BRONZE', 'SILVER', 'GOLD', 'PLATINUM', 'EMERALD', 'DIAMOND', 'MASTER', 'GRANDMASTER', 'CHALLENGER']
FEATS = ['minute', 'gold', 'xp', 'kills', 'towers', 'inhibs', 'dragons', 'soul', 'baron', 'elder', 'alive100', 'alive200', 'resp100', 'resp200', 'patchnum']
ap = argparse.ArgumentParser(); ap.add_argument('--dir', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--boot', type=int, default=2000); ap.add_argument('--folds', type=int, default=5); ap.add_argument('--leaver', choices=['strict', 'loose'], default='strict')
a = ap.parse_args(); os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
m = pd.read_parquet(os.path.join(a.dir, 'matches.parquet')); f = pd.read_parquet(os.path.join(a.dir, 'frames.parquet'))
ex = ['excl_queue', 'excl_remake', 'excl_early_surrender', 'excl_no_timeline', 'excl_leaver']
if a.leaver == 'loose': m['excl_leaver'] = m['leaver_loose']
flow = {'matches_read': len(m), **{c: int(m[c].sum()) for c in ex}}
m = m[m[ex].sum(axis=1) == 0].copy(); flow['usable'] = len(m); flow['surrendered'] = int(m.surrender.sum())
m['patchnum'] = m.patch.map(lambda p: float(p.split('.')[0]) * 100 + float(p.split('.')[1]) if p.count('.') == 1 and p.replace('.', '').isdigit() else np.nan)
m['fold'] = m.match.map(lambda s: zlib.crc32(s.encode()) % a.folds)
f = f.merge(m[['match', 'win100', 'surrender', 'fold', 'patchnum']], on='match', how='inner')
train = f[f.is_last == 0]; last = f[f.is_last == 1].copy()
def gbm(): return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=50, l2_regularization=1.0, early_stopping=False, random_state=29)
last['pL'] = np.nan; last['pU'] = np.nan; cal = []
for k in range(a.folds):
    trL = train[train.fold != k]; trU = trL[trL.surrender == 0]
    mL = gbm().fit(trL[FEATS], trL.win100); mU = gbm().fit(trU[FEATS], trU.win100)
    idx = last.fold == k
    last.loc[idx, 'pL'] = mL.predict_proba(last.loc[idx, FEATS])[:, 1]; last.loc[idx, 'pU'] = mU.predict_proba(last.loc[idx, FEATS])[:, 1]
    ho = train[(train.fold == k)]
    cal.append(pd.DataFrame({'y': ho.win100.values, 'surrender': ho.surrender.values, 'pL': mL.predict_proba(ho[FEATS])[:, 1], 'pU': mU.predict_proba(ho[FEATS])[:, 1]}))
    print('fold', k, 'done', file=sys.stderr)
cal = pd.concat(cal)
s = last[last.surrender == 1].merge(m[['match', 'platform', 'stratum', 'seed', 'duration']], on='match')
for c in ('pL', 'pU'): s[c.replace('p', 'P')] = np.where(s.win100 == 0, s[c], 1 - s[c])      # surrendering side = losing side
s['sidx'] = s.stratum.map({t: i for i, t in enumerate(STRATA)})
rng = np.random.default_rng(29)
def cboot(df, stat, B):
    groups = [g for _, g in df.groupby('seed')]; out = []
    for _ in range(B):
        pick = rng.integers(0, len(groups), len(groups)); out.append(stat(pd.concat([groups[i] for i in pick])))
    return np.nanpercentile(out, [0.5, 99.5])
def slope(df, col='PL'):
    d = df.dropna(subset=['sidx'])
    if d.sidx.nunique() < 2: return np.nan
    X = np.column_stack([np.ones(len(d)), d.sidx.values] + [(d.platform == p).values.astype(float) for p in sorted(d.platform.unique())[1:]])
    return np.linalg.lstsq(X, d[col].values, rcond=None)[0][1]
R = {'flow': flow, 'leaver_rule': a.leaver}
for name, df in [('all', s)] + [(p, s[s.platform == p]) for p in sorted(s.platform.unique())]:
    if len(df) < 30: continue
    r = {'n_surrenders': len(df), 'n_seed_accounts': int(df.seed.nunique())}
    for c in ('PL', 'PU'):
        r[c] = {'mean': float(df[c].mean()), 'median': float(df[c].median()), **{f'share>={t}': float((df[c] >= t).mean()) for t in (0.05, 0.10, 0.20, 0.30)}}
    r['H6_share_PL>=0.10_ci99'] = [float(v) for v in cboot(df, lambda d: (d.PL >= 0.10).mean(), a.boot)]
    r['H6_supported'] = bool(r['H6_share_PL>=0.10_ci99'][0] > 0.05)
    r['H7_slope_per_stratum'] = float(slope(df)); r['H7_slope_ci99'] = [float(v) for v in cboot(df, slope, a.boot)]
    r['H7_equivalent_within_0.005'] = bool(r['H7_slope_ci99'][0] > -0.005 and r['H7_slope_ci99'][1] < 0.005)
    r['by_stratum_mean_PL'] = {t: [int((df.stratum == t).sum()), float(df.PL[df.stratum == t].mean())] for t in STRATA if (df.stratum == t).any()}
    R[name] = r
def reli(p, y):
    b = np.minimum((p * 10).astype(int), 9); return [[int(k), int((b == k).sum()), float(p[b == k].mean()), float(y[b == k].mean())] for k in range(10) if (b == k).any()]
po = cal[cal.surrender == 0]
R['calibration_held_out_played_out'] = {'model_U': reli(po.pU.values, po.y.values), 'model_L': reli(po.pL.values, po.y.values)}
R['exploratory_timing_mean_PL'] = {k: [int(len(g)), float(g.PL.mean())] for k, g in s.groupby(pd.cut(s.duration / 60, [15, 20, 25, 30, 200], right=False).astype(str))}
json.dump(R, open(a.out + '.json', 'w'), indent=1)
s[['match', 'platform', 'stratum', 'seed', 'duration', 'PL', 'PU']].to_csv(a.out + '_psurr.csv', index=False)
L = [f'# Study 2 (LoL) results\n\nleaver rule: {a.leaver}\n\n```\n{json.dumps(flow, indent=1)}\n```\n']
for name in [k for k in R if k in ('all',) or k in set(s.platform)]:
    r = R[name]; L += [f'## {name}: {r["n_surrenders"]} surrenders, {r["n_seed_accounts"]} seed accounts\n', '| | mean | median | >=0.05 | >=0.10 | >=0.20 | >=0.30 |', '|---|---|---|---|---|---|---|']
    for c in ('PL', 'PU'): L.append(f'| {c} | ' + ' | '.join(f'{v:.4f}' for v in r[c].values()) + ' |')
    L += [f'\nH6: share(PL>=0.10) 99% CI [{r["H6_share_PL>=0.10_ci99"][0]:.4f}, {r["H6_share_PL>=0.10_ci99"][1]:.4f}] -> supported: {r["H6_supported"]}',
          f'\nH7: slope per stratum {r["H7_slope_per_stratum"]:.5f}, 99% CI [{r["H7_slope_ci99"][0]:.5f}, {r["H7_slope_ci99"][1]:.5f}] -> within +/-0.005: {r["H7_equivalent_within_0.005"]}\n',
          '| stratum | n | mean PL |', '|---|---|---|'] + [f'| {t} | {v[0]} | {v[1]:.4f} |' for t, v in r['by_stratum_mean_PL'].items()] + ['']
L += ['## Held-out calibration, played-out matches (bin, n, mean predicted, observed)\n', '```', 'model U: ' + json.dumps(R['calibration_held_out_played_out']['model_U']), 'model L: ' + json.dumps(R['calibration_held_out_played_out']['model_L']), '```',
      '\n## Exploratory: surrender timing (minutes: n, mean PL)\n', '```', json.dumps(R['exploratory_timing_mean_PL'], indent=1), '```']
open(a.out + '.md', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
