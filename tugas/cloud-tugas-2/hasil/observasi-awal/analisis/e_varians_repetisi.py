"""(e) Varians antar-run metrik utama -> perkiraan jumlah run per sel agar lebar IK 95% <= target.

Satuan = RUN (satu nilai per run). Sel = (skenario, kebijakan) atau (skenario, aturan pemilih).
Metrik dan target lebar IK 95% (lebar = batas atas - batas bawah), dipilih sebelum melihat hasil bagian ini:
  akurasi      : akurasi pemilihan per run (B1 run statis, dari c)        target 0,20  (+-0,10)
  M1           : porsi jendela melanggar SLO per run                      target 0,10  (+-0,05; 1 jendela = 0,077)
  t_langgar1   : jeda t0 -> jendela pertama p99 > SLO (run tak tersensor) target 15 s  (= 1 jendela)
  t_aksi1      : jeda t0 -> aksi CPU pertama (run tak tersensor)          target 15 s
  t_pulih2     : jeda t0 -> pulih setelah pelanggaran pertama             target 15 s
  CI_sasaran   : median CI service sasaran per run saat injeksi (statis)  target 1,0 (hanya sel dengan median < 10,
                 yaitu yang dekat ambang 4,0; sel lain jauh dari ambang sehingga keputusan filter tidak berubah)
Rumus (pendekatan normal untuk rata-rata): n = ceil((2 * 1,96 * SD / W)^2).
  SD titik = SD sampel; SD konservatif = batas atas satu sisi 80% (chi-kuadrat), karena SD dari n = 2-8 run tidak stabil.
Simulasi pemeriksa: resample nilai empiris sel dengan ukuran n, hitung lebar IK bootstrap persentil (median 150 simulasi).
Sel dengan n < 3 tidak dinilai. Sel dengan SD = 0 (semua run sama) ditandai; n dari data tidak informatif.
Butuh keluaran c dan d (c-akurasi-per-run.csv, d-jeda-per-run.csv). Keluaran: keluaran/e-varians-sel.csv,
e-ringkas.csv, e-varians.txt, gambar/gbr-e-lebar-ik-vs-n
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import data_t1 as dt  # noqa: E402
import gaya  # noqa: E402

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import chi2  # noqa: E402

TARGET = {"akurasi": 0.20, "M1": 0.10, "t_langgar1": 15.0, "t_aksi1": 15.0, "t_pulih2": 15.0, "CI_sasaran": 1.0}
SATUAN = {"akurasi": "proporsi", "M1": "proporsi", "t_langgar1": "s", "t_aksi1": "s", "t_pulih2": "s",
          "CI_sasaran": "rasio"}
N_GRID = (5, 10, 20, 30, 50, 100)


def kumpulkan(runs, js):
    """Satu baris per (metrik, sel, run)."""
    rows = []
    c = pd.read_csv(dt.KELUARAN / "c-akurasi-per-run.csv")
    c = c[c.sah]
    for r in c.itertuples():
        rows.append(("akurasi", r.skenario, r.aturan, r.n_benar / r.n_jendela))
    d = pd.read_csv(dt.KELUARAN / "d-jeda-per-run.csv")
    d = d[d.sah]
    for r in d.itertuples():
        rows.append(("M1", r.skenario, r.kebijakan, r.M1))
        if not r.tanpa_pelanggaran:
            rows.append(("t_langgar1", r.skenario, r.kebijakan, r.t_langgar1_s))
        if r.aksi_tercatat and not r.tanpa_aksi:
            rows.append(("t_aksi1", r.skenario, r.kebijakan, r.t_aksi1_s))
        if not r.pulih2_tersensor and not np.isnan(r.t_pulih2_s):
            rows.append(("t_pulih2", r.skenario, r.kebijakan, r.t_pulih2_s))
    st = runs[(runs.kebijakan == "statis") & runs.sah & (runs.sasaran != "")]
    x = js.merge(st[["eksperimen", "id", "skenario", "sasaran"]], on=["eksperimen", "id"])
    x = x[(x.service == x.sasaran) & (x.fase == "injeksi") & (x.ci > 0)]
    for (e, i, sk), g in x.groupby(["eksperimen", "id", "skenario"]):
        rows.append(("CI_sasaran", sk, "statis", g.ci.median()))
    return pd.DataFrame(rows, columns=["metrik", "skenario", "sel", "nilai"]).dropna()


def lebar_bootstrap(x, n, rng, S=150, B=500):
    """Median lebar IK 95% bootstrap persentil rata-rata, bila sampel berukuran n diambil dari nilai empiris x."""
    x = np.asarray(x, float)
    sampel = x[rng.integers(0, len(x), size=(S, n))]
    idx = rng.integers(0, n, size=(S, B, n))
    rata = np.take_along_axis(np.repeat(sampel[:, None, :], B, axis=1), idx, axis=2).mean(axis=2)
    return float(np.median(np.percentile(rata, 97.5, axis=1) - np.percentile(rata, 2.5, axis=1)))


def main(runs=None, jw=None, js=None):
    if runs is None:
        runs = dt.muat_semua_run()
        jw, js = dt.muat_jendela(runs)
    data = kumpulkan(runs, js)
    rng = np.random.default_rng(dt.SEED)
    rows = []
    for (m, sk, sel), g in data.groupby(["metrik", "skenario", "sel"]):
        x = g.nilai.to_numpy(float)
        n = len(x)
        if n < 3:
            continue
        if m == "CI_sasaran" and np.median(x) >= 10:
            continue
        W = TARGET[m]
        sd = x.std(ddof=1)
        sd_atas = sd * math.sqrt((n - 1) / chi2.ppf(0.20, n - 1))
        b = {"metrik": m, "skenario": sk, "sel": sel, "n_run": n, "rata": x.mean(), "median": np.median(x), "sd": sd,
             "sd_konservatif": sd_atas, "target_lebar": W,
             "lebar_ik_sekarang": 2 * 1.96 * sd / math.sqrt(n),
             "n_perlu": max(2, math.ceil((2 * 1.96 * sd / W) ** 2)) if sd > 0 else np.nan,
             "n_perlu_konservatif": max(2, math.ceil((2 * 1.96 * sd_atas / W) ** 2)) if sd > 0 else np.nan,
             "sd_nol": sd == 0}
        for k in N_GRID:
            b[f"lebar_sim_n{k}"] = lebar_bootstrap(x, k, rng) if sd > 0 else 0.0
        rows.append(b)
    df = pd.DataFrame(rows)
    df.to_csv(dt.KELUARAN / "e-varians-sel.csv", index=False)

    ring = []
    teks = ["(e) Varians antar-run dan n per sel untuk lebar IK 95% <= target (pendekatan normal; SD konservatif = "
            "batas atas 80%)"]
    for m in TARGET:
        g = df[df.metrik == m]
        if g.empty:
            continue
        h = g.dropna(subset=["n_perlu"])
        r = {"metrik": m, "target_lebar": TARGET[m], "satuan": SATUAN[m], "n_sel": len(g), "sel_sd_nol": int(g.sd_nol.sum()),
             "n_run_median_sekarang": g.n_run.median(), "sd_median": g.sd.median(), "sd_p75": g.sd.quantile(.75),
             "sd_maks": g.sd.max(),
             "n_perlu_median": h.n_perlu.median(), "n_perlu_p75": h.n_perlu.quantile(.75), "n_perlu_maks": h.n_perlu.max(),
             "n_perlu_konservatif_median": h.n_perlu_konservatif.median(),
             "n_perlu_konservatif_p75": h.n_perlu_konservatif.quantile(.75),
             "porsi_sel_n20_cukup": (g.lebar_sim_n20 <= TARGET[m]).mean(),
             "porsi_sel_n30_cukup": (g.lebar_sim_n30 <= TARGET[m]).mean()}
        ring.append(r)
        teks.append(f"\n{m} (target lebar {TARGET[m]} {SATUAN[m]}; {len(g)} sel, n run sekarang median "
                    f"{g.n_run.median():.0f}; {int(g.sd_nol.sum())} sel SD=0)")
        teks.append(f"  SD antar-run: median {g.sd.median():.3g}, P75 {g.sd.quantile(.75):.3g}, maks {g.sd.max():.3g}")
        teks.append(f"  n perlu (SD titik): median {r['n_perlu_median']:.0f}, P75 {r['n_perlu_p75']:.0f}, maks "
                    f"{r['n_perlu_maks']:.0f};  SD konservatif: median {r['n_perlu_konservatif_median']:.0f}, "
                    f"P75 {r['n_perlu_konservatif_p75']:.0f}")
        teks.append(f"  simulasi bootstrap: porsi sel yang lebarnya <= target pada n=20: {r['porsi_sel_n20_cukup']:.2f}, "
                    f"n=30: {r['porsi_sel_n30_cukup']:.2f}")
        top = h.sort_values("n_perlu", ascending=False).head(3)
        teks.append("  sel tersulit: " + "; ".join(f"{t.skenario}/{t.sel} (sd {t.sd:.3g}, n {t.n_perlu:.0f})"
                                                   for t in top.itertuples()))
    pd.DataFrame(ring).to_csv(dt.KELUARAN / "e-ringkas.csv", index=False)
    (dt.KELUARAN / "e-varians.txt").write_text("\n".join(teks) + "\n")
    print("\n".join(teks))
    gambar(df)
    return df


def gambar(df):
    metrik = ["akurasi", "M1", "t_langgar1", "t_aksi1", "t_pulih2", "CI_sasaran"]
    judul = {"akurasi": "akurasi pemilihan (B1)", "M1": "M1 pelanggaran SLO", "t_langgar1": "jeda t0 → p99 > SLO",
             "t_aksi1": "jeda t0 → aksi pertama", "t_pulih2": "jeda t0 → pulih", "CI_sasaran": "CI sasaran (sel < 10)"}
    fig, axs = plt.subplots(2, 3, figsize=(7.2, 4.4))
    nn = np.arange(2, 151)
    for ax, m in zip(axs.flat, metrik):
        g = df[(df.metrik == m) & (df.sd > 0)]
        for t in g.itertuples():
            ax.plot(nn, 2 * 1.96 * t.sd / np.sqrt(nn), color="#c8c8c8", lw=0.5)
            ax.plot(t.n_run, 2 * 1.96 * t.sd / np.sqrt(t.n_run), "o", ms=1.8, color="#777")
        if not g.empty:
            for q, gaya_ in ((0.5, dict(color=gaya.BIRU, lw=1.4, label="SD median sel")),
                             (0.75, dict(color=gaya.MERAH, lw=1.2, ls="--", label="SD P75 sel"))):
                sd = g.sd.quantile(q)
                ax.plot(nn, 2 * 1.96 * sd / np.sqrt(nn), **gaya_)
        ax.axhline(TARGET[m], color="k", lw=0.8, ls=":")
        ax.text(150, TARGET[m] * 1.08, f"target {TARGET[m]:g}", ha="right", fontsize=6)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xticks([2, 5, 10, 20, 50, 100], ["2", "5", "10", "20", "50", "100"])
        ax.set_title(f"{judul[m]} ({SATUAN[m]})", fontsize=7)
        ax.set_xlabel("run per sel (n)", fontsize=6.5)
    axs[0, 0].set_ylabel("lebar IK 95%")
    axs[1, 0].set_ylabel("lebar IK 95%")
    axs[0, 0].legend(fontsize=5.8, frameon=False, loc="lower left")
    fig.suptitle("Lebar IK 95% yang diharapkan vs jumlah run per sel (dari varians antar-run data Tugas 1)",
                 x=0.01, ha="left")
    fig.tight_layout()
    gaya.catatan(fig, y=0.0, teks="Garis abu = satu sel (skenario × kebijakan/aturan), lebar = 2·1,96·SD/√n; titik = n "
                 "dan lebar saat ini. Sel dengan SD = 0 tidak digambar. Pendekatan normal; untuk n kecil dan metrik "
                 "terbatas (proporsi 0–1) lebar sebenarnya bisa berbeda (lihat simulasi bootstrap di e-varians-sel.csv).")
    gaya.simpan(fig, "gbr-e-lebar-ik-vs-n")


if __name__ == "__main__":
    main()
