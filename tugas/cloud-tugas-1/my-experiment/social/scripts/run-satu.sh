#!/bin/sh
# Satu run eksperimen utama: reset -> pasang kebijakan -> warm-up -> beban tetap + injeksi -> simpan bukti.
#
# Pemakaian: sh scripts/run-satu.sh <kebijakan> <svc:jenis:intensitas> <folder_keluaran> <id_run>
#   kebijakan: statis | hpa50 | hpa70 | naif | lokalisasi | throttle | trim
#              [Eksp. 4] naif2 | lokalisasi2 | throttle2 | trim2 = kebijakan yang sama dengan langkah x2 (LANGKAH=ganda)
#   [Eksp. 4] LIMIT_AWAL_M (bawaan 1000): limit CPU awal 11 service; gangguan "semua:beban:<RPS tambahan>" = lonjakan beban
#   skenario : svc:jenis:intensitas, atau beberapa gangguan serentak digabung "+" (Eksp. 3),
#              mis. text:net:5+media:cpu:1 (semua mulai bersamaan; tiap gangguan dicatat satu baris di injeksi.csv)
# Semua kebijakan menjalankan autoscaler.py (statis/HPA dalam mode "statis" = hanya mencatat fitur),
# sehingga log per jendela tersedia dengan format yang sama untuk semua kebijakan.
set -eu
SOCIAL=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$SOCIAL/env-social.sh"
KEB=$1; SK=$2; OUT=$3; ID=$4
RPS=${RPS:?RPS wajib (dari F1)}; SEBELUM=${SEBELUM:-45}; LAMA=${LAMA:-120}; SESUDAH=${SESUDAH:-60}
c=$(( (RPS + 19) / 20 )); [ $c -lt 4 ] && c=4
TOTAL=$((SEBELUM + LAMA + SESUDAH))
mkdir -p "$OUT"
[ -f "$OUT/run.csv" ] || echo "id,kebijakan,skenario,mulai_unix,selesai_unix,kode_wrk,restart_sebelum,restart_sesudah,replika_akhir" > "$OUT/run.csv"
restart_total() { kubectl -n "$NAMESPACE" get pods -l service \
  -o jsonpath='{range .items[*]}{.status.containerStatuses[0].restartCount}{"\n"}{end}' | awk '{s+=$1} END{print s+0}'; }

sh "$SOCIAL/scripts/reset-social.sh" >/dev/null
case "$KEB" in
  hpa50) kubectl apply -f "$SOCIAL/k8s/hpa/hpa-cpu-500.yaml" >/dev/null; MODE=statis ;;
  hpa70) kubectl apply -f "$SOCIAL/k8s/hpa/hpa-cpu-700.yaml" >/dev/null; MODE=statis ;;
  statis|naif|lokalisasi|throttle|trim) MODE=$KEB ;;
  naif2|lokalisasi2|throttle2|trim2) MODE=${KEB%2}; export LANGKAH=ganda ;;   # [Eksp. 4] langkah x2
  *) echo "kebijakan tidak dikenal: $KEB" >&2; exit 2 ;;
esac
if [ "${LIMIT_AWAL_M:-1000}" != 1000 ]; then   # [Eksp. 4] limit awal disesuaikan beban (in-place, tanpa restart)
  export LIMIT_AWAL_M
  for p in $(kubectl -n "$NAMESPACE" get pods -l service -o name | grep -- '-service-'); do
    n=${p#pod/}; n=${n%-*-*}
    kubectl -n "$NAMESPACE" patch "$p" --subresource resize --type merge -p \
      "{\"spec\":{\"containers\":[{\"name\":\"$n\",\"resources\":{\"requests\":{\"cpu\":\"100m\"},\"limits\":{\"cpu\":\"${LIMIT_AWAL_M}m\"}}}]}}" >/dev/null
  done
fi
kubectl -n "$NAMESPACE" exec deploy/wrk2 -- wrk -D exp -t 4 -c "$c" -d 60s -R 50 \
  -s /skrip/compose-post.lua http://nginx-thrift:8080/wrk2-api/post/compose >/dev/null 2>&1 || true
sleep 20

rs0=$(restart_total); t0=$(date +%s)
python3 -I "$SOCIAL/autoscaler/autoscaler.py" "$MODE" "$OUT/$ID.autoscaler.csv" "$TOTAL" 2> "$OUT/$ID.autoscaler.err" &
A=$!
kode=0
kubectl -n "$NAMESPACE" exec deploy/wrk2 -- wrk -D exp -t 4 -c "$c" -d "${TOTAL}s" -L -R "$RPS" \
  -s /skrip/compose-post.lua http://nginx-thrift:8080/wrk2-api/post/compose > "$OUT/$ID.wrk.txt" 2>&1 &
W=$!
sleep "$SEBELUM"
[ -f "$OUT/injeksi.csv" ] || echo "service,jenis,intensitas,mulai_unix,selesai_unix,pod_terkena" > "$OUT/injeksi.csv"
PID_INJ=""
for g in $(echo "$SK" | tr '+' ' '); do
  svc=${g%%:*}; sisa=${g#*:}; jenis=${sisa%%:*}; inten=${sisa#*:}
  sh "$SOCIAL/scripts/injeksi.sh" "$svc" "$jenis" "$inten" "$LAMA" "$OUT/injeksi.csv" &
  PID_INJ="$PID_INJ $!"
done
for j in $PID_INJ; do wait "$j"; done
wait $W || kode=$?
wait $A || true
t1=$(date +%s)
rep=$(kubectl -n "$NAMESPACE" get deploy -l service -o jsonpath='{range .items[?(@.status.replicas>1)]}{.metadata.name}={.status.replicas} {end}')
echo "$ID,$KEB,$SK,$t0,$t1,$kode,$rs0,$(restart_total),$rep" >> "$OUT/run.csv"
echo "$ID $KEB $SK kode=$kode $(grep -E '^ +99.000%' "$OUT/$ID.wrk.txt" | tr -s ' ') replika: $rep"
