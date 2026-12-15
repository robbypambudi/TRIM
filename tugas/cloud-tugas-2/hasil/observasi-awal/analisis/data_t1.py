"""Pemuat data Tugas 1 untuk observasi awal Tugas 2 (eksploratif). HANYA MEMBACA folder Tugas 1.

Sumber: tugas/cloud-tugas-1/my-experiment/social/results/<eksperimen>/
  run.csv                 : satu baris per run (id, kebijakan, skenario, waktu mulai/selesai, kode wrk2, restart)
  injeksi.csv             : satu baris per gangguan (service, jenis, intensitas, mulai/selesai unix)
  metrik-run.csv          : M1-M7 yang sudah dihitung analisis Tugas 1 (utama.py / eksp3.py; M3 dan M7 butuh
                            Prometheus, jadi TIDAK dihitung ulang di sini, cukup dibaca)
  <id>.autoscaler.csv     : log per jendela 15 s (p99 critical path, aksi, dan RI/CI/p99/porsi_cp/thr per service)

Yang dipakai ulang dari Tugas 1 (bukan ditulis ulang):
  - jejak_sn.SASARAN          : daftar 11 service (urutan kolom log)
  - autoscaler.pilih()        : aturan pemilihan service naif / lokalisasi (FIRM) / throttle / trim, persis seperti
                                saat eksperimen (lihat fungsi pilih_asli di bawah)
  - aturan O6 (utama.py) dan O6b (o6b.py) disalin apa adanya (keduanya skrip, tidak bisa diimpor)

Konvensi waktu (sama dengan utama.py / eksp3.py di Tugas 1):
  t_unix = saat baris log ditulis (= saat autoscaler memutuskan). Jendela trace yang dinilai kira-kira
  [t_unix - 18 s, t_unix - 3 s] (JENDELA 15 s, TUNDA_JAEGER 3 s). t0 = mulai injeksi (injeksi.csv, resolusi 1 s).
  t_rel = t_unix - t0 dipakai untuk semua jeda (M2 dan M6 Tugas 1 memakai konvensi yang sama).
"""
import csv
import json
import os
import pathlib
import statistics
import sys

import numpy as np
import pandas as pd

# Jangan menulis __pycache__ ke folder Tugas 1 saat mengimpor modulnya (folder Tugas 1 hanya dibaca)
sys.dont_write_bytecode = True

# Lokasi data Tugas 1 (bisa diganti lewat variabel lingkungan T1_SOCIAL)
AKAR_T1 = pathlib.Path(os.environ.get(
    "T1_SOCIAL", "/home/ds/cloud-experimental-environment/tugas/cloud-tugas-1/my-experiment/social"))
sys.path.insert(0, str(AKAR_T1 / "analisis"))
from jejak_sn import SASARAN  # noqa: E402  (11 service sasaran autoscaler)

AKAR_HASIL = pathlib.Path(__file__).resolve().parent.parent      # .../hasil/observasi-awal
KELUARAN = AKAR_HASIL / "keluaran"
GAMBAR = AKAR_HASIL / "gambar"

EKSPERIMEN = {   # nama -> folder hasil
    "utama": "results/utama-20261111T014430Z",
    "eksp3": "results/eksp3-20261111T140130Z",
    "eksp4": "results/eksp4-20261112T063517Z",
    "eksp4b": "results/eksp4b-20261115T095450Z",   # TERKONTAMINASI (host dipakai kegiatan lain), hanya inventaris
    "eksp4c": "results/eksp4c-20261115T135250Z",
}
# Eksperimen yang dipakai untuk analisis (4b dikeluarkan: p99 pra-gangguan > SLO di 26/30 run)
EKSP_ANALISIS = ("utama", "eksp3", "eksp4", "eksp4c")
JENDELA, TUNDA_JAEGER = 15, 3
SINYAL = ("ri", "ci", "p99_ms", "p99_cp_ms", "porsi_cp", "thr")
KEBIJAKAN_AKTIF = ("naif", "naif2", "lokalisasi", "throttle", "throttle2", "trim", "trim2")  # pengubah limit CPU
SEED = 20261215


def folder(eks):
    return AKAR_T1 / EKSPERIMEN[eks]


