"""Full-pipeline bootstrap for the value-dependent registered quantities (K1, K2, K3, K4). Deviations log D11.
Exploratory addition after a second AI-simulated review. Not preregistered. The registered tests are not altered.

  python 02_code/chess_fullboot.py --dir 03_work/chess_2026-07 --out 04_output/fullboot_2026-07 [--reps 200] [--speeds bullet,blitz,rapid]

What one replication does (everything downstream of the parsed positions is redone):
  1. draw 40 player groups with replacement (the registered resampling unit; all positions of a player stay together);
  2. refit the continuation-value model V_U on the resample (registered features and settings, five folds by game,
     training rows = positions of games the player did not end by resigning, at most 1.2 million rows per fold,
     resampling multiplicities as sample weights, out-of-fold prediction for every position);
  3. recompute the 50 value bins, the value deciles, the pooled decile weights and the within-player thresholds on the resample;
  4. recompute K1 (both values), K2, K4 and the within-player odds ratio of K3 for every rating band.
The run is resumable: finished replications are appended to <out>_reps.jsonl and skipped on restart.
It also writes the sample and exposure tables requested for the Online Appendix (<out>.json, key 'samples')."""
import os, sys, glob, json, math, argparse, zlib, hashlib, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chess_hazard import VF, BL, band
from chess_postreview import fit_vu, logit_fit, kstats, sig, NB

NG = 40; CAP = 1200000; Z99 = 2.5758293
NAMES = ['K1_ratio_V0.05', 'K1_ratio_V0.40', 'K2_slope_top_minus_bottom', 'K4_share_bottom_minus_top'] + [f'K3_within_player_OR_{x}' for x in BL]
GB = dict(max_iter=150, learning_rate=0.1, max_leaf_nodes=63, min_samples_leaf=200, l2_regularization=1.0, random_state=29)

def wq(v, w, qs):
    """Weighted quantiles (lower empirical quantile) of v with non-negative weights w."""
    m = w > 0; x = v[m]; o = np.argsort(x, kind='stable'); cw = np.cumsum(w[m][o]); i = np.minimum(np.searchsorted(cw, np.asarray(qs) * cw[-1], side='left'), len(o) - 1)
    return x[o][i]

