# Pra-registrasi Eksperimen 3: TRIM (aturan O1)

**Status:** dikunci dengan commit git **sebelum** data utama Eksperimen 3 diambil. Perubahan sesudahnya hanya boleh ditulis sebagai "analisis tambahan" dan dipisahkan dari hasil utama.
**Tanggal:** 11 Nov 2026. **Dasar:** `PRAREGISTRASI.md` (Eksp. 2), hasil Eksp. 2 (`results/utama-20261111T014430Z/`), pilot S4 (`results/pilot-eksp3-20261111T132259Z/`).
**Judul kerja:** *TRIM: Trace-Guided, Saturation-Gated Autoscaling to Reduce Over-Provisioning in Kubernetes Microservices*.

## 1. Pertanyaan

> Apakah TRIM, yaitu pemilihan service dengan RI critical path dan aksi hanya bila service itu di-throttle, (a) menjaga SLO setidaknya sebaik pesaingnya dan (b) mengurangi alokasi CPU yang sia-sia dibanding pemilihan naif dan pemilihan berbasis throttling saja?

**Asal ide (dicatat terbuka):** TRIM dirumuskan **sesudah** melihat hasil Eksp. 2, yaitu kegagalan filter CI di media dan pemborosan naif di gangguan jaringan. Karena itu Eksp. 2 tidak dipakai sebagai bukti untuk TRIM. Bukti untuk TRIM hanya berasal dari run Eksp. 3 di bawah ini.

## 2. Kebijakan

Pemicu, aksi, dan aturan turun **identik** untuk semua kebijakan, dan sama dengan Eksp. 2:
- **Pemicu:** p99 critical path per 15 s > SLO.
- **Aksi:** limit CPU +500m in-place, maksimal 3000m.
- **Turun:** setelah 4 jendela berturut-turut dengan p99 < 0,5 × SLO.

Kebijakan hanya berbeda pada cara memilih service, dan pada apakah aksi dijalankan.

| Kode | Pilih service | Beraksi bila |
|---|---|---|
| `statis` | — | tidak pernah |
| `naif` | p99 *self-time* "all" terbesar | selalu (saat pemicu) |
| `lokalisasi` | FIRM: CI ≥ 4,0, lalu RI terbesar | ada kandidat |
| `throttle` | rasio throttling terbesar | rasio ≥ THR_MIN |
| **`trim`** | **RI terbesar (tanpa filter CI)** | **rasio throttling service itu ≥ THR_MIN** |

HPA tidak diikutkan lagi, karena sudah kalah jelas di Eksp. 1–2. Ini untuk menghemat waktu.

**Ambang:**
- **SLO_MS 12,35 ms** dan **CI_MIN 4,0**: sama dengan Eksp. 2.
- **THR_MIN 0,5**, artinya lebih dari separuh periode CFS di-throttle. Dasarnya:
  - Di luar injeksi Eksp. 2 (Prometheus, n = 1413), rasio maksimum 0,07.
  - Service yang diinjeksi CPU penuh mencapai median 1,0.
  - Di pilot S4, sebelum injeksi media ≤ 0,03, dan saat injeksi 2@60 bernilai 0,69–0,81.
  - Ambang 0,5 dipilih sebagai titik tengah 0–1. Nilai ini tidak disetel untuk memaksimalkan hasil.
- **Sumber rasio throttling:** Δnr_throttled / Δnr_periods dari `cpu.stat` cgroup container, dibaca langsung tiap akhir jendela. cAdvisor/Prometheus hanya memperbarui angka ini tiap 15–19 s, sehingga terlalu kasar untuk jendela 15 s.

## 3. Rancangan

- Beban 200 RPS dan prosedur run identik dengan Eksp. 2: reset → warm-up → 45 s normal → **120 s injeksi** → 60 s pemulihan.
- **Skenario:**

| # | Skenario | Jenis | Status data |
|---|---|---|---|
| S1 | `user:cpu:2` | CPU, service paralel tahap 1 | **sudah dilihat** (1 run pilot Eksp. 2, salah satu sumber temuan kelemahan CI) |
| S2 | `url-shorten:cpu:2` | CPU, paralel bertingkat di dalam text | **belum pernah dijalankan** |
| S3 | `user:net:5` | delay jaringan 5 ms | **belum pernah dijalankan** |
| S4 | `text:net:5+media:cpu:2@60` | jaringan di text (penyebab) + CPU parsial di media (sibuk, bukan penentu) | pilot 1 run (intensitas dipilih di sini) |

  `2@60` = stress-ng 2 worker × 60% ≈ 1,2 core (> limit 1 core). Kedua gangguan S4 mulai dan selesai bersamaan.
