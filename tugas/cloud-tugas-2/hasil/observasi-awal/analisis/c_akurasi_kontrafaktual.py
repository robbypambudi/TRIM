"""(c) Akurasi pemilihan service KONTRAFAKTUAL per sinyal, per skenario, dengan IK bootstrap tingkat RUN.

Ide: log autoscaler mencatat RI, CI, p99 self-time, dan throttle ratio SEMUA service di setiap jendela, untuk
SEMUA kebijakan. Jadi pada jendela yang sama kita bisa bertanya "service mana yang AKAN dipilih aturan X?"
tanpa menjalankan aturan X. Aturan naif/lokalisasi/throttle/trim memakai autoscaler.pilih() Tugas 1 (identik).

Jendela yang dinilai = jendela "pemicu": t0 < t_unix <= t1 dan p99 critical path > SLO (saat autoscaler beraksi;
aturan sama dengan M5 dan tambahan_ri.py Tugas 1).
Benar = service terpilih == service sasaran (service yang diinjeksi; S4: text-service = penyebab latency).
Diam = aturan tidak memilih (lokalisasi tanpa kandidat CI >= 4; throttle/trim tanpa throttle >= 0,5) -> dihitung salah.

Dua basis data:
  B1 "statis"          : semua jendela pemicu pada run statis (sistem tidak pernah diubah autoscaler).
                         Akurasi = sum(benar)/sum(jendela) gabungan; IK = bootstrap klaster per run.
  B2 "pemicu-pertama"  : jendela pemicu PERTAMA tiap run, semua kebijakan pengubah limit + statis, dengan syarat belum
                         ada aksi sebelumnya (keadaan sistem masih sama dengan statis). Satu observasi biner per run.
                         HPA tidak dipakai: waktu scale HPA tidak tercatat, jadi tidak bisa dipastikan belum beraksi.
Run sah = O6 + O6b (sensitivitas O6 saja di berkas *-o6saja.csv). Skenario lonjakan beban tidak punya sasaran.
Keluaran: keluaran/c-akurasi-per-run.csv, c-akurasi-ringkas.csv, c-akurasi-ringkas-o6saja.csv,
          c-akurasi-pemicu-pertama.csv, c-akurasi.txt, gambar/gbr-c-akurasi-kontrafaktual.{png,pdf}
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import data_t1 as dt  # noqa: E402
import gaya  # noqa: E402

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import binomtest  # noqa: E402


def nilai_jendela(runs, jw, js):
    """Satu baris per (run, jendela pemicu, aturan): terpilih, benar, diam."""
    slo = {e: dt.konfig(e)["SLO_MS"] for e in runs.eksperimen.unique()}
    cimin = {e: dt.konfig(e)["CI_MIN"] for e in runs.eksperimen.unique()}
    info = runs.set_index(["eksperimen", "id"])
    pem = jw[jw.pemicu].merge(runs[["eksperimen", "id"]], on=["eksperimen", "id"])
    js_i = js.set_index(["eksperimen", "id", "k"]).sort_index()
    out = []
    for w in pem.itertuples():
        r = info.loc[(w.eksperimen, w.id)]
        if not r.sasaran:
            continue
        b = js_i.loc[(w.eksperimen, w.id, w.k)].reset_index().to_dict("records")
        f, thr = dt.fitur_jendela(b)
        for a in dt.PEMILIH:
            p = dt.pilih(a, f, thr, slo[w.eksperimen], cimin[w.eksperimen])
            if p == "TIDAK_ADA_DATA":
                continue
            out.append({"eksperimen": w.eksperimen, "id": w.id, "k": w.k, "t_rel": w.t_rel,
                        "sebelum_aksi": w.sebelum_aksi, "aturan": a, "terpilih": p or "",
                        "benar": p == r.sasaran, "diam": p is None,
                        "benar_cpu": bool(r.sasaran_cpu) and p in r.sasaran_cpu.split("+")})
    return pd.DataFrame(out)


def ringkas_statis(per_run):
    rows = []
    for (sk, a), g in per_run.groupby(["skenario", "aturan"]):
        pas = g[["n_benar", "n_jendela"]].to_numpy()
        est, lo, hi = dt.bootstrap_klaster(pas)
        pasd = g[["n_diam", "n_jendela"]].to_numpy()
        d_est, d_lo, d_hi = dt.bootstrap_klaster(pasd)
        acc_run = g.n_benar / g.n_jendela
        rows.append({"skenario": sk, "aturan": a, "n_run": len(g), "n_jendela": int(g.n_jendela.sum()),
                     "akurasi": est, "ik_bawah": lo, "ik_atas": hi,
                     "akurasi_run_median": acc_run.median(), "akurasi_run_min": acc_run.min(),
                     "akurasi_run_maks": acc_run.max(), "akurasi_run_sd": acc_run.std(ddof=1),
                     "porsi_diam": d_est, "diam_ik_bawah": d_lo, "diam_ik_atas": d_hi,
                     "akurasi_ke_cpu_lain": g.n_benar_cpu.sum() / g.n_jendela.sum()})
    return pd.DataFrame(rows)


def per_run_statis(runs, nj):
    st = runs[runs.kebijakan == "statis"][["eksperimen", "id", "skenario", "sah", "o6"]]
    x = nj.merge(st, on=["eksperimen", "id"])
    return (x.groupby(["eksperimen", "id", "skenario", "sah", "o6", "aturan"])
             .agg(n_jendela=("benar", "size"), n_benar=("benar", "sum"), n_diam=("diam", "sum"),
                  n_benar_cpu=("benar_cpu", "sum")).reset_index())


def main(runs=None, jw=None, js=None):
    if runs is None:
        runs = dt.muat_semua_run()
        jw, js = dt.muat_jendela(runs)
    runs = runs[runs.o6 & (runs.skenario != "semua:beban:600") & ~runs.kebijakan.str.startswith("hpa")]
    nj = nilai_jendela(runs, jw, js)
    pr = per_run_statis(runs, nj)
    pr.to_csv(dt.KELUARAN / "c-akurasi-per-run.csv", index=False)
    rs = ringkas_statis(pr[pr.sah])
    rs.to_csv(dt.KELUARAN / "c-akurasi-ringkas.csv", index=False)
    ringkas_statis(pr).to_csv(dt.KELUARAN / "c-akurasi-ringkas-o6saja.csv", index=False)

    # B2: pemicu pertama per run (semua kebijakan pengubah limit + statis), run sah
    sah = runs[runs.sah][["eksperimen", "id", "skenario", "kebijakan"]]
    x = nj[nj.sebelum_aksi].merge(sah, on=["eksperimen", "id"])
    pertama = x.sort_values("k").groupby(["eksperimen", "id", "aturan"]).head(1)
    rows2 = []
    for (sk, a), g in pertama.groupby(["skenario", "aturan"]):
        k, n = int(g.benar.sum()), len(g)
        ci = binomtest(k, n).proportion_ci(method="wilson")
        rows2.append({"skenario": sk, "aturan": a, "n_run": n, "benar": k, "akurasi": k / n,
                      "wilson_bawah": ci.low, "wilson_atas": ci.high, "porsi_diam": g.diam.mean(),
                      "t_rel_median_s": g.t_rel.median()})
    p2 = pd.DataFrame(rows2)
    p2.to_csv(dt.KELUARAN / "c-akurasi-pemicu-pertama.csv", index=False)

    teks = ["(c) Akurasi kontrafaktual. B1 = jendela pemicu run statis, sah O6+O6b, IK bootstrap klaster per run (5000x).",
            f"{'skenario':27s} {'aturan':11s} {'run':>3s} {'jdl':>4s}  akurasi [IK95]        diam   | B2 pemicu-pertama: akurasi [Wilson95] (n run)"]
    for sk in dt.URUTAN_SKENARIO:
        for a in dt.PEMILIH:
            r = rs[(rs.skenario == sk) & (rs.aturan == a)]
            q = p2[(p2.skenario == sk) & (p2.aturan == a)]
            if r.empty and q.empty:
                continue
            s1 = (f"{int(r.n_run.iloc[0]):3d} {int(r.n_jendela.iloc[0]):4d}  {r.akurasi.iloc[0]:.2f} "
                  f"[{r.ik_bawah.iloc[0]:.2f}, {r.ik_atas.iloc[0]:.2f}]   {r.porsi_diam.iloc[0]:.2f}") if not r.empty else " " * 38
            s2 = (f"{q.akurasi.iloc[0]:.2f} [{q.wilson_bawah.iloc[0]:.2f}, {q.wilson_atas.iloc[0]:.2f}] "
                  f"(n={int(q.n_run.iloc[0])}, diam {q.porsi_diam.iloc[0]:.2f})") if not q.empty else "-"
            teks.append(f"{sk:27s} {a:11s} {s1} | {s2}")
    s4 = rs[rs.skenario == "text:net:5+media:cpu:2@60"][["aturan", "akurasi_ke_cpu_lain"]]
    teks.append("\nS4: porsi jendela yang memilih media-service (diinjeksi CPU parsial, bukan penentu latency): " +
                ", ".join(f"{a}={v:.2f}" for a, v in s4.itertuples(index=False)))
    (dt.KELUARAN / "c-akurasi.txt").write_text("\n".join(teks) + "\n")
    print("\n".join(teks))
    gambar(rs, p2)
    return rs, p2


def gambar(rs, p2):
    sken = [s for s in dt.URUTAN_SKENARIO if s in set(rs.skenario)]
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(7.2, 4.6), sharex=True, gridspec_kw={"height_ratios": [2.2, 1]})
    lebar = 0.13
    for j, a in enumerate(dt.PEMILIH):
        dx = (j - (len(dt.PEMILIH) - 1) / 2) * lebar
        for i, sk in enumerate(sken):
            r = rs[(rs.skenario == sk) & (rs.aturan == a)]
            q = p2[(p2.skenario == sk) & (p2.aturan == a)]
            if not r.empty:
                y, lo, hi = r.akurasi.iloc[0], r.ik_bawah.iloc[0], r.ik_atas.iloc[0]
                ax.errorbar(i + dx, y, yerr=[[y - lo], [hi - y]], fmt="o", ms=3.6, color=gaya.WARNA_PEMILIH[a],
                            elinewidth=0.9, capsize=1.5)
                if a in ("lokalisasi", "throttle", "trim"):
                    ax2.bar(i + dx, r.porsi_diam.iloc[0], width=lebar * 0.9, color=gaya.WARNA_PEMILIH[a])
            if not q.empty:
                ax.plot(i + dx, q.akurasi.iloc[0], marker="_", ms=5, mew=1.2, color=gaya.WARNA_PEMILIH[a], ls="none")
            if r.empty and a in ("throttle", "trim"):
                ax.text(i + dx, 0.03, "×", ha="center", va="bottom", fontsize=7, color=gaya.ABU)
    for i, sk in enumerate(sken):
        n = rs[rs.skenario == sk].n_run.max()
        ax.text(i, 1.06, f"n={n} run", ha="center", fontsize=6.5, color="#444")
        if ":net:" in sk:
            for a_ in (ax, ax2):
                a_.axvspan(i - 0.5, i + 0.5, color="#f2f2f2", zorder=0)
    ax.axhline(1 / 11, color=gaya.ABU, lw=0.7, ls=":")
    ax.text(-0.45, 1 / 11 + 0.015, "tebakan acak 1/11", fontsize=6.5, color=gaya.ABU, ha="left")
    ax.set_ylim(-0.02, 1.12)
    ax.set_ylabel("akurasi pemilihan\n(porsi jendela pemicu, memilih sasaran)")
    from matplotlib.lines import Line2D
    leg = [Line2D([], [], marker="o", ls="none", ms=4, color=gaya.WARNA_PEMILIH[a], label=dt.LABEL_PEMILIH[a])
           for a in dt.PEMILIH]
    leg.append(Line2D([], [], marker="_", ls="none", ms=6, mew=1.2, color="#444", label="B2: jendela pemicu pertama"))
    ax.legend(handles=leg, ncol=4, loc="lower left", bbox_to_anchor=(0.0, 1.07), frameon=False, fontsize=6.5)
    ax2.set_ylabel("porsi jendela\n'diam' (tak memilih)")
    ax2.set_ylim(0, 1.05)
    ax2.set_xticks(range(len(sken)), [dt.label_skenario(s) for s in sken], rotation=0, fontsize=6.0)
    fig.suptitle("Akurasi kontrafaktual pemilihan service per sinyal (run statis, sah O6+O6b)", x=0.01, ha="left")
    gaya.catatan(fig, y=-0.01, teks="Titik = akurasi gabungan semua jendela pemicu (p99 critical path > 12,35 ms selama injeksi) pada run statis; "
             "batang galat = IK 95% bootstrap klaster per run. "
             "Garis pendek '−' = akurasi pada jendela pemicu pertama semua kebijakan (basis B2). "
             "× = throttle tidak dicatat (eksperimen utama). Latar abu = gangguan jaringan (menambah CPU tidak menolong; "
             "'diam' adalah perilaku yang diinginkan). S4: sasaran = text-service (penyebab latency).")
    fig.tight_layout()
    gaya.simpan(fig, "gbr-c-akurasi-kontrafaktual")


if __name__ == "__main__":
    main()
