"""Analisis Eksperimen 3 (TRIM). Ditulis dan di-commit SEBELUM data utama Eksp. 3 diambil (lihat PRAREGISTRASI-EKSP3.md).
Memakai ulang definisi M1-M4 dari utama.py (Eksp. 2) tanpa mengubahnya; tambahan:

  - Skenario boleh berisi beberapa gangguan serentak ("a:b:c+d:e:f"); semua baris injeksi.csv yang mulai di dalam
    run dipakai. Jendela injeksi = [mulai paling awal, selesai paling akhir].
  M5 akurasi          : porsi aksi "naik" selama injeksi yang mengenai service yang diinjeksi gangguan CPU.
                        Tidak dihitung (kosong) bila tidak ada aksi.
  M5b aksi_sia_sia    : jumlah aksi "naik" selama injeksi yang mengenai service yang TIDAK diinjeksi gangguan CPU
                        (termasuk semua aksi pada skenario tanpa gangguan CPU).
  M6 waktu_deteksi_s  : detik dari mulai injeksi sampai aksi "naik" pertama (kosong bila tidak pernah beraksi).
  M7 alokasi_menganggur_core_s : integral (langkah 5 s) dari alokasi CPU TAMBAHAN yang tidak terpakai,
                        dijumlah atas 11 service:  sum_s max(0, L_s - 1) - min(max(0, L_s - 1), max(0, U_s - 1))
                        L_s = limit (core) x replika, U_s = pemakaian CPU (core, rate 30 s). 1 core = alokasi awal.
Perbandingan: berpasangan (skenario, ulangan), selisih median + IK bootstrap 95% (fungsi sama dengan Eksp. 2).
Pemakaian: python3 -I eksp3.py <folder_hasil> <PROMETHEUS_URL>
"""
import csv
import json
import pathlib
import statistics
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I tidak memuat folder skrip
import utama as u2  # noqa: E402

PASANGAN = [("trim", "lokalisasi"), ("trim", "naif"), ("trim", "throttle"), ("trim", "statis"),
            ("lokalisasi", "naif"), ("naif", "statis")]
METRIK = ("pelanggaran_slo", "waktu_pulih_s", "biaya_core_s", "p99_wrk_ms", "aksi_sia_sia",
          "alokasi_menganggur_core_s", "waktu_deteksi_s")


def alokasi_menganggur(url, mulai, selesai):
    sas = "|".join(u2.SASARAN)
    lim = {}
    q = (f'sum by (container) (kube_pod_container_resource_limits{{namespace="social-net",resource="cpu",'
         f'container=~"({sas})-service"}})')
    qu = (f'sum by (container) (rate(container_cpu_usage_seconds_total{{namespace="social-net",'
          f'container=~"({sas})-service"}}[30s]))')
    import urllib.parse
    import urllib.request

    def rentang(expr):
        p = urllib.parse.urlencode({"query": expr, "start": mulai, "end": selesai, "step": 5})
        with urllib.request.urlopen(f"{url}/api/v1/query_range?{p}", timeout=60) as r:
            return {s["metric"]["container"]: {float(t): float(v) for t, v in s["values"]}
                    for s in json.load(r)["data"]["result"]}
    lim, pakai = rentang(q), rentang(qu)
    total = 0.0
    for c, seri in lim.items():
        for t, L in seri.items():
            ekstra = max(0.0, L - 1.0)
            terpakai = min(ekstra, max(0.0, pakai.get(c, {}).get(t, 0.0) - 1.0))
            total += (ekstra - terpakai) * 5
    return total


