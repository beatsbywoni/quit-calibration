"""D28c descriptive tables for the ICGA manuscript (no model fitting).
Per month:  python3 v2_icga_desc.py --dir 03_work/chess_2026-08 --out 04_output/v2/desc_2026-08
Pooled:     python3 v2_icga_desc.py --summary 04_output/v2/desc_2026-0[6-9].json --out 04_output/v2/desc_summary
Game sample (samp 1 or 3), blitz and rapid, positions with the player to move (stm == 1) among the extracted positions
(ply >= 10, evaluation -1.00 or worse or mate against). Tables:
 A  resignations per position by evaluation bin and rating band
 B  among resignations: quantiles of the evaluation (positions without a forced mate), share with a forced mate against the player,
    quantiles of the share of the starting time left on the player's clock, quantiles of the ply
Counts and histograms are stored so that months can be pooled exactly."""
import sys, os, glob, json, argparse
import numpy as np, pandas as pd
BL = ['<1200', '1200-1599', '1600-1999', '2000+']
EDGES = [-150, -200, -300, -400, -500, -700, -900, -1200]          # bin k: EDGES[k] < cp <= EDGES[k-1]; last bin: -12.00 or worse, or mate
BIN = ['-1.0 to -1.5', '-1.5 to -2', '-2 to -3', '-3 to -4', '-4 to -5', '-5 to -7', '-7 to -9', '-9 to -12', 'below -12 or mate']
CPH = np.arange(-3000, -75, 25)                                     # histogram edges for cp at resignation (values below -3000 go to the first bin)
SHH = np.linspace(0, 1.5, 61); PLH = np.arange(10, 311, 2)
def band(e): return np.select([e < 1200, e < 1600, e < 2000], [0, 1, 2], 3)
def evbin(cp, mate): return np.where(mate == 1, 8, np.searchsorted(-np.array(EDGES), -cp, side='right'))   # same bins as v2_b12.ebin: cp <= -150 -> bin 1, cp <= -1200 -> bin 8
def qhist(h, edges, qs=(0.25, 0.5, 0.75)):
    h = np.asarray(h, float); c = np.cumsum(h); n = c[-1]
    if n == 0: return [None] * len(qs)
    out = []
    for q in qs:
        i = int(np.searchsorted(c, q * n)); lo = c[i - 1] if i else 0.0; out.append(float(edges[i] + (edges[i + 1] - edges[i]) * (q * n - lo) / max(h[i], 1e-9)))
    return out
def month(dirp):
    fs = sorted(glob.glob(os.path.join(dirp, 'v2_parts', 'v2_*.parquet'))); R = {'dir': dirp, 'speeds': {}}
    for sp in ('blitz', 'rapid'):
        d = pd.concat((pd.read_parquet(f, columns=['speed', 'samp', 'cp', 'mate_against', 'elo', 'clk', 'base', 'stm', 'event', 'ply'],
                                       filters=[('speed', '==', sp), ('samp', 'in', [1, 3]), ('stm', '==', 1)]) for f in fs), ignore_index=True)
        if len(d) == 0: continue
        b = band(d.elo.values); k = evbin(d.cp.values, d.mate_against.values); e = d.event.values.astype(int)
        n = np.zeros((4, 9), int); ev = np.zeros((4, 9), int); np.add.at(n, (b, k), 1); np.add.at(ev, (b, k), e)
        r = d[e == 1]; rb = b[e == 1]; nm = r.mate_against.values == 0; sh = r.clk.values / np.maximum(r.base.values, 1)
        O = {'n': n.tolist(), 'ev': ev.tolist(), 'res_n': [int((rb == i).sum()) for i in range(4)], 'res_mate': [int(((rb == i) & ~nm).sum()) for i in range(4)],
             'cp_hist': [np.histogram(np.clip(r.cp.values[(rb == i) & nm], CPH[0], CPH[-1] - 1), CPH)[0].tolist() for i in range(4)],
             'sh_hist': [np.histogram(np.clip(sh[rb == i], 0, SHH[-1] - 1e-9), SHH)[0].tolist() for i in range(4)],
             'ply_hist': [np.histogram(np.clip(r.ply.values[rb == i], PLH[0], PLH[-1] - 1), PLH)[0].tolist() for i in range(4)]}
        R['speeds'][sp] = O
    return R
def table(O):
    n = np.array(O['n'], float); ev = np.array(O['ev'], float)
    return {'rate': (ev / np.maximum(n, 1)).tolist(), 'n': n.astype(int).tolist(), 'ev': ev.astype(int).tolist(),
            'cp_q': [[None if x is None else x / 100 for x in qhist(h, CPH)] for h in O['cp_hist']], 'mate_share': [m / max(t, 1) for m, t in zip(O['res_mate'], O['res_n'])],
            'clock_q': [qhist(h, SHH) for h in O['sh_hist']], 'ply_q': [qhist(h, PLH) for h in O['ply_hist']], 'res_n': O['res_n']}
def pool(Rs):
    P = {}
    for sp in ('blitz', 'rapid'):
        Os = [R['speeds'][sp] for R in Rs if sp in R['speeds']]
        if Os: P[sp] = {k: np.sum([np.array(o[k]) for o in Os], 0).tolist() for k in Os[0]}
    return P
def md(T, title):
    L = [f'# {title}', '', 'Game sample, player to move, extracted positions (ply 10 or later, evaluation -1.00 or worse or mate against).', '']
    for sp, t in T.items():
        L += [f'## {sp}', '', 'A. Resignations per position (number of positions in parentheses)', '', '| Evaluation | ' + ' | '.join(BL) + ' |', '|---|---|---|---|---|']
        for k in range(9): L.append(f'| {BIN[k]} | ' + ' | '.join(f"{t['rate'][b][k]:.4f} ({t['n'][b][k]:,})" for b in range(4)) + ' |')
        L += ['', 'B. At the moment of resignation', '', '| Band | Resignations | Mate against | Evaluation Q1 / median / Q3 (no mate) | Clock share Q1 / median / Q3 | Ply Q1 / median / Q3 |', '|---|---|---|---|---|---|']
        f3 = lambda q, p: ' / '.join('NA' if x is None else f'{x:.{p}f}' for x in q)
        for b in range(4): L.append(f"| {BL[b]} | {t['res_n'][b]:,} | {t['mate_share'][b]:.3f} | {f3(t['cp_q'][b], 2)} | {f3(t['clock_q'][b], 2)} | {f3(t['ply_q'][b], 0)} |")
        L.append('')
    return '\n'.join(L)
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--dir'); ap.add_argument('--summary', nargs='+'); ap.add_argument('--out', required=True); a = ap.parse_args()
    if a.dir:
        R = month(a.dir); json.dump(R, open(a.out + '.json', 'w')); T = {sp: table(O) for sp, O in R['speeds'].items()}; open(a.out + '.md', 'w').write(md(T, 'D28c ' + a.dir)); print(md(T, 'D28c ' + a.dir))
    else:
        Rs = [json.load(open(p)) for p in sorted(a.summary)]; T = {sp: table(O) for sp, O in pool(Rs).items()}
        S = {'months': [R['dir'] for R in Rs], 'pooled': T, 'monthly': {R['dir']: {sp: table(O) for sp, O in R['speeds'].items()} for R in Rs}}
        json.dump(S, open(a.out + '.json', 'w')); open(a.out + '.md', 'w').write(md(T, 'D28c pooled, ' + ', '.join(S['months']))); print(md(T, 'D28c pooled'))
