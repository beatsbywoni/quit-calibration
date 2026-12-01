# v2 pilot C4 and C2 (exploratory, D26)

Bootstrap over 40 player groups, 1000 replications. Ratio = Mantel-Haenszel risk ratio of the top (2000+) to the bottom (<1200) band, positions with the player to move and V_own+ 0.20 or lower unless stated.

## blitz

### H1 by month (risk ratio; odds ratio in the last column for 20 strata of V_own+)

| month | Vown_K10_D24 | Vplus_K10 | Vplus_K20 | Vplus_K50 | VUplus_K20_sameRisk | VUplus_K20_VUrisk | Vplus_K20_thr10 | Vplus_K20_thr30 | Vplus_K20_bothTurns | OR, 20 strata |
|---|---|---|---|---|---|---|---|---|---|---|
| c4_2026-06 | 1.521 [1.471, 1.567] | 1.617 [1.567, 1.668] | 1.616 [1.566, 1.666] | 1.615 [1.566, 1.666] | 2.080 [2.012, 2.152] | 2.120 [2.053, 2.191] | 1.787 [1.733, 1.841] | 1.522 [1.478, 1.574] | 1.505 [1.466, 1.547] | 1.657 [1.603, 1.712] |
| c4_2026-07 | 1.506 [1.462, 1.551] | 1.697 [1.645, 1.751] | 1.696 [1.644, 1.750] | 1.696 [1.644, 1.750] | 2.088 [2.021, 2.157] | 2.105 [2.034, 2.180] | 1.844 [1.782, 1.912] | 1.605 [1.562, 1.653] | 1.580 [1.536, 1.628] | 1.744 [1.688, 1.801] |
| c4_2026-08 | 1.558 [1.507, 1.612] | 1.716 [1.660, 1.777] | 1.715 [1.659, 1.776] | 1.714 [1.659, 1.774] | 2.127 [2.061, 2.202] | 2.151 [2.076, 2.240] | 1.867 [1.792, 1.945] | 1.619 [1.569, 1.675] | 1.586 [1.538, 1.641] | 1.765 [1.705, 1.831] |
| c4_2026-09 | 1.539 [1.497, 1.583] | 1.736 [1.687, 1.779] | 1.735 [1.687, 1.778] | 1.735 [1.687, 1.778] | 2.113 [2.049, 2.170] | 2.157 [2.088, 2.218] | 1.881 [1.817, 1.936] | 1.651 [1.609, 1.689] | 1.620 [1.575, 1.658] | 1.785 [1.733, 1.832] |

Bands against <1200 (20 strata): c4_2026-06: 1200-1599 1.375, 1600-1999 1.512, 2000+ 1.616; c4_2026-07: 1200-1599 1.433, 1600-1999 1.578, 2000+ 1.696; c4_2026-08: 1200-1599 1.422, 1600-1999 1.560, 2000+ 1.715; c4_2026-09: 1200-1599 1.425, 1600-1999 1.586, 2000+ 1.735

### Size of ratio a calibration error of the top band could produce (ratio as analysed / ratio with the top band's V_own+ shifted)

| month | shift -0.01 | shift -0.02 | shift +0.01 | shift +0.02 |
|---|---|---|---|---|
| c4_2026-06 | 1.122 | 1.247 | 0.922 | 0.875 |
| c4_2026-07 | 1.124 | 1.238 | 0.956 | 0.883 |
| c4_2026-08 | 1.132 | 1.254 | 0.950 | 0.869 |
| c4_2026-09 | 1.124 | 1.242 | 0.958 | 0.886 |

### Two consecutive months pooled (strata = month x stratum), precision and power

