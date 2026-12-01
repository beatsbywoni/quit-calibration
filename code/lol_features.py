#!/usr/bin/env python3
"""Study 2 feature extraction (preregistration v1.0, section 4). Needs numpy, pandas, pyarrow.

  python3 02_code/lol_features.py --raw 01_raw/lol_main --out 03_work/lol_main

Reads <raw>/<platform>/*.json.gz (match + timeline) and writes
  frames.parquet   one row per match-minute from minute 5 (state from team 100's side), incl. the last frame
  matches.parquet  one row per match: outcome, surrender flags, exclusions, stratum, seed account, patch
State features: gold, xp, kills, towers, inhibitors, dragons, dragon soul, baron and elder buffs active,
champions alive and summed respawn time remaining per side, game minute.
Respawn timers are reconstructed from kill events and victim level with the published death-timer table
(base wait by level, increased after minute 15, capped at +50%); this is an approximation."""
import os, sys, json, gzip, glob, argparse, hashlib
from multiprocessing import Pool
import numpy as np, pandas as pd
BRW = [0, 10, 10, 12, 12, 14, 16, 20, 25, 28, 32.5, 35, 37.5, 40, 42.5, 45, 47.5, 50, 52.5]
BARON_S, ELDER_S = 180, 150
def respawn(level, t_s):
    m = t_s / 60.0; base = BRW[max(1, min(18, int(level)))]
    if m < 15: f = 0.0
    elif m < 30: f = np.ceil(2 * (m - 15)) * 0.00425
    elif m < 45: f = 0.1275 + np.ceil(2 * (m - 30)) * 0.003
    else: f = 0.2175 + np.ceil(2 * (m - 45)) * 0.0145
    return base * (1 + min(f, 0.5))
