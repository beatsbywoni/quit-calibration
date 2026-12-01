#!/usr/bin/env python3
"""Stage B of the confirmatory chess pipeline: position features (preregistration v1.0, section 3.3).
Needs python-chess, numpy, pandas, pyarrow.

  python3 02_code/chess_stage_b.py --dir 03_work/chess_2026-09 [--workers 8]

Reads eval_games.jsonl.gz from stage A and writes parquet parts under <dir>/parts/:
  train_*.parquet   one random position per game at ply 10 or later (all ending classes), from a random side's view
  resign_*.parquet  the final position of every resignation, from the resigner's view
  trail_*.parquet   trailing positions of losses that ended by checkmate or time forfeit (for hopeless persistence):
                    walking back from the end while the loser's evaluation is -3.00 or worse (at most 80 plies)
Extra columns: rdiff = the player's recorded rating change in that game; rem_s = clock time both players still
used after the position (seconds).
Resumable: finished chunks are skipped.

After the local-engine run (chess_engine_validation.py), build the validation rows with
  python3 02_code/chess_stage_b.py --dir 03_work/chess_2026-09 --engine-sample
which writes parts/engresign_000000.parquet: final positions of resignations without server evaluation,
with the local Stockfish evaluation in place of the server evaluation."""
import os, sys, re, gzip, json, zlib, random, argparse, math, glob, csv
from multiprocessing import Pool
import numpy as np, pandas as pd, chess
PAIR = re.compile(r'([^\s{}]+)\s*\{([^}]*)\}'); EVAL = re.compile(r'%eval (#?-?\d+(?:\.\d+)?)'); CLK = re.compile(r'%clk (\d+):(\d+):(\d+)')
VAL = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9}
COLS = ['gid', 'fold', 'speed', 'cls', 'ts', 'player', 'prev', 'ply', 'last_ply', 'y', 'cp', 'mate_for', 'mate_against', 'mate_dist',
        'elo', 'elo_diff', 'clk', 'clk_opp', 'clk_share', 'clk_opp_share', 'inc', 'base', 'stm', 'mat', 'mat_opp', 'lichess_win', 'rdiff', 'rem_s']
def material(b, color): return sum(v * chess.popcount(b.pieces_mask(pt, color)) for pt, v in VAL.items())
def lichess_win(cp, mf, ma): return 1.0 if mf else 0.0 if ma else 0.5 + 0.5 * (2 / (1 + math.exp(-0.00368208 * cp)) - 1)
def do_chunk(args):
    k, lines, outdir = args[:3]; eng = args[3] if len(args) > 3 else None; engname = args[4] if len(args) > 4 else 'engresign'
    done = os.path.join(outdir, f'done_{k:06d}')
    if eng is None and os.path.exists(done):
        try: n_prev, bad_prev = map(int, open(done).read().split())
        except Exception: n_prev, bad_prev = 1, 0
        if bad_prev < n_prev: return k, 0, 0          # finished earlier; a chunk in which every game failed is redone
    T = []; R = []; H = []; bad = 0
    for line in lines:
        try:
            rec = json.loads(line)
            gid, wh, bh, we, be, res, cls, sp, base, inc, ts, pw, pb, mt = rec[:14]
            rdw, rdb = (rec[14], rec[15]) if len(rec) >= 16 else (None, None)
            pairs = PAIR.findall(mt); n = len(pairs)
            ev = []; md = []; ck = []
            for _, c in pairs:
                m = EVAL.search(c)
                if not m: ev.append(None); md.append(0)
                elif m.group(1)[0] == '#':
                    d = int(m.group(1)[1:]); ev.append(100000 if d > 0 else -100000); md.append(abs(d))
                else: ev.append(int(round(float(m.group(1)) * 100))); md.append(0)
                m = CLK.search(c); ck.append(int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) if m else None)
            if eng is not None:                 # local-engine evaluation of the final position (resigner's view)
                e = eng.get(gid)
                if e is None: continue
                sgn = 1 if res == '0-1' else -1
                ev = [None] * n; md = [0] * n
                if e[1] is not None: ev[-1] = sgn * (100000 if e[1] > 0 else -100000); md[-1] = abs(e[1])
                else: ev[-1] = sgn * e[0]
            b = chess.Board(); mw = []; mb = []
            for san, _ in pairs:
                b.push_san(san.rstrip('?!')); mw.append(material(b, chess.WHITE)); mb.append(material(b, chess.BLACK))
            wscore = 1.0 if res == '1-0' else 0.0 if res == '0-1' else 0.5
            cw_end = next((ck[j] for j in range(n - 1, -1, -1) if j % 2 == 0 and ck[j] is not None), None)
            cb_end = next((ck[j] for j in range(n - 1, -1, -1) if j % 2 == 1 and ck[j] is not None), None)
            fold = zlib.crc32(gid.encode()) % 5
            def row(i, white_view):
                e = ev[i]
                if e is None: return None
                s = 1 if white_view else -1; x = s * e
                cw = ck[i] if i % 2 == 0 else (ck[i - 1] if i > 0 else None); cb = ck[i] if i % 2 == 1 else (ck[i - 1] if i > 0 else None)
                c_own, c_opp = (cw, cb) if white_view else (cb, cw)
                if c_own is None or c_opp is None: return None
                mf = int(x >= 100000); ma = int(x <= -100000); bb = max(base, 1)
                rd = rdw if white_view else rdb; rd = float('nan') if rd is None else float(rd)
                rem = float('nan')
                if cw_end is not None and cb_end is not None: rem = float(max((cw - cw_end) + (cb - cb_end) + inc * (n - 1 - i), 0))
                cp = max(-2000, min(2000, x)) if not (mf or ma) else (2000 if mf else -2000)
                return [gid, fold, sp, cls, ts, wh if white_view else bh, pw if white_view else pb, i + 1, n, wscore if white_view else 1 - wscore,
                        cp, mf, ma, md[i] if (mf or ma) else 0, we if white_view else be, (we - be) if white_view else (be - we),
                        c_own, c_opp, c_own / bb, c_opp / bb, inc, base, int((i % 2 == 1) == white_view), mw[i] if white_view else mb[i], mb[i] if white_view else mw[i],
                        lichess_win(cp if not (mf or ma) else 0, mf, ma), rd, rem]
            rng = random.Random(zlib.crc32(gid.encode()))
            cand = [i for i in range(9, n) if ev[i] is not None]
            if eng is not None:
                r = row(n - 1, res == '0-1')
                if r: R.append(r)
                continue
            if cand:
                r = row(rng.choice(cand), rng.random() < 0.5)
                if r: T.append(r)
            if cls in ('resign', 'mate', 'time'):
                loser_white = res == '0-1'
                if cls == 'resign':
                    i = next((j for j in range(n - 1, -1, -1) if ev[j] is not None), None)
                    if i is not None:
                        r = row(i, loser_white)
                        if r: R.append(r)
                else:
                    s = 1 if loser_white else -1; cnt = 0
                    for i in range(n - 1, 8, -1):
                        if ev[i] is None: continue
                        if s * ev[i] > -300 or cnt >= 80: break
                        r = row(i, loser_white)
                        if r: H.append(r); cnt += 1
        except Exception:
            bad += 1
            if bad == 1 and k % 50 == 0:
                import traceback; print(f'[stage B] first failure in chunk {k}:', traceback.format_exc(limit=2), file=sys.stderr, flush=True)
    for name, rows in (((engname, R),) if eng is not None else (('train', T), ('resign', R), ('trail', H))):
        df = pd.DataFrame(rows, columns=COLS)
        for c in ('cp', 'mate_dist', 'elo', 'elo_diff', 'clk', 'clk_opp', 'inc', 'base', 'mat', 'mat_opp', 'ply', 'last_ply'): df[c] = df[c].astype('int32')
        for c in ('fold', 'mate_for', 'mate_against', 'stm'): df[c] = df[c].astype('int8')
        for c in ('y', 'clk_share', 'clk_opp_share', 'lichess_win', 'rdiff', 'rem_s'): df[c] = df[c].astype('float32')
        df['player'] = df['player'].astype('uint64')
        df.to_parquet(os.path.join(outdir, f'{name}_{k:06d}.parquet'), index=False)
    if eng is None: open(done, 'w').write(f'{len(lines)} {bad}\n')
    return k, len(lines), bad
