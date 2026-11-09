#!/bin/sh
# Mengembalikan Hotel Reservation ke kondisi awal (aturan O10): restart semua Deployment SUT
# sehingga MongoDB (emptyDir) di-seed ulang, cache memcached kosong, dan trace Jaeger terhapus.
# wrk2 tidak di-restart. Keluar dengan kode 1 bila SUT tidak siap dalam batas waktu.
set -eu
HOTEL=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$HOTEL/env-hotel.sh"
SEL=io.kompose.service   # label yang dimiliki semua Deployment DeathStarBench, tidak dimiliki wrk2

# Hapus HPA dan kembalikan replika ke 1 (O10). Limit CPU hasil in-place resize kembali ke spec
# Deployment (1 core) karena pod dibuat ulang di bawah.
kubectl -n "$NAMESPACE" delete hpa --all --ignore-not-found >/dev/null
kubectl -n "$NAMESPACE" scale deploy -l "$SEL" --replicas=1 >/dev/null

# Restart berurutan mengikuti dependensi. Bila semua di-restart bersamaan, resolver consul di
# frontend bisa macet memegang IP pod lama ("bad resolver state", diamati 9 Nov 2026).
tahap() { # nama deployment dipisah spasi
  for d in "$@"; do kubectl -n "$NAMESPACE" rollout restart "deploy/$d" >/dev/null; done
  for d in "$@"; do kubectl -n "$NAMESPACE" rollout status "deploy/$d" --timeout=300s >/dev/null; done
}
tahap consul jaeger mongodb-geo mongodb-profile mongodb-rate mongodb-recommendation mongodb-reservation \
      mongodb-user memcached-profile memcached-rate memcached-reserve
tahap geo rate profile reservation user recommendation
tahap search
tahap frontend
n=$(kubectl -n "$NAMESPACE" get deploy -l "$SEL" --no-headers | wc -l)
[ "$n" = 19 ] || { echo "reset: jumlah Deployment $n, bukan 19; daftar tahap perlu diperbarui" >&2; exit 1; }
# Tunggu sampai service saling terdaftar di consul dan keempat jalur menjawab.
i=0
until curl -fsS "$URL_FRONTEND/hotels?inDate=2015-04-09&outDate=2015-04-10&lat=37.7749&lon=-122.4194" >/dev/null 2>&1 &&
      curl -fsS "$URL_FRONTEND/recommendations?require=rate&lat=37.7749&lon=-122.4194" >/dev/null 2>&1; do
  i=$((i + 1)); [ $i -gt 60 ] && { echo "reset: SUT tidak siap" >&2; exit 1; }
  sleep 2
done
# Pod lama yang sedang Terminating tidak dihitung.
until [ "$(kubectl -n "$NAMESPACE" get pods -l "$SEL" --no-headers | grep -vc Running)" = 0 ]; do sleep 2; done
echo "reset selesai $(date -u +%FT%TZ)"
