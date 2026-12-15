"""Ringkasan pilot Tugas 2 (eksploratif): satu baris per run + cek kelengkapan log + estimasi varians antar-run.

Definisi (berlaku untuk tabel PILOT.md):
  - t_inj  = cap waktu ms pertama kali perintah injeksi dikirim ke pod sasaran (<injeksi>_pod.csv);
             t_akhir = selesai_unix di injeksi.csv.
  - jendela injeksi = jendela autoscaler yang interval Jaeger-nya [jendela_mulai, jendela_akhir] seluruhnya di
    dalam [t_inj, t_akhir]; jendela pra = jendela_akhir <= t_inj.
  - nilai per run = MEDIAN nilai service sasaran pada jendela injeksi (satu angka per run = satu repetisi).
  - kf_<k> benar = pilihan kontrafaktual kebijakan k pada jendela injeksi sama dengan service sasaran
    (dihitung pada semua jendela injeksi, tanpa syarat pemicu; kolom picu dilaporkan terpisah).
  - CI>=4 = porsi jendela injeksi dengan CI service sasaran >= CI_MIN (4,0).

Pemakaian: python3 -I ringkas_pilot.py <folder_pilot> [<folder_utama_tugas1>]
Keluaran: ringkasan.csv dan jendela_sasaran.csv di folder pilot, tabel Markdown ke stdout.
"""
import csv
import json
import math
import pathlib
import re
import statistics as st
import sys

CI_MIN = 4.0


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def med(xs):
    xs = [x for x in xs if x is not None]
    return st.median(xs) if xs else None


def wrk_p99(path):
    m = re.search(r"^\s+99\.000%\s+([\d.]+)(us|ms|s)\s*$", pathlib.Path(path).read_text(), re.M)
    if not m:
        return None
    return float(m.group(1)) * {"us": 1e-3, "ms": 1, "s": 1e3}[m.group(2)]


def baca_csv(p):
    with open(p) as fh:
        return list(csv.DictReader(fh))


def ringkas_run(d, run, inj_rows, inj_pod):
    rid = run["id"]
    meta = json.load(open(d / f"{rid}.meta.json"))
    t0, t1 = meta["t0"], meta["t1"]
    sk = meta["SK"]
    svc = None if sk == "nol" else sk.split(":")[0] + "-service"
    inj = [r for r in inj_rows if t0 <= float(r["mulai_unix"]) + 1 and float(r["mulai_unix"]) <= t1]
    kirim = [float(r["t_kirim_unix"]) for r in inj_pod if t0 <= float(r["t_kirim_unix"]) <= t1]
    t_inj = min(kirim) if kirim else meta["t_inj"]
    t_akhir = float(inj[0]["selesai_unix"]) if inj else t_inj + float(meta["LAMA"])
    rows = baca_csv(d / f"{rid}.autoscaler.csv")
    w_inj = [r for r in rows if float(r["jendela_mulai_unix"]) >= t_inj and float(r["jendela_akhir_unix"]) <= t_akhir]
    w_pra = [r for r in rows if float(r["jendela_akhir_unix"]) <= t_inj]
    acuan = svc or "text-service"            # run "nol": laporkan text-service sebagai acuan
    g = lambda rs, k: [f(r.get(f"{acuan}_{k}")) for r in rs]  # noqa: E731
    hasil = {
        "id": rid, "skenario": sk, "sasaran": acuan, "node": meta.get("node"),
        "n_jendela": len(rows), "n_inj": len(w_inj), "n_pra": len(w_pra),
        "jeda_kirim_s": round(t_inj - meta["t_inj"], 3),
        "ci": med(g(w_inj, "ci")), "ci_pra": med(g(w_pra, "ci")),
        "ri": med(g(w_inj, "ri")), "thr": med(g(w_inj, "thr")),
        "p99_self_ms": med(g(w_inj, "p99_ms")), "p50_dicp_ms": med(g(w_inj, "p50_dicp_ms")),
        "p99_dicp_ms": med(g(w_inj, "p99_dicp_ms")), "p50_dicp_pra_ms": med(g(w_pra, "p50_dicp_ms")),
        "p50_self_pra_ms": med(g(w_pra, "p50_ms")), "p50_self_ms": med(g(w_inj, "p50_ms")),
        "porsi_cp": med(g(w_inj, "porsi_cp")),
        "n_dicp": med(g(w_inj, "n_dicp")), "n_all": med(g(w_inj, "n")), "ci_all": med(g(w_inj, "ci_all")),
        "ci_all_pra": med(g(w_pra, "ci_all")), "sampling": meta.get("sampling", "0.1"),
        "sesudah_s": meta.get("SESUDAH"),
        "frac_ci_lolos": (sum(1 for x in g(w_inj, "ci") if x is not None and x >= CI_MIN) / len(w_inj)) if w_inj else None,
        "p99_cp_ms": med([f(r["p99_cp_ms"]) for r in w_inj]),
        "p99_cp_pra_ms": med([f(r["p99_cp_ms"]) for r in rows[:3]]),
        "picu_inj": sum(r["picu"] == "1" for r in w_inj),
        "wrk_p99_ms": wrk_p99(d / f"{rid}.wrk.txt"),
        "durasi_s": meta["durasi_run_s"], "kode_wrk": meta["kode"],
        "restart": int(meta["rs1"]) - int(meta["rs0"]), "sehat": meta["sehat"], "cek": meta["cek"],
        "n_trace_min": min(int(r["n_trace"]) for r in rows) if rows else 0,
        "n_trace_med": med([f(r["n_trace"]) for r in w_inj]),
        "galat": sum(bool(r["galat"]) for r in rows),
        "pod_baris": sum(1 for _ in open(d / f"{rid}.pod.csv")) - 1,
        "events": sum(1 for _ in open(d / f"{rid}.events.jsonl")) if (d / f"{rid}.events.jsonl").exists() else 0,
    }
    for k in ("naif", "lokalisasi", "throttle", "trim", "ri_saja"):
        hasil[f"kf_{k}"] = (sum(r[f"kf_{k}"] == acuan for r in w_inj) / len(w_inj)) if (w_inj and svc) else None
    hasil["kf_lokalisasi_kosong"] = sum(r["kf_lokalisasi"] == "" for r in w_inj)
    jendela = [{"id": rid, "skenario": sk, "fase": "inj" if r in w_inj else ("pra" if r in w_pra else "pasca"),
                "t_rel_s": round(float(r["jendela_akhir_unix"]) - t_inj, 1),
                **{k: r.get(f"{acuan}_{k}") for k in ("ci", "ri", "thr", "p99_ms", "p50_ms", "p50_dicp_ms",
                                                      "p99_dicp_ms", "porsi_cp", "n_dicp", "n", "ci_all")},
                "n_trace": r["n_trace"], "sampling": meta.get("sampling", "0.1"),
                "p99_cp_ms": r["p99_cp_ms"], "picu": r["picu"], "kf_lokalisasi": r["kf_lokalisasi"],
                "kf_naif": r["kf_naif"], "loadavg1": r["loadavg1"]} for r in rows]
    return hasil, jendela


