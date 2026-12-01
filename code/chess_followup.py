#!/usr/bin/env python3
"""Exploratory follow-ups written AFTER the second preregistration was confirmed (not registered).

--within   Does a player's resignation hazard move when her own rating moves?
           Uses the hazard parts of several months. For every at-risk position an expected hazard is predicted from the
           board and clock state WITHOUT the player's own rating (gradient boosting, cross-fitted over players).
           Player x month cells: O = resignations, E = expected resignations, mean rating.
           Between players: Poisson O ~ E * exp(c + b * rating/100 + month).
           Within players:  conditional (fixed-effects) Poisson with the same terms.
--purohit  Game-level comparison with Purohit and Srivastava (2026): their design (games with "Normal" termination,
           both players, time axis = move number, event = the player lost without being mated) rebuilt from the 10%
           loss sample of stage A, next to designs that condition on having lost.

Usage:
  python 02_code/chess_followup.py --within  --months 2026-06,2026-07,2026-08,2026-09 --out 04_output/followup_within
  python 02_code/chess_followup.py --purohit --months 2026-06,2026-07,2026-08,2026-09 --out 04_output/followup_purohit
"""
import os, sys, glob, json, math, argparse
import numpy as np, pandas as pd

SPEEDS = ['bullet', 'blitz', 'rapid', 'classical']; BL = ['<1200', '1200-1599', '1600-1999', '2000+']; NG = 40
band = lambda e: np.searchsorted([1200, 1600, 2000], e, side='right')
SF = ['cp', 'mate_against', 'mate_dist', 'elo_diff', 'clk', 'clk_opp', 'clk_share', 'clk_opp_share', 'inc', 'ply', 'stm', 'mat', 'mat_opp', 'drop1', 'drop2', 'dur']

def poisson_fit(Z, O, E, w=None, it=50):
    """O ~ Poisson(E * exp(Z b)); returns b and the model-based covariance."""
    w = np.ones(len(O)) if w is None else w; b = np.zeros(Z.shape[1]); b[0] = math.log(max((w * O).sum(), 1e-9) / (w * E).sum())
    for _ in range(it):
        mu = E * np.exp(np.clip(Z @ b, -30, 30)); g = Z.T @ (w * (O - mu)); H = (Z * (w * mu)[:, None]).T @ Z
        st = np.linalg.solve(H + 1e-9 * np.eye(len(b)), g); b = b + st
        if np.abs(st).max() < 1e-9: break
    return b, np.linalg.inv(H + 1e-9 * np.eye(len(b)))

def cond_poisson_fit(Z, O, E, pid, npl, w=None, it=50):
    """Fixed-effects Poisson by conditional likelihood: within player, O is multinomial with p proportional to E * exp(Z b)."""
    w = np.ones(len(O)) if w is None else w; b = np.zeros(Z.shape[1]); Op = np.bincount(pid, weights=O, minlength=npl); lE = np.log(E)
    for _ in range(it):
        eta = lE + Z @ b; eta = eta - eta.max(); ex = np.exp(eta); den = np.bincount(pid, weights=ex, minlength=npl); pi = ex / den[pid]
        zbar = np.stack([np.bincount(pid, weights=pi * Z[:, j], minlength=npl) for j in range(Z.shape[1])], 1)
        g = Z.T @ (w * O) - zbar.T @ (np.bincount(pid, weights=w, minlength=npl) / np.maximum(np.bincount(pid, minlength=npl), 1) * Op)
        wp = (w * Op[pid] * pi); zc = Z - zbar[pid]; H = (zc * wp[:, None]).T @ zc
        st = np.linalg.solve(H + 1e-9 * np.eye(len(b)), g); b = b + st
        if np.abs(st).max() < 1e-9: break
    return b

