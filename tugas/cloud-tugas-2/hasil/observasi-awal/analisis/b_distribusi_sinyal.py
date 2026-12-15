"""(b) Distribusi sinyal per service: SASARAN vs NON-SASARAN, jendela NORMAL (pra-injeksi) vs INJEKSI, per skenario.

Data: run STATIS sah (O6+O6b), eksperimen utama/eksp3/eksp4/eksp4c (sistem tidak diubah autoscaler).
Fase jendela (lihat data_t1.fase_jendela): pra = jendela trace berakhir sebelum t0; injeksi = jendela seluruhnya di
dalam [t0, t1]; transisi = jendela yang memotong t0 atau t1 (dilaporkan terpisah karena perilakunya berbeda).
Sinyal: RI (PCC waktu-sendiri service vs latency critical path), CI (p99/p50 waktu-sendiri saat di critical path),
p99 self-time di critical path (ms), throttle ratio (cgroup, tidak dicatat di eksperimen utama),
porsi_cp (porsi trace dengan service di critical path) dan n_cp = porsi_cp x n_trace (perkiraan jumlah sampel CI).
Satuan analisis statistik = RUN: tiap run diringkas menjadi median per (service-peran, fase), lalu median antar-run
dengan IK bootstrap per run. Median/IQR tingkat jendela juga dilaporkan sebagai deskripsi (jendela tidak independen).
Keluaran: keluaran/b-distribusi-sinyal.csv, b-distribusi.txt,
          gambar/gbr-b1-distribusi-sinyal, gbr-b2-ri-vs-ci, gbr-b3-sampel-ci
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import data_t1 as dt  # noqa: E402
import gaya  # noqa: E402

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

SINYAL_B = ("ri", "ci", "p99_cp_ms", "thr", "porsi_cp", "n_cp")
LABEL = {"ri": "RI (PCC)", "ci": "CI = p99/p50", "p99_cp_ms": "p99 self-time\ncritical path (ms)",
         "thr": "throttle ratio", "porsi_cp": "porsi trace di CP", "n_cp": "n sampel CI / jendela"}


def siapkan(runs, jw, js):
    st = runs[(runs.kebijakan == "statis") & runs.sah][["eksperimen", "id", "skenario", "jenis"]]
    x = js.merge(st, on=["eksperimen", "id"]).merge(
        jw[["eksperimen", "id", "k", "n_trace", "pemicu"]], on=["eksperimen", "id", "k"])
    x["kunci"] = x.eksperimen + "/" + x.id      # id run tidak unik antar-eksperimen (eksp3 vs eksp4)
    x["n_cp"] = x.porsi_cp * x.n_trace
    x.loc[x.ci <= 0, "ci"] = np.nan          # CI tak terdefinisi: service tidak pernah di critical path
    x["fase2"] = x.fase.replace({"pra": "normal"})
    x["peran2"] = x.peran.replace({"sasaran_cpu_lain": "sasaran_cpu_lain"})
    return x


def ringkas(x):
    rows = []
    for (sk, peran, fase), g in x[x.fase2.isin(["normal", "injeksi", "transisi"])].groupby(
            ["skenario", "peran2", "fase2"]):
        for s in SINYAL_B:
            v = g[s].dropna()
            if v.empty:
                continue
            per_run = g.groupby("kunci")[s].median().dropna()
            est, lo, hi = dt.bootstrap_klaster(per_run.to_numpy(), statistik=np.median, B=3000)
            rows.append({"skenario": sk, "peran": peran, "fase": fase, "sinyal": s, "n_run": len(per_run),
                         "n_jendela": len(v), "median_jendela": v.median(), "q1": v.quantile(.25),
                         "q3": v.quantile(.75), "median_run": est, "ik_bawah": lo, "ik_atas": hi,
                         "porsi_ci_ge_4": (v >= 4).mean() if s == "ci" else np.nan,
                         "porsi_thr_ge_0_5": (v >= 0.5).mean() if s == "thr" else np.nan})
    return pd.DataFrame(rows)


def main(runs=None, jw=None, js=None):
    if runs is None:
        runs = dt.muat_semua_run()
        jw, js = dt.muat_jendela(runs)
    x = siapkan(runs, jw, js)
    rs = ringkas(x)
    rs.to_csv(dt.KELUARAN / "b-distribusi-sinyal.csv", index=False)
    teks = ["(b) Sinyal service SASARAN (median antar-run [IK95 bootstrap per run]; median jendela (Q1-Q3)), run statis sah"]
    for sk in dt.URUTAN_SKENARIO:
        if sk not in set(rs.skenario):
            continue
        teks.append(f"\n== {sk}")
        for fase in ("normal", "injeksi", "transisi"):
            g = rs[(rs.skenario == sk) & (rs.peran == "sasaran") & (rs.fase == fase)]
            if g.empty:
                continue
            bag = []
            for s in ("ri", "ci", "p99_cp_ms", "thr", "porsi_cp", "n_cp"):
                r = g[g.sinyal == s]
                if not r.empty:
                    r = r.iloc[0]
                    bag.append(f"{s}={r.median_run:.3g} [{r.ik_bawah:.3g},{r.ik_atas:.3g}] ({r.q1:.3g}-{r.q3:.3g})")
            n = g.n_run.max()
            teks.append(f"  {fase:8s} n_run={n}: " + "; ".join(bag))
        ci = rs[(rs.skenario == sk) & (rs.peran == "sasaran") & (rs.fase == "injeksi") & (rs.sinyal == "ci")]
        th = rs[(rs.skenario == sk) & (rs.peran == "non_sasaran") & (rs.fase == "injeksi") & (rs.sinyal == "thr")]
        if not ci.empty:
            teks.append(f"  porsi jendela injeksi dengan CI sasaran >= 4: {ci.porsi_ci_ge_4.iloc[0]:.2f}")
        if not th.empty:
            teks.append(f"  non-sasaran saat injeksi: porsi jendela-service dengan thr >= 0,5: {th.porsi_thr_ge_0_5.iloc[0]:.3f}")
    (dt.KELUARAN / "b-distribusi.txt").write_text("\n".join(teks) + "\n")
    print("\n".join(teks))
    gambar_b1(x)
    gambar_b2(x)
    gambar_b3(x)
    return rs


WARNA_GRUP = {("sasaran", "normal"): "#a6cbe3", ("sasaran", "injeksi"): gaya.BIRU,
              ("non_sasaran", "normal"): "#dddddd", ("non_sasaran", "injeksi"): "#7a7a7a"}


def gambar_b1(x):
    sken = [s for s in dt.URUTAN_SKENARIO if s in set(x.skenario)]
    baris = ("ri", "ci", "p99_cp_ms", "thr")
    fig, axs = plt.subplots(len(baris), 1, figsize=(7.2, 8.0), sharex=True)
    grup = list(WARNA_GRUP)
    lebar = 0.19
    for ax, s in zip(axs, baris):
        for i, sk in enumerate(sken):
            for j, (peran, fase) in enumerate(grup):
                v = x[(x.skenario == sk) & (x.peran2 == peran) & (x.fase2 == fase)][s].dropna()
                if s in ("p99_cp_ms",):
                    v = v[v > 0]
                if v.empty:
                    continue
                pos = i + (j - 1.5) * lebar
                bp = ax.boxplot(v, positions=[pos], widths=lebar * 0.85, patch_artist=True, showfliers=True,
                                flierprops={"marker": ".", "ms": 1.5, "mec": "none", "mfc": "#999"},
                                medianprops={"color": "black", "lw": 0.9}, whiskerprops={"lw": 0.6},
                                capprops={"lw": 0.6}, boxprops={"lw": 0.5})
                bp["boxes"][0].set_facecolor(WARNA_GRUP[(peran, fase)])
            # jendela transisi sasaran (memotong t0 atau t1) sebagai titik berlian
            v = x[(x.skenario == sk) & (x.peran2 == "sasaran") & (x.fase2 == "transisi")][s].dropna()
            if s == "p99_cp_ms":
                v = v[v > 0]
            ax.plot(np.full(len(v), i + 0.43), v, "D", ms=2.2, color=gaya.ORANYE, mec="none", alpha=0.8)
            if s == "thr" and x[x.skenario == sk].thr.notna().sum() == 0:
                ax.text(i, 0.5, "tidak\ndicatat", ha="center", va="center", fontsize=6, color=gaya.ABU)
            if ":net:" in sk:
                ax.axvspan(i - 0.5, i + 0.5, color="#f4f4f4", zorder=0)
        ax.set_ylabel(LABEL[s])
        if s == "ci":
            ax.set_yscale("log")
            ax.axhline(4.0, color=gaya.UNGU, lw=0.8, ls="--")
            ax.text(len(sken) - 0.5, 4.3, "CI_MIN = 4,0", color=gaya.UNGU, fontsize=6.5, ha="right")
        if s == "p99_cp_ms":
            ax.set_yscale("log")
        if s == "thr":
            ax.axhline(0.5, color=gaya.HIJAU, lw=0.8, ls="--")
            ax.text(len(sken) - 0.5, 0.53, "THR_MIN = 0,5", color=gaya.HIJAU, fontsize=6.5, ha="right")
            ax.set_ylim(-0.05, 1.08)
    axs[-1].set_xticks(range(len(sken)), [dt.label_skenario(s) for s in sken], fontsize=6.3)
    axs[-1].set_xlim(-0.6, len(sken) - 0.4)
    leg = [Patch(fc=WARNA_GRUP[g], ec="k", lw=0.4, label=f"{'sasaran' if g[0] == 'sasaran' else 'non-sasaran'}, "
                 f"{'normal (pra-injeksi)' if g[1] == 'normal' else 'injeksi'}") for g in grup]
    leg.append(Line2D([], [], marker="D", ls="none", color=gaya.ORANYE, ms=3, label="sasaran, jendela transisi (memotong t0/t1)"))
    axs[0].legend(handles=leg, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.02), frameon=False)
    fig.suptitle("Distribusi sinyal per service per jendela 15 s pada run statis (sah O6+O6b)", x=0.01, ha="left", y=1.035)
    n_run = x.groupby("skenario").kunci.nunique()
    gaya.catatan(fig, y=-0.035, teks="n run statis per skenario: " + ", ".join(f"{s} {n_run[s]}" for s in sken) +
             ". Kotak = Q1–Q3, garis = median, kumis = 1,5×IQR; satuan titik = jendela-service (tidak independen).\n"
             "CI hanya bila service pernah di critical path (CI > 0); p99 self-time = 0 tidak ditampilkan (skala log). "
             "Latar abu = gangguan jaringan. S4: sasaran = text-service.")
    fig.tight_layout()
    gaya.simpan(fig, "gbr-b1-distribusi-sinyal")


def gambar_b2(x):
    """RI vs CI service sasaran pada jendela pemicu (p99 > SLO) selama injeksi/transisi."""
    s = x[(x.peran2 == "sasaran") & x.fase2.isin(["injeksi", "transisi"]) & x.ci.notna()]
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.1), sharey=True)
    warna = [gaya.BIRU, gaya.ORANYE, gaya.HIJAU, gaya.MERAH, gaya.UNGU, gaya.BIRU_MUDA, gaya.HITAM]
    for ax, jenis, judul in ((axs[0], "cpu", "gangguan CPU (stress-ng 2 worker)"),
                             (axs[1], None, "gangguan jaringan (delay 5 ms) dan S4")):
        g = s[s.jenis == "cpu"] if jenis == "cpu" else s[s.jenis.isin(["net", "campuran"])]
        for c, sk in zip(warna, [k for k in dt.URUTAN_SKENARIO if k in set(g.skenario)]):
            h = g[g.skenario == sk]
            for fase, mk in (("injeksi", "o"), ("transisi", "D")):
                hh = h[h.fase2 == fase]
                ax.scatter(hh.ri, hh.ci, s=9 if mk == "o" else 12, marker=mk, color=c, alpha=0.75,
                           edgecolor="none", label=dt.label_skenario(sk).replace("\n", " ") if fase == "injeksi" else None)
        ax.axhline(4.0, color=gaya.UNGU, lw=0.8, ls="--")
        ax.set_yscale("log")
        ax.set_xlim(-0.4, 1.05)
        ax.set_xlabel("RI service sasaran (PCC dengan latency critical path)")
        ax.set_title(judul, loc="left")
        ax.legend(loc="center left", frameon=False, fontsize=6.0, markerscale=1.3, bbox_to_anchor=(0.0, 0.62))
        ax.text(-0.38, 4.4, "lolos filter FIRM (CI ≥ 4)", ha="left", fontsize=6.3, color=gaya.UNGU)
        ax.text(-0.38, 3.5, "ditolak filter CI", ha="left", va="top", fontsize=6.3, color=gaya.UNGU)
    axs[0].set_ylabel("CI service sasaran (p99/p50, log)")
    fig.suptitle("RI vs CI service sasaran selama injeksi (run statis): posisi terhadap filter CI ala FIRM",
                 x=0.01, ha="left")
    gaya.catatan(fig, y=-0.06, teks="Titik bulat = jendela seluruhnya di dalam injeksi; berlian = jendela transisi (memotong awal/akhir "
             "injeksi). Run statis sah (O6+O6b). Satu titik = satu jendela 15 s.")
    fig.tight_layout()
    gaya.simpan(fig, "gbr-b2-ri-vs-ci")


def gambar_b3(x):
    """Berapa sampel yang dipakai menghitung CI service sasaran? (porsi_cp x n_trace) vs CI."""
    s = x[(x.peran2 == "sasaran") & (x.fase2 == "injeksi")]
    sken = [k for k in dt.URUTAN_SKENARIO if k in set(s.skenario)]
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.9), gridspec_kw={"width_ratios": [1.5, 1]})
    data = [s[s.skenario == k].n_cp.dropna().clip(lower=0.5) for k in sken]
    bp = axs[0].boxplot(data, positions=range(len(sken)), widths=0.55, patch_artist=True,
                        medianprops={"color": "black"}, flierprops={"marker": ".", "ms": 2})
    for b in bp["boxes"]:
        b.set_facecolor("#a6cbe3")
    axs[0].set_yscale("log")
    axs[0].axhline(100, color=gaya.MERAH, lw=0.8, ls="--")
    axs[0].text(len(sken) - 0.5, 115, "≤ 100 sampel: p99 = maksimum", color=gaya.MERAH, fontsize=6.3, ha="right")
    axs[0].set_xticks(range(len(sken)), [dt.label_skenario(k) for k in sken], fontsize=5.0)
    axs[0].set_ylabel("perkiraan n trace dengan sasaran\ndi critical path per jendela")
    axs[0].set_title("Ukuran sampel CI service sasaran (jendela injeksi)", loc="left")
    for c, k in zip([gaya.BIRU, gaya.ORANYE, gaya.HIJAU, gaya.MERAH, gaya.UNGU, gaya.BIRU_MUDA, gaya.HITAM, gaya.KUNING,
                     "#777"], sken):
        h = s[(s.skenario == k) & s.ci.notna()]
        axs[1].scatter(h.n_cp.clip(lower=0.5), h.ci, s=7, color=c, alpha=0.7, edgecolor="none",
                       label=dt.label_skenario(k).replace("\n", " "))
    axs[1].set_xscale("log")
    axs[1].set_yscale("log")
    axs[1].axhline(4.0, color=gaya.UNGU, lw=0.8, ls="--")
    axs[1].set_xlabel("n trace sasaran di critical path / jendela")
    axs[1].set_ylabel("CI sasaran")
    axs[1].legend(fontsize=5.3, frameon=False, loc="upper left", ncol=1, markerscale=1.5)
    gaya.catatan(fig, y=-0.1, teks="n = porsi_cp × n_trace (dibulatkan; dihitung dari log, bukan dicatat langsung). "
             "Run statis sah, jendela seluruhnya di dalam injeksi.")
    fig.tight_layout()
    gaya.simpan(fig, "gbr-b3-sampel-ci")


if __name__ == "__main__":
    main()
