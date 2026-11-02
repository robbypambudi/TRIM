#!/usr/bin/env python3
"""Indikator kuantitatif per eksperimen untuk membandingkan replikasi.

Pemakaian:
  python bagian1_indikator.py <folder results> <folder output>   (jalankan dari folder analisis/ atau set PYTHONPATH)

Menghasilkan indikator-replikasi.csv:
  - constant : biaya CPU per request pada fase stabil (t = 60..290 s)
  - ramp     : knee = detik pertama p95 (median bergerak 5 s) > 100 ms yang BERTAHAN >= 30 s
               (lonjakan transien diabaikan dan dihitung terpisah), beban saat itu,
               throughput jenuh (median t >= knee+30 s s.d. akhir ramp)
  - burst    : p95 sebelum burst, waktu pulih = detik setelah burst berakhir sampai
               p95 (median bergerak 5 s) kembali < 100 ms, estimasi backlog. Jika belum pulih
               saat jendela berakhir, waktu_pulih_s kosong dan pulih_dalam_jendela = False
"""
import json
import sys
from pathlib import Path

import pandas as pd

P95_SLO_MS = 100  # ambang "latency rusak", kira-kira 7x p95 normal (±13 ms)
SUSTAIN_S = 30    # knee harus bertahan sekian detik agar tidak terpicu gangguan sesaat


def load(exp: Path):
    c = pd.read_csv(exp / "combined.csv").iloc[:-1].copy()  # buang baris drain (T4)
    meta = json.loads((exp / "metadata.json").read_text())
    c["t"] = c["timestamp_epoch"] - meta["measurement_start_epoch"]
    c["p95_roll"] = c["p95_latency_ms"].rolling(5, min_periods=1).median()
    return c, meta


def cpu_total(exp: Path, t0: float) -> pd.Series:
    """Jumlah CPU (core) semua pod per timestamp, dari rate 45 s."""
    d = pd.read_csv(exp / "metrics" / "cpu_usage_45s.csv")
    d["t"] = d["timestamp_epoch"] - t0
    return d.groupby("t")["value"].sum()


def constant(exp, c, meta):
    t0 = meta["measurement_start_epoch"]
    cpu = cpu_total(exp, t0)
    w = c[(c["t"] >= 60) & (c["t"] <= 290)]
    cores = cpu[(cpu.index >= 60) & (cpu.index <= 290)].mean()
    thr = w["success"].mean()
    return {"throughput_rps": round(thr, 1), "cpu_total_core": round(cores, 3),
            "cpu_ms_per_request": round(1000 * cores / thr, 2),
            "p95_median_ms": round(w["p95_latency_ms"].median(), 1)}


def ramp(exp, c, meta):
    bad = c["p95_roll"] > P95_SLO_MS
    # minimum p95_roll pada [t, t+SUSTAIN_S) > ambang  <=>  semua detik di jendela itu buruk
    sustained = bad[::-1].rolling(SUSTAIN_S, min_periods=SUSTAIN_S).min()[::-1].fillna(0).astype(bool)
    over = c[sustained & (c["t"] > 10)]
    if over.empty:
        return {}
    k = over.iloc[0]
    pre = bad & (c["t"] > 10) & (c["t"] < k["t"])
    transien = int((pre & ~pre.shift(fill_value=False)).sum())  # jumlah episode lonjakan sebelum knee
    sat = c[(c["t"] >= k["t"] + 30) & (c["t"] <= 600)]["success"]
    return {"knee_t_s": int(k["t"]), "knee_target_rps": round(k["target_rps"], 1),
            "lonjakan_transien_sebelum_knee": transien,
            "throughput_jenuh_rps": round(sat.median(), 1),
            "p95_awal_ms": round(c[c["t"] < 60]["p95_latency_ms"].median(), 1),
            "p95_jenuh_ms": round(c[c["t"] >= k["t"] + 30]["p95_latency_ms"].median(), 1)}


