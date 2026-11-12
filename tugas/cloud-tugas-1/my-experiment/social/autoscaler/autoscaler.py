"""Autoscaler eksperimen Social Network (salinan hotel/autoscaler/autoscaler.py; perbedaan ditandai [SN]).
Memilih SATU service lalu menaikkan limit CPU-nya di tempat (in-place resize).

Mode (satu-satunya perbedaan antar-mode adalah cara MEMILIH service; pemicu dan aksi identik):
  statis      : tidak melakukan apa-apa, hanya mencatat (baseline tanpa kebijakan)
  naif        : pilih service dengan p99 self-time terbesar di SEMUA panggilan, tanpa melihat critical path
                [SN] = dasbor latency per service biasa (pembanding FIRM Insight 2). Di Hotel semua service selalu
                di critical path sehingga kedua definisi sama; di Social Network tahap 1 paralel, jadi berbeda.
  lokalisasi  : pilih service ala FIRM: di antara service dengan CI >= CI_MIN, ambil RI terbesar
                (aturan pengganti SVM; ambang disetel dari data pilot, bukan dari data uji)
  [Eksp. 3] throttle : pilih service dengan rasio CPU throttling terbesar, hanya bila >= THR_MIN (tanpa trace)
  [Eksp. 3] trim     : TRIM = pilih service dengan RI terbesar (critical path, tanpa filter CI), lalu beraksi
                       HANYA bila service itu throttled (rasio >= THR_MIN); bila tidak, tidak beraksi.
  Rasio throttling = delta nr_throttled / delta nr_periods dari cgroup container (cpu.stat) selama jendela
  terakhir, dibaca langsung lewat kubectl exec (cAdvisor/Prometheus hanya memperbarui tiap ~15-19 s).
  Rasio ini dicatat untuk SEMUA mode (kolom <service>_thr), sehingga pilihan kontrafaktual bisa diaudit.

Setiap JENDELA detik:
  1. ambil trace POST /compose dari Jaeger untuk jendela terakhir, hitung fitur (analisis/jejak_sn.py)
  2. pemicu naik  : p99 T_CP > SLO           -> limit CPU service terpilih += LANGKAH (maks LIMIT_MAKS)
     pemicu turun : p99 T_CP < 0,5 x SLO selama TURUN_SETELAH jendela berturut-turut
                    -> service yang terakhir dinaikkan -= LANGKAH (min LIMIT_AWAL)
  3. tulis satu baris CSV keputusan (untuk analisis dan audit)

Pemakaian: python3 -I autoscaler.py <mode> <keluaran.csv> <detik_total>
Lingkungan: KUBECONFIG, NAMESPACE, URL_JAEGER (dari env-social.sh), SLO_MS dan CI_MIN (wajib, dari pilot).
"""
import csv
import json
import os
import pathlib
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "analisis"))
import jejak_sn as jejak  # noqa: E402

KONFIG = {
    "JENDELA": 15,          # detik; sama dengan periode sinkronisasi HPA
    "TUNDA_JAEGER": 3,      # detik; span dikirim tiap 1 s (BufferFlushInterval), beri jeda
    # [SN] Ambang ditetapkan dari pilot Social Network (aturan sama dengan Hotel) lewat lingkungan; tanpa nilai bawaan.
    "SLO_MS": float(os.environ["SLO_MS"]),
    "LANGKAH_M": 500,       # milicore per aksi
    "LIMIT_AWAL_M": int(os.environ.get("LIMIT_AWAL_M", "1000")),   # bawaan DeathStarBench; [Eksp. 4] bisa diubah
    "LIMIT_MAKS_M": 3000,
    # [Eksp. 4] ukuran aksi: "tetap" = +LANGKAH_M (Eksp. 1-3); "ganda" = limit x 2 (dibatasi LIMIT_MAKS_M)
    "LANGKAH": os.environ.get("LANGKAH", "tetap"),
    "REQUEST_M": 100,       # request bawaan; harus ikut di patch resize (lihat catatan F2)
    "TURUN_SETELAH": 4,     # jendela tenang berturut-turut sebelum menurunkan limit
    "CI_MIN": float(os.environ["CI_MIN"]),
    # [Eksp. 3] ambang rasio throttling (dari data Eksperimen 2, ditetapkan di pra-registrasi Eksp. 3)
    "THR_MIN": float(os.environ.get("THR_MIN", "nan")),
}
CONTAINER = {s: s for s in jejak.SASARAN}   # [SN] nama container = nama service
NS = os.environ.get("NAMESPACE", "social-net")


