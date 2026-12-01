# v2 pilot checks of D24 (exploratory)

## 03_work/chess_2026-06

### blitz

(a) mean of (score - V) by decile of the opponent S_pre, positions played on (max |mean| over deciles by band):
- V_own: <1200 0.0497, 1200-1599 0.0564, 1600-1999 0.0497, 2000+ 0.0415
- V_plus: <1200 0.0168, 1200-1599 0.0128, 1600-1999 0.0086, 2000+ 0.0133

(b) stake model K4: V_own: So_pre +0.074 (z +5.5), S_pre -0.188 (z -15.5), OR 1.29 [1.24, 1.34]; V_plus: So_pre -0.170 (z -12.6), S_pre +0.085 (z +6.5), OR 1.25 [1.20, 1.29]
V only: V_own: OR 1.44 [1.41, 1.48]; V_plus: OR 1.47 [1.43, 1.50]

(c) share of resignations at own turn by band 0.859, 0.882, 0.907, 0.930; share of positions 0.488, 0.493, 0.494, 0.495
- own_turn: logit OR 1.59 [1.55, 1.63], MH by V_own deciles 1.521 [1.481, 1.553], raw 1.699
- opponent_turn: logit OR 0.73 [0.69, 0.77], MH by V_own deciles 0.715 [0.683, 0.749], raw 0.802

### rapid

(a) mean of (score - V) by decile of the opponent S_pre, positions played on (max |mean| over deciles by band):
- V_own: <1200 0.0502, 1200-1599 0.0406, 1600-1999 0.0500, 2000+ 0.0465
- V_plus: <1200 0.0122, 1200-1599 0.0078, 1600-1999 0.0083, 2000+ 0.0135

(b) stake model K4: V_own: So_pre +0.052 (z +4.8), S_pre -0.142 (z -14.7), OR 1.54 [1.48, 1.61]; V_plus: So_pre -0.109 (z -9.8), S_pre -0.003 (z -0.3), OR 1.53 [1.46, 1.60]
V only: V_own: OR 1.79 [1.73, 1.84]; V_plus: OR 1.77 [1.72, 1.82]

(c) share of resignations at own turn by band 0.823, 0.856, 0.877, 0.901; share of positions 0.491, 0.495, 0.496, 0.496
- own_turn: logit OR 1.97 [1.91, 2.03], MH by V_own deciles 1.912 [1.862, 1.962], raw 2.087
- opponent_turn: logit OR 1.03 [0.96, 1.09], MH by V_own deciles 1.020 [0.961, 1.083], raw 1.090

## 03_work/chess_2026-07

### blitz

(a) mean of (score - V) by decile of the opponent S_pre, positions played on (max |mean| over deciles by band):
- V_own: <1200 0.0583, 1200-1599 0.0569, 1600-1999 0.0512, 2000+ 0.0438
- V_plus: <1200 0.0159, 1200-1599 0.0138, 1600-1999 0.0078, 2000+ 0.0098

(b) stake model K4: V_own: So_pre +0.069 (z +6.6), S_pre -0.204 (z -21.4), OR 1.30 [1.26, 1.34]; V_plus: So_pre -0.181 (z -16.8), S_pre +0.051 (z +4.9), OR 1.20 [1.17, 1.24]
V only: V_own: OR 1.43 [1.40, 1.47]; V_plus: OR 1.48 [1.45, 1.52]

(c) share of resignations at own turn by band 0.859, 0.884, 0.904, 0.929; share of positions 0.490, 0.494, 0.495, 0.496
- own_turn: logit OR 1.56 [1.53, 1.61], MH by V_own deciles 1.506 [1.477, 1.538], raw 1.670
- opponent_turn: logit OR 0.73 [0.70, 0.78], MH by V_own deciles 0.718 [0.684, 0.755], raw 0.798

### rapid

(a) mean of (score - V) by decile of the opponent S_pre, positions played on (max |mean| over deciles by band):
- V_own: <1200 0.0548, 1200-1599 0.0428, 1600-1999 0.0447, 2000+ 0.0370
- V_plus: <1200 0.0133, 1200-1599 0.0081, 1600-1999 0.0052, 2000+ 0.0206

(b) stake model K4: V_own: So_pre +0.055 (z +6.2), S_pre -0.144 (z -18.7), OR 1.57 [1.51, 1.63]; V_plus: So_pre -0.083 (z -9.2), S_pre -0.016 (z -2.0), OR 1.54 [1.49, 1.60]
V only: V_own: OR 1.72 [1.67, 1.77]; V_plus: OR 1.72 [1.67, 1.77]

