# quit-calibration

Preregistrations, code, dated analysis log, and results for a study of resignation in online chess (Lichess) and surrender in League of Legends.
Hongwon Jeong, Hanyang University ERICA, ORCID 0009-0003-7908-7478.

Registered under the working title "Quitting winnable contests? The calibration of resignation in online chess and surrender in League of Legends".
Release `v3.0` accompanies the article "Who resigns, and when? Rating, expected score and individual consistency in online chess resignation", which reports the chess part for four months of 2026 (June to September).

## What is here

| Path | Content |
|---|---|
| `prereg/preregistration_v1.0.md` | The first registered plan (release `v1.0-prereg`, doi:10.5281/zenodo.24247036). Never edited after registration. |
| `prereg/preregistration_2_v1.0.md` | The second registered plan, hypotheses K1 to K7 on the hazard of resignation (release `v2.0-prereg2`, doi:10.5281/zenodo.24356141). Never edited after registration. |
| `prereg/clarifications_and_deviations.md` | Implementation choices and deviations up to the second registration (as archived with `v2.0-prereg2`). |
| `prereg/clarifications_before_data.md` | The full dated log: every later analysis decision (D-entries), written before the corresponding run unless the entry says otherwise. The article's present specification is defined in D20 to D26; D28 to D28c record the tabulations made for the article. |
| `code/` | Pilot scripts, the LoL collector, the registered chess pipeline (`chess_stage_a.py`, `chess_stage_b.py`, `chess_model.py`, `chess_hazard.py`; the last is the frozen file of the second registration), follow-up scripts (`chess_followup.py`, `chess_fullboot.py`, `chess_postreview4.py`), and the scripts of the article's present specification (`v2_extract.py`, `v2_b12.py`, `v2_b34.py`, `v2_b5.py`, `v2_b67.py`, `v2_d24.py`, `v2_c4.py`, `v2_c4_extra.py`, `v2_ec_tables.py`, `v2_ec_months.py`, `v2_icga_desc.py`) with their synthetic-data checks (`test_synth_*.py`). `requirements_freeze.txt` and `ENVIRONMENT.md` give the package versions used. |
| `code/article/` | Scripts that build the article's tables, figures and supplement from the result files. |
| `results/` | Aggregate outputs: the registered months (September and June for registration 1; July and August for registration 2, `hazard_rot_2026-07/08`), follow-up analyses cited in the article (`fullboot_*`, `followup_within`, `followup_purohit`, `postreview4_*`, `termination_validation_*`), the LoL study, extraction manifests with the SHA-256 of each Lichess dump. |
| `results/v2/` | Outputs of the article's present specification: monthly and summary files of the risk ratios and individual consistency (`c4_*`), tables by rating step and quarter (`ec_tables`), estimates over months (`ec_months`), descriptive tables by engine evaluation (`desc_*`), and the summaries of the intermediate specification (`b12_summary`, `d24_summary`). |
| `results/figures_article/` | Numbers behind Figures 1 and 3 of the article. |
| `pilot/` | Aggregate pilot outputs that informed the hypotheses. Pilot data are excluded from confirmatory analyses. |
| `AI_USAGE_LOG.md` | Log of generative AI use. |

Position-level chess files and the League of Legends match-level file are not part of this release; the chess files can be rebuilt from the public Lichess dumps with `code/v2_extract.py`.

## Reproducing the article's results

1. `bash code/run_chess_stage_a.sh 2026-06` (and 07, 08, 09) downloads the monthly dump from database.lichess.org, checks its SHA-256, and extracts evaluated games.
2. `python code/v2_extract.py` builds the position files; `python code/v2_d24.py` and `python code/v2_c4.py` fit the cross-fitted expected-score models and write the risk ratios and the individual analysis for each month.
3. `python code/v2_ec_tables.py`, `python code/v2_ec_months.py` and `python code/v2_icga_desc.py` write the tabulations in `results/v2/`.
4. The scripts in `code/article/` turn these files into the tables and figures.

Each script states its usage and options in its header.

## Reproducing the registered chess results

1. `bash code/run_chess_stage_a.sh 2026-09` downloads the monthly dump from database.lichess.org, checks its SHA-256, and extracts evaluated games.
2. `python code/validate_termination.py` compares the inferred ending class with the Lichess API.
3. `python code/chess_stage_b.py --dir 03_work/chess_2026-09 --workers 6` builds position features.
4. `python code/chess_model.py --dir 03_work/chess_2026-09 --out 04_output/chess_2026-09` fits the cross-fitted models and writes every registered estimate.
5. Optional: `code/chess_engine_validation.py` (Stockfish 18, one million nodes per position) for the local-engine validation and the bridge sample.

The LoL results need a Riot Games API key (`RIOT_API_KEY`); raw API data are not redistributed. No API key is stored in this repository.

## Notes

- Player names from Lichess were used only to cluster observations. Shared files carry random integers instead.
- This project is not endorsed by Riot Games and does not reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties.
- License: MIT (code), CC BY 4.0 (text and derived data). Lichess game data are CC0.
