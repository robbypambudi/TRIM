"""Ekspor deret Prometheus satu run (celah G5) supaya tidak bergantung pada retensi server Prometheus.

Metrik per container namespace social-net (resolusi query 5 s; resolusi efektif cAdvisor ±15 s, lihat LINGKUNGAN.md):
  cpu_core      = rate(container_cpu_usage_seconds_total[30s])                     (core)
  thr_rasio     = Δthrottled_periods / Δperiods (increase 30 s)                    (0–1)
  limit_core    = kube_pod_container_resource_limits{resource="cpu"} (kube-state-metrics; spec, bukan status resize)
                  (container_spec_cpu_quota tidak diekspos kubelet di cluster ini; limit status per jendela ada di
                   log autoscaler_pasif dan perubahan presisi ms di <id>.pod.csv)
Pemakaian: python3 -I prom_ekspor.py <mulai_unix> <selesai_unix> <keluaran.csv>
Lingkungan: PROMETHEUS_URL, NAMESPACE.
"""
import csv
import json
import os
import sys
import urllib.parse
import urllib.request

NS = os.environ.get("NAMESPACE", "social-net")
SEL = f'namespace="{NS}",container!="",container!="POD"'
QUERY = {
    "cpu_core": f"sum by (pod, container) (rate(container_cpu_usage_seconds_total{{{SEL}}}[30s]))",
    "thr_rasio": f"sum by (pod, container) (increase(container_cpu_cfs_throttled_periods_total{{{SEL}}}[30s]))"
                 f" / sum by (pod, container) (increase(container_cpu_cfs_periods_total{{{SEL}}}[30s]))",
    "limit_core": f'sum by (pod, container) (kube_pod_container_resource_limits{{namespace="{NS}",resource="cpu"}})',
}


def main():
    mulai, selesai, keluaran = float(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
    url = os.environ["PROMETHEUS_URL"]
    with open(keluaran, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["t_unix", "metrik", "pod", "container", "nilai"])
        for nama, q in QUERY.items():
            arg = urllib.parse.urlencode({"query": q, "start": mulai, "end": selesai, "step": 5})
            with urllib.request.urlopen(f"{url}/api/v1/query_range?{arg}", timeout=60) as r:
                for seri in json.load(r)["data"]["result"]:
                    m = seri["metric"]
                    for t, v in seri["values"]:
                        w.writerow([t, nama, m.get("pod", ""), m.get("container", ""), v])


if __name__ == "__main__":
    main()
