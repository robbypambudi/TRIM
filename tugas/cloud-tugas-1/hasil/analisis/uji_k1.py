#!/usr/bin/env python3
"""Uji K1: apakah ingress melihat beban penuh (250 RPS) bila pool loadgen diperbesar?

Pemakaian (dari folder analisis/):
  python uji_k1.py <folder run 2000 worker> <output> <folder run pembanding 256 worker> [...]

Membandingkan per run: RPS ingress saat burst, throughput, gagal/499, koneksi aktif nginx,
dan jeda tiap sinyal terhadap awal burst (t = 180 s).
"""
import json
import sys
from pathlib import Path

import pandas as pd

from bagian1_dataset import SERIES, INK_2, GRID  # gaya grafik
from bagian2_fenomena import BURST, load, first_cross

import matplotlib.pyplot as plt


def workers(exp: Path) -> int:
    for line in (exp / "run.log").read_text().splitlines():
        if line.startswith("loadgen_workers="):
            return int(line.split("=", 1)[1])
    return 256  # run lama tidak mencatatnya: default repo


def ringkas(exp: Path):
    c, _ = load(exp)
    s, (b0, b1) = c.loc[BURST[0]:, :], BURST
    d = c.loc[b0 + 30:b1 - 1]
    pulih = c[(c.index >= b1) & (c["p95_roll"] < 100)]
    conn = c["INGRESS_ACTIVE_CONNECTIONS"] if "INGRESS_ACTIVE_CONNECTIONS" in c else pd.Series(dtype=float)
    r = {"run": exp.name, "workers": workers(exp),
         "ingress_rps_saat_burst": round(d["INGRESS_RPS"].mean(), 1),
         "throughput_saat_burst": round(d["success"].mean(), 1),
         "gagal_pct_saat_burst": round(100 * d["failed"].sum() / max(d["success"].sum() + d["failed"].sum(), 1), 1),
         "ingress_499_rps": round(d["INGRESS_499_RPS"].mean(), 1) if "INGRESS_499_RPS" in d else None,
         "koneksi_aktif_saat_burst": round(conn.loc[b0 + 30:b1 - 1].mean(), 0) if len(conn) else None,
         "p95_saat_burst_ms": round(d["p95_latency_ms"].median(), 0),
         "pulih_setelah_burst_s": int(pulih.index[0]) - b1 if len(pulih) else None,
         "backlog_puncak": int(c["backlog"].max()),
         "jeda_p95_100ms_s": first_cross(s["p95_latency_ms"], 100, b0) - b0,
         "jeda_ingress_rps_150_s": (lambda t: None if t is None else t - b0)(first_cross(s["INGRESS_RPS"], 150, b0)),
         "jeda_throttle_5pct_s": first_cross(s["throttle"], 0.05, b0) - b0}
    if len(conn):
        base = conn.loc[120:178].mean()
        t = first_cross(conn.loc[b0:], base + 100, b0)
        r["jeda_koneksi_aktif_naik100_s"] = None if t is None else t - b0
    return r, c


def main():
    out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    runs = [Path(sys.argv[1])] + [Path(a) for a in sys.argv[3:]]
    rows, series = [], []
    for e in runs:
        r, c = ringkas(e)
        rows.append(r); series.append((r, c))
    df = pd.DataFrame(rows)
    df.to_csv(out / "uji-k1.csv", index=False)
    pd.set_option("display.width", 250)
    print(df.T.to_string())

    fig, ax = plt.subplots(3, 1, figsize=(10, 8.5), sharex=True, constrained_layout=True)
    fig.suptitle("Uji K1 — apa yang dilihat ingress saat burst 250 RPS: pool loadgen 256 vs 2.000 worker",
                 x=0.01, ha="left", fontsize=11, fontweight="bold")
    for i, (r, c) in enumerate(series[:3]):
        w = SERIES[i]
        lab = f"{r['workers']} worker ({r['run'][-20:]})"
        if i == 0:
            ax[0].plot(c.index, c["target_rps"], color=INK_2, linestyle="--", linewidth=1.2, label="beban ditawarkan")
        ax[0].plot(c.index, c["INGRESS_RPS"], color=w, linewidth=1.3, label=f"RPS ingress, {lab}")
        ax[1].plot(c.index, c["success"].rolling(5, min_periods=1).mean(), color=w, linewidth=1.3, label=f"sukses, {lab}")
        ax[1].plot(c.index, c["failed"].rolling(5, min_periods=1).mean(), color=w, linewidth=1, linestyle=":")
        if "INGRESS_ACTIVE_CONNECTIONS" in c:
            ax[2].plot(c.index, c["INGRESS_ACTIVE_CONNECTIONS"], color=w, linewidth=1.3, label=lab)
    ax[0].set_title("RPS yang sampai di ingress-nginx (rate 20 s)"); ax[0].set_ylabel("RPS")
    ax[1].set_title("Throughput sukses (garis penuh) dan gagal (titik-titik), rata-rata bergerak 5 s"); ax[1].set_ylabel("RPS")
    ax[2].set_title("Koneksi aktif nginx (sinyal concurrency)"); ax[2].set_ylabel("koneksi")
    ax[2].set_xlabel("detik sejak pengukuran dimulai")
    for a in ax:
        a.axvspan(*BURST, color=GRID, alpha=0.8, zorder=0); a.legend(loc="upper left", fontsize=7)
    fig.savefig(out / "uji-k1.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