def metrik_run(d, run, inj, url):
    i0 = min(int(x["mulai_unix"]) for x in inj)
    i1 = max(int(x["selesai_unix"]) for x in inj)
    gab = {"mulai_unix": i0, "selesai_unix": i1, "service": inj[0]["service"]}
    m = u2.metrik_run(d, run, gab, url)          # M1-M4 identik dengan Eksp. 2
    sasaran_cpu = {x["service"] + "-service" for x in inj if x["jenis"] == "cpu"}
    log = list(csv.DictReader(open(d / f"{run['id']}.autoscaler.csv")))
    aksi = [b for b in log if b["aksi"] == "naik" and i0 < float(b["t_unix"]) <= i1]
    m["n_aksi"] = len(aksi)
    m["akurasi"] = (sum(b["service"] in sasaran_cpu for b in aksi) / len(aksi)) if aksi else None
    m["aksi_sia_sia"] = sum(b["service"] not in sasaran_cpu for b in aksi)
    m["waktu_deteksi_s"] = (float(aksi[0]["t_unix"]) - i0) if aksi else None
    m["alokasi_menganggur_core_s"] = alokasi_menganggur(url, int(run["mulai_unix"]), int(run["selesai_unix"]))
    return m


def main():
    d, url = pathlib.Path(sys.argv[1]), sys.argv[2].rstrip("/")
    u2.SLO_TRACE = json.load(open(next(d.glob("*.autoscaler.csv.konfig.json"))))["SLO_MS"]
    runs = list(csv.DictReader(open(d / "run.csv")))
    injeksi = list(csv.DictReader(open(d / "injeksi.csv")))
    baris = []
    for run in runs:
        inj = [x for x in injeksi if int(run["mulai_unix"]) <= int(x["mulai_unix"]) <= int(run["selesai_unix"])]
        if len(inj) != run["skenario"].count("+") + 1:
            print(f"peringatan: run {run['id']} punya {len(inj)} injeksi; dilewati")
            continue
        b = {"id": run["id"], "kebijakan": run["kebijakan"], "skenario": run["skenario"],
             "ulangan": run["id"].split("-")[-1], "kode_wrk": run["kode_wrk"],
             "restart": int(run["restart_sesudah"]) - int(run["restart_sebelum"])}
        b.update(metrik_run(d, run, inj, url))
        baris.append(b)
    with open(d / "metrik-run.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(baris[0]))
        w.writeheader()
        w.writerows(baris)

    sah = [b for b in baris if b["kode_wrk"] == "0" and b["restart"] == 0]      # O6, sama dengan Eksp. 2
    teks = [f"run total {len(baris)}, sah {len(sah)}, dikeluarkan (O6): {[b['id'] for b in baris if b not in sah]}"]
    perb = []
    for sk in sorted({b["skenario"] for b in sah}):
        teks.append(f"\n== skenario {sk}")
        per = {}
        for b in sah:
            if b["skenario"] == sk:
                per.setdefault(b["kebijakan"], {})[b["ulangan"]] = b
        for keb in sorted(per):
            v = list(per[keb].values())
            ring = []
            for m in METRIK + ("n_aksi",):
                x = [r[m] for r in v if r[m] is not None]
                ring.append(f"{m}={statistics.median(x):.3g}" if x else f"{m}=-")
            akur = [r["akurasi"] for r in v if r["akurasi"] is not None]
            ring.append(f"akurasi={statistics.median(akur):.2f}" if akur else "akurasi=-")
            teks.append(f"  {keb:11s} n={len(v)} " + " ".join(ring))
        for a, b in PASANGAN:
            if a not in per or b not in per:
                continue
            ul = sorted(set(per[a]) & set(per[b]))
            for m in METRIK:
                xa, xb = [per[a][x][m] for x in ul], [per[b][x][m] for x in ul]
                if len(ul) < 2 or None in xa or None in xb:
                    continue
                med, lo, hi = u2.bootstrap_selisih(xa, xb)
                beda = "BEDA" if lo > 0 or hi < 0 else "tidak beda"
                perb.append({"skenario": sk, "a": a, "b": b, "metrik": m, "n": len(ul), "selisih_median": med,
                             "ik_bawah": lo, "ik_atas": hi, "kesimpulan": beda})
                teks.append(f"    {a}-{b} {m}: {med:+.3g} [{lo:+.3g}, {hi:+.3g}] {beda}")
    if perb:
        with open(d / "perbandingan.csv", "w", newline="") as f:
            w = csv.DictWriter(f, list(perb[0]))
            w.writeheader()
            w.writerows(perb)
    (d / "ringkasan.txt").write_text("\n".join(teks) + "\n")
    print("\n".join(teks))


if __name__ == "__main__":
    main()
