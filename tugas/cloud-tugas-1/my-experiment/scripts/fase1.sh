#!/bin/sh
# Fase 1 (go/no-go): ramp A1 dan A3, masing-masing 2 ulangan.
# Pemakaian: sh scripts/fase1.sh [scenarios/<skenario>.env] [urutan]
# Urutan bawaan ABBA (A1, A3, A3, A1) supaya pergeseran kondisi mesin yang linear saling meniadakan.
# (Batch pertama 20 Okt memakai urutan acak seed 20261020, yang kebetulan menghasilkan A1, A1, A3, A3.)
set -eu
ME=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
SCEN=${1:-scenarios/f1-ramp.env}
ORDER=${2:-"A1:1 A3:1 A3:2 A1:2"}
echo "skenario=$SCEN urutan=$ORDER mulai=$(date -u +%FT%TZ)" | tee -a "$ME/results/fase1-urutan.txt"
for item in $ORDER; do
  sh "$ME/scripts/jalankan.sh" "$SCEN" "${item%%:*}" "${item##*:}"
done
echo "selesai=$(date -u +%FT%TZ)" | tee -a "$ME/results/fase1-urutan.txt"
