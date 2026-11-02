#!/bin/sh
# Satu run: reset + atur mode -> warm-up -> pengukuran (loadgen repo) -> metadata -> cool-down -> kumpulkan metrik.
# Pemakaian: sh scripts/jalankan.sh scenarios/<skenario>.env A1|A2|A3 [ulangan]
# Format results/<id-run>/ sama dengan repo: workload.csv, measurement-window.env, metadata.json, metrics/, combined.csv.
# Setiap run dimulai dengan pod agregasi baru (restart) dan diakhiri dengan menunggu sampai server berhenti
# memproses request yang sudah ditinggal klien (request zombie); lamanya dicatat sebagai detik_sampai_tenang.
set -eu
ME=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$ME/env.sh"
SCEN=${1:?Pemakaian: jalankan.sh scenarios/<skenario>.env MODE [ulangan]}
MODE=${2:?mode A1|A2|A3}
REP=${3:-1}
case "$SCEN" in /*) ;; *) SCEN="$ME/$SCEN" ;; esac
. "$SCEN"
AGREGASI_REPLICAS=${AGREGASI_REPLICAS:-2}

# 1 jika server masih menyelesaikan request atau masih ada request in-flight (menurut Prometheus).
sibuk() {
  curl -s "$PROMETHEUS_URL/api/v1/query" --data-urlencode \
    "query=sum(rate(rekap_request_seconds_count{namespace=\"$NAMESPACE\"}[10s])) + sum(rekap_inflight{namespace=\"$NAMESPACE\"})" |
    python3 -c "import json,sys; r=json.load(sys.stdin)['data']['result']; print(1 if r and float(r[0]['value'][1]) > 0 else 0)"
}

ID="${NAME}-${MODE}-$(date -u +%Y%m%dT%H%M%SZ)-r${REP}"
OUT="$ME/results/$ID"
mkdir -p "$OUT"
cp "$SCEN" "$OUT/scenario.env"
echo "== $ID"

echo "Pod agregasi baru: $AGREGASI_REPLICAS replika"
kubectl -n "$NAMESPACE" scale deploy/agregasi --replicas="$AGREGASI_REPLICAS" >/dev/null
kubectl -n "$NAMESPACE" rollout restart deploy/agregasi >/dev/null
kubectl -n "$NAMESPACE" rollout status deploy/agregasi --timeout=180s >/dev/null
until [ "$(kubectl -n "$NAMESPACE" get pods -l app=agregasi --no-headers | grep -c ' Running ')" -eq "$AGREGASI_REPLICAS" ] &&
      [ "$(kubectl -n "$NAMESPACE" get pods -l app=agregasi --no-headers | wc -l)" -eq "$AGREGASI_REPLICAS" ]; do sleep 2; done
sh "$ME/scripts/atur-mode.sh" "$MODE"
kubectl -n "$NAMESPACE" get pods -o wide > "$OUT/pods-awal.txt"

echo "Warm-up ${WARMUP_SECONDS}s @ ${WARMUP_RPS} RPS"
python3 "$LOADGEN" --url "$URL_BASE/unggah" --profile constant --duration "$WARMUP_SECONDS" \
  --rps "$WARMUP_RPS" --timeout "$REQUEST_TIMEOUT" --discard-output

case "$PROFILE" in
  constant) set -- --rps "$RPS" ;;
  ramp)     set -- --start-rps "$START_RPS" --end-rps "$END_RPS" ;;
  burst)    set -- --base-rps "$BASE_RPS" --burst-rps "$BURST_RPS" --burst-start "$BURST_START" --burst-duration "$BURST_DURATION" ;;
  *) echo "PROFILE tidak didukung: $PROFILE" >&2; exit 1 ;;
esac

START=$(date +%s)
echo "Pengukuran mulai $START ($PROFILE, ${DURATION}s, ${LOADGEN_WORKERS} worker)"
python3 "$LOADGEN" --url "$URL_BASE/unggah" --profile "$PROFILE" --duration "$DURATION" \
  --timeout "$REQUEST_TIMEOUT" --sample-interval "$SAMPLE_INTERVAL" --workers "$LOADGEN_WORKERS" \
  --output "$OUT/workload.csv" "$@"
END=$(date +%s)

echo "Menunggu server tenang (request zombie habis)"
nol=0
while [ "$nol" -lt 2 ] && [ $(($(date +%s) - END)) -lt 180 ]; do
  sleep 5
  if [ "$(sibuk)" = 0 ]; then nol=$((nol + 1)); else nol=0; fi
done
TENANG=$(($(date +%s) - END - 10))   # dikurangi dua cek terakhir yang sudah tenang
echo "detik_sampai_tenang=$TENANG"

cat > "$OUT/measurement-window.env" <<WIN
EXPERIMENT_ID=$ID
MEASUREMENT_START_EPOCH=$START
MEASUREMENT_END_EPOCH=$END
SAMPLE_INTERVAL=$SAMPLE_INTERVAL
WIN

python3 - "$OUT/metadata.json" <<PY
import json, platform, sys
json.dump({
  "experiment_id": "$ID", "profile": "$PROFILE", "scenario": "$NAME", "mode": "$MODE",
  "target_url": "$URL_BASE/unggah", "host_ip": "$HOST_IP",
  "measurement_start_epoch": $START, "measurement_end_epoch": $END,
  "sample_interval_seconds": float("$SAMPLE_INTERVAL"), "warmup_seconds": $WARMUP_SECONDS,
  "cooldown_seconds": $COOLDOWN_SECONDS, "replicate": $REP, "loadgen_workers": $LOADGEN_WORKERS,
  "detik_sampai_tenang": $TENANG,
  "application": {"name": "rekap-suara", "architecture": "agregasi-$MODE",
                  "replicas": "agregasi=$AGREGASI_REPLICAS, flusher=1, postgres=1",
                  "cpu_request": "100m (postgres 500m)", "cpu_limit": "500m (postgres 2)",
                  "memory_request": "64Mi (postgres 256Mi)", "memory_limit": "256Mi (postgres 1Gi)"},
  "runtime": {"python": platform.python_version(), "platform": platform.platform()},
}, open(sys.argv[1], "w"), indent=2)
PY

echo "Cool-down ${COOLDOWN_SECONDS}s"
sleep "$COOLDOWN_SECONDS"
kubectl -n "$NAMESPACE" get pods -o wide > "$OUT/pods-akhir.txt"
psql_rekap -c "\pset footer off" -f - < "$ME/db/cek-total.sql" > "$OUT/cek-total.txt"
cat "$OUT/cek-total.txt"
sh "$ME/scripts/kumpulkan.sh" "$OUT"
echo "Selesai: $OUT"
