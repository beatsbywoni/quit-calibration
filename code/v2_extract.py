#!/usr/bin/env python3
"""v2 pilot extraction (new study; exploratory pilot on data of 2026-06 to 2026-09, see D20).
Needs python-chess, numpy, pandas, pyarrow.

  python3 02_code/v2_extract.py --dir 03_work/chess_2026-09 --workers 6 [--max-chunks 10]

Reads <dir>/eval_games.jsonl.gz (stage A records) and writes <dir>/v2_parts/v2_<k>.parquet with a marker
v2done_<k> (JSON counts) per chunk of 20,000 records; finished chunks are skipped on a rerun.

Samples (both stored, flag column samp):
  bit 1  game sample:   crc32(gid + 'h') % 10 == 0, both players (the sample of the earlier study)
  bit 2  player sample: player hash % 10 == 0, that player's view only
Unit: a position after ply 10 or later in which the player's evaluation is -1.00 or worse, or a forced mate
against the player, with both clocks recorded. Event: the player resigned in that position (it is the last
evaluated position of a game the player lost by resignation)."""
import os, sys, re, gzip, json, zlib, argparse, math
from multiprocessing import Pool
import numpy as np, pandas as pd

PAIR = re.compile(r'([^\s{}]+)\s*\{([^}]*)\}'); EVAL = re.compile(r'%eval (#?-?\d+(?:\.\d+)?)'); CLK = re.compile(r'%clk (\d+):(\d+):(\d+)')
GMOD = int(os.environ.get('V2_GAME_MOD', '10')); PMOD = int(os.environ.get('V2_PLAYER_MOD', '10'))   # overrides are for tests only
THR = -100; THR3 = -300; ERR = 10.0
COLS = ['gid', 'player', 'opp', 'speed', 'samp', 'ply', 'cp', 'mate_against', 'mate_dist', 'elo', 'elo_diff', 'clk', 'clk_opp',
        'inc', 'base', 'stm', 'mat', 'mat_opp', 'drop1', 'drop2', 'dur', 'dur3', 'event', 'cls', 'y', 'rd', 'rd_opp',
        'berserk', 'berserk_opp', 'plies_left', 'sec_left', 'sec_spent', 'best', 'own_err', 'opp_err', 'opp_gain_last',
        'prev', 'ts', 'arena']
EV_I = COLS.index('event')
I32 = ('ply', 'cp', 'mate_dist', 'elo', 'elo_diff', 'clk', 'clk_opp', 'inc', 'base', 'mat', 'mat_opp', 'drop1', 'drop2', 'dur', 'dur3',
       'plies_left', 'best', 'own_err', 'opp_err')
I8 = ('samp', 'mate_against', 'stm', 'event', 'berserk', 'berserk_opp', 'prev', 'arena')
F32 = ('y', 'rd', 'rd_opp', 'sec_left', 'sec_spent', 'opp_gain_last')

def clip(x): return max(-2000, min(2000, x))
def wp(cp):
    """Lichess winning chances in percent, from the side's centipawns (clamped at +/-1000; mate = +/-1000)."""
    c = max(-1000, min(1000, cp)); return 50 + 50 * (2 / (1 + math.exp(-0.00368208 * c)) - 1)

