"""Efek jumlah sampel pada CI (memisahkan mekanisme "p50 ikut naik" vs "sampel CI kecil"), eksploratif.

Dari trace mentah satu run (<id>.autoscaler.trace.csv.gz) dihitung, per jendela injeksi, CI service sasaran:
  - penuh      : semua trace yang tersimpan (pada sampling 1,0 = semua permintaan)
  - sub-sampel : trace diambil acak dengan peluang q (mis. 0,1 = mensimulasikan sampling Jaeger 0,1), diulang B kali
Definisi CI sama dengan Tugas 1: p99/p50 waktu-sendiri saat service di critical path (cp > 0), memakai
jejak_sn._persentil. Juga dilaporkan CI dari semua span (all) dan n sampel masing-masing.
Karena gangguan, run, dan trace-nya SAMA, beda CI penuh vs sub-sampel hanya berasal dari jumlah sampel.

Pemakaian: python3 -I subsampel_ci.py <folder_run> <id> [q=0.1] [B=200]
"""
import csv
import gzip
import json
import os
import pathlib
import random
import statistics as st
import sys

T1 = pathlib.Path(os.environ.get("SOCIAL_T1") or
                  pathlib.Path(__file__).resolve().parents[3] / "cloud-tugas-1/my-experiment/social")
sys.path.insert(0, str(T1 / "analisis"))
from jejak_sn import _persentil  # noqa: E402


def ci(xs):
    if not xs:
        return None
    p50 = _persentil(xs, 50)
    return _persentil(xs, 99) / p50 if p50 > 0 else None


def main():
    d, rid = pathlib.Path(sys.argv[1]), sys.argv[2]
    q = float(sys.argv[3]) if len(sys.argv) > 3 else 0.1
    B = int(sys.argv[4]) if len(sys.argv) > 4 else 200
    meta = json.load(open(d / f"{rid}.meta.json"))
    sk = meta["SK"]
    svc = sk.split(":")[0] + "-service" if sk != "nol" else "text-service"
    pod = [float(r["t_kirim_unix"]) for r in csv.DictReader(open(d / "injeksi_pod.csv"))
           if meta["t0"] <= float(r["t_kirim_unix"]) <= meta["t1"]]
    t_inj = min(pod) if pod else meta["t_inj"]
    t_akhir = t_inj + float(meta["LAMA"])
    jendela = {}
    with gzip.open(d / f"{rid}.autoscaler.trace.csv.gz", "rt") as fh:
        for r in csv.DictReader(fh):
            jendela.setdefault(float(r["jendela_akhir_unix"]), []).append(
                (int(r[f"cp_{svc}"]), int(r[f"all_{svc}"]) if r[f"all_{svc}"] else None))
    rng = random.Random(20261215)
    print(f"run {rid} ({sk}, sampling {meta.get('sampling')}), sasaran {svc}, q={q}, B={B}")
    print("fase | t_akhir-t_inj (s) | n trace | n di-CP | CI penuh | CI_all penuh | median CI sub-sampel [P10; P90] | "
          "median n di-CP sub | porsi sub tanpa CI | porsi sub CI>=4")
    for t, rows in sorted(jendela.items()):
        fase = "inj" if (t - 15 >= t_inj and t <= t_akhir) else ("pra" if t <= t_inj else "lain")
        dicp = [c for c, _ in rows if c > 0]
        semua = [a for _, a in rows if a is not None]
        cis, ns = [], []
        for _ in range(B):
            sub = [c for c, _ in rows if c > 0 and rng.random() < q]
            ns.append(len(sub))
            cis.append(ci(sub))
        ada = sorted(c for c in cis if c is not None)
        p = (lambda k: ada[min(len(ada) - 1, int(k * len(ada)))]) if ada else None
        f = lambda v: "–" if v is None else f"{v:.2f}"  # noqa: E731
        print(f"{fase} | {t - t_inj:.0f} | {len(rows)} | {len(dicp)} | {f(ci(dicp))} | {f(ci(semua))} | "
              f"{f(st.median(ada) if ada else None)} [{f(p(0.1) if p else None)}; {f(p(0.9) if p else None)}] | "
              f"{st.median(ns):.0f} | {1 - len(ada) / B:.2f} | {sum(c >= 4 for c in ada) / B:.2f}")


if __name__ == "__main__":
    main()
