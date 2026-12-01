#!/usr/bin/env python3
"""Local-engine validation sample (preregistration v1.0, section 3.6). Needs python-chess and a Stockfish binary.

  python3 02_code/chess_engine_validation.py --dir 03_work/chess_2026-09 --timing        # 1,000-position timing run first
  caffeinate -i python3 02_code/chess_engine_validation.py --dir 03_work/chess_2026-09   # full run, resumable

Evaluates the final position of resignations WITHOUT server evaluation (stage A reservoir sample) with
Stockfish, one thread, 128 MB hash, 1,000,000 nodes per position, and a fresh engine state for every position
(ucinewgame; no state is carried over between positions). Output: engine_eval_blocks/block_*.csv and a manifest
with the binary hash. Resume: rerun the same command; finished blocks are skipped.

Bridge run (exploratory diagnostic, not registered): evaluates the final position of about 10,000 resignations that
DO have a server evaluation, so that the local engine and the Lichess server evaluation can be compared position by position:
  caffeinate -i python3 02_code/chess_engine_validation.py --dir 03_work/chess_2026-09 --bridge
Output: engine_bridge_blocks/block_*.csv with both evaluations; summarise with chess_engine_bridge_report.py."""
import os, sys, re, gzip, json, time, hashlib, argparse, shutil, subprocess, zlib
import multiprocessing as mp
import chess, chess.engine
PAIR = re.compile(r'([^\s{}]+)\s*\{([^}]*)\}'); EVAL = re.compile(r'%eval (#?-?\d+(?:\.\d+)?)')
def find_sf(p):
    c = p or shutil.which('stockfish') or '/opt/homebrew/bin/stockfish'
    if not os.path.exists(c): sys.exit('stockfish not found (brew install stockfish) or pass --engine PATH')
    return c
ENG = None; ENG_ARGS = None
def init(path, hash_mb):
    global ENG, ENG_ARGS
    ENG_ARGS = (path, hash_mb)
    ENG = chess.engine.SimpleEngine.popen_uci(path); ENG.configure({'Threads': 1, 'Hash': hash_mb})
def restart():
    global ENG
    try: ENG.close()
    except Exception: pass
    init(*ENG_ARGS)
def do_block(args):
    k, recs, outdir, nodes = args
    fn = os.path.join(outdir, f'block_{k:05d}.csv')
    if os.path.exists(fn): return k, 0, 0.0
    t0 = time.time(); rows = []
    for rec in recs:
        gid, res, mt = rec[0], rec[5], rec[13]
        try:
            b = chess.Board()
            for san, _ in PAIR.findall(mt): b.push_san(san.rstrip('?!'))
            info = ENG.analyse(b, chess.engine.Limit(nodes=nodes), game=object())     # game=object() forces ucinewgame
            sc = info['score'].pov(chess.WHITE if res == '0-1' else chess.BLACK)       # resigner's point of view
            srv = ',,'
            m = EVAL.findall(mt)
            if m:                                   # server evaluation of the same final position, resigner's view
                sg = 1 if res == '0-1' else -1; v = m[-1]
                srv = f",,{sg * int(v[1:])}" if v[0] == '#' else f",{sg * int(round(float(v) * 100))},"
            rows.append(f"{gid},{b.fen()},{'' if sc.is_mate() else sc.score()},{sc.mate() if sc.is_mate() else ''},{info.get('depth', '')},{info.get('nodes', '')},{rec[7]}{srv}")
        except Exception as e:
            rows.append(f'{gid},ERROR {type(e).__name__},,,,,,,'); restart()      # never reuse an engine after an error
    with open(fn + '.tmp', 'w') as f: f.write('game_id,fen,cp_resigner,mate_resigner,depth,nodes,speed,server_cp_resigner,server_mate_resigner\n' + '\n'.join(rows) + '\n')
    os.replace(fn + '.tmp', fn)
    return k, len(recs), time.time() - t0
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--dir', required=True); ap.add_argument('--engine'); ap.add_argument('--nodes', type=int, default=1000000)
    ap.add_argument('--hash-mb', type=int, default=128); ap.add_argument('--workers', type=int, default=0); ap.add_argument('--n', type=int, default=50000)
    ap.add_argument('--block', type=int, default=250); ap.add_argument('--timing', action='store_true'); ap.add_argument('--bridge', action='store_true')
    a = ap.parse_args(); sf = find_sf(a.engine)
    if not a.workers:
        try: a.workers = int(subprocess.check_output(['sysctl', '-n', 'hw.perflevel0.physicalcpu']).strip())
        except Exception: a.workers = 4
    if a.bridge:                                             # deterministic 1-in-400 sample of evaluated resignations
        recs = []
        with gzip.open(os.path.join(a.dir, 'eval_games.jsonl.gz'), 'rt') as f:
            for l in f:
                if '"resign"' in l[:200]:
                    gid = l[2:l.index('"', 2)]
                    if zlib.crc32(gid.encode()) % 400 == 7: recs.append(json.loads(l))
        print(f'[engine] bridge sample: {len(recs):,} evaluated resignations', file=sys.stderr)
    else:
        recs = [json.loads(l) for l in gzip.open(os.path.join(a.dir, 'noeval_resign_sample.jsonl.gz'), 'rt')]
        recs = recs[:1000] if a.timing else recs[:a.n]      # reservoir order is already random
    outdir = os.path.join(a.dir, 'engine_bridge_blocks' if a.bridge else 'engine_timing' if a.timing else 'engine_eval_blocks'); os.makedirs(outdir, exist_ok=True)
    try: name = next((l[8:].strip() for l in subprocess.run([sf], input='uci\nquit\n', capture_output=True, text=True, timeout=30).stdout.splitlines() if l.startswith('id name ')), '?')
    except Exception: name = '?'
    man = {'engine': name, 'binary': sf, 'sha256': hashlib.sha256(open(sf, 'rb').read()).hexdigest(), 'threads': 1, 'hash_mb': a.hash_mb, 'nodes': a.nodes,
           'state': 'new game state for every position', 'positions_planned': len(recs), 'workers': a.workers}
    json.dump(man, open(os.path.join(outdir, 'manifest.json'), 'w'), indent=1); print(json.dumps(man), file=sys.stderr)
    jobs = [(k, recs[i:i + a.block], outdir, a.nodes) for k, i in enumerate(range(0, len(recs), a.block))]
    t0 = time.time(); done = 0
    with mp.get_context('spawn').Pool(a.workers, initializer=init, initargs=(sf, a.hash_mb)) as pool:
        for k, n, sec in pool.imap_unordered(do_block, jobs):
            done += n
            if n:
                rate = done / (time.time() - t0)
                print(f'[engine] {done:,}/{len(recs):,} this run, {rate:.2f} positions/s, ETA for 50,000: {50000 / rate / 3600:.1f} h', file=sys.stderr, flush=True)
    if a.timing and done:
        rate = done / (time.time() - t0); h = 50000 / rate / 3600
        print(f'\nTiming: {rate:.2f} positions/s with {a.workers} workers. 50,000 positions = {h:.1f} h.')
        print('Within the registered 48 h limit: run the full sample.' if h <= 48 else f'Over 48 h: registered rule reduces the sample; use --n {max(20000, int(rate * 48 * 3600))} (minimum 20,000).')
