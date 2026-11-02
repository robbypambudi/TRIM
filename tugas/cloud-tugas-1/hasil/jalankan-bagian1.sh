#!/bin/sh
# Runbook Bagian 1 — menjalankan Cloud Experimental Environment (repo rm77/cloud2023) secara lokal di WSL2 + kind.
#
# STATUS: semua tahap sudah dijalankan 11–12 Okt 2026 (lihat hasil/bukti/ dan hasil/dataset/).
# Port 80 di Windows dipakai HTTP.sys, jadi ingress dipetakan ke host port 8080/8443.
#
# Pemakaian:
#   sh jalankan-bagian1.sh tools        # unduh kind/kubectl/helm/linkerd ke kubernetes/bin
#   sh jalankan-bagian1.sh cluster      # buat cluster kind + ingress (butuh sudo untuk sysctl)
#   sh jalankan-bagian1.sh monitoring   # kube-prometheus-stack (+ scrape interval 5s)
#   sh jalankan-bagian1.sh apps         # build, load, deploy, smoke-test cpu-bound & stateless-api
#   sh jalankan-bagian1.sh pilot        # 1 eksperimen constant singkat untuk cek pipeline
#   sh jalankan-bagian1.sh experiments  # matriks E1–E3 (cpu-bound), REPS replikasi (default 3)
#   sh jalankan-bagian1.sh collect      # tarik metrik Prometheus -> combined.csv
#   sh jalankan-bagian1.sh analyze      # statistik bawaan repo + grafik & indikator (analisis/output)
#   sh jalankan-bagian1.sh status       # ringkasan kondisi cluster & hasil
set -eu

HASIL=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
REPO="$HASIL/../cloud2023/kubernetes"
RESEARCH="$REPO/research"
KIND_DIR="$REPO/setup-cluster/kind"          # khusus kind: 1-create-cluster, 2-set-config, kubeconfig
SUP_DIR="$REPO/setup-cluster/supporting"     # generik (reorganisasi rm77, Okt 2026): 3-ingress, 4-cek, 5-prometheus, variables.sh
RESULTS="$RESEARCH/cloud-dynamics-experiments/results"

export HOST_IP=127.0.0.1
export CLUSTER_NAME=mylab99
export KUBECONFIG="$KIND_DIR/kubeconfig"
export PATH="$REPO/bin:$PATH"
REPS=${REPS:-3}
INGRESS_PORT=8080
export PROMETHEUS_URL="http://prometheus.$HOST_IP.sslip.io:$INGRESS_PORT"

say() { printf '\n=== %s ===\n' "$*"; }
need() { command -v "$1" >/dev/null 2>&1 || { echo "ERROR: '$1' tidak ditemukan. $2" >&2; exit 1; }; }

stage_tools() {
  say "Unduh tools ke $REPO/bin"
  (cd "$REPO/bin" && sh download.sh)
  kind version; kubectl version --client; helm version
}

stage_cluster() {
  need docker "Aktifkan Docker Desktop > Settings > Resources > WSL Integration."
  need kind "Jalankan tahap 'tools' dulu."
  say "Set HOST_IP lokal di supporting/variables.sh (asli: 10.28.84.254)"
  sed -i 's/^HOST_IP=10\.28\.84\.254$/HOST_IP=127.0.0.1/' "$SUP_DIR/variables.sh"
  say "Buat cluster (1 control-plane + 3 worker)"
  # inotify host sudah cukup (8192/1048576), jadi sysctl+sudo di 1-create-cluster.sh dilewati.
  sed -e 's/hostPort: 80$/hostPort: 8080/' -e 's/hostPort: 443$/hostPort: 8443/' "$KIND_DIR/cluster-config.yaml" > "$KIND_DIR/cluster-config.local.yaml"
  kind create cluster --name "$CLUSTER_NAME" --config "$KIND_DIR/cluster-config.local.yaml"
  (cd "$KIND_DIR" && sh 2-set-config.sh)
  say "Ingress nginx"
  (cd "$SUP_DIR" && sh 3-install-ingress.sh)   # memakai $KUBECONFIG
  sleep 20
  (cd "$SUP_DIR" && sh 4-cek-ingress.sh)
  kubectl get nodes -o wide
}

