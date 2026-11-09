"""Autoscaler eksperimen: memilih SATU service lalu menaikkan limit CPU-nya di tempat (in-place resize).

Mode (satu-satunya perbedaan antar-mode adalah cara MEMILIH service; pemicu dan aksi identik):
  statis      : tidak melakukan apa-apa, hanya mencatat (baseline tanpa kebijakan)
  naif        : pilih service dengan p99 self-time terbesar (pembanding FIRM Insight 2)
  lokalisasi  : pilih service ala FIRM: di antara service dengan CI >= CI_MIN, ambil RI terbesar
                (aturan pengganti SVM; ambang disetel dari data pilot, bukan dari data uji)

Setiap JENDELA detik:
  1. ambil trace /hotels dari Jaeger untuk jendela terakhir, hitung fitur (analisis/jejak.py)
  2. pemicu naik  : p99 T_CP > SLO           -> limit CPU service terpilih += LANGKAH (maks LIMIT_MAKS)
     pemicu turun : p99 T_CP < 0,5 x SLO selama TURUN_SETELAH jendela berturut-turut
                    -> service yang terakhir dinaikkan -= LANGKAH (min LIMIT_AWAL)
  3. tulis satu baris CSV keputusan (untuk analisis dan audit)

Pemakaian: python3 -I autoscaler.py <mode> <keluaran.csv> <detik_total>
Lingkungan: KUBECONFIG, NAMESPACE, URL_JAEGER (dari env-hotel.sh).
"""
import csv
import json
import os
import pathlib
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "analisis"))
import jejak  # noqa: E402

KONFIG = {
    "JENDELA": 15,          # detik; sama dengan periode sinkronisasi HPA
    "TUNDA_JAEGER": 3,      # detik; span dikirim tiap 1 s (BufferFlushInterval), beri jeda
    # Pemicu memakai p99 trace /hotels per jendela, jadi ambangnya diturunkan dengan aturan F1 (2 x p99 dasar)
    # dari jendela pra-injeksi pilot (median 8,96 ms): 17,92 ms. SLO wrk2 (12,96 ms) tetap dipakai untuk p99 run.
    "SLO_MS": float(os.environ.get("SLO_MS", "17.92")),
    "LANGKAH_M": 500,       # milicore per aksi
    "LIMIT_AWAL_M": 1000,   # limit bawaan DeathStarBench
    "LIMIT_MAKS_M": 3000,
    "REQUEST_M": 100,       # request bawaan; harus ikut di patch resize (lihat catatan F2)
    "TURUN_SETELAH": 4,     # jendela tenang berturut-turut sebelum menurunkan limit
    # p95 CI semua service di luar jendela injeksi pilot (4,7), dibulatkan ke atas.
    "CI_MIN": float(os.environ.get("CI_MIN", "5.0")),
}
CONTAINER = {s: f"hotel-reserv-{s}" for s in jejak.SASARAN}
NS = os.environ.get("NAMESPACE", "hotel-res")


def kubectl(*arg):
    return subprocess.run(["kubectl", "-n", NS, *arg], check=True, capture_output=True, text=True).stdout


def set_limit(service, milicore):
    """In-place resize semua pod service. Request ikut ditulis: patch merge hanya-limit menimpa request."""
    patch = json.dumps({"spec": {"containers": [{"name": CONTAINER[service], "resources": {
        "requests": {"cpu": f"{KONFIG['REQUEST_M']}m"}, "limits": {"cpu": f"{milicore}m"}}}]}})
    for p in kubectl("get", "pods", "-l", f"io.kompose.service={service}", "-o", "name").split():
        kubectl("patch", p, "--subresource", "resize", "--type", "merge", "-p", patch)


def pilih(mode, f):
    kandidat = {s: f[s] for s in jejak.SASARAN if s in f}
    if not kandidat:
        return None
    if mode == "naif":
        return max(kandidat, key=lambda s: kandidat[s]["p99_ms"])
    if mode == "lokalisasi":
        lolos = {s: v for s, v in kandidat.items() if v["ci"] >= KONFIG["CI_MIN"]}
        if not lolos:
            return None
        return max(lolos, key=lambda s: (lolos[s]["ri"], lolos[s]["ci"]))
    return None


def main():
    mode, keluaran, total = sys.argv[1], sys.argv[2], int(sys.argv[3])
    if mode not in ("statis", "naif", "lokalisasi"):
        sys.exit(f"mode tidak dikenal: {mode}")
    if mode == "lokalisasi" and KONFIG["CI_MIN"] != KONFIG["CI_MIN"]:
        sys.exit("CI_MIN belum diisi")
    url = os.environ["URL_JAEGER"]
    limit = {s: KONFIG["LIMIT_AWAL_M"] for s in jejak.SASARAN}
    riwayat_naik, tenang = [], 0
    kolom = ["t_unix", "mode", "n_trace", "p99_cp_ms", "aksi", "service", "limit_baru_m", "terpilih"] + \
            [f"{s}_{k}" for s in jejak.SASARAN for k in ("ri", "ci", "p99_ms")] + [f"limit_{s}_m" for s in jejak.SASARAN]
    with open(keluaran, "w", newline="") as fh:
        w = csv.DictWriter(fh, kolom)
        w.writeheader()
        json.dump(KONFIG, open(keluaran + ".konfig.json", "w"), indent=1)
        mulai = time.time()
        tick = mulai + KONFIG["JENDELA"]
        while time.time() - mulai < total:
            time.sleep(max(0, tick - time.time()))
            akhir = int((tick - KONFIG["TUNDA_JAEGER"]) * 1e6)
            tick += KONFIG["JENDELA"]
            try:
                f = jejak.fitur(jejak.ambil_trace(url, akhir - KONFIG["JENDELA"] * 1_000_000, akhir))
            except Exception as e:  # Jaeger sesaat tidak menjawab: catat dan lanjut
                f = {"n_trace": 0, "galat": str(e)}
            p99 = f.get("p99_cp_ms")
            baris = {"t_unix": round(time.time(), 1), "mode": mode, "n_trace": f["n_trace"],
                     "p99_cp_ms": None if p99 is None else round(p99, 3), "aksi": "-"}
            terpilih = pilih(mode, f) if p99 is not None and p99 > KONFIG["SLO_MS"] else None
            baris["terpilih"] = terpilih or ""
            if terpilih and limit[terpilih] < KONFIG["LIMIT_MAKS_M"]:
                limit[terpilih] += KONFIG["LANGKAH_M"]
                set_limit(terpilih, limit[terpilih])
                riwayat_naik.append(terpilih)
                baris.update(aksi="naik", service=terpilih, limit_baru_m=limit[terpilih])
                tenang = 0
            elif p99 is not None and p99 < 0.5 * KONFIG["SLO_MS"]:
                tenang += 1
                if tenang >= KONFIG["TURUN_SETELAH"] and riwayat_naik and mode != "statis":
                    s = riwayat_naik.pop()
                    limit[s] -= KONFIG["LANGKAH_M"]
                    set_limit(s, limit[s])
                    baris.update(aksi="turun", service=s, limit_baru_m=limit[s])
                    tenang = 0
            else:
                tenang = 0
            for s in jejak.SASARAN:
                v = f.get(s)
                if v:
                    baris.update({f"{s}_ri": round(v["ri"], 3), f"{s}_ci": round(v["ci"], 2),
                                  f"{s}_p99_ms": round(v["p99_ms"], 3)})
                baris[f"limit_{s}_m"] = limit[s]
            w.writerow(baris)
            fh.flush()


if __name__ == "__main__":
    main()
