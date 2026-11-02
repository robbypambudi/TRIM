#!/usr/bin/env python3
"""Analisis fenomena Workload -> Resource -> Performance (Bagian 2).

Pemakaian (jalankan dari folder analisis/):
  python bagian2_fenomena.py <output> <folder dataset> [<folder dataset> ...]
  contoh: python bagian2_fenomena.py output-bagian2 ../dataset ../v1-repo-9c8c686/dataset

Keluaran:
  jeda-metrik.csv          : seberapa terlambat metrik Prometheus bereaksi pada lonjakan beban (burst)
  ramp-sinyal.csv          : kapan tiap sinyal resource melewati ambang vs knee latency
  ramp-kurva.csv           : nilai per bin beban (5 RPS) untuk tiap ramp
  burst-amplifikasi.csv    : durasi degradasi, backlog, CPU setelah beban turun, estimasi waktu tunggu
  kapasitas-overload.csv   : throughput & efisiensi CPU saat jenuh, per run
  fenomena-1-ramp.png, fenomena-2-burst.png, fenomena-3-kapasitas.png
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from bagian1_dataset import CPU_LIMIT, SERIES, INK_2, GRID, per_pod  # gaya grafik ikut ter-set
from bagian1_indikator import P95_SLO_MS, SUSTAIN_S

import matplotlib.pyplot as plt

N_POD = 2
LIMIT_TOTAL = CPU_LIMIT * N_POD  # 1,0 core untuk seluruh deployment
BURST = (180, 300)               # jendela burst (scenarios/burst.env)
BASE_RPS = 30


def kampanye(exp: Path) -> str:
    return "v1" if "v1-repo" in str(exp) else "v2"


def load(exp: Path):
    """Deret per detik: data client + metrik Prometheus (jumlah/rata-rata antar pod)."""
    c = pd.read_csv(exp / "combined.csv").iloc[:-1].copy()  # buang baris drain (T4)
    meta = json.loads((exp / "metadata.json").read_text())
    t0 = meta["measurement_start_epoch"]
    c["t"] = (c["timestamp_epoch"] - t0).astype(int)  # dipotong, sama dengan bagian1_indikator
    c = c.drop_duplicates("t").set_index("t")
    c["p95_roll"] = c["p95_latency_ms"].rolling(5, min_periods=1).median()
    for name, col, agg in [("cpu_usage_45s", "cpu", "sum"), ("cpu_throttled_ratio", "throttle", "mean"),
                           ("cpu_pressure_waiting", "psi", "mean")]:
        d = per_pod(exp, name, t0)
        s = getattr(d, agg)(axis=1)
        s.index = s.index.round().astype(int)
        c[col] = s[~s.index.duplicated()].reindex(c.index).ffill()
    c["cpu_pct"] = c["cpu"] / LIMIT_TOTAL * 100
    c["completed"] = c["success"] + c["failed"]
    c["backlog"] = (c["sent"].cumsum() - c["completed"].cumsum()).clip(lower=0)
    c["tunggu_s"] = fifo_wait(c)
    return c, meta


def fifo_wait(c: pd.DataFrame) -> pd.Series:
    """Estimasi waktu dari request DIKIRIM sampai SELESAI, dengan asumsi antrean FIFO.

    loadgen mengukur latency sejak worker mulai mengirim, sehingga waktu antre di
    ThreadPoolExecutor tidak terhitung (coordinated omission). Request ke-n yang dikirim
    pada detik t selesai kira-kira pada detik pertama ketika jumlah kumulatif selesai >= n.
    NaN = belum selesai sampai jendela berakhir (tersensor).
    """
    sent, done = c["sent"].cumsum().to_numpy(), c["completed"].cumsum().to_numpy()
    t = c.index.to_numpy()
    idx = np.searchsorted(done, sent, side="left")
    out = np.where(idx < len(t), t[np.minimum(idx, len(t) - 1)] - t, np.nan)
    return pd.Series(np.where(c["sent"].to_numpy() > 0, out, np.nan), index=c.index)


def knee(c: pd.DataFrame):
    bad = c["p95_roll"] > P95_SLO_MS
    sustained = bad[::-1].rolling(SUSTAIN_S, min_periods=SUSTAIN_S).min()[::-1].fillna(0).astype(bool)
    over = c.index[sustained & (c.index > 10)]
    return int(over[0]) if len(over) else None


def first_cross(s: pd.Series, thr: float, after: int = 10):
    hit = s[(s.index > after) & (s >= thr)]
    return int(hit.index[0]) if len(hit) else None


# ---------------------------------------------------------------- jeda metrik
def jeda_metrik(bursts):
    """Respons langkah: beban naik 30 -> 250 RPS pada t=180. Kapan tiap metrik bereaksi?"""
    rows = []
    for exp, c in bursts:
        pre, post = c.loc[120:178, "cpu"].mean(), c.loc[240:298, "cpu"].mean()
        s = c.loc[BURST[0]:, :]
        rows.append({
            "run": f"{kampanye(exp)} {exp.name.split('-')[-1]}",
            "p95_client_100ms_s": first_cross(s["p95_latency_ms"], 100, BURST[0]) - BURST[0],
            "ingress_rps_60_s": first_cross(s["INGRESS_RPS"], 60, BURST[0]) - BURST[0],
            "throttle_5pct_s": first_cross(s["throttle"], 0.05, BURST[0]) - BURST[0],
            "cpu_50pct_naik_s": first_cross(s["cpu"], pre + 0.5 * (post - pre), BURST[0]) - BURST[0],
            "cpu_90pct_naik_s": first_cross(s["cpu"], pre + 0.9 * (post - pre), BURST[0]) - BURST[0],
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- fenomena 1: ramp
def ramp_sinyal(ramps):
    rows = []
    for exp, c in ramps:
        k = knee(c)
        r = {"run": f"{kampanye(exp)} {exp.name.split('-')[-1]}", "knee_t_s": k,
             "beban_knee_rps": round(c.loc[k, "target_rps"], 1)}
        for nama, col, thr in [("throttle_5pct", "throttle", 0.05), ("throttle_25pct", "throttle", 0.25),
                               ("cpu_70pct", "cpu_pct", 70), ("cpu_90pct", "cpu_pct", 90),
                               ("cpu_98pct", "cpu_pct", 98)]:
            t = first_cross(c[col], thr)
            r[f"{nama}_t_s"] = t
            r[f"{nama}_lead_s"] = None if t is None else k - t  # positif = mendahului knee
        t5 = r["throttle_5pct_t_s"]
        r["cpu_pct_saat_throttle_5pct"] = round(c.loc[t5, "cpu_pct"], 0)
        r["beban_saat_throttle_5pct"] = round(c.loc[t5, "target_rps"], 1)
        rows.append(r)
    return pd.DataFrame(rows)


def ramp_kurva(ramps, lag_s):
    """Kurva vs beban ditawarkan. Metrik Prometheus digeser -lag_s agar sejajar dengan beban."""
    rows = []
    for exp, c in ramps:
        d = c.copy()
        for col in ["cpu_pct", "throttle", "psi"]:
            d[col] = d[col].shift(-lag_s)
        d = d[d.index <= 600]
        d["bin"] = (d["target_rps"] // 5) * 5 + 2.5
        g = d.groupby("bin").agg(throughput=("success", "median"), cpu_pct=("cpu_pct", "median"),
                                 throttle_pct=("throttle", lambda s: 100 * s.median()),
                                 p95_ms=("p95_latency_ms", "median"), tunggu_s=("tunggu_s", "median"))
        g["run"], g["kampanye"] = f"{kampanye(exp)} {exp.name.split('-')[-1]}", kampanye(exp)
        rows.append(g.reset_index())
    return pd.concat(rows, ignore_index=True)


def figure_ramp(kurva, out: Path, lag_s: int):
    fig, ax = plt.subplots(2, 2, figsize=(11, 7), constrained_layout=True)
    fig.suptitle("Fenomena 1 — Ramp 10→300 RPS: CPU naik linear, latency patah di ±120 RPS (6 replikasi)",
                 x=0.01, ha="left", fontsize=11, fontweight="bold")
    warna = {"v1": SERIES[0], "v2": SERIES[1]}
    for run, g in kurva.groupby("run"):
        w = warna[g["kampanye"].iloc[0]]
        lab = dict(label=f"kampanye {g['kampanye'].iloc[0]}") if run.endswith("r1") else {}
        ax[0, 0].plot(g["bin"], g["throughput"], color=w, linewidth=1.3, **lab)
        ax[0, 1].plot(g["bin"], g["cpu_pct"], color=w, linewidth=1.3, **lab)
        ax[0, 1].plot(g["bin"], g["throttle_pct"], color=w, linewidth=1.3, linestyle="--")
        ax[1, 0].plot(g["bin"], g["p95_ms"], color=w, linewidth=1.3, **lab)
        ax[1, 1].scatter(g["cpu_pct"], g["p95_ms"], color=w, s=10, alpha=0.8, **lab)
    x = np.arange(0, 301)
    ax[0, 0].plot(x, x, color=INK_2, linestyle=":", linewidth=1, label="ideal (throughput = beban)")
    ax[0, 0].set_title("Workload → throughput"); ax[0, 0].set_ylabel("RPS sukses")
    ax[0, 1].set_title(f"Workload → resource (digeser −{lag_s} s, lihat jeda metrik)")
    ax[0, 1].set_ylabel("% dari limit CPU deployment")
    ax[0, 1].text(150, 40, "garis putus = % periode CFS di-throttle", color=INK_2, fontsize=8)
    ax[1, 0].set_title("Workload → latency p95 client (skala log)"); ax[1, 0].set_yscale("log")
    ax[1, 0].set_ylabel("ms")
    ax[1, 1].set_title("Resource → latency: p95 vs utilisasi CPU"); ax[1, 1].set_yscale("log")
    ax[1, 1].set_xlabel("utilisasi CPU (% limit)"); ax[1, 1].set_ylabel("ms")
    for a in (ax[0, 0], ax[0, 1], ax[1, 0]):
        a.set_xlabel("beban ditawarkan (target RPS, bin 5 RPS)")
        a.axvspan(117.5, 125, color=GRID, alpha=0.8, zorder=0)
    for a in (ax[1, 0], ax[1, 1]):
        a.axhline(P95_SLO_MS, color=INK_2, linestyle=":", linewidth=1)
    for a in ax.flat:
        a.legend(loc="upper left")
    fig.savefig(out / "fenomena-1-ramp.png", dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------- fenomena 2: burst
def burst_amplifikasi(bursts):
    rows = []
    for exp, c in bursts:
        end = BURST[1]
        pulih = c[(c.index >= end) & (c["p95_roll"] < P95_SLO_MS)]
        t_pulih = int(pulih.index[0]) if len(pulih) else None
        # CPU (median bergerak 15 s) baru turun di bawah 50% limit setelah backlog habis
        cpu_m = c["cpu_pct"].rolling(15, min_periods=1).median()
        turun = cpu_m[(cpu_m.index >= end) & (cpu_m < 50)]
        cpu_turun = int(turun.index[0]) - end if len(turun) else None
        cpu_setelah = round(c.loc[end:end + 120, "cpu_pct"].mean(), 0)
        saat = c.loc[BURST[0]:end - 1, "tunggu_s"]
        rows.append({
            "run": f"{kampanye(exp)} {exp.name.split('-')[-1]}",
            "durasi_burst_s": end - BURST[0],
            "backlog_puncak_req": int(c["backlog"].max()),
            "backlog_puncak_t_s": int(c["backlog"].idxmax()),
            "pulih_setelah_burst_s": None if t_pulih is None else t_pulih - end,
            "durasi_degradasi_s": None if t_pulih is None else t_pulih - BURST[0],
            "amplifikasi": None if t_pulih is None else round((t_pulih - BURST[0]) / (end - BURST[0]), 2),
            "cpu_rata2_120s_setelah_burst_pct": cpu_setelah,
            "cpu_turun_bawah_50pct_setelah_burst_s": cpu_turun,
            "tunggu_median_req_saat_burst_s": None if saat.isna().any() else round(saat.median(), 0),
            "tunggu_maks_s": None if saat.isna().any() else int(saat.max()),
            "req_burst_belum_selesai_akhir_jendela": int(saat.isna().sum()),
            "p95_loadgen_maks_ms": round(c["p95_latency_ms"].max(), 0),
        })
    return pd.DataFrame(rows)


def figure_burst(bursts, out: Path):
    fig, ax = plt.subplots(4, 1, figsize=(10, 11), sharex=True, constrained_layout=True)
    fig.suptitle("Fenomena 2 — Burst 120 s (30→250→30 RPS) menimbulkan degradasi ±5 menit (6 replikasi)",
                 x=0.01, ha="left", fontsize=11, fontweight="bold")
    warna = {"v1": SERIES[0], "v2": SERIES[1]}
    for i, (exp, c) in enumerate(bursts):
        w = warna[kampanye(exp)]
        lab = dict(label=f"kampanye {kampanye(exp)}") if exp.name.endswith("r1") else {}
        if i == 0:
            ax[0].plot(c.index, c["target_rps"], color=INK_2, linestyle="--", linewidth=1.2, label="beban ditawarkan")
        ax[0].plot(c.index, c["success"].rolling(5, min_periods=1).mean(), color=w, linewidth=1.1, **lab)
        ax[1].plot(c.index, c["backlog"] / 1000, color=w, linewidth=1.1, **lab)
        ax[2].plot(c.index, c["cpu_pct"], color=w, linewidth=1.1, **lab)
        ax[3].plot(c.index, c["p95_roll"], color=w, linewidth=1.1, **lab)
        # resolusi estimasi 1 s -> nilai < 2 s tidak bermakna, tidak digambar
        ax[3].plot(c.index, (c["tunggu_s"] * 1000).where(c["tunggu_s"] >= 2), color=w, linewidth=1.1, linestyle=":")
    ax[0].set_title("Workload vs throughput sukses (rata-rata bergerak 5 s)"); ax[0].set_ylabel("RPS")
    ax[1].set_title("Backlog: request terkirim tetapi belum selesai (antre di loadgen + in-flight)")
    ax[1].set_ylabel("ribu request")
    ax[2].set_title("CPU deployment (rate 45 s, apa adanya) — tetap jenuh setelah beban turun")
    ax[2].set_ylabel("% limit"); ax[2].set_ylim(0, 110)
    ax[3].set_title("p95 loadgen (garis penuh) vs estimasi waktu tunggu end-to-end FIFO (titik-titik)")
    ax[3].set_yscale("log"); ax[3].set_ylabel("ms"); ax[3].axhline(P95_SLO_MS, color=INK_2, linestyle=":", linewidth=1)
    ax[3].set_xlabel("detik sejak pengukuran dimulai")
    for a in ax:
        a.axvspan(*BURST, color=GRID, alpha=0.8, zorder=0)
        a.legend(loc="upper left")
    fig.savefig(out / "fenomena-2-burst.png", dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------- fenomena 3: kapasitas overload
def kapasitas(runs):
    rows = []
    for exp, c, meta in runs:
        prof = meta["profile"]
        if prof == "ramp":
            k = knee(c)
            w = c.loc[k + 30:600]
        elif prof == "burst":
            w = c.loc[BURST[0] + 30:BURST[1] - 1]
        else:
            w = c.loc[60:290]
        thr, cpu = w["success"].mean(), w["cpu"].mean()  # rata-rata, sama dengan bagian1_indikator
        rows.append({"run": f"{kampanye(exp)} {prof} r{meta['replicate']}", "profil": prof,
                     "jenuh": bool(w["p95_latency_ms"].median() > P95_SLO_MS),
                     "throughput_rps": round(thr, 1), "cpu_core": round(cpu, 3),
                     "cpu_ms_per_req": round(1000 * cpu / thr, 2),
                     "gagal_pct": round(100 * w["failed"].sum() / max(w["completed"].sum(), 1), 2),
                     "ingress_rps": round(w["INGRESS_RPS"].median(), 1),
                     "psi_waiting": round(w["psi"].median(), 3)})
    return pd.DataFrame(rows)


def figure_kapasitas(k: pd.DataFrame, out: Path):
    fig, ax = plt.subplots(figsize=(8, 4.5), constrained_layout=True)
    fig.suptitle("Fenomena 3 — CPU sama-sama ±1 core, throughput saat jenuh 91–120 RPS",
                 x=0.01, ha="left", fontsize=11, fontweight="bold")
    mark = {"constant": "o", "ramp": "s", "burst": "^"}
    for prof, g in k.groupby("profil"):
        sehat, jenuh = g[~g["jenuh"]], g[g["jenuh"]]
        for d, w, ket in [(jenuh, SERIES[1], "jenuh"), (sehat, SERIES[0], "sehat")]:
            if len(d):
                ax.scatter(d["cpu_core"], d["throughput_rps"], marker=mark[prof], color=w, s=45,
                           label=f"{prof}, {ket}")
        for _, r in jenuh[jenuh["throughput_rps"] < 110].iterrows():  # hanya run lemah yang diberi label
            ax.annotate(r["run"].replace(f" {prof}", ""), (r["cpu_core"], r["throughput_rps"]),
                        xytext=(4, 2), textcoords="offset points", fontsize=7, color=INK_2)
    x = np.linspace(0.7, 1.05, 10)
    ax.plot(x, x / 0.0077, color=INK_2, linestyle=":", linewidth=1, label="7,7 ms CPU/request (kondisi sehat)")
    ax.set_xlabel("CPU deployment (core, rata-rata)"); ax.set_ylabel("throughput sukses (RPS, rata-rata)")
    ax.legend(loc="upper left", fontsize=7)
    fig.savefig(out / "fenomena-3-kapasitas.png", dpi=150)
    plt.close(fig)


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    runs = []
    for root in sys.argv[2:]:
        for exp in sorted(Path(root).iterdir()):
            if not (exp / "combined.csv").exists():
                continue
            c, meta = load(exp)
            if meta["replicate"] == 0:
                continue
            runs.append((exp, c, meta))
    ramps = [(e, c) for e, c, m in runs if m["profile"] == "ramp"]
    bursts = [(e, c) for e, c, m in runs if m["profile"] == "burst"]

    j = jeda_metrik(bursts)
    lag = int(round(j["cpu_50pct_naik_s"].median()))
    j.to_csv(out / "jeda-metrik.csv", index=False)
    s = ramp_sinyal(ramps); s.to_csv(out / "ramp-sinyal.csv", index=False)
    kv = ramp_kurva(ramps, lag); kv.to_csv(out / "ramp-kurva.csv", index=False)
    figure_ramp(kv, out, lag)
    b = burst_amplifikasi(bursts); b.to_csv(out / "burst-amplifikasi.csv", index=False)
    figure_burst(bursts, out)
    k = kapasitas(runs); k.to_csv(out / "kapasitas-overload.csv", index=False)
    figure_kapasitas(k, out)

    pd.set_option("display.width", 250)
    for nama, df in [("jeda metrik (burst, detik setelah t=180)", j), ("ramp: sinyal vs knee", s),
                     ("burst: amplifikasi", b), ("kapasitas saat jenuh / fase stabil", k)]:
        print(f"\n## {nama}\n{df.to_string(index=False)}")
    print(f"\nlag yang dipakai untuk menggeser metrik Prometheus di kurva ramp: {lag} s")


if __name__ == "__main__":
    main()
