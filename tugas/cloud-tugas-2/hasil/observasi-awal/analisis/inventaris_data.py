"""Inventaris dataset Tugas 1 (RENCANA langkah 1.1): jumlah run, run sah, kolom log, resolusi, data hilang.

Keluaran (folder keluaran/):
  inventaris-eksperimen.csv : per eksperimen -> run total, sah O6, sah O6+O6b, skenario, kebijakan, ulangan
  inventaris-sel.csv        : per (eksperimen, skenario, kebijakan) -> n total / O6 / O6+O6b
  inventaris-kolom.csv      : per eksperimen -> kolom log autoscaler, jendela per run, n_trace, sel kosong
  inventaris-folder.csv     : semua folder results/ (termasuk pilot) dan jenis berkasnya
  inventaris.txt            : ringkasan teks
Pemakaian: python -I analisis/inventaris_data.py
"""
import csv
import pathlib
import statistics
import sys
from collections import Counter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import data_t1 as dt  # noqa: E402

import pandas as pd  # noqa: E402


def main():
    dt.KELUARAN.mkdir(parents=True, exist_ok=True)
    teks = []
    rows_e, rows_s, rows_k = [], [], []
    for e in dt.EKSPERIMEN:
        r = dt.muat_run(e)
        kf = dt.konfig(e)
        setelan = (dt.folder(e) / "setelan.txt")
        setel = dict(b.split("=", 1) for b in setelan.read_text().splitlines() if "=" in b) if setelan.exists() else {}
        rows_e.append({"eksperimen": e, "folder": dt.EKSPERIMEN[e], "run_total": len(r), "sah_O6": int(r.o6.sum()),
                       "sah_O6_O6b": int(r.sah.sum()), "skenario": " | ".join(sorted(r.skenario.unique())),
                       "kebijakan": " ".join(sorted(r.kebijakan.unique())), "ulangan": setel.get("ULANGAN", "?"),
                       "seed": setel.get("SEED", "?"), "mulai": setel.get("mulai", "?"),
                       "selesai": setel.get("selesai", "?"), "SLO_MS": kf["SLO_MS"], "CI_MIN": kf["CI_MIN"],
                       "JENDELA_s": kf["JENDELA"], "punya_thr": bool(r.punya_thr.all()),
                       "dikeluarkan_O6": " ".join(r[~r.o6].id), "dikeluarkan_O6b_saja": int((r.o6 & ~r.o6b).sum())})
        for (sk, keb), g in r.groupby(["skenario", "kebijakan"]):
            rows_s.append({"eksperimen": e, "skenario": sk, "kebijakan": keb, "n_total": len(g),
                           "n_O6": int(g.o6.sum()), "n_O6_O6b": int(g.sah.sum())})
        # kolom log & kelengkapan
        kol, n_jendela, ntr, kosong, total_sel = None, [], [], Counter(), Counter()
        dur = []
        for x in r.itertuples():
            log = dt.baca_log(e, x.id)
            kol = kol or list(log[0].keys())
            n_jendela.append(len(log))
            dur.append(x.selesai_unix - x.mulai_unix)
            for w in log:
                ntr.append(int(w["n_trace"]))
                for k, v in w.items():
                    suf = k.rsplit("_", 1)[-1] if "-service_" in k else k
                    if "-service_" in k:
                        suf = k.split("-service_", 1)[1]
                    total_sel[suf] += 1
                    kosong[suf] += v == ""
        grup = sorted({k.split("-service_", 1)[1] for k in kol if "-service_" in k})
        rows_k.append({"eksperimen": e, "n_kolom": len(kol),
                       "kolom_global": " ".join(k for k in kol if "-service" not in k),
                       "sinyal_per_service": " ".join(grup),
                       "jendela_per_run_median": statistics.median(n_jendela), "jendela_min": min(n_jendela),
                       "durasi_run_s_median": statistics.median(dur),
                       "n_trace_median": statistics.median(ntr), "n_trace_min": min(ntr),
                       "ri_kosong": f"{kosong['ri']}/{total_sel['ri']}",
                       "thr_kosong": f"{kosong['thr']}/{total_sel['thr']}" if total_sel["thr"] else "tidak dicatat",
                       "p99_cp_kosong": f"{kosong['p99_cp_ms']}/{total_sel['p99_cp_ms']}"})
    pd.DataFrame(rows_e).to_csv(dt.KELUARAN / "inventaris-eksperimen.csv", index=False)
    pd.DataFrame(rows_s).to_csv(dt.KELUARAN / "inventaris-sel.csv", index=False)
    pd.DataFrame(rows_k).to_csv(dt.KELUARAN / "inventaris-kolom.csv", index=False)

    # semua folder results/ (termasuk pilot) -> jenis berkas
    rows_f = []
    for d in sorted((dt.AKAR_T1 / "results").iterdir()):
        if not d.is_dir():
            continue
        jenis = Counter()
        for f in d.iterdir():
            n = f.name
            key = next((s for s in (".autoscaler.csv.konfig.json", ".autoscaler.csv", ".autoscaler.err", ".wrk.txt",
                                    ".fitur.csv", ".fitur.txt") if n.endswith(s)), n if f.is_file() else n + "/")
            jenis[key] += 1
        runcsv = d / "run.csv"
        n_run = sum(1 for _ in csv.DictReader(open(runcsv))) if runcsv.exists() else None
        rows_f.append({"folder": d.name, "n_run_csv": n_run, "berkas": "; ".join(f"{k} x{v}" for k, v in sorted(jenis.items()))})
    pd.DataFrame(rows_f).to_csv(dt.KELUARAN / "inventaris-folder.csv", index=False)

    for x in rows_e:
        teks.append(f"{x['eksperimen']:7s} total {x['run_total']:3d}  O6 {x['sah_O6']:3d}  O6+O6b {x['sah_O6_O6b']:3d}  "
                    f"thr={'ya' if x['punya_thr'] else 'TIDAK'}  ulangan={x['ulangan']}  {x['skenario']}")
    teks.append("")
    for x in rows_k:
        teks.append(f"{x['eksperimen']:7s} kolom {x['n_kolom']}  jendela/run {x['jendela_per_run_median']} (min "
                    f"{x['jendela_min']})  n_trace median {x['n_trace_median']} (min {x['n_trace_min']})  "
                    f"RI kosong {x['ri_kosong']}  thr kosong {x['thr_kosong']}  p99 kosong {x['p99_cp_kosong']}")
    (dt.KELUARAN / "inventaris.txt").write_text("\n".join(teks) + "\n")
    print("\n".join(teks))


if __name__ == "__main__":
    main()
