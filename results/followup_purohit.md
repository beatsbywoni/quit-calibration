# Game-level comparison with Purohit and Srivastava (2026) (exploratory)

Exploratory, not preregistered. Standard errors are model-based and ignore clustering by player; with samples of this size they are small in any case. Source: 10% loss sample of stage A (all games, with and without server evaluation).

Rating terms are standardised; "diff" is own rating minus the opponent's. HR below 1 for "elo" means a lower hazard of resigning for higher-rated players.

## bullet

Losses in the sample: 12,070,609 (time 6,412,779, resign 2,854,032, mate 2,803,798)

| design | n | events | own rating (per SD) | per 100 points | rating difference (per SD) | interaction |
|---|---|---|---|---|---|---|
| A_their_design_normal_games_both_players_time_axis | 11,315,660 | 2,854,032 | 0.898 [0.897, 0.899] | 0.974 | 0.886 [0.885, 0.887] | 0.924 [0.923, 0.925] |
| A2_same_without_interaction | 11,315,660 | 2,854,032 | 0.906 [0.905, 0.907] | 0.976 | 0.892 [0.891, 0.893] | - |
| A3_same_own_rating_only | 11,315,660 | 2,854,032 | 0.892 [0.891, 0.893] | 0.972 | - | - |
| B_all_decisive_games_both_players_time_axis | 24,141,218 | 2,854,032 | 0.969 [0.968, 0.970] | 0.992 | 0.879 [0.878, 0.880] | 0.918 [0.917, 0.920] |
| C_losers_only_normal_time_axis | 5,657,830 | 2,854,032 | 0.904 [0.903, 0.905] | 0.976 | 1.042 [1.040, 1.043] | 0.963 [0.961, 0.964] |
| D_losers_only_normal_no_time_axis_logit | 5,657,830 | 2,854,032 | 1.127 [1.125, 1.129] | 1.030 | 1.032 [1.030, 1.033] | 0.940 [0.939, 0.942] |
| E_losers_only_all_decisive_no_time_axis_logit | 12,070,609 | 2,854,032 | 1.227 [1.225, 1.229] | 1.052 | 1.017 [1.015, 1.018] | 0.944 [0.942, 0.945] |
| F_both_players_normal_no_time_axis_logit | 11,315,660 | 2,854,032 | 1.080 [1.078, 1.081] | 1.019 | 0.815 [0.814, 0.816] | 0.892 [0.891, 0.894] |

| own rating | losses | resign / all losses | time / all losses | mate / all losses | resign / Normal losses | lost / Normal games | mean plies, Normal games | mean plies, resigned | resignations per 1000 plies |
|---|---|---|---|---|---|---|---|---|---|
| <1200 | 1,142,407 | 0.176 | 0.612 | 0.212 | 0.453 | 0.513 | 46.7 | 41.4 | 4.97 |
| 1200-1599 | 2,920,653 | 0.213 | 0.560 | 0.227 | 0.484 | 0.507 | 53.1 | 48.6 | 4.62 |
| 1600-1999 | 4,438,214 | 0.230 | 0.532 | 0.238 | 0.492 | 0.506 | 57.0 | 51.7 | 4.37 |
| 2000+ | 3,569,335 | 0.283 | 0.481 | 0.236 | 0.545 | 0.486 | 62.2 | 55.2 | 4.26 |

## blitz

Losses in the sample: 15,478,912 (resign 7,846,392, mate 3,923,577, time 3,708,943)

