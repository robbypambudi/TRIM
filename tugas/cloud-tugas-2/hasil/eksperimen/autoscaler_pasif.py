"""Mode observasi-pasif (dry-run) untuk Tugas 2, turunan dari autoscaler Tugas 1.

Yang SAMA dengan Tugas 1 (diimpor langsung, tidak disalin, supaya definisinya identik):
  - fitur per jendela dari trace Jaeger: jejak_sn.fitur()  -> RI, CI, p99 self-time (cp & all), porsi_cp
  - rasio throttling cgroup: autoscaler.baca_semua() + autoscaler.rasio_thr()
  - aturan memilih service tiap kebijakan: autoscaler.pilih()
  - jendela 15 s, tunda Jaeger 3 s, SLO_MS, CI_MIN, THR_MIN

Yang BARU (tanpa aksi apa pun ke cluster):
  1. pilihan kontrafaktual setiap kebijakan per jendela (kf_naif, kf_lokalisasi, kf_throttle, kf_trim, kf_ri_saja)
     dihitung TANPA syarat pemicu; kolom `picu` = 1 bila p99 critical path > SLO (pemicu kebijakan aktif).
  2. komponen CI: p50 dan p99 self-time service saat berada di critical path (CI = p99_dicp / p50_dicp),
     p50 self-time "all", serta p50/p90 T_CP. Dipakai untuk menguji mekanisme "p50 ikut naik".
  3. batas jendela Jaeger yang presisi (jendela_mulai_unix, jendela_akhir_unix) untuk penyelarasan ke t0 injeksi.
  4. status pod sebenarnya per jendela (jumlah pod Running, limit CPU di status container, total restart).
  5. loadavg VM WSL2 per jendela (indikasi gangguan dari luar eksperimen).
  [v2, 15 Des 2026, atas temuan observasi awal G3/G4]
  6. jumlah sampel semua span per service (<s>_n) dan CI dari SEMUA span (<s>_ci_all = p99/p50 self-time all),
     sebagai pembanding CI ala FIRM yang hanya memakai trace saat service di critical path (<s>_n_dicp sampel).
     Catatan: _persentil Tugas 1 memberi p99 = maksimum bila n <= 100.
  7. trace mentah ringkas per jendela -> <keluaran tanpa .csv>.trace.csv.gz (satu baris per trace: T_CP dan
     waktu-sendiri cp/all tiap service), supaya sinyal bisa dihitung ulang dengan definisi/jendela/sub-sampel lain.
  [v3, 15 Des 2026, PILOT.md §7 butir 3: jam dinding WSL2 bisa melompat mundur ±0,17 s]
  8. jam monoton CLOCK_BOOTTIME (detik sejak boot VM WSL2; sama dengan /proc/uptime, tidak pernah melompat) di
     samping waktu Unix. Kolom ADITIF di akhir baris; penjadwal jendela tetap memakai time.time() seperti v2,
     sehingga semua nilai lama tidak berubah:
       bangun_unix, bangun_mono : saat pencatat bangun di akhir jendela (tepat sebelum cpu.stat dibaca)
       selisih_unix_mono        : bangun_unix - bangun_mono; berubah antar-jendela = jam dinding melompat
       jendela_mulai_mono, jendela_akhir_mono : batas jendela Jaeger (waktu Unix) dipetakan ke jam monoton
                                  memakai selisih_unix_mono jendela itu
       t_mono                   : pasangan monoton untuk t_unix (saat baris ditulis)

Pemakaian: python3 -I autoscaler_pasif.py <keluaran.csv> <detik_total>
Lingkungan: KUBECONFIG, NAMESPACE, URL_JAEGER, SLO_MS, CI_MIN, THR_MIN (sama dengan Tugas 1).
"""
import csv
import gzip
import json
import os
import pathlib
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

# Lokasi kode Tugas 1 (tidak diubah, hanya diimpor).
T1 = pathlib.Path(os.environ.get("SOCIAL_T1") or
                  pathlib.Path(__file__).resolve().parents[3] / "cloud-tugas-1/my-experiment/social")
sys.path.insert(0, str(T1 / "autoscaler"))
sys.path.insert(0, str(T1 / "analisis"))
import autoscaler as a1  # noqa: E402  (membaca SLO_MS/CI_MIN/THR_MIN dari lingkungan saat diimpor)
import jejak_sn as jejak  # noqa: E402

KEBIJAKAN_KF = ("naif", "lokalisasi", "throttle", "trim")
KOLOM_MONO = ["bangun_unix", "bangun_mono", "selisih_unix_mono", "jendela_mulai_mono", "jendela_akhir_mono", "t_mono"]


def jam_mono():
    """Jam monoton CLOCK_BOOTTIME dalam detik (basis yang sama dengan /proc/uptime dan helper mono() di skrip sh)."""
    return time.clock_gettime(time.CLOCK_BOOTTIME)