| months | model | ratio [99%] | SE of log | power and equivalence |
|---|---|---|---|---|
| c4_2026-06 + c4_2026-07 | Vplus_K20 | 1.656 [1.616, 1.695] | 0.0092 | P(lower 99% > 1.10 | true 1.15) 0.989; P(lower 99% > 1.10 | true 1.20) 1.000; P(lower 99% > 1.10 | true 1.30) 1.000; P(lower 99% > 1.10 | true 1.50) 1.000; P(99% interval inside 0.909 to 1.10 | true 1.00) 1.000 |
| c4_2026-06 + c4_2026-07 | VUplus_K20_sameRisk | 2.084 [2.028, 2.137] | 0.0098 | P(lower 99% > 1.10 | true 1.15) 0.974; P(lower 99% > 1.10 | true 1.20) 1.000; P(lower 99% > 1.10 | true 1.30) 1.000; P(lower 99% > 1.10 | true 1.50) 1.000; P(99% interval inside 0.909 to 1.10 | true 1.00) 1.000 |
| c4_2026-06 + c4_2026-07 | VUplus_K20_VUrisk | 2.113 [2.060, 2.166] | 0.0105 | P(lower 99% > 1.10 | true 1.15) 0.952; P(lower 99% > 1.10 | true 1.20) 1.000; P(lower 99% > 1.10 | true 1.30) 1.000; P(lower 99% > 1.10 | true 1.50) 1.000; P(99% interval inside 0.909 to 1.10 | true 1.00) 1.000 |
| c4_2026-07 + c4_2026-08 | Vplus_K20 | 1.706 [1.663, 1.747] | 0.0100 | P(lower 99% > 1.10 | true 1.15) 0.969; P(lower 99% > 1.10 | true 1.20) 1.000; P(lower 99% > 1.10 | true 1.30) 1.000; P(lower 99% > 1.10 | true 1.50) 1.000; P(99% interval inside 0.909 to 1.10 | true 1.00) 1.000 |
| c4_2026-07 + c4_2026-08 | VUplus_K20_sameRisk | 2.108 [2.056, 2.162] | 0.0100 | P(lower 99% > 1.10 | true 1.15) 0.969; P(lower 99% > 1.10 | true 1.20) 1.000; P(lower 99% > 1.10 | true 1.30) 1.000; P(lower 99% > 1.10 | true 1.50) 1.000; P(99% interval inside 0.909 to 1.10 | true 1.00) 1.000 |
| c4_2026-07 + c4_2026-08 | VUplus_K20_VUrisk | 2.128 [2.073, 2.187] | 0.0111 | P(lower 99% > 1.10 | true 1.15) 0.921; P(lower 99% > 1.10 | true 1.20) 1.000; P(lower 99% > 1.10 | true 1.30) 1.000; P(lower 99% > 1.10 | true 1.50) 1.000; P(99% interval inside 0.909 to 1.10 | true 1.00) 1.000 |
| c4_2026-08 + c4_2026-09 | Vplus_K20 | 1.725 [1.690, 1.763] | 0.0084 | P(lower 99% > 1.10 | true 1.15) 0.997; P(lower 99% > 1.10 | true 1.20) 1.000; P(lower 99% > 1.10 | true 1.30) 1.000; P(lower 99% > 1.10 | true 1.50) 1.000; P(99% interval inside 0.909 to 1.10 | true 1.00) 1.000 |
| c4_2026-08 + c4_2026-09 | VUplus_K20_sameRisk | 2.120 [2.078, 2.168] | 0.0084 | P(lower 99% > 1.10 | true 1.15) 0.997; P(lower 99% > 1.10 | true 1.20) 1.000; P(lower 99% > 1.10 | true 1.30) 1.000; P(lower 99% > 1.10 | true 1.50) 1.000; P(99% interval inside 0.909 to 1.10 | true 1.00) 1.000 |
| c4_2026-08 + c4_2026-09 | VUplus_K20_VUrisk | 2.154 [2.105, 2.206] | 0.0091 | P(lower 99% > 1.10 | true 1.15) 0.990; P(lower 99% > 1.10 | true 1.20) 1.000; P(lower 99% > 1.10 | true 1.30) 1.000; P(lower 99% > 1.10 | true 1.50) 1.000; P(99% interval inside 0.909 to 1.10 | true 1.00) 1.000 |

### Logistic models, calibration (ON3), slope on logit V_own+ (ON4), counts

- c4_2026-06: spline logistic OR 1.668 [1.614, 1.724]; slope per 400 points +0.144 (se 0.004, OR 1.155)
  - ON3 risk set, max |mean(score - V_own+)| over deciles: <1200 0.0125 (slope 0.892), 1200-1599 0.0106 (slope 0.926), 1600-1999 0.0101 (slope 0.947), 2000+ 0.0105 (slope 0.915)
  - ON3 all own-turn positions: <1200 mean -0.0015 slope 1.028, 1200-1599 mean -0.0020 slope 1.007, 1600-1999 mean -0.0005 slope 1.004, 2000+ mean -0.0022 slope 1.010
  - ON4 slope on logit V_own+: <1200 -0.312 (z -43.1), 1200-1599 -0.362 (z -79.0), 1600-1999 -0.394 (z -97.4), 2000+ -0.432 (z -96.9)
  - risk set: <1200 533,109 positions, 16,564 resignations, 1200-1599 921,475 positions, 41,787 resignations, 1600-1999 1,042,074 positions, 53,583 resignations, 2000+ 724,528 positions, 40,524 resignations; share of own-turn resignations in the risk set 0.896
  - run time: total 2736 s, V_U+ fit 1120 s