- **5 kebijakan × 4 skenario × 6 ulangan = 120 run.** Urutan diacak per blok ulangan dengan seed **20261111** (`urutan.txt`).
- Perintah: `SKENARIO="user:cpu:2 url-shorten:cpu:2 user:net:5 text:net:5+media:cpu:2@60" KEBIJAKAN="statis naif lokalisasi throttle trim" ULANGAN=6 SEED=20261111 RPS=200 SLO_MS=12.35 CI_MIN=4.0 THR_MIN=0.5 sh scripts/run-utama.sh results/eksp3-<waktu>`.
- Analisis: `analisis/eksp3.py`, di-commit bersama dokumen ini. M1–M4 memakai fungsi Eksp. 2 tanpa perubahan.

## 4. Metrik

| Kode | Metrik | Arah lebih baik |
|---|---|---|
| M1 | porsi jendela melanggar SLO (injeksi + 60 s) | kecil |
| M2 | waktu pulih | kecil |
| M3 | biaya CPU tambahan ∫(limit × replika − 11 core) dt | kecil |
| M4 | p99 end-to-end wrk2 | kecil |
| M5 | akurasi: porsi aksi yang mengenai service yang diinjeksi CPU | besar |
| M5b | aksi sia-sia: jumlah aksi ke service yang tidak diinjeksi CPU | kecil |
| M6 | waktu deteksi: detik dari mulai injeksi ke aksi pertama | kecil |
| M7 | alokasi menganggur: ∫ CPU tambahan (di atas 1 core) yang tidak terpakai | kecil |

Perbandingan berpasangan per (skenario, ulangan) dengan selisih median + IK bootstrap 95%. "Berbeda" hanya bila IK tidak memuat 0.

## 5. Hipotesis

| H | Pernyataan | Didukung bila |
|---|---|---|
| H6 | TRIM memperbaiki kelemahan FIRM pada gangguan CPU | IK M1 (`trim`−`lokalisasi`) < 0 di S1 **dan** tidak > 0 di S2 |
| H7 | TRIM mengurangi pemborosan dibanding naif tanpa mengorbankan SLO | di S3 dan S4: IK M3 (`trim`−`naif`) < 0 **dan** IK M1 (`trim`−`naif`) tidak > 0 |
| H8 | RI diperlukan, throttling saja tidak cukup | di S4: IK M3 (`trim`−`throttle`) < 0 |
| H9 | TRIM tidak pernah lebih buruk dalam SLO | untuk setiap pesaing c ∈ {naif, lokalisasi, throttle} dan setiap skenario: IK M1 (`trim`−c) tidak > 0 |
| H10 | TRIM tidak memperlambat deteksi | di S1 dan S2: batas atas IK M6 (`trim`−`naif`) ≤ 15 s (satu jendela) |

**Prediksi jujur** (dari Eksp. 2 dan pilot S4):
- **S1:** TRIM ≈ naif ≈ throttle, semuanya lebih baik dari lokalisasi (H6 kemungkinan didukung).
- **S2:** belum ada data. FIRM mungkin berhasil di sini, karena url-shorten menjadi bagian dari cabang text. Kalau begitu, perbedaan TRIM vs lokalisasi di S2 bisa nol.
- **S3:** throttle, TRIM, dan lokalisasi hampir tidak beraksi, sedangkan naif boros (H7 kemungkinan didukung di S3). Di skenario ini **throttle saja setara dengan TRIM**.
- **S4:** satu-satunya skenario yang membedakan TRIM dari throttle (H8). Di pilot, throttle beraksi 7/7 jendela (semuanya ke media) dan TRIM 1/7. Tetapi itu hanya 1 run, sehingga hasilnya bisa berbeda.
- **M1 di S3–S4** kemungkinan sama untuk semua kebijakan, karena menambah CPU tidak menolong gangguan jaringan. Keunggulan yang diharapkan ada di biaya (M3, M5b, M7), bukan di SLO.

Hasil apa pun tetap dilaporkan (O8).

## 6. Pengecualian run (O6)

Sama dengan Eksp. 2. Run dikeluarkan hanya bila wrk2 gagal atau ada restart pod. Run yang dikeluarkan tetap dicantumkan beserta alasannya, dan tidak diganti. Crash `unique-id-service` yang terjadi di Eksp. 2 (5/100 run) diperkirakan bisa terulang.

## 7. Keterbatasan yang sudah diketahui

- Gangguan CPU dibuat dengan stress-ng, sehingga sinyal throttling sangat bersih (0 vs ≈1). Di sistem nyata, kekurangan CPU karena beban pengguna bisa memberi sinyal yang lebih samar. THR_MIN 0,5 belum diuji pada kondisi itu.
- Satu aplikasi (Social Network), satu endpoint, satu mesin, beban konstan.
- TRIM hanya memutuskan **apakah dan di mana** menambah CPU. Untuk gangguan non-CPU, TRIM tidak memperbaiki SLO, hanya menghindari pemborosan.
- 6 ulangan per sel: cukup untuk efek besar, tetapi tidak untuk efek kecil.
