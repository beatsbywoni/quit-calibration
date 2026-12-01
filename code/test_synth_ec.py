"""Synthetic check of v2_ec_tables.py: arrays built with known risk ratios by stratum and band must be recovered."""
import sys, os, json, tempfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v2_ec_tables as T
from v2_c4 import NG
rng = np.random.default_rng(7); d = tempfile.mkdtemp(); K = 20
base = np.linspace(0.08, 0.02, K)                       # risk in bottom band falls with winning chances
rr_top = np.r_[np.full(5, 2.4), np.full(5, 1.8), np.full(5, 1.3), np.full(5, 1.0)]  # top vs bottom by quarter
mult = np.stack([np.ones(K), 1 + (rr_top - 1) * 0.6, 1 + (rr_top - 1) * 0.8, rr_top])
paths = []
for m in ('c4_2099-01', 'c4_2099-02'):
    for sp in ('blitz', 'rapid'):
        n = rng.integers(3000, 6000, (NG, 4, K)); n[:, 3] = (n[:, 3] * np.linspace(1.6, 0.5, K)).astype(int)   # top band over-represented at low V
        e = rng.binomial(n, np.clip(base * mult, 0, 1)[None]).astype(float); Z = {}
        for v in T.VAR:
            kk = 10 if 'K10' in v else K; Z[v + '_n'] = n[:, :, :kk]; Z[v + '_e'] = e[:, :, :kk]
        np.savez_compressed(f'{d}/{m}_{sp}_mh.npz', **Z)
    json.dump({}, open(f'{d}/{m}.json', 'w')); paths.append(f'{d}/{m}.json')
R = T.run(paths); O = R['speeds']['blitz']; ok = True
q = [c['est'] for c in O['strata']['Vplus_K20']['2000+ vs <1200']['by_quarter']]
for got, want in zip(q, (2.4, 1.8, 1.3, 1.0)):
    good = abs(got / want - 1) < 0.03; ok &= good; print(f'quarter ratio {got:.3f} target {want} {"ok" if good else "FAIL"}')
true_mh = None
p = O['pooled']['Vplus_K20']; cr = O['crude']['pooled']['est']
print(f"pooled {p['est']:.3f} [{p['ci99'][0]:.3f}, {p['ci99'][1]:.3f}]; unstratified {cr:.3f} (must exceed pooled because the top band sits at low V)"); ok &= cr > p['est']
bp = O['band_pairs']['Vplus_K20']; a = bp['2000+ vs 1200-1599']['pooled']['est']; b = bp['1200-1599 vs <1200']['pooled']['est']
print(f'pairs: 2000+ vs 1200-1599 {a:.3f}; 1200-1599 vs <1200 {b:.3f}; top vs bottom {p["est"]:.3f}'); ok &= 1 < a < p['est'] and 1 < b < p['est']
assert len(T.md(R)) > 500
print('ALL OK' if ok else 'FAILED'); sys.exit(0 if ok else 1)
