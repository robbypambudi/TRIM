#!/bin/sh
# F1 Kapasitas: ramp wrk2 tanpa injeksi untuk mencari knee, service yang jenuh lebih dulu, dan dasar SLO.
#
# Setiap ulangan: reset SUT -> warm-up -> langkah RPS naik berurutan.
# Urutan langkah sengaja naik (bukan acak) karena tujuan F1 mencari knee, bukan menguji hipotesis;
# karena itu SUT di-reset di awal setiap ulangan dan efek urutan dicek lewat drift antarulangan.
# Metrik Prometheus (CPU, throttling per container, CPU host) ditarik kemudian oleh analisis/f1.py
# berdasarkan cap waktu di langkah.csv.
#
# Pemakaian: sh scripts/f1-ramp.sh [ulangan] 2>&1 | tee results/f1.log
set -eu
HOTEL=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$HOTEL/env-hotel.sh"

ULANGAN=${1:-3}
LANGKAH=${LANGKAH:-"100 200 300 400 500 600 650 700 750 800 850 900 1000"}
DURASI=${DURASI:-60}          # detik per langkah
JEDA=${JEDA:-30}              # detik tenang antarlangkah (sisa request selesai)
WARMUP_RPS=100; WARMUP_DURASI=60
SKRIP=/skrip/mixed-workload_type_1.lua   # skrip asli DeathStarBench (lihat k8s/PENYESUAIAN.md T1)
TARGET=http://frontend.hotel-res.svc.cluster.local:5000
OUT="$HOTEL/results/f1-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$OUT"

koneksi() { c=$(( ($1 + 19) / 20 )); [ $c -lt 4 ] && c=4; echo $c; }   # lihat PENYESUAIAN.md: artefak timeout
restart_total() { kubectl -n "$NAMESPACE" get pods -l io.kompose.service \
  -o jsonpath='{range .items[*]}{.status.containerStatuses[0].restartCount}{"\n"}{end}' | awk '{s+=$1} END{print s+0}'; }
jumlah_reservasi() { kubectl -n "$NAMESPACE" exec deploy/mongodb-reservation -- \
  mongo --quiet reservation-db --eval 'db.reservation.count()' 2>/dev/null || echo NA; }
wrk2() { # $1=RPS $2=durasi $3=berkas keluaran; mengembalikan kode keluar wrk
  kubectl -n "$NAMESPACE" exec deploy/wrk2 -- wrk -D exp -t 4 -c "$(koneksi "$1")" -d "${2}s" -L -R "$1" \
    -s "$SKRIP" "$TARGET" > "$3" 2>&1; }

# Catat kondisi awal: versi, setelan, beban lain di cluster.
{
  echo "mulai: $(date -u +%FT%TZ)"
  echo "git: $(git -C "$HOTEL" rev-parse HEAD) (dirty: $(git -C "$HOTEL" status --porcelain . | wc -l) berkas)"
  echo "DSB_COMMIT=$DSB_COMMIT JAEGER_SAMPLE_RATIO(deploy)=$(kubectl -n "$NAMESPACE" get deploy geo \
    -o jsonpath='{.spec.template.spec.containers[0].env[?(@.name=="JAEGER_SAMPLE_RATIO")].value}')"
  echo "ULANGAN=$ULANGAN LANGKAH=$LANGKAH DURASI=$DURASI JEDA=$JEDA SKRIP=$SKRIP"
} > "$OUT/setelan.txt"
kubectl top pods -A --sort-by=cpu > "$OUT/top-awal.txt" 2>&1 || true
echo "ulangan,rps,koneksi,mulai_unix,selesai_unix,kode_wrk,percobaan,restart_sebelum,restart_sesudah,reservasi_sesudah" > "$OUT/langkah.csv"

for u in $(seq 1 "$ULANGAN"); do
  echo "== ulangan $u: reset"; sh "$HOTEL/scripts/reset-hotel.sh"
  kubectl -n "$NAMESPACE" get pods -o wide > "$OUT/pods-u$u.txt"
  wrk2 "$WARMUP_RPS" "$WARMUP_DURASI" "$OUT/u$u-warmup.txt" || true
  sleep "$JEDA"
  for r in $LANGKAH; do
    rs0=$(restart_total)
    for p in 1 2; do   # O6: kegagalan loadgen (mis. assertion wrk2) diulang sekali dan dicatat
      t0=$(date +%s); kode=0; wrk2 "$r" "$DURASI" "$OUT/u$u-r$r.txt" || kode=$?; t1=$(date +%s)
      [ $kode = 0 ] && break
      cp "$OUT/u$u-r$r.txt" "$OUT/u$u-r$r-gagal$p.txt"
    done
    sleep "$JEDA"
    rs1=$(restart_total)
    echo "$u,$r,$(koneksi "$r"),$t0,$t1,$kode,$p,$rs0,$rs1,$(jumlah_reservasi)" >> "$OUT/langkah.csv"
    echo "u$u R=$r kode=$kode restart=$rs0->$rs1 $(grep -E '^ +99.000%' "$OUT/u$u-r$r.txt" | tr -s ' ')"
  done
done
echo "selesai: $(date -u +%FT%TZ)" >> "$OUT/setelan.txt"
echo "Hasil: $OUT"