def burst(exp, c, meta):
    env = dict(l.split("=", 1) for l in (exp / "scenario.env").read_text().split()
               if "=" in l and not l.startswith("#"))
    start, dur = float(env.get("BURST_START", 180)), float(env.get("BURST_DURATION", 120))
    end = start + dur
    during = c[(c["t"] >= start) & (c["t"] < end)]
    after = c[(c["t"] >= end) & (c["p95_roll"] < P95_SLO_MS)]
    rec = int(after.iloc[0]["t"] - end) if not after.empty else None
    sat = during[during["t"] >= start + 30]["success"].median()
    backlog = int((during["sent"] - during["success"] - during["failed"]).clip(lower=0).sum())
    return {"p95_sebelum_ms": round(c[(c["t"] > 30) & (c["t"] < start)]["p95_latency_ms"].median(), 1),
            "p95_saat_burst_ms": round(during["p95_latency_ms"].median(), 1),
            "throughput_saat_burst_rps": round(sat, 1),
            "backlog_akhir_burst_req": backlog,
            "waktu_pulih_s": rec, "pulih_dalam_jendela": rec is not None}


def figure_replicates(runs, out: Path):
    """Ramp & burst: tiga replikasi ditumpuk, throughput (atas) dan p95 log (bawah)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from bagian1_dataset import SERIES, INK_2  # gaya & palet yang sama (rcParams ikut ter-set)

    fig, ax = plt.subplots(2, 2, figsize=(11, 6.5), sharex="col", constrained_layout=True)
    fig.suptitle("Konsistensi antar-replikasi — cpu-bound (2 pod × limit 500m)",
                 x=0.01, ha="left", fontsize=11, fontweight="bold")
    for j, prof in enumerate(["ramp", "burst"]):
        sel = sorted((m["replicate"], c) for c, m in runs if m["profile"] == prof)
        for i, (r, c) in enumerate(sel):
            if i == 0:
                ax[0, j].plot(c["t"], c["target_rps"], color=INK_2, linestyle="--", linewidth=1.2,
                              label="Beban ditawarkan")
            ax[0, j].plot(c["t"], c["success"].rolling(5, min_periods=1).mean(), color=SERIES[i],
                          label=f"Replikasi {r}")
            ax[1, j].plot(c["t"], c["p95_roll"], color=SERIES[i], label=f"Replikasi {r}")
        ax[0, j].set_title(f"{prof.capitalize()}: throughput sukses (rata-rata bergerak 5 s)")
        ax[0, j].set_ylabel("request/detik"); ax[0, j].set_ylim(bottom=0); ax[0, j].legend(loc="upper left")
        ax[1, j].axhline(P95_SLO_MS, color=INK_2, linewidth=1, linestyle=":")
        ax[1, j].text(5, P95_SLO_MS * 1.15, "ambang 100 ms", color=INK_2, fontsize=8)
        ax[1, j].set_yscale("log"); ax[1, j].set_title(f"{prof.capitalize()}: p95 latency client (median bergerak 5 s)")
        ax[1, j].set_ylabel("ms (skala log)"); ax[1, j].set_xlabel("detik sejak pengukuran dimulai")
    fig.savefig(out / "perbandingan-replikasi.png", dpi=150)
    plt.close(fig)


def main():
    results, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    rows, runs = [], []
    for exp in sorted(p for p in results.iterdir() if (p / "combined.csv").exists()):
        c, meta = load(exp)
        if meta["replicate"] == 0:  # pilot 30 s, bukan bagian matriks
            continue
        runs.append((c, meta))
        f = {"constant": constant, "ramp": ramp, "burst": burst}[meta["profile"]]
        rows.append({"experiment_id": meta["experiment_id"], "profil": meta["profile"],
                     "replikasi": meta["replicate"], **f(exp, c, meta)})
    s = pd.DataFrame(rows)
    s.to_csv(out / "indikator-replikasi.csv", index=False)
    figure_replicates(runs, out)
    for prof, g in s.groupby("profil"):
        print(f"\n## {prof}")
        print(g.dropna(axis=1, how="all").drop(columns=["profil"]).to_string(index=False))


if __name__ == "__main__":
    main()