def persentil(x, p):
    return jejak._persentil(x, p) if x else None   # definisi persentil yang sama dengan Tugas 1


def fitur_plus(traces, data=None):
    """jejak.fitur() apa adanya + komponen tambahan. Nilai lama tidak dihitung ulang dengan cara lain."""
    f = jejak.fitur(traces)
    if data is None:
        data = [d for d in (jejak.latency_per_service(t) for t in traces) if d]
    if not data:
        return f
    tcp = [d[0] for d in data]
    f["p50_cp_ms"] = persentil(tcp, 50) / 1000
    f["p90_cp_ms"] = persentil(tcp, 90) / 1000
    for s in jejak.SASARAN:
        if s not in f:            # service dengan sampel < min_sampel juga dilewati oleh jejak.fitur
            continue
        di_cp = [d[1][s] for d in data if d[1].get(s, 0) > 0]
        semua = [d[2][s] for d in data if s in d[2]]
        f[s]["n_dicp"] = len(di_cp)
        f[s]["p50_dicp_ms"] = persentil(di_cp, 50) / 1000 if di_cp else None
        f[s]["p99_dicp_ms"] = persentil(di_cp, 99) / 1000 if di_cp else None
        f[s]["p50_ms"] = persentil(semua, 50) / 1000
        p50_all = persentil(semua, 50)
        f[s]["ci_all"] = persentil(semua, 99) / p50_all if p50_all else 0.0
    return f


def tulis_trace(gz, traces, akhir_s):
    """Satu baris per trace utuh: jendela, id, mulai, T_CP, lalu cp/all (us) tiap service ('' = tidak ada span)."""
    data = []
    for t in traces:
        d = jejak.latency_per_service(t)
        if not d:
            continue
        data.append(d)
        akar = min(t["spans"], key=lambda x: x["startTime"])
        gz.write(",".join([f"{akhir_s:.3f}", t["traceID"], str(akar["startTime"]), str(d[0])] +
                          [str(d[1].get(s, 0)) for s in jejak.SASARAN] +
                          [str(d[2][s]) if s in d[2] else "" for s in jejak.SASARAN]) + "\n")
    return data


def limit_m(nilai):
    """'1' -> 1000, '1500m' -> 1500, None -> None."""
    if not nilai:
        return None
    return int(nilai[:-1]) if nilai.endswith("m") else int(float(nilai) * 1000)


def baca_pod():
    """Status pod sebenarnya per service: (jumlah pod Running, limit CPU status container [m], total restart)."""
    try:
        out = subprocess.run(["kubectl", "-n", a1.NS, "get", "pods", "-l", "service", "-o", "json"],
                             capture_output=True, text=True, timeout=10).stdout
        hasil = {}
        for p in json.loads(out)["items"]:
            s = p["metadata"]["labels"].get("service")
            if s not in jejak.SASARAN:
                continue
            cs = (p["status"].get("containerStatuses") or [{}])[0]
            n, lim, rs = hasil.get(s, (0, None, 0))
            if p["status"].get("phase") == "Running" and not p["metadata"].get("deletionTimestamp"):
                n += 1
                lim = limit_m(((cs.get("resources") or {}).get("limits") or {}).get("cpu"))
            hasil[s] = (n, lim, rs + cs.get("restartCount", 0))
        return hasil
    except Exception:
        return {}


def bulat(v, n):
    return None if v is None else round(v, n)