def konfig(eks):
    """Konfigurasi autoscaler (SLO_MS, CI_MIN, ...) dari berkas .konfig.json pertama di folder eksperimen."""
    return json.load(open(next(folder(eks).glob("*.autoscaler.csv.konfig.json"))))


# THR_MIN tidak tersimpan di konfig.json eksperimen utama; nilainya dari PRAREGISTRASI-EKSP3.md (0,5)
THR_MIN = 0.5


def _angka(x):
    return None if x in ("", "None", None) else float(x)


def jenis_gangguan(inj):
    j = {x["jenis"] for x in inj}
    if j == {"cpu"}:
        return "cpu"
    if j == {"net"}:
        return "net"
    if j == {"beban"}:
        return "beban"
    return "campuran"


def baca_log(eks, run_id):
    return list(csv.DictReader(open(folder(eks) / f"{run_id}.autoscaler.csv")))


def muat_run(eks):
    """DataFrame satu baris per run, lengkap dengan t0/t1 injeksi, sasaran, O6, O6b, dan M1-M7 Tugas 1."""
    d = folder(eks)
    slo = konfig(eks)["SLO_MS"]
    injeksi = list(csv.DictReader(open(d / "injeksi.csv")))
    metrik = {r["id"]: r for r in csv.DictReader(open(d / "metrik-run.csv"))}
    baris = []
    for r in csv.DictReader(open(d / "run.csv")):
        a, b = int(r["mulai_unix"]), int(r["selesai_unix"])
        # injeksi dicocokkan menurut waktu (cara utama.py/eksp3.py), bukan urutan baris
        inj = [x for x in injeksi if a <= int(x["mulai_unix"]) <= b]
        jenis = jenis_gangguan(inj)
        cpu = sorted(x["service"] + "-service" for x in inj if x["jenis"] == "cpu")
        net = sorted(x["service"] + "-service" for x in inj if x["jenis"] == "net")
        # sasaran lokalisasi = service PENYEBAB kenaikan latency: gangguan tunggal -> service itu;
        # campuran (S4) -> service yang diberi delay jaringan (pra-registrasi Eksp. 3: "text = penyebab")
        if jenis == "cpu":
            sasaran = cpu[0]
        elif jenis in ("net", "campuran"):
            sasaran = net[0]
        else:
            sasaran = ""      # lonjakan beban: tidak ada service yang diinjeksi
        log = baca_log(eks, r["id"])
        pra = [float(x["p99_cp_ms"]) for x in log[:3] if x["p99_cp_ms"]]
        pra_p99 = statistics.median(pra) if pra else None
        restart = int(r["restart_sesudah"]) - int(r["restart_sebelum"])
        o6 = r["kode_wrk"] == "0" and restart == 0                       # utama.py: aturan O6
        o6b = pra_p99 is not None and pra_p99 <= slo                     # o6b.py: aturan O6b
        m = metrik.get(r["id"], {})
        keb = r["kebijakan"]
        baris.append({
            "eksperimen": eks, "id": r["id"], "kebijakan": keb, "skenario": r["skenario"],
            "ulangan": int(r["id"].split("--")[-1]) if r["id"].split("--")[-1].isdigit() else None,
            "kebijakan_dasar": keb[:-1] if keb.endswith("2") else keb,
            "langkah": "x2" if keb.endswith("2") else ("+500m" if keb in KEBIJAKAN_AKTIF else "-"),
            "jenis": jenis, "sasaran": sasaran, "sasaran_cpu": "+".join(cpu),
            "intensitas": "+".join(x["intensitas"] for x in inj),
            "mulai_unix": a, "selesai_unix": b,
            "t0": min(int(x["mulai_unix"]) for x in inj), "t1": max(int(x["selesai_unix"]) for x in inj),
            "n_jendela_log": len(log), "restart": restart, "kode_wrk": int(r["kode_wrk"]),
            "pra_p99_ms": pra_p99, "o6": o6, "o6b": o6b, "sah": o6 and o6b,
            "punya_thr": bool(log) and f"{SASARAN[0]}_thr" in log[0],
            # M1-M7 dari Tugas 1 (dibaca, tidak dihitung ulang)
            "M1_pelanggaran": _angka(m.get("pelanggaran_slo")), "M2_pulih_s": _angka(m.get("waktu_pulih_s")),
            "M2_tersensor": m.get("pulih_tersensor") == "1", "M3_biaya_core_s": _angka(m.get("biaya_core_s")),
            "M4_p99_wrk_ms": _angka(m.get("p99_wrk_ms")), "M5_akurasi": _angka(m.get("akurasi")),
            "n_aksi": _angka(m.get("n_aksi")), "M6_deteksi_s": _angka(m.get("waktu_deteksi_s")),
            "M7_menganggur_core_s": _angka(m.get("alokasi_menganggur_core_s")),
        })
    df = pd.DataFrame(baris)
    for c in ("M1_pelanggaran", "M2_pulih_s", "M3_biaya_core_s", "M4_p99_wrk_ms", "M5_akurasi", "n_aksi",
              "M6_deteksi_s", "M7_menganggur_core_s", "pra_p99_ms"):
        df[c] = pd.to_numeric(df[c]).astype(float)       # None -> NaN
    return df


