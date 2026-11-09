#!/bin/sh
# F0: bangun image dari source DeathStarBench (commit dipatok), muat ke kind, deploy 19 pod + wrk2, uji asap.
# Aman dijalankan ulang. Pemakaian (dari folder hotel/): sh scripts/setup-hotel.sh 2>&1 | tee setup.log
set -eu
HOTEL=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$HOTEL/env-hotel.sh"
BUKTI="$HOTEL/results/f0-$(date -u +%Y%m%dT%H%M%SZ)"; mkdir -p "$BUKTI"

echo "== Prasyarat"
docker version --format 'docker server {{.Server.Version}}'
kind get clusters | grep -qx "$CLUSTER_NAME" || { echo "cluster $CLUSTER_NAME tidak ada" >&2; exit 1; }
kubectl get nodes -o wide
nyata=$(git -C "$DSB" rev-parse --short=7 HEAD)
[ "$nyata" = "$DSB_COMMIT" ] || { echo "DeathStarBench di $nyata, bukan $DSB_COMMIT" >&2; exit 1; }
echo "DeathStarBench $nyata"

echo "== Image"
docker build -q -t "hotel-reservation-src:$DSB_COMMIT" "$DSB/hotelReservation"
docker build -q --build-arg BASE="hotel-reservation-src:$DSB_COMMIT" -t "$IMAGE_HR" \
  -f "$HOTEL/images/Dockerfile.injektor" "$HOTEL/images"
# wrk2 dibangun dari salinan source + patch jam monotonic (P10, wrk2/wrk2-monotonic.patch).
BUILD_WRK2=$(mktemp -d); trap 'rm -rf "$BUILD_WRK2"' EXIT
cp -r "$DSB/wrk2/." "$BUILD_WRK2/"
patch -d "$BUILD_WRK2" -p1 < "$HOTEL/wrk2/wrk2-monotonic.patch"
docker build -q -t "wrk2-dsb:$DSB_COMMIT-p10" "$BUILD_WRK2"
# Salinan skrip asli harus identik dengan DeathStarBench; versi -t1 hanya berbeda di get_user() (wrk2/t1.diff).
cmp "$DSB/hotelReservation/wrk2/scripts/hotel-reservation/mixed-workload_type_1.lua" "$HOTEL/wrk2/mixed-workload_type_1.lua"
docker build -q --build-arg BASE="wrk2-dsb:$DSB_COMMIT-p10" -t "$IMAGE_WRK2" \
  -f "$HOTEL/images/Dockerfile.wrk2" "$HOTEL/wrk2"
kind load docker-image "$IMAGE_HR" "$IMAGE_WRK2" --name "$CLUSTER_NAME"
docker image inspect --format '{{.RepoTags}} {{.Id}}' "$IMAGE_HR" "$IMAGE_WRK2" | tee "$BUKTI/image-id.txt"

echo "== Manifest (sampling Jaeger $JAEGER_SAMPLE_RATIO)"
uv run --quiet --with pyyaml==6.0.2 python -I "$HOTEL/gen_manifests.py" \
  "$DSB/hotelReservation/kubernetes" "$IMAGE_HR" "$JAEGER_SAMPLE_RATIO"
kubectl apply -f "$HOTEL/k8s/tambahan/namespace.yaml"
kubectl apply -f "$HOTEL/k8s/generated/" -f "$HOTEL/k8s/tambahan/ingress.yaml" -f "$HOTEL/k8s/tambahan/wrk2.yaml"
for d in $(kubectl -n "$NAMESPACE" get deploy -o name); do
  kubectl -n "$NAMESPACE" rollout status "$d" --timeout=300s
done
kubectl -n "$NAMESPACE" get pods -o wide | tee "$BUKTI/pods.txt"
# Digest image pihak ketiga yang benar-benar dipakai node (untuk reproduksibilitas).
kubectl -n "$NAMESPACE" get pods -o jsonpath='{range .items[*]}{range .status.containerStatuses[*]}{.image}{" "}{.imageID}{"\n"}{end}{end}' \
  | sort -u | tee "$BUKTI/image-digest.txt"

sh "$HOTEL/scripts/uji-asap.sh" | tee "$BUKTI/uji-asap.txt"
echo "Bukti F0 di $BUKTI"