def fmt(v, n=2):
    if v is None:
        return "–"
    if isinstance(v, float):
        return f"{v:.{n}f}".replace(".", ",")
    return str(v)


def varians_t1(d):
    """Median CI/RI/thr sasaran per run `statis` di eksperimen utama Tugas 1 (eksploratif, n=5 per skenario).
    Tugas 1 tidak mencatat batas jendela: dipakai pendekatan [t_unix-18, t_unix-3] (tunda Jaeger 3 s)."""
    runs = [r for r in baca_csv(d / "run.csv") if r["kebijakan"] == "statis"]
    inj = baca_csv(d / "injeksi.csv")
    per = {}
    for r in runs:
        t0, t1 = int(r["mulai_unix"]), int(r["selesai_unix"])
        x = next(i for i in inj if t0 <= int(i["mulai_unix"]) <= t1)
        a, b = int(x["mulai_unix"]), int(x["selesai_unix"])
        svc = r["skenario"].split(":")[0] + "-service"
        rows = [w for w in baca_csv(d / f"{r['id']}.autoscaler.csv")
                if float(w["t_unix"]) - 18 >= a and float(w["t_unix"]) - 3 <= b]
        nilai = {k: med([f(w.get(f"{svc}_{k}")) for w in rows]) for k in ("ci", "ri", "thr")}
        per.setdefault(r["skenario"], []).append(nilai)
    return per


