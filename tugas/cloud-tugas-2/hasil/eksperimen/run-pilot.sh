#!/bin/sh
# Pilot Tugas 2 (eksploratif, BUKAN data konfirmatori): daftar skenario dijalankan dalam urutan acak (seed tercatat).
# Dapat dilanjutkan: id yang sudah ada di run.csv dilewati.
#
# Pemakaian: sh run-pilot.sh <folder_hasil> 2>&1 | tee -a <folder_hasil>/log.txt
#   SKENARIO="media:cpu:2 media:cpu:2#2 ..."   (akhiran #k = ulangan ke-k dari skenario yang sama)
set -eu
EKS=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
OUT=$1; mkdir -p "$OUT"
SKENARIO=${SKENARIO:?SKENARIO wajib}
SEED=${SEED:-20261215}
export RPS=${RPS:-200} SLO_MS=${SLO_MS:-12.35} CI_MIN=${CI_MIN:-4.0} THR_MIN=${THR_MIN:-0.5}

if [ ! -f "$OUT/urutan.txt" ]; then
  python3 -I -c '
import random, sys
sk = sys.argv[1].split(); random.Random(int(sys.argv[2])).shuffle(sk)
for s in sk:
    nama, _, k = s.partition("#")
    print(nama.replace(":", "-").replace("@", "at") + "--" + (k or "1"), nama)
' "$SKENARIO" "$SEED" > "$OUT/urutan.txt"
  { echo "SKENARIO=$SKENARIO"; echo "SEED=$SEED RPS=$RPS SLO_MS=$SLO_MS CI_MIN=$CI_MIN THR_MIN=$THR_MIN";
    echo "git=$(git -C "$EKS" rev-parse HEAD) dirty=$(git -C "$EKS" status --porcelain . | wc -l)";
    echo "mulai=$(date -u +%FT%TZ)"; } > "$OUT/setelan.txt"
fi
while read -r id sk; do
  if [ -f "$OUT/run.csv" ] && grep -q "^$id," "$OUT/run.csv"; then continue; fi
  sh "$EKS/run-pasif.sh" "$sk" "$OUT" "$id" < /dev/null || echo "$id GAGAL (kode $?)"
done < "$OUT/urutan.txt"
echo "selesai=$(date -u +%FT%TZ)" >> "$OUT/setelan.txt"
