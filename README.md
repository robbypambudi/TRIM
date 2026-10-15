# Asisten Tugas Kuliah (Claude Code)

Workspace agentic untuk mengerjakan tugas kuliah dengan Claude Code.

## Cara pakai

```bash
cd ~/cloud-experimental-environment
claude
```

Lalu di Claude Code:

| Perintah | Fungsi |
|---|---|
| `/tugas-baru PBO tugas-1` + tempel soal | Buat folder tugas, simpan soal, susun rencana |
| `/kerjakan tugas/pbo-tugas-1` | Jalankan rencana memakai tim subagent |
| `/periksa tugas/pbo-tugas-1` | Review akhir sebelum dikumpulkan |

Bisa juga langsung bicara biasa, mis. *"Bantu saya kerjakan soal di referensi/soal-uts.pdf"*.

## Tim subagent

- **peneliti** — riset & sitasi (tanpa sumber karangan)
- **penulis** — makalah/laporan dalam Bahasa Indonesia akademik
- **programmer** — tugas koding, dengan tes & README
- **pemeriksa** — review seperti dosen penilai, beri skor perkiraan

## Struktur

```
tugas/       satu folder per tugas (SOAL.md, RENCANA.md, catatan-riset.md, hasil/)
referensi/   taruh PDF/slide/materi dari dosen di sini
template/    template makalah
```

Konversi ke Word/PDF butuh `pandoc`: `sudo apt install pandoc`.

> Hasil adalah draf untuk dipelajari dan disunting. Patuhi aturan kampus/dosen soal penggunaan AI.
