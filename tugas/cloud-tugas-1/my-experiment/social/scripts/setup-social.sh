#!/bin/sh
# S-F0: bangun image Social Network dari source DeathStarBench (commit dipatok), muat ke kind, deploy lewat helm
# (dengan override k8s/values-eksperimen.yaml), isi graf sosial socfb-Reed98, uji asap.
# Aman dijalankan ulang. Pemakaian (dari folder social/): sh scripts/setup-social.sh 2>&1 | tee setup.log
# Catatan: jalankan hanya saat studi kasus Hotel tidak sedang diukur (build C++ memakai semua core).
set -eu
SOCIAL=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$SOCIAL/env-social.sh"
BUKTI="$SOCIAL/results/f0-$(date -u +%Y%m%dT%H%M%SZ)"; mkdir -p "$BUKTI"
SN="$DSB/socialNetwork"

echo "== Prasyarat"
docker version --format 'docker server {{.Server.Version}}'
kind get clusters | grep -qx "$CLUSTER_NAME" || { echo "cluster $CLUSTER_NAME tidak ada" >&2; exit 1; }
nyata=$(git -C "$DSB" rev-parse --short=7 HEAD)
[ "$nyata" = "$DSB_COMMIT" ] || { echo "DeathStarBench di $nyata, bukan $DSB_COMMIT" >&2; exit 1; }
for f in compose-post.lua mixed-workload.lua read-home-timeline.lua read-user-timeline.lua; do
  cmp "$SN/wrk2/scripts/social-network/$f" "$SOCIAL/wrk2/$f"   # skrip beban identik dengan asli
done

echo "== Image"
[ -n "${LEWATI_BUILD:-}" ] || docker build -q -t "social-network-src:$DSB_COMMIT" "$SN"
docker build -q --build-arg BASE="social-network-src:$DSB_COMMIT" -t "$IMAGE_SN" \
  -f "$SOCIAL/images/Dockerfile.injektor" "$SOCIAL/images"
docker build -q -t "$IMAGE_BERKAS" -f "$SOCIAL/images/Dockerfile.berkas" "$SN"
docker image inspect "wrk2-dsb:$DSB_COMMIT-p10" >/dev/null   # dibangun oleh hotel/scripts/setup-hotel.sh (patch P10)
docker build -q --build-arg BASE="wrk2-dsb:$DSB_COMMIT-p10" -t "$IMAGE_WRK2" \
  -f "$SOCIAL/images/Dockerfile.wrk2" "$SOCIAL/wrk2"
kind load docker-image "$IMAGE_SN" "$IMAGE_BERKAS" "$IMAGE_WRK2" --name "$CLUSTER_NAME"
docker image inspect --format '{{.RepoTags}} {{.Id}}' "$IMAGE_SN" "$IMAGE_BERKAS" "$IMAGE_WRK2" | tee "$BUKTI/image-id.txt"

echo "== Manifest (sampling Jaeger $JAEGER_SAMPLE_RATIO)"
kubectl create namespace "$NAMESPACE" --dry-run=client -o yaml | kubectl apply -f -
helm template sn "$SN/helm-chart/socialnetwork" -n "$NAMESPACE" -f "$SOCIAL/k8s/values-eksperimen.yaml" \
  --set global.jaeger.samplerParam="$JAEGER_SAMPLE_RATIO" \
  | uv run --quiet --with pyyaml==6.0.2 python -I "$SOCIAL/k8s/rapikan.py" > "$SOCIAL/k8s/generated.yaml"
kubectl -n "$NAMESPACE" apply -f "$SOCIAL/k8s/generated.yaml"
kubectl apply -f "$SOCIAL/k8s/tambahan.yaml"
for d in $(kubectl -n "$NAMESPACE" get deploy -o name); do
  kubectl -n "$NAMESPACE" rollout status "$d" --timeout=600s
done
kubectl -n "$NAMESPACE" get pods -o wide | tee "$BUKTI/pods.txt"
kubectl -n "$NAMESPACE" get pods -o jsonpath='{range .items[*]}{range .status.containerStatuses[*]}{.image}{" "}{.imageID}{"\n"}{end}{end}' \
  | sort -u | tee "$BUKTI/image-digest.txt"

echo "== Graf sosial socfb-Reed98 (962 pengguna, 18.812 follow) + postingan awal"
until curl -fsS -o /dev/null "$URL_FRONTEND/"; do sleep 2; done
( cd "$SN" && uv run --quiet --python 3.12 --with aiohttp==3.10.10 python -I scripts/init_social_graph.py \
    --graph socfb-Reed98 --ip "social.$HOST_IP.sslip.io" --port "$INGRESS_PORT" --compose --limit 50 ) \
  | tail -n 5 | tee "$BUKTI/init-graf.txt"

sh "$SOCIAL/scripts/uji-asap.sh" | tee "$BUKTI/uji-asap.txt"
echo "Bukti S-F0 di $BUKTI"
