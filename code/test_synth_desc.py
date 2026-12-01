"""Synthetic check of v2_icga_desc.py against direct pandas computation."""
import sys, os, glob, json, subprocess, tempfile
import numpy as np, pandas as pd
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here); import v2_icga_desc as D
src = sys.argv[1]; out = tempfile.mkdtemp()
R = D.month(src); T = {sp: D.table(O) for sp, O in R['speeds'].items()}; ok = True
for sp in T:
    d = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob(src + '/v2_parts/v2_*.parquet'))); d = d[(d.speed == sp) & d.samp.isin([1, 3]) & (d.stm == 1)]
    b = D.band(d.elo.values); t = T[sp]
    assert int(np.sum(t['n'])) == len(d) and int(np.sum(t['ev'])) == int(d.event.sum())
    m = (b == 3) & (d.mate_against.values == 0) & (d.cp.values <= -500) & (d.cp.values > -700); want = d.event.values[m].mean(); got = t['rate'][3][5]
    ok &= abs(want - got) < 1e-12; print(sp, 'rate top band, -5 to -7:', round(got, 5), round(want, 5))
    m2 = (b == 0) & (d.mate_against.values == 1); ok &= t['n'][0][8] == int((m2 | ((b == 0) & (d.cp.values <= -1200) & (d.mate_against.values == 0))).sum())
    r = d[(d.event == 1)]; rb = D.band(r.elo.values)
    for i in (0, 3):
        x = r.cp.values[(rb == i) & (r.mate_against.values == 0)] / 100
        if len(x) > 50:
            q = np.quantile(x, 0.5); ok &= abs(q - t['cp_q'][i][1]) < 0.26; print(sp, D.BL[i], 'median cp at resignation', round(t['cp_q'][i][1], 2), round(float(q), 2))
            s = np.median(r.clk.values[rb == i] / np.maximum(r.base.values[rb == i], 1)); ok &= abs(s - t['clock_q'][i][1]) < 0.03
    assert abs(sum(t['res_n']) - len(r)) == 0
json.dump(R, open(out + '/a.json', 'w')); json.dump(R, open(out + '/b.json', 'w'))
P = D.pool([R, R]); ok &= np.array(P['blitz']['n']).sum() == 2 * np.array(R['speeds']['blitz']['n']).sum() and abs(D.table(P['blitz'])['rate'][2][3] - T['blitz']['rate'][2][3]) < 1e-12
import v2_b12 as B
x = np.arange(-3000, -99); assert (D.evbin(x, np.zeros(len(x), int)) == B.ebin(x, np.zeros(len(x), int))).all()
assert D.evbin(np.array([-100, -150, -151, -1200, -1201, -50]), np.array([0, 0, 0, 0, 0, 1])).tolist() == [0, 1, 1, 8, 8, 8]
print('ALL OK' if ok else 'FAILED'); sys.exit(0 if ok else 1)