def muat_semua_run(eksperimen=EKSP_ANALISIS):
    return pd.concat([muat_run(e) for e in eksperimen], ignore_index=True)


def fase_jendela(t_unix, t0, t1):
    """Fase jendela trace [t_unix-18, t_unix-3] terhadap injeksi [t0, t1]."""
    akhir = t_unix - TUNDA_JAEGER
    awal = akhir - JENDELA
    if akhir <= t0:
        return "pra"
    if awal >= t0 and akhir <= t1:
        return "injeksi"
    if awal >= t1:
        return "pasca"
    return "transisi"


def muat_jendela(runs):
    """Dua DataFrame dari log autoscaler:
       jw : satu baris per (run, jendela)  -> p99 critical path, aksi, fase
       js : satu baris per (run, jendela, service) -> RI, CI, p99_ms, p99_cp_ms, porsi_cp, thr, limit, peran"""
    jw, js = [], []
    for r in runs.itertuples():
        slo = konfig(r.eksperimen)["SLO_MS"]
        sudah_aksi = False
        for k, w in enumerate(baca_log(r.eksperimen, r.id)):
            t = float(w["t_unix"])
            p99 = _angka(w["p99_cp_ms"])
            fase = fase_jendela(t, r.t0, r.t1)
            dalam = r.t0 < t <= r.t1                      # aturan "dalam injeksi" M5 / tambahan_ri.py
            jw.append({"eksperimen": r.eksperimen, "id": r.id, "k": k, "t_unix": t, "t_rel": t - r.t0,
                       "n_trace": int(w["n_trace"]), "p99_cp_ms": p99, "langgar": p99 is None or p99 > slo,
                       "fase": fase, "dalam_injeksi": dalam,
                       "pemicu": dalam and p99 is not None and p99 > slo,
                       "sebelum_aksi": not sudah_aksi,     # belum ada aksi apa pun di run ini sebelum jendela ini
                       "aksi": w["aksi"], "service_aksi": w["service"], "terpilih": w["terpilih"],
                       "limit_baru_m": _angka(w["limit_baru_m"])})
            if w["aksi"] in ("naik", "turun"):
                sudah_aksi = True
            for s in SASARAN:
                if s == r.sasaran:
                    peran = "sasaran"
                elif s in r.sasaran_cpu.split("+"):
                    peran = "sasaran_cpu_lain"            # S4: media (CPU parsial, bukan penentu latency)
                else:
                    peran = "non_sasaran"
                js.append({"eksperimen": r.eksperimen, "id": r.id, "k": k, "t_rel": t - r.t0, "fase": fase,
                           "service": s, "peran": peran,
                           **{x: _angka(w.get(f"{s}_{x}")) for x in SINYAL},
                           "limit_m": _angka(w.get(f"limit_{s}_m"))})
    return pd.DataFrame(jw), pd.DataFrame(js)


# ---------- pemilihan service (kontrafaktual) ----------

_AUTOSCALER = None


def _modul_autoscaler(slo, ci_min, thr_min):
    """Impor autoscaler.py Tugas 1 agar aturan pilih() persis sama. Modul membaca ambang dari lingkungan saat impor."""
    global _AUTOSCALER
    if _AUTOSCALER is None:
        os.environ.setdefault("SLO_MS", str(slo))
        os.environ.setdefault("CI_MIN", str(ci_min))
        os.environ.setdefault("THR_MIN", str(thr_min))
        sys.path.insert(0, str(AKAR_T1 / "autoscaler"))
        import autoscaler  # noqa: E402
        _AUTOSCALER = autoscaler
    return _AUTOSCALER


