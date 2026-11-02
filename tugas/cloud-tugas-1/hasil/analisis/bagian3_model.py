#!/usr/bin/env python3
"""Model fluida (per detik) untuk memperkirakan degradasi burst di bawah beberapa kebijakan scaling (Bagian 3).

Bukan hasil ukur. Dipakai untuk menurunkan hipotesis dan memilih parameter evaluasi.

Pemakaian:  python bagian3_model.py [<output.csv>]

Asumsi (semua bisa diubah di PARAM):
  - beban 30 RPS, burst 250 RPS pada t = 0..119 s, lalu 30 RPS (sama dengan Bagian 1)
  - kapasitas per pod mu (RPS) konstan dan linear terhadap jumlah pod (asumsi A13, belum diuji)
  - degradasi = sejak burst mulai sampai backlog habis (< 1 request)
  - HPA: evaluasi tiap 15 s, target 70%, toleransi 10%, scale-up maks max(+100%, +4 pod) per evaluasi,
    scale-down memakai rekomendasi tertinggi 300 s terakhir (jendela stabilisasi default), maxReplicas 8
  - pod baru melayani T_START detik setelah keputusan
  - sinyal CPU: utilisasi = layanan / kapasitas, MAKS 100% (CPU tidak bisa melebihi limit = request),
    dilihat HPA dengan jeda L detik
  - sinyal RPS: laju kedatangan yang ditawarkan, dilihat dengan jeda L detik
    (hanya valid jika beban yang ditawarkan benar-benar sampai ke ingress; lihat temuan K1)
"""
import math
import sys

import pandas as pd

PARAM = dict(base=30, burst=250, burst_s=120, horizon=900, n0=2, nmax=8, target=0.7, tol=0.1,
             loop=15, t_start=10, stab_down=300)


def simulate(policy: str, mu: float, lag: int, p=PARAM):
    n_ready, pending = p["n0"], []            # pending: (waktu siap, jumlah pod)
    backlog, hist_util, hist_lam = 0.0, {}, {}
    n_target, end = p["n0"], None
    rekomendasi = []                          # (t, desired) untuk jendela stabilisasi scale-down
    peak, antre_req_s, pod_s = 0.0, 0.0, 0.0
    for t in range(-60, p["horizon"]):
        lam = p["burst"] if 0 <= t < p["burst_s"] else p["base"]
        n_ready += sum(k for (ts, k) in pending if ts == t)
        pending = [(ts, k) for (ts, k) in pending if ts > t]
        cap = n_ready * mu
        served = min(backlog + lam, cap)
        backlog = backlog + lam - served
        peak = max(peak, backlog)
        if t >= 0:
            antre_req_s += backlog          # integral backlog = total waktu antre (hukum Little)
            pod_s += n_ready + sum(k for _, k in pending)
        hist_util[t], hist_lam[t] = served / cap, lam
        if policy != "tanpa" and t >= 0 and t % p["loop"] == 0:
            seen = t - lag
            if policy == "hpa-cpu":
                ratio = hist_util.get(seen, hist_util[min(hist_util)]) / p["target"]
                desired = math.ceil(n_target * ratio) if abs(ratio - 1) > p["tol"] else n_target
            else:  # "hpa-rps": target per pod = mu * target
                desired = math.ceil(hist_lam.get(seen, p["base"]) / (mu * p["target"]))
            desired = max(p["n0"], min(desired, p["nmax"]))
            rekomendasi.append((t, desired))
            if desired > n_target:
                naik = min(desired, max(n_target * 2, n_target + 4))
                pending.append((t + p["t_start"], naik - n_target))
                n_target = naik
            else:  # scale-down: pakai rekomendasi tertinggi dalam 300 s terakhir
                turun = max(d for (tt, d) in rekomendasi if tt > t - p["stab_down"])
                if turun < n_target:
                    n_ready -= min(n_target - turun, n_ready - 0)
                    n_target = turun
        if t >= 0 and backlog >= 1:
            end = None
        elif t >= 0 and end is None and peak >= 1:
            end = t + 1                         # backlog habis: degradasi berakhir
    return {"kebijakan": policy, "mu_rps_per_pod": mu, "jeda_sinyal_s": lag if policy != "tanpa" else None,
            "backlog_puncak": int(peak), "durasi_degradasi_s": end,
            "amplifikasi": None if end is None else round(end / p["burst_s"], 2),
            "rata2_antre_per_req_burst_s": round(antre_req_s / (p["burst"] * p["burst_s"]), 1),
            "pod_detik": int(pod_s), "pod_akhir": n_target}


def main():
    rows = []
    for mu in (58.5, 45.0):                    # kapasitas per pod: run normal vs run lemah (Bagian 2 §3)
        rows.append(simulate("tanpa", mu, 0))
        for lag in (24, 45):                   # jeda metrik CPU terukur (50% dan 90% respons langkah)
            rows.append(simulate("hpa-cpu", mu, lag))
        for lag in (5, 12):                    # jeda sinyal RPS jika beban penuh terlihat
            rows.append(simulate("hpa-rps", mu, lag))
    df = pd.DataFrame(rows)
    if len(sys.argv) > 1:
        df.to_csv(sys.argv[1], index=False)
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
