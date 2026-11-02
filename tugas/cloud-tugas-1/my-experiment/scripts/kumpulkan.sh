#!/bin/sh
# Tarik metrik Prometheus untuk satu run memakai collect.py repo + queries/metrics.env.
# Pemakaian: sh scripts/kumpulkan.sh results/<id-run>
set -eu
ME=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$ME/env.sh"
OUT=${1:?Pemakaian: kumpulkan.sh results/<id-run>}
python3 "$COLLECT" --experiment "$OUT" --prometheus-url "$PROMETHEUS_URL" \
  --namespace "$NAMESPACE" --queries "$ME/queries/metrics.env" --app rekap-suara