- c4_2026-07: spline logistic OR 1.747 [1.691, 1.806]; slope per 400 points +0.153 (se 0.004, OR 1.165)
  - ON3 risk set, max |mean(score - V_own+)| over deciles: <1200 0.0125 (slope 0.897), 1200-1599 0.0116 (slope 0.917), 1600-1999 0.0093 (slope 0.946), 2000+ 0.0111 (slope 0.896)
  - ON3 all own-turn positions: <1200 mean -0.0014 slope 1.026, 1200-1599 mean -0.0012 slope 1.012, 1600-1999 mean -0.0015 slope 1.007, 2000+ mean -0.0021 slope 1.006
  - ON4 slope on logit V_own+: <1200 -0.297 (z -43.5), 1200-1599 -0.354 (z -80.1), 1600-1999 -0.386 (z -98.3), 2000+ -0.409 (z -96.6)
  - risk set: <1200 530,387 positions, 15,915 resignations, 1200-1599 940,778 positions, 41,683 resignations, 1600-1999 1,065,964 positions, 53,624 resignations, 2000+ 748,168 positions, 41,400 resignations; share of own-turn resignations in the risk set 0.889
  - run time: total 2736 s, V_U+ fit 1129 s
- c4_2026-08: spline logistic OR 1.774 [1.717, 1.833]; slope per 400 points +0.158 (se 0.004, OR 1.172)
  - ON3 risk set, max |mean(score - V_own+)| over deciles: <1200 0.0139 (slope 0.903), 1200-1599 0.0117 (slope 0.930), 1600-1999 0.0103 (slope 0.941), 2000+ 0.0108 (slope 0.909)
  - ON3 all own-turn positions: <1200 mean -0.0015 slope 1.030, 1200-1599 mean -0.0009 slope 1.010, 1600-1999 mean -0.0007 slope 1.008, 2000+ mean -0.0022 slope 1.009
  - ON4 slope on logit V_own+: <1200 -0.325 (z -48.1), 1200-1599 -0.359 (z -82.9), 1600-1999 -0.393 (z -102.9), 2000+ -0.435 (z -100.9)
  - risk set: <1200 559,738 positions, 16,675 resignations, 1200-1599 971,161 positions, 43,199 resignations, 1600-1999 1,110,827 positions, 55,886 resignations, 2000+ 755,033 positions, 42,115 resignations; share of own-turn resignations in the risk set 0.890
  - run time: total 2860 s, V_U+ fit 1169 s
- c4_2026-09: spline logistic OR 1.788 [1.729, 1.849]; slope per 400 points +0.163 (se 0.004, OR 1.176)
  - ON3 risk set, max |mean(score - V_own+)| over deciles: <1200 0.0136 (slope 0.872), 1200-1599 0.0104 (slope 0.911), 1600-1999 0.0090 (slope 0.944), 2000+ 0.0120 (slope 0.898)
  - ON3 all own-turn positions: <1200 mean -0.0026 slope 1.024, 1200-1599 mean -0.0016 slope 1.011, 1600-1999 mean -0.0018 slope 1.003, 2000+ mean -0.0021 slope 1.013
  - ON4 slope on logit V_own+: <1200 -0.296 (z -43.8), 1200-1599 -0.358 (z -82.2), 1600-1999 -0.379 (z -95.9), 2000+ -0.417 (z -92.1)
  - risk set: <1200 552,616 positions, 16,280 resignations, 1200-1599 940,135 positions, 41,030 resignations, 1600-1999 1,044,439 positions, 52,180 resignations, 2000+ 706,184 positions, 38,607 resignations; share of own-turn resignations in the risk set 0.878
  - run time: total 2682 s, V_U+ fit 1079 s

### H5 cues (pooled model with band intercepts; hazard coefficient and outcome coefficient on score - V_own+, with z)