def within(a):
    from sklearn.ensemble import HistGradientBoostingClassifier
    months = a.months.split(','); rng = np.random.default_rng(29); NREP = int(os.environ.get('HAZARD_BOOT', '500'))
    R = {'note': 'Exploratory, not preregistered. Written after the confirmatory results of preregistration 2 were seen.', 'months': months, 'min_positions_per_player_month': a.minpos, 'speeds': {}}
    cols = ['player', 'speed', 'elo', 'event'] + SF
    for sp in SPEEDS:
        fr = []
        for mi, m in enumerate(months):
            fs = sorted(glob.glob(os.path.join(a.root, f'chess_{m}', 'hazard_parts', 'hazard_*.parquet')))
            if not fs: print(f'[within] no parts for {m}', file=sys.stderr); continue
            x = pd.concat((pd.read_parquet(f, columns=cols, filters=[('speed', '==', sp)]) for f in fs), ignore_index=True); x['mi'] = np.int8(mi); fr.append(x.drop(columns='speed'))
        d = pd.concat(fr, ignore_index=True); del fr
        if len(d) < 5000: continue
        fold = (d.player.values % np.uint64(5)).astype(int); X = d[SF].astype('float32'); p = np.zeros(len(d))
        for k in range(5):
            tr = np.flatnonzero(fold != k); te = np.flatnonzero(fold == k)
            if len(tr) > 2000000: tr = rng.choice(tr, 2000000, replace=False)
            mdl = HistGradientBoostingClassifier(max_iter=150, learning_rate=0.1, max_leaf_nodes=63, min_samples_leaf=200, l2_regularization=1.0, random_state=29).fit(X.iloc[tr], d.event.values[tr])
            p[te] = mdl.predict_proba(X.iloc[te])[:, 1]
        d['p'] = p; S = {'n_positions': int(len(d)), 'n_events': int(d.event.sum()), 'expected_events': float(p.sum())}
        d['b'] = band(d.elo.values); gb = d.groupby('b').agg(O=('event', 'sum'), E=('p', 'sum'))
        S['observed_over_expected_by_band'] = {BL[b]: float(r.O / r.E) for b, r in gb.iterrows()}
        c = d.groupby(['player', 'mi']).agg(O=('event', 'sum'), E=('p', 'sum'), n=('event', 'size'), elo=('elo', 'mean')).reset_index(); del d, X
        c = c[(c.n >= a.minpos) & (c.E > 0)]; S['player_months'] = int(len(c)); S['players'] = int(c.player.nunique())
        nm = len(months); Zm = lambda q: np.column_stack([q.elo.values / 100.0] + [(q.mi.values == j).astype(float) for j in range(1, nm)])
        grp_of = lambda q: (q.player.values % np.uint64(NG)).astype(int)
        # between players
        Zb = np.column_stack([np.ones(len(c)), Zm(c)]); bb, _ = poisson_fit(Zb, c.O.values.astype(float), c.E.values); gB = grp_of(c); bsB = []
        # within players (two or more months)
        cw = c[c.groupby('player').mi.transform('size') >= 2].copy(); pid, uniq = pd.factorize(cw.player); npl = len(uniq); Zw = Zm(cw); Ow = cw.O.values.astype(float); Ew = cw.E.values
        bw = cond_poisson_fit(Zw, Ow, Ew, pid, npl); gW = grp_of(cw); bsW = []
        for r_ in range(NREP):
            wg = np.bincount(rng.integers(0, NG, NG), minlength=NG).astype(float)
            bsB.append(poisson_fit(Zb, c.O.values.astype(float), c.E.values, wg[gB])[0][1]); bsW.append(cond_poisson_fit(Zw, Ow, Ew, pid, npl, wg[gW])[0])
        ci = lambda x: [float(q) for q in np.percentile(x, [0.5, 99.5])]
        dev = cw.elo.values - (np.bincount(pid, weights=cw.elo.values, minlength=npl) / np.bincount(pid, minlength=npl))[pid]
        S['between'] = {'b_per_100': float(bb[1]), 'ci99': ci(bsB), 'ratio_per_100': float(math.exp(bb[1]))}
        S['within'] = {'b_per_100': float(bw[0]), 'ci99': ci(bsW), 'ratio_per_100': float(math.exp(bw[0])), 'players': int(npl), 'player_months': int(len(cw)), 'players_with_events': int((np.bincount(pid, weights=Ow, minlength=npl) > 0).sum()),
                       'sd_of_within_player_rating_deviation': float(dev.std()), 'difference_within_minus_between_ci99': ci(np.array(bsW) - np.array(bsB))}
        # movers: first versus last month in which the player is observed
        cs = cw.sort_values(['player', 'mi']); f_ = cs.groupby('player').first(); l_ = cs.groupby('player').last(); dl = (l_.elo - f_.elo).values
        cuts = [-100, -25, 25, 100]; lab = ['<= -100', '-100 to -25', '-25 to +25', '+25 to +100', '>= +100']; kb = np.searchsorted(cuts, dl, side='right'); mv = {}
        for k in range(5):
            mk = kb == k
            if mk.sum() < 30: continue
            o0, e0, o1, e1 = f_.O.values[mk].sum(), f_.E.values[mk].sum(), l_.O.values[mk].sum(), l_.E.values[mk].sum()
            gp = (f_.index.values[mk] % np.uint64(NG)).astype(int); A = [np.bincount(gp, weights=q[mk], minlength=NG) for q in (f_.O.values.astype(float), f_.E.values, l_.O.values.astype(float), l_.E.values)]; bsr = []
            for r_ in range(NREP):
                wg = np.bincount(rng.integers(0, NG, NG), minlength=NG); s = [wg @ q for q in A]
                if min(s) > 0: bsr.append(math.log((s[2] / s[3]) / (s[0] / s[1])))
            mv[lab[k]] = {'players': int(mk.sum()), 'mean_rating_change': float(dl[mk].mean()), 'O_over_E_first': float(o0 / e0), 'O_over_E_last': float(o1 / e1), 'log_change': float(math.log((o1 / e1) / (o0 / e0))) if o0 > 0 and o1 > 0 else None, 'ci99': ci(bsr) if len(bsr) > 50 else None}
        S['movers_first_vs_last_month'] = mv
        # never resigned in the first observed month (50+ positions): share resigning at least once in the last observed month, by rating change
        z0 = (f_.O.values == 0) & (f_.n.values >= 50) & (l_.n.values >= 50); nv = {}
        for k in range(5):
            mk = z0 & (kb == k)
            if mk.sum() >= 30: nv[lab[k]] = {'players': int(mk.sum()), 'share_resigning_in_last_month': float((l_.O.values[mk] > 0).mean())}
        S['starters_among_non_resigners'] = nv
        R['speeds'][sp] = S; print(f'[within] {sp}: {S["n_positions"]:,} positions, {npl:,} players with 2+ months', file=sys.stderr, flush=True)
    json.dump(R, open(a.out + '.json', 'w'), indent=1)
    L = ['# Within-player change in the resignation hazard (exploratory)\n', R['note'], '', f"Months: {', '.join(months)}. Player-month cells with at least {a.minpos} at-risk positions. Expected resignations come from a state model without the player's own rating.", '']
    for sp, S in R['speeds'].items():
        b_, w_ = S['between'], S['within']
        L += [f'## {sp}\n', f"{S['n_positions']:,} positions, {S['n_events']:,} resignations; observed/expected by band: " + ', '.join(f'{k} {v:.2f}' for k, v in S['observed_over_expected_by_band'].items()), '',
              f"- Between players: {b_['b_per_100']:+.4f} log points per 100 rating points, 99% interval [{b_['ci99'][0]:+.4f}, {b_['ci99'][1]:+.4f}] (ratio {b_['ratio_per_100']:.3f})",
              f"- Within players: {w_['b_per_100']:+.4f}, 99% interval [{w_['ci99'][0]:+.4f}, {w_['ci99'][1]:+.4f}] (ratio {w_['ratio_per_100']:.3f}); {w_['players']:,} players, {w_['player_months']:,} player-months, SD of within-player rating deviation {w_['sd_of_within_player_rating_deviation']:.1f}",
              f"- Within minus between, 99% interval: [{w_['difference_within_minus_between_ci99'][0]:+.4f}, {w_['difference_within_minus_between_ci99'][1]:+.4f}]", '',
              '| rating change, first to last month | players | mean change | O/E first | O/E last | log change | 99% interval |', '|---|---|---|---|---|---|---|']
        for k, v in S['movers_first_vs_last_month'].items():
            L.append(f"| {k} | {v['players']:,} | {v['mean_rating_change']:+.0f} | {v['O_over_E_first']:.3f} | {v['O_over_E_last']:.3f} | " + (f"{v['log_change']:+.3f}" if v['log_change'] is not None else '-') + ' | ' + (f"[{v['ci99'][0]:+.3f}, {v['ci99'][1]:+.3f}]" if v['ci99'] else '-') + ' |')
        L += ['', 'Players who did not resign in their first month (50+ positions in both months): share resigning at least once in the last month, by rating change: ' + '; '.join(f"{k}: {v['share_resigning_in_last_month']:.3f} (n={v['players']:,})" for k, v in S['starters_among_non_resigners'].items()), '']
    open(a.out + '.md', 'w').write('\n'.join(L)); print(f'[within] wrote {a.out}.json and .md', file=sys.stderr)

