"""Uji instrumen v3 (jam monoton). Dua mode:

1. Luring (bawaan, tanpa cluster):
   a. autoscaler_pasif.py v3 vs salinan v2 (uji/acuan-v2/) dijalankan pada masukan IDENTIK: trace Jaeger nyata
      (uji/fixture-trace-user-cpu-2.json.gz), jam palsu dengan lompatan jam dinding MUNDUR 0,17 s (seperti di
      PILOT.md §7 butir 3), cpu.stat/pod/loadavg tiruan. Syarat lulus: semua kolom lama identik (nilai dan urutan),
      berkas trace dan konfig lama identik, kolom monoton ada di akhir dan naik ketat meskipun jam dinding mundur.
   b. pantau_pod.py dan injeksi-t2.sh v3 vs v2 dengan `kubectl` tiruan di PATH: kolom lama sama bentuknya,
      kolom monoton ada dan naik; intensitas 1@25 dan 2@70 diurai menjadi --cpu N --cpu-load L; intensitas tak sah
      ditolak.
2. Data nyata:  python3 -I uji_monoton.py --folder <folder_hasil>
   Memeriksa setiap run yang punya kolom monoton: monoton naik di autoscaler/pod/injeksi, urutan fase di meta,
   dan selisih (Δunix − Δmono) sebagai deteksi lompatan jam dinding.

Pemakaian: python3 -I uji_monoton.py            (luring)
           python3 -I uji_monoton.py --folder results/uji-t2-<UTC>
"""
import csv
import gzip
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

os.environ.setdefault("SLO_MS", "12.35")
os.environ.setdefault("CI_MIN", "4.0")
os.environ.setdefault("THR_MIN", "0.5")
os.environ.setdefault("URL_JAEGER", "http://tiruan")
EKS = pathlib.Path(__file__).resolve().parent
# Salinan v2 di uji/acuan-v2/ satu tingkat lebih dalam: lokasi kode Tugas 1 diberikan lewat SOCIAL_T1.
os.environ.setdefault("SOCIAL_T1", str(EKS.parents[2] / "cloud-tugas-1/my-experiment/social"))
ACUAN = EKS / "uji" / "acuan-v2"
FIXTURE = EKS / "uji" / "fixture-trace-user-cpu-2.json.gz"
KOLOM_MONO_AS = ["bangun_unix", "bangun_mono", "selisih_unix_mono", "jendela_mulai_mono", "jendela_akhir_mono",
                 "t_mono"]
gagal = []


def cek(syarat, pesan):
    print(("  ok   " if syarat else "  GAGAL ") + pesan)
    if not syarat:
        gagal.append(pesan)


