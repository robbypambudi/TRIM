---
name: merancang-riset-performa-microservices
description: Use when merumuskan research gap, research question, kontribusi, related work, atau desain evaluasi untuk tugas/riset cloud computing, microservices, autoscaling, atau self-adaptive system; juga saat diminta mengikuti gaya disertasi CLOUDS Lab Melbourne atau tesis Thakshila Imiya Mohottige.
---

# Merancang Riset Performa Microservices (pola disertasi Thakshila, 2026)

## Overview
Pola riset dari disertasi PhD Thakshila Imiya Mohottige (CLOUDS Lab, University of Melbourne, 2026). Prinsip intinya: **setiap usulan arsitektur atau adaptasi harus dibuktikan dengan data runtime dan dievaluasi performanya terhadap baseline**, bukan hanya diklaim bagus secara struktural. Ringkasan isi tesis, rumus, dan angka ada di `ringkasan-tesis.md` (baca hanya bila butuh detail).

## Kapan dipakai
- Menyusun gap → research question → kontribusi untuk tugas/proposal.
- Menulis related work yang harus menunjukkan celah secara meyakinkan.
- Merancang evaluasi autoscaling/self-adaptive: metrik, baseline, skenario, ambang.
- Menyiapkan bagian reproducibility.

**Jangan dipakai** untuk mengutip hasil tesis sebagai fakta tanpa membuka `ringkasan-tesis.md` atau PDF-nya.

## Resep 1: Gap and motivation (satu paragraf per area)
Isi berurutan:
1. Pendekatan yang dominan saat ini (dengan sitasi).
2. Keterbatasan konkretnya.
3. Kombinasi yang belum dilakukan siapa pun, dirumuskan sebagai: *"Belum ada pendekatan yang [X] sekaligus [Y] dan mengevaluasi dampaknya terhadap [metrik performa]."*

## Resep 2: RQ dan kontribusi
- RQ berbentuk **"Bagaimana [data/sinyal] dapat dipakai untuk [tujuan] sehingga [hasil performa yang lebih baik]?"**
- Setiap RQ diikuti 2–3 kontribusi dengan pola tetap: (a) rancangan + implementasi, (b) evaluasi terhadap baseline, (c) perbandingan empiris pengaruh tiap faktor/parameter.
- Sertakan pertanyaan evaluasi (EQ) yang bisa dijawab ya/tidak dari data, misalnya: *"Apakah X mencapai throughput ≥ baseline?"*, *"Faktor mana yang paling berpengaruh?"*, *"Apakah hubungannya konsisten di semua kasus uji?"*

## Resep 3: Related work yang memperlihatkan celah
- **Tabel perbandingan properti:** baris = studi, kolom = properti penting (mis. desentralisasi, proaktif, berbasis data runtime, dievaluasi performanya). Nilai: *addressed / partial / not addressed / N/A*. Celah = kombinasi properti yang tidak dipenuhi satu studi pun.
- Bila waktu cukup, gunakan protokol SLR (pedoman Kitchenham): LRQ, basis data, query persis, tanggal pencarian, corong jumlah artikel (awal → duplikat → inklusi → teks penuh → snowballing → final).
- Tutup setiap subbagian dengan **"Ringkasan celah dan kebutuhan"**.

## Resep 4: Kerangka evaluasi
| Metrik | Definisi | Arti |
|---|---|---|
| ART | rata-rata waktu respons | lebih kecil lebih baik |
| AE (*adaptation effectiveness*) | (ART_sebelum − ART_sesudah) / ART_sebelum | > 0 adaptasi efektif |
| TP | request sukses / total waktu | lebih besar lebih baik |
| QS | jumlah request yang menunggu di antrean | indikator kemacetan |
| IRR | request masuk per interval | beban eksternal |
| MG | 1 − (rata-rata memori sistem baru / baseline), rata-rata berbobot waktu | > 0 lebih hemat |

- Bandingkan **Case 1 = sistem asli (baseline)** dengan **Case 2..n = sistem yang beradaptasi**.
- Ambang pemicu (mis. IRR, QS) **diturunkan dari titik saturasi yang diukur**, lalu disebutkan alasannya.
- Tambahkan skenario resource terbatas (CPU di-*stress*, memori dibatasi).

## Resep 5: Reproducibility
Repo publik dengan folder: kode, skrip beban, input/log mentah, output antara, hasil akhir. Semua parameter ada di satu berkas konfigurasi.

## Pemetaan ke Kubernetes/HPA
- IRR ≈ RPS di ingress-nginx; QS ≈ backlog atau koneksi aktif.
- AE dan MG bisa dipakai untuk membandingkan kebijakan HPA (CPU vs RPS vs koneksi aktif); MG diganti memori atau pod-detik dari cgroup.
- Temuan tesis yang relevan: pemicu berbasis **queue size sedikit lebih baik** daripada pemicu request rate (Bab 5, skenario 1). Ini mendukung sinyal antrean/concurrency.

## Kesalahan umum
| Kesalahan | Perbaikan |
|---|---|
| Mengklaim "proaktif" padahal implementasinya aturan ambang | Sebut jujur sebagai reaktif berbasis aturan (tesis ini pun mengakuinya untuk prototipenya) |
| Hanya 3 pengulangan dan dirata-rata | ≥ 5 pengulangan, median + interval kepercayaan |
| Ambang dipilih tanpa dasar | Turunkan dari knee/saturasi yang terukur |
| Hanya metrik struktural | Wajib ada metrik performa (latency, throughput) |
| Tidak ada baseline yang dijalankan ulang | Jalankan baseline pada konfigurasi yang sama |

## Sitasi
Imiya Mohottige, T. (2026). *Performance-aware and data-driven evolution of microservices systems* [Disertasi doktoral, The University of Melbourne]. https://clouds.cis.unimelb.edu.au/students/ThakshilaPhDThesis2026.pdf
