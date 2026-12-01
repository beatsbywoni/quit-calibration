import json
R = json.load(open('/tmp/w/ec/ec_tables.json'))['speeds']; M = json.load(open('/tmp/w/ec/ec_months.json'))
C = {m: json.load(open(f'/tmp/w/c4r/c4_2026-{m}.json'))['speeds'] for m in ('06', '07', '08', '09')}
BL = ['<1200', '1200-1599', '1600-1999', '2000+']; BN = ['under 1200', '1200--1599', '1600--1999', '2000+']; lab = ['June', 'July', 'August', 'September']; ms = R['blitz']['months_used']
def f(c): return f"{c['est']:.2f} [{c['ci99'][0]:.2f}, {c['ci99'][1]:.2f}]"
tk = open('/mnt/user-data/uploads/quit-calibration/08_manuscript/v1.0_submission/tab_k.tex').read()
tk = tk.replace('\\begin{table}[!ht]', '\\begin{table}[H]').replace('\\label{tab:k}', '\\label{tab:S1}').replace('$V$ is the continuation value $V_U$.', 'The value $V$ comes from the registered model, which is of the same type as $V_{\\mathrm{nr}}$ in the article.')
L = [r'''\documentclass[11pt,a4paper]{article}
\usepackage[T1]{fontenc}\usepackage{mathptmx}\renewcommand{\ttdefault}{pcr}\usepackage[margin=2.5cm]{geometry}\usepackage{booktabs}\usepackage{graphicx}\usepackage{amsmath}\usepackage[hidelinks]{hyperref}\urlstyle{same}\usepackage{float}\usepackage{caption}\captionsetup{font=small,labelfont=bf}
\renewcommand{\thetable}{S\arabic{table}}\renewcommand{\thesection}{S\arabic{section}}
\title{\large\bfseries Supplemental material for ``Who resigns, and when? Rating, expected score and individual consistency in online chess resignation''}\author{}\date{}
\begin{document}\maketitle\vspace{-1.2cm}
\section{Models of the expected score}
Both models are gradient-boosted regression trees (\texttt{HistGradientBoostingRegressor}, scikit-learn 1.9.1) with squared-error loss, at most 150 iterations, learning rate 0.1, at most 63 leaves per tree, at least 200 positions per leaf, an L2 penalty of 1.0 and a fixed random seed. Early stopping was left at the library default, which holds out 10\% of the training positions for validation when there are more than 10,000 of them. Models were fitted separately for each month and time control. Positions were assigned to five folds by game; each fold was scored by a model trained on at most 1.2 million positions drawn at random from the other four folds. Predictions were clipped to the unit interval.

Features: engine evaluation in centipawns from the player's point of view; an indicator of a forced mate against the player and its distance in moves; the player's rating; the rating difference; the seconds on both clocks; both clocks as shares of the starting time; increment; starting time; ply; side to move; material of both sides; change in evaluation over the last two plies; number of consecutive positions the player had already spent at $-1.00$ or worse; for each player, the rating points at stake as estimated from the rating changes in that player's earlier games of the month and the preceding month, with an indicator for players without earlier games.

$V_{\mathrm{all}}$ was trained on all positions that were played on, with the final score of the game as target. $V_{\mathrm{nr}}$ used the same features and settings and was trained only on positions from games that the player did not lose by resignation.

\section{Calibration}
Table~\ref{tab:S2} gives, for positions in the risk set that were played on, the largest absolute difference between the mean final score and the mean of $V_{\mathrm{all}}$ over deciles of the prediction, by rating band and month.
\begin{table}[H]\centering\small\caption{Largest absolute calibration residual of $V_{\mathrm{all}}$ over deciles of the prediction within the risk set.}\label{tab:S2}
\begin{tabular}{llcccc}\toprule & Rating & ''' + ' & '.join(lab) + r' \\ \midrule']
for sp in ('blitz', 'rapid'):
    for i, b in enumerate(BL):
        L.append((sp.capitalize() if i == 0 else '') + f' & {BN[i]} & ' + ' & '.join(f"{max(abs(d[1]) for d in C[m][sp]['ON3_risk_set'][b]['deciles']):.4f}" for m in C) + r' \\')
    if sp == 'blitz': L.append(r'\addlinespace')
L += [r'\bottomrule\end{tabular}\end{table}', '', r'\section{Registered tests}',
      r'The second registration (\url{https://doi.org/10.5281/zenodo.24356141}) fixed six hypotheses, their criteria and the analysis code before the games of July and August 2026 were downloaded. Table~\ref{tab:S1} reproduces the registered results. All six hypotheses met their criteria in both months and in every time control listed. K1 is the test referred to in Section 4.4 of the article; K2 to K6 concern questions that the article does not pursue (K2: whether the hazard falls less steeply with $V$ in the top band; K3: the odds of resigning in a position at a lower against a higher $V$ within the same player; K4: the share of resignations made in the upper half of $V$; K5: the share of players with at least 100 positions and no resignation; K6: the association of the hazard with the clock of the opponent). This is specification R of the article. The registered analysis used positions at $-3.00$ or worse with either side to move and compared fitted hazards at fixed values; the article uses a later specification, described in its Section 3.', '', tk, '',
      r'\section{Monthly estimates}', r'Tables~\ref{tab:S3} and \ref{tab:S4} give the estimates of Table 5 of the article for each month.']