def view_rows(gid, me, op, sp, samp, white_view, ev, md, ck, mw, mb, n, last, rec):
    _, wh, bh, we, be, res, cls, _, base, inc, ts, pw, pb, _ = rec[:14]
    rdw, rdb = (rec[14], rec[15]) if len(rec) >= 16 else (None, None)
    arena = int(rec[16]) if len(rec) >= 17 and rec[16] is not None else -1
    s = 1 if white_view else -1; out = []
    loser_resigned = cls == 'resign' and ((res == '0-1') == white_view)
    score = (1.0 if res == '1-0' else 0.0 if res == '0-1' else 0.5); score = score if white_view else 1 - score
    bb = max(base, 1)
    init_w = ck[0] if n > 0 and ck[0] is not None else base; init_b = ck[1] if n > 1 and ck[1] is not None else base
    bz_w = int(n > 0 and ck[0] is not None and ck[0] < 0.75 * base); bz_b = int(n > 1 and ck[1] is not None and ck[1] < 0.75 * base)
    def clocks(i):
        cw = ck[i] if i % 2 == 0 else (ck[i - 1] if i > 0 else None); cb = ck[i] if i % 2 == 1 else (ck[i - 1] if i > 0 else None); return cw, cb
    def spent(i):
        cw, cb = clocks(i)
        if cw is None or cb is None: return float('nan')
        nw = i // 2 + 1; nb = (i + 1) // 2
        return (init_w - cw + inc * max(nw - 1, 0)) + ((init_b - cb + inc * max(nb - 1, 0)) if nb > 0 else 0.0)
    end = spent(n - 1)
    if cls == 'time' and res in ('1-0', '0-1'):                         # the flagged side's clock ran out after its last move
        cw, cb = clocks(n - 1); flag = cb if res == '1-0' else cw
        end = end + (flag if flag is not None else 0.0)
    pv = lambda j: (None if j < 0 or ev[j] is None else (2000 if s * ev[j] >= 100000 else -2000 if s * ev[j] <= -100000 else clip(s * ev[j])))
    own_err = opp_err = 0; opp_gain = float('nan'); best = -2000; dur = dur3 = 0
    prev_cp = 20 * s                                                    # start position, about +0.20 for White
    for i in range(0, last + 1):
        x = pv(i)
        if x is not None:
            before = prev_cp; mover_white = (i % 2 == 0); mine = (mover_white == white_view)
            if before is not None:
                d = wp(x) - wp(before)
                if mine and -d >= ERR: own_err += 1
                if not mine:
                    opp_gain = d
                    if d >= ERR: opp_err += 1
            prev_cp = x; best = max(best, x)
        else:
            prev_cp = None
        if i < 9 or x is None: continue
        if x > THR: dur = 0; dur3 = 0; continue
        cw, cb = clocks(i); c_own, c_opp = (cw, cb) if white_view else (cb, cw)
        if c_own is None or c_opp is None:
            dur += 1; dur3 = dur3 + 1 if x <= THR3 else 0; continue
        ma = int(s * ev[i] <= -100000); cp = -2000 if ma else x
        p1 = pv(i - 1); p2 = pv(i - 2); sp_i = spent(i)
        rd = rdw if white_view else rdb; rdo = rdb if white_view else rdw
        out.append([gid, me, op, sp, samp, i + 1, cp, ma, md[i] if ma else 0, we if white_view else be, (we - be) if white_view else (be - we),
                    c_own, c_opp, inc, base, int((i % 2 == 1) == white_view), mw[i] if white_view else mb[i], mb[i] if white_view else mw[i],
                    (cp - p1) if p1 is not None else 0, (cp - p2) if p2 is not None else 0, dur, dur3 if x <= THR3 else 0,
                    int(loser_resigned and i == last), cls, score,
                    float(rd) if rd is not None else float('nan'), float(rdo) if rdo is not None else float('nan'),
                    bz_w if white_view else bz_b, bz_b if white_view else bz_w, last - i,
                    end - sp_i, sp_i, best, own_err, opp_err, opp_gain,
                    {'L': 1, 'N': 0}.get(pw if white_view else pb, -1), ts, arena])
        dur += 1; dur3 = dur3 + 1 if x <= THR3 else 0
    return out, loser_resigned

