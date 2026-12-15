# Observasi Awal Tugas 2 (RENCANA 1.1–1.2)

Folder ini berisi analisis **eksploratif** data Tugas 1 tentang rantai "injeksi gangguan → p99 *critical path* naik → sinyal per service (RI, CI, p99 *self-time*, *throttle ratio*) → pilihan service → aksi CPU → pemulihan SLO" pada DeathStarBench Social Network.
- Tidak ada eksperimen baru yang dijalankan.
- Folder Tugas 1 hanya **dibaca**.

## Isi

| Berkas | Isi |
|---|---|
| `inventaris.md` | Inventaris dataset: run total/sah (O6, O6+O6b), skenario, kebijakan, kolom log, resolusi waktu, celah data G1–G10 |
| `TEMUAN-AWAL.md` | Fenomena O1–O6 (fakta vs dugaan), anomali A1–A7, varians dan n per sel, usulan konfirmasi, keterbatasan |
| `observasi_awal.ipynb` | Notebook yang memanggil modul `analisis/`, sudah dieksekusi beserta keluarannya |
| `analisis/data_t1.py` | Pemuat data bersama: run, injeksi, O6/O6b, jendela, sinyal per service, pemilih kontrafaktual, bootstrap klaster |
| `analisis/uji_data.py` | Uji kewarasan (U1–U4): hasil pemuat harus sama dengan angka Tugas 1 |
| `analisis/inventaris_data.py` | (1.1) Inventaris → `keluaran/inventaris-*.csv` |
| `analisis/a_profil_temporal.py` | (a) Profil temporal run representatif → `gambar/gbr-a1-*`, `gbr-a2-*` |
| `analisis/b_distribusi_sinyal.py` | (b) Distribusi sinyal sasaran vs non-sasaran, normal vs injeksi → `gbr-b1/b2/b3-*` |
| `analisis/c_akurasi_kontrafaktual.py` | (c) Akurasi pemilihan per sinyal, IK bootstrap tingkat run → `gbr-c-*` |
| `analisis/d_jeda_temporal.py` | (d) Jeda t0 → p99 > SLO → aksi → pulih, run tersensor dipisah → `gbr-d1/d2-*` |
| `analisis/e_varians_repetisi.py` | (e) SD antar-run dan n per sel untuk lebar IK target → `gbr-e-*` |
| `analisis/jalankan_semua.py` | Menjalankan uji dan semua bagian secara berurutan |
| `analisis/buat_notebook.py` | Membuat ulang `observasi_awal.ipynb` |
| `analisis/gaya.py` | Gaya grafik (Okabe-Ito, PNG 300 dpi + PDF) |
| `keluaran/` | Tabel CSV/TXT hasil setiap bagian |
| `gambar/` | 9 gambar × (PNG 300 dpi + PDF) |

## Cara menjalankan ulang

Tidak ada venv di repo. Tugas 1 memakai `uv run --with ...`, dan cara yang sama dipakai di sini (Python 3.12 dari uv, pandas 2.3.3, matplotlib 3.11.2, scipy 1.18.1). Jalankan dari folder ini (`tugas/cloud-tugas-2/hasil/observasi-awal/`):

```sh
# semua bagian (uji -> inventaris -> c -> b -> d -> a -> e), ±1 menit
uv run --with pandas==2.3.3 --with matplotlib==3.11.2 --with scipy==1.18.1 \
    python -I analisis/jalankan_semua.py

# hanya uji kewarasan pemuat data
uv run --with pandas==2.3.3 --with matplotlib==3.11.2 --with scipy==1.18.1 python -I analisis/uji_data.py

# satu bagian saja, mis. (c); bagian (e) membaca keluaran (c) dan (d)
uv run --with pandas==2.3.3 --with matplotlib==3.11.2 --with scipy==1.18.1 python -I analisis/c_akurasi_kontrafaktual.py

# membuat ulang dan mengeksekusi notebook
uv run --with nbformat==5.11.1 python -I analisis/buat_notebook.py
uv run --with pandas==2.3.3 --with matplotlib==3.11.2 --with scipy==1.18.1 --with nbconvert==7.18.0 \
    --with ipykernel jupyter nbconvert --to notebook --execute --inplace observasi_awal.ipynb
```

