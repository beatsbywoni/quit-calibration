"""D28b: months as independent pipeline runs. Reads ec_tables.json only."""
import json, sys, numpy as np
T = 5.841  # t(0.995, df=3)
R = json.load(open(sys.argv[1]))['speeds']; O = {}
def iv(cells):
    lg = np.log([c['est'] for c in cells]); sd = lg.std(ddof=1); m = lg.mean(); se = sd / 2
    return {'gm': float(np.exp(m)), 'ci99': [float(np.exp(m - T * se)), float(np.exp(m + T * se))], 'sd_between': float(sd), 'sd_ratio': float(sd / np.mean([c['sd_log'] for c in cells]))}
for sp, S in R.items():
    ms = S['months_used']; o = {}
    for v in ('Vplus_K20', 'VUplus_K20_sameRisk'):
        o[f'top_bottom|{v}'] = iv([S['monthly'][v][m] for m in ms])
        for p, x in S['band_pairs'][v].items(): o[f'{p}|{v}'] = iv([x['monthly'][m] for m in ms])
        for q in range(4): o[f'Q{q + 1} 2000+ vs <1200|{v}'] = iv([S['strata'][v]['2000+ vs <1200']['by_quarter_monthly'][m][q] for m in ms])
        for q in (0, 3): o[f'Q{q + 1} 2000+ vs 1200-1599|{v}'] = iv([S['strata'][v]['2000+ vs 1200-1599']['by_quarter_monthly'][m][q] for m in ms])
    O[sp] = o
json.dump(O, open(sys.argv[2] + '.json', 'w'), indent=1); L = ['# D28b: four months as independent runs of the pipeline', '', 'Geometric mean of monthly ratios [99% t interval, 3 df]; last column: between-month SD of the log ratio over the mean conditional bootstrap SD.', '']
for sp, o in O.items():
    L += [f'## {sp}', '', '| Quantity | Model | Estimate | SD ratio |', '|---|---|---|---|']
    for k, c in o.items(): q, v = k.split('|'); L.append(f"| {q} | {'V_all' if v == 'Vplus_K20' else 'V_nr'} | {c['gm']:.2f} [{c['ci99'][0]:.2f}, {c['ci99'][1]:.2f}] | {c['sd_ratio']:.1f} |")
    L.append('')
open(sys.argv[2] + '.md', 'w').write('\n'.join(L)); print('\n'.join(L))