def do_chunk(args):
    import chess
    VAL = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9}
    def material(b, color): return sum(v * chess.popcount(b.pieces_mask(pt, color)) for pt, v in VAL.items())
    k, lines, outdir = args
    done = os.path.join(outdir, f'v2done_{k:06d}')
    if os.path.exists(done): return k, None
    rows = []; st = dict(records=0, games=0, game_sample=0, player_views=0, bad=0, res_views=0, res_in=0, gmod=GMOD, pmod=PMOD, thr=THR)
    for line in lines:
        st['records'] += 1
        try:
            rec = json.loads(line)
            gid, wh, bh, we, be, res, cls, sp, base, inc, ts, pw, pb, mt = rec[:14]
            g_in = zlib.crc32((gid + 'h').encode()) % GMOD == 0
            sw = (1 if g_in else 0) | (2 if wh % PMOD == 0 else 0); sb = (1 if g_in else 0) | (2 if bh % PMOD == 0 else 0)
            if sw == 0 and sb == 0: continue
            pairs = PAIR.findall(mt); n = len(pairs)
            ev = []; md = []; ck = []
            for _, c in pairs:
                m = EVAL.search(c)
                if not m: ev.append(None); md.append(0)
                elif m.group(1)[0] == '#':
                    d = int(m.group(1)[1:]); ev.append(100000 if d > 0 else -100000); md.append(abs(d))
                else: ev.append(int(round(float(m.group(1)) * 100))); md.append(0)
                m = CLK.search(c); ck.append(int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) if m else None)
            last = next((j for j in range(n - 1, -1, -1) if ev[j] is not None), None)
            if last is None or last < 9: continue
            st['games'] += 1; st['game_sample'] += int(g_in); st['player_views'] += int(sw & 2 > 0) + int(sb & 2 > 0)
            need = [(wv, sv) for wv, sv in ((True, sw), (False, sb)) if sv and any(e is not None and (e if wv else -e) <= THR for e in ev[9:last + 1])]
            for wv, sv in ((True, sw), (False, sb)):
                if sv and cls == 'resign' and ((res == '0-1') == wv): st['res_views'] += 1
            if not need: continue
            b = chess.Board(); mw = []; mb = []
            for san, _ in pairs:
                b.push_san(san.rstrip('?!')); mw.append(material(b, chess.WHITE)); mb.append(material(b, chess.BLACK))
            got = []; nin = 0
            for wv, sv in need:
                r, lr = view_rows(gid, wh if wv else bh, bh if wv else wh, sp, sv, wv, ev, md, ck, mw, mb, n, last, rec)
                got += r; nin += int(lr and len(r) > 0 and r[-1][EV_I] == 1)
            rows += got; st['res_in'] += nin
        except Exception:
            st['bad'] += 1
    df = pd.DataFrame(rows, columns=COLS)
    for c in I32: df[c] = df[c].astype('int32')
    for c in I8: df[c] = df[c].astype('int8')
    for c in F32: df[c] = df[c].astype('float32')
    for c in ('player', 'opp'): df[c] = df[c].astype('uint64')
    df['ts'] = df['ts'].astype('int64')
    tmp = os.path.join(outdir, f'v2_{k:06d}.parquet.tmp'); df.to_parquet(tmp, index=False); os.replace(tmp, tmp[:-4])
    st['rows'] = len(df); open(done, 'w').write(json.dumps(st))
    return k, st

def chunks(path, size, maxk):
    buf = []; k = 0
    with gzip.open(path, 'rt') as f:
        for line in f:
            buf.append(line)
            if len(buf) >= size:
                yield k, buf; buf = []; k += 1
                if maxk and k >= maxk: return
    if buf: yield k, buf

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--dir', required=True); ap.add_argument('--workers', type=int, default=6)
    ap.add_argument('--max-chunks', type=int, default=0, help='stop after this many chunks (size and speed check)')
    a = ap.parse_args()
    outdir = os.path.join(a.dir, 'v2_parts'); os.makedirs(outdir, exist_ok=True)
    src = os.path.join(a.dir, 'eval_games.jsonl.gz'); tot = {}; t0 = __import__('time').time()
    with Pool(a.workers) as pool:
        for k, st in pool.imap_unordered(do_chunk, ((k, lines, outdir) for k, lines in chunks(src, 20000, a.max_chunks)), chunksize=1):
            if st is None: continue
            for kk in ('records', 'games', 'game_sample', 'player_views', 'bad', 'res_views', 'res_in', 'rows'): tot[kk] = tot.get(kk, 0) + st[kk]
            if k % 25 == 0: print(f'[v2] chunk {k}: {tot}  {(__import__("time").time() - t0) / 60:.1f} min', file=sys.stderr, flush=True)
    sz = sum(os.path.getsize(os.path.join(outdir, f)) for f in os.listdir(outdir) if f.endswith('.parquet'))
    print(f'[v2] done this run: {tot}; parts on disk {sz / 1e6:.0f} MB; {(__import__("time").time() - t0) / 60:.1f} min', file=sys.stderr)

if __name__ == '__main__': main()
