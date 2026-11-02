#!/usr/bin/env python3
"""Fase 1 (go/no-go): apakah lock baris total nasional menjadi bottleneck pada A1?

Pemakaian (dari folder my-experiment/):
  uv run --with pandas==2.3.3 --with matplotlib==3.11.2 python analisis/go_nogo.py [-o DIR] results/f1-ramp-A*
  (-o: folder keluaran di dalam analisis/, bawaan output-fase1)

Syarat go (DESAIN.md §6, ditetapkan sebelum data dilihat):
  S1  Pada beban yang sama, throughput sukses atau p95 A1 dan A3 berbeda >= 30%.
      Dihitung per bin target 25 RPS (rata-rata ulangan); harus terpenuhi di >= 3 bin berurutan.
  S2  Pada A1, p95 lock wait di sekitar knee >= 5x p95 lock wait pada beban rendah (target < 60 RPS).
  S3  Di sekitar knee, CPU tiap pod agregasi < 70% limit (0,35 core) dan CPU postgres < 70% limit (1,4 core).
Knee A1 = bin pertama (target >= 50 RPS) dengan throughput sukses rata-rata < 90% target.
Jendela "sekitar knee" = [t_knee - 15 s, t_knee + 45 s]; lebar ini menampung jeda rate() 20 s / 45 s.

Keluaran: analisis/<DIR>/{per-bin.csv, keputusan.md, fase1.png}
"""
import json
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

BIN = 25
CPU_AGREGASI_MAKS, CPU_POSTGRES_MAKS = 0.7 * 0.5, 0.7 * 2.0
OUT = Path(__file__).parent / "output-fase1"
WARNA = {"A1": "#5a2b8c", "A3": "#2e8b57"}


def baca_env(path):
    return dict(l.split("=", 1) for l in Path(path).read_text().splitlines() if "=" in l and not l.startswith("#"))


