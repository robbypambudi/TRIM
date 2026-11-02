#!/bin/sh
# Fase 0/1: siapkan namespace, PostgreSQL + skema, image rekap-suara, agregasi + flusher, ingress, ServiceMonitor.
# Aman dijalankan ulang. Pemakaian: sh scripts/setup.sh
set -eu
ME=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$ME/env.sh"

echo "== Namespace + PostgreSQL"
kubectl apply -f "$ME/k8s/namespace.yaml"
# Image postgres ditarik langsung oleh node: `kind load` gagal untuk image multi-platform
# ("content digest ... not found"), jadi hanya image aplikasi sendiri yang dimuat lewat kind.
kubectl apply -f "$ME/k8s/postgres.yaml"
kubectl -n "$NAMESPACE" rollout status deploy/postgres --timeout=180s
i=0; until kubectl -n "$NAMESPACE" exec deploy/postgres -- pg_isready -U rekap -d rekap >/dev/null 2>&1; do
  i=$((i + 1)); [ "$i" -ge 60 ] && { echo "PostgreSQL tidak siap" >&2; exit 1; }; sleep 2
done
# Image postgres membuat database lalu restart sekali; tunggu sampai benar-benar menerima query.
i=0; until psql_rekap -c "SELECT 1" >/dev/null 2>&1; do i=$((i + 1)); [ "$i" -ge 30 ] && exit 1; sleep 2; done

echo "== Skema + data wilayah"
psql_rekap < "$ME/db/skema.sql"
psql_rekap -Atc "SELECT tingkat, count(*) FROM wilayah GROUP BY 1 ORDER BY 1"

echo "== Image $IMAGE"
docker build -q -t "$IMAGE" "$ME/app"
kind load docker-image "$IMAGE" --name "$CLUSTER_NAME"

echo "== Layanan, ingress, ServiceMonitor"
kubectl apply -f "$ME/k8s/layanan.yaml" -f "$ME/k8s/ingress.yaml" -f "$ME/k8s/servicemonitor.yaml"
kubectl -n "$NAMESPACE" rollout restart deploy/agregasi deploy/flusher   # memakai image yang baru dimuat
kubectl -n "$NAMESPACE" rollout status deploy/agregasi --timeout=180s
kubectl -n "$NAMESPACE" rollout status deploy/flusher --timeout=180s

echo "== Uji asap"
i=0; until curl -fsS "$URL_BASE/unggah"; do
  i=$((i + 1)); [ "$i" -ge 20 ] && { echo "uji asap gagal" >&2; exit 1; }; sleep 3
done; echo
kubectl -n "$NAMESPACE" get pods -o wide
