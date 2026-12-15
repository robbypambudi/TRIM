"""Uji kewarasan pemuat data: hasil pemuat harus cocok dengan angka yang sudah dilaporkan Tugas 1.

U1 jumlah run sah O6 dan O6+O6b sama dengan ringkasan.txt / ringkasan-o6b.txt Tugas 1
U2 M1 yang dihitung ulang dari log (aturan utama.py) sama dengan metrik-run.csv
U3 akurasi kontrafaktual run statis eksperimen utama (tanpa O6) sama dengan tambahan-ri.txt Tugas 1
U4 memutar ulang pilih() pada jendela saat autoscaler beraksi menghasilkan service yang sama dengan kolom `terpilih`
Pemakaian: python -I analisis/uji_data.py   (keluar dengan kode 1 bila ada uji gagal)
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import data_t1 as dt  # noqa: E402

gagal = []


def cek(nama, kondisi, rinci=""):
    print(f"[{'LULUS' if kondisi else 'GAGAL'}] {nama} {rinci}")
    if not kondisi:
        gagal.append(nama)


# U1 -- angka dari ringkasan Tugas 1 (utama: ringkasan.txt; lainnya: ringkasan-o6b.txt)
harapan = {"utama": (100, 95, None), "eksp3": (120, 106, 79), "eksp4": (150, 120, 86),
           "eksp4b": (30, 30, 4), "eksp4c": (30, 30, 20)}
semua = {e: dt.muat_run(e) for e in dt.EKSPERIMEN}
for e, (tot, o6, o6b) in harapan.items():
    r = semua[e]
    cek(f"U1 {e} total/O6", (len(r), int(r.o6.sum())) == (tot, o6), f"({len(r)}, {int(r.o6.sum())})")
    if o6b is not None:
        cek(f"U1 {e} O6+O6b", int(r.sah.sum()) == o6b, f"({int(r.sah.sum())})")

# U2 -- M1 = porsi jendela t0 < t <= t1+60 yang melanggar (p99 kosong dihitung melanggar)
runs = dt.muat_semua_run()
jw, js = dt.muat_jendela(runs)
selisih = 0
for r in runs.itertuples():
    w = jw[(jw.id == r.id) & (jw.eksperimen == r.eksperimen)]
    dalam = w[(w.t_unix > r.t0) & (w.t_unix <= r.t1 + 60)]
    m1 = dalam.langgar.mean()
    if r.M1_pelanggaran is not None and abs(m1 - r.M1_pelanggaran) > 1e-9:
        selisih += 1
cek("U2 M1 dari log = metrik-run.csv", selisih == 0, f"(run berbeda: {selisih} dari {len(runs)})")

# U3 -- tambahan-ri.txt: media n=34 naif 1.00 lokal 0.18 RI 0.97 diam 19; text:cpu n=40 0.62 1.00 1.00 0;
#        text:net n=39 0.67 0.00 0.10 29; user-mention n=40 0.97 1.00 0.75 0
harapan_ri = {"media:cpu:2": (34, 1.00, 0.18, 0.97, 19), "text:cpu:2": (40, 0.62, 1.00, 1.00, 0),
              "text:net:5": (39, 0.67, 0.00, 0.10, 29), "user-mention:cpu:2": (40, 0.97, 1.00, 0.75, 0)}
u = runs[(runs.eksperimen == "utama") & (runs.kebijakan == "statis")]
for sk, (n, a_naif, a_lok, a_ri, diam) in harapan_ri.items():
    ids = set(u[u.skenario == sk].id)
    sas = u[u.skenario == sk].sasaran.iloc[0]
    pem = jw[(jw.eksperimen == "utama") & jw.id.isin(ids) & jw.pemicu]
    hit = {"naif": 0, "lokalisasi": 0, "ri_saja": 0, "diam": 0}
    for w in pem.itertuples():
        b = js[(js.eksperimen == "utama") & (js.id == w.id) & (js.k == w.k)].to_dict("records")
        f, thr = dt.fitur_jendela(b)
        for a in ("naif", "lokalisasi", "ri_saja"):
            hit[a] += dt.pilih(a, f, thr) == sas
        hit["diam"] += dt.pilih("lokalisasi", f, thr) is None
    m = len(pem)
    hasil = (m, round(hit["naif"] / m, 2), round(hit["lokalisasi"] / m, 2), round(hit["ri_saja"] / m, 2), hit["diam"])
    cek(f"U3 tambahan-ri {sk}", hasil == (n, a_naif, a_lok, a_ri, diam), f"{hasil}")

# U4 -- putar ulang pilih() pada jendela beraksi "naik"
cocok = total = 0
contoh = []
for w in jw[jw.aksi == "naik"].itertuples():
    r = runs[(runs.id == w.id) & (runs.eksperimen == w.eksperimen)].iloc[0]
    b = js[(js.eksperimen == w.eksperimen) & (js.id == w.id) & (js.k == w.k)].to_dict("records")
    f, thr = dt.fitur_jendela(b)
    p = dt.pilih(r.kebijakan_dasar, f, thr)
    total += 1
    cocok += p == w.terpilih
    if p != w.terpilih and len(contoh) < 5:
        contoh.append((w.id, w.k, p, w.terpilih))
cek("U4 replay pilih() = terpilih (toleransi pembulatan log, >= 98%)", cocok / total >= 0.98,
    f"({cocok}/{total} = {cocok / total:.3f}; contoh beda: {contoh})")

print("\nSEMUA UJI LULUS" if not gagal else f"\nUJI GAGAL: {gagal}")
sys.exit(1 if gagal else 0)
