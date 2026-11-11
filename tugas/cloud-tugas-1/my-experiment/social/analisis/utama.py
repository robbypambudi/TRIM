"""Analisis eksperimen utama Social Network (salinan hotel/analisis/utama.py; perbedaan ditandai [SN]). Ditulis dan di-commit SEBELUM data utama diambil; lihat PRAREGISTRASI.md).

Pemakaian: python3 -I utama.py <folder_hasil> <PROMETHEUS_URL>
Keluaran di folder hasil: metrik-run.csv, perbandingan.csv, ringkasan.txt

Metrik per run (definisi terkunci):
  M1 pelanggaran_slo : porsi jendela 15 s dengan p99_cp_ms > SLO_TRACE, di antara jendela yang berakhir dalam
                       [mulai injeksi, selesai injeksi + 60 s]. Jendela tanpa trace dihitung melanggar.
  M2 waktu_pulih_s   : dari mulai injeksi sampai akhir jendela pertama yang diikuti 2 jendela berturut-turut
                       dengan p99 <= SLO_TRACE (termasuk jendela itu). Bila tidak pernah: lama injeksi + 60 (tersensor).
  M3 biaya_core_s    : integral jumlah limit CPU x replika ke-11 service sasaran selama [mulai, selesai] run
                       (kube_pod_container_resource_limits, langkah 5 s), dikurangi biaya statis 11 core x durasi. [SN]
  M4 p99_wrk_ms      : p99 end-to-end wrk2 (terkoreksi coordinated omission) untuk seluruh run.
  M5 akurasi         : (naif/lokalisasi) porsi jendela dalam injeksi yang memicu aksi "naik" dengan service = sasaran.
[SN] SLO_TRACE dibaca dari *.konfig.json autoscaler (ditetapkan di pra-registrasi), bukan konstanta.
Perbandingan: berpasangan menurut (skenario, ulangan) karena jadwal dan seed sama (O4). Selisih median dengan
interval kepercayaan bootstrap 95% (10.000 resample, seed 20261110). "Berbeda" hanya bila IK tidak memuat 0 (O9).
"""
import csv
import json
import pathlib
import random
import re
import statistics
import sys
import urllib.parse
import urllib.request

SLO_TRACE = None   # [SN] diisi di main() dari konfig autoscaler
JENDELA = 15
SESUDAH_INJEKSI = 60
SASARAN = ("compose-post", "text", "user", "media", "unique-id", "url-shorten", "user-mention", "post-storage",
           "user-timeline", "home-timeline", "social-graph")
PASANGAN = [("lokalisasi", "naif"), ("lokalisasi", "hpa70"), ("lokalisasi", "hpa50"), ("lokalisasi", "statis"),
            ("naif", "hpa70"), ("naif", "statis"), ("hpa70", "statis")]


def prom_range(url, q, mulai, selesai, langkah=5):
    p = urllib.parse.urlencode({"query": q, "start": mulai, "end": selesai, "step": langkah})
    with urllib.request.urlopen(f"{url}/api/v1/query_range?{p}", timeout=60) as r:
        hasil = json.load(r)["data"]["result"]
    return [(float(t), float(v)) for t, v in hasil[0]["values"]] if hasil else []


def p99_wrk(path):
    t = path.read_text()
    if "Recorded Latency)" not in t:
        return None
    m = re.search(r"^\s*99\.000%\s+([\d.]+)(us|ms|s|m)", t.split("Recorded Latency)")[1], re.M)
    return float(m.group(1)) * {"us": 1e-3, "ms": 1, "s": 1e3, "m": 6e4}[m.group(2)]


def metrik_run(d, run, injeksi, url):
    log = list(csv.DictReader(open(d / f"{run['id']}.autoscaler.csv")))
    i0, i1 = int(injeksi["mulai_unix"]), int(injeksi["selesai_unix"])
    jend = [(float(b["t_unix"]), float(b["p99_cp_ms"]) if b["p99_cp_ms"] else None, b) for b in log]
    # t_unix dicatat setelah jendela diproses; akhir jendela ~ t_unix - TUNDA_JAEGER, dianggap = t_unix.
    dalam = [j for j in jend if i0 < j[0] <= i1 + SESUDAH_INJEKSI]
    langgar = [j for j in dalam if j[1] is None or j[1] > SLO_TRACE]
    m = {"pelanggaran_slo": len(langgar) / len(dalam) if dalam else None}
    pulih = None
    setelah = [j for j in jend if j[0] > i0]
    for k in range(len(setelah) - 2):
        if all(x[1] is not None and x[1] <= SLO_TRACE for x in setelah[k:k + 3]):
            pulih = setelah[k][0] - i0
            break
    m["waktu_pulih_s"] = pulih if pulih is not None else (i1 - i0) + SESUDAH_INJEKSI
    m["pulih_tersensor"] = int(pulih is None)
    q = ('sum(kube_pod_container_resource_limits{namespace="social-net",resource="cpu",'
         f'container=~"({"|".join(SASARAN)})-service"}})')
    seri = prom_range(url, q, int(run["mulai_unix"]), int(run["selesai_unix"]))
    m["biaya_core_s"] = sum(max(v - float(len(SASARAN)), 0) * 5 for _, v in seri) if seri else None
    m["p99_wrk_ms"] = p99_wrk(d / f"{run['id']}.wrk.txt")
    aksi = [j for j in dalam if j[2]["aksi"] == "naik" and i0 < j[0] <= i1]
    m["akurasi"] = (sum(j[2]["service"] == injeksi["service"] + "-service" for j in aksi) / len(aksi)) if aksi else None
    m["n_aksi"] = len(aksi)
    return m