stage_monitoring() {
  say "kube-prometheus-stack"
  (cd "$SUP_DIR" && sh 5-install-prometheus.sh)
  say "Scrape interval 5s (default chart 30s terlalu kasar dibanding sampel loadgen 1s)"
  helm upgrade monitoring prometheus-community/kube-prometheus-stack -n monitoring --reuse-values \
    --set prometheus.prometheusSpec.scrapeInterval=5s --set kubelet.serviceMonitor.cAdvisorInterval=5s
  kubectl -n monitoring rollout status statefulset/prometheus-monitoring-kube-prometheus-prometheus --timeout=300s || true
  kubectl -n monitoring get prometheus -o jsonpath='{.items[0].spec.scrapeInterval}{"\n"}'
  # Prometheus butuh beberapa detik setelah rollout sebelum /-/ready = 200 (sebelumnya 503 → tahap gagal).
  i=0; until curl -fs -m 3 "$PROMETHEUS_URL/-/ready" >/dev/null || [ "$i" -ge 30 ]; do i=$((i + 1)); sleep 5; done
  (cd "$RESEARCH/cloud-dynamics-metrics" && sh scripts/check-prometheus.sh)
}

stage_apps() {
  for app in cpu-bound stateless-api; do
    say "Aplikasi $app"
    (cd "$RESEARCH/cloud-dynamics-applications" && sh scripts/build-and-load.sh "$app" && sh scripts/deploy.sh "$app")
    # ingress-nginx butuh beberapa detik untuk memuat Ingress baru (sebelumnya langsung 404).
    i=0; until curl -fsS "http://$app.$HOST_IP.sslip.io:$INGRESS_PORT/" 2>/dev/null; do
      i=$((i + 1)); [ "$i" -ge 20 ] && { echo "smoke test $app gagal" >&2; return 1; }; sleep 3
    done; echo
  done
  kubectl -n cloud-dynamics get pods,svc,ingress -o wide
}

run_one() { # $1=app $2=scenario-file $3=replicate
  APPLICATION_NAME=$1 APPLICATION_ARCHITECTURE=$1 REPLICATE=$3 \
  TARGET_URL="http://$1.$HOST_IP.sslip.io:$INGRESS_PORT/" \
    sh "$RESEARCH/cloud-dynamics-experiments/scripts/run-experiment.sh" "$2"
}

stage_pilot() {
  run_one cpu-bound "$RESEARCH/cloud-dynamics-experiments/scenarios/constant.env" 0
}

stage_experiments() {
  r=1
  while [ "$r" -le "$REPS" ]; do
    for sc in cpu-constant cpu-ramp cpu-burst; do
      say "Replikasi $r — $sc"
      # Reset state: restart pod agar tiap replikasi mulai dari kondisi yang sama.
      kubectl -n cloud-dynamics rollout restart deployment/cpu-bound
      kubectl -n cloud-dynamics rollout status deployment/cpu-bound --timeout=180s
      sleep 30
      run_one cpu-bound "$HASIL/scenarios/$sc.env" "$r"
    done
    r=$((r + 1))
  done
}

stage_collect() {
  for exp in "$RESULTS"/*/; do
    [ -f "$exp/measurement-window.env" ] || continue
    app=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['application']['name'])" "$exp/metadata.json")
    say "Collect $(basename "$exp") ($app)"
    (cd "$RESEARCH/cloud-dynamics-metrics" && sh scripts/collect-experiment.sh "$exp" "$app")
  done
}

stage_analyze() {
  # uv dipakai sebagai pengganti create-venv.sh (python3-venv/ensurepip tidak tersedia di WSL ini).
  need uv "Pasang uv: https://docs.astral.sh/uv/"
  A="$RESEARCH/cloud-dynamics-analysis-venv"
  [ -x "$A/.venv/bin/python" ] || { uv venv "$A/.venv" && uv pip install --python "$A/.venv/bin/python" -r "$A/requirements.txt"; }
  (cd "$A" && sh scripts/analyze-all.sh "$RESULTS")
  mkdir -p "$HASIL/analisis/output/repo-analyze" && cp -r "$A/outputs/campaign/." "$HASIL/analisis/output/repo-analyze/"
  "$A/.venv/bin/python" "$HASIL/analisis/bagian1_dataset.py" "$RESULTS" "$HASIL/analisis/output"
  (cd "$HASIL/analisis" && "$A/.venv/bin/python" bagian1_indikator.py "$RESULTS" output)
  mkdir -p "$HASIL/dataset"
  cp -r "$RESULTS"/. "$HASIL/dataset/"
  echo "Dataset disalin ke $HASIL/dataset"
}

stage_status() {
  kubectl get nodes 2>/dev/null || echo "cluster belum ada"
  kubectl -n cloud-dynamics get pods 2>/dev/null || true
  kubectl -n monitoring get pods 2>/dev/null | head -5 || true
  ls -1 "$RESULTS" 2>/dev/null || true
}

case "${1:-}" in
  tools|cluster|monitoring|apps|pilot|experiments|collect|analyze|status) "stage_$1" ;;
  *) sed -n '2,20p' "$0"; exit 2 ;;
esac