| month | cue | hazard | outcome | share by band |
|---|---|---|---|---|
| c4_2026-06 | revB | +0.276 (z +40.2, OR 1.317) | +0.0058 (z +5.4) | 0.397, 0.368, 0.332, 0.271 |
| c4_2026-06 | prevL | +0.064 (z +8.6, OR 1.066) | -0.0049 (z -4.0) | 0.321, 0.311, 0.332, 0.322 |
| c4_2026-06 | sess | -0.104 (z -13.0, OR 0.902) | -0.0070 (z -5.2) | 0.658, 0.670, 0.748, 0.788 |
| c4_2026-06 | ogl_s | -0.995 (z -61.5, OR 0.370) | -0.0019 (z -1.9) | 0.079, 0.079, 0.084, 0.087 |
| c4_2026-07 | revB | +0.297 (z +43.9, OR 1.346) | +0.0060 (z +5.6) | 0.386, 0.364, 0.330, 0.272 |
| c4_2026-07 | prevL | +0.067 (z +9.1, OR 1.069) | -0.0069 (z -5.6) | 0.324, 0.317, 0.335, 0.324 |
| c4_2026-07 | sess | -0.127 (z -16.0, OR 0.880) | -0.0049 (z -3.7) | 0.660, 0.679, 0.752, 0.792 |
| c4_2026-07 | ogl_s | -1.097 (z -62.6, OR 0.334) | -0.0057 (z -5.9) | 0.084, 0.081, 0.084, 0.086 |
| c4_2026-08 | revB | +0.279 (z +42.0, OR 1.322) | +0.0074 (z +7.1) | 0.401, 0.374, 0.341, 0.284 |
| c4_2026-08 | prevL | +0.064 (z +8.8, OR 1.066) | -0.0051 (z -4.2) | 0.331, 0.316, 0.336, 0.324 |
| c4_2026-08 | sess | -0.127 (z -16.1, OR 0.881) | -0.0044 (z -3.3) | 0.670, 0.681, 0.753, 0.795 |
| c4_2026-08 | ogl_s | -1.252 (z -61.2, OR 0.286) | -0.0029 (z -2.9) | 0.075, 0.074, 0.078, 0.084 |
| c4_2026-09 | revB | +0.301 (z +44.3, OR 1.351) | +0.0094 (z +8.8) | 0.413, 0.389, 0.364, 0.302 |
| c4_2026-09 | prevL | +0.067 (z +9.0, OR 1.069) | -0.0065 (z -5.3) | 0.324, 0.316, 0.334, 0.323 |
| c4_2026-09 | sess | -0.131 (z -16.4, OR 0.877) | -0.0037 (z -2.7) | 0.665, 0.679, 0.753, 0.788 |
| c4_2026-09 | ogl_s | -1.225 (z -66.3, OR 0.294) | -0.0035 (z -3.4) | 0.071, 0.069, 0.072, 0.083 |

### H2 split-half within month (players with E of at least 2 in both halves)

| month | n | r | Spearman-Brown | partial r on rating spline | Spearman-Brown of partial | by band (Spearman-Brown) |
|---|---|---|---|---|---|---|
| c4_2026-06 | 6,341 | 0.736 | 0.848 | 0.701 | 0.825 | <1200 0.841, 1200-1599 0.846, 1600-1999 0.801, 2000+ 0.834 |
| c4_2026-07 | 6,467 | 0.734 | 0.847 | 0.696 | 0.821 | <1200 0.843, 1200-1599 0.835, 1600-1999 0.801, 2000+ 0.829 |
| c4_2026-08 | 7,024 | 0.731 | 0.845 | 0.695 | 0.820 | <1200 0.841, 1200-1599 0.832, 1600-1999 0.811, 2000+ 0.817 |
| c4_2026-09 | 6,410 | 0.720 | 0.837 | 0.685 | 0.813 | <1200 0.817, 1200-1599 0.821, 1600-1999 0.814, 2000+ 0.814 |

### H2 month to month (players with E of at least 2 in both months; 99% Fisher intervals)

| months | n | raw r | partial r on rating spline [99%] | power at n | by band r | n with residual score | partial r adding residual scores [99%] |
|---|---|---|---|---|---|---|---|
| c4_2026-06 to c4_2026-07 | 10,610 | 0.741 | 0.711 [0.699, 0.723] | r 0.55: 1.000, r 0.60: 1.000, r 0.70: 1.000 | <1200 0.716, 1200-1599 0.727, 1600-1999 0.704, 2000+ 0.712 | 8,111 | 0.733 [0.719, 0.746] |
| c4_2026-07 to c4_2026-08 | 11,130 | 0.737 | 0.704 [0.691, 0.716] | r 0.55: 1.000, r 0.60: 1.000, r 0.70: 1.000 | <1200 0.716, 1200-1599 0.725, 1600-1999 0.700, 2000+ 0.686 | 8,515 | 0.722 [0.708, 0.735] |
| c4_2026-08 to c4_2026-09 | 11,024 | 0.736 | 0.705 [0.692, 0.717] | r 0.55: 1.000, r 0.60: 1.000, r 0.70: 1.000 | <1200 0.700, 1200-1599 0.733, 1600-1999 0.705, 2000+ 0.681 | 8,472 | 0.722 [0.708, 0.735] |

### H4 slope of the propensity on log(1 + losses in the previous month), rating spline (robust SE; interval at alpha .01/3)

| months | n | slope [interval] | same-month slope |
|---|---|---|---|
| c4_2026-06->c4_2026-07 | 16,466 | +0.134 [0.112, 0.155] | +0.213 (se 0.008) |
| c4_2026-07->c4_2026-08 | 17,145 | +0.116 [0.095, 0.137] | +0.202 (se 0.008) |
| c4_2026-08->c4_2026-09 | 16,565 | +0.117 [0.096, 0.138] | +0.208 (se 0.008) |

