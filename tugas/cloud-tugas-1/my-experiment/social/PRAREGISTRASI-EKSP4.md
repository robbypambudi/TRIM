# Pra-registrasi Eksperimen 4: TRIM dengan langkah ×2 (aturan O1)

**Status:** dikunci dengan commit git **sebelum** data utama Eksperimen 4 diambil. Perubahan sesudahnya hanya boleh ditulis sebagai "analisis tambahan" dan dipisahkan dari hasil utama.
**Tanggal:** 12 Nov 2026. **Dasar:** `PRAREGISTRASI-EKSP3.md`, hasil Eksp. 3 (`results/eksp3-20261111T140130Z/`), pilot Eksp. 4 (`results/pilot-eksp4-20261112T055659Z/`).

**Asal ide (dicatat terbuka):** dirumuskan **sesudah** melihat hasil Eksp. 3. Karena itu Eksp. 3 tidak dipakai sebagai bukti untuk rancangan ini. Bukti hanya berasal dari run Eksp. 4 di bawah.

## 1. Pertanyaan

> Apakah aksi yang lebih besar (limit ×2) membuat TRIM memulihkan SLO lebih cepat, dan apakah TRIM tetap lebih hemat daripada pemilihan naif dan throttling saja ketika semua kebijakan memakai langkah yang sama, termasuk pada lonjakan beban?

**Masalah yang ditemukan di Eksp. 3:** TRIM memilih service dengan benar pada gangguan CPU (akurasi 1,00), tetapi porsi pelanggaran SLO tetap 0,42–0,46. Semua kebijakan butuh 45–60 s untuk memulihkan p99, karena tiap aksi hanya +500m per 15 s. H6 (TRIM lebih baik dari FIRM dalam SLO) tidak didukung.

## 2. Perubahan yang diuji

**Langkah ×2 (`LANGKAH=ganda`):** saat beraksi, limit baru = min(3000m, 2 × limit sekarang). Dari 1000m: 1000 → 2000 → 3000.

- Aturan turun: kembali ke limit sebelum aksi terakhir, setelah 4 jendela berturut-turut dengan p99 < 0,5 × SLO.
- Pemicu (p99 critical path per 15 s > SLO), jendela 15 s, SLO_MS 12,35, THR_MIN 0,5, limit maksimal 3000m, beban dasar 200 RPS, dan prosedur run: **identik dengan Eksp. 3**.
- Jendela lebih pendek tidak diuji: itu mengubah statistik p99 per jendela, sehingga SLO harus dikalibrasi ulang.

## 3. Kebijakan

| Kode | Pilih service | Langkah | Peran |
|---|---|---|---|
| `statis` | — | — | pembanding bawah |
| `naif2` | p99 *self-time* terbesar | ×2 | langkah besar tanpa gerbang |
| `throttle2` | rasio throttling terbesar (≥ 0,5) | ×2 | gerbang tanpa RI |
| `trim2` | RI terbesar, beraksi bila rasio throttling service itu ≥ 0,5 | ×2 | **usulan** |
| `trim` | sama dengan `trim2` | +500m | kontrol: TRIM versi Eksp. 3, untuk mengukur efek langkah |

`lokalisasi` (FIRM) tidak diikutkan: sudah dibandingkan di Eksp. 2–3.

## 4. Skenario

| # | Skenario | Jenis | Status data |
|---|---|---|---|
| S1 | `user:cpu:2` | CPU, service paralel | sudah dilihat (Eksp. 3) |
| S3 | `user:net:5` | delay jaringan | sudah dilihat (Eksp. 3) |
| S4 | `text:net:5+media:cpu:2@60` | jaringan + CPU parsial di service bukan penentu | sudah dilihat (Eksp. 3) |
| S5 | `semua:beban:600` | **lonjakan beban**: wrk2 kedua menambah 600 RPS selama 120 s (total 800 RPS) | pilot 2 run (`statis`, `trim2`) |
| S6 | `post-storage:cpu:2` | CPU, service tahap berurutan | pilot 1 run (`statis`) |

**Hasil pilot (tidak masuk analisis utama):**
- Langkah ×2 bekerja: `trim2` pada `text:cpu:2` naik 1000 → 2000 → 3000 dalam 2 aksi.
- S5 pilihan (a), lonjakan +600 RPS pada limit 1 core: `compose-post` di-throttle (rasio 1,0), p99 100–200 ms, pulih setelah lonjakan. **Dipakai.** Dengan `trim2`, p99 kembali ke ≈ 6–17 ms setelah 2 aksi, jadi gangguan ini memang bisa ditolong CPU.
- S5 pilihan (b), limit 300m + lonjakan 200 RPS: p99 sudah 41 ms sebelum lonjakan dan tidak pulih dalam 60 s. **Ditolak**, karena mengubah kondisi dasar.
- S6 `post-storage` dipilih **sebelum** pilot (service tahap berurutan yang belum pernah diinjeksi). Pilot: p99 23–31 ms, rasio throttling 1,0. **Dipakai.**