P = ['1200-1599 vs <1200', '1600-1999 vs 1200-1599', '2000+ vs 1600-1999', '2000+ vs 1200-1599']; PN = ['1200--1599 vs.\\ under 1200', '1600--1999 vs.\\ 1200--1599', '2000+ vs.\\ 1600--1999', '2000+ vs.\\ 1200--1599']
for tab, title, rows in (('S3', 'Risk ratios between rating bands by month', [(pn, lambda sp, v, m, p=p: R[sp]['band_pairs'][v][p]['monthly'][m]) for p, pn in zip(P, PN)]),
                         ('S4', 'Risk ratios of players rated 2000 and above against players rated under 1200, by quarter of the estimated expected score and month', [(f'Q{q + 1}', lambda sp, v, m, q=q: R[sp]['strata'][v]['2000+ vs <1200']['by_quarter_monthly'][m][q]) for q in range(4)])):
    L += [r'\begin{table}[H]\centering\footnotesize\caption{' + title + r'. Mantel-Haenszel risk ratios with 99\% player-group bootstrap intervals.}\label{tab:' + tab + r'}', r'\resizebox{\linewidth}{!}{\begin{tabular}{lllcccc}\toprule & Strata & & ' + ' & '.join(lab) + r' \\ \midrule']
    for sp in ('blitz', 'rapid'):
        for v, vn in (('Vplus_K20', '$V_{\\mathrm{all}}$'), ('VUplus_K20_sameRisk', '$V_{\\mathrm{nr}}$')):
            for i, (nm, g) in enumerate(rows):
                L.append((sp.capitalize() if (i == 0 and v == 'Vplus_K20') else '') + ' & ' + (vn if i == 0 else '') + f' & {nm} & ' + ' & '.join(f(g(sp, v, m)) for m in ms) + r' \\')
        if sp == 'blitz': L.append(r'\addlinespace')
    L += [r'\bottomrule\end{tabular}}\end{table}', '']
L += [r'\section{Estimates over the separately fitted months}', r'Table~\ref{tab:S5} summarises the four months, for which all models were fitted separately: geometric mean of the monthly ratios with a 99\% interval from the $t$ distribution with three degrees of freedom. The last column is the ratio of the standard deviation of the monthly log ratios to the mean bootstrap standard deviation within a month.',
      r'\begin{table}[H]\centering\footnotesize\caption{Estimates over the four separately fitted months.}\label{tab:S5}', r'\begin{tabular}{lllcc}\toprule & Quantity & Strata & Estimate [99\% interval] & SD ratio \\ \midrule']
Q = [('top_bottom', '2000+ vs.\\ under 1200')] + list(zip(P, PN)) + [(f'Q{q + 1} 2000+ vs <1200', f'Q{q + 1}, 2000+ vs.\\ under 1200') for q in range(4)]
for sp in ('blitz', 'rapid'):
    first = True
    for k, kn in Q:
        for v, vn in (('Vplus_K20', '$V_{\\mathrm{all}}$'), ('VUplus_K20_sameRisk', '$V_{\\mathrm{nr}}$')):
            c = M[sp][f'{k}|{v}']; L.append((sp.capitalize() if first else '') + f" & {kn if v == 'Vplus_K20' else ''} & {vn} & {c['gm']:.2f} [{c['ci99'][0]:.2f}, {c['ci99'][1]:.2f}] & {c['sd_ratio']:.1f} " + r'\\'); first = False
    if sp == 'blitz': L.append(r'\addlinespace')
L += [r'\bottomrule\end{tabular}\end{table}', '', r'The months share many players and are not independent samples, so the interval is a sensitivity check and not a confidence interval with guaranteed coverage. Where the ratio of standard deviations is below 1, the monthly estimates differ less than the bootstrap within a month would lead one to expect, and the interval is narrower than the bootstrap interval; where it is well above 1 (2.6 for the main ratio under $V_{\mathrm{all}}$ in blitz), the monthly estimates differ by more than sampling within a month explains.', '', r'\section{Resignation by engine evaluation, by month}', r'Table~\ref{tab:Sdesc} gives, for each month, quantities corresponding to Tables 2 and 3 of the article. The evaluations at which players resigned became more extreme from June to September in all rating bands, and the risk of resigning at a given moderate evaluation fell, while the risk in positions below $-12$ or with a forced mate and the differences between rating bands stayed the same. The largest change was between July and August. The cause is not known from the data; a change in the engine or the settings behind the stored evaluations would produce this pattern, as would a change in which games were analysed.', open('tab_S7.tex').read().replace('tab:S7', 'tab:Sdesc'), '', '']