| design | n | events | own rating (per SD) | per 100 points | rating difference (per SD) | interaction |
|---|---|---|---|---|---|---|
| A_their_design_normal_games_both_players_time_axis | 23,539,938 | 7,846,392 | 0.977 [0.976, 0.978] | 0.994 | 0.868 [0.867, 0.868] | 0.941 [0.940, 0.942] |
| A2_same_without_interaction | 23,539,938 | 7,846,392 | 0.984 [0.984, 0.985] | 0.996 | 0.876 [0.875, 0.876] | - |
| A3_same_own_rating_only | 23,539,938 | 7,846,392 | 0.965 [0.964, 0.966] | 0.990 | - | - |
| B_all_decisive_games_both_players_time_axis | 30,957,824 | 7,846,392 | 0.950 [0.949, 0.950] | 0.986 | 0.868 [0.868, 0.869] | 0.941 [0.941, 0.942] |
| C_losers_only_normal_time_axis | 11,769,969 | 7,846,392 | 0.983 [0.982, 0.983] | 0.995 | 1.022 [1.021, 1.023] | 0.977 [0.976, 0.978] |
| D_losers_only_normal_no_time_axis_logit | 11,769,969 | 7,846,392 | 1.344 [1.342, 1.345] | 1.085 | 1.033 [1.032, 1.034] | 0.955 [0.954, 0.956] |
| E_losers_only_all_decisive_no_time_axis_logit | 15,478,912 | 7,846,392 | 1.187 [1.186, 1.188] | 1.048 | 1.002 [1.001, 1.003] | 0.947 [0.946, 0.948] |
| F_both_players_normal_no_time_axis_logit | 23,539,938 | 7,846,392 | 1.157 [1.156, 1.158] | 1.041 | 0.775 [0.774, 0.775] | 0.897 [0.897, 0.898] |

| own rating | losses | resign / all losses | time / all losses | mate / all losses | resign / Normal losses | lost / Normal games | mean plies, Normal games | mean plies, resigned | resignations per 1000 plies |
|---|---|---|---|---|---|---|---|---|---|
| <1200 | 2,281,047 | 0.414 | 0.240 | 0.345 | 0.545 | 0.512 | 55.7 | 50.1 | 5.01 |
| 1200-1599 | 5,114,942 | 0.498 | 0.225 | 0.277 | 0.642 | 0.507 | 61.5 | 57.7 | 5.31 |
| 1600-1999 | 5,958,732 | 0.530 | 0.242 | 0.228 | 0.699 | 0.499 | 65.4 | 62.3 | 5.33 |
| 2000+ | 2,124,191 | 0.562 | 0.268 | 0.170 | 0.768 | 0.473 | 68.8 | 65.5 | 5.28 |

## rapid

Losses in the sample: 5,649,030 (resign 3,284,211, mate 1,757,684, time 607,135)

| design | n | events | own rating (per SD) | per 100 points | rating difference (per SD) | interaction |
|---|---|---|---|---|---|---|
| A_their_design_normal_games_both_players_time_axis | 10,083,790 | 3,284,211 | 1.019 [1.018, 1.020] | 1.005 | 0.850 [0.849, 0.851] | 0.940 [0.939, 0.941] |
| A2_same_without_interaction | 10,083,790 | 3,284,211 | 1.028 [1.027, 1.030] | 1.008 | 0.866 [0.865, 0.867] | - |
| A3_same_own_rating_only | 10,083,790 | 3,284,211 | 1.002 [1.001, 1.003] | 1.001 | - | - |
| B_all_decisive_games_both_players_time_axis | 11,298,060 | 3,284,211 | 1.005 [1.004, 1.006] | 1.001 | 0.852 [0.851, 0.853] | 0.942 [0.941, 0.943] |
| C_losers_only_normal_time_axis | 5,041,895 | 3,284,211 | 1.021 [1.020, 1.022] | 1.006 | 1.018 [1.017, 1.019] | 0.968 [0.967, 0.969] |
| D_losers_only_normal_no_time_axis_logit | 5,041,895 | 3,284,211 | 1.550 [1.547, 1.553] | 1.129 | 1.012 [1.010, 1.014] | 0.937 [0.935, 0.938] |
| E_losers_only_all_decisive_no_time_axis_logit | 5,649,030 | 3,284,211 | 1.438 [1.436, 1.441] | 1.105 | 0.992 [0.990, 0.994] | 0.936 [0.934, 0.937] |
| F_both_players_normal_no_time_axis_logit | 10,083,790 | 3,284,211 | 1.254 [1.252, 1.255] | 1.065 | 0.753 [0.752, 0.754] | 0.893 [0.892, 0.894] |