def fitur_jendela(baris_service):
    """Dari baris js satu jendela -> (f, thr) dengan format yang dipakai autoscaler.pilih().
    Service tanpa nilai RI (sampel trace < 20) tidak menjadi kandidat, sama seperti saat eksperimen."""
    f, thr = {}, {}
    for b in baris_service:
        if b["ri"] is not None and not (isinstance(b["ri"], float) and np.isnan(b["ri"])):
            f[b["service"]] = {"ri": b["ri"], "ci": b["ci"], "p99_ms": b["p99_ms"], "p99_cp_ms": b["p99_cp_ms"]}
        v = b["thr"]
        thr[b["service"]] = None if v is None or (isinstance(v, float) and np.isnan(v)) else v
    return f, thr


PEMILIH = ("naif", "p99_cp", "ri_saja", "lokalisasi", "throttle", "trim")
LABEL_PEMILIH = {"naif": "naif (p99 self-time semua panggilan)", "p99_cp": "p99 self-time critical path",
                 "ri_saja": "RI saja", "lokalisasi": "RI+CI (ala FIRM)", "throttle": "throttle ratio",
                 "trim": "TRIM (RI + gerbang throttle)"}


def pilih(aturan, f, thr, slo=12.35, ci_min=4.0, thr_min=THR_MIN):
    """Service yang akan dipilih sebuah aturan pada satu jendela (None = tidak beraksi / diam).
    naif, lokalisasi, throttle, trim -> autoscaler.pilih() Tugas 1 (identik).
    ri_saja, p99_cp -> aturan kontrafaktual tambahan (argmax tanpa filter)."""
    if aturan == "ri_saja":
        return max(f, key=lambda s: f[s]["ri"]) if f else None
    if aturan == "p99_cp":
        return max(f, key=lambda s: f[s]["p99_cp_ms"]) if f else None
    a = _modul_autoscaler(slo, ci_min, thr_min)
    if aturan in ("throttle", "trim") and not any(v is not None for v in thr.values()):
        return "TIDAK_ADA_DATA"          # eksperimen utama tidak mencatat throttle
    return a.pilih(aturan, f, thr)


# ---------- statistik tingkat run ----------

def bootstrap_klaster(nilai_per_run, statistik=np.mean, B=5000, seed=SEED):
    """IK 95% persentil dengan me-resample RUN (bukan jendela). nilai_per_run: array 1-D (satu nilai per run)
    atau daftar pasangan (pembilang, penyebut) per run untuk rasio gabungan."""
    rng = np.random.default_rng(seed)
    x = np.asarray(nilai_per_run, dtype=float)
    if len(x) == 0:
        return (np.nan, np.nan, np.nan)
    idx = rng.integers(0, len(x), size=(B, len(x)))
    if x.ndim == 2:                                  # rasio gabungan sum(pembilang)/sum(penyebut)
        est = x[:, 0].sum() / x[:, 1].sum()
        bs = x[idx, 0].sum(axis=1) / x[idx, 1].sum(axis=1)
    else:
        est = statistik(x)
        bs = np.apply_along_axis(statistik, 1, x[idx]) if statistik is not np.mean else x[idx].mean(axis=1)
    return (est, np.nanpercentile(bs, 2.5), np.nanpercentile(bs, 97.5))


def label_skenario(sk):
    """Label dua baris untuk sumbu grafik (service / jenis:intensitas)."""
    khusus = {"text:net:5+media:cpu:2@60": "S4: text net:5\n+media cpu@60", "semua:beban:600": "beban\n+600 RPS"}
    if sk in khusus:
        return khusus[sk]
    svc, sisa = sk.split(":", 1)
    return f"{svc}\n{sisa}"


URUTAN_SKENARIO = ["text:cpu:2", "user-mention:cpu:2", "media:cpu:2", "user:cpu:2", "url-shorten:cpu:2",
                   "post-storage:cpu:2", "text:net:5", "user:net:5", "text:net:5+media:cpu:2@60", "semua:beban:600"]
