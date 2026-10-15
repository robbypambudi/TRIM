#!/usr/bin/env python3
"""Ringkasan dataset dan grafik bukti Bagian 1.

Pemakaian:
  python bagian1_dataset.py <folder results> <folder output>

Untuk setiap eksperiment (folder berisi combined.csv) dibuat:
  - <id>.png : 4 panel bertumpuk berbagi sumbu waktu (tanpa sumbu ganda)
  - ringkasan-dataset.csv : satu baris per eksperimen
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

CPU_LIMIT = 0.5  # core per pod (k8s/cpu-bound.yaml)

# Palet referensi (mode terang): slot kategorikal 1-3, permukaan, tinta teks.
SERIES = ["#2a78d6", "#eb6834", "#1baf7a"]
SURFACE, INK, INK_2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": GRID, "axes.labelcolor": INK_2, "text.color": INK,
    "xtick.color": INK_2, "ytick.color": INK_2, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False,
    "lines.linewidth": 2, "font.size": 9, "axes.titlesize": 10, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "legend.frameon": False,
})


def per_pod(exp: Path, name: str, t0: float) -> pd.DataFrame:
    """Deret per pod dari metrics/<name>.csv -> kolom per pod, indeks detik sejak mulai."""
    f = exp / "metrics" / f"{name}.csv"
    if not f.exists() or f.stat().st_size == 0:
        return pd.DataFrame()
    d = pd.read_csv(f)
    if d.empty:
        return d
    d["pod"] = d["series"].str.extract(r"pod=([^,]+)")[0].str.split("-").str[-1]
    d["t"] = d["timestamp_epoch"] - t0
    return d.pivot_table(index="t", columns="pod", values="value")


def load(exp: Path):
    c = pd.read_csv(exp / "combined.csv")
    # Baris terakhir loadgen menampung semua request yang masih tertunda (ancaman T4) -> dibuang.
    c = c.iloc[:-1].copy()
    meta = json.loads((exp / "metadata.json").read_text())
    t0 = meta["measurement_start_epoch"]
    c["t"] = c["timestamp_epoch"] - t0
    c["throughput_rps"] = c["success"]  # sample_interval = 1 s
    done = c["success"] + c["failed"]
    c["error_rate"] = (c["failed"] / done.where(done > 0)).fillna(0)
    return c, meta, t0


def figure(exp: Path, c: pd.DataFrame, meta: dict, t0: float, out: Path):
    cpu = per_pod(exp, "cpu_usage_45s", t0) / CPU_LIMIT * 100
    thr = per_pod(exp, "cpu_throttled_ratio", t0) * 100

    fig, ax = plt.subplots(4, 1, figsize=(9, 9.5), sharex=True, constrained_layout=True)
    fig.suptitle(f"{meta['experiment_id']} — {meta['application']['name']}, profil {meta['profile']}",
                 x=0.01, ha="left", fontsize=11, fontweight="bold")

    a = ax[0]
    a.plot(c["t"], c["target_rps"], color=SERIES[0], linestyle="--", label="Beban ditawarkan (target RPS)")
    a.plot(c["t"], c["throughput_rps"], color=SERIES[1], label="Throughput sukses (RPS)")
    a.set_title("Workload vs throughput"); a.set_ylabel("request/detik"); a.set_ylim(bottom=0); a.legend(loc="upper left")

    a = ax[1]
    a.plot(c["t"], c["p95_latency_ms"].where(c["p95_latency_ms"] > 0), color=SERIES[0], label="p95 client (loadgen)")
    if "INGRESS_LATENCY_P95" in c and c["INGRESS_LATENCY_P95"].notna().any():
        a.plot(c["t"], c["INGRESS_LATENCY_P95"] * 1000, color=SERIES[1], label="p95 ingress-nginx (histogram, rate 20 s)")
    a.set_yscale("log"); a.set_title("Latency p95 (skala log)"); a.set_ylabel("ms"); a.legend(loc="upper left")

    a = ax[2]
    for i, pod in enumerate(cpu.columns[:3]):
        a.plot(cpu.index, cpu[pod], color=SERIES[i], marker="o", markersize=3, label=f"pod …{pod}")
    a.axhline(100, color=INK_2, linewidth=1, linestyle="--")
    a.text(c["t"].max(), 101, "limit 500m", ha="right", va="bottom", color=INK_2, fontsize=8)
    a.set_title("CPU per pod terhadap limit (rate 45 s, cAdvisor)"); a.set_ylabel("% limit"); a.set_ylim(0, 115)
    if len(cpu.columns):
        a.legend(loc="upper left")

    a = ax[3]
    for i, pod in enumerate(thr.columns[:3]):
        a.plot(thr.index, thr[pod], color=SERIES[i], marker="o", markersize=3, label=f"pod …{pod}")
    a.set_title("Periode CFS yang di-throttle"); a.set_ylabel("% periode"); a.set_ylim(bottom=0, top=max(5, float(thr.max().max()) * 1.1 if len(thr.columns) else 5)); a.set_xlabel("detik sejak pengukuran dimulai")
    if len(thr.columns):
        a.legend(loc="upper left")

    fig.savefig(out / f"{meta['experiment_id']}.png", dpi=150)
    plt.close(fig)


def summarize(exp: Path, c: pd.DataFrame, meta: dict) -> dict:
    status = pd.read_csv(exp / "metrics" / "collection-status.csv")
    ok = status[(status["status"] == "ok") & (status["rows"] > 0)]
    sent = c["sent"].sum()
    return {
        "experiment_id": meta["experiment_id"],
        "aplikasi": meta["application"]["name"],
        "profil": meta["profile"],
        "replikasi": meta["replicate"],
        "durasi_s": meta["measurement_end_epoch"] - meta["measurement_start_epoch"],
        "baris_dataset": len(c),
        "kolom_dataset": c.shape[1],
        "request_dikirim": int(sent),
        "sukses": int(c["success"].sum()),
        "gagal": int(c["failed"].sum()),
        "error_rate_%": round(100 * c["failed"].sum() / max(1, c["success"].sum() + c["failed"].sum()), 2),
        "throughput_maks_rps": int(c["throughput_rps"].max()),
        "p95_latency_median_ms": round(c["p95_latency_ms"].median(), 1),
        "p95_latency_maks_ms": round(c["p95_latency_ms"].max(), 1),
        "cpu_rata2_per_pod_%limit": round(100 * c["CPU_USAGE_45S"].mean() / CPU_LIMIT, 1),
        "cpu_maks_per_pod_%limit": round(100 * c["CPU_USAGE_45S"].max() / CPU_LIMIT, 1),
        "throttle_maks_%": round(100 * c["CPU_THROTTLED_RATIO"].max(), 1),
        "memori_maks_MiB": round(c["MEMORY_WORKING_SET"].max() / 2**20, 1),
        "ready_pods_min": c["READY_PODS"].min(),
        "metrik_terisi": f"{len(ok)}/{len(status)}",
    }


def main():
    results, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for exp in sorted(p for p in results.iterdir() if (p / "combined.csv").exists()):
        c, meta, t0 = load(exp)
        figure(exp, c, meta, t0, out)
        rows.append(summarize(exp, c, meta))
    s = pd.DataFrame(rows)
    s.to_csv(out / "ringkasan-dataset.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(s.drop(columns=["experiment_id"]))


if __name__ == "__main__":
    main()
