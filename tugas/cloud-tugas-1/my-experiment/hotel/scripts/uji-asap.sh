#!/bin/sh
# Uji asap F0: keempat endpoint, wrk2 singkat, trace di Jaeger, alat injeksi di container, metrik di Prometheus.
set -eu
HOTEL=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$HOTEL/env-hotel.sh"
gagal=0
cek() { if eval "$2" >/dev/null 2>&1; then echo "LULUS  $1"; else echo "GAGAL  $1"; gagal=1; fi; }

cek "GET /hotels"          "curl -fsS '$URL_FRONTEND/hotels?inDate=2015-04-09&outDate=2015-04-10&lat=37.7749&lon=-122.4194'"
cek "GET /recommendations" "curl -fsS '$URL_FRONTEND/recommendations?require=rate&lat=37.7749&lon=-122.4194'"
# Catatan: seed user bernama Cornell_<hex(angka)>, mis. user 1 = Cornell_31 (cmd/user/db.go). Lihat k8s/PENYESUAIAN.md.
cek "POST /user"           "curl -fsS -X POST '$URL_FRONTEND/user?username=Cornell_31&password=1111111111' | grep -q 'Login successfully'"
cek "POST /reservation"    "curl -fsS -X POST '$URL_FRONTEND/reservation?inDate=2015-04-09&outDate=2015-04-10&lat=37.7749&lon=-122.4194&hotelId=1&customerName=Cornell_31&username=Cornell_31&password=1111111111&number=1' | grep -q 'Reserve successfully'"

echo "== wrk2 20 detik @ 50 RPS (campuran bawaan)"
kubectl -n "$NAMESPACE" exec deploy/wrk2 -- wrk -D exp -t 2 -c 20 -d 20s -L -R 50 \
  -s /skrip/mixed-workload_type_1.lua http://frontend.hotel-res.svc.cluster.local:5000 | tail -25

sleep 5
cek "trace frontend ada di Jaeger" "curl -fsS '$URL_JAEGER/api/traces?service=frontend&limit=5' | grep -q traceID"
cek "stress-ng ada di container geo" "kubectl -n $NAMESPACE exec deploy/geo -- stress-ng --version"
cek "tc ada dan NET_ADMIN aktif di geo" "kubectl -n $NAMESPACE exec deploy/geo -- tc qdisc show dev eth0"
cek "CPU pod hotel-res ada di Prometheus" \
  "curl -fsS '$PROMETHEUS_URL/api/v1/query' --data-urlencode 'query=sum by (pod) (rate(container_cpu_usage_seconds_total{namespace=\"hotel-res\",container!=\"\"}[1m]))' | grep -q geo"
[ "$gagal" = 0 ] && echo "UJI ASAP LULUS" || { echo "UJI ASAP GAGAL"; exit 1; }
