# Rancangan Eksperimen 4: TRIM dengan langkah proporsional (DRAF, belum dikunci)

**Status:** draf rancangan, ditulis 12 Nov 2026 saat Eksp. 3 masih berjalan (108/120 run). **Bukan pra-registrasi.** Dokumen ini baru menjadi `PRAREGISTRASI-EKSP4.md` setelah (a) Eksp. 3 selesai dan dianalisis, (b) pilot di bagian 5 selesai, dan (c) semua nilai bertanda `[PILOT]` terisi.

**Asal ide (dicatat terbuka):** dirumuskan **sesudah** melihat hasil sementara Eksp. 3 (107 run). Karena itu Eksp. 3 tidak dipakai sebagai bukti untuk rancangan ini. Kode autoscaler dan skrip **tidak diubah** selama Eksp. 3 berjalan.

## 1. Masalah yang ingin diperbaiki

Di Eksp. 3 (sementara), TRIM memilih service dengan benar pada gangguan CPU (akurasi 1,00), tetapi porsi pelanggaran SLO tetap 0,58–0,75. Penyebabnya ada pada **ukuran aksi**, yang sama untuk semua kebijakan:

- Deteksi butuh sekitar satu jendela (≈ 17 s).
- Tiap aksi menambah 500m, lalu menunggu 15 s.
- Service yang diganggu `cpu:2` butuh ≈ 3 core, sehingga perlu 4 aksi (≈ 60 s).

Dari 120 s gangguan, ≈ 77 s habis untuk mengejar. Pemilihan service yang lebih baik tidak bisa memperbaiki ini.

## 2. Perubahan yang diuji

**Langkah besar (×2):** saat beraksi, limit baru = min(LIMIT_MAKS, 2 × limit sekarang). Dari 1000m: 1000 → 2000 → 3000 (2 aksi, bukan 4).

- Aturan ini berlaku **sama** untuk semua kebijakan yang beraksi, supaya yang dibandingkan tetap cara memilih service.
- Aturan turun: kembali ke limit sebelum aksi terakhir (riwayat menyimpan limit lama), syarat tenang tetap 4 jendela.
- Pemicu, jendela (15 s), SLO, CI_MIN, THR_MIN: **tidak berubah** dari Eksp. 3.
- Implementasi: variabel lingkungan `LANGKAH=tetap|ganda`. Bawaan `tetap` menghasilkan perilaku Eksp. 3 persis.

**Tidak diuji di sini:** jendela lebih pendek (5 s). Itu mengubah statistik p99 per jendela, sehingga SLO harus dikalibrasi ulang dan hasil tidak sebanding dengan Eksp. 2–3.

## 3. Kebijakan

| Kode | Pilih service | Langkah | Peran |
|---|---|---|---|
| `statis` | — | — | pembanding bawah |
| `naif×2` | p99 terbesar | ganda | pembanding: langkah besar tanpa gerbang |
| `throttle×2` | throttling terbesar | ganda | pembanding: gerbang tanpa RI |
| `trim×2` | RI terbesar + gerbang throttling | ganda | **usulan** |
| `trim+500` | sama | +500m | kontrol: TRIM versi Eksp. 3, untuk mengukur efek langkah |

`lokalisasi` (FIRM) tidak diikutkan: sudah dibandingkan di Eksp. 2–3.

## 4. Skenario

| # | Skenario | Tujuan |
|---|---|---|
| S1 | `user:cpu:2` | efek langkah besar pada SLO (sudah dilihat di Eksp. 3) |
| S3 | `user:net:5` | pemborosan naif dengan langkah besar (sudah dilihat) |
| S4 | `text:net:5+media:cpu:2@60` | apakah RI masih diperlukan (sudah dilihat) |
| S5 | **lonjakan beban** `[PILOT]` | sinyal throttling dari beban pengguna, bukan stress-ng (**baru**) |
| S6 | gangguan CPU pada service yang belum pernah dipakai `[PILOT]` | skenario CPU yang belum pernah dilihat (**baru**) |

**Catatan penting untuk S5.** Data F1 menunjukkan bahwa pada 200 RPS pemakaian CPU service hanya 0,1–0,23 core dari limit 1 core, dan pada 600 RPS baru `compose-post` yang mulai di-throttle (0,81 core, rasio 0,23). Artinya lonjakan beban biasa (mis. 200 → 400 RPS) **tidak** menimbulkan kekurangan CPU pada limit 1 core. Dua pilihan, diputuskan lewat pilot:

- **(a) Lonjakan besar** (200 → ≈ 800 RPS). Risiko: komponen lain (redis, mongodb, wrk2) jenuh lebih dulu, sehingga CPU bukan penyebab.
- **(b) Limit awal disesuaikan beban** (mis. 300m untuk semua service) lalu lonjakan 200 → 400 RPS. Lebih realistis untuk cerita *over-provisioning*, tetapi mengubah kondisi dasar sehingga SLO harus diukur ulang untuk skenario ini.

Di S5 tidak ada "service yang diinjeksi", sehingga M5/M5b tidak dihitung. Yang dipakai: M1, M2, M3, M7.

## 5. Pilot (sebelum pra-registrasi dikunci)

1. Uji fungsi `LANGKAH=ganda`: 1 run `trim` dan 1 run `naif` pada `text:cpu:2` (skenario lama, hanya cek mekanisme).
2. S5: 1 run `statis` untuk pilihan (a) dan (b). Syarat lolos: p99 melanggar SLO selama lonjakan **dan** ada service sasaran dengan rasio throttling ≥ 0,5. Bila tidak ada yang lolos, S5 dibatalkan dan dicatat sebagai keterbatasan.
3. S6: pilih service dari 11 sasaran yang belum pernah diinjeksi CPU; 1 run `statis` untuk memastikan gangguan terasa.

Data pilot tidak masuk analisis utama.

## 6. Hipotesis (draf)

| H | Pernyataan | Didukung bila |
|---|---|---|
| H11 | Langkah besar memperbaiki SLO | di S1 dan S6: IK M1 (`trim×2` − `trim+500`) < 0 |
| H12 | TRIM tetap hemat dengan langkah besar | di S3 dan S4: IK M3 (`trim×2` − `naif×2`) < 0 **dan** IK M1 tidak > 0 |
| H13 | TRIM bekerja pada lonjakan beban | di S5: IK M1 (`trim×2` − `statis`) < 0 **dan** IK M1 (`trim×2` − `naif×2`) tidak > 0 |
| H14 | RI masih diperlukan | di S4: IK M3 (`trim×2` − `throttle×2`) < 0 |
| H15 | Langkah besar tidak menambah alokasi menganggur secara berarti | di S1: IK M7 (`trim×2` − `trim+500`) tidak > 0 `[PILOT: batas toleransi]` |

**Risiko yang diakui sejak awal:**
- `throttle×2` bisa setara `trim×2` di semua skenario kecuali S4. Kalau di S4 pun setara, kesimpulannya: gerbang throttling saja sudah cukup.
- H15 bisa gagal: langkah besar memang berisiko *overshoot*.
- S5 bisa batal bila pilot tidak lolos.

## 7. Ukuran

5 kebijakan × 5 skenario × 6 ulangan = **150 run** (≈ 15 jam). Bila S5 batal: 120 run (≈ 12 jam). Metrik, statistik, dan aturan pengecualian (O6) sama dengan Eksp. 3.
