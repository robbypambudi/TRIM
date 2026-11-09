#!/bin/sh
# Satu run eksperimen utama: reset -> pasang kebijakan -> warm-up -> beban tetap + injeksi -> simpan bukti.
#
# Pemakaian: sh scripts/run-satu.sh <kebijakan> <svc:jenis:intensitas> <folder_keluaran> <id_run>
#   kebijakan: statis | hpa50 | hpa70 | naif | lokalisasi
# Semua kebijakan menjalankan autoscaler.py (statis/HPA dalam mode "statis" = hanya mencatat fitur),
# sehingga log per jendela tersedia dengan format yang sama untuk semua kebijakan.
set -eu
HOTEL=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$HOTEL/env-hotel.sh"
KEB=$1; SK=$2; OUT=$3; ID=$4
RPS=${RPS:-370}; SEBELUM=${SEBELUM:-45}; LAMA=${LAMA:-120}; SESUDAH=${SESUDAH:-60}
svc=${SK%%:*}; sisa=${SK#*:}; jenis=${sisa%%:*}; inten=${sisa#*:}
c=$(( (RPS + 19) / 20 )); [ $c -lt 4 ] && c=4
TOTAL=$((SEBELUM + LAMA + SESUDAH))
mkdir -p "$OUT"
[ -f "$OUT/run.csv" ] || echo "id,kebijakan,skenario,mulai_unix,selesai_unix,kode_wrk,restart_sebelum,restart_sesudah,replika_akhir" > "$OUT/run.csv"
restart_total() { kubectl -n "$NAMESPACE" get pods -l io.kompose.service \
  -o jsonpath='{range .items[*]}{.status.containerStatuses[0].restartCount}{"\n"}{end}' | awk '{s+=$1} END{print s+0}'; }

sh "$HOTEL/scripts/reset-hotel.sh" >/dev/null
case "$KEB" in
  hpa50) kubectl apply -f "$HOTEL/k8s/hpa/hpa-cpu-500.yaml" >/dev/null; MODE=statis ;;
  hpa70) kubectl apply -f "$HOTEL/k8s/hpa/hpa-cpu-700.yaml" >/dev/null; MODE=statis ;;
  statis|naif|lokalisasi) MODE=$KEB ;;
  *) echo "kebijakan tidak dikenal: $KEB" >&2; exit 2 ;;
esac
kubectl -n "$NAMESPACE" exec deploy/wrk2 -- wrk -D exp -t 4 -c "$c" -d 60s -R 100 \
  -s /skrip/mixed-workload_type_1.lua http://frontend.hotel-res.svc.cluster.local:5000 >/dev/null 2>&1 || true
sleep 20

rs0=$(restart_total); t0=$(date +%s)
python3 -I "$HOTEL/autoscaler/autoscaler.py" "$MODE" "$OUT/$ID.autoscaler.csv" "$TOTAL" 2> "$OUT/$ID.autoscaler.err" &
A=$!
kode=0
kubectl -n "$NAMESPACE" exec deploy/wrk2 -- wrk -D exp -t 4 -c "$c" -d "${TOTAL}s" -L -R "$RPS" \
  -s /skrip/mixed-workload_type_1.lua http://frontend.hotel-res.svc.cluster.local:5000 > "$OUT/$ID.wrk.txt" 2>&1 &
W=$!
sleep "$SEBELUM"
sh "$HOTEL/scripts/injeksi.sh" "$svc" "$jenis" "$inten" "$LAMA" "$OUT/injeksi.csv"
wait $W || kode=$?
wait $A || true
t1=$(date +%s)
rep=$(kubectl -n "$NAMESPACE" get deploy search geo rate reservation profile -o jsonpath='{range .items[*]}{.metadata.name}={.status.replicas} {end}')
echo "$ID,$KEB,$SK,$t0,$t1,$kode,$rs0,$(restart_total),$rep" >> "$OUT/run.csv"
echo "$ID $KEB $SK kode=$kode $(grep -E '^ +99.000%' "$OUT/$ID.wrk.txt" | tr -s ' ') replika: $rep"