def kubectl(*arg):
    return subprocess.run(["kubectl", "-n", NS, *arg], check=True, capture_output=True, text=True).stdout


def set_limit(service, milicore):
    """In-place resize semua pod service. Request ikut ditulis: patch merge hanya-limit menimpa request."""
    patch = json.dumps({"spec": {"containers": [{"name": CONTAINER[service], "resources": {
        "requests": {"cpu": f"{KONFIG['REQUEST_M']}m"}, "limits": {"cpu": f"{milicore}m"}}}]}})
    for p in kubectl("get", "pods", "-l", f"service={service}", "-o", "name").split():
        kubectl("patch", p, "--subresource", "resize", "--type", "merge", "-p", patch)


def baca_cpustat(service):
    """(nr_periods, nr_throttled) cgroup container service, atau None bila gagal."""
    try:
        out = subprocess.run(["kubectl", "-n", NS, "exec", f"deploy/{service}", "-c", CONTAINER[service], "--",
                              "cat", "/sys/fs/cgroup/cpu.stat"], capture_output=True, text=True, timeout=5).stdout
        d = dict(b.split() for b in out.splitlines() if len(b.split()) == 2)
        return int(d["nr_periods"]), int(d["nr_throttled"])
    except Exception:
        return None


def baca_semua(pool):
    return dict(zip(jejak.SASARAN, pool.map(baca_cpustat, jejak.SASARAN)))


def rasio_thr(lama, baru):
    """Rasio periode yang di-throttle selama jendela; 0 bila container tidak memakai CPU (tidak ada periode)."""
    hasil = {}
    for s in jejak.SASARAN:
        a, b = lama.get(s), baru.get(s)
        if a is None or b is None or b[0] < a[0]:      # gagal baca atau pod diganti (counter mulai ulang)
            hasil[s] = None
        else:
            dp = b[0] - a[0]
            hasil[s] = (b[1] - a[1]) / dp if dp > 0 else 0.0
    return hasil