Di S5 tidak ada service yang diinjeksi, sehingga M5 dan M5b tidak dihitung untuk S5.

## 5. Rancangan

- **5 kebijakan × 5 skenario × 6 ulangan = 150 run.** Urutan diacak per blok ulangan dengan seed **20261112**.
- Perintah: `SKENARIO="user:cpu:2 user:net:5 text:net:5+media:cpu:2@60 semua:beban:600 post-storage:cpu:2" KEBIJAKAN="statis naif2 throttle2 trim2 trim" ULANGAN=6 SEED=20261112 RPS=200 SLO_MS=12.35 CI_MIN=4.0 THR_MIN=0.5 sh scripts/run-utama.sh results/eksp4-<waktu>`.
- Analisis: `analisis/eksp4.py`, di-commit bersama dokumen ini. Metrik M1–M7, perbandingan berpasangan, IK bootstrap 95%, dan aturan pengecualian O6 **sama dengan Eksp. 3**.
- M4 (p99 wrk2) di S5 diukur pada aliran dasar 200 RPS saja, bukan aliran lonjakan.

## 6. Hipotesis

| H | Pernyataan | Didukung bila |
|---|---|---|
| H11 | Langkah ×2 memperbaiki SLO pada gangguan CPU | di S1 **dan** S6: IK M1 (`trim2` − `trim`) < 0 |
| H12 | TRIM tetap lebih hemat dari naif dengan langkah ×2 | di S3 **dan** S4: IK M3 (`trim2` − `naif2`) < 0 **dan** IK M1 (`trim2` − `naif2`) tidak > 0 |
| H13 | TRIM bekerja pada lonjakan beban | di S5: IK M1 (`trim2` − `statis`) < 0 **dan** IK M1 (`trim2` − `naif2`) tidak > 0 |
| H14 | RI masih diperlukan, throttling saja tidak cukup | di S4: IK M3 (`trim2` − `throttle2`) < 0 |
| H15 | Langkah ×2 tidak menambah alokasi menganggur | di S1 **dan** S6: IK M7 (`trim2` − `trim`) tidak > 0 |

**Prediksi jujur:**
- **H11:** kemungkinan didukung di S1 dan S6 (pilot `text:cpu:2`: pulih dalam ≈ 46 s dengan 2 aksi). Tetapi deteksi tetap ≈ 1 jendela, jadi perbaikan M1 terbatas.
- **H12:** kemungkinan didukung. Naif dengan langkah ×2 akan lebih boros pada gangguan jaringan.
- **H13:** bagian pertama kemungkinan didukung. Bagian kedua: `compose-post` adalah akar permintaan, sehingga `naif2` dan `throttle2` kemungkinan memilih service yang sama. **Di S5, TRIM mungkin tidak lebih baik dari keduanya.**
- **H14:** tidak pasti. Di Eksp. 3 selisihnya kecil (55 core·s). Dengan langkah ×2, satu aksi salah `throttle2` lebih mahal, tetapi bisa juga keduanya setara. Bila setara, kesimpulannya: gerbang throttling saja sudah cukup.
- **H15:** kemungkinan **tidak didukung**. Langkah ×2 berisiko *overshoot*; di pilot S5, 299 dari 305 core·s tambahan tidak terpakai. Hipotesis ini ada untuk mengukur harga dari langkah besar.

Hasil apa pun tetap dilaporkan (O8).

## 7. Pengecualian run (O6)

Sama dengan Eksp. 2–3: run dikeluarkan hanya bila wrk2 gagal atau ada restart pod. Tidak diganti. Crash `unique-id-service` (14/120 di Eksp. 3) diperkirakan terulang. Bila run terhenti karena mesin mati, run yang terputus diulang dan dicatat di `PENYIMPANGAN.txt`.

## 8. Keterbatasan yang sudah diketahui

- S1, S3, S4 sudah pernah dilihat. Skenario yang benar-benar baru hanya S5 dan S6.
- Lonjakan beban S5 berat (4× beban dasar) dan berbentuk tangga, bukan lonjakan bertahap atau acak.
- Faktor ×2 dan batas 3000m tidak disetel; faktor lain tidak diuji.
- Satu aplikasi, satu endpoint, satu mesin. 6 ulangan per sel: cukup untuk efek besar saja.
