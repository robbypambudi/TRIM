"""Rancangan run eksperimen utama Tugas 2 (konfirmatori): blok replikasi teracak dengan seed tetap.

Sel (PILOT.md §8, disepakati koordinator 15 Des 2026):
  E-U  karakterisasi utama, n = 20, sampling 0,1 : nol, text:cpu:2, media:cpu:2, user:cpu:2, user-mention:cpu:2,
                                                    text:net:5
  E-B1 boundary media,      n = 10, sampling 0,1 : media:cpu:1@50, media:cpu:1, media:cpu:2@60, media:cpu:2@70,
                                                    media:cpu:2@80, media:cpu:4  (+ level 2,0 core = sel E-U
                                                    media:cpu:2, dipakai bersama, tidak dijalankan dua kali)
  E-B2 boundary text,       n = 10, sampling 0,1 : text:cpu:1@25, text:cpu:1@50, text:cpu:1, text:cpu:2@60
  E-S  faktor sampling,     n = 10, sampling 1,0 : nol, media:cpu:2, user:cpu:2  (lengan 0,1 = sel E-U yang sama)

Blok replikasi:
  blok 1-10  : SEMUA sel (6 + 6 + 4 + 3 = 19 run), satu run per sel, urutan acak di dalam blok;
  blok 11-20 : hanya sel E-U (6 run), urutan acak di dalam blok.
Pengacakan (PRAREGISTRASI-T2.md §5.3): urutan dalam blok r = random.Random(f"{seed}:{r}").shuffle(...) atas
daftar sel dalam urutan tetap SEL. Seed string di-hash SHA-512 oleh Python (stabil antar-versi), sehingga urutan
satu blok hanya bergantung pada seed dan nomor blok.
Penggantian (§5.4): --pengganti <folder_hasil> <pengecualian.csv> membuat <folder>/pengganti.csv berisi satu run
pengganti (id_run + "-g1", sel dan blok sama) untuk setiap run yang dikecualikan pada blok replikasi LENGKAP,
dalam urutan acak random.Random(f"{seed}:pengganti"). Jalankan dengan run-utama.sh ke folder yang sama.
Urutan penuh teracak di dalam blok (TIDAK dikelompokkan per sampling): ganti sampling hanya menulis ulang 12
ConfigMap dan berlaku pada reset berikutnya, yang memang dilakukan setiap run, jadi biayanya hanya beberapa detik.
run-utama.sh mengganti sampling hanya bila run berikutnya butuh nilai lain dan selalu memulihkan 0,1 di akhir.

Keluaran: <keluaran>.csv (satu baris per run) dan <keluaran>.txt (ringkasan + sha256 CSV).
Pemakaian: python3 -I rancangan_utama.py [--seed 20261216] [--keluaran rancangan-utama]
"""
import argparse
import csv
import hashlib
import io
import platform
import random
import re

DETIK_PER_RUN = 421          # start-to-start terukur di pilot dengan SESUDAH = 120 s (PILOT.md §8)
SEED_BAWAAN = 20261216

# (eksperimen, n, sampling, daftar skenario)
SEL = [
    ("E-U", 20, "0.1", ["nol", "text:cpu:2", "media:cpu:2", "user:cpu:2", "user-mention:cpu:2", "text:net:5"]),
    ("E-B1", 10, "0.1", ["media:cpu:1@50", "media:cpu:1", "media:cpu:2@60", "media:cpu:2@70", "media:cpu:2@80",
                         "media:cpu:4"]),
    ("E-B2", 10, "0.1", ["text:cpu:1@25", "text:cpu:1@50", "text:cpu:1", "text:cpu:2@60"]),
    ("E-S", 10, "1.0", ["nol", "media:cpu:2", "user:cpu:2"]),
]
# Sel E-U yang juga dipakai sebagai level/lengan eksperimen lain (hanya blok 1-10 yang seimbang dengannya).
DIPAKAI_JUGA = {
    "media:cpu:2": "E-B1 (level 2,0 core); E-S (lengan sampling 0,1)",
    "user:cpu:2": "E-S (lengan sampling 0,1)",
    "nol": "E-S (lengan sampling 0,1)",
    "text:cpu:2": "E-B2 (level 2,0 core, analisis sensitivitas)",
}
N_BLOK = 20


def core(skenario):
    """Permintaan CPU stress-ng (core) = N x L/100; None untuk nol/net."""
    m = re.fullmatch(r"[\w-]+:cpu:(\d+)(?:@(\d+))?", skenario)
    return int(m.group(1)) * int(m.group(2) or 100) / 100 if m else None


def slug(skenario, sampling):
    """media:cpu:2@60, 0.1 -> media-cpu-2at60-s010 (konvensi nama pilot: s010 = 0,1; s100 = 1,0)."""
    return f"{skenario.replace(':', '-').replace('@', 'at')}-s{sampling.replace('.', '')}0"