## rapid

### H1 by month (risk ratio; odds ratio in the last column for 20 strata of V_own+)

| month | Vown_K10_D24 | Vplus_K10 | Vplus_K20 | Vplus_K50 | VUplus_K20_sameRisk | VUplus_K20_VUrisk | Vplus_K20_thr10 | Vplus_K20_thr30 | Vplus_K20_bothTurns | OR, 20 strata |
|---|---|---|---|---|---|---|---|---|---|---|
| c4_2026-06 | 1.912 [1.857, 1.973] | 1.945 [1.882, 2.015] | 1.941 [1.880, 2.011] | 1.940 [1.879, 2.009] | 2.801 [2.709, 2.907] | 2.876 [2.769, 3.005] | 2.098 [2.025, 2.191] | 1.858 [1.802, 1.920] | 1.785 [1.735, 1.839] | 2.009 [1.942, 2.084] |
| c4_2026-07 | 1.866 [1.809, 1.924] | 1.932 [1.866, 1.996] | 1.929 [1.862, 1.993] | 1.929 [1.863, 1.992] | 2.776 [2.680, 2.884] | 2.777 [2.686, 2.874] | 2.085 [2.016, 2.159] | 1.848 [1.789, 1.908] | 1.762 [1.698, 1.828] | 1.993 [1.922, 2.062] |
| c4_2026-08 | 1.849 [1.787, 1.908] | 1.915 [1.852, 1.971] | 1.911 [1.847, 1.963] | 1.911 [1.846, 1.967] | 2.784 [2.695, 2.864] | 2.830 [2.730, 2.935] | 2.087 [2.007, 2.158] | 1.833 [1.774, 1.884] | 1.748 [1.691, 1.798] | 1.976 [1.906, 2.034] |
| c4_2026-09 | 1.869 [1.805, 1.936] | 1.946 [1.876, 2.021] | 1.943 [1.873, 2.021] | 1.942 [1.872, 2.019] | 2.724 [2.621, 2.842] | 2.746 [2.637, 2.864] | 2.094 [2.017, 2.185] | 1.855 [1.792, 1.926] | 1.777 [1.717, 1.844] | 2.009 [1.933, 2.094] |

Bands against <1200 (20 strata): c4_2026-06: 1200-1599 1.471, 1600-1999 1.775, 2000+ 1.941; c4_2026-07: 1200-1599 1.437, 1600-1999 1.811, 2000+ 1.929; c4_2026-08: 1200-1599 1.427, 1600-1999 1.754, 2000+ 1.911; c4_2026-09: 1200-1599 1.478, 1600-1999 1.831, 2000+ 1.943

### Size of ratio a calibration error of the top band could produce (ratio as analysed / ratio with the top band's V_own+ shifted)

| month | shift -0.01 | shift -0.02 | shift +0.01 | shift +0.02 |
|---|---|---|---|---|
| c4_2026-06 | 1.089 | 1.192 | 0.940 | 0.866 |
| c4_2026-07 | 1.090 | 1.190 | 0.944 | 0.866 |
| c4_2026-08 | 1.087 | 1.186 | 0.944 | 0.867 |
| c4_2026-09 | 1.082 | 1.174 | 0.944 | 0.873 |

### Two consecutive months pooled (strata = month x stratum), precision and power