def chunks(path, size, outdir):
    buf = []; k = 0
    with gzip.open(path, 'rt') as f:
        for line in f:
            buf.append(line)
            if len(buf) >= size: yield (k, buf, outdir); buf = []; k += 1
    if buf: yield (k, buf, outdir)
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--dir', required=True); ap.add_argument('--workers', type=int, default=8); ap.add_argument('--chunk', type=int, default=20000)
    ap.add_argument('--engine-sample', action='store_true')
    ap.add_argument('--engine-scale', type=float, default=1.0, help='exploratory: multiply local centipawn values by this factor (bridge calibration to the server scale); writes engresignscaled_*')
    a = ap.parse_args(); outdir = os.path.join(a.dir, 'parts'); os.makedirs(outdir, exist_ok=True); tot = bad = 0
    if a.engine_sample:
        eng = {}
        for fn in glob.glob(os.path.join(a.dir, 'engine_eval_blocks', 'block_*.csv')):
            for r in csv.DictReader(open(fn)):
                if r['fen'].startswith('ERROR'): continue
                eng[r['game_id']] = (int(round(int(r['cp_resigner']) * a.engine_scale)) if r['cp_resigner'] != '' else None, int(r['mate_resigner']) if r['mate_resigner'] != '' else None)
        lines = [l for l in gzip.open(os.path.join(a.dir, 'noeval_resign_sample.jsonl.gz'), 'rt')]
        k, n, b = do_chunk((0, lines, outdir, eng, 'engresign' if a.engine_scale == 1.0 else 'engresignscaled'))
        print(f'[stage B] engine sample: {len(eng):,} engine evaluations, {n:,} sample games read, {b:,} unparsable', file=sys.stderr); sys.exit(0)
    with Pool(a.workers) as pool:
        for k, n, b in pool.imap_unordered(do_chunk, chunks(os.path.join(a.dir, 'eval_games.jsonl.gz'), a.chunk, outdir)):
            tot += n; bad += b
            if k % 25 == 0: print(f'[stage B] chunk {k}: {tot:,} games processed this run, {bad:,} unparsable', file=sys.stderr, flush=True)
    json.dump({'games_this_run': tot, 'unparsable_this_run': bad, 'trail_rule': 'walk back from the end while loser eval <= -300 cp, max 80 plies'}, open(os.path.join(a.dir, 'stage_b_manifest.json'), 'w'))
    print(f'[stage B] done: {tot:,} games, {bad:,} unparsable', file=sys.stderr)
    if tot and bad > 0.01 * tot: print('[stage B] WARNING: more than 1% of games failed. Do not continue to the model step; report this output.', file=sys.stderr)
