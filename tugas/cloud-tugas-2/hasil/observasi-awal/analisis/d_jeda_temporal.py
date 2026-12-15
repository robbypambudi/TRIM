"""(d) Jeda temporal per run: t0 (mulai injeksi) -> jendela pertama p99 > SLO -> aksi pertama -> pulih.

Definisi (semua dalam detik relatif t0, resolusi = 1 jendela 15 s; konvensi t_unix sama dengan M2/M6 Tugas 1):
  t_langgar1 : t_rel jendela pertama dengan t0 < t_unix <= t1 dan p99 critical path > SLO.
               Tersensor ("tanpa pelanggaran") bila tidak ada.
  t_aksi1    : t_rel aksi "naik" pertama dengan t0 < t_unix <= t1 (kebijakan pengubah limit).
               Tersensor ("tanpa aksi") bila kebijakan tidak pernah beraksi selama injeksi.
               statis: tidak berlaku. HPA: TIDAK TERCATAT (waktu scale-out tidak direkam) -> NaN.
  t_pulih    : M2 Tugas 1 (akhir jendela pertama yang diikuti 2 jendela lagi dengan p99 <= SLO, dihitung sejak t0).
               Tersensor bila tidak pulih sampai t1 + 60 s (nilai = lama injeksi + 60).
  t_pulih2   : (definisi baru, eksploratif) seperti M2 tetapi dicari SETELAH t_langgar1: jendela pertama sesudah
               pelanggaran pertama yang memulai 3 jendela berturut-turut dengan p99 <= SLO. M2 Tugas 1 bisa bernilai
               ~1 s bila p99 belum melanggar di awal injeksi (M2 tidak mensyaratkan pelanggaran lebih dulu).
  deteksi_ke_aksi = t_aksi1 - t_langgar1.
Run tersensor TIDAK dicampur ke median; jumlahnya dilaporkan terpisah.
Hubungan antarvariabel (eksploratif): Spearman(t_aksi1, M1) pada gangguan CPU, IK bootstrap per run.
Keluaran: keluaran/d-jeda-per-run.csv, d-jeda-ringkas.csv, d-jeda.txt, gambar/gbr-d1-jeda-temporal, gbr-d2-aksi-vs-m1
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import data_t1 as dt  # noqa: E402
import gaya  # noqa: E402

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import spearmanr  # noqa: E402

URUTAN_KEB = ["statis", "hpa50", "hpa70", "naif", "naif2", "lokalisasi", "throttle", "throttle2", "trim", "trim2"]


def per_run(runs, jw):
    rows = []
    for r in runs.itertuples():
        w = jw[(jw.eksperimen == r.eksperimen) & (jw.id == r.id)]
        lg = w[w.pemicu]
        ak = w[(w.aksi == "naik") & w.dalam_injeksi]
        aktif = r.kebijakan in dt.KEBIJAKAN_AKTIF
        t_l = lg.t_rel.min() if len(lg) else np.nan
        t_a = ak.t_rel.min() if (aktif and len(ak)) else np.nan
        # pulih setelah pelanggaran pertama: 3 jendela berturut-turut p99 <= SLO (p99 kosong = melanggar)
        t_p2 = np.nan
        if len(lg):
            ws = w.sort_values("k")
            ws = ws[ws.t_rel > t_l]
            ok = (~ws.langgar).to_numpy()
            for j in range(len(ok) - 2):
                if ok[j] and ok[j + 1] and ok[j + 2]:
                    t_p2 = ws.t_rel.iloc[j]
                    break
        rows.append({"eksperimen": r.eksperimen, "id": r.id, "skenario": r.skenario, "jenis": r.jenis,
                     "kebijakan": r.kebijakan, "sah": r.sah,
                     "t_langgar1_s": t_l, "tanpa_pelanggaran": len(lg) == 0,
                     "t_aksi1_s": t_a, "tanpa_aksi": aktif and len(ak) == 0,
                     "aksi_tercatat": aktif, "t_pulih_s": r.M2_pulih_s, "pulih_tersensor": r.M2_tersensor,
                     "t_pulih2_s": t_p2, "pulih2_tersensor": bool(len(lg)) and np.isnan(t_p2),
                     "deteksi_ke_aksi_s": t_a - t_l, "M1": r.M1_pelanggaran,
                     "n_jendela_langgar_injeksi": int(lg.shape[0]),
                     "aksi1_tepat": (ak.sort_values("t_rel").service_aksi.iloc[0] == r.sasaran) if len(ak) else np.nan})
    return pd.DataFrame(rows)


def q(x):
    x = x.dropna()
    return (x.median(), x.quantile(.25), x.quantile(.75), len(x)) if len(x) else (np.nan, np.nan, np.nan, 0)


def ringkas(pr):
    rows = []
    for (sk, keb), g in pr.groupby(["skenario", "kebijakan"]):
        b = {"skenario": sk, "kebijakan": keb, "n_run": len(g)}
        m, a, c, n = q(g.loc[~g.tanpa_pelanggaran, "t_langgar1_s"])
        b.update(langgar1_median=m, langgar1_q1=a, langgar1_q3=c, langgar1_n=n, tanpa_pelanggaran=int(g.tanpa_pelanggaran.sum()))
        if g.aksi_tercatat.any():
            m, a, c, n = q(g.loc[~g.tanpa_aksi, "t_aksi1_s"])
            b.update(aksi1_median=m, aksi1_q1=a, aksi1_q3=c, aksi1_n=n, tanpa_aksi=int(g.tanpa_aksi.sum()))
            m, a, c, n = q(g.loc[~g.tanpa_aksi & ~g.tanpa_pelanggaran, "deteksi_ke_aksi_s"])
            b.update(deteksi_ke_aksi_median=m, deteksi_ke_aksi_q3=c)
        m, a, c, n = q(g.loc[~g.pulih_tersensor, "t_pulih_s"])
        b.update(pulih_median=m, pulih_q1=a, pulih_q3=c, pulih_n=n, pulih_tersensor=int(g.pulih_tersensor.sum()))
        m, a, c, n = q(g.loc[~g.pulih2_tersensor & ~g.tanpa_pelanggaran, "t_pulih2_s"])
        b.update(pulih2_median=m, pulih2_q1=a, pulih2_q3=c, pulih2_n=n, pulih2_tersensor=int(g.pulih2_tersensor.sum()))
        b.update(M1_median=g.M1.median(), M1_q1=g.M1.quantile(.25), M1_q3=g.M1.quantile(.75))
        rows.append(b)
    return pd.DataFrame(rows)


def main(runs=None, jw=None, js=None):
    if runs is None:
        runs = dt.muat_semua_run()
        jw, js = dt.muat_jendela(runs)
    pr_all = per_run(runs[runs.o6], jw)
    pr_all.to_csv(dt.KELUARAN / "d-jeda-per-run.csv", index=False)
    pr = pr_all[pr_all.sah]
    rs = ringkas(pr)
    rs.to_csv(dt.KELUARAN / "d-jeda-ringkas.csv", index=False)

    teks = ["(d) Jeda temporal sejak t0 (detik; median [Q1-Q3] dari run TIDAK tersensor; run sah O6+O6b)",
            f"{'skenario':27s} {'kebijakan':10s} {'n':>2s}  {'p99>SLO pertama':22s} {'aksi pertama':24s} {'pulih (M2)':22s} {'pulih setelah langgar':22s} M1 median"]
    for sk in dt.URUTAN_SKENARIO:
        for keb in URUTAN_KEB:
            r = rs[(rs.skenario == sk) & (rs.kebijakan == keb)]
            if r.empty:
                continue
            r = r.iloc[0]
            f = lambda m, a, c: f"{m:5.1f} [{a:5.1f}-{c:5.1f}]" if not np.isnan(m) else "      -        "  # noqa: E731
            sl = f(r.langgar1_median, r.langgar1_q1, r.langgar1_q3) + f" s{int(r.tanpa_pelanggaran)}"
            sa = ("tidak tercatat" if keb.startswith("hpa") else "-") if pd.isna(r.get("aksi1_median", np.nan)) \
                and pd.isna(r.get("tanpa_aksi", np.nan)) else f(r.aksi1_median, r.aksi1_q1, r.aksi1_q3) + f" s{int(r.tanpa_aksi)}"
            sp = f(r.pulih_median, r.pulih_q1, r.pulih_q3) + f" s{int(r.pulih_tersensor)}"
            sp2 = f(r.pulih2_median, r.pulih2_q1, r.pulih2_q3) + f" s{int(r.pulih2_tersensor)}"
            teks.append(f"{sk:27s} {keb:10s} {int(r.n_run):2d}  {sl:22s} {sa:24s} {sp:22s} {sp2:22s} {r.M1_median:.2f}")
    teks.append("  (sK = jumlah run tersensor: tanpa pelanggaran / tanpa aksi / tidak pulih)")
    # hubungan: waktu aksi pertama vs M1 pada gangguan CPU, kebijakan pengubah limit, run beraksi
    h = pr[(pr.jenis == "cpu") & pr.aksi_tercatat & ~pr.tanpa_aksi].dropna(subset=["t_aksi1_s", "M1"])
    rho = spearmanr(h.t_aksi1_s, h.M1).statistic
    rng = np.random.default_rng(dt.SEED)
    bs = []
    for _ in range(3000):
        i = rng.integers(0, len(h), len(h))
        bs.append(spearmanr(h.t_aksi1_s.to_numpy()[i], h.M1.to_numpy()[i]).statistic)
    lo, hi = np.nanpercentile(bs, [2.5, 97.5])
    tanpa = pr[(pr.jenis == "cpu") & pr.tanpa_aksi]
    teks.append(f"\nGangguan CPU, run beraksi (n={len(h)}): Spearman(t_aksi1, M1) = {rho:+.2f} [IK95 {lo:+.2f}, {hi:+.2f}]")
    teks.append(f"  run beraksi: M1 median {h.M1.median():.2f}; run pengubah-limit TANPA aksi (n={len(tanpa)}): "
                f"M1 median {tanpa.M1.median():.2f}")
    tepat = h.dropna(subset=["aksi1_tepat"])
    for v, lab in ((True, "aksi pertama tepat sasaran"), (False, "aksi pertama salah sasaran")):
        g = tepat[tepat.aksi1_tepat == v]
        teks.append(f"  {lab}: n={len(g)}, M1 median {g.M1.median():.2f}, t_aksi1 median {g.t_aksi1_s.median():.1f} s")
    n_disc = pr.t_langgar1_s.dropna().round(0).value_counts().sort_index()
    teks.append("\nSebaran t_langgar1 (resolusi jendela; detik dibulatkan: jumlah run): " +
                ", ".join(f"{int(k)}:{v}" for k, v in n_disc.items()))
    (dt.KELUARAN / "d-jeda.txt").write_text("\n".join(teks) + "\n")
    print("\n".join(teks))
    gambar_d1(rs)
    gambar_d2(pr)
    return pr, rs


def gambar_d1(rs):
    sken = [s for s in dt.URUTAN_SKENARIO if s in set(rs.skenario)]
    fig, axs = plt.subplots(2, 5, figsize=(7.2, 5.0), sharex=True)
    for ax, sk in zip(axs.flat, sken):
        g = rs[rs.skenario == sk]
        kebs = [k for k in URUTAN_KEB if k in set(g.kebijakan)]
        ax.axvspan(0, 120, color="#fbe3d4", zorder=0, lw=0)
        label_y = []
        for y, keb in enumerate(kebs):
            r = g[g.kebijakan == keb].iloc[0]
            c = gaya.WARNA_KEB[keb]
            for (m, a, b_, mk, dy) in ((r.langgar1_median, r.langgar1_q1, r.langgar1_q3, "v", 0.18),
                                       (r.get("aksi1_median", np.nan), r.get("aksi1_q1", np.nan), r.get("aksi1_q3", np.nan), "o", 0),
                                       (r.pulih2_median, r.pulih2_q1, r.pulih2_q3, "s", -0.18)):
                if pd.notna(m):
                    ax.plot([a, b_], [y + dy, y + dy], color=c, lw=1.1)
                    ax.plot(m, y + dy, marker=mk, color=c, ms=3.4, mec="k", mew=0.3)
            lab = f"{keb} n={int(r.n_run)}"
            if r.pulih2_tersensor:
                lab += f" P{int(r.pulih2_tersensor)}"
            if pd.notna(r.get("tanpa_aksi", np.nan)) and r.tanpa_aksi:
                lab += f" A{int(r.tanpa_aksi)}"
            label_y.append(lab)
        ax.set_yticks(range(len(kebs)), label_y, fontsize=5.3)
        ax.set_ylim(-0.6, len(kebs) - 0.4)
        ax.invert_yaxis()
        ax.set_title(dt.label_skenario(sk).replace("\n", " "), fontsize=6.6)
        ax.set_xlim(-5, 185)
        ax.set_xticks([0, 60, 120, 180], ["0", "", "120", ""])
    for ax in axs[-1]:
        ax.set_xlabel("detik sejak t0", fontsize=6.5)
    for ax in axs.flat[len(sken):]:
        ax.axis("off")
    from matplotlib.lines import Line2D
    leg = [Line2D([], [], marker="v", ls="-", color="#555", ms=4, label="jendela pertama p99 > SLO"),
           Line2D([], [], marker="o", ls="-", color="#555", ms=4, label="aksi CPU pertama"),
           Line2D([], [], marker="s", ls="-", color="#555", ms=4, label="pulih setelah pelanggaran pertama"),
           plt.Rectangle((0, 0), 1, 1, fc="#fbe3d4", label="periode injeksi 0–120 s")]
    fig.legend(handles=leg, ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.03), frameon=False, fontsize=6.5)
    fig.suptitle("Urutan temporal injeksi → pelanggaran SLO → aksi → pemulihan per skenario dan kebijakan", x=0.01,
                 ha="left", y=1.06)
    fig.tight_layout()
    gaya.catatan(fig, y=-0.0, teks="Penanda = median, garis = IQR, dari run sah (O6+O6b) yang TIDAK tersensor; run tersensor "
                 "dicatat pada label sumbu-y: n = run sah, P = jumlah run tak pulih sampai akhir log (t0+180 s), A = jumlah run tanpa aksi selama injeksi. Resolusi 15 s (jendela autoscaler). HPA: waktu scale-out tidak tercatat. "
                 "Warna = kebijakan.")
    gaya.simpan(fig, "gbr-d1-jeda-temporal")


def gambar_d2(pr):
    h = pr[(pr.jenis == "cpu") & pr.aksi_tercatat]
    fig, ax = plt.subplots(figsize=(3.5, 2.6))
    rng = np.random.default_rng(1)
    for keb in [k for k in URUTAN_KEB if k in set(h.kebijakan)]:
        g = h[h.kebijakan == keb]
        x = g.t_aksi1_s.fillna(140) + rng.uniform(-2, 2, len(g))
        ax.scatter(x, g.M1 + rng.uniform(-0.01, 0.01, len(g)), s=10, color=gaya.WARNA_KEB[keb], alpha=0.8,
                   edgecolor="none", label=keb)
    ax.axvline(130, color=gaya.ABU, lw=0.6, ls=":")
    ax.text(140, 1.02, "tanpa\naksi", ha="center", fontsize=6, color="#444")
    ax.set_xlabel("aksi CPU pertama (detik sejak t0)")
    ax.set_ylabel("M1 porsi jendela melanggar SLO")
    ax.set_ylim(-0.03, 1.1)
    ax.legend(fontsize=5.5, frameon=False, ncol=2, loc="lower right")
    ax.set_title("Gangguan CPU: waktu aksi pertama vs M1", loc="left")
    fig.tight_layout()
    gaya.catatan(fig, y=-0.0, lebar=75, teks="Satu titik = satu run sah (kebijakan pengubah limit). Sedikit jitter "
                 "agar titik tidak bertumpuk. Resolusi 15 s.")
    gaya.simpan(fig, "gbr-d2-aksi-vs-m1")


if __name__ == "__main__":
    main()
