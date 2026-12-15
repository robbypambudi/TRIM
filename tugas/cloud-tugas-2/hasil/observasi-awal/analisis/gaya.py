"""Gaya grafik ala paper (matplotlib): huruf kecil rapi, grid tipis, warna ramah buta warna (Okabe-Ito)."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from data_t1 import GAMBAR  # noqa: E402

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7, "figure.titlesize": 9.5,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e3e3e3",
    "grid.linewidth": 0.5, "axes.axisbelow": True, "savefig.bbox": "tight", "savefig.pad_inches": 0.04,
    "pdf.fonttype": 42,
})

# Okabe-Ito
HITAM, ORANYE, BIRU_MUDA, HIJAU, KUNING, BIRU, MERAH, UNGU = (
    "#000000", "#E69F00", "#56B4E9", "#009E73", "#F0E442", "#0072B2", "#D55E00", "#CC79A7")
ABU = "#8c8c8c"
WARNA_KEB = {"statis": ABU, "hpa50": KUNING, "hpa70": ORANYE, "naif": BIRU, "naif2": BIRU,
             "lokalisasi": UNGU, "throttle": HIJAU, "throttle2": HIJAU, "trim": MERAH, "trim2": MERAH}
WARNA_PEMILIH = {"naif": BIRU, "p99_cp": BIRU_MUDA, "ri_saja": ORANYE, "lokalisasi": UNGU, "throttle": HIJAU,
                 "trim": MERAH}


def catatan(fig, teks, y=-0.02, lebar=150):
    """Catatan sumber/keterangan di bawah gambar, dibungkus agar tidak melebarkan gambar."""
    import textwrap
    baris = []
    for par in teks.split("\n"):
        baris += textwrap.wrap(par, lebar) or [""]
    fig.text(0.01, y, "\n".join(baris), fontsize=6.2, va="top", ha="left", color="#333")


def simpan(fig, nama):
    """Simpan PNG 300 dpi dan PDF ke folder gambar/."""
    GAMBAR.mkdir(parents=True, exist_ok=True)
    fig.savefig(GAMBAR / f"{nama}.png", dpi=300)
    fig.savefig(GAMBAR / f"{nama}.pdf")
    plt.close(fig)
    print(f"  gambar: gambar/{nama}.png, gambar/{nama}.pdf")