class Cell:
    def __init__(self, d):
        self.d = d; self.b = band(d.elo.values).astype(int); self.e = d.event.values.astype('float64'); self.grp = (d.player.values % np.uint64(NG)).astype(int)
        self.own = ((d.cls == 'resign') & (d.y == 0)).values; self.X = d[VF].astype('float32'); self.y = d.y.values; self.fold = pd.factorize(d.gid)[0] % 5
        pk, uq = pd.factorize(d.player.values.astype('uint64') * np.uint64(4) + self.b.astype('uint64')); self.pk = pk; self.npk = len(uq); self.pk_band = (uq % np.uint64(4)).astype(int); self.pk_grp = ((uq // np.uint64(4)) % np.uint64(NG)).astype(int)

    def refit(self, w, rng):
        from sklearn.ensemble import HistGradientBoostingRegressor
        wi = w[self.grp]; v = np.zeros(len(self.d), dtype='float64')
        for k in range(5):
            tr = np.flatnonzero((self.fold != k) & ~self.own & (wi > 0)); te = np.flatnonzero((self.fold == k) & (wi > 0))
            if len(tr) > CAP: tr = rng.choice(tr, CAP, replace=False)
            v[te] = np.clip(HistGradientBoostingRegressor(**GB).fit(self.X.iloc[tr], self.y[tr], sample_weight=wi[tr]).predict(self.X.iloc[te]), 0, 1)
        return v

    def stats(self, v, w, init=None):
        b, e = self.b, self.e; wi = w[self.grp].astype('float64'); lv = np.log(v + 0.02)
        vb = np.searchsorted(wq(v, wi, np.linspace(0, 1, NB + 1)[1:-1]), v, side='right'); idx = b * NB + vb
        N = np.bincount(idx, weights=wi, minlength=4 * NB).reshape(4, NB); E = np.bincount(idx, weights=wi * e, minlength=4 * NB).reshape(4, NB); X = np.bincount(idx, weights=wi * lv, minlength=4 * NB).reshape(4, NB) / np.maximum(N, 1)
        t = logit_fit(N, E, X, init); hr = lambda vv: float(sig(t[3] + t[7] * math.log(vv + 0.02)) / sig(t[0] + t[4] * math.log(vv + 0.02)))
        dec = np.searchsorted(wq(v, wi, np.linspace(0.1, 0.9, 9)), v, side='right'); i2 = b * 10 + dec; dn = np.bincount(i2, weights=wi, minlength=40).reshape(4, 10); de = np.bincount(i2, weights=wi * e, minlength=40).reshape(4, 10)
        wts = dn.sum(0) / dn.sum(); hz = de / np.maximum(dn, 1); sh = (hz[:, 5:] * wts[5:]).sum(1) / np.maximum((hz * wts).sum(1), 1e-12)
        lowq, med = wq(v, wi, [0.2, 0.5]); low = (v <= lowq).astype('float64'); high = (v > med).astype('float64'); n_ = self.npk
        a_ = np.bincount(self.pk, weights=e * low, minlength=n_); n1 = np.bincount(self.pk, weights=low, minlength=n_); c_ = np.bincount(self.pk, weights=e * high, minlength=n_); n0 = np.bincount(self.pk, weights=high, minlength=n_)
        ok = (n1 > 0) & (n0 > 0); T = np.maximum(n1 + n0, 1); wk = w[self.pk_grp] * ok; num = wk * a_ * (n0 - c_) / T; den = wk * (n1 - a_) * c_ / T
        orr = [float(num[self.pk_band == k].sum() / max(den[self.pk_band == k].sum(), 1e-12)) for k in range(4)]
        info = [int((ok & (self.pk_band == k) & ((a_ * (n0 - c_) + (n1 - a_) * c_) > 0)).sum()) for k in range(4)]
        return t, [hr(0.05), hr(0.40), float(t[7] - t[4]), float(sh[0] - sh[3])] + orr, info

def summarise(est, reps):
    o = {}; A = np.array(reps, dtype='float64'); n = len(A)
    for i, k in enumerate(NAMES):
        x = A[:, i] if n else np.array([]); q = {'est': est[i], 'replications': n}
        if n >= 2:
            sd = float(x.std(ddof=1)); q |= {'boot_mean': float(x.mean()), 'sd_full_pipeline': sd, 'ci99_normal': [est[i] - Z99 * sd, est[i] + Z99 * sd], 'ci99_percentile': [float(z) for z in np.percentile(x, [0.5, 99.5])], 'min_max': [float(x.min()), float(x.max())],
                                     'skewness': float(((x - x.mean()) ** 3).mean() / max(x.std() ** 3, 1e-18)),
                                     'cumulative': {str(m): {'sd': float(x[:m].std(ddof=1)), 'ci99_normal': [est[i] - Z99 * float(x[:m].std(ddof=1)), est[i] + Z99 * float(x[:m].std(ddof=1))], 'ci99_percentile': [float(z) for z in np.percentile(x[:m], [0.5, 99.5])]} for m in range(50, n + 1, 50)}}
        o[k] = q
    return o

def samples(C, v, minpos=30):
    d = C.d; b = C.b; e = C.e; S = {'by_band': {}, 'training': {}, 'split': {}}
    pl = pd.DataFrame({'p': d.player.values, 'b': b, 'e': e}).groupby('p').agg(ev=('e', 'sum'), n=('e', 'size'), b=('b', 'first')); _, _, info = C.stats(v, np.ones(NG))
    for k in range(4):
        m = b == k; q = pl[pl.b == k]; el = q[q.n >= 100]
        S['by_band'][BL[k]] = {'players': int(d.player[m].nunique()), 'games': int(d.gid[m].nunique()), 'positions': int(m.sum()), 'resignations': int(e[m].sum()), 'positions_from_games_the_player_resigned': int((m & C.own).sum()),
                               'K3_players_with_positions_in_both_value_strata_and_nonzero_weight': info[k], 'K5_players_with_100plus_positions': int(len(el)), 'K5_of_these_without_resignation': int((el.ev == 0).sum()),
                               'positions_V_0.03_0.07': int((m & (v >= .03) & (v <= .07)).sum()), 'resignations_V_0.03_0.07': int(e[m & (v >= .03) & (v <= .07)].sum()), 'positions_V_0.30_0.50': int((m & (v >= .30) & (v <= .50)).sum()), 'resignations_V_0.30_0.50': int(e[m & (v >= .30) & (v <= .50)].sum()),
                               'training_population_positions_V_0.03_0.07': int((m & ~C.own & (v >= .03) & (v <= .07)).sum()), 'training_population_positions_V_0.30_0.50': int((m & ~C.own & (v >= .30) & (v <= .50)).sum())}
    S['training'] = {'positions_all': int(len(d)), 'positions_in_training_population': int((~C.own).sum()), 'games_in_training_population': int(d.gid[~C.own].nunique()), 'rows_available_per_fold_before_cap': [int(((C.fold != k) & ~C.own).sum()) for k in range(5)], 'cap_rows_per_fold': CAP, 'folds': 'five, by game (game code modulo 5)', 'model_settings': GB, 'features': list(VF)}
    codes, uniq = pd.factorize(d.gid); half = np.array([hashlib.md5(g.encode()).digest()[0] % 2 for g in uniq])[codes]; qs = [.1, .25, .5, .75, .9]
    for h in (0, 1):
        A = pd.DataFrame({'p': d.player.values[half == h], 'e': e[half == h]}).groupby('p').agg(ev=('e', 'sum'), n=('e', 'size')); Bm = half == 1 - h
        Bd = pd.DataFrame({'p': d.player.values[Bm], 'b': b[Bm], 'e': e[Bm], 'v': v[Bm]}); Bd['nA'] = A.n.reindex(Bd.p.values).fillna(0).values; Bd['evA'] = A.ev.reindex(Bd.p.values).fillna(0).values
        Bd['g'] = np.where(Bd.nA < minpos, 'not_classified', np.where(Bd.evA > 0, 'resignation_observed', 'no_resignation_observed')); o = {}
        for k in range(4):
            q = Bd[Bd.b == k]; o[BL[k]] = {}
            for g, z in q.groupby('g'):
                pp = z.groupby('p').agg(nB=('e', 'size'), evB=('e', 'sum'), nA=('nA', 'first'))
                o[BL[k]][g] = {'players': int(len(pp)), 'positions_evaluation_half': int(len(z)), 'resignations_evaluation_half': int(z.e.sum()), 'share_of_band_positions_evaluation_half': float(len(z) / max(len(q), 1)),
                               'share_of_band_positions_V_0.03_0.07': float(((z.v >= .03) & (z.v <= .07)).sum() / max(((q.v >= .03) & (q.v <= .07)).sum(), 1)), 'share_of_band_positions_V_0.30_0.50': float(((z.v >= .30) & (z.v <= .50)).sum() / max(((q.v >= .30) & (q.v <= .50)).sum(), 1)),
                               'positions_per_player_classifying_half_q10_25_50_75_90': [float(x) for x in np.quantile(pp.nA, qs)], 'positions_per_player_evaluation_half_q10_25_50_75_90': [float(x) for x in np.quantile(pp.nB, qs)], 'share_of_players_with_resignation_in_evaluation_half': float((pp.evB > 0).mean())}
        S['split'][f'classified_in_half_{h}'] = o
    return S

def run(a):
    NREP = int(os.environ.get('HAZARD_BOOT', '500')); fs = sorted(glob.glob(os.path.join(a.dir, 'hazard_parts', 'hazard_*.parquet'))); tag = zlib.crc32(os.path.basename(os.path.normpath(a.dir)).encode()) % 100000
    jl = a.out + '_reps.jsonl'; done = {}
    if os.path.exists(jl):
        for ln in open(jl):
            try: r = json.loads(ln); done.setdefault(r['speed'], {})[r['rep']] = r['vals']
            except Exception: pass
    R = json.load(open(a.out + '.json')) if os.path.exists(a.out + '.json') else {'speeds': {}}
    R |= {'note': 'Full-pipeline bootstrap (first stage refitted on every resample of player groups). Exploratory addition, deviations log D11. Not preregistered.', 'dir': a.dir, 'groups': NG, 'replications_requested': a.reps,
          'interval_rule': 'Stated before the run: with fewer than 1000 replications the additional 99% interval is est +/- 2.5758 * SD of the full-pipeline bootstrap, centred at the refitted point estimate; the percentile interval is reported next to it.'}
    for si, sp in enumerate(['bullet', 'blitz', 'rapid']):
        if sp not in a.speeds.split(','): continue
        d = pd.concat((pd.read_parquet(f, filters=[('speed', '==', sp)]) for f in fs), ignore_index=True); C = Cell(d); t_ = time.time()
        v0, _ = fit_vu(d, 29); v0 = v0.astype('float64'); t0, est, _ = C.stats(v0, np.ones(NG)); S = R['speeds'].get(sp, {})
        if 'samples' not in S: S['samples'] = samples(C, v0)
        if 'conditional_same_fit' not in S: S['conditional_same_fit'] = kstats(v0, C.b, C.e, C.grp, NG, NREP, np.random.default_rng(2026))
        S['point_estimates_refit'] = dict(zip(NAMES, est)); R['speeds'][sp] = S; json.dump(R, open(a.out + '.json', 'w'), indent=1)
        print(f'[fullboot] {sp}: {len(d):,} positions; baseline and tables done in {time.time() - t_:.0f}s', file=sys.stderr, flush=True)
        dn = done.setdefault(sp, {}); f = open(jl, 'a'); t_ = time.time(); k_ = 0
        for r_ in range(a.reps):
            if r_ in dn: continue
            rng = np.random.default_rng([2031, tag, si, r_]); w = np.bincount(rng.integers(0, NG, NG), minlength=NG).astype('float64'); vals = C.stats(C.refit(w, rng), w, t0)[1]
            dn[r_] = vals; f.write(json.dumps({'speed': sp, 'rep': r_, 'vals': vals}) + '\n'); f.flush(); k_ += 1; el = time.time() - t_
            print(f'[fullboot] {sp} replication {r_ + 1}/{a.reps} ({el / k_:.0f}s each; about {(a.reps - r_ - 1) * el / k_ / 3600:.1f} h left for this time control)', file=sys.stderr, flush=True)
            if k_ % 10 == 0: S['full_pipeline'] = summarise(est, [dn[i] for i in sorted(dn) if i < a.reps]); json.dump(R, open(a.out + '.json', 'w'), indent=1)
        f.close(); S['full_pipeline'] = summarise(est, [dn[i] for i in sorted(dn) if i < a.reps]); json.dump(R, open(a.out + '.json', 'w'), indent=1)
    crit = {'K1_ratio_V0.05': ('lower bound > 1.3', lambda c: c[0] > 1.3), 'K1_ratio_V0.40': ('lower bound > 1.3', lambda c: c[0] > 1.3), 'K2_slope_top_minus_bottom': ('lower bound > -0.10', lambda c: c[0] > -0.10), 'K4_share_bottom_minus_top': ('within +/-0.05 (blitz, rapid)', lambda c: c[0] > -0.05 and c[1] < 0.05)} | {k: ('lower bound > 5', lambda c: c[0] > 5) for k in NAMES[4:]}
    f3 = lambda c: f'[{c[0]:.3f}, {c[1]:.3f}]'; L = ['# Full-pipeline bootstrap (exploratory, D11)\n', R['note'], '', R['interval_rule'], '']
    for sp, S in R['speeds'].items():
        if 'full_pipeline' not in S: continue
        L += [f'## {sp}\n', '| quantity | estimate | conditional 99% (same fit) | replications | SD full pipeline | additional 99% (normal) | additional 99% (percentile) | criterion | holds (normal / percentile) |', '|---|---|---|---|---|---|---|---|---|']
        for k in NAMES:
            q = S['full_pipeline'][k]; cc = S['conditional_same_fit'].get(k, {}).get('ci99')
            if 'sd_full_pipeline' not in q: continue
            skip = k.startswith('K4') and sp == 'bullet'
            L.append(f"| {k} | {q['est']:.3f} | {f3(cc) if cc else 'see registered run'} | {q['replications']} | {q['sd_full_pipeline']:.4f} | {f3(q['ci99_normal'])} | {f3(q['ci99_percentile'])} | {crit[k][0]} | " + ('not tested' if skip else f"{'yes' if crit[k][1](q['ci99_normal']) else 'NO'} / {'yes' if crit[k][1](q['ci99_percentile']) else 'NO'}") + ' |')
        L.append('')
    open(a.out + '.md', 'w').write('\n'.join(L)); print(f'[fullboot] wrote {a.out}.json and .md', file=sys.stderr)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--dir', required=True); ap.add_argument('--out', required=True); ap.add_argument('--reps', type=int, default=200); ap.add_argument('--speeds', default='bullet,blitz,rapid'); run(ap.parse_args())
