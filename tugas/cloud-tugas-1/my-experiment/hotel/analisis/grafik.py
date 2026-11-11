"""Grafik hasil eksperimen utama Hotel bergaya evaluasi FIRM (Qiu et al., 2020):
  1. grafik-cdf-latency.png  : CDF latency end-to-end (wrk2) per kebijakan, satu panel per skenario CPU
  2. grafik-metrik.png       : pelanggaran SLO, waktu pulih, biaya CPU (median + titik tiap ulangan)
  3. grafik-timeline.png     : p99 latency critical path sepanjang run (median 5 ulangan), jendela injeksi diarsir
Pemakaian: uv run --with matplotlib python -I analisis/grafik.py results/<folder-run> <folder-keluaran>
"""
import csv
import json
import statistics
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter, NullFormatter

HASIL, KELUAR = Path(sys.argv[1]), Path(sys.argv[2])
KELUAR.mkdir(parents=True, exist_ok=True)

KEBIJAKAN = ["statis", "hpa50", "hpa70", "naif", "lokalisasi"]
LABEL = {"statis": "Statis", "hpa50": "HPA 50%", "hpa70": "HPA 70%", "naif": "Naif", "lokalisasi": "Lokalisasi (FIRM)"}
WARNA = {"statis": "#2a78d6", "hpa50": "#eb6834", "hpa70": "#1baf7a", "naif": "#eda100", "lokalisasi": "#e87ba4"}
GARIS = {"statis": (0, (1, 1.5)), "hpa50": (0, (5, 2)), "hpa70": (0, (5, 2, 1, 2)), "naif": "-", "lokalisasi": "-"}
PENANDA = {"statis": "o", "hpa50": "s", "hpa70": "^", "naif": "D", "lokalisasi": "v"}
SKENARIO_CPU = ["geo:cpu:2", "rate:cpu:2", "reservation:cpu:2"]
SKENARIO = SKENARIO_CPU + ["geo:net:2"]
JUDUL = {"geo:cpu:2": "CPU di geo", "rate:cpu:2": "CPU di rate",
         "reservation:cpu:2": "CPU di reservation", "geo:net:2": "Jaringan +2 ms di geo"}
TINTA, TINTA2, GRID = "#0b0b0b", "#52514e", "#e4e3df"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": TINTA2, "axes.labelcolor": TINTA,
    "xtick.color": TINTA2, "ytick.color": TINTA2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "figure.facecolor": "white", "axes.facecolor": "white", "legend.frameon": False, "savefig.dpi": 200,
})
koma = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))

run = list(csv.DictReader(open(HASIL / "run.csv")))
metrik = list(csv.DictReader(open(HASIL / "metrik-run.csv")))
injeksi = list(csv.DictReader(open(HASIL / "injeksi.csv")))
SLO_MS = json.load(open(next(HASIL.glob("*.konfig.json"))))["SLO_MS"]


def spektrum(path):
    """Pasangan (latency ms, persentil) dari 'Detailed Percentile spectrum' wrk2."""
    hasil, aktif = [], False
    for baris in open(path):
        if "Detailed Percentile spectrum" in baris:
            aktif = True
            continue
        if aktif:
            b = baris.split()
            if len(b) >= 2 and b[0][0].isdigit():
                hasil.append((float(b[0]), float(b[1])))
            elif baris.startswith("#[Mean"):
                break
    return hasil


def legenda(fig, n_kolom=5):
    h = [plt.Line2D([], [], color=WARNA[k], ls=GARIS[k], lw=2, marker=PENANDA[k], ms=5) for k in KEBIJAKAN]
    fig.legend(h, [LABEL[k] for k in KEBIJAKAN], loc="upper center", ncol=n_kolom, bbox_to_anchor=(0.5, 1.0),
               handlelength=3, fontsize=9)


# 1. CDF latency end-to-end -------------------------------------------------------------------------
fig, ax = plt.subplots(1, 4, figsize=(12, 3.3), sharey=True)
for a, sk in zip(ax, SKENARIO):
    for k in KEBIJAKAN:
        # Gabungkan 5 ulangan: rata-rata latency pada tiap persentil (spektrum wrk2 memakai titik persentil yang sama).
        sp = [spektrum(HASIL / f"{r['id']}.wrk.txt") for r in run if r["skenario"] == sk and r["kebijakan"] == k]
        n = min(len(s) for s in sp)
        x = [statistics.median(s[i][0] for s in sp) for i in range(n)]
        y = [sp[0][i][1] for i in range(n)]
        a.plot(x, y, color=WARNA[k], ls=GARIS[k], lw=1.8)
    a.set_xscale("log")
    a.xaxis.set_major_locator(FixedLocator([1, 2, 5, 10, 20, 50, 100, 200]))
    a.xaxis.set_major_formatter(koma)
    a.xaxis.set_minor_formatter(NullFormatter())
    a.set_title(JUDUL[sk], fontsize=10, color=TINTA)
    a.set_xlabel("Latency end-to-end (ms, log)")
    a.set_ylim(0, 1.01)
ax[0].set_ylabel("CDF")
ax[0].yaxis.set_major_formatter(koma)
legenda(fig)
fig.tight_layout(rect=(0, 0, 1, 0.9))
fig.savefig(KELUAR / "grafik-cdf-latency.png")

