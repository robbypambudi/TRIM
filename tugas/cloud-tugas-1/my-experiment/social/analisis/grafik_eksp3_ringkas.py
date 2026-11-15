"""Grafik ringkas Eksperimen 3 untuk pembaca awam (satu gambar, tiga pertanyaan).
Angka = rata-rata dari median per skenario (run sah saja). Ini ringkasan DESKRIPTIF; uji hipotesis ada di ringkasan.txt.
  A. Aksi salah sasaran per run   : rata-rata median M5b di 4 skenario
  B. CPU tambahan yang menganggur : rata-rata median M7 di 4 skenario (core·s)
  C. Porsi waktu melanggar SLO    : rata-rata median M1 di 2 skenario gangguan CPU (S1, S2)
Pemakaian: uv run --with matplotlib python -I analisis/grafik_eksp3_ringkas.py results/<folder-eksp3> <folder-keluaran>
"""
import csv
import statistics
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HASIL, KELUAR = Path(sys.argv[1]), Path(sys.argv[2])
KEB = ["trim", "throttle", "lokalisasi", "naif", "statis"]
LABEL = {"statis": "Statis (tidak bertindak)", "naif": "Naif", "lokalisasi": "FIRM (lokalisasi)",
         "throttle": "Throttle saja", "trim": "TRIM (usulan)"}
SEMUA = ["user:cpu:2", "url-shorten:cpu:2", "user:net:5", "text:net:5+media:cpu:2@60"]
CPU = SEMUA[:2]
TINTA, TINTA2, GRID, ABU, SOROT = "#0b0b0b", "#52514e", "#e4e3df", "#b9b7b0", "#eb6834"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.spines.left": False, "axes.edgecolor": TINTA2,
                     "xtick.color": TINTA2, "ytick.color": TINTA, "figure.facecolor": "white", "savefig.dpi": 200})
m = [r for r in csv.DictReader(open(HASIL / "metrik-run.csv")) if r["kode_wrk"] == "0" and r["restart"] == "0"]


def nilai(k, kolom, skenario):
    return statistics.mean(statistics.median(float(r[kolom]) for r in m if r["kebijakan"] == k and r["skenario"] == s)
                           for s in skenario)


PANEL = [("aksi_sia_sia", SEMUA, "Seberapa sering salah sasaran?",
          "Aksi menambah CPU ke service\nyang salah, per run", "{:.1f}"),
         ("alokasi_menganggur_core_s", SEMUA, "Berapa CPU tambahan yang terbuang?",
          "CPU tambahan yang tidak terpakai\n(core·detik per run)", "{:.0f}"),
         ("pelanggaran_slo", CPU, "Berapa lama terasa lambat?",
          "Porsi waktu melanggar SLO\nsaat gangguan CPU", "{:.0%}")]
fig, ax = plt.subplots(1, 3, figsize=(13, 4.3))
for a, (kolom, sk, judul, sub, fmt) in zip(ax, PANEL):
    v = [nilai(k, kolom, sk) for k in KEB]
    y = range(len(KEB))
    a.barh(y, v, height=0.62, color=[SOROT if k == "trim" else ABU for k in KEB], linewidth=0)
    for yi, x, k in zip(y, v, KEB):
        a.text(x + max(v) * 0.02, yi, fmt.format(x).replace(".", ","), va="center", fontsize=10,
               color=TINTA, fontweight="bold" if k == "trim" else "normal")
    a.set_yticks(list(y))
    a.set_yticklabels([LABEL[k] for k in KEB] if a is ax[0] else [])
    for t, k in zip(a.get_yticklabels(), KEB):
        t.set_fontweight("bold" if k == "trim" else "normal")
    a.invert_yaxis()
    a.set_xlim(0, max(v) * 1.2)
    a.set_xticks([])
    a.tick_params(axis="y", length=0)
    a.spines["bottom"].set_visible(False)
    a.set_title(judul, fontsize=11.5, color=TINTA, loc="left", fontweight="bold", pad=38)
    a.text(0, 1.03, sub, transform=a.transAxes, fontsize=9, color=TINTA2, va="bottom")
fig.text(0.01, 0.01, f"Batang makin pendek = makin baik. Eksperimen 3, {len(m)} run sah. Angka = rata-rata dari median tiap skenario "
         "(kiri dan tengah: 4 skenario; kanan: 2 skenario gangguan CPU).", fontsize=8, color=TINTA2)
fig.tight_layout(rect=(0, 0.04, 1, 1), w_pad=3)
fig.savefig(KELUAR / "grafik-eksp3-ringkas.png")
for kolom, sk, *_ in PANEL:
    print(kolom, {k: round(nilai(k, kolom, sk), 3) for k in KEB})
