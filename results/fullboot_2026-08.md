# Full-pipeline bootstrap (exploratory, D11)

Full-pipeline bootstrap (first stage refitted on every resample of player groups). Exploratory addition, deviations log D11. Not preregistered.

Stated before the run: with fewer than 1000 replications the additional 99% interval is est +/- 2.5758 * SD of the full-pipeline bootstrap, centred at the refitted point estimate; the percentile interval is reported next to it.

## bullet

| quantity | estimate | conditional 99% (same fit) | replications | SD full pipeline | additional 99% (normal) | additional 99% (percentile) | criterion | holds (normal / percentile) |
|---|---|---|---|---|---|---|---|---|
| K1_ratio_V0.05 | 1.914 | [1.815, 2.033] | 200 | 0.0669 | [1.742, 2.087] | [1.765, 2.079] | lower bound > 1.3 | yes / yes |
| K1_ratio_V0.40 | 1.978 | [1.836, 2.100] | 200 | 0.0705 | [1.796, 2.159] | [1.809, 2.190] | lower bound > 1.3 | yes / yes |
| K2_slope_top_minus_bottom | 0.015 | [-0.028, 0.060] | 200 | 0.0238 | [-0.046, 0.076] | [-0.051, 0.067] | lower bound > -0.10 | yes / yes |
| K4_share_bottom_minus_top | 0.063 | [0.045, 0.080] | 200 | 0.0101 | [0.037, 0.089] | [0.033, 0.086] | within +/-0.05 (blitz, rapid) | not tested |
| K3_within_player_OR_<1200 | 13.033 | see registered run | 200 | 2.0505 | [7.751, 18.315] | [8.952, 18.055] | lower bound > 5 | yes / yes |
| K3_within_player_OR_1200-1599 | 16.493 | see registered run | 200 | 1.3024 | [13.139, 19.848] | [13.717, 19.470] | lower bound > 5 | yes / yes |
| K3_within_player_OR_1600-1999 | 19.170 | see registered run | 200 | 1.3358 | [15.729, 22.610] | [15.368, 21.730] | lower bound > 5 | yes / yes |
| K3_within_player_OR_2000+ | 19.084 | see registered run | 200 | 1.5491 | [15.094, 23.074] | [16.341, 23.206] | lower bound > 5 | yes / yes |

## blitz

| quantity | estimate | conditional 99% (same fit) | replications | SD full pipeline | additional 99% (normal) | additional 99% (percentile) | criterion | holds (normal / percentile) |
|---|---|---|---|---|---|---|---|---|
| K1_ratio_V0.05 | 1.792 | [1.726, 1.870] | 200 | 0.0421 | [1.684, 1.901] | [1.730, 1.920] | lower bound > 1.3 | yes / yes |
| K1_ratio_V0.40 | 1.917 | [1.858, 1.972] | 200 | 0.0308 | [1.837, 1.996] | [1.840, 1.987] | lower bound > 1.3 | yes / yes |
| K2_slope_top_minus_bottom | 0.030 | [0.003, 0.053] | 200 | 0.0155 | [-0.010, 0.070] | [-0.019, 0.055] | lower bound > -0.10 | yes / yes |
| K4_share_bottom_minus_top | 0.006 | [-0.002, 0.017] | 200 | 0.0053 | [-0.007, 0.020] | [-0.006, 0.020] | within +/-0.05 (blitz, rapid) | yes / yes |
| K3_within_player_OR_<1200 | 26.750 | see registered run | 200 | 1.8641 | [21.948, 31.551] | [22.170, 31.461] | lower bound > 5 | yes / yes |
| K3_within_player_OR_1200-1599 | 25.798 | see registered run | 200 | 0.9363 | [23.386, 28.210] | [23.225, 27.760] | lower bound > 5 | yes / yes |
| K3_within_player_OR_1600-1999 | 24.475 | see registered run | 200 | 0.8164 | [22.372, 26.578] | [22.129, 26.693] | lower bound > 5 | yes / yes |
| K3_within_player_OR_2000+ | 15.246 | see registered run | 200 | 0.5474 | [13.836, 16.656] | [13.751, 16.441] | lower bound > 5 | yes / yes |

## rapid

| quantity | estimate | conditional 99% (same fit) | replications | SD full pipeline | additional 99% (normal) | additional 99% (percentile) | criterion | holds (normal / percentile) |
|---|---|---|---|---|---|---|---|---|
| K1_ratio_V0.05 | 2.211 | [2.126, 2.302] | 200 | 0.0637 | [2.047, 2.375] | [2.077, 2.403] | lower bound > 1.3 | yes / yes |
| K1_ratio_V0.40 | 2.390 | [2.308, 2.472] | 200 | 0.0557 | [2.247, 2.534] | [2.201, 2.475] | lower bound > 1.3 | yes / yes |
| K2_slope_top_minus_bottom | 0.033 | [0.003, 0.064] | 200 | 0.0207 | [-0.021, 0.086] | [-0.037, 0.063] | lower bound > -0.10 | yes / yes |
| K4_share_bottom_minus_top | -0.000 | [-0.012, 0.012] | 200 | 0.0062 | [-0.016, 0.016] | [-0.016, 0.016] | within +/-0.05 (blitz, rapid) | yes / yes |
| K3_within_player_OR_<1200 | 29.281 | see registered run | 200 | 1.4532 | [25.538, 33.024] | [24.739, 32.416] | lower bound > 5 | yes / yes |
| K3_within_player_OR_1200-1599 | 29.996 | see registered run | 200 | 1.1867 | [26.939, 33.053] | [26.668, 32.369] | lower bound > 5 | yes / yes |
| K3_within_player_OR_1600-1999 | 26.384 | see registered run | 200 | 1.0219 | [23.752, 29.016] | [23.788, 28.282] | lower bound > 5 | yes / yes |
| K3_within_player_OR_2000+ | 18.773 | see registered run | 200 | 0.8837 | [16.496, 21.049] | [15.858, 20.256] | lower bound > 5 | yes / yes |