| months | model | ratio [99%] | SE of log | power and equivalence |
|---|---|---|---|---|
| c4_2026-06 + c4_2026-07 | Vplus_K20 | 1.935 [1.890, 1.976] | 0.0093 | P(lower 99% > 1.10 | true 1.15) 0.986; P(lower 99% > 1.10 | true 1.20) 1.000; P(lower 99% > 1.10 | true 1.30) 1.000; P(lower 99% > 1.10 | true 1.50) 1.000; P(99% interval inside 0.909 to 1.10 | true 1.00) 1.000 |
| c4_2026-06 + c4_2026-07 | VUplus_K20_sameRisk | 2.788 [2.722, 2.857] | 0.0099 | P(lower 99% > 1.10 | true 1.15) 0.972; P(lower 99% > 1.10 | true 1.20) 1.000; P(lower 99% > 1.10 | true 1.30) 1.000; P(lower 99% > 1.10 | true 1.50) 1.000; P(99% interval inside 0.909 to 1.10 | true 1.00) 1.000 |
| c4_2026-06 + c4_2026-07 | VUplus_K20_VUrisk | 2.825 [2.760, 2.899] | 0.0099 | P(lower 99% > 1.10 | true 1.15) 0.973; P(lower 99% > 1.10 | true 1.20) 1.000; P(lower 99% > 1.10 | true 1.30) 1.000; P(lower 99% > 1.10 | true 1.50) 1.000; P(99% interval inside 0.909 to 1.10 | true 1.00) 1.000 |
| c4_2026-07 + c4_2026-08 | Vplus_K20 | 1.919 [1.880, 1.960] | 0.0083 | P(lower 99% > 1.10 | true 1.15) 0.998; P(lower 99% > 1.10 | true 1.20) 1.000; P(lower 99% > 1.10 | true 1.30) 1.000; P(lower 99% > 1.10 | true 1.50) 1.000; P(99% interval inside 0.909 to 1.10 | true 1.00) 1.000 |
| c4_2026-07 + c4_2026-08 | VUplus_K20_sameRisk | 2.780 [2.718, 2.850] | 0.0091 | P(lower 99% > 1.10 | true 1.15) 0.989; P(lower 99% > 1.10 | true 1.20) 1.000; P(lower 99% > 1.10 | true 1.30) 1.000; P(lower 99% > 1.10 | true 1.50) 1.000; P(99% interval inside 0.909 to 1.10 | true 1.00) 1.000 |
| c4_2026-07 + c4_2026-08 | VUplus_K20_VUrisk | 2.804 [2.735, 2.883] | 0.0100 | P(lower 99% > 1.10 | true 1.15) 0.970; P(lower 99% > 1.10 | true 1.20) 1.000; P(lower 99% > 1.10 | true 1.30) 1.000; P(lower 99% > 1.10 | true 1.50) 1.000; P(99% interval inside 0.909 to 1.10 | true 1.00) 1.000 |
| c4_2026-08 + c4_2026-09 | Vplus_K20 | 1.926 [1.880, 1.968] | 0.0097 | P(lower 99% > 1.10 | true 1.15) 0.978; P(lower 99% > 1.10 | true 1.20) 1.000; P(lower 99% > 1.10 | true 1.30) 1.000; P(lower 99% > 1.10 | true 1.50) 1.000; P(99% interval inside 0.909 to 1.10 | true 1.00) 1.000 |
| c4_2026-08 + c4_2026-09 | VUplus_K20_sameRisk | 2.755 [2.686, 2.826] | 0.0102 | P(lower 99% > 1.10 | true 1.15) 0.963; P(lower 99% > 1.10 | true 1.20) 1.000; P(lower 99% > 1.10 | true 1.30) 1.000; P(lower 99% > 1.10 | true 1.50) 1.000; P(99% interval inside 0.909 to 1.10 | true 1.00) 1.000 |
| c4_2026-08 + c4_2026-09 | VUplus_K20_VUrisk | 2.790 [2.709, 2.867] | 0.0117 | P(lower 99% > 1.10 | true 1.15) 0.892; P(lower 99% > 1.10 | true 1.20) 1.000; P(lower 99% > 1.10 | true 1.30) 1.000; P(lower 99% > 1.10 | true 1.50) 1.000; P(99% interval inside 0.909 to 1.10 | true 1.00) 1.000 |

### Logistic models, calibration (ON3), slope on logit V_own+ (ON4), counts

- c4_2026-06: spline logistic OR 1.982 [1.904, 2.064]; slope per 400 points +0.243 (se 0.004, OR 1.275)
  - ON3 risk set, max |mean(score - V_own+)| over deciles: <1200 0.0118 (slope 0.941), 1200-1599 0.0099 (slope 0.963), 1600-1999 0.0068 (slope 0.971), 2000+ 0.0113 (slope 0.913)
  - ON3 all own-turn positions: <1200 mean -0.0007 slope 0.998, 1200-1599 mean -0.0012 slope 0.991, 1600-1999 mean -0.0016 slope 1.002, 2000+ mean -0.0030 slope 0.985
  - ON4 slope on logit V_own+: <1200 -0.372 (z -46.7), 1200-1599 -0.410 (z -81.0), 1600-1999 -0.459 (z -95.0), 2000+ -0.448 (z -58.5)
  - risk set: <1200 636,614 positions, 17,196 resignations, 1200-1599 908,288 positions, 38,532 resignations, 1600-1999 813,013 positions, 42,574 resignations, 2000+ 256,492 positions, 14,947 resignations; share of own-turn resignations in the risk set 0.908
  - run time: total 2118 s, V_U+ fit 922 s
