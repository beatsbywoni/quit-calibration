#!/usr/bin/env bash
# Confirmatory chess data, stage A. Usage (macOS terminal, from ~/Desktop/quit-calibration):
#   caffeinate -i bash 02_code/run_chess_stage_a.sh 2026-09
# Downloads the month to 01_raw/ (resumable: rerun the same command after an interruption),
# records the SHA-256, then parses it once. The dump (about 30 GB) can be deleted after stage A succeeds.
set -euo pipefail
cd "$(dirname "$0")/.."
M="${1:?month like 2026-09}"
F="01_raw/lichess_db_standard_rated_${M}.pgn.zst"; OUT="03_work/chess_${M}"
mkdir -p 01_raw "$OUT"
command -v zstdcat >/dev/null || { echo "zstd missing: brew install zstd"; exit 1; }
if [ ! -f "$OUT/download_done" ]; then
  echo "[run] downloading $F (resumable)"
  curl -L -C - --retry 20 --retry-delay 15 -o "$F" "https://database.lichess.org/standard/lichess_db_standard_rated_${M}.pgn.zst"
  shasum -a 256 "$F" | tee "$OUT/dump_sha256.txt"
  curl -sL https://database.lichess.org/standard/sha256sums.txt | grep "rated_${M}.pgn.zst" | tee "$OUT/dump_sha256_published.txt" || true
  touch "$OUT/download_done"
fi
if [ -f "$OUT/manifest.json" ]; then echo "[run] stage A already finished for $M (delete $OUT/manifest.json to redo)"; exit 0; fi
echo "[run] parsing (progress every 2,000,000 games)"
zstdcat "$F" | python3 02_code/chess_stage_a.py --out "$OUT" 2> >(tee "$OUT/stage_a.log" >&2)
echo "[run] finished. Compare the two hash files in $OUT; if they match, $F may be deleted."
