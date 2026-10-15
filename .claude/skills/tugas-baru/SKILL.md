---
name: tugas-baru
description: Mulai tugas kuliah baru — buat folder tugas, simpan soal, dan susun rencana pengerjaan.
argument-hint: "[kode-matkul] [nama-tugas] (lalu tempel soalnya)"
---

Pengguna ingin memulai tugas baru. Argumen: $ARGUMENTS

1. Tentukan nama folder `tugas/<kode-matkul>-<nama-tugas>/` (huruf kecil, pakai tanda hubung). Jika info kurang (matkul, soal, tenggat), tanyakan singkat.
2. Simpan soal persis seperti diberikan ke `SOAL.md`, ditambah metadata di atas: mata kuliah, dosen (jika ada), tenggat, jenis tugas (makalah/laporan/kode/soal hitungan/presentasi).
3. Jika soal berupa file di `referensi/` (PDF/gambar), baca dan salin isinya ke `SOAL.md`.
4. Buat `RENCANA.md` berisi:
   - Pemahaman soal (ringkas, dengan kata sendiri)
   - Kriteria penilaian / ketentuan yang harus dipenuhi
   - Langkah pengerjaan berupa checklist `- [ ]`, masing-masing ditandai subagent yang akan mengerjakan (peneliti / penulis / programmer / pemeriksa)
   - Pertanyaan terbuka untuk pengguna (jika ada)
5. Buat folder `hasil/` kosong.
6. Tampilkan ringkasan rencana dan minta persetujuan sebelum `/kerjakan`.