- c4_2026-07: spline logistic OR 1.969 [1.893, 2.048]; slope per 400 points +0.248 (se 0.004, OR 1.282)
  - ON3 risk set, max |mean(score - V_own+)| over deciles: <1200 0.0107 (slope 0.957), 1200-1599 0.0090 (slope 0.960), 1600-1999 0.0081 (slope 0.974), 2000+ 0.0114 (slope 0.898)
  - ON3 all own-turn positions: <1200 mean -0.0013 slope 1.005, 1200-1599 mean -0.0007 slope 0.989, 1600-1999 mean -0.0006 slope 1.000, 2000+ mean -0.0027 slope 0.986
  - ON4 slope on logit V_own+: <1200 -0.358 (z -47.3), 1200-1599 -0.409 (z -84.3), 1600-1999 -0.452 (z -97.2), 2000+ -0.451 (z -61.9)
  - risk set: <1200 646,133 positions, 16,757 resignations, 1200-1599 978,958 positions, 39,062 resignations, 1600-1999 839,963 positions, 42,964 resignations, 2000+ 269,977 positions, 15,077 resignations; share of own-turn resignations in the risk set 0.904
  - run time: total 2150 s, V_U+ fit 915 s
- c4_2026-08: spline logistic OR 1.942 [1.867, 2.021]; slope per 400 points +0.241 (se 0.004, OR 1.273)
  - ON3 risk set, max |mean(score - V_own+)| over deciles: <1200 0.0107 (slope 0.949), 1200-1599 0.0096 (slope 0.980), 1600-1999 0.0082 (slope 0.969), 2000+ 0.0112 (slope 0.901)
  - ON3 all own-turn positions: <1200 mean -0.0014 slope 1.006, 1200-1599 mean -0.0007 slope 0.995, 1600-1999 mean -0.0014 slope 0.991, 2000+ mean -0.0033 slope 0.997
  - ON4 slope on logit V_own+: <1200 -0.355 (z -48.7), 1200-1599 -0.421 (z -90.8), 1600-1999 -0.479 (z -103.8), 2000+ -0.463 (z -62.6)
  - risk set: <1200 681,114 positions, 18,180 resignations, 1200-1599 1,022,271 positions, 41,707 resignations, 1600-1999 905,158 positions, 46,158 resignations, 2000+ 275,750 positions, 15,657 resignations; share of own-turn resignations in the risk set 0.903
  - run time: total 2200 s, V_U+ fit 975 s
- c4_2026-09: spline logistic OR 1.985 [1.907, 2.066]; slope per 400 points +0.246 (se 0.004, OR 1.279)
  - ON3 risk set, max |mean(score - V_own+)| over deciles: <1200 0.0115 (slope 0.967), 1200-1599 0.0087 (slope 0.975), 1600-1999 0.0085 (slope 0.966), 2000+ 0.0131 (slope 0.917)
  - ON3 all own-turn positions: <1200 mean -0.0004 slope 1.003, 1200-1599 mean -0.0008 slope 0.995, 1600-1999 mean -0.0010 slope 0.992, 2000+ mean -0.0026 slope 1.000
  - ON4 slope on logit V_own+: <1200 -0.346 (z -47.4), 1200-1599 -0.395 (z -82.1), 1600-1999 -0.460 (z -95.3), 2000+ -0.440 (z -58.6)
  - risk set: <1200 641,160 positions, 16,707 resignations, 1200-1599 954,338 positions, 38,224 resignations, 1600-1999 848,123 positions, 42,726 resignations, 2000+ 260,066 positions, 14,343 resignations; share of own-turn resignations in the risk set 0.893
  - run time: total 2106 s, V_U+ fit 940 s

### H5 cues (pooled model with band intercepts; hazard coefficient and outcome coefficient on score - V_own+, with z)