def main():
    d = pathlib.Path(sys.argv[1])
    runs = baca_csv(d / "run.csv")
    inj_rows = baca_csv(d / "injeksi.csv")
    inj_pod = baca_csv(d / "injeksi_pod.csv")
    semua, jendela = [], []
    for r in runs:
        h, j = ringkas_run(d, r, inj_rows, inj_pod)
        semua.append(h)
        jendela += j
    for nama, isi in (("ringkasan.csv", semua), ("jendela_sasaran.csv", jendela)):
        with open(d / nama, "w", newline="") as fh:
            w = csv.DictWriter(fh, list(isi[0]))
            w.writeheader()
            w.writerows(isi)

    def kunci(h):
        sk = h["skenario"]
        m = re.match(r"(\w[\w-]*):cpu:(\d+)(?:@(\d+))?", sk)
        beban = int(m.group(2)) * int(m.group(3) or 100) if m else 0
        return (sk.split(":")[0], sk.split(":")[1] if ":" in sk else "", beban, h["id"])

    print("| Run | Skenario | Sasaran | CI | CI pra | CI≥4 (porsi jendela) | RI | throttle | p99 self (ms) | "
          "p50 self all (ms) pra→inj | p50 di-CP (ms) pra→inj | p99 di-CP (ms) | p99 CP (ms) pra→inj | wrk p99 (ms) | kf lokalisasi / naif / RI-saja "
          "/ trim benar | durasi (s) |")
    print("|" + "---|" * 16)
    for h in sorted(semua, key=kunci):
        print(f"| {h['id']} | {h['skenario']} | {h['sasaran'].replace('-service', '')} | {fmt(h['ci'])} | "
              f"{fmt(h['ci_pra'])} | {fmt(h['frac_ci_lolos'])} ({h['n_inj']}) | {fmt(h['ri'])} | {fmt(h['thr'])} | "
              f"{fmt(h['p99_self_ms'])} | {fmt(h['p50_self_pra_ms'], 3)}→{fmt(h['p50_self_ms'], 3)} | {fmt(h['p50_dicp_pra_ms'], 3)}→{fmt(h['p50_dicp_ms'], 3)} | "
              f"{fmt(h['p99_dicp_ms'])} | {fmt(h['p99_cp_pra_ms'])}→{fmt(h['p99_cp_ms'])} | {fmt(h['wrk_p99_ms'])} | "
              f"{fmt(h['kf_lokalisasi'])} / {fmt(h['kf_naif'])} / {fmt(h['kf_ri_saja'])} / {fmt(h['kf_trim'])} | "
              f"{fmt(h['durasi_s'], 0)} |")
    print("\n| Run | Skenario | sampling | n_trace/jendela (median) | n di-CP sasaran | n semua span | CI (di-CP) | CI semua span (pra→inj) |")
    print("|" + "---|" * 8)
    for h in sorted(semua, key=kunci):
        print(f"| {h['id']} | {h['skenario']} | {h['sampling']} | {fmt(h['n_trace_med'], 0)} | {fmt(h['n_dicp'], 1)} | "
              f"{fmt(h['n_all'], 0)} | {fmt(h['ci'])} | {fmt(h['ci_all_pra'])}→{fmt(h['ci_all'])} |")
    print("\nKelengkapan log:")
    for h in semua:
        print(f"  {h['id']}: jendela={h['n_jendela']} (inj {h['n_inj']}, pra {h['n_pra']}), n_trace_min={h['n_trace_min']},"
              f" galat={h['galat']}, kode_wrk={h['kode_wrk']}, restart={h['restart']}, sehat={h['sehat']}, cek={h['cek']},"
              f" pod.csv={h['pod_baris']} baris, events={h['events']}, jeda kirim injeksi={h['jeda_kirim_s']} s,"
              f" node={h['node']}, picu_inj={h['picu_inj']}, kf_lokalisasi kosong={h['kf_lokalisasi_kosong']}")
    dur = [h["durasi_s"] for h in semua]
    print(f"\nDurasi run (reset s.d. selesai): median {st.median(dur):.0f} s, min {min(dur):.0f}, maks {max(dur):.0f}")

    # Variasi antar-ulangan di pilot (sel yang diulang).
    grup = {}
    for h in semua:
        grup.setdefault(h["skenario"], []).append(h)
    for sk, hs in grup.items():
        if len(hs) > 1:
            print(f"Ulangan {sk}: CI = {[fmt(h['ci']) for h in hs]}, thr = {[fmt(h['thr']) for h in hs]}, "
                  f"p99 CP = {[fmt(h['p99_cp_ms']) for h in hs]}")

    if len(sys.argv) > 2:
        print("\nVariasi antar-run Tugas 1 (utama, kebijakan statis, n=5 per skenario; eksploratif):")
        for sk, vs in varians_t1(pathlib.Path(sys.argv[2])).items():
            ci = [v["ci"] for v in vs if v["ci"] is not None]
            sd = st.stdev(ci) if len(ci) > 1 else float("nan")
            lolos = sum(c >= CI_MIN for c in ci)
            print(f"  {sk}: median CI per run = {[round(c, 2) for c in ci]}, SD = {sd:.2f}, "
                  f"run dgn median CI>=4: {lolos}/{len(ci)}; thr = {[round(v['thr'], 2) for v in vs if v['thr'] is not None]}")
            for h in (0.25, 0.5):
                if sd == sd:
                    print(f"    n untuk setengah-lebar IK95% mean CI = {h}: {math.ceil((1.96 * sd / h) ** 2)}")


if __name__ == "__main__":
    main()
