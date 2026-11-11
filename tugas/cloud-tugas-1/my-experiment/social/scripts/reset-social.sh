#!/bin/sh
# Mengembalikan Social Network ke kondisi awal sebelum setiap run (padanan reset-hotel.sh, aturan O10).
# - HPA dihapus, replika = 1, limit CPU kembali ke spec Deployment (pod dibuat ulang).
# - DIRESTART: 11 service, nginx-thrift, Jaeger (trace lama hilang), dan database yang terisi oleh POST /compose
#   (post-storage, user-timeline, home-timeline, url-shorten). Database tanpa volume, jadi isinya kosong lagi.
# - TIDAK direstart: user-mongodb/memcached, social-graph-mongodb/redis, media-*. Isinya (962 pengguna dan graf
#   socfb-Reed98) hanya dibaca oleh /compose, sehingga tetap sama antar-run tanpa perlu diisi ulang.
set -eu
SOCIAL=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$SOCIAL/env-social.sh"
SVC="compose-post-service home-timeline-service media-service post-storage-service social-graph-service
text-service unique-id-service url-shorten-service user-mention-service user-service user-timeline-service"
DB="post-storage-mongodb post-storage-memcached user-timeline-mongodb user-timeline-redis home-timeline-redis
url-shorten-mongodb url-shorten-memcached"

kubectl -n "$NAMESPACE" delete hpa --all --ignore-not-found >/dev/null
for d in $SVC; do kubectl -n "$NAMESPACE" scale "deploy/$d" --replicas=1 >/dev/null; done
tahap() {
  for d in "$@"; do kubectl -n "$NAMESPACE" rollout restart "deploy/$d" >/dev/null; done
  for d in "$@"; do kubectl -n "$NAMESPACE" rollout status "deploy/$d" --timeout=300s >/dev/null; done
}
# shellcheck disable=SC2086
tahap jaeger $DB
# shellcheck disable=SC2086
tahap $SVC
tahap nginx-thrift
i=0
until curl -fsS -o /dev/null -X POST "$URL_FRONTEND/wrk2-api/post/compose" \
  -d 'username=username_1&user_id=1&text=reset&media_ids=[]&media_types=[]&post_type=0' 2>/dev/null; do
  i=$((i + 1)); [ $i -gt 60 ] && { echo "reset: SUT tidak siap" >&2; exit 1; }
  sleep 2
done
until [ "$(kubectl -n "$NAMESPACE" get pods --no-headers | grep -vc ' Running ')" = 0 ]; do sleep 2; done
echo "reset selesai $(date -u +%FT%TZ)"
