# Full-pipeline bootstrap (exploratory, D11)

Full-pipeline bootstrap (first stage refitted on every resample of player groups). Exploratory addition, deviations log D11. Not preregistered.

Stated before the run: with fewer than 1000 replications the additional 99% interval is est +/- 2.5758 * SD of the full-pipeline bootstrap, centred at the refitted point estimate; the percentile interval is reported next to it.

## bullet

| quantity | estimate | conditional 99% (same fit) | replications | SD full pipeline | additional 99% (normal) | additional 99% (percentile) | criterion | holds (normal / percentile) |
|---|---|---|---|---|---|---|---|---|
| K1_ratio_V0.05 | 1.840 | [1.720, 1.973] | 200 | 0.0750 | [1.647, 2.033] | [1.693, 2.073] | lower bound > 1.3 | yes / yes |
| K1_ratio_V0.40 | 1.992 | [1.852, 2.135] | 200 | 0.0835 | [1.777, 2.207] | [1.783, 2.216] | lower bound > 1.3 | yes / yes |
| K2_slope_top_minus_bottom | 0.041 | [0.002, 0.079] | 200 | 0.0240 | [-0.020, 0.103] | [-0.039, 0.090] | lower bound > -0.10 | yes / yes |
| K4_share_bottom_minus_top | 0.085 | [0.070, 0.103] | 200 | 0.0090 | [0.062, 0.108] | [0.059, 0.103] | within +/-0.05 (blitz, rapid) | not tested |
| K3_within_player_OR_<1200 | 11.789 | see registered run | 200 | 1.6057 | [7.653, 15.925] | [8.185, 17.076] | lower bound > 5 | yes / yes |
| K3_within_player_OR_1200-1599 | 14.567 | see registered run | 200 | 1.4456 | [10.844, 18.291] | [9.757, 16.965] | lower bound > 5 | yes / yes |
| K3_within_player_OR_1600-1999 | 19.242 | see registered run | 200 | 1.3446 | [15.779, 22.706] | [15.228, 21.941] | lower bound > 5 | yes / yes |
| K3_within_player_OR_2000+ | 19.985 | see registered run | 200 | 2.0932 | [14.593, 25.377] | [16.049, 26.141] | lower bound > 5 | yes / yes |

## blitz

| quantity | estimate | conditional 99% (same fit) | replications | SD full pipeline | additional 99% (normal) | additional 99% (percentile) | criterion | holds (normal / percentile) |
|---|---|---|---|---|---|---|---|---|
| K1_ratio_V0.05 | 1.713 | [1.660, 1.769] | 200 | 0.0381 | [1.615, 1.812] | [1.668, 1.864] | lower bound > 1.3 | yes / yes |
| K1_ratio_V0.40 | 1.975 | [1.929, 2.037] | 200 | 0.0324 | [1.891, 2.059] | [1.870, 2.026] | lower bound > 1.3 | yes / yes |
| K2_slope_top_minus_bottom | 0.073 | [0.050, 0.096] | 200 | 0.0148 | [0.035, 0.112] | [0.018, 0.089] | lower bound > -0.10 | yes / yes |
| K4_share_bottom_minus_top | 0.004 | [-0.005, 0.014] | 200 | 0.0051 | [-0.009, 0.017] | [-0.008, 0.017] | within +/-0.05 (blitz, rapid) | yes / yes |
| K3_within_player_OR_<1200 | 24.275 | see registered run | 200 | 1.3410 | [20.821, 27.729] | [20.695, 28.762] | lower bound > 5 | yes / yes |
| K3_within_player_OR_1200-1599 | 23.753 | see registered run | 200 | 1.1153 | [20.880, 26.626] | [20.865, 25.689] | lower bound > 5 | yes / yes |
| K3_within_player_OR_1600-1999 | 22.053 | see registered run | 200 | 0.7553 | [20.107, 23.998] | [20.065, 23.946] | lower bound > 5 | yes / yes |
| K3_within_player_OR_2000+ | 13.352 | see registered run | 200 | 0.5202 | [12.012, 14.692] | [11.716, 14.290] | lower bound > 5 | yes / yes |

## rapid

| quantity | estimate | conditional 99% (same fit) | replications | SD full pipeline | additional 99% (normal) | additional 99% (percentile) | criterion | holds (normal / percentile) |
|---|---|---|---|---|---|---|---|---|
| K1_ratio_V0.05 | 2.306 | [2.203, 2.398] | 200 | 0.0680 | [2.131, 2.481] | [2.197, 2.510] | lower bound > 1.3 | yes / yes |
| K1_ratio_V0.40 | 2.328 | [2.219, 2.447] | 200 | 0.0566 | [2.183, 2.474] | [2.183, 2.477] | lower bound > 1.3 | yes / yes |
| K2_slope_top_minus_bottom | -0.006 | [-0.032, 0.025] | 200 | 0.0180 | [-0.052, 0.041] | [-0.058, 0.029] | lower bound > -0.10 | yes / yes |
| K4_share_bottom_minus_top | 0.003 | [-0.010, 0.014] | 200 | 0.0066 | [-0.014, 0.020] | [-0.016, 0.016] | within +/-0.05 (blitz, rapid) | yes / yes |
| K3_within_player_OR_<1200 | 28.183 | see registered run | 200 | 1.5254 | [24.253, 32.112] | [24.299, 30.966] | lower bound > 5 | yes / yes |
| K3_within_player_OR_1200-1599 | 26.584 | see registered run | 200 | 0.9004 | [24.265, 28.904] | [22.967, 27.502] | lower bound > 5 | yes / yes |
| K3_within_player_OR_1600-1999 | 24.090 | see registered run | 200 | 0.7986 | [22.033, 26.147] | [21.443, 25.474] | lower bound > 5 | yes / yes |
| K3_within_player_OR_2000+ | 17.791 | see registered run | 200 | 1.0314 | [15.135, 20.448] | [14.504, 19.400] | lower bound > 5 | yes / yes |