def susun(seed):
    baris, urutan = [], 0
    for blok in range(1, N_BLOK + 1):
        isi = [(eks, sk, smp) for eks, n, smp, daftar in SEL for sk in daftar if blok <= n]
        random.Random(f"{seed}:{blok}").shuffle(isi)
        for k, (eks, sk, smp) in enumerate(isi, 1):
            urutan += 1
            baris.append({
                "id_run": f"b{blok:02d}-{slug(sk, smp)}", "urutan": urutan, "blok": blok, "urutan_blok": k,
                "eksperimen": eks, "sel": f"{eks}|{sk}|s{smp}", "skenario": sk, "sampling": smp,
                "core_stress": "" if core(sk) is None else f"{core(sk):g}",
                "dipakai_juga": DIPAKAI_JUGA.get(sk, "") if eks == "E-U" else ""})
    return baris


def tulis_csv(path, baris):
    buf = io.StringIO()
    w = csv.DictWriter(buf, list(baris[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(baris)
    with open(path, "w", newline="") as fh:
        fh.write(buf.getvalue())
    return hashlib.sha256(buf.getvalue().encode()).hexdigest()


def pengganti(seed, folder, path_kecuali):
    """Daftar run pengganti (§5.4): run dikecualikan pada blok lengkap, satu kali, urutan acak ber-seed."""
    rancangan = list(csv.DictReader(open(f"{folder}/rancangan.csv")))
    sudah = {r["id"] for r in csv.DictReader(open(f"{folder}/run.csv"))}
    kecuali = {r["id"] for r in csv.DictReader(open(path_kecuali)) if r["dikecualikan"] == "1"}
    lengkap = {b for b in {r["blok"] for r in rancangan}
               if all(r["id_run"] in sudah for r in rancangan if r["blok"] == b)}
    daftar = [dict(r, id_run=r["id_run"] + "-g1", dipakai_juga=f"pengganti {r['id_run']}")
              for r in rancangan if r["id_run"] in kecuali and r["blok"] in lengkap
              and not r["id_run"].endswith("-g1")]
    random.Random(f"{seed}:pengganti").shuffle(daftar)
    for k, r in enumerate(daftar, 1):
        r["urutan"], r["urutan_blok"] = 10000 + k, k
    if not daftar:
        print("tidak ada run yang perlu diganti")
        return
    sha = tulis_csv(f"{folder}/pengganti.csv", daftar)
    print(f"{len(daftar)} run pengganti -> {folder}/pengganti.csv (sha256 {sha}); blok lengkap: {sorted(lengkap, key=int)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=SEED_BAWAAN)
    ap.add_argument("--keluaran", default="rancangan-utama")
    ap.add_argument("--pengganti", nargs=2, metavar=("FOLDER_HASIL", "PENGECUALIAN_CSV"))
    arg = ap.parse_args()
    if arg.pengganti:
        pengganti(arg.seed, *arg.pengganti)
        return
    baris = susun(arg.seed)
    sha = tulis_csv(arg.keluaran + ".csv", baris)

    # Ringkasan: jumlah run per eksperimen/sel/blok, pergantian sampling, perkiraan jam.
    assert len({r["id_run"] for r in baris}) == len(baris), "id_run harus unik"
    ganti, kini = 0, "0.1"
    for r in baris:
        if r["sampling"] != kini:
            ganti, kini = ganti + 1, r["sampling"]
    ganti += kini != "0.1"                   # pemulihan ke 0,1 di akhir
    per_eks = {eks: sum(r["eksperimen"] == eks for r in baris) for eks, _, _, _ in SEL}
    per_sel = {f"{eks}|{sk}|s{smp}": 0 for eks, _, smp, daftar in SEL for sk in daftar}   # urutan = urutan SEL
    for r in baris:
        per_sel[r["sel"]] += 1
    jam = len(baris) * DETIK_PER_RUN / 3600
    jam_b1 = sum(r["blok"] <= 10 for r in baris) * DETIK_PER_RUN / 3600
    teks = [
        f"Rancangan eksperimen utama Tugas 2 — seed {arg.seed}, Python {platform.python_version()}",
        f"Berkas: {arg.keluaran}.csv  sha256 {sha}",
        f"Total run: {len(baris)}  (blok 1-10: {sum(r['blok'] <= 10 for r in baris)}, "
        f"blok 11-20: {sum(r['blok'] > 10 for r in baris)})",
        f"Perkiraan waktu: {len(baris)} x {DETIK_PER_RUN} s = {jam:.1f} jam "
        f"(blok 1-10 saja: {jam_b1:.1f} jam; sisanya {jam - jam_b1:.1f} jam)",
        f"Pergantian sampling (termasuk pemulihan ke 0,1 di akhir): {ganti}",
        "Run per eksperimen: " + ", ".join(f"{k} = {v}" for k, v in per_eks.items()),
        "Run per sel:",
        *[f"  {k}: {v}" for k, v in per_sel.items()],
        "Sel bersama (dipakai juga oleh eksperimen lain, analisis memakai blok 1-10 agar seimbang):",
        *[f"  E-U|{k}: {v}" for k, v in DIPAKAI_JUGA.items()],
        "Urutan blok 1 (contoh): " + " ".join(r["id_run"] for r in baris if r["blok"] == 1),
    ]
    open(arg.keluaran + ".txt", "w").write("\n".join(teks) + "\n")
    print("\n".join(teks))


if __name__ == "__main__":
    main()
