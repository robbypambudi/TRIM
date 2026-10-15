# Workspace Tugas Kuliah

Workspace ini dipakai untuk mengerjakan tugas kuliah dengan bantuan Claude Code sebagai agen.

## Bahasa
- Komunikasi dan hasil tugas dalam **Bahasa Indonesia** baku (PUEBI), kecuali tugas meminta bahasa lain.
- Istilah teknis asing ditulis miring atau diberi padanan bila ada.

## Struktur folder
- `tugas/<kode-matkul>-<nama-tugas>/` — satu folder per tugas, berisi:
  - `SOAL.md` — soal/instruksi asli dari dosen (jangan diubah)
  - `RENCANA.md` — rencana pengerjaan + checklist
  - `catatan-riset.md` — temuan riset beserta sumbernya
  - `hasil/` — jawaban akhir (laporan `.md`/`.docx`, kode, dsb.)
- `referensi/` — PDF jurnal, slide, materi kuliah yang diberikan pengguna.
- `template/` — template laporan/makalah yang bisa dipakai ulang.

## Tim subagent (`.claude/agents/`)
- `peneliti` — cari & rangkum sumber, catat sitasi lengkap.
- `penulis` — susun makalah/laporan/esai dari rencana + catatan riset.
- `programmer` — kerjakan tugas pemrograman, lengkap dengan tes dan penjelasan.
- `pemeriksa` — cek hasil terhadap soal: kelengkapan, kebenaran, sitasi, format.

## Alur kerja (slash command)
1. `/tugas-baru` — buat folder tugas, simpan soal, buat rencana.
2. `/kerjakan` — jalankan rencana dengan subagent yang sesuai.
3. `/periksa` — review akhir sebelum dikumpulkan.

## Aturan akademik (wajib)
- **Jangan mengarang sumber.** Setiap kutipan/fakta harus punya sumber nyata yang bisa dicek (penulis, tahun, judul, penerbit/jurnal, DOI/URL). Jika tidak yakin, tandai `[PERLU SUMBER]`.
- Gaya sitasi default **APA edisi 7**, kecuali soal menentukan lain.
- Utamakan sumber primer & jurnal ilmiah dibanding blog.
- Hasil adalah **draf untuk dipelajari dan disunting pengguna**. Di akhir setiap tugas, berikan ringkasan konsep kunci agar pengguna paham isinya dan siap jika ditanya dosen.
- Patuhi aturan dosen/kampus tentang penggunaan AI; jika soal melarang AI, ingatkan pengguna.

## Format default
- Makalah: Judul, Abstrak (opsional), Pendahuluan, Pembahasan, Kesimpulan, Daftar Pustaka.
- Kode: sertakan README singkat cara menjalankan, komentar seperlunya, dan tes bila memungkinkan.
- Konversi ke `.docx`/`.pdf` dengan `pandoc` bila tersedia dan diminta.