def bootstrap_selisih(a, b, n=10000, seed=20261110):
    sel = [x - y for x, y in zip(a, b)]
    rng = random.Random(seed)
    med = sorted(statistics.median(rng.choices(sel, k=len(sel))) for _ in range(n))
    return statistics.median(sel), med[int(0.025 * n)], med[int(0.975 * n) - 1]


def main():
    global SLO_TRACE
    d, url = pathlib.Path(sys.argv[1]), sys.argv[2].rstrip("/")
    SLO_TRACE = json.load(open(next(d.glob("*.autoscaler.csv.konfig.json"))))["SLO_MS"]
    runs = list(csv.DictReader(open(d / "run.csv")))
    inj = list(csv.DictReader(open(d / "injeksi.csv")))
    baris = []
    for run in runs:
        # Injeksi dicocokkan menurut waktu (bukan urutan baris) supaya run gagal di tengah tidak menggeser data.
        cocok = [x for x in inj if int(run["mulai_unix"]) <= int(x["mulai_unix"]) <= int(run["selesai_unix"])]
        if len(cocok) != 1:
            print(f"peringatan: run {run['id']} punya {len(cocok)} injeksi; dilewati")
            continue
        ij = cocok[0]
        b = {"id": run["id"], "kebijakan": run["kebijakan"], "skenario": run["skenario"],
             "ulangan": run["id"].split("-")[-1], "kode_wrk": run["kode_wrk"],
             "restart": int(run["restart_sesudah"]) - int(run["restart_sebelum"])}
        b.update(metrik_run(d, run, ij, url))
        baris.append(b)
    with open(d / "metrik-run.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(baris[0]))
        w.writeheader()
        w.writerows(baris)

    # O6: run dikeluarkan hanya bila wrk2 gagal atau ada restart pod di luar injeksi; tetap dilaporkan.
    sah = [b for b in baris if b["kode_wrk"] == "0" and b["restart"] == 0]
    keluar = [b["id"] for b in baris if b not in sah]
    teks = [f"run total {len(baris)}, sah {len(sah)}, dikeluarkan (O6): {keluar}"]
    perb = []
    for sk in sorted({b["skenario"] for b in sah}):
        teks.append(f"\n== skenario {sk}")
        per = {}
        for b in sah:
            if b["skenario"] == sk:
                per.setdefault(b["kebijakan"], {})[b["ulangan"]] = b
        for keb in sorted(per):
            v = per[keb].values()
            teks.append(f"  {keb:11s} n={len(v)} " + " ".join(
                f"{m}={statistics.median([x[m] for x in v if x[m] is not None]):.3g}"
                for m in ("pelanggaran_slo", "waktu_pulih_s", "biaya_core_s", "p99_wrk_ms")
                if any(x[m] is not None for x in v)))
        for a, b in PASANGAN:
            if a not in per or b not in per:
                continue
            ul = sorted(set(per[a]) & set(per[b]))
            for m in ("pelanggaran_slo", "waktu_pulih_s", "biaya_core_s", "p99_wrk_ms"):
                xa = [per[a][u][m] for u in ul]
                xb = [per[b][u][m] for u in ul]
                if len(ul) < 2 or None in xa or None in xb:
                    continue
                med, lo, hi = bootstrap_selisih(xa, xb)
                beda = "BEDA" if lo > 0 or hi < 0 else "tidak beda"
                perb.append({"skenario": sk, "a": a, "b": b, "metrik": m, "n": len(ul),
                             "selisih_median": med, "ik_bawah": lo, "ik_atas": hi, "kesimpulan": beda})
                teks.append(f"    {a}-{b} {m}: {med:+.3g} [{lo:+.3g}, {hi:+.3g}] {beda}")
    for keb in ("naif", "lokalisasi"):
        ak = [b for b in sah if b["kebijakan"] == keb and b["akurasi"] is not None]
        teks.append(f"\nakurasi {keb}: " + ", ".join(
            f"{sk}={statistics.median([b['akurasi'] for b in ak if b['skenario'] == sk]):.2f}"
            for sk in sorted({b['skenario'] for b in ak})))
    if perb:
        with open(d / "perbandingan.csv", "w", newline="") as f:
            w = csv.DictWriter(f, list(perb[0]))
            w.writeheader()
            w.writerows(perb)
    (d / "ringkasan.txt").write_text("\n".join(teks) + "\n")
    print("\n".join(teks))


if __name__ == "__main__":
    main()
