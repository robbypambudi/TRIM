"""Grafik Eksperimen 4 (TRIM, langkah x2). Hanya run sah (O6). Gaya sama dengan grafik.py (Eksp. 2).
  1. grafik-eksp4-metrik.png   : M1 pelanggaran SLO, M3 biaya CPU tambahan, M5b aksi sia-sia, M7 alokasi menganggur
                                 (batang = median, titik = tiap ulangan), satu kolom per skenario
  2. grafik-eksp4-timeline.png : p99 critical path per jendela (median ulangan), jendela injeksi diarsir
Pemakaian: uv run --with matplotlib python -I analisis/grafik_eksp3.py results/<folder-eksp4> <folder-keluaran>
"""
import csv
import json
import statistics
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

HASIL, KELUAR = Path(sys.argv[1]), Path(sys.argv[2])
KELUAR.mkdir(parents=True, exist_ok=True)
KEBIJAKAN = ["statis", "naif2", "throttle2", "trim", "trim2"]
LABEL = {"statis": "Statis", "naif2": "Naif ×2", "throttle2": "Throttle ×2", "trim": "TRIM +500m",
         "trim2": "TRIM ×2"}
WARNA = {"statis": "#2a78d6", "naif2": "#eda100", "throttle2": "#1baf7a", "trim": "#e87ba4", "trim2": "#eb6834"}
GARIS = {"statis": (0, (1, 1.5)), "naif2": (0, (5, 2)), "throttle2": "-", "trim": (0, (5, 2, 1, 2)), "trim2": "-"}
PENANDA = {"statis": "o", "naif2": "D", "throttle2": "s", "trim": "v", "trim2": "^"}
SKENARIO = ["user:cpu:2", "post-storage:cpu:2", "user:net:5", "text:net:5+media:cpu:2@60", "semua:beban:600"]
JUDUL = {"user:cpu:2": "S1: CPU di user", "post-storage:cpu:2": "S6: CPU di post-storage",
         "user:net:5": "S3: jaringan +5 ms di user",
         "text:net:5+media:cpu:2@60": "S4: jaringan di text + CPU di media", "semua:beban:600": "S5: lonjakan +600 RPS"}
TINTA, TINTA2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": TINTA2, "axes.labelcolor": TINTA,
    "xtick.color": TINTA2, "ytick.color": TINTA2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "figure.facecolor": "white", "axes.facecolor": "white", "legend.frameon": False, "savefig.dpi": 200,
})
koma = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))
metrik = [m for m in csv.DictReader(open(HASIL / "metrik-run.csv")) if m["kode_wrk"] == "0" and m["restart"] == "0"]
run = {r["id"]: r for r in csv.DictReader(open(HASIL / "run.csv"))}
injeksi = list(csv.DictReader(open(HASIL / "injeksi.csv")))
SLO_MS = json.load(open(next(HASIL.glob("*.konfig.json"))))["SLO_MS"]


def legenda(fig):
    h = [plt.Line2D([], [], color=WARNA[k], ls=GARIS[k], lw=2, marker=PENANDA[k], ms=5) for k in KEBIJAKAN]
    fig.legend(h, [LABEL[k] for k in KEBIJAKAN], loc="upper center", ncol=5, bbox_to_anchor=(0.5, 1.0),
               handlelength=3, fontsize=9)


# 1. Metrik ---------------------------------------------------------------------------------------
BARIS = [("pelanggaran_slo", "Porsi waktu\nmelanggar SLO (M1)"), ("biaya_core_s", "Biaya CPU tambahan\n(core·s, M3)"),
         ("waktu_pulih_s", "Waktu pulih\n(detik, M2)"), ("alokasi_menganggur_core_s", "Alokasi menganggur\n(core·s, M7)")]
