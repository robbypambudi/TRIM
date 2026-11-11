#!/bin/sh
# Uji asap Social Network: kirim satu postingan, baca timeline, pastikan trace compose-post masuk ke Jaeger.
set -eu
SOCIAL=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$SOCIAL/env-social.sh"
echo "compose: $(curl -fsS -X POST "$URL_FRONTEND/wrk2-api/post/compose" \
  -d 'username=username_1&user_id=1&text=uji asap @username_2 http://contoh.id&media_ids=[]&media_types=[]&post_type=0')"
echo "home-timeline: $(curl -fsS "$URL_FRONTEND/wrk2-api/home-timeline/read?user_id=2&start=0&stop=3" | head -c 200)"
sleep 3
echo "layanan di Jaeger: $(curl -fsS "$URL_JAEGER/api/services")"
