"""D28 tabulations for the article (post hoc; reads stored C4 outputs only, no model fitting).
Usage: python3 v2_ec_tables.py c4_2026-06.json c4_2026-07.json ... --out ec_tables
Stored arrays: <prefix>_<speed>_mh.npz with keys <variant>_n (at-risk positions) and <variant>_e (resignations),
shape (player groups, rating bands, strata). Ratios are Mantel-Haenszel risk ratios (mh_stat in v2_c4.py);
intervals are percentile intervals over the same player-group bootstrap weights as v2_c4_extra.py."""
import sys, json, os, argparse
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v2_c4 import mh_boot, NG, NREP
BL = ['<1200', '1200-1599', '1600-1999', '2000+']
PAIRS = [(1, 0), (2, 0), (3, 0), (2, 1), (3, 1), (3, 2)]
VAR = {'Vplus_K20': 'V_own+ (20 strata)', 'VUplus_K20_sameRisk': 'V_U+ bound (same risk set)', 'Vown_K10_D24': 'V_own (10 strata)',
       'Vplus_K20_thr10': 'risk set V_own+ <= 0.10', 'Vplus_K20_thr30': 'risk set V_own+ <= 0.30', 'Vplus_K20_bothTurns': 'both turns'}
def cat(Z, months, v, s=None):
    n = np.concatenate([Z[m][v + '_n'] if s is None else Z[m][v + '_n'][:, :, s] for m in months], 2)
    e = np.concatenate([Z[m][v + '_e'] if s is None else Z[m][v + '_e'][:, :, s] for m in months], 2); return n, e
def crude(n, e): return n.sum(2, keepdims=True), e.sum(2, keepdims=True)
def cell(r): return None if r is None else {'est': r['est'], 'ci99': r['ci99'], 'sd_log': r['sd_log']}
def run(paths, W=None):
    names = [os.path.basename(p)[:-5] for p in paths]
    if W is None: W = np.stack([np.bincount(rr, minlength=NG) for rr in np.random.default_rng(2026).integers(0, NG, (NREP, NG))]).astype(float)
    R = {'months': names, 'bands': BL, 'speeds': {}}
    for sp in ('blitz', 'rapid'):
        Z = {n: dict(np.load(p[:-5] + f'_{sp}_mh.npz')) for n, p in zip(names, paths) if os.path.exists(p[:-5] + f'_{sp}_mh.npz')}
        ms = list(Z)
        if not ms: continue
        O = {'months_used': ms}
        O['monthly'] = {v: {m: cell(mh_boot(Z[m][v + '_n'], Z[m][v + '_e'], W)) for m in ms} for v in VAR if all(v + '_n' in Z[m] for m in ms)}
        O['pooled'] = {v: cell(mh_boot(*cat(Z, ms, v), W)) for v in O['monthly']}
        O['crude'] = {'monthly': {m: cell(mh_boot(*crude(Z[m]['Vplus_K20_n'], Z[m]['Vplus_K20_e']), W)) for m in ms},
                      'pooled': cell(mh_boot(*crude(*cat(Z, ms, 'Vplus_K20')), W))}
        O['band_pairs'] = {v: {f'{BL[h]} vs {BL[l]}': {'pooled': cell(mh_boot(*cat(Z, ms, v), W, h, l)),
                                                       'monthly': {m: cell(mh_boot(Z[m][v + '_n'], Z[m][v + '_e'], W, h, l)) for m in ms}} for h, l in PAIRS}
                           for v in ('Vplus_K20', 'VUplus_K20_sameRisk')}
        K = Z[ms[0]]['Vplus_K20_n'].shape[2]; q = K // 4
        O['strata'] = {v: {f'{BL[h]} vs {BL[l]}': {'by_stratum': [cell(mh_boot(*cat(Z, ms, v, slice(k, k + 1)), W, h, l)) for k in range(K)],
                                                   'by_quarter': [cell(mh_boot(*cat(Z, ms, v, slice(i * q, (i + 1) * q)), W, h, l)) for i in range(4)],
                                                   'by_quarter_monthly': {m: [cell(mh_boot(Z[m][v + '_n'][:, :, i * q:(i + 1) * q], Z[m][v + '_e'][:, :, i * q:(i + 1) * q], W, h, l)) for i in range(4)] for m in ms}}
                           for h, l in ((3, 0), (3, 1))} for v in ('Vplus_K20', 'VUplus_K20_sameRisk')}
        n, e = cat(Z, ms, 'Vplus_K20'); nn = n.sum(0).reshape(4, len(ms), K).sum(1); ee = e.sum(0).reshape(4, len(ms), K).sum(1)
        O['risk_by_band_quarter'] = {BL[b]: [float(ee[b, i * q:(i + 1) * q].sum() / max(nn[b, i * q:(i + 1) * q].sum(), 1)) for i in range(4)] for b in range(4)}
        O['counts'] = {'positions': {BL[b]: int(nn[b].sum()) for b in range(4)}, 'resignations': {BL[b]: float(ee[b].sum()) for b in range(4)}}
        R['speeds'][sp] = O
    return R
