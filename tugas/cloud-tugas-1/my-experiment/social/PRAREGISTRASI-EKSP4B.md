# Pra-registrasi Eksperimen 4b (susulan S5) — penyimpangan dari PRAREGISTRASI-EKSP4.md

Ditulis 15 November 2026, **sesudah** hasil Eksperimen 4 dilihat dan **sebelum** Eksperimen 4b dijalankan.
Karena itu Eksperimen 4b bersifat susulan: hasilnya dilaporkan terpisah dari Eksperimen 4 dan tidak
menggantikan putusan Eksperimen 4 (H13 di Eksperimen 4 tetap "tidak dapat diputuskan").

## Mengapa perlu susulan

Di Eksperimen 4, skenario S5 (`semua:beban:600`) kehilangan 14 dari 30 run karena aturan O6 (ada restart pod):
`trim` 6 dari 6, `trim2` 4 dari 6. H13 tidak dapat dihitung.

Penyebab restart sudah ditemukan (diagnosis 15 November 2026, sembilan run S5 di luar data eksperimen):

- Semua restart berasal dari `unique-id-service`, keluar dengan kode 1 dan log
  `(UniqueIdHandler.h:30:GetCounter) Timestamps are not incremental.`
- Kode sumber service itu memanggil `exit` bila jam sistem (`system_clock`) lebih kecil daripada cap waktu
  permintaan sebelumnya.
- Jam sistem host (WSL2) melompat mundur setiap 30 detik (terukur -1,8 ms dan -0,9 ms; log host mencatat
  `Clock change detected` tiap 30 detik, termasuk sepanjang Eksperimen 4). Dua restart yang tertangkap terjadi
  tepat pada detik perubahan jam.
- Jadi penyebabnya lingkungan uji, bukan kebijakan autoscaling. Mengapa lebih sering pada beban tinggi: dugaan
  (belum diuji) karena makin rapat permintaan, makin besar peluang ada permintaan tepat sebelum jam mundur.

## Apa yang diubah (hanya satu hal)

`unique-id-service` memakai image `social-network-inj:6ecb097-jam`: image asli dengan binary `UniqueIdService`
yang dibangun dari commit yang sama ditambah `images/unique-id-jam.patch` (bila jam mundur, pakai cap waktu
terakhir; tidak keluar). Sepuluh service lain, beban, ambang, autoscaler, dan analisis tidak diubah.

Akibatnya aplikasi uji Eksperimen 4b tidak identik dengan Eksperimen 1-4. Perbandingan lintas-eksperimen
untuk S5 tidak dilakukan; hanya perbandingan berpasangan di dalam Eksperimen 4b.

## Rancangan

- Skenario: hanya S5 `semua:beban:600`.
- Kebijakan: `statis naif2 throttle2 trim2 trim` (sama dengan Eksperimen 4).
- Ulangan 6, seed 20261115, RPS 200, SLO_MS 12.35, CI_MIN 4.0, THR_MIN 0.5. Total 30 run.
- Aturan O6 tetap berlaku (run dengan restart pod atau wrk2 gagal dikeluarkan, tidak diganti).
- Analisis: `analisis/eksp4.py` tanpa perubahan.

## Hipotesis (salinan H13, tidak diubah)

H13: di S5, IK 95% selisih median M1 (trim2 - statis) seluruhnya < 0, dan IK M1 (trim2 - naif2) tidak
seluruhnya > 0.

Pembanding tambahan yang dilaporkan apa adanya (bukan hipotesis, karena dirumuskan sesudah melihat data
Eksperimen 4): trim2 - throttle2 pada M1, M2, dan M3. Dua run sah `trim2` di Eksperimen 4 tampak lebih lambat
pulih daripada `throttle2`; Eksperimen 4b akan menunjukkan apakah itu bertahan.