(c) share of resignations at own turn by band 0.820, 0.852, 0.880, 0.904; share of positions 0.492, 0.497, 0.497, 0.498
- own_turn: logit OR 1.92 [1.86, 1.98], MH by V_own deciles 1.866 [1.815, 1.911], raw 2.043
- opponent_turn: logit OR 0.94 [0.88, 1.00], MH by V_own deciles 0.942 [0.877, 1.001], raw 1.012

## 03_work/chess_2026-08

### blitz

(a) mean of (score - V) by decile of the opponent S_pre, positions played on (max |mean| over deciles by band):
- V_own: <1200 0.0436, 1200-1599 0.0511, 1600-1999 0.0515, 2000+ 0.0506
- V_plus: <1200 0.0179, 1200-1599 0.0116, 1600-1999 0.0085, 2000+ 0.0154

(b) stake model K4: V_own: So_pre +0.056 (z +5.3), S_pre -0.203 (z -22.2), OR 1.36 [1.31, 1.40]; V_plus: So_pre -0.204 (z -18.8), S_pre +0.071 (z +7.2), OR 1.30 [1.26, 1.34]
V only: V_own: OR 1.47 [1.43, 1.50]; V_plus: OR 1.51 [1.48, 1.55]

(c) share of resignations at own turn by band 0.858, 0.884, 0.907, 0.931; share of positions 0.490, 0.494, 0.496, 0.496
- own_turn: logit OR 1.62 [1.58, 1.66], MH by V_own deciles 1.558 [1.522, 1.600], raw 1.716
- opponent_turn: logit OR 0.73 [0.69, 0.77], MH by V_own deciles 0.704 [0.676, 0.740], raw 0.789

### rapid

(a) mean of (score - V) by decile of the opponent S_pre, positions played on (max |mean| over deciles by band):
- V_own: <1200 0.0470, 1200-1599 0.0459, 1600-1999 0.0447, 2000+ 0.0336
- V_plus: <1200 0.0090, 1200-1599 0.0053, 1600-1999 0.0074, 2000+ 0.0175

(b) stake model K4: V_own: So_pre +0.055 (z +6.6), S_pre -0.143 (z -18.8), OR 1.55 [1.50, 1.61]; V_plus: So_pre -0.105 (z -12.2), S_pre -0.005 (z -0.6), OR 1.52 [1.47, 1.57]
V only: V_own: OR 1.70 [1.65, 1.75]; V_plus: OR 1.70 [1.65, 1.74]

(c) share of resignations at own turn by band 0.824, 0.855, 0.880, 0.904; share of positions 0.489, 0.493, 0.498, 0.497
- own_turn: logit OR 1.89 [1.84, 1.95], MH by V_own deciles 1.849 [1.808, 1.893], raw 2.004
- opponent_turn: logit OR 0.96 [0.90, 1.02], MH by V_own deciles 0.962 [0.903, 1.023], raw 1.034

## 03_work/chess_2026-09

### blitz

(a) mean of (score - V) by decile of the opponent S_pre, positions played on (max |mean| over deciles by band):
- V_own: <1200 0.0510, 1200-1599 0.0554, 1600-1999 0.0525, 2000+ 0.0409
- V_plus: <1200 0.0186, 1200-1599 0.0143, 1600-1999 0.0119, 2000+ 0.0107

(b) stake model K4: V_own: So_pre +0.070 (z +6.2), S_pre -0.189 (z -19.6), OR 1.35 [1.30, 1.39]; V_plus: So_pre -0.177 (z -15.6), S_pre +0.063 (z +6.2), OR 1.29 [1.25, 1.33]
V only: V_own: OR 1.47 [1.43, 1.50]; V_plus: OR 1.52 [1.48, 1.56]

(c) share of resignations at own turn by band 0.863, 0.885, 0.905, 0.931; share of positions 0.491, 0.494, 0.494, 0.496
- own_turn: logit OR 1.60 [1.56, 1.64], MH by V_own deciles 1.539 [1.506, 1.573], raw 1.674
- opponent_turn: logit OR 0.75 [0.71, 0.80], MH by V_own deciles 0.734 [0.701, 0.773], raw 0.798

### rapid

