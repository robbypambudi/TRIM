"""(a) Profil temporal satu run representatif per skenario (sumbu x = detik relatif t0 injeksi).

Per skenario dipilih DUA run sah (O6+O6b) dengan aturan deterministik "M1 paling dekat ke median sel-nya"
(seri -> ulangan terkecil):
  - run statis (sinyal tanpa campur tangan autoscaler), dan
  - run satu kebijakan pengubah limit: eksperimen utama -> lokalisasi (ala FIRM); Eksp. 3 -> trim;
    Eksp. 4 (post-storage) -> trim2; Eksp. 4c (lonjakan beban) -> trim2.
Skenario yang ada di Eksp. 3 dan 4 (user:cpu:2, user:net:5, S4) diambil dari Eksp. 3.
Baris panel: p99 critical path vs SLO; RI, CI, throttle ratio service sasaran; limit CPU sasaran (run berkebijakan).
Penanda: segitiga = aksi "naik" (isi = ke sasaran, kosong = ke service lain), garis putus = saat pulih
(pulih setelah pelanggaran pertama, lihat d_jeda_temporal.py). Titik digambar pada t_unix - t0 (saat keputusan).
Lonjakan beban tidak punya service yang diinjeksi; yang digambar = compose-post-service (akar permintaan).
Keluaran: gambar/gbr-a1-profil-temporal-utama, gbr-a2-profil-temporal-eksp34, keluaran/a-run-representatif.csv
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

PILIHAN = {  # skenario -> (eksperimen, kebijakan pembanding)
    "text:cpu:2": ("utama", "lokalisasi"), "user-mention:cpu:2": ("utama", "lokalisasi"),
    "media:cpu:2": ("utama", "lokalisasi"), "text:net:5": ("utama", "lokalisasi"),
    "user:cpu:2": ("eksp3", "trim"), "url-shorten:cpu:2": ("eksp3", "trim"), "user:net:5": ("eksp3", "trim"),
    "text:net:5+media:cpu:2@60": ("eksp3", "trim"), "post-storage:cpu:2": ("eksp4", "trim2"),
    "semua:beban:600": ("eksp4c", "trim2"),
}


def representatif(runs, eks, sk, keb):
    g = runs[(runs.eksperimen == eks) & (runs.skenario == sk) & (runs.kebijakan == keb) & runs.sah].copy()
    if g.empty:
        return None
    g["jarak"] = (g.M1_pelanggaran - g.M1_pelanggaran.median()).abs()
    return g.sort_values(["jarak", "ulangan"]).iloc[0]


def t_pulih2(w, slo):
    """Pulih setelah pelanggaran pertama (sama dengan d_jeda_temporal.py)."""
    lg = w[w.pemicu]
    if lg.empty:
        return np.nan
    ws = w.sort_values("k")
    ws = ws[ws.t_rel > lg.t_rel.min()]
    ok = (~ws.langgar).to_numpy()
    for j in range(len(ok) - 2):
        if ok[j] and ok[j + 1] and ok[j + 2]:
            return ws.t_rel.iloc[j]
    return np.nan


def gambar(runs, jw, js, daftar, nama, judul):
    kol = len(daftar)
    fig, axs = plt.subplots(5, kol, figsize=(7.2, 7.4), sharex=True, squeeze=False)
    catat = []
    for c, sk in enumerate(daftar):
        eks, keb = PILIHAN[sk]
        slo, cimin = dt.konfig(eks)["SLO_MS"], dt.konfig(eks)["CI_MIN"]
        pasang = [("statis", representatif(runs, eks, sk, "statis")), (keb, representatif(runs, eks, sk, keb))]
        for peran, r in pasang:
            if r is None:
                continue
            svc = r.sasaran or "compose-post-service"
            w = jw[(jw.eksperimen == eks) & (jw.id == r.id)].sort_values("k")
            s = js[(js.eksperimen == eks) & (js.id == r.id) & (js.service == svc)].sort_values("k")
            warna = gaya.WARNA_KEB[peran]
            gaya_garis = dict(color=warna, lw=1.0, marker="o", ms=2.2)
            tp = t_pulih2(w, slo)
            catat.append({"skenario": sk, "eksperimen": eks, "kebijakan": peran, "id": r.id,
                          "M1": r.M1_pelanggaran, "M1_median_sel": runs[(runs.eksperimen == eks) & (runs.skenario == sk)
                                                                       & (runs.kebijakan == peran) & runs.sah].M1_pelanggaran.median(),
                          "t_pulih2_s": tp, "service_digambar": svc})
            axs[0, c].plot(w.t_rel, w.p99_cp_ms, **gaya_garis, label=peran)
            axs[1, c].plot(s.t_rel, s.ri, **gaya_garis)
            axs[2, c].plot(s.t_rel, s.ci.where(s.ci > 0), **gaya_garis)
            if s.thr.notna().any():
                axs[3, c].plot(s.t_rel, s.thr, **gaya_garis)
            if peran != "statis":
                axs[4, c].step(s.t_rel, s.limit_m / 1000, where="post", color=warna, lw=1.1)
                ak = w[w.aksi == "naik"]
                for a in ak.itertuples():
                    tepat = a.service_aksi == svc
                    for row in (0, 4):
                        y = a.p99_cp_ms if row == 0 else 3.25
                        axs[row, c].plot(a.t_rel, y if row else max(y, 1.5), marker="^", ms=4.5, mew=0.9,
                                         mfc=warna if tepat else "white", mec=warna, ls="none", zorder=5)
            if not np.isnan(tp):
                for row in range(5):
                    axs[row, c].axvline(tp, color=warna, lw=0.8, ls="--", alpha=0.9)
        dur = pasang[0][1].t1 - pasang[0][1].t0 if pasang[0][1] is not None else 120
        for row in range(5):
            axs[row, c].axvspan(0, dur, color="#fbe3d4", zorder=0, lw=0)
        axs[0, c].axhline(slo, color="k", lw=0.7, ls=":")
        axs[0, c].set_yscale("log")
        axs[0, c].set_ylim(2, 3000 if sk == "semua:beban:600" else 200)
        axs[2, c].axhline(cimin, color=gaya.UNGU, lw=0.7, ls=":")
        axs[2, c].set_yscale("log")
        axs[2, c].set_ylim(0.8, 400)
        axs[1, c].set_ylim(-0.6, 1.05)
        axs[3, c].axhline(dt.THR_MIN, color=gaya.HIJAU, lw=0.7, ls=":")
        axs[3, c].set_ylim(-0.05, 1.08)
        if not js[(js.eksperimen == eks)].thr.notna().any():
            axs[3, c].text(60, 0.75, "tidak dicatat", ha="center", va="center", fontsize=6, color=gaya.ABU)
        axs[4, c].set_ylim(0.8, 3.45)
        svc = (pasang[0][1].sasaran if pasang[0][1] is not None else "") or "compose-post (akar)"
        judul_k = "S4 (text net:5 +\nmedia cpu:2@60)" if sk.startswith("text:net:5+") else \
            dt.label_skenario(sk).replace(chr(10), " ")
        axs[0, c].set_title(f"{judul_k}\nsasaran: {svc.replace('-service', '')}", fontsize=6.3)
        axs[0, c].legend(fontsize=5.5, frameon=False, loc="upper right")
        axs[-1, c].set_xlabel("detik sejak t0")
        axs[-1, c].set_xlim(-35, 185)
        axs[-1, c].set_xticks([0, 60, 120, 180], ["0", "", "120", ""])
    lab = ["p99 critical path\n(ms, log)", "RI sasaran", "CI sasaran\n(log)", "throttle ratio\nsasaran",
           "limit CPU sasaran\n(core)"]
    for row, l in enumerate(lab):
        axs[row, 0].set_ylabel(l, fontsize=6.8)
    leg = [Line2D([], [], color="k", ls=":", lw=0.7, label="ambang (SLO 12,35 ms / CI_MIN 4,0 / THR_MIN 0,5)"),
           Line2D([], [], marker="^", color="#444", ls="none", ms=4.5, label="aksi naik ke sasaran"),
           Line2D([], [], marker="^", mfc="white", mec="#444", ls="none", ms=4.5, label="aksi naik ke service lain"),
           Line2D([], [], color="#444", ls="--", lw=0.8, label="pulih (3 jendela ≤ SLO)"),
           plt.Rectangle((0, 0), 1, 1, fc="#fbe3d4", label="periode injeksi")]
    fig.legend(handles=leg, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.035), frameon=False, fontsize=6.3)
    fig.suptitle(judul, x=0.01, ha="left", y=1.075)
    fig.tight_layout()
    gaya.catatan(fig, y=0.0, teks="Run representatif = run sah (O6+O6b) dengan M1 paling dekat ke median selnya. "
                 "Satu titik = satu jendela 15 s, digambar pada saat keputusan autoscaler (t_unix − t0). "
                 "CI kosong bila service tidak pernah berada di critical path pada jendela itu. "
                 "ID run: " + "; ".join(f"{x['id']} ({x['eksperimen']})" for x in catat))
    gaya.simpan(fig, nama)
    return catat


def main(runs=None, jw=None, js=None):
    if runs is None:
        runs = dt.muat_semua_run()
        jw, js = dt.muat_jendela(runs)
    c1 = gambar(runs, jw, js, ["text:cpu:2", "user-mention:cpu:2", "media:cpu:2", "text:net:5"],
                "gbr-a1-profil-temporal-utama",
                "Profil temporal run representatif — eksperimen utama (statis vs lokalisasi ala FIRM)")
    c2 = gambar(runs, jw, js, ["user:cpu:2", "url-shorten:cpu:2", "post-storage:cpu:2", "user:net:5",
                               "text:net:5+media:cpu:2@60", "semua:beban:600"],
                "gbr-a2-profil-temporal-eksp34",
                "Profil temporal run representatif — Eksp. 3/4/4c (statis vs TRIM)")
    df = pd.DataFrame(c1 + c2)
    df.to_csv(dt.KELUARAN / "a-run-representatif.csv", index=False)
    print(df.to_string(index=False))
    return df


if __name__ == "__main__":
    main()
