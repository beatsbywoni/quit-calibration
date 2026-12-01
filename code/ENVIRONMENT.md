# Analysis environment

All analyses of the project (stage A extraction, the registered tests, and every post hoc script D7 to D16) were run on macOS in one virtual environment:

- Python 3.11.9 (python.org framework build, /Library/Frameworks/Python.framework/Versions/3.11), virtual environment `.venv` in the project folder, created on 2026-11-15 at 14:00 UTC, after the first registration (13:18 UTC) and before the first data of the registered analyses were downloaded (September 2026 dump, 15:33 UTC). The pilot runs made before the first registration are not reported as results.
- Packages: see `requirements_freeze.txt` (output of `pip freeze` in that environment): chess 1.11.2, numpy 2.4.6, pandas 3.1.1, pyarrow 26.0.1, scikit-learn 1.9.1, scipy 1.17.1, with their dependencies.
- Local engine (registered secondary analysis only): Stockfish 18, one thread, 128 MB hash, 1,000,000 nodes per position.
- Command-line tools for stage A: curl, zstd (zstdcat), shasum.

To recreate the environment:

    python3.11 -m venv .venv
    source .venv/bin/activate
    pip install -r 02_code/requirements_freeze.txt

Tables, figures, and the compiled manuscript were produced separately from the result files (`04_output/*.json`) by the scripts in `08_manuscript/<version>/` (`gen_*.py`, `mkfig.py`, `build.sh`) with Python 3.13, Matplotlib 3.11, and TeX Live 2023. These scripts read result files only and refit no model.

The Linux shell that the AI assistant used to inspect files (Python 3.10) was not used for any analysis.