# 1b. Ekor CDF (persentil 90-99,99), seperti grafik ekor latency di FIRM ---------------------------------
fig, ax = plt.subplots(1, 4, figsize=(12, 3.3), sharey=True)
for a, sk in zip(ax, SKENARIO):
    for k in KEBIJAKAN:
        sp = [spektrum(HASIL / f"{r['id']}.wrk.txt") for r in run if r["skenario"] == sk and r["kebijakan"] == k]
        n = min(len(s) for s in sp)
        x = [statistics.median(s[i][0] for s in sp) for i in range(n)]
        y = [sp[0][i][1] for i in range(n)]
        pas = [(xi, yi) for xi, yi in zip(x, y) if 0.9 <= yi <= 0.9999]
        a.plot([p[0] for p in pas], [p[1] * 100 for p in pas], color=WARNA[k], ls=GARIS[k], lw=1.8)
    a.set_xscale("log")
    a.xaxis.set_major_locator(FixedLocator([1, 2, 5, 10, 20, 50, 100, 200]))
    a.xaxis.set_major_formatter(koma)
    a.xaxis.set_minor_formatter(NullFormatter())
    a.set_title(JUDUL[sk], fontsize=10, color=TINTA)
    a.set_xlabel("Latency end-to-end (ms, log)")
    a.set_ylim(90, 100)
ax[0].set_ylabel("Persentil (%)")
legenda(fig)
fig.tight_layout(rect=(0, 0, 1, 0.9))
fig.savefig(KELUAR / "grafik-ekor-latency.png")

# 2. Metrik utama ------------------------------------------------------------------------------------
ukuran = [("pelanggaran_slo", "Porsi waktu melanggar SLO", 1),
          ("waktu_pulih_s", "Waktu pulih (detik)", 1),
          ("biaya_core_s", "Biaya CPU tambahan (core·detik)", 1)]
fig, ax = plt.subplots(1, 3, figsize=(12, 3.5))
lebar = 0.16
for a, (kol, judul, _) in zip(ax, ukuran):
    for j, k in enumerate(KEBIJAKAN):
        for i, sk in enumerate(SKENARIO_CPU):
            nilai = [float(m[kol]) for m in metrik if m["skenario"] == sk and m["kebijakan"] == k]
            xpos = i + (j - 2) * lebar
            a.bar(xpos, statistics.median(nilai), width=lebar - 0.02, color=WARNA[k], edgecolor="white", lw=0)
            a.scatter([xpos] * len(nilai), nilai, s=7, color=TINTA, zorder=3, lw=0, alpha=0.7)
    a.set_xticks(range(len(SKENARIO_CPU)), [JUDUL[s].replace("CPU di ", "CPU di\n") for s in SKENARIO_CPU])
    a.set_title(judul, fontsize=10, color=TINTA)
    a.yaxis.set_major_formatter(koma)
    a.grid(axis="x", visible=False)
h = [plt.Rectangle((0, 0), 1, 1, color=WARNA[k]) for k in KEBIJAKAN]
fig.legend(h, [LABEL[k] for k in KEBIJAKAN], loc="upper center", ncol=5, bbox_to_anchor=(0.5, 1.0), fontsize=9)
fig.text(0.5, 0.01, "Batang = median 5 ulangan; titik = tiap ulangan.", ha="center", color=TINTA2, fontsize=8)
fig.tight_layout(rect=(0, 0.04, 1, 0.9))
fig.savefig(KELUAR / "grafik-metrik.png")

# 3. Timeline p99 critical path ---------------------------------------------------------------------
def injeksi_run(r):
    a, b = int(r["mulai_unix"]), int(r["selesai_unix"])
    return next(((int(i["mulai_unix"]) - a, int(i["selesai_unix"]) - a) for i in injeksi
                 if a <= int(i["mulai_unix"]) <= b), None)


fig, ax = plt.subplots(1, 3, figsize=(12, 3.4), sharey=True)
for a, sk in zip(ax, SKENARIO_CPU):
    jendela = None
    for k in KEBIJAKAN:
        seri = {}
        for r in run:
            if r["skenario"] != sk or r["kebijakan"] != k:
                continue
            jendela = jendela or injeksi_run(r)
            for b in csv.DictReader(open(HASIL / f"{r['id']}.autoscaler.csv")):
                t = round((float(b["t_unix"]) - int(r["mulai_unix"])) / 15) * 15
                seri.setdefault(t, []).append(float(b["p99_cp_ms"]))
        t = sorted(seri)
        a.plot(t, [statistics.median(seri[x]) for x in t], color=WARNA[k], ls=GARIS[k], lw=1.8,
               marker=PENANDA[k], ms=4, markeredgecolor="white", markeredgewidth=0.6)
    if jendela:
        a.axvspan(*jendela, color="#d9d8d3", alpha=0.45, lw=0)
        a.text((jendela[0] + jendela[1]) / 2, 0.97, "gangguan aktif", transform=a.get_xaxis_transform(),
               ha="center", va="top", fontsize=8, color=TINTA2)
    a.axhline(SLO_MS, color=TINTA, lw=0.9, ls=(0, (4, 3)))
    a.text(5, SLO_MS + 1.5, f"SLO {SLO_MS:g} ms".replace(".", ","), ha="left", va="bottom", fontsize=8, color=TINTA)
    a.set_title(JUDUL[sk], fontsize=10, color=TINTA)
    a.set_xlabel("Waktu sejak run dimulai (detik)")
    a.yaxis.set_major_formatter(koma)
ax[0].set_ylabel("p99 latency critical path (ms)")
legenda(fig)
fig.tight_layout(rect=(0, 0, 1, 0.9))
fig.savefig(KELUAR / "grafik-timeline.png")
print("selesai:", *sorted(p.name for p in KELUAR.glob("grafik-*.png")))
