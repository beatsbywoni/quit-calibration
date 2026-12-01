"""Figures for the ICGA manuscript. Reads stored outputs only (b12_summary.md, ec_tables.json, c4 player tables)."""
import re, json, sys, numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
B12, EC, C4, OUT = sys.argv[1:5]
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8.5, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.linewidth': 0.6,
                     'xtick.major.width': 0.6, 'ytick.major.width': 0.6, 'legend.frameon': False, 'pdf.fonttype': 42})
BL = ['<1200', '1200-1599', '1600-1999', '2000+']; GREY = ['#111111', '#555555', '#888888', '#b0b0b0']
# ---- Figure 1: realised score by evaluation bin
txt = open(B12).read(); months = re.split(r'\n## 03_work/chess_', txt)[1:]; T = {}
for m in months:
    mo = m[:7]
    for sp in ('blitz', 'rapid'):
        sec = m.split(f'### {sp}\n')[1].split('\n### ')[0]
        for kind in ('all', 'not_resigned'):
            tab = sec.split(f'first position in each evaluation bin ({kind};')[1].split('\n\n')[1]
            rows = [r.split('|')[1:-1] for r in tab.strip().split('\n')[2:]]
            T[mo, sp, kind] = (np.array([[float(x) for x in r[1:5]] for r in rows]), [r[0].strip() for r in rows], np.array([float(r[6]) for r in rows]))
bins = T[months[0][:7], 'blitz', 'all'][1]; S = {}
for sp in ('blitz', 'rapid'):
    for kind in ('all', 'not_resigned'):
        S[sp, kind] = np.mean([T[m[:7], sp, kind][0] for m in months], 0)
lich = T[months[0][:7], 'blitz', 'all'][2]
json.dump({'bins': bins, 'lichess': lich.tolist(), 'months': [m[:7] for m in months], **{f'{sp}_{k}': S[sp, k].tolist() for sp, k in S}}, open(OUT + '/fig1_data.json', 'w'), indent=1)
lab = ['-1 to\n-1.5', '-1.5 to\n-2', '-2 to\n-3', '-3 to\n-4', '-4 to\n-5', '-5 to\n-7', '-7 to\n-9', '-9 to\n-12', '< -12,\nmate']
fig, ax = plt.subplots(1, 2, figsize=(7.0, 3.5), sharey=True)
for a, sp in zip(ax, ('blitz', 'rapid')):
    x = np.arange(9)
    for b in (0, 3):
        a.plot(x, S[sp, 'all'][:, b], '-', marker='o' if b == 0 else 's', ms=3.5, lw=1.2, color=GREY[0 if b == 3 else 2], label=f'{BL[b]}, all games')
        a.plot(x, S[sp, 'not_resigned'][:, b], '--', marker='o' if b == 0 else 's', ms=3.5, lw=1.0, mfc='white', color=GREY[0 if b == 3 else 2], label=f'{BL[b]}, games not resigned')
    a.plot(x, lich, ':', lw=1.0, color='#666666', label='Lichess conversion')
    a.set_xticks(x); a.set_xticklabels(lab, fontsize=6.5); a.set_title(sp.capitalize(), fontsize=9); a.set_xlabel('Engine evaluation (pawns, player\'s view)')
    a.set_ylim(0, 0.7); a.grid(axis='y', lw=0.3, color='#dddddd')
ax[0].set_ylabel('Mean final score'); h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, fontsize=7, loc='lower center', ncol=3)
fig.tight_layout(rect=(0, 0.11, 1, 1)); fig.savefig(OUT + '/fig1.pdf'); fig.savefig(OUT + '/fig1.png', dpi=600); plt.close(fig)
# ---- Figure 2: ratio by stratum under the two bounds
R = json.load(open(EC))['speeds']
fig, ax = plt.subplots(1, 2, figsize=(7.0, 3.0), sharey=True)
for a, sp in zip(ax, ('blitz', 'rapid')):
    for v, mk, col, lb, dx, mfc in (('Vplus_K20', 'o', '#111111', 'strata of $V_{all}$ (all games)', -0.12, '#111111'), ('VUplus_K20_sameRisk', 's', '#777777', 'strata of $V_{nr}$ (games not resigned)', 0.12, 'white')):
        cs = R[sp]['strata'][v]['2000+ vs <1200']['by_stratum']; k = np.array([i + 1 for i, c in enumerate(cs) if c]); e = np.array([c['est'] for c in cs if c])
        lo = np.array([c['ci99'][0] for c in cs if c]); hi = np.array([c['ci99'][1] for c in cs if c])
        a.errorbar(k + dx, e, yerr=[e - lo, hi - e], fmt=mk, ms=3.2, lw=0.7, color=col, mfc=mfc, capsize=0, label=lb)
    a.axhline(1, lw=0.6, color='#444444'); a.set_yscale('log'); a.set_yticks([1, 1.5, 2, 3, 4]); a.set_yticklabels(['1', '1.5', '2', '3', '4']); a.minorticks_off()
    a.set_xticks([1, 5, 10, 15, 20]); a.set_xlabel('Stratum of estimated expected score (1 = lowest)'); a.set_title(sp.capitalize(), fontsize=9); a.set_ylim(0.85, 4.3)
ax[0].set_ylabel('Risk ratio, 2000+ vs. under 1200'); ax[0].legend(fontsize=7, loc='upper right')
fig.tight_layout(); fig.savefig(OUT + '/fig2.pdf'); fig.savefig(OUT + '/fig2.png', dpi=600); plt.close(fig)
# ---- Figure 3: month-to-month consistency of the resignation tendency
fig, ax = plt.subplots(1, 2, figsize=(7.0, 3.2), sharey=True, sharex=True); info = {}
for a, sp in zip(ax, ('blitz', 'rapid')):
    p1 = pd.read_parquet(f'{C4}/c4_2026-07_players_{sp}.parquet'); p2 = pd.read_parquet(f'{C4}/c4_2026-08_players_{sp}.parquet')
    j = p1.join(p2, lsuffix='_1', rsuffix='_2', how='inner'); j = j[(j.E_1 >= 2) & (j.E_2 >= 2)]
    x = np.log((j.O_1 + 0.5) / (j.E_1 + 0.5)); y = np.log((j.O_2 + 0.5) / (j.E_2 + 0.5)); r = float(np.corrcoef(x, y)[0, 1]); info[sp] = {'n': int(len(j)), 'r': r}
    a.hexbin(x, y, gridsize=38, cmap='Greys', mincnt=1, bins='log', linewidths=0); a.plot([-3.2, 2.2], [-3.2, 2.2], lw=0.6, color='#444444')
    a.set_xlim(-3.2, 2.2); a.set_ylim(-3.2, 2.2); a.set_title(f'{sp.capitalize()} (n = {len(j):,}, r = {r:.2f})', fontsize=9); a.set_xlabel('Resignation tendency, July 2026')
ax[0].set_ylabel('Resignation tendency, August 2026'); json.dump(info, open(OUT + '/fig3_data.json', 'w'))
fig.tight_layout(); fig.savefig(OUT + '/fig3.pdf'); fig.savefig(OUT + '/fig3.png', dpi=600); plt.close(fig); print(info)
print({k: np.round(v, 3).tolist() for k, v in S.items()})
