#!/usr/bin/env python3
"""Grafik terfokus untuk slide Tugas 1 (palet ITS), dibuat langsung dari dataset.

Pemakaian (dari folder hasil/slide/):
  uv run --with pandas==2.3.3 --with matplotlib==3.11.2 python buat_grafik.py
Keluaran: grafik/*.png
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

HASIL = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "grafik"
OUT.mkdir(exist_ok=True)

NAVY, BLUE, GOLD, MUTED, GRID = "#233D80", "#0F75BC", "#C98A00", "#556075", "#E3E8F0"
BURST_FILL = "#FFF5DA"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 15, "axes.edgecolor": "#B8C4D4",
    "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "legend.frameon": False, "figure.dpi": 200,
})


def ramp():
    """Ramp: p95 (log) dan CPU/throttling terhadap beban; 6 replikasi + median."""
    d = pd.read_csv(HASIL / "analisis/output-bagian2/ramp-kurva.csv")
    med = d.groupby("bin")[["p95_ms", "cpu_pct", "throttle_pct", "throughput"]].median().reset_index()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.2, 5.6))

    for _, g in d.groupby("run"):
        a1.plot(g["bin"], g["p95_ms"], color="#C9D3E3", lw=1.2)
    a1.plot(med["bin"], med["p95_ms"], color=NAVY, lw=3, label="median 6 replikasi")
    a1.set_yscale("log")
    a1.axhline(100, color=GOLD, lw=1.5, ls="--")
    a1.text(305, 115, "ambang 100 ms", color=GOLD, ha="right", fontsize=13)
    a1.axvspan(120.7, 123.6, color=BURST_FILL, zorder=0)
    a1.annotate("knee 120,7–123,6 RPS\n(5 dari 6 ramp)", xy=(122, 300), xytext=(160, 25),
                color=NAVY, fontsize=13, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=NAVY))
    a1.set_title("Latency p95 client (skala log)", loc="left", color=NAVY, fontweight="bold")
    a1.set_xlabel("beban ditawarkan (RPS)")
    a1.set_ylabel("ms")
    a1.legend(loc="upper left", fontsize=12)

    a2.plot(med["bin"], med["cpu_pct"], color=NAVY, lw=3, label="CPU (% limit)")
    a2.plot(med["bin"], med["throttle_pct"], color=GOLD, lw=3, ls="--", label="periode CFS di-throttle (%)")
    a2.axvspan(120.7, 123.6, color=BURST_FILL, zorder=0)
    a2.set_ylim(0, 105)
    a2.set_title("Resource (median 6 replikasi)", loc="left", color=NAVY, fontweight="bold")
    a2.set_xlabel("beban ditawarkan (RPS)")
    a2.set_ylabel("%")
    a2.legend(loc="lower right", fontsize=12)
    fig.tight_layout()
    fig.savefig(OUT / "ramp.png", facecolor="white")
    plt.close(fig)


def burst():
    """Burst v2 r2: beban vs throughput, lalu backlog kumulatif."""
    run = next((HASIL / "dataset").glob("burst-*-r2"))
    d = pd.read_csv(run / "combined.csv")
    t = d["elapsed_s"]
    backlog = (d["sent"] - d["success"] - d["failed"]).cumsum() / 1000
    thr = d["success"].rolling(5, center=True, min_periods=1).mean()

    fig, (a1, a2) = plt.subplots(2, 1, figsize=(11.2, 6.2), sharex=True,
                                 gridspec_kw={"height_ratios": [1, 1]})
    for a in (a1, a2):
        a.axvspan(180, 300, color=BURST_FILL, zorder=0)
        a.axvspan(300, 483, color="#F1F4F9", zorder=0)
    a1.plot(t, d["target_rps"], color=MUTED, lw=2, ls="--", label="beban ditawarkan")
    a1.plot(t, thr, color=NAVY, lw=2.5, label="throughput sukses")
    a1.set_ylabel("RPS")
    a1.set_ylim(0, 270)
    a1.legend(loc="upper right", fontsize=12, ncol=2)
    a1.text(240, 255, "BURST 120 s", ha="center", color=GOLD, fontweight="bold", fontsize=13)
    a1.text(391, 160, "beban sudah normal,\nsistem masih penuh", ha="center", color=NAVY, fontsize=13)

    a2.plot(t, backlog, color=NAVY, lw=2.5)
    a2.set_ylabel("backlog (ribu req)")
    a2.set_xlabel("detik sejak pengukuran dimulai (run v2 r2)")
    peak = backlog.max()
    a2.annotate(f"puncak ±{peak:.1f} ribu".replace(".", ","), xy=(300, peak), xytext=(330, peak - 1),
                color=NAVY, fontsize=13, fontweight="bold")
    a2.annotate("", xy=(483, 1), xytext=(300, 1),
                arrowprops=dict(arrowstyle="<->", color=GOLD, lw=2))
    a2.set_ylim(-4, peak + 2)
    a2.text(391, -2.8, "pulih +183 s setelah burst selesai", ha="center", color=GOLD,
            fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT / "burst.png", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    ramp()
    burst()
    print("selesai:", sorted(p.name for p in OUT.glob("*.png")))