fig, ax = plt.subplots(len(BARIS), 5, figsize=(15, 9), sharey="row")
for i, (m, ylab) in enumerate(BARIS):
    for j, sk in enumerate(SKENARIO):
        a = ax[i][j]
        for x, k in enumerate(KEBIJAKAN):
            v = [float(r[m]) for r in metrik if r["skenario"] == sk and r["kebijakan"] == k and r[m] != ""]
            if not v:
                continue
            med = statistics.median(v)
            a.bar(x, med, width=0.62, color=WARNA[k], alpha=0.85, linewidth=0)
            a.scatter([x + (q - (len(v) - 1) / 2) * 0.07 for q in range(len(v))], v, s=11, color=TINTA, zorder=3,
                      linewidths=0, alpha=0.75)
            a.annotate(f"{med:.2f}".replace(".", ",") if m == "pelanggaran_slo" else f"{med:.0f}", (x, max(v)),
                       xytext=(0, 4), textcoords="offset points", ha="center", fontsize=7.5, color=TINTA2)
        a.set_xticks(range(len(KEBIJAKAN)))
        a.set_xticklabels([LABEL[k].replace(" ", "\n") for k in KEBIJAKAN]
                          if i == len(BARIS) - 1 else [], fontsize=7.5)
        a.grid(axis="x", visible=False)
        a.yaxis.set_major_formatter(koma)
        a.margins(y=0.18)
        a.set_ylim(bottom=0)
        if i == 0:
            a.set_title(JUDUL[sk], fontsize=9.5, color=TINTA)
        if j == 0:
            a.set_ylabel(ylab)
fig.suptitle(f"Eksperimen 4: batang = median, titik = tiap ulangan sah (n = {len(metrik)} run)", y=0.995, fontsize=10,
             color=TINTA)
fig.tight_layout(rect=(0, 0, 1, 0.985))
fig.savefig(KELUAR / "grafik-eksp4-metrik.png")
plt.close(fig)

# 2. Timeline -------------------------------------------------------------------------------------
fig, ax = plt.subplots(1, 5, figsize=(15, 3.5), sharey=False)
for a, sk in zip(ax, SKENARIO):
    lama = []
    for k in KEBIJAKAN:
        seri = {}
        for r in metrik:
            if r["skenario"] != sk or r["kebijakan"] != k:
                continue
            rr = run[r["id"]]
            inj = [x for x in injeksi if int(rr["mulai_unix"]) <= int(x["mulai_unix"]) <= int(rr["selesai_unix"])]
            i0 = min(int(x["mulai_unix"]) for x in inj)
            lama.append(max(int(x["selesai_unix"]) for x in inj) - i0)
            for b in csv.DictReader(open(HASIL / f"{r['id']}.autoscaler.csv")):
                if b["p99_cp_ms"]:
                    seri.setdefault(round((float(b["t_unix"]) - i0) / 15) * 15, []).append(float(b["p99_cp_ms"]))
        t = sorted(seri)
        a.plot(t, [statistics.median(seri[x]) for x in t], color=WARNA[k], ls=GARIS[k], lw=1.8, marker=PENANDA[k],
               ms=3.5)
    a.axvspan(0, statistics.median(lama), color="#000000", alpha=0.06, linewidth=0)
    a.axhline(SLO_MS, color=TINTA2, lw=0.9, ls=(0, (3, 3)))
    a.set_title(JUDUL[sk], fontsize=9.5, color=TINTA)
    a.set_xlabel("Detik sejak gangguan mulai")
    a.yaxis.set_major_formatter(koma)
    lo, hi = a.get_ylim()
    a.set_ylim(0, hi * 1.12)
for a in ax:
    a.text(2, a.get_ylim()[1] * 0.97, "gangguan aktif", fontsize=7.5, color=TINTA2, va="top")
ax[0].set_ylabel("p99 critical path per 15 s (ms)")
ax[0].text(ax[0].get_xlim()[0] + 3, SLO_MS, f"SLO {SLO_MS:g} ms".replace(".", ","), fontsize=7.5, color=TINTA2,
           va="bottom")
legenda(fig)
fig.tight_layout(rect=(0, 0, 1, 0.92))
fig.savefig(KELUAR / "grafik-eksp4-timeline.png")
plt.close(fig)
print("selesai:", sorted(p.name for p in KELUAR.glob("grafik-eksp4-*.png")))
