#!/bin/sh
# Eksperimen utama: semua kombinasi (skenario x kebijakan) diulang ULANGAN kali.
# Urutan diacak per blok ulangan dengan seed tercatat (O5): setiap blok berisi semua kombinasi,
# sehingga bila eksperimen terhenti, data yang sudah ada tetap seimbang antarkebijakan.
# Dapat dilanjutkan: id yang sudah ada di run.csv dilewati.
#
# Pemakaian: sh scripts/run-utama.sh <folder_hasil> 2>&1 | tee -a <folder_hasil>/log.txt
set -eu
SOCIAL=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$SOCIAL/env-social.sh"
export URL_JAEGER NAMESPACE SLO_MS CI_MIN RPS
[ -n "${THR_MIN:-}" ] && export THR_MIN
OUT=$1; mkdir -p "$OUT"
SKENARIO=${SKENARIO:?SKENARIO wajib (dari pra-registrasi)}
KEBIJAKAN=${KEBIJAKAN:-"statis hpa50 hpa70 naif lokalisasi"}
ULANGAN=${ULANGAN:-5}
SEED=${SEED:-20261110}

if [ ! -f "$OUT/urutan.txt" ]; then
  python3 -I -c '
import random, sys
sk, keb, n, seed = sys.argv[1].split(), sys.argv[2].split(), int(sys.argv[3]), int(sys.argv[4])
r = random.Random(seed)
for u in range(1, n + 1):
    blok = [(s, k) for s in sk for k in keb]
    r.shuffle(blok)
    for s, k in blok:
        print(s.replace(chr(58), chr(45)) + "--" + k + "--" + str(u), k, s)
' "$SKENARIO" "$KEBIJAKAN" "$ULANGAN" "$SEED" > "$OUT/urutan.txt"
  { echo "SKENARIO=$SKENARIO"; echo "KEBIJAKAN=$KEBIJAKAN"; echo "ULANGAN=$ULANGAN SEED=$SEED";
    echo "git=$(git -C "$SOCIAL" rev-parse HEAD) dirty=$(git -C "$SOCIAL" status --porcelain . | wc -l)";
    echo "mulai=$(date -u +%FT%TZ)"; } > "$OUT/setelan.txt"
fi

while read -r id keb sk; do
  if [ -f "$OUT/run.csv" ] && grep -q "^$id," "$OUT/run.csv"; then continue; fi
  sh "$SOCIAL/scripts/run-satu.sh" "$keb" "$sk" "$OUT" "$id" < /dev/null || echo "$id GAGAL (kode $?)"
done < "$OUT/urutan.txt"
echo "selesai=$(date -u +%FT%TZ)" >> "$OUT/setelan.txt"
