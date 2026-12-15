#!/bin/sh
# Run tambahan pilot: rasio sampling Jaeger sebagai faktor (calon eksperimen satu faktor untuk memisahkan mekanisme
# "p50 ikut naik" vs "sampel CI kecil"). Tiap baris DAFTAR = "<rasio>|<skenario>|<id>", dijalankan berurutan.
# Rasio sampling SELALU dikembalikan ke 0.1 di akhir (juga bila terhenti), lalu dicatat di setelan.txt.
#
# Pemakaian: DAFTAR="1.0|nol|nol-s100--1 0.1|nol|nol-s010--1 ..." SESUDAH=120 sh run-sampling.sh <folder>
set -eu
EKS=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
OUT=$1; mkdir -p "$OUT"
export RPS=${RPS:-200} SLO_MS=${SLO_MS:-12.35} CI_MIN=${CI_MIN:-4.0} THR_MIN=${THR_MIN:-0.5} SESUDAH=${SESUDAH:-120}
pulihkan() { sh "$EKS/set-sampling.sh" 0.1 >> "$OUT/setelan.txt" 2>&1 || echo "GAGAL memulihkan sampling 0.1!" >&2; }
trap pulihkan EXIT INT TERM
{ echo "DAFTAR=$DAFTAR"; echo "RPS=$RPS SESUDAH=$SESUDAH git=$(git -C "$EKS" rev-parse HEAD) dirty=$(git -C "$EKS" status --porcelain . | wc -l)";
  echo "mulai=$(date -u +%FT%TZ)"; } >> "$OUT/setelan.txt"
for baris in $DAFTAR; do
  r=${baris%%|*}; sisa=${baris#*|}; sk=${sisa%%|*}; id=${sisa#*|}
  if [ -f "$OUT/run.csv" ] && grep -q "^$id," "$OUT/run.csv"; then continue; fi
  sh "$EKS/set-sampling.sh" "$r"
  sh "$EKS/run-pasif.sh" "$sk" "$OUT" "$id" < /dev/null || echo "$id GAGAL (kode $?)"
done
echo "selesai=$(date -u +%FT%TZ)" >> "$OUT/setelan.txt"
