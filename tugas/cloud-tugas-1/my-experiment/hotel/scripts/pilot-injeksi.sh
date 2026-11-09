#!/bin/sh
# Pilot injeksi (bukan data hipotesis): setiap skenario = reset, beban tetap, injeksi di tengah run.
# Dipakai untuk memilih intensitas injeksi dan menyetel ambang lokalisasi (data latih, O3).
# Pemakaian: sh scripts/pilot-injeksi.sh <RPS> "<svc:jenis:intensitas> ..." 2>&1 | tee ...
set -eu
HOTEL=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$HOTEL/env-hotel.sh"
RPS=$1; SKENARIO=$2
SEBELUM=45; LAMA=60; SESUDAH=45
OUT="$HOTEL/results/pilot-injeksi-$(date -u +%Y%m%dT%H%M%SZ)"; mkdir -p "$OUT"
c=$(( (RPS + 19) / 20 )); [ $c -lt 4 ] && c=4
echo "RPS=$RPS SEBELUM=$SEBELUM LAMA=$LAMA SESUDAH=$SESUDAH skenario: $SKENARIO" > "$OUT/setelan.txt"
echo "skenario,mulai_unix,selesai_unix,kode_wrk" > "$OUT/run.csv"
for sk in $SKENARIO; do
  svc=${sk%%:*}; sisa=${sk#*:}; jenis=${sisa%%:*}; inten=${sisa#*:}
  sh "$HOTEL/scripts/reset-hotel.sh" >/dev/null
  kubectl -n "$NAMESPACE" exec deploy/wrk2 -- wrk -D exp -t 4 -c "$c" -d 60s -R 100 \
    -s /skrip/mixed-workload_type_1.lua http://frontend.hotel-res.svc.cluster.local:5000 >/dev/null 2>&1 || true
  sleep 20
  t0=$(date +%s); kode=0   # catatan: injeksi.sh ditulis ke $OUT/injeksi.csv
  kubectl -n "$NAMESPACE" exec deploy/wrk2 -- wrk -D exp -t 4 -c "$c" -d "$((SEBELUM + LAMA + SESUDAH))s" -L -R "$RPS" \
    -s /skrip/mixed-workload_type_1.lua http://frontend.hotel-res.svc.cluster.local:5000 > "$OUT/$sk.txt" 2>&1 &
  W=$!
  sleep "$SEBELUM"
  sh "$HOTEL/scripts/injeksi.sh" "$svc" "$jenis" "$inten" "$LAMA" "$OUT/injeksi.csv"
  wait $W || kode=$?
  t1=$(date +%s)
  echo "$sk,$t0,$t1,$kode" >> "$OUT/run.csv"
  # Simpan fitur per jendela SEBELUM reset berikutnya menghapus trace di Jaeger (memori).
  inj=$(tail -n 1 "$OUT/injeksi.csv")
  python3 -I "$HOTEL/analisis/jendela.py" "$URL_JAEGER" "$t0" "$t1" 15 \
    "$(echo "$inj" | cut -d, -f4)" "$(echo "$inj" | cut -d, -f5)" "$OUT/$sk.fitur.csv" > "$OUT/$sk.fitur.txt"
  echo "$sk kode=$kode $(grep -E '^ +99.000%' "$OUT/$sk.txt" | tr -s ' ')"
  sleep 10
done
echo "Hasil: $OUT"