def one(args):
    fn, platform, tier, seeds = args
    try: d = json.load(gzip.open(fn, 'rt'))
    except Exception: return None
    info = d['match']['info']; ps = info['participants']; mid = d['match']['metadata']['matchId']
    frames = d.get('timeline', {}).get('info', {}).get('frames') or []
    dur = info.get('gameDuration', 0)
    fs = any(p.get('gameEndedInSurrender') for p in ps); fe = any(p.get('gameEndedInEarlySurrender') for p in ps)
    win100 = int(any(p['teamId'] == 100 and p['win'] for p in ps))
    seed = next((u for u in d['match']['metadata'].get('participants', []) if u in seeds), None)
    patch = '.'.join(str(info.get('gameVersion', '0.0')).split('.')[:2])
    M = dict(match=mid, platform=platform, stratum=tier, seed=hashlib.blake2b((seed or mid).encode(), digest_size=8).hexdigest(),
             patch=patch, duration=dur, surrender=int(fs), win100=win100, n_frames=len(frames),
             excl_queue=int(info.get('queueId') != 420), excl_remake=int(fe or dur < 300),
             excl_early_surrender=int(fs and dur < 900), excl_no_timeline=int(len(frames) < 7))
    rows = []; leaver_strict = leaver_loose = 0
    if len(frames) >= 7:
        cum = dict(kill=0, tower=0, inhib=0, dragon=0); soul = 0; baron_until = {100: -1, 200: -1}; elder_until = {100: -1, 200: -1}
        dead_until = {}; level = {i: 1 for i in range(1, 11)}
        for i, fr in enumerate(frames):
            for ev in fr.get('events', []):
                t = ev.get('type'); ts = ev.get('timestamp', 0) / 1000.0
                if t == 'CHAMPION_KILL':
                    v = ev.get('victimId', 0); k = ev.get('killerId', 0)
                    if v: dead_until[v] = ts + respawn(level.get(v, 1), ts); cum['kill'] += 1 if v > 5 else -1
                elif t == 'BUILDING_KILL':
                    s = 1 if ev.get('teamId') == 200 else -1
                    if ev.get('buildingType') == 'TOWER_BUILDING': cum['tower'] += s
                    elif ev.get('buildingType') == 'INHIBITOR_BUILDING': cum['inhib'] += s
                elif t == 'ELITE_MONSTER_KILL':
                    team = ev.get('killerTeamId'); s = 1 if team == 100 else -1
                    if team in (100, 200):
                        if ev.get('monsterType') == 'DRAGON':
                            if ev.get('monsterSubType') == 'ELDER_DRAGON': elder_until[team] = ts + ELDER_S
                            else: cum['dragon'] += s
                        elif ev.get('monsterType') == 'BARON_NASHOR': baron_until[team] = ts + BARON_S
                elif t == 'DRAGON_SOUL_GIVEN':
                    soul = 1 if ev.get('teamId') == 100 else -1 if ev.get('teamId') == 200 else 0
            now = fr.get('timestamp', i * 60000) / 1000.0; g = x = 0
            for pid, pf in fr['participantFrames'].items():
                p = int(pid); s = 1 if p <= 5 else -1; g += s * pf.get('totalGold', 0); x += s * pf.get('xp', 0); level[p] = pf.get('level', 1)
            a100 = sum(1 for p in range(1, 6) if dead_until.get(p, -1) <= now); a200 = sum(1 for p in range(6, 11) if dead_until.get(p, -1) <= now)
            r100 = sum(max(dead_until.get(p, -1) - now, 0) for p in range(1, 6)); r200 = sum(max(dead_until.get(p, -1) - now, 0) for p in range(6, 11))
            if i >= 5:
                rows.append((mid, i, int(i == len(frames) - 1), now / 60.0, g / 1000.0, x / 1000.0, cum['kill'], cum['tower'], cum['inhib'], cum['dragon'], soul,
                             int(baron_until[100] > now) - int(baron_until[200] > now), int(elder_until[100] > now) - int(elder_until[200] > now),
                             a100, a200, r100, r200))
        # leaver flags over the last 4 frames (3 intervals) before the final frame
        if len(frames) >= 6:
            seg = frames[-5:-1]
            for pid in seg[0]['participantFrames']:
                pos = [(f['participantFrames'][pid].get('position') or {}).get('x', -1) * 100000 + (f['participantFrames'][pid].get('position') or {}).get('y', -1) for f in seg]
                gold = [f['participantFrames'][pid].get('totalGold', 0) for f in seg]
                same_pos = len(set(pos)) == 1
                leaver_loose |= int(same_pos); leaver_strict |= int(same_pos and len(set(gold)) == 1)
    M['excl_leaver'] = leaver_strict; M['leaver_loose'] = leaver_loose
    return M, rows
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--raw', required=True); ap.add_argument('--out', required=True); ap.add_argument('--workers', type=int, default=4)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); jobs = []
    for pdir in sorted(glob.glob(os.path.join(a.raw, '*/'))):
        platform = os.path.basename(pdir.rstrip('/')); tier = {}; seeds = set()
        tf = os.path.join(pdir, '_match_tier.jsonl')
        if os.path.exists(tf):
            for l in open(tf): r = json.loads(l); tier[r['match']] = r['tier']
        for sf in glob.glob(os.path.join(pdir, '_seeds_*.json')): seeds |= set(json.load(open(sf)))
        for fn in sorted(glob.glob(os.path.join(pdir, '*.json.gz'))):
            jobs.append((fn, platform, tier.get(os.path.basename(fn)[:-8], '?'), seeds))
    print(len(jobs), 'files', file=sys.stderr); Ms = []; Rs = []
    with Pool(a.workers) as pool:
        for k, r in enumerate(pool.imap_unordered(one, jobs, chunksize=50)):
            if r: Ms.append(r[0]); Rs.extend(r[1])
            if (k + 1) % 5000 == 0: print(k + 1, 'done', file=sys.stderr)
    cols = ['match', 'frame', 'is_last', 'minute', 'gold', 'xp', 'kills', 'towers', 'inhibs', 'dragons', 'soul', 'baron', 'elder', 'alive100', 'alive200', 'resp100', 'resp200']
    pd.DataFrame(Rs, columns=cols).to_parquet(os.path.join(a.out, 'frames.parquet'), index=False)
    m = pd.DataFrame(Ms); m.to_parquet(os.path.join(a.out, 'matches.parquet'), index=False)
    ex = [c for c in m.columns if c.startswith('excl_')]
    print(m[ex].sum().to_string(), '\nmatches:', len(m), 'usable:', int((m[ex].sum(axis=1) == 0).sum()), '\npatches:\n', m.patch.value_counts().head(8).to_string())
if __name__ == '__main__': main()
