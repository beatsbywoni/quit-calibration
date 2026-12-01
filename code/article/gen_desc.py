import json, sys
S = json.load(open(sys.argv[1] if len(sys.argv) > 1 else '/mnt/user-data/uploads/quit-calibration/04_output/v2/desc_summary.json'))
BIN = ['$-1.0$ to $-1.5$', '$-1.5$ to $-2$', '$-2$ to $-3$', '$-3$ to $-4$', '$-4$ to $-5$', '$-5$ to $-7$', '$-7$ to $-9$', '$-9$ to $-12$', 'below $-12$ or mate']
BL = ['under 1200', '1200--1599', '1600--1999', '2000+']
P = S['pooled']
L = ['\\begin{table}[t]\\centering\\footnotesize\\setlength{\\tabcolsep}{3.5pt}',
     '\\caption{Resignations per position by engine evaluation (in pawns, from the point of view of the player to move) and rating band, June to September 2026 pooled. Positions from ply ten with the player to move. The last column is the ratio of the top to the bottom band. Positions at the same evaluation are not positions at the same expected score (Section~\\ref{sec:scale}).}\\label{tab:evrate}',
     '\\begin{tabular}{llrccccc}', '\\toprule', ' & Evaluation & Positions & under 1200 & 1200--1599 & 1600--1999 & 2000+ & Ratio \\\\', '\\midrule']
for sp in ('blitz', 'rapid'):
    d = P[sp]
    for k in range(9):
        n = sum(d['n'][b][k] for b in range(4)); r = [d['ev'][b][k] / d['n'][b][k] for b in range(4)]
        L.append((sp.capitalize() if k == 0 else '') + f' & {BIN[k]} & {n:,} & ' + ' & '.join(f'{x:.4f}' for x in r) + f' & {r[3] / r[0]:.1f} \\\\')
    if sp == 'blitz': L.append('\\addlinespace')
L += ['\\bottomrule', '\\end{tabular}', '\\end{table}']; open('tab_evrate.tex', 'w').write('\n'.join(L))
q = lambda v, f: ' / '.join(f.format(x).replace('-', '$-$') for x in v)
L = ['\\begin{table}[t]\\centering\\footnotesize\\setlength{\\tabcolsep}{3.5pt}',
     '\\caption{The position at the moment of resignation, by rating band (player to move, June to September 2026 pooled). Entries with three numbers are the first quartile, the median and the third quartile. The evaluation is given for resignations without a forced mate against the player; the clock is the share of the starting time left to the player.}\\label{tab:atres}',
     '\\begin{tabular}{llrcccc}', '\\toprule', ' & Rating & Resignations & Mate against & Evaluation & Clock & Ply \\\\', '\\midrule']
for sp in ('blitz', 'rapid'):
    d = P[sp]
    for b in range(4):
        L.append((sp.capitalize() if b == 0 else '') + f" & {BL[b]} & {d['res_n'][b]:,} & {d['mate_share'][b]:.2f} & {q(d['cp_q'][b], '{:.1f}')} & {q(d['clock_q'][b], '{:.2f}')} & {q(d['ply_q'][b], '{:.0f}')} \\\\")
    if sp == 'blitz': L.append('\\addlinespace')
L += ['\\bottomrule', '\\end{tabular}', '\\end{table}']; open('tab_atres.tex', 'w').write('\n'.join(L))
# supplement: monthly
ML = ['June', 'July', 'August', 'September']; M = [S['monthly'][m] for m in S['months']]
L = ['\\begin{table}[H]\\centering\\footnotesize', '\\caption{Resignation by engine evaluation, by month: median evaluation at resignation (resignations without a forced mate), resignations per position at an evaluation of $-5$ to $-7$, resignations per position below $-12$ or with a forced mate against the player, and the share of all resignations made at an evaluation less extreme than $-10$ (resignations with a forced mate counted as beyond).}\\label{tab:S7}',
     '\\begin{tabular}{lllcccc}', '\\toprule', ' & Quantity & Rating & ' + ' & '.join(ML) + ' \\\\', '\\midrule']
import numpy as np, os
CPH = np.arange(-3000, -75, 25); DD = os.path.dirname(sys.argv[1]) if len(sys.argv) > 1 else '/mnt/user-data/uploads/quit-calibration/04_output/v2'
MD = [json.load(open(f'{DD}/desc_{m[-7:]}.json'))['speeds'] for m in S['months']]
def before10(o, b): h = np.array(o['cp_hist'][b], float); return h[np.searchsorted(CPH, -1000):].sum() / o['res_n'][b]
for m, md in zip(M, MD):
    for sp in ('blitz', 'rapid'): m[sp]['b10'] = [before10(md[sp], b) for b in range(4)]
for sp in ('blitz', 'rapid'):
    first = True
    for nm, fn in (('Median evaluation', lambda d, b: f"{d['cp_q'][b][1]:.2f}".replace('-', '$-$')), ('Rate at $-5$ to $-7$', lambda d, b: f"{d['ev'][b][5] / d['n'][b][5]:.4f}"), ('Rate below $-12$ or mate', lambda d, b: f"{d['ev'][b][8] / d['n'][b][8]:.4f}"), ('Share before $-10$', lambda d, b: f"{d['b10'][b]:.2f}")):
        for b in range(4):
            L.append((sp.capitalize() if first else '') + ' & ' + (nm if b == 0 else '') + f' & {BL[b]} & ' + ' & '.join(fn(m[sp], b) for m in M) + ' \\\\'); first = False
    if sp == 'blitz': L.append('\\addlinespace')
L += ['\\bottomrule', '\\end{tabular}', '\\end{table}']; open('tab_S7.tex', 'w').write('\n'.join(L))
for sp in ('blitz', 'rapid'):
    print(sp, 'median diff top-bottom by month', [round(m[sp]['cp_q'][3][1] - m[sp]['cp_q'][0][1], 2) for m in M], 'ratio -5..-7', [round((m[sp]['ev'][3][5] / m[sp]['n'][3][5]) / (m[sp]['ev'][0][5] / m[sp]['n'][0][5]), 2) for m in M],
          'ratio last', [round((m[sp]['ev'][3][8] / m[sp]['n'][3][8]) / (m[sp]['ev'][0][8] / m[sp]['n'][0][8]), 2) for m in M], 'tot pos', sum(map(sum, P[sp]['n'])), 'res', sum(P[sp]['res_n']), sum(map(sum, P[sp]['ev'])))
    print(' share res at eval better than -5 (no mate bins 0-4) of all', [round(sum(P[sp]['ev'][b][:5]) / sum(P[sp]['ev'][b]), 3) for b in range(4)], 'last bin share', [round(P[sp]['ev'][b][8] / sum(P[sp]['ev'][b]), 3) for b in range(4)])