| own rating | losses | resign / all losses | time / all losses | mate / all losses | resign / Normal losses | lost / Normal games | mean plies, Normal games | mean plies, resigned | resignations per 1000 plies |
|---|---|---|---|---|---|---|---|---|---|
| <1200 | 1,411,544 | 0.449 | 0.111 | 0.440 | 0.505 | 0.516 | 55.8 | 48.9 | 4.67 |
| 1200-1599 | 2,123,512 | 0.579 | 0.103 | 0.318 | 0.645 | 0.502 | 61.9 | 58.0 | 5.23 |
| 1600-1999 | 1,800,226 | 0.667 | 0.108 | 0.226 | 0.747 | 0.494 | 67.1 | 64.8 | 5.49 |
| 2000+ | 313,748 | 0.707 | 0.120 | 0.173 | 0.804 | 0.455 | 69.9 | 67.7 | 5.23 |

## classical

Losses in the sample: 202,603 (resign 121,591, mate 65,181, time 15,831)

| design | n | events | own rating (per SD) | per 100 points | rating difference (per SD) | interaction |
|---|---|---|---|---|---|---|
| A_their_design_normal_games_both_players_time_axis | 373,544 | 121,591 | 0.998 [0.992, 1.004] | 0.999 | 0.771 [0.766, 0.775] | 0.896 [0.891, 0.900] |
| A2_same_without_interaction | 373,544 | 121,591 | 1.026 [1.019, 1.032] | 1.009 | 0.790 [0.785, 0.794] | - |
| A3_same_own_rating_only | 373,544 | 121,591 | 0.960 [0.954, 0.965] | 0.985 | - | - |
| B_all_decisive_games_both_players_time_axis | 405,206 | 121,591 | 0.996 [0.990, 1.002] | 0.999 | 0.771 [0.766, 0.775] | 0.899 [0.895, 0.904] |
| C_losers_only_normal_time_axis | 186,772 | 121,591 | 1.009 [1.003, 1.015] | 1.003 | 0.994 [0.988, 1.001] | 0.946 [0.941, 0.951] |
| D_losers_only_normal_no_time_axis_logit | 186,772 | 121,591 | 1.557 [1.540, 1.573] | 1.174 | 0.955 [0.945, 0.965] | 0.903 [0.895, 0.911] |
| E_losers_only_all_decisive_no_time_axis_logit | 202,603 | 121,591 | 1.499 [1.484, 1.514] | 1.158 | 0.937 [0.928, 0.947] | 0.909 [0.902, 0.917] |
| F_both_players_normal_no_time_axis_logit | 373,544 | 121,591 | 1.255 [1.245, 1.264] | 1.085 | 0.623 [0.618, 0.628] | 0.824 [0.818, 0.829] |

| own rating | losses | resign / all losses | time / all losses | mate / all losses | resign / Normal losses | lost / Normal games | mean plies, Normal games | mean plies, resigned | resignations per 1000 plies |
|---|---|---|---|---|---|---|---|---|---|
| <1200 | 24,693 | 0.422 | 0.086 | 0.493 | 0.461 | 0.544 | 54.9 | 47.4 | 4.57 |
| 1200-1599 | 95,195 | 0.557 | 0.082 | 0.362 | 0.606 | 0.520 | 61.0 | 56.7 | 5.17 |
| 1600-1999 | 74,905 | 0.698 | 0.072 | 0.230 | 0.752 | 0.479 | 67.4 | 65.6 | 5.35 |
| 2000+ | 7,810 | 0.759 | 0.065 | 0.176 | 0.812 | 0.383 | 72.6 | 72.1 | 4.28 |