(a) mean of (score - V) by decile of the opponent S_pre, positions played on (max |mean| over deciles by band):
- V_own: <1200 0.0625, 1200-1599 0.0523, 1600-1999 0.0465, 2000+ 0.0398
- V_plus: <1200 0.0092, 1200-1599 0.0061, 1600-1999 0.0106, 2000+ 0.0161

(b) stake model K4: V_own: So_pre +0.073 (z +8.1), S_pre -0.146 (z -18.7), OR 1.60 [1.54, 1.66]; V_plus: So_pre -0.079 (z -8.5), S_pre -0.017 (z -2.1), OR 1.56 [1.50, 1.62]
V only: V_own: OR 1.75 [1.70, 1.80]; V_plus: OR 1.74 [1.69, 1.79]

(c) share of resignations at own turn by band 0.820, 0.853, 0.882, 0.902; share of positions 0.491, 0.495, 0.500, 0.501
- own_turn: logit OR 1.94 [1.88, 2.00], MH by V_own deciles 1.869 [1.820, 1.925], raw 1.982
- opponent_turn: logit OR 0.97 [0.91, 1.03], MH by V_own deciles 0.959 [0.919, 1.011], raw 1.017

## (d) Individual propensity log(O/E) by band, without and with log(1 + losses) (players with E of at least 2); coefficients relative to <1200

| speed | month | n | 1200-1599 | 1600-1999 | 2000+ | with activity: 1200-1599 | 1600-1999 | 2000+ | log losses |
|---|---|---|---|---|---|---|---|---|---|
| blitz | b67_2026-06.json | 21,586 | +0.411 (0.022) | +0.682 (0.021) | +0.950 (0.022) | +0.292 (0.021) | +0.475 (0.020) | +0.793 (0.021) | +0.305 (0.005) |
| blitz | b67_2026-07.json | 21,405 | +0.461 (0.022) | +0.698 (0.021) | +0.981 (0.022) | +0.346 (0.021) | +0.502 (0.021) | +0.851 (0.022) | +0.290 (0.006) |
| blitz | b67_2026-08.json | 21,967 | +0.447 (0.023) | +0.696 (0.021) | +0.994 (0.022) | +0.331 (0.021) | +0.495 (0.021) | +0.861 (0.022) | +0.293 (0.005) |
| blitz | b67_2026-09.json | 21,207 | +0.418 (0.022) | +0.689 (0.021) | +0.973 (0.023) | +0.297 (0.021) | +0.477 (0.021) | +0.824 (0.022) | +0.299 (0.006) |
| rapid | b67_2026-06.json | 16,859 | +0.461 (0.022) | +0.832 (0.022) | +0.930 (0.029) | +0.425 (0.020) | +0.716 (0.020) | +1.008 (0.026) | +0.428 (0.006) |
| rapid | b67_2026-07.json | 16,943 | +0.472 (0.022) | +0.843 (0.022) | +0.974 (0.029) | +0.432 (0.020) | +0.717 (0.020) | +1.043 (0.026) | +0.425 (0.006) |
| rapid | b67_2026-08.json | 17,996 | +0.454 (0.021) | +0.826 (0.021) | +0.918 (0.028) | +0.406 (0.020) | +0.694 (0.020) | +0.987 (0.026) | +0.409 (0.006) |
| rapid | b67_2026-09.json | 16,983 | +0.476 (0.022) | +0.853 (0.021) | +0.960 (0.028) | +0.408 (0.020) | +0.712 (0.020) | +0.994 (0.026) | +0.404 (0.006) |

## (e) Change of log(O/E) from month t to t+1 (players with E of at least 2 in both months), least squares with robust standard errors

| speed | months | n | log losses in t | change of log losses |
|---|---|---|---|---|
| blitz | b67_2026-06.json to b67_2026-07.json | 11,044 | -0.014 (z -1.7) | +0.104 (z +8.2) |
| blitz | b67_2026-07.json to b67_2026-08.json | 11,320 | -0.002 (z -0.2) | +0.115 (z +9.0) |
| blitz | b67_2026-08.json to b67_2026-09.json | 11,059 | -0.006 (z -0.7) | +0.107 (z +8.1) |
| rapid | b67_2026-06.json to b67_2026-07.json | 7,773 | -0.007 (z -0.7) | +0.153 (z +9.8) |
| rapid | b67_2026-07.json to b67_2026-08.json | 8,255 | -0.015 (z -1.7) | +0.119 (z +8.4) |
| rapid | b67_2026-08.json to b67_2026-09.json | 8,172 | -0.009 (z -1.0) | +0.145 (z +10.0) |