def muat(run):
    run = Path(run)
    meta = json.loads((run / "metadata.json").read_text())
    durasi = float(baca_env(run / "scenario.env")["DURATION"])
    w = pd.read_csv(run / "workload.csv")
    w = w[w.elapsed_s <= durasi].copy()  # baris terakhir loadgen = sisa request setelah jadwal selesai
    w["bin"] = (w.target_rps // BIN * BIN).astype(int)

    def metrik(nama):
        m = pd.read_csv(run / "metrics" / f"{nama}.csv")
        m["target"] = np.interp(m.timestamp_epoch, w.timestamp_epoch, w.target_rps)
        m["bin"] = (m.target // BIN * BIN).astype(int)
        return m

    pod = int(baca_env(run / "scenario.env").get("AGREGASI_REPLICAS", 2))
    return {"id": run.name, "mode": meta["mode"], "rep": meta["replicate"], "pod": pod,
            "tenang": meta.get("detik_sampai_tenang"), "w": w, "m": metrik}


def per_bin(r):
    t = r["w"].groupby("bin").agg(target=("target_rps", "mean"), sukses=("success", "mean"),
                                  gagal=("failed", "mean"), p95_ms=("p95_latency_ms", "median"))
    for nama in ["lock_wait_p95", "pool_wait_p95", "agregasi_p95"]:
        t[nama + "_ms"] = r["m"](nama).groupby("bin").value.median() * 1000
    t["cpu_agregasi_maks"] = r["m"]("cpu_agregasi").groupby("bin").value.max()
    t["cpu_postgres_maks"] = r["m"]("cpu_postgres").groupby("bin").value.max()
    return t.assign(mode=r["mode"], rep=r["rep"], run=r["id"]).reset_index()


def knee(tab):
    k = tab[(tab.bin >= 50) & (tab.sukses < 0.9 * tab.target)]
    return None if k.empty else int(k.bin.iloc[0])


def jendela(r, k):
    t0 = r["w"].loc[r["w"].target_rps >= k, "timestamp_epoch"].iloc[0]
    return t0 - 15, t0 + 45


def nilai_s2_s3(r, k):
    m = r["m"]
    lw = m("lock_wait_p95").dropna(subset=["value"])  # kolom series kosong untuk query tanpa label
    dasar = lw[lw.target < 60].value.median()
    a, b = jendela(r, k)
    sekitar = lw[(lw.timestamp_epoch >= a) & (lw.timestamp_epoch <= b)].value.median()
    cpu = m("cpu_agregasi")
    cpu = cpu[(cpu.timestamp_epoch >= a) & (cpu.timestamp_epoch <= b)].value.max()
    pg = m("cpu_postgres")
    pg = pg[(pg.timestamp_epoch >= a) & (pg.timestamp_epoch <= b)].value.max()
    sesi = m("db_sesi")
    sesi = sesi[(sesi.timestamp_epoch >= a) & (sesi.timestamp_epoch <= b)].groupby("series").value.mean().round(1)
    return {"lock_dasar_ms": dasar * 1000, "lock_knee_ms": sekitar * 1000, "rasio": sekitar / dasar,
            "cpu_agregasi_maks": cpu, "cpu_postgres_maks": pg, "sesi_db": sesi.to_dict()}


def streak(flag):
    best = cur = 0
    for f in flag:
        cur = cur + 1 if f else 0
        best = max(best, cur)
    return best


def gambar(runs, k_rata):
    fig, ax = plt.subplots(2, 3, figsize=(16, 8.5))
    ax = ax.ravel()
    for r in runs:
        gaya = dict(color=WARNA[r["mode"]], ls="-" if r["rep"] == 1 else "--", lw=1.4,
                    label=f'{r["mode"]} r{r["rep"]}')
        w = r["w"]
        ax[0].plot(w.target_rps, w.success.rolling(5, center=True).mean(), **gaya)
        ax[1].plot(w.target_rps, w.p95_latency_ms.rolling(5, center=True).median(), **gaya)
        if r["mode"] == "A1":
            lw = r["m"]("lock_wait_p95")
            pw = r["m"]("pool_wait_p95")
            ax[2].plot(lw.target, lw.value * 1000, **{**gaya, "label": f'lock wait {gaya["label"]}'})
            ax[2].plot(pw.target, pw.value * 1000, **{**gaya, "color": "#d9822b", "label": f'pool wait {gaya["label"]}'})
            s = r["m"]("db_sesi").pivot_table(index="target", columns="series", values="value")
            for kol, c in [("keadaan=tunggu_lock", "#c0392b"), ("keadaan=aktif", "#2c3e50"),
                           ("keadaan=idle_in_transaction", "#d9822b")]:
                if kol in s and r["rep"] == 1:
                    ax[5].plot(s.index, s[kol], color=c, lw=1.4, label=kol.split("=")[1])
        for i, (_, g) in enumerate(r["m"]("cpu_agregasi").groupby("series")):
            ax[3].plot(g.target, g.value, **{**gaya, "label": gaya["label"] if i == 0 else None})
        pg = r["m"]("cpu_postgres")
        ax[4].plot(pg.target, pg.value, **gaya)
    maks = max(r["w"].target_rps.max() for r in runs)
    ax[0].plot([0, maks], [0, maks], color="#999", ls=":", lw=1, label="target")
    ax[3].axhline(CPU_AGREGASI_MAKS, color="#999", ls=":", lw=1, label="70% limit")
    ax[3].axhline(0.5, color="#555", ls="-", lw=0.8, label="limit 500m")
    ax[4].axhline(CPU_POSTGRES_MAKS, color="#999", ls=":", lw=1, label="70% limit")
    judul = ["Throughput sukses (req/s)", "p95 latency loadgen (ms)", "A1: p95 lock wait & pool wait (ms)",
             "CPU per pod agregasi (core)", "CPU postgres (core)", "A1 r1: sesi PostgreSQL (rata-rata)"]
    for a, j in zip(ax, judul):
        a.set_title(j, fontsize=11)
        a.set_xlabel("target unggahan (RPS)")
        a.grid(alpha=0.3)
        if k_rata:
            a.axvline(k_rata, color="#c0392b", lw=0.8, ls="-.")
        a.legend(fontsize=7, loc="best")
    for i in (1, 2):
        ax[i].set_yscale("log")
    fig.suptitle(f"Fase 1: A1 (satu baris nasional) vs A3 (tertunda), ramp 10→{maks:.0f} RPS, "
                 f"{runs[0]['pod']} pod agregasi", fontsize=13)
    fig.tight_layout()
    fig.savefig(OUT / "fase1.png", dpi=130)


def main(args):
    global OUT
    if args[:1] == ["-o"]:
        OUT, args = Path(__file__).parent / args[1], args[2:]
    paths = args
    OUT.mkdir(exist_ok=True)
    runs = sorted((muat(p) for p in paths), key=lambda r: (r["mode"], r["rep"]))
    tabs = {r["id"]: per_bin(r) for r in runs}
    semua = pd.concat(tabs.values())
    semua.to_csv(OUT / "per-bin.csv", index=False, float_format="%.4g")

    rata = semua.groupby(["mode", "bin"])[["target", "sukses", "p95_ms"]].mean().unstack("mode")
    rata = rata.dropna()
    d_tp = (rata.sukses.A1 - rata.sukses.A3).abs() / rata.sukses.max(axis=1)
    d_p95 = (rata.p95_ms.A1 - rata.p95_ms.A3).abs() / rata.p95_ms.max(axis=1)
    flag = (d_tp >= 0.3) | (d_p95 >= 0.3)
    s1_streak = streak(flag)
    s1_awal = int(flag[flag].index[0]) if flag.any() else None

    baris, knees = [], []
    for r in runs:
        if r["mode"] != "A1":
            continue
        k = knee(tabs[r["id"]])
        knees.append(k)
        if k is None:
            baris.append({"run": r["id"], "knee": None})
            continue
        baris.append({"run": r["id"], "knee": k, **nilai_s2_s3(r, k)})
    k_a3 = [knee(tabs[r["id"]]) for r in runs if r["mode"] == "A3"]
    k_rata = np.mean([k for k in knees if k is not None]) if any(k is not None for k in knees) else None

    s2 = bool(baris) and all(b.get("knee") is not None and b["rasio"] >= 5 for b in baris)
    s3 = bool(baris) and all(b.get("knee") is not None and b["cpu_agregasi_maks"] < CPU_AGREGASI_MAKS
                             and b["cpu_postgres_maks"] < CPU_POSTGRES_MAKS for b in baris)
    s1 = s1_streak >= 3
    gambar(runs, k_rata)

    L = ["# Keputusan Fase 1 (go/no-go)", "",
         f"Run: {', '.join(r['id'] for r in runs)}", "",
         f"- Pod agregasi: {sorted({r['pod'] for r in runs})}; detik sampai tenang per run: "
         f"{ {r['id'][-20:]: r['tenang'] for r in runs} }",
         f"- Knee A1 per run (bin {BIN} RPS): {knees}; knee A3: {k_a3}",
         f"- S1: bin dengan selisih ≥ 30% berurutan terpanjang = {s1_streak} (mulai bin {s1_awal}) → **{'lolos' if s1 else 'tidak lolos'}**"]
    for b in baris:
        if b.get("knee") is None:
            L.append(f"- {b['run']}: A1 tidak mencapai knee sampai 500 RPS → S2/S3 tidak bisa dinilai")
            continue
        L.append(f"- {b['run']}: lock wait p95 {b['lock_dasar_ms']:.2f} → {b['lock_knee_ms']:.2f} ms "
                 f"(×{b['rasio']:.1f}); CPU agregasi maks {b['cpu_agregasi_maks']:.3f} core; "
                 f"CPU postgres maks {b['cpu_postgres_maks']:.3f} core; sesi DB {b['sesi_db']}")
    L += [f"- S2 (lock wait ≥ 5× di semua run A1) → **{'lolos' if s2 else 'tidak lolos'}**",
          f"- S3 (CPU agregasi < {CPU_AGREGASI_MAKS:.2f} dan postgres < {CPU_POSTGRES_MAKS:.1f} core) → "
          f"**{'lolos' if s3 else 'tidak lolos'}**", "",
          f"**Keputusan: {'GO' if (s1 and s2 and s3) else 'NO-GO / perlu tindak lanjut (DESAIN.md §6)'}**", "",
          "## Rata-rata per bin (A1 vs A3)", "",
          "| bin | target | sukses A1 | sukses A3 | p95 A1 (ms) | p95 A3 (ms) | selisih ≥30% |",
          "|---|---|---|---|---|---|---|"]
    for b, row in rata.iterrows():
        L.append(f"| {b} | {row.target.A1:.0f} | {row.sukses.A1:.0f} | {row.sukses.A3:.0f} | "
                 f"{row.p95_ms.A1:.0f} | {row.p95_ms.A3:.0f} | {'ya' if flag[b] else ''} |")
    (OUT / "keputusan.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[:13 + len(baris)]))


if __name__ == "__main__":
    main(sys.argv[1:])