Lokasi data Tugas 1 dapat diganti lewat variabel lingkungan `T1_SOCIAL`. Nilai bawaannya `/home/ds/cloud-experimental-environment/tugas/cloud-tugas-1/my-experiment/social`.

## Pendekatan

1. **Pakai ulang, bukan tulis ulang.**
   - `SASARAN` diimpor dari `jejak_sn.py`, dan aturan pemilihan `naif`/`lokalisasi`/`throttle`/`trim` dipanggil langsung dari `autoscaler.pilih()` Tugas 1.
   - Aturan O6 (`utama.py`) dan O6b (`o6b.py`) disalin apa adanya, karena keduanya berupa skrip yang tidak bisa diimpor.
   - M1–M7 dibaca dari `metrik-run.csv`. M3/M7 butuh Prometheus, jadi tidak dihitung ulang.
2. **Validasi dulu.** `uji_data.py` memastikan:
   - jumlah run sah sama dengan ringkasan Tugas 1;
   - M1 yang dihitung ulang sama pada 400/400 run;
   - akurasi kontrafaktual sama dengan `tambahan-ri.txt`;
   - replay `pilih()` cocok dengan kolom `terpilih` pada 839/839 aksi.
3. **Kontrafaktual.** Log setiap run (termasuk `statis`) memuat RI, CI, p99, porsi_cp, dan *throttle* semua service per jendela. Karena itu pilihan aturan apa pun bisa dihitung pada jendela yang sama.
   - **Basis utama:** run statis (sistem tidak diubah aksi).
   - **Basis kedua:** jendela pemicu pertama semua kebijakan, sebelum ada aksi.
4. **Statistik tingkat run.** IK 95% memakai bootstrap persentil dengan *resample* run (5.000×, seed 20261215) atau Wilson untuk proporsi biner per run. Jendela tidak dianggap independen.
5. **Jeda temporal.** Waktu diukur relatif t0 (`injeksi.csv`) dengan konvensi `t_unix − t0` yang sama dengan M2/M6 Tugas 1, dan berresolusi 15 s. Run tanpa pelanggaran, tanpa aksi, atau tidak pulih dilaporkan terpisah (tersensor).
6. **Jumlah repetisi.** n = ⌈(2·1,96·SD/W)²⌉ per sel, memakai SD titik dan SD konservatif (batas atas 80%), lalu diperiksa dengan simulasi bootstrap.

**Kompleksitas.** Pemuatan sebanding dengan jumlah jendela × service (±4.400 run-jendela × 11 service ≈ 66 ribu baris), sehingga hanya butuh beberapa detik. Bagian (e) melakukan simulasi bootstrap O(sel × |n_grid| × S × B × n) dan paling lama (±40 s).

## Contoh keluaran

```
[LULUS] U3 tambahan-ri media:cpu:2 (34, 1.0, 0.18, 0.97, 19)
[LULUS] U4 replay pilih() = terpilih (toleransi pembulatan log, >= 98%) (839/839 = 1.000; contoh beda: [])

(c) skenario     aturan      run  jdl  akurasi [IK95]       diam | B2 pemicu-pertama
media:cpu:2      lokalisasi    5   34  0.18 [0.08, 0.26]   0.56 | 0.13 [0.04, 0.38] (n=15, diam 0.47)
media:cpu:2      ri_saja       5   34  0.97 [0.90, 1.00]   0.00 | 1.00 [0.80, 1.00] (n=15, diam 0.00)
user:net:5       throttle      8   29  0.00 [0.00, 0.00]   1.00 | 0.00 [0.00, 0.10] (n=36, diam 1.00)

(e) M1 (target lebar 0.1 proporsi; 56 sel, n run sekarang median 5; 2 sel SD=0)
  n perlu (SD titik): median 23, P75 90, maks 324;  SD konservatif: median 60, P75 217
```
