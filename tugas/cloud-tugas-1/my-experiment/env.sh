# Variabel bersama untuk semua skrip my-experiment.
# Skrip mengisi ME (folder my-experiment) lalu: . "$ME/env.sh"
# Untuk shell interaktif dari folder my-experiment:  ME=$(pwd) . ./env.sh
REPO="$ME/../cloud2023/kubernetes"
export KUBECONFIG="$REPO/setup-cluster/kind/kubeconfig"   # ~/.kube/config tidak cocok dengan sertifikat cluster sekarang
export PATH="$REPO/bin:$PATH"                              # kind, kubectl, helm dari repo
export HOST_IP=127.0.0.1
export CLUSTER_NAME=mylab99
export NAMESPACE=rekap-suara
INGRESS_PORT=8080                                          # port 80 Windows dipakai HTTP.sys
export PROMETHEUS_URL="http://prometheus.$HOST_IP.sslip.io:$INGRESS_PORT"
URL_BASE="http://rekap.$HOST_IP.sslip.io:$INGRESS_PORT"
LOADGEN="$REPO/research/cloud-dynamics-experiments/loadgen/loadgen.py"
COLLECT="$REPO/research/cloud-dynamics-metrics/collector/collect.py"
IMAGE=rekap-suara/app:latest
psql_rekap() { kubectl -n "$NAMESPACE" exec -i deploy/postgres -- psql -U rekap -d rekap -v ON_ERROR_STOP=1 -q "$@"; }
