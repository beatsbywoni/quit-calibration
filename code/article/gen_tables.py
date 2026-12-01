import json
R = json.load(open('/tmp/w/ec/ec_tables.json'))['speeds']
def f(c): return f"{c['est']:.2f} [{c['ci99'][0]:.2f}, {c['ci99'][1]:.2f}]"
ms = R['blitz']['months_used']; lab = ['June', 'July', 'August', 'September']
rows = [('Strata of $V_{\\mathrm{all}}$', 'monthly', 'Vplus_K20'), ('Strata of $V_{\\mathrm{nr}}$', 'monthly', 'VUplus_K20_sameRisk'), ('Unstratified', 'crude', None),
        ('$V_{\\mathrm{all}}\\leq 0.10$', 'monthly', 'Vplus_K20_thr10'), ('$V_{\\mathrm{all}}\\leq 0.30$', 'monthly', 'Vplus_K20_thr30'), ('Either side to move', 'monthly', 'Vplus_K20_bothTurns')]
L = ['\\begin{table}[t]\\centering\\footnotesize', '\\caption{Risk ratio of resignation per at-risk position, players rated 2000 and above against players rated under 1200, by month of 2026 and pooled. Entries are Mantel-Haenszel risk ratios with 99\\% player-group bootstrap intervals. The first two rows stratify by twenty quantile groups of the expected score estimated by each model; the last three rows are variants of the first row.}\\label{tab:ratio}',
     '\\resizebox{\\linewidth}{!}{\\begin{tabular}{llccccc}', '\\toprule', ' & Stratification & ' + ' & '.join(lab) + ' & Pooled \\\\', '\\midrule']
for sp in ('blitz', 'rapid'):
    O = R[sp]
    for i, (nm, kind, v) in enumerate(rows):
        cells = [f(O['crude']['monthly'][m]) for m in ms] + [f(O['crude']['pooled'])] if kind == 'crude' else [f(O['monthly'][v][m]) for m in ms] + [f(O['pooled'][v])]
        L.append((sp.capitalize() if i == 0 else '') + f' & {nm} & ' + ' & '.join(cells) + ' \\\\')
    if sp == 'blitz': L.append('\\addlinespace')
L += ['\\bottomrule', '\\end{tabular}}', '\\end{table}']; open('tab_ratio.tex', 'w').write('\n'.join(L))
P = ['1200-1599 vs <1200', '1600-1999 vs 1200-1599', '2000+ vs 1600-1999', '2000+ vs 1200-1599']; PN = ['1200--1599 vs.\\ under 1200', '1600--1999 vs.\\ 1200--1599', '2000+ vs.\\ 1600--1999', '2000+ vs.\\ 1200--1599']
L = ['\\begin{table}[t]\\centering\\footnotesize', '\\caption{Risk ratios between rating bands (four months pooled) and risk ratios of the top against the bottom band by quarter of the at-risk positions, ordered from the lowest (Q1) to the highest (Q4) estimated expected score. Entries as in Table~\\ref{tab:ratio}.}\\label{tab:steps}',
     '\\begin{tabular}{lcccc}', '\\toprule', ' & \\multicolumn{2}{c}{Blitz} & \\multicolumn{2}{c}{Rapid} \\\\', '\\cmidrule(lr){2-3}\\cmidrule(lr){4-5}', ' & $V_{\\mathrm{all}}$ strata & $V_{\\mathrm{nr}}$ strata & $V_{\\mathrm{all}}$ strata & $V_{\\mathrm{nr}}$ strata \\\\', '\\midrule', '\\multicolumn{5}{l}{\\emph{Between bands}} \\\\']
for p, pn in zip(P, PN): L.append(pn + ' & ' + ' & '.join(f(R[sp]['band_pairs'][v][p]['pooled']) for sp in ('blitz', 'rapid') for v in ('Vplus_K20', 'VUplus_K20_sameRisk')) + ' \\\\')
L += ['\\addlinespace', '\\multicolumn{5}{l}{\\emph{2000+ vs.\\ under 1200, by quarter of expected score}} \\\\']
for i in range(4): L.append(f'Q{i + 1}' + ' & ' + ' & '.join(f(R[sp]['strata'][v]['2000+ vs <1200']['by_quarter'][i]) for sp in ('blitz', 'rapid') for v in ('Vplus_K20', 'VUplus_K20_sameRisk')) + ' \\\\')
L += ['\\bottomrule', '\\end{tabular}', '\\end{table}']; open('tab_steps.tex', 'w').write('\n'.join(L))
for sp in ('blitz', 'rapid'):
    print(sp, 'positions', sum(R[sp]['counts']['positions'].values()), 'resignations', round(sum(R[sp]['counts']['resignations'].values())), R[sp]['risk_by_band_quarter'])
