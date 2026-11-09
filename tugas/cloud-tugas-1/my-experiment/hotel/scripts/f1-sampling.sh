#!/bin/sh
# F1b: overhead tracing Jaeger. Membandingkan JAEGER_SAMPLE_RATIO pada beban tetap (70% knee F1),
# urutan run diacak dengan seed tercatat (O5). Setiap run: set sampling -> reset berurutan -> warm-up -> ukur.
# Pemakaian: sh scripts/f1-sampling.sh <RPS> [ulangan] [seed] 2>&1 | tee results/f1-sampling.log
set -eu
HOTEL=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$HOTEL/env-hotel.sh"

RPS=$1; ULANGAN=${2:-3}; SEED=${3:-20261109}
NILAI="0.01 0.1 1.0"
DURASI=60; JEDA=30
SERVICE="frontend search geo rate profile recommendation reservation user"
SKRIP=/skrip/mixed-workload_type_1.lua
TARGET=http://frontend.hotel-res.svc.cluster.local:5000
OUT="$HOTEL/results/f1-sampling-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$OUT"
c=$(( (RPS + 19) / 20 )); [ $c -lt 4 ] && c=4

# Urutan acak: setiap nilai muncul ULANGAN kali.
URUTAN=$(python3 -I -c "import random,sys; r=random.Random(int(sys.argv[1])); x=sys.argv[3].split()*int(sys.argv[2]); r.shuffle(x); print(' '.join(x))" "$SEED" "$ULANGAN" "$NILAI")
echo "RPS=$RPS koneksi=$c ULANGAN=$ULANGAN SEED=$SEED DURASI=$DURASI urutan: $URUTAN" > "$OUT/setelan.txt"
echo "run,sampling,mulai_unix,selesai_unix,kode_wrk,restart_sebelum,restart_sesudah" > "$OUT/run.csv"
restart_total() { kubectl -n "$NAMESPACE" get pods -l io.kompose.service \
  -o jsonpath='{range .items[*]}{.status.containerStatuses[0].restartCount}{"\n"}{end}' | awk '{s+=$1} END{print s+0}'; }

i=0
for s in $URUTAN; do
  i=$((i + 1))
  for d in $SERVICE; do kubectl -n "$NAMESPACE" set env "deploy/$d" JAEGER_SAMPLE_RATIO="$s" >/dev/null; done
  sh "$HOTEL/scripts/reset-hotel.sh"
  kubectl -n "$NAMESPACE" exec deploy/wrk2 -- wrk -D exp -t 4 -c "$c" -d 60s -R 100 -s "$SKRIP" "$TARGET" > /dev/null 2>&1 || true
  sleep "$JEDA"
  rs0=$(restart_total); t0=$(date +%s); kode=0
  kubectl -n "$NAMESPACE" exec deploy/wrk2 -- wrk -D exp -t 4 -c "$c" -d "${DURASI}s" -L -R "$RPS" -s "$SKRIP" "$TARGET" \
    > "$OUT/run$i-s$s.txt" 2>&1 || kode=$?
  t1=$(date +%s); sleep "$JEDA"; rs1=$(restart_total)
  echo "$i,$s,$t0,$t1,$kode,$rs0,$rs1" >> "$OUT/run.csv"
  echo "run $i sampling=$s kode=$kode $(grep -E '^ +99.000%|Requests/sec' "$OUT/run$i-s$s.txt" | tr -s ' ' | tr '\n' ' ')"
done
# Kembalikan ke nilai default eksperimen (P4) supaya SUT tidak tertinggal di nilai terakhir.
for d in $SERVICE; do kubectl -n "$NAMESPACE" set env "deploy/$d" JAEGER_SAMPLE_RATIO="$JAEGER_SAMPLE_RATIO" >/dev/null; done
sh "$HOTEL/scripts/reset-hotel.sh"
echo "Hasil: $OUT"