def pilih(mode, f, thr=None):
    kandidat = {s: f[s] for s in jejak.SASARAN if s in f}
    if mode == "throttle":
        sibuk = {s: v for s, v in (thr or {}).items() if v is not None and v >= KONFIG["THR_MIN"]}
        return max(sibuk, key=sibuk.get) if sibuk else None
    if not kandidat:
        return None
    if mode == "trim":
        s = max(kandidat, key=lambda s: kandidat[s]["ri"])
        v = (thr or {}).get(s)
        return s if v is not None and v >= KONFIG["THR_MIN"] else None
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
    if mode not in ("statis", "naif", "lokalisasi", "throttle", "trim"):
        sys.exit(f"mode tidak dikenal: {mode}")
    if mode in ("throttle", "trim") and KONFIG["THR_MIN"] != KONFIG["THR_MIN"]:
        sys.exit("THR_MIN belum diisi")
    if mode == "lokalisasi" and KONFIG["CI_MIN"] != KONFIG["CI_MIN"]:
        sys.exit("CI_MIN belum diisi")
    if KONFIG["LANGKAH"] not in ("tetap", "ganda"):
        sys.exit(f"LANGKAH tidak dikenal: {KONFIG['LANGKAH']}")
    url = os.environ["URL_JAEGER"]
    limit = {s: KONFIG["LIMIT_AWAL_M"] for s in jejak.SASARAN}
    riwayat_naik, tenang = [], 0
    kolom = ["t_unix", "mode", "n_trace", "p99_cp_ms", "aksi", "service", "limit_baru_m", "terpilih"] + \
            [f"{s}_{k}" for s in jejak.SASARAN for k in ("ri", "ci", "p99_ms", "p99_cp_ms", "porsi_cp")] + \
            [f"limit_{s}_m" for s in jejak.SASARAN] + [f"{s}_thr" for s in jejak.SASARAN]
    with open(keluaran, "w", newline="") as fh:
        w = csv.DictWriter(fh, kolom)
        w.writeheader()
        json.dump(KONFIG, open(keluaran + ".konfig.json", "w"), indent=1)
        pool = ThreadPoolExecutor(len(jejak.SASARAN))
        stat_lama = baca_semua(pool)
        mulai = time.time()
        tick = mulai + KONFIG["JENDELA"]
        while time.time() - mulai < total:
            time.sleep(max(0, tick - time.time()))
            akhir = int((tick - KONFIG["TUNDA_JAEGER"]) * 1e6)
            tick += KONFIG["JENDELA"]
            stat_baru = baca_semua(pool)                      # dibaca tepat di akhir jendela
            thr = rasio_thr(stat_lama, stat_baru)
            stat_lama = stat_baru
            try:
                f = jejak.fitur(jejak.ambil_trace(url, akhir - KONFIG["JENDELA"] * 1_000_000, akhir))
            except Exception as e:  # Jaeger sesaat tidak menjawab: catat dan lanjut
                f = {"n_trace": 0, "galat": str(e)}
            p99 = f.get("p99_cp_ms")
            baris = {"t_unix": round(time.time(), 1), "mode": mode, "n_trace": f["n_trace"],
                     "p99_cp_ms": None if p99 is None else round(p99, 3), "aksi": "-"}
            terpilih = pilih(mode, f, thr) if p99 is not None and p99 > KONFIG["SLO_MS"] else None
            baris["terpilih"] = terpilih or ""
            if terpilih and limit[terpilih] < KONFIG["LIMIT_MAKS_M"]:
                riwayat_naik.append((terpilih, limit[terpilih]))      # simpan limit lama untuk aturan turun
                baru = limit[terpilih] * 2 if KONFIG["LANGKAH"] == "ganda" else limit[terpilih] + KONFIG["LANGKAH_M"]
                limit[terpilih] = min(KONFIG["LIMIT_MAKS_M"], baru)
                set_limit(terpilih, limit[terpilih])
                baris.update(aksi="naik", service=terpilih, limit_baru_m=limit[terpilih])
                tenang = 0
            elif p99 is not None and p99 < 0.5 * KONFIG["SLO_MS"]:
                tenang += 1
                if tenang >= KONFIG["TURUN_SETELAH"] and riwayat_naik and mode != "statis":
                    s, limit[s] = riwayat_naik.pop()                 # kembali ke limit sebelum aksi terakhir
                    set_limit(s, limit[s])
                    baris.update(aksi="turun", service=s, limit_baru_m=limit[s])
                    tenang = 0
            else:
                tenang = 0
            for s in jejak.SASARAN:
                v = f.get(s)
                if v:
                    baris.update({f"{s}_ri": round(v["ri"], 3), f"{s}_ci": round(v["ci"], 2),
                                  f"{s}_p99_ms": round(v["p99_ms"], 3),
                                  f"{s}_p99_cp_ms": round(v["p99_cp_ms"], 3), f"{s}_porsi_cp": round(v["porsi_cp"], 3)})
                baris[f"limit_{s}_m"] = limit[s]
                baris[f"{s}_thr"] = None if thr[s] is None else round(thr[s], 3)
            w.writerow(baris)
            fh.flush()


if __name__ == "__main__":
    main()