| month | cue | hazard | outcome | share by band |
|---|---|---|---|---|
| c4_2026-06 | revB | +0.333 (z +43.2, OR 1.395) | +0.0098 (z +8.1) | 0.408, 0.360, 0.316, 0.256 |
| c4_2026-06 | prevL | +0.077 (z +8.3, OR 1.080) | -0.0080 (z -5.3) | 0.311, 0.266, 0.271, 0.258 |
| c4_2026-06 | sess | -0.039 (z -4.4, OR 0.962) | -0.0028 (z -1.9) | 0.622, 0.588, 0.626, 0.635 |
| c4_2026-06 | ogl_s | -0.826 (z -40.2, OR 0.438) | +0.0025 (z +1.8) | 0.069, 0.070, 0.074, 0.071 |
| c4_2026-07 | revB | +0.352 (z +46.1, OR 1.422) | +0.0093 (z +7.7) | 0.404, 0.360, 0.316, 0.249 |
| c4_2026-07 | prevL | +0.077 (z +8.5, OR 1.080) | -0.0057 (z -3.8) | 0.309, 0.268, 0.278, 0.257 |
| c4_2026-07 | sess | -0.035 (z -4.1, OR 0.966) | -0.0032 (z -2.3) | 0.624, 0.587, 0.632, 0.631 |
| c4_2026-07 | ogl_s | -0.975 (z -45.9, OR 0.377) | +0.0037 (z +2.9) | 0.076, 0.077, 0.078, 0.075 |
| c4_2026-08 | revB | +0.343 (z +46.4, OR 1.410) | +0.0080 (z +6.8) | 0.414, 0.371, 0.328, 0.262 |
| c4_2026-08 | prevL | +0.084 (z +9.5, OR 1.087) | -0.0053 (z -3.6) | 0.309, 0.270, 0.275, 0.252 |
| c4_2026-08 | sess | -0.037 (z -4.4, OR 0.964) | -0.0023 (z -1.7) | 0.625, 0.592, 0.632, 0.635 |
| c4_2026-08 | ogl_s | -1.179 (z -51.1, OR 0.307) | +0.0017 (z +1.3) | 0.064, 0.067, 0.071, 0.071 |
| c4_2026-09 | revB | +0.341 (z +45.1, OR 1.407) | +0.0094 (z +7.7) | 0.427, 0.387, 0.345, 0.279 |
| c4_2026-09 | prevL | +0.100 (z +10.9, OR 1.105) | -0.0063 (z -4.1) | 0.303, 0.267, 0.271, 0.258 |
| c4_2026-09 | sess | -0.043 (z -4.9, OR 0.958) | -0.0011 (z -0.7) | 0.614, 0.583, 0.629, 0.637 |
| c4_2026-09 | ogl_s | -1.125 (z -51.3, OR 0.325) | +0.0042 (z +2.9) | 0.056, 0.063, 0.066, 0.066 |

### H2 split-half within month (players with E of at least 2 in both halves)

| month | n | r | Spearman-Brown | partial r on rating spline | Spearman-Brown of partial | by band (Spearman-Brown) |
|---|---|---|---|---|---|---|
| c4_2026-06 | 4,690 | 0.761 | 0.864 | 0.731 | 0.845 | <1200 0.831, 1200-1599 0.845, 1600-1999 0.853, 2000+ 0.884 |
| c4_2026-07 | 4,918 | 0.768 | 0.869 | 0.741 | 0.851 | <1200 0.845, 1200-1599 0.850, 1600-1999 0.861, 2000+ 0.867 |
| c4_2026-08 | 5,333 | 0.772 | 0.871 | 0.745 | 0.854 | <1200 0.851, 1200-1599 0.864, 1600-1999 0.852, 2000+ 0.861 |
| c4_2026-09 | 4,780 | 0.753 | 0.859 | 0.720 | 0.837 | <1200 0.832, 1200-1599 0.844, 1600-1999 0.841, 2000+ 0.854 |

### H2 month to month (players with E of at least 2 in both months; 99% Fisher intervals)

| months | n | raw r | partial r on rating spline [99%] | power at n | by band r | n with residual score | partial r adding residual scores [99%] |
|---|---|---|---|---|---|---|---|
| c4_2026-06 to c4_2026-07 | 7,218 | 0.762 | 0.733 [0.719, 0.747] | r 0.55: 0.999, r 0.60: 1.000, r 0.70: 1.000 | <1200 0.716, 1200-1599 0.745, 1600-1999 0.744, 2000+ 0.753 | 5,499 | 0.743 [0.727, 0.758] |
| c4_2026-07 to c4_2026-08 | 7,696 | 0.776 | 0.750 [0.737, 0.763] | r 0.55: 1.000, r 0.60: 1.000, r 0.70: 1.000 | <1200 0.729, 1200-1599 0.766, 1600-1999 0.764, 2000+ 0.762 | 5,890 | 0.754 [0.740, 0.769] |
| c4_2026-08 to c4_2026-09 | 7,667 | 0.766 | 0.736 [0.722, 0.749] | r 0.55: 1.000, r 0.60: 1.000, r 0.70: 1.000 | <1200 0.718, 1200-1599 0.743, 1600-1999 0.759, 2000+ 0.744 | 5,806 | 0.752 [0.736, 0.766] |

### H4 slope of the propensity on log(1 + losses in the previous month), rating spline (robust SE; interval at alpha .01/3)

| months | n | slope [interval] | same-month slope |
|---|---|---|---|
| c4_2026-06->c4_2026-07 | 11,065 | +0.210 [0.184, 0.236] | +0.352 (se 0.010) |
| c4_2026-07->c4_2026-08 | 11,618 | +0.226 [0.201, 0.252] | +0.338 (se 0.010) |
| c4_2026-08->c4_2026-09 | 11,332 | +0.183 [0.157, 0.208] | +0.311 (se 0.010) |

