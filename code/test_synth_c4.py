#!/usr/bin/env python3
"""Synthetic months for testing v2_c4.py (planted effects). Not part of the analysis.
Planted: top band (2000+) log hazard +0.35 at equal true value; persistent player propensity u (sd 0.6) correlated with
log activity (0.3 per sd); had-been-winning +0.30; previous game lost +0.15; opponent's last move (gain lowers hazard)."""
import os, sys, zlib, gzip
import numpy as np, pandas as pd
out = sys.argv[1]; months = ['2026-07', '2026-08', '2026-09']; rng = np.random.default_rng(7)
P = 4000; NP = 16
pid = (rng.integers(1, 2**62, P, dtype=np.uint64) // np.uint64(40)) * np.uint64(40) + rng.integers(0, 40, P).astype(np.uint64)
elo0 = np.clip(rng.normal(1600, 380, P), 700, 2700); zact = rng.normal(0, 1, P); u = 0.3 * 0.6 * zact + np.sqrt(1 - 0.09) * 0.6 * rng.normal(0, 1, P)
lam = np.exp(2.6 + 0.6 * zact)
psamp = (np.arange(P) % 3 == 0)
def sig(x): return 1 / (1 + np.exp(-x))
for mi, mo in enumerate(months):
    for sp, base in (('blitz', 180), ('rapid', 600)):
        pass
    rows = []; losses = []
    for sp, base, inc in (('blitz', 180, 2), ('rapid', 600, 5)):
        elo = elo0 + rng.normal(0, 30, P) + 20 * mi
        ng = rng.poisson(lam); gi = np.repeat(np.arange(P), ng); G = len(gi)
        opp = rng.integers(0, P, G); ts = np.sort(rng.integers(0, 30 * 86400, G)) + mi * 31 * 86400
        gid = np.array([f'{sp[0]}{mo[-2:]}{k:07d}' for k in range(G)])
        e_me = elo[gi]; e_op = elo[opp] + rng.normal(0, 60, G)
        cp0 = -rng.uniform(100, 600, G); steps = rng.normal(-25, 70, (G, NP)); cp = np.clip(cp0[:, None] + np.cumsum(steps, 1), -2000, -100)
        kel = (0.45 + 0.25 * (e_me - 1600) / 400) if os.environ.get('SYN_KEL', 'a') == 'a' else np.clip(0.6 + 0.15 * (e_me - 1600) / 400, 0.3, None); vt = sig(cp / 100 * kel[:, None] + 0.3)
        stm = np.tile(np.arange(NP) % 2 == 0, (G, 1)).astype(int)
        best = np.where(rng.uniform(size=G) < 0.3, rng.uniform(200, 600, G), rng.uniform(-50, 190, G)).astype(int)
        prev = rng.choice([-1, 0, 1], G, p=[0.5, 0.25, 0.25]); revB = (best >= 200).astype(float); prevL = (prev == 1).astype(float)
        ogl = rng.normal(-1, 3, (G, NP))
        b3 = (e_me >= 2000).astype(float)
        eta = -2.6 + 0.35 * b3[:, None] - 0.8 * (np.log(vt / (1 - vt)) + 2) + u[gi][:, None] + 0.30 * revB[:, None] + 0.15 * prevL[:, None] - 0.05 * ogl
        hz = np.where(stm == 1, sig(eta), 0.0); ev = rng.uniform(size=(G, NP)) < hz
        first = np.where(ev.any(1), ev.argmax(1), NP); resigned = first < NP
        y_end = (rng.uniform(size=G) < vt[np.arange(G), np.minimum(first, NP - 1)]).astype(float)
        y = np.where(resigned, 0.0, y_end); cls = np.where(resigned, 'resign', np.where(y == 1, 'mate', 'mate'))
        clk = np.clip(base * (1 - np.arange(NP)[None] / NP * rng.uniform(0.3, 0.9, (G, 1))), 1, None).astype(int); clko = np.clip(clk + rng.normal(0, 20, (G, NP)), 1, None).astype(int)
        rd = rng.uniform(45, 110, G)
        for k in range(NP):
            keep = k <= first
            n = keep.sum(); idx = np.flatnonzero(keep)
            samp = (np.array([zlib.crc32((g + 'h').encode()) % 2 == 0 for g in gid[idx]]).astype(int) | (psamp[gi[idx]].astype(int) * 2))
            m = samp > 0
            if not m.any(): continue
            idx = idx[m]; samp = samp[m]
            rows.append(pd.DataFrame({'gid': gid[idx], 'player': pid[gi[idx]], 'opp': pid[opp[idx]], 'speed': sp, 'samp': samp.astype('int8'), 'ply': (20 + 2 * k - (1 - stm[idx, k])).astype('int32'),
                                      'cp': cp[idx, k].astype('int32'), 'mate_against': np.zeros(len(idx), 'int8'), 'mate_dist': np.zeros(len(idx), 'int32'),
                                      'elo': e_me[idx].astype('int32'), 'elo_diff': (e_me[idx] - e_op[idx]).astype('int32'), 'clk': clk[idx, k], 'clk_opp': clko[idx, k],
                                      'inc': np.full(len(idx), inc, 'int32'), 'base': np.full(len(idx), base, 'int32'), 'stm': stm[idx, k].astype('int8'),
                                      'mat': rng.integers(20, 39, len(idx)).astype('int32'), 'mat_opp': rng.integers(20, 39, len(idx)).astype('int32'), 'drop2': rng.integers(0, 300, len(idx)).astype('int32'),
                                      'dur': np.full(len(idx), k, 'int32'), 'event': (ev[idx, k] & (first[idx] == k)).astype('int8'), 'cls': cls[idx], 'y': y[idx].astype('float32'),
                                      'rd': rd[idx].astype('float32'), 'rd_opp': rd[opp[idx]].astype('float32') if False else rng.uniform(45, 110, len(idx)).astype('float32'),
                                      'best': best[idx].astype('int32'), 'opp_gain_last': ogl[idx, k].astype('float32'), 'prev': prev[idx].astype('int8'), 'ts': ts[idx], 'vt': vt[idx, k].astype('float32')}))
        lm = psamp[gi] & (y == 0)
        losses.append(pd.DataFrame({'loser': pid[gi[lm]], 'speed': sp, 'cls': cls[lm]}))
    d = pd.concat(rows, ignore_index=True).sort_values(['gid', 'player', 'ply'], kind='stable').reset_index(drop=True)
    dd = os.path.join(out, f'chess_{mo}', 'v2_parts'); os.makedirs(dd, exist_ok=True); d.to_parquet(os.path.join(dd, 'v2_000000.parquet'), index=False)
    pd.concat(losses).to_csv(os.path.join(out, f'chess_{mo}', 'losses_sample.csv.gz'), index=False)
    print(mo, len(d), d.event.sum(), d.samp.value_counts().to_dict())
