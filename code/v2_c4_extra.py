"""Readings of D26 (b) and (c) from saved C4 outputs (no new model): pooled two-month ratios with 10, 20, 50 strata;
max |mean residual| over band x decile; top minus bottom residual by decile; H5 outcome 99% intervals."""
import sys, json, math, os
import numpy as np
sys.path.insert(0, 'code')
from v2_c4 import mh_boot, NG, NREP, Z99
paths = sorted(sys.argv[1:]); names = [os.path.basename(p)[:-5] for p in paths]
W = np.stack([np.bincount(rr, minlength=NG) for rr in np.random.default_rng(2026).integers(0, NG, (NREP, NG))]).astype(float)
for sp in ('blitz', 'rapid'):
    Z = {n: dict(np.load(p[:-5] + f'_{sp}_mh.npz')) for n, p in zip(names, paths) if os.path.exists(p[:-5] + f'_{sp}_mh.npz')}
    ks = list(Z); print(f'== {sp}: pooled pairs, strata 10/20/50')
    for m1, m2 in zip(ks[:-1], ks[1:]):
        vals = []
        for K in (10, 20, 50):
            v = f'Vplus_K{K}'; n = np.concatenate([Z[m1][v + '_n'], Z[m2][v + '_n']], 2); e = np.concatenate([Z[m1][v + '_e'], Z[m2][v + '_e']], 2)
            vals.append(mh_boot(n, e, W)['est'])
        print(f'  {m1}+{m2}: ' + ', '.join(f'{x:.4f}' for x in vals) + f'; max rel diff {(max(vals) / min(vals) - 1) * 100:.2f}%')
    for n, p in zip(names, paths):
        O = json.load(open(p))['speeds'].get(sp)
        if not O: continue
        c = O['ON3_risk_set']; mx = max(abs(x[1]) for b in c for x in c[b]['deciles'] if x[1] is not None)
        diff = [c['2000+']['deciles'][q][1] - c['<1200']['deciles'][q][1] for q in range(10)]
        print(f'  {n}: max |resid| {mx:.4f}; top minus bottom by decile ' + ' '.join(f'{d:+.4f}' for d in diff))
        H = O['H5']['pooled']['outcome']
        print('    H5 outcome 99%: ' + '; '.join(f'{k} [{v[0] - Z99 * v[1]:+.4f}, {v[0] + Z99 * v[1]:+.4f}]' for k, v in H.items()))