def f(c): return 'NA' if not c else f"{c['est']:.2f} [{c['ci99'][0]:.2f}, {c['ci99'][1]:.2f}]"
def md(R):
    L = ['# D28 tabulations (post hoc, stored outputs only)', '', 'Entries: Mantel-Haenszel risk ratio [99% player-group bootstrap interval].', '']
    for sp, O in R['speeds'].items():
        ms = O['months_used']; L += [f'## {sp}', '', '### Top (2000+) vs bottom (<1200)', '', '| Variant | ' + ' | '.join(ms) + ' | pooled |', '|---|' + '---|' * (len(ms) + 1)]
        for v in O['monthly']: L.append(f'| {VAR[v]} | ' + ' | '.join(f(O['monthly'][v][m]) for m in ms) + f' | {f(O["pooled"][v])} |')
        L.append('| unstratified | ' + ' | '.join(f(O['crude']['monthly'][m]) for m in ms) + f' | {f(O["crude"]["pooled"])} |')
        for v in O['band_pairs']:
            L += ['', f'### Band pairs, {VAR[v]}', '', '| Pair | ' + ' | '.join(ms) + ' | pooled |', '|---|' + '---|' * (len(ms) + 1)]
            for k, x in O['band_pairs'][v].items(): L.append(f'| {k} | ' + ' | '.join(f(x['monthly'][m]) for m in ms) + f' | {f(x["pooled"])} |')
        for v in O['strata']:
            for k, x in O['strata'][v].items():
                L += ['', f'### By quarter of the risk set (lowest winning chances first), {VAR[v]}, {k}', '', '| Months | Q1 | Q2 | Q3 | Q4 |', '|---|---|---|---|---|',
                      '| pooled | ' + ' | '.join(f(c) for c in x['by_quarter']) + ' |'] + [f'| {m} | ' + ' | '.join(f(c) for c in x['by_quarter_monthly'][m]) + ' |' for m in ms]
                L += ['', 'By stratum (pooled): ' + '; '.join(f'{i + 1}: {f(c)}' for i, c in enumerate(x['by_stratum']))]
        L += ['', '### Resignations per at-risk position by band and quarter (pooled)', '', '| Band | Q1 | Q2 | Q3 | Q4 |', '|---|---|---|---|---|']
        L += [f'| {b} | ' + ' | '.join(f'{x:.4f}' for x in r) + ' |' for b, r in O['risk_by_band_quarter'].items()]
        L += ['', 'Counts (pooled): ' + '; '.join(f'{b} {O["counts"]["positions"][b]:,} positions, {O["counts"]["resignations"][b]:,.0f} resignations' for b in BL), '']
    return '\n'.join(L)
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('json', nargs='+'); ap.add_argument('--out', required=True); a = ap.parse_args()
    R = run(sorted(a.json)); json.dump(R, open(a.out + '.json', 'w'), indent=1); open(a.out + '.md', 'w').write(md(R)); print(md(R))
