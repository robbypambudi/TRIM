# Variabel bersama untuk skrip social/. Skrip mengisi SOCIAL (folder social/) lalu: . "$SOCIAL/env-social.sh"
# Shell interaktif dari folder social/:  SOCIAL=$(pwd) . ./env-social.sh
ME="$SOCIAL/.."
. "$ME/env.sh"                                  # KUBECONFIG, PATH kind/kubectl/helm repo, HOST_IP, PROMETHEUS_URL
export NAMESPACE=social-net
DSB="$ME/../eksternal/DeathStarBench"           # clone DeathStarBench (tidak di-commit)
DSB_COMMIT=6ecb097                              # commit yang sama dengan studi kasus Hotel
IMAGE_SN="social-network-inj:$DSB_COMMIT"       # dibangun dari source commit di atas + stress-ng + iproute2
IMAGE_BERKAS="social-network-berkas:$DSB_COMMIT" # skrip Lua/halaman nginx dari commit di atas (ganti git clone fork)
IMAGE_WRK2="wrk2-social:$DSB_COMMIT-p10"
URL_FRONTEND="http://social.$HOST_IP.sslip.io:$INGRESS_PORT"
URL_JAEGER="http://jaeger-sn.$HOST_IP.sslip.io:$INGRESS_PORT"
JAEGER_SAMPLE_RATIO="${JAEGER_SAMPLE_RATIO:-0.1}"  # sama dengan Hotel (overhead diukur di F1b Hotel)