def muat(nama, path):
    spec = importlib.util.spec_from_file_location(nama, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- 1a. autoscaler_pasif v2 vs v3
class JamPalsu:
    """Jam deterministik: waktu hanya maju lewat sleep() dan pemrosesan tiruan; jam dinding bisa dilompatkan."""
    CLOCK_BOOTTIME = 7

    def __init__(self):
        self.mono = 9000.0                   # detik sejak boot
        self.geser = 1797300000.0 - 9000.0   # unix = mono + geser
        self.n_tidur = 0

    def time(self):
        return self.mono + self.geser

    def clock_gettime(self, jam):
        assert jam == self.CLOCK_BOOTTIME
        return self.mono

    def sleep(self, dt):
        self.mono += dt
        self.n_tidur += 1
        if self.n_tidur == 4:                # lompatan jam dinding mundur 0,17 s (jam monoton tidak)
            self.geser -= 0.17


def jalankan_autoscaler(mod, folder, fixture):
    jam = JamPalsu()
    jendela = iter(fixture[k] for k in sorted(fixture))
    a1, jejak = mod.a1, mod.jejak
    hitung = {"n": 0}

    def baca_semua(pool):           # cpu.stat tiruan: tiap service throttled 30 % periode, media 90 %
        hitung["n"] += 1
        n = hitung["n"]
        return {s: (100 * n, (90 if s == "media-service" else 30) * n) for s in jejak.SASARAN}

    def ambil_trace(url, awal, akhir):
        jam.mono += 0.8              # waktu proses Jaeger tiruan (sama untuk v2 dan v3)
        return next(jendela)

    buka_asli = open

    def buka(path, *arg, **kw):
        if str(path) == "/proc/loadavg":
            import io
            return io.StringIO("1.23 1.00 0.90 2/345 6789\n")
        return buka_asli(path, *arg, **kw)

    asli = (a1.baca_semua, jejak.ambil_trace)
    a1.baca_semua, jejak.ambil_trace = baca_semua, ambil_trace
    mod.time, mod.open = jam, buka
    mod.baca_pod = lambda: {s: (1, 1000, 0) for s in jejak.SASARAN}
    keluaran = folder / "x.autoscaler.csv"
    sys.argv = ["autoscaler_pasif.py", str(keluaran), "90"]
    try:
        mod.main()
    finally:
        a1.baca_semua, jejak.ambil_trace = asli
    with open(keluaran) as fh:
        baris = list(csv.reader(fh))
    with gzip.open(folder / "x.autoscaler.trace.csv.gz", "rt") as fh:
        trace = fh.read()
    konfig = json.load(open(str(keluaran) + ".konfig.json"))
    return baris, trace, konfig


def uji_autoscaler():
    print("1a. autoscaler_pasif.py v3 vs v2 (masukan identik, jam dinding mundur 0,17 s pada jendela ke-4)")
    with gzip.open(FIXTURE, "rt") as fh:
        fixture = json.load(fh)
    v2 = muat("autoscaler_pasif_v2", ACUAN / "autoscaler_pasif.py")
    v3 = muat("autoscaler_pasif_v3", EKS / "autoscaler_pasif.py")
    with tempfile.TemporaryDirectory() as d2, tempfile.TemporaryDirectory() as d3:
        b2, tr2, k2 = jalankan_autoscaler(v2, pathlib.Path(d2), fixture)
        b3, tr3, k3 = jalankan_autoscaler(v3, pathlib.Path(d3), fixture)
    h2, h3 = b2[0], b3[0]
    cek(h3[:len(h2)] == h2, f"header lama ({len(h2)} kolom) identik dan di posisi yang sama")
    cek(h3[len(h2):] == KOLOM_MONO_AS, f"kolom baru di akhir = {h3[len(h2):]}")
    cek(len(b2) == len(b3) == 7, f"jumlah jendela sama ({len(b2) - 1} vs {len(b3) - 1})")
    beda = [(i, h2[j], r2[j], r3[j]) for i, (r2, r3) in enumerate(zip(b2[1:], b3[1:]))
            for j in range(len(h2)) if r2[j] != r3[j]]
    cek(not beda, f"semua nilai kolom lama identik ({(len(b2) - 1) * len(h2)} sel){'' if not beda else beda[:3]}")
    cek(tr2 == tr3, f"trace.csv.gz identik ({tr3.count(chr(10)) - 1} trace)")
    cek(all(k3.get(k) == v for k, v in k2.items()) and set(k3) - set(k2) == {"mulai_unix", "mulai_mono"},
        "konfig.json: kunci lama identik, tambahan hanya mulai_unix/mulai_mono")
    ada_isi = sum(1 for r in b3[1:] for j in range(1, len(h2)) if r[j] not in ("", "-", "pasif"))
    cek(ada_isi > 500, f"keluaran tidak kosong ({ada_isi} sel lama berisi; CI/RI/kf dari trace nyata)")
    idx = {k: h3.index(k) for k in KOLOM_MONO_AS + ["t_unix", "jendela_akhir_unix"]}
    kol = {k: [float(r[i]) for r in b3[1:]] for k, i in idx.items()}
    for k in ("bangun_mono", "jendela_akhir_mono", "jendela_mulai_mono", "t_mono"):
        cek(all(b > a for a, b in zip(kol[k], kol[k][1:])), f"{k} naik ketat: {[round(x, 2) for x in kol[k]]}")
    lompat = [round(b - a, 3) for a, b in zip(kol["selisih_unix_mono"], kol["selisih_unix_mono"][1:])]
    cek(min(lompat) < -0.16 and sum(abs(x) > 1e-6 for x in lompat) == 1,
        f"selisih_unix_mono mendeteksi tepat satu lompatan mundur: Δ = {lompat}")
    lebar = {round(b - a, 6) for a, b in zip(kol["jendela_mulai_mono"], kol["jendela_akhir_mono"])}
    cek(lebar == {15.0}, f"lebar jendela pada jam monoton = {lebar} s")
    # Bukti mengapa jam monoton perlu: selang Unix antar-baris ikut terpengaruh lompatan, selang monoton tidak.
    du = [round(b - a, 2) for a, b in zip(kol["t_unix"], kol["t_unix"][1:])]
    dm = [round(b - a, 2) for a, b in zip(kol["t_mono"], kol["t_mono"][1:])]
    print(f"       selang t_unix antar-baris: {du}\n       selang t_mono antar-baris: {dm}")


# ---------------------------------------------------------------- 1b. pantau_pod.py dan injeksi-t2.sh
KUBECTL_TIRUAN = r"""#!/bin/sh
# kubectl tiruan untuk uji: mencatat argumen, memberi nama pod, dan baris watch pod.
echo "$*" >> "$UJI_LOG"
case "$*" in
  *--watch*) printf 'media-service-abc,Running,1,1,0,\n'; sleep 0.3
             printf 'media-service-abc,Running,1,1500m,0,\n'; sleep 0.3
             printf 'media-service-abc,Running,1,1,1,2026-12-15T00:00:00Z\n'; exec sleep 30 ;;
  *"get pods"*) printf 'media-service-abc' ;;
  *stress-ng*) sleep 1 ;;
esac
exit 0
"""


def uji_skrip():
    print("1b. pantau_pod.py dan injeksi-t2.sh v3 vs v2 (kubectl tiruan)")
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        (d / "bin").mkdir()
        (d / "bin" / "kubectl").write_text(KUBECTL_TIRUAN)
        (d / "bin" / "kubectl").chmod(0o755)
        env = dict(os.environ, PATH=f"{d / 'bin'}:{os.environ['PATH']}", UJI_LOG=str(d / "kubectl.log"))
        # pantau_pod
        hasil = {}
        for versi, src in (("v2", ACUAN / "pantau_pod.py"), ("v3", EKS / "pantau_pod.py")):
            subprocess.run([sys.executable, "-I", str(src), str(d / f"pod-{versi}.csv"), "1.5"], env=env, check=True)
            hasil[versi] = list(csv.reader(open(d / f"pod-{versi}.csv")))
        h2, h3 = hasil["v2"][0], hasil["v3"][0]
        cek(h3[:len(h2)] == h2 and h3[len(h2):] == ["t_mono"], f"pantau_pod header: {h3}")
        cek([r[1:] for r in hasil["v2"][1:]] == [r[1:len(h2)] for r in hasil["v3"][1:]],
            "pantau_pod: kolom lama (selain waktu terima) identik")
        m = [float(r[-1]) for r in hasil["v3"][1:]]
        u = [float(r[0]) for r in hasil["v3"][1:]]
        cek(len(m) == 3 and all(b > a for a, b in zip(m, m[1:])), f"pantau_pod t_mono naik: {m}")
        cek(max(abs((u[i] - u[0]) - (m[i] - m[0])) for i in range(len(m))) < 0.05,
            "pantau_pod: Δt_unix ≈ Δt_mono (tanpa lompatan)")
        # injeksi-t2: cpu 1@25 dan 2@70 (v2 vs v3), nol (v3), dan intensitas tak sah (v3)
        for inten in ("1@25", "2@70"):
            for versi, src in (("v2", ACUAN / "injeksi-t2.sh"), ("v3", EKS / "injeksi-t2.sh")):
                log = d / f"inj-{versi}-{inten.replace('@', 'at')}.csv"
                (d / "kubectl.log").write_text("")
                subprocess.run(["sh", str(src), "media", "cpu", inten, "3", str(log)], env=env, check=True)
                perintah = [x for x in (d / "kubectl.log").read_text().splitlines() if "stress-ng" in x]
                n, beban = inten.split("@")
                cek(len(perintah) == 1 and f"stress-ng --cpu {n} --cpu-load {beban} --timeout" in perintah[0],
                    f"injeksi {versi} {inten} -> {perintah}")
                hasil[versi] = (list(csv.reader(open(log))), list(csv.reader(open(str(log)[:-4] + "_pod.csv"))))
            (l2, p2), (l3, p3) = hasil["v2"], hasil["v3"]
            cek(l3[0][:len(l2[0])] == l2[0] and l3[0][len(l2[0]):] == ["mulai_mono", "selesai_mono"],
                f"injeksi.csv header {inten}: {l3[0]}")
            cek(p3[0][:len(p2[0])] == p2[0] and p3[0][len(p2[0]):] == ["t_kirim_mono"],
                f"injeksi_pod.csv header {inten}: {p3[0]}")
            cek(l2[1][:3] + l2[1][5:6] == l3[1][:3] + l3[1][5:6] and p2[1][:4] == p3[1][:4],
                f"injeksi {inten}: kolom lama non-waktu identik ({l3[1][:3]}, pod={p3[1][3]})")
            m0, m1 = float(l3[1][6]), float(l3[1][7])
            dur_u = int(l3[1][4]) - int(l3[1][3])
            cek(m1 > float(p3[1][5]) > m0 - 1e-3 and abs((m1 - m0) - dur_u) < 1.5,
                f"injeksi {inten}: mulai_mono {m0} ≤ t_kirim_mono {p3[1][5]} < selesai_mono {m1}; Δunix={dur_u} s")
        log = d / "inj-nol.csv"
        subprocess.run(["sh", str(EKS / "injeksi-t2.sh"), "nol", "nol", "0", "1", str(log)], env=env, check=True)
        r = list(csv.reader(open(log)))[1]
        cek(len(r) == 8 and float(r[7]) > float(r[6]), f"injeksi nol: {r}")
        for salah in ("2@", "@60", "x", "2@60@1", ""):
            k = subprocess.run(["sh", str(EKS / "injeksi-t2.sh"), "media", "cpu", salah, "1", str(d / "salah.csv")],
                               env=env, capture_output=True).returncode
            cek(k == 2, f"intensitas tak sah '{salah}' ditolak (kode {k})")


# ---------------------------------------------------------------- 2. data nyata
def uji_folder(folder):
    folder = pathlib.Path(folder)
    print(f"2. Data nyata: {folder}")
    runs = list(csv.DictReader(open(folder / "run.csv")))
    for run in runs:
        rid = run["id"]
        meta = json.load(open(folder / f"{rid}.meta.json"))
        if "mono" not in meta:
            print(f"  lewati {rid} (versi instrumen tanpa jam monoton)")
            continue
        mo = meta["mono"]
        fase = ["t_reset", "t_warm", "t0", "t_wrk_mulai", "t_inj", "t_inj_selesai", "t_wrk_selesai", "t1"]
        cek(all(mo[b] > mo[a] for a, b in zip(fase, fase[1:])), f"{rid}: urutan fase monoton naik")
        dev = max(abs((meta[f] - meta["t_reset"]) - (mo[f] - mo["t_reset"])) for f in fase)
        cek(dev < 1.0, f"{rid}: maks |Δunix − Δmono| antar-fase = {dev:.3f} s (lompatan jam dinding bila besar)")
        b = list(csv.DictReader(open(folder / f"{rid}.autoscaler.csv")))
        for k in ("bangun_mono", "jendela_akhir_mono", "t_mono"):
            x = [float(r[k]) for r in b]
            cek(all(q > p for p, q in zip(x, x[1:])), f"{rid}: autoscaler {k} naik ketat ({len(x)} jendela)")
        s = [float(r["selisih_unix_mono"]) for r in b]
        print(f"       {rid}: rentang selisih_unix_mono = {max(s) - min(s):.4f} s")
        p = [float(r["t_mono"]) for r in csv.DictReader(open(folder / f"{rid}.pod.csv"))]
        cek(all(q >= a for a, q in zip(p, p[1:])) and len(p) > 0, f"{rid}: pod.csv t_mono tidak turun ({len(p)} baris)")
        kirim = [float(r["t_kirim_mono"]) for r in csv.DictReader(open(folder / "injeksi_pod.csv"))
                 if r.get("t_kirim_mono") and meta["t0"] <= float(r["t_kirim_unix"]) <= meta["t1"]]
        cek(bool(kirim) and all(mo["t_inj"] <= k <= mo["t_inj_selesai"] for k in kirim),
            f"{rid}: t_kirim_mono di dalam [t_inj, t_inj_selesai] monoton: {kirim}")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--folder":
        uji_folder(sys.argv[2])
    else:
        if not shutil.which("sh"):
            sys.exit("butuh sh")
        uji_autoscaler()
        uji_skrip()
    print("LULUS" if not gagal else f"GAGAL ({len(gagal)}): {gagal}")
    sys.exit(1 if gagal else 0)