def purohit(a):
    months = a.months.split(','); NI = 16   # intervals of 10 plies; the last one is open
    R = {'note': 'Exploratory, not preregistered. Standard errors are model-based and ignore clustering by player; with samples of this size they are small in any case. Source: 10% loss sample of stage A (all games, with and without server evaluation).', 'months': months, 'speeds': {}}
    fr = []
    for m in months:
        f = os.path.join(a.root, f'chess_{m}', 'losses_sample.csv.gz')
        if os.path.exists(f): fr.append(pd.read_csv(f, usecols=['speed', 'loser_elo', 'opp_elo', 'cls', 'nply']))
        else: print(f'[purohit] missing {f}', file=sys.stderr)
    d = pd.concat(fr, ignore_index=True); del fr
    def glm_time(rows, terms):
        """rows: frame with elo, diff (own minus opponent), nply, ev. Piecewise-exponential model, baseline = 10-ply intervals."""
        q = rows.assign(eb=(rows.elo // 50).astype(int), db=(rows['diff'].clip(-600, 600) // 50).astype(int), L=np.minimum(rows.nply // 10, NI - 1).astype(int)); q['rem'] = q.nply - 10 * q.L
        g = q.groupby(['eb', 'db', 'L']).agg(n=('ev', 'size'), ev=('ev', 'sum'), rem=('rem', 'sum'), elo=('elo', 'sum'), df=('diff', 'sum')).reset_index()
        cells = g.groupby(['eb', 'db']).agg(n=('n', 'sum'), elo=('elo', 'sum'), df=('df', 'sum')); cells['elo'] /= cells.n; cells['df'] /= cells.n
        key = pd.MultiIndex.from_frame(g[['eb', 'db']]); ci_ = cells.index.get_indexer(key); nc = len(cells)
        Nl = np.zeros((nc, NI)); Dl = np.zeros((nc, NI)); Rl = np.zeros((nc, NI)); Nl[ci_, g.L.values] = g.n.values; Dl[ci_, g.L.values] = g.ev.values; Rl[ci_, g.L.values] = g.rem.values
        longer = Nl[:, ::-1].cumsum(1)[:, ::-1] - Nl; expo = 10.0 * longer + Rl
        mu_e, sd_e = np.average(cells.elo, weights=cells.n), math.sqrt(np.average((cells.elo - np.average(cells.elo, weights=cells.n)) ** 2, weights=cells.n))
        sd_d = math.sqrt(np.average((cells['df'] - np.average(cells['df'], weights=cells.n)) ** 2, weights=cells.n))
        ez = np.repeat(((cells.elo.values - mu_e) / sd_e)[:, None], NI, 1).ravel(); dz = np.repeat((cells['df'].values / sd_d)[:, None], NI, 1).ravel(); iv = np.tile(np.arange(NI), nc)
        E = expo.ravel(); O = Dl.ravel(); ok = E > 0; cov = {'elo': ez, 'diff': dz, 'elo_x_diff': ez * dz}
        Z = np.column_stack([np.ones(ok.sum())] + [(iv[ok] == j).astype(float) for j in range(1, NI)] + [cov[t][ok] for t in terms]); b, V = poisson_fit(Z, O[ok], E[ok])
        out = {'n_player_games': int(len(rows)), 'events': int(rows.ev.sum()), 'sd_elo': float(sd_e), 'sd_diff': float(sd_d)}
        for j, t in enumerate(terms):
            bj = b[NI + j]; se = math.sqrt(V[NI + j, NI + j]); out[t] = {'hr_per_sd': float(math.exp(bj)), 'ci95': [float(math.exp(bj - 1.96 * se)), float(math.exp(bj + 1.96 * se))]}
            if t in ('elo', 'diff'): out[t]['hr_per_100_points'] = float(math.exp(bj * 100.0 / (sd_e if t == 'elo' else sd_d)))
        return out
    def logit(rows, terms):
        q = rows.assign(eb=(rows.elo // 50).astype(int), db=(rows['diff'].clip(-600, 600) // 50).astype(int)); g = q.groupby(['eb', 'db']).agg(n=('ev', 'size'), ev=('ev', 'sum'), elo=('elo', 'mean'), df=('diff', 'mean')).reset_index()
        sd_e = math.sqrt(np.average((g.elo - np.average(g.elo, weights=g.n)) ** 2, weights=g.n)); sd_d = math.sqrt(np.average((g.df - np.average(g.df, weights=g.n)) ** 2, weights=g.n))
        cov = {'elo': (g.elo.values - np.average(g.elo, weights=g.n)) / sd_e, 'diff': g.df.values / sd_d}; cov['elo_x_diff'] = cov['elo'] * cov['diff']
        Z = np.column_stack([np.ones(len(g))] + [cov[t] for t in terms]); b = np.zeros(Z.shape[1]); n = g.n.values.astype(float); y = g.ev.values.astype(float)
        for _ in range(50):
            pr = 1 / (1 + np.exp(-(Z @ b))); H = (Z * (n * pr * (1 - pr))[:, None]).T @ Z; st = np.linalg.solve(H, Z.T @ (y - n * pr)); b += st
            if np.abs(st).max() < 1e-10: break
        V = np.linalg.inv(H); out = {'n': int(n.sum()), 'events': int(y.sum())}
        for j, t in enumerate(terms):
            se = math.sqrt(V[j + 1, j + 1]); out[t] = {'or_per_sd': float(math.exp(b[j + 1])), 'ci95': [float(math.exp(b[j + 1] - 1.96 * se)), float(math.exp(b[j + 1] + 1.96 * se))]}
            if t in ('elo', 'diff'): out[t]['or_per_100_points'] = float(math.exp(b[j + 1] * 100.0 / (sd_e if t == 'elo' else sd_d)))
        return out
    for sp in SPEEDS:
        x = d[d.speed == sp]
        if len(x) < 5000: continue
        lo = pd.DataFrame({'elo': x.loser_elo.values, 'diff': (x.loser_elo - x.opp_elo).values, 'nply': x.nply.values, 'cls': x.cls.values, 'lost': 1})
        wi = pd.DataFrame({'elo': x.opp_elo.values, 'diff': (x.opp_elo - x.loser_elo).values, 'nply': x.nply.values, 'cls': x.cls.values, 'lost': 0})
        al = pd.concat([lo, wi], ignore_index=True); al['ev'] = ((al.lost == 1) & (al.cls == 'resign')).astype(int); S = {'losses_in_sample': int(len(x)), 'class_counts': {k: int(v) for k, v in x.cls.value_counts().items()}}
        normal = al[al.cls.isin(['resign', 'mate'])]; T3 = ['elo', 'diff', 'elo_x_diff']
        S['A_their_design_normal_games_both_players_time_axis'] = glm_time(normal, T3)
        S['A2_same_without_interaction'] = glm_time(normal, ['elo', 'diff'])
        S['A3_same_own_rating_only'] = glm_time(normal, ['elo'])
        S['B_all_decisive_games_both_players_time_axis'] = glm_time(al, T3)
        S['C_losers_only_normal_time_axis'] = glm_time(normal[normal.lost == 1], T3)
        S['D_losers_only_normal_no_time_axis_logit'] = logit(normal[normal.lost == 1], T3)
        S['E_losers_only_all_decisive_no_time_axis_logit'] = logit(al[al.lost == 1], T3)
        S['F_both_players_normal_no_time_axis_logit'] = logit(normal, T3)
        # decomposition by the loser's own rating band
        lo['b'] = band(lo.elo.values); nb = normal[normal.lost == 0].assign(b=lambda q: band(q.elo.values)); dec = {}
        for b in range(4):
            q = lo[lo.b == b]; qn = q[q.cls.isin(['resign', 'mate'])]; bo = normal.assign(b=band(normal.elo.values)); bo = bo[bo.b == b]
            if len(qn) < 100: continue
            dec[BL[b]] = {'losses': int(len(q)), 'share_resign_of_all_losses': float((q.cls == 'resign').mean()), 'share_time_of_all_losses': float((q.cls == 'time').mean()), 'share_mate_of_all_losses': float((q.cls == 'mate').mean()),
                          'share_resign_of_normal_losses': float((qn.cls == 'resign').mean()), 'share_lost_of_normal_games': float(bo.lost.mean()), 'mean_plies_normal_games': float(bo.nply.mean()),
                          'mean_plies_resigned_games': float(qn[qn.cls == 'resign'].nply.mean()), 'resignations_per_1000_plies_normal_games': float(1000.0 * bo.ev.sum() / bo.nply.sum())}
        S['by_own_rating_band'] = dec; R['speeds'][sp] = S; print(f'[purohit] {sp}: {len(x):,} losses', file=sys.stderr, flush=True)
    json.dump(R, open(a.out + '.json', 'w'), indent=1)
    L = ['# Game-level comparison with Purohit and Srivastava (2026) (exploratory)\n', R['note'], '', 'Rating terms are standardised; "diff" is own rating minus the opponent\'s. HR below 1 for "elo" means a lower hazard of resigning for higher-rated players.', '']
    for sp, S in R['speeds'].items():
        L += [f'## {sp}\n', f"Losses in the sample: {S['losses_in_sample']:,} ({', '.join(f'{k} {v:,}' for k, v in S['class_counts'].items())})", '', '| design | n | events | own rating (per SD) | per 100 points | rating difference (per SD) | interaction |', '|---|---|---|---|---|---|---|']
        for k in [q for q in S if q[0] in 'ABCDEF' and q[1] in '_23']:
            v = S[k]; hr = 'hr_per_sd' if 'hr_per_sd' in v['elo'] else 'or_per_sd'; p100 = v['elo'].get('hr_per_100_points', v['elo'].get('or_per_100_points'))
            cell = lambda t: f"{v[t][hr]:.3f} [{v[t]['ci95'][0]:.3f}, {v[t]['ci95'][1]:.3f}]" if t in v else '-'
            L.append(f"| {k} | {v.get('n_player_games', v.get('n')):,} | {v['events']:,} | {cell('elo')} | {p100:.3f} | {cell('diff')} | {cell('elo_x_diff')} |")
        L += ['', '| own rating | losses | resign / all losses | time / all losses | mate / all losses | resign / Normal losses | lost / Normal games | mean plies, Normal games | mean plies, resigned | resignations per 1000 plies |', '|---|---|---|---|---|---|---|---|---|---|']
        for b, v in S['by_own_rating_band'].items():
            L.append(f"| {b} | {v['losses']:,} | {v['share_resign_of_all_losses']:.3f} | {v['share_time_of_all_losses']:.3f} | {v['share_mate_of_all_losses']:.3f} | {v['share_resign_of_normal_losses']:.3f} | {v['share_lost_of_normal_games']:.3f} | {v['mean_plies_normal_games']:.1f} | {v['mean_plies_resigned_games']:.1f} | {v['resignations_per_1000_plies_normal_games']:.2f} |")
        L.append('')
    open(a.out + '.md', 'w').write('\n'.join(L)); print(f'[purohit] wrote {a.out}.json and .md', file=sys.stderr)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--root', default='03_work'); ap.add_argument('--months', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--within', action='store_true'); ap.add_argument('--purohit', action='store_true'); ap.add_argument('--minpos', type=int, default=20)
    a = ap.parse_args()
    within(a) if a.within else purohit(a)
