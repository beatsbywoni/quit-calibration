#!/usr/bin/env python3
"""Compare the local Stockfish evaluation with the Lichess server evaluation on the same final positions
(bridge sample of evaluated resignations). Exploratory diagnostic. Standard library only.
  python3 02_code/chess_engine_bridge_report.py 03_work/chess_2026-09 04_output/engine_bridge_2026-09.md"""
import sys, os, csv, glob, statistics as st
d, outp = sys.argv[1], sys.argv[2]; rows = []
for fn in glob.glob(os.path.join(d, 'engine_bridge_blocks', 'block_*.csv')):
    for r in csv.DictReader(open(fn)):
        if not r['fen'].startswith('ERROR'): rows.append(r)
L = ['# Local engine vs Lichess server evaluation on the same positions (bridge sample)\n', f'positions: {len(rows):,}\n',
     '| speed | n | both centipawn | median local | median server | slope server~local (through origin) | local mate / server mate | mate in both |', '|---|---|---|---|---|---|---|---|']
for sp in ['bullet', 'blitz', 'rapid', 'classical', 'all']:
    rs = [r for r in rows if sp == 'all' or r['speed'] == sp]
    if not rs: continue
    cc = [(int(r['cp_resigner']), int(r['server_cp_resigner'])) for r in rs if r['cp_resigner'] != '' and r['server_cp_resigner'] != '']
    lm = sum(1 for r in rs if r['mate_resigner'] != ''); sm = sum(1 for r in rs if r['server_mate_resigner'] != ''); bm = sum(1 for r in rs if r['mate_resigner'] != '' and r['server_mate_resigner'] != '')
    if cc:
        cl = [(max(-2000, min(2000, a)), max(-2000, min(2000, b))) for a, b in cc]
        slope = sum(a * b for a, b in cl) / max(sum(a * a for a, b in cl), 1)
        L.append(f"| {sp} | {len(rs):,} | {len(cc):,} | {st.median(a for a, b in cc):.0f} | {st.median(b for a, b in cc):.0f} | {slope:.3f} | {lm / len(rs):.3f} / {sm / len(rs):.3f} | {bm / len(rs):.3f} |")
open(outp, 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
