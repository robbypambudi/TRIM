# Variabel bersama untuk skrip hotel/. Skrip mengisi HOTEL (folder hotel/) lalu: . "$HOTEL/env-hotel.sh"
# Shell interaktif dari folder hotel/:  HOTEL=$(pwd) . ./env-hotel.sh
ME="$HOTEL/.."
. "$ME/env.sh"                                  # KUBECONFIG, PATH kind/kubectl repo, HOST_IP, PROMETHEUS_URL
export NAMESPACE=hotel-res
DSB="$ME/../eksternal/DeathStarBench"           # clone DeathStarBench (tidak di-commit)
DSB_COMMIT=6ecb097                              # commit yang dipakai; dicek di setup-hotel.sh
IMAGE_HR="hotel-reservation-inj:$DSB_COMMIT"    # dibangun dari source commit di atas + stress-ng + iproute2
IMAGE_WRK2="wrk2-hotel:$DSB_COMMIT-p10"
URL_FRONTEND="http://hotel.$HOST_IP.sslip.io:$INGRESS_PORT"
URL_JAEGER="http://jaeger.$HOST_IP.sslip.io:$INGRESS_PORT"
# Sampling Jaeger: bawaan DeathStarBench 0,01. Nilai final ditetapkan di F1 setelah overhead diukur.
JAEGER_SAMPLE_RATIO="${JAEGER_SAMPLE_RATIO:-0.1}"