def main():
    keluaran, total = sys.argv[1], int(sys.argv[2])
    K = a1.KONFIG
    if K["THR_MIN"] != K["THR_MIN"]:
        sys.exit("THR_MIN belum diisi (dibutuhkan untuk kontrafaktual throttle/trim)")
    url = os.environ["URL_JAEGER"]
    S = jejak.SASARAN
    kolom = (["t_unix", "mode", "n_trace", "p99_cp_ms", "aksi", "service", "limit_baru_m", "terpilih"]
             + [f"{s}_{k}" for s in S for k in ("ri", "ci", "p99_ms", "p99_cp_ms", "porsi_cp")]
             + [f"limit_{s}_m" for s in S] + [f"{s}_thr" for s in S]
             # --- kolom baru Tugas 2 ---
             + ["jendela_mulai_unix", "jendela_akhir_unix", "p50_cp_ms", "p90_cp_ms", "picu"]
             + [f"kf_{m}" for m in KEBIJAKAN_KF] + ["kf_ri_saja", "kf_ci_lolos"]
             + [f"{s}_{k}" for s in S for k in ("n_dicp", "p50_dicp_ms", "p99_dicp_ms", "p50_ms", "n", "ci_all")]
             + [f"{s}_{k}" for s in S for k in ("pod", "limit_status_m", "restart")]
             + ["loadavg1", "galat"]
             + KOLOM_MONO)                                       # [v3] kolom jam monoton, aditif
    gz = gzip.open(keluaran.removesuffix(".csv") + ".trace.csv.gz", "wt")
    gz.write(",".join(["jendela_akhir_unix", "trace_id", "mulai_us", "tcp_us"] + [f"cp_{s}" for s in S] +
                      [f"all_{s}" for s in S]) + "\n")
    with open(keluaran, "w", newline="") as fh:
        w = csv.DictWriter(fh, kolom)
        w.writeheader()
        pool = ThreadPoolExecutor(len(S) + 1)
        stat_lama = a1.baca_semua(pool)
        mulai = time.time()
        mulai_mono = jam_mono()
        json.dump(dict(K, MODE="pasif", T1=str(T1), mulai_unix=mulai, mulai_mono=mulai_mono),
                  open(keluaran + ".konfig.json", "w"), indent=1)
        tick = mulai + K["JENDELA"]
        while time.time() - mulai < total:
            time.sleep(max(0, tick - time.time()))
            bangun_mono, bangun_unix = jam_mono(), time.time()   # [v3] pasangan jam saat bangun
            akhir = int((tick - K["TUNDA_JAEGER"]) * 1e6)
            awal = akhir - K["JENDELA"] * 1_000_000
            tick += K["JENDELA"]
            job_pod = pool.submit(baca_pod)
            stat_baru = a1.baca_semua(pool)                     # dibaca tepat di akhir jendela (sama dgn T1)
            thr = a1.rasio_thr(stat_lama, stat_baru)
            stat_lama = stat_baru
            try:
                tr = jejak.ambil_trace(url, awal, akhir)
                f = fitur_plus(tr, tulis_trace(gz, tr, akhir / 1e6))
            except Exception as e:
                f = {"n_trace": 0, "galat": str(e)}
            p99 = f.get("p99_cp_ms")
            t_mono = jam_mono()                                    # [v3] diambil tepat sebelum t_unix
            baris = {"t_unix": round(time.time(), 1), "mode": "pasif", "n_trace": f["n_trace"],
                     "p99_cp_ms": bulat(p99, 3), "aksi": "-", "terpilih": "",
                     "jendela_mulai_unix": awal / 1e6, "jendela_akhir_unix": akhir / 1e6,
                     "p50_cp_ms": bulat(f.get("p50_cp_ms"), 3), "p90_cp_ms": bulat(f.get("p90_cp_ms"), 3),
                     "picu": "" if p99 is None else int(p99 > K["SLO_MS"]), "galat": f.get("galat", "")}
            # Pilihan kontrafaktual: fungsi pilih() Tugas 1 apa adanya, tanpa syarat pemicu dan tanpa aksi.
            for m in KEBIJAKAN_KF:
                baris[f"kf_{m}"] = a1.pilih(m, f, thr) or ""
            kandidat = [s for s in S if s in f]
            baris["kf_ri_saja"] = max(kandidat, key=lambda s: f[s]["ri"]) if kandidat else ""
            baris["kf_ci_lolos"] = ";".join(s for s in kandidat if f[s]["ci"] >= K["CI_MIN"])
            pod = job_pod.result()
            for s in S:
                v = f.get(s)
                if v:
                    baris.update({f"{s}_ri": round(v["ri"], 3), f"{s}_ci": round(v["ci"], 2),
                                  f"{s}_p99_ms": round(v["p99_ms"], 3), f"{s}_p99_cp_ms": round(v["p99_cp_ms"], 3),
                                  f"{s}_porsi_cp": round(v["porsi_cp"], 3), f"{s}_n_dicp": v["n_dicp"],
                                  f"{s}_p50_dicp_ms": bulat(v["p50_dicp_ms"], 3),
                                  f"{s}_p99_dicp_ms": bulat(v["p99_dicp_ms"], 3), f"{s}_p50_ms": round(v["p50_ms"], 3),
                                  f"{s}_n": v["n"], f"{s}_ci_all": round(v["ci_all"], 2)})
                baris[f"limit_{s}_m"] = K["LIMIT_AWAL_M"]          # tidak pernah diubah pada mode pasif
                baris[f"{s}_thr"] = None if thr[s] is None else round(thr[s], 3)
                if s in pod:
                    baris[f"{s}_pod"], baris[f"{s}_limit_status_m"], baris[f"{s}_restart"] = pod[s]
            with open("/proc/loadavg") as la:
                baris["loadavg1"] = la.read().split()[0]
            # [v3] jam monoton; batas jendela Jaeger (Unix) dipetakan ke monoton dengan selisih saat bangun.
            selisih = bangun_unix - bangun_mono
            baris.update({"bangun_unix": round(bangun_unix, 6), "bangun_mono": round(bangun_mono, 6),
                          "selisih_unix_mono": round(selisih, 6),
                          "jendela_mulai_mono": round(awal / 1e6 - selisih, 6),
                          "jendela_akhir_mono": round(akhir / 1e6 - selisih, 6),
                          "t_mono": round(t_mono, 6)})
            w.writerow(baris)
            fh.flush()
            gz.flush()
    gz.close()


if __name__ == "__main__":
    main()