BLs = [('<1200', 'under 1200'), ('1200-1599', '1200--1599'), ('1600-1999', '1600--1999'), ('2000+', '2000+')]
L += [r'\section{Risk of resigning by rating band and expected score}', r'Table~\ref{tab:S8} gives the resignations per at-risk position by rating band and by quarter of the at-risk positions ordered on $V_{\mathrm{all}}$ (four months pooled). These are the reference values referred to in the Discussion of the article. They apply to positions scored with the same model.',
      r'\begin{table}[H]\centering\footnotesize\caption{Resignations per at-risk position (player to move, $V_{\mathrm{all}}\leq 0.20$) by rating band and quarter of $V_{\mathrm{all}}$, from the lowest (Q1) to the highest (Q4), with the positions and resignations of each band in the risk set.}\label{tab:S8}', r'\begin{tabular}{llrrcccc}\toprule & Rating & Positions & Resignations & Q1 & Q2 & Q3 & Q4 \\ \midrule']
for sp in ('blitz', 'rapid'):
    for i, (k, nm) in enumerate(BLs):
        L.append((sp.capitalize() if i == 0 else '') + f" & {nm} & {R[sp]['counts']['positions'][k]:,} & {int(round(R[sp]['counts']['resignations'][k])):,} & " + ' & '.join(f'{x:.3f}' for x in R[sp]['risk_by_band_quarter'][k]) + r' \\')
    if sp == 'blitz': L.append(r'\addlinespace')
L += [r'\bottomrule\end{tabular}\end{table}', '', r"""\section{Results from specifications R and B cited in the article}
Table~\ref{tab:S9} lists the results that the article cites from the registered specification (R) and from the intermediate specification (B), with the names of the result files, which are available from the author. They are exploratory unless marked as registered.
\begin{table}[H]\centering\footnotesize\caption{Results from earlier specifications cited in the article.}\label{tab:S9}
\begin{tabular}{p{1.0cm}p{1.1cm}p{7.3cm}p{4.2cm}}\toprule
Section & Spec. & Result & File \\ \midrule
3.5 & R & Bootstrap with the models refitted in each of 200 replications, July and August: standard deviations 1.2 to 1.9 times those of the conditional bootstrap; smallest lower bound of K1 1.62 (blitz, July, $V=0.05$, normal interval). & \texttt{fullboot\_2026-07.md}, \texttt{fullboot\_2026-08.md} \\
4.3 & B & Risk ratio, top against bottom band, positions at $-3.00$ or worse, either side to move: 2.5 to 2.6 (blitz) and 3.0 to 3.2 (rapid) within strata of the evaluation; 1.4 and 1.7 to 1.8 within strata of the first version of $V_{\mathrm{all}}$. & \texttt{v2/b12\_summary.md} \\
4.4 & R & Registered test K1 (Table~\ref{tab:S1}); registered. & \texttt{chess\_2026-07.md}, \texttt{chess\_2026-08.md} \\
4.6 & B & Between-player and within-player slopes of the logarithm of observed over expected resignations on rating, player-months with at least 20 positions; 99\% intervals. & \texttt{followup\_within.md} \\
4.7 & all games & Endings, game lengths and resignations per 1,000 plies by rating band; hazard ratios per standard deviation of rating in the design of Purohit and Srivastava (2026). 10\% sample of all rated games, June to September. & \texttt{followup\_purohit.md} \\
5 & R & Reweighting to the composition of all games: K1 at $V=0.05$ and 0.40, July and August, 1.56 to 1.69 (blitz) and 2.17 to 2.30 (rapid), against 1.71 to 1.98 and 2.21 to 2.39 unweighted. & \texttt{postreview4\_2026-07.md}, \texttt{postreview4\_2026-08.md} \\
5 & R & Losses on time with at least a quarter of the starting time left classed as abandoned: 2.1\% to 3.0\% of lost games with an at-risk position in the bottom band and 0.9\% to 1.2\% in the top band (blitz and rapid); with these counted as events, K1 at $V=0.05$ was 1.65 and 1.73 (blitz) and 2.19 and 2.11 (rapid), against 1.71, 1.79, 2.31 and 2.21. & \texttt{postreview4\_2026-07.md}, \texttt{postreview4\_2026-08.md} \\
3.2 & all games & Check of the classification of endings against the status shown by the server, 1,000 games per class and month; 44 to 62 of 1,000 games lost on time had the status given when a player leaves the game. & \texttt{termination\_validation*.md} \\
\bottomrule\end{tabular}\end{table}
\end{document}"""]

open('supplement.tex', 'w').write('\n'.join(L))
