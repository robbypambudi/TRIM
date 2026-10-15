---
name: kerjakan
description: Kerjakan tugas kuliah sesuai RENCANA.md dengan mendelegasikan langkah ke subagent peneliti, penulis, programmer, dan pemeriksa.
argument-hint: "[folder-tugas]"
---

Kerjakan tugas di folder: $ARGUMENTS (jika kosong, pakai folder di `tugas/` yang paling baru diubah; jika ragu, tanyakan).

1. Baca `SOAL.md` dan `RENCANA.md`. Jika belum ada rencana, jalankan dulu alur `/tugas-baru`.
2. Jalankan checklist berurutan; delegasikan ke subagent sesuai label:
   - riset → `peneliti` (hasil ke `catatan-riset.md`)
   - tulisan → `penulis` (hasil ke `hasil/`)
   - kode → `programmer` (hasil ke `hasil/`)
   Langkah yang saling independen (mis. riset beberapa subtopik) boleh dijalankan paralel.
   Selalu berikan path folder tugas lengkap di prompt subagent.
3. Setelah tiap langkah selesai, centang `- [x]` di `RENCANA.md`.
4. Setelah semua selesai, panggil `pemeriksa`. Perbaiki temuan serius, lalu periksa ulang sekali.
5. Akhiri dengan laporan ke pengguna:
   - File hasil yang siap dikumpulkan
   - Sisa `[PERLU SUMBER]` atau hal yang perlu dicek manual
   - **Ringkasan konsep kunci** (5–10 poin) agar pengguna paham isi tugasnya
