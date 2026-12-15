# Rencana — Tugas 2: Observation-Driven Research Paper (Komputasi Awan)

> Dibuat 15 Des 2026. Status: **sedang dikerjakan** (`/kerjakan`, 15 Des 2026).
> Pengguna belum menjawab §6. Untuk sementara dipakai arah yang direkomendasikan, yaitu *empirical characterization* sinyal lokalisasi. Arah ini bisa diubah.
> Docker dan cluster `mylab99` aktif (dicek 15 Des 2026: 4 node *Ready*, `social-net` 28 pod *Running*).

## 1. Pemahaman soal (ringkas)
Tugas 2 meminta penelitian dari Tugas 1 dilanjutkan sampai menjadi **artikel jurnal nasional (min. SINTA 4)** yang siap di-*submit*. Rantai yang harus terlihat utuh: observasi awal → fenomena → literatur & gap → RQ → rancangan eksperimen → pengukuran → karakterisasi → temuan (F1, F2, …) → kontribusi.

Penekanannya ada pada **kedalaman observasi**, bukan sekadar implementasi teknologi:
- Objek yang diamati harus berupa **subsistem** dengan batas, input, state, output, dan titik observasi yang jelas.
- Analisis harus menjangkau enam tingkat (deskriptif s.d. *boundary*), minimal tiga dimensi observasi, dua analisis hubungan antarvariabel, dan satu investigasi *boundary*/anomali.
- **Eksploratif vs konfirmatori harus dipisahkan.** Data Tugas 1 bisa berperan sebagai observasi awal (eksploratif). Tugas 2 memerlukan eksperimen konfirmatori baru yang dipra-registrasi.
- **Repetisi independen dengan target 100 bila layak.** Sampel *time series* tidak dihitung sebagai repetisi.
- Hasil negatif wajib dilaporkan. Klaim kausal harus didukung eksperimen satu faktor atau bukti mekanistik.

## 2. Posisi awal: apa yang sudah ada dari Tugas 1
| Aset | Lokasi | Peran di Tugas 2 |
|---|---|---|
| Lingkungan kind/WSL2 + DeathStarBench Social Network + Jaeger + Prometheus + autoscaler sendiri (naif, lokalisasi ala FIRM, throttle, TRIM) | `cloud-tugas-1/my-experiment/social/` | Lingkungan eksperimen (emulasi) |
| ±450 run: utama (100), Eksp 3 (120), Eksp 4 (150), 4b/4c (60), pilot | `.../social/results/` | **Observasi awal / eksploratif** |
| Fenomena terdokumentasi: (a) kriteria CI = p99/p50 milik FIRM gagal pada service paralel yang melambat merata (akurasi 0,18 vs RI saja 0,97); (b) pemilihan naif terus menambah CPU pada gangguan non-CPU (biaya ±5×, SLO tidak membaik); (c) *throttling* memisahkan gangguan CPU vs non-CPU | `hasil/LATAR-BELAKANG-TRIM.md`, `ANALISIS-KORELASI-METRIK.md`, `ANALISIS-FEATURE-IMPORTANCE.md` | Fenomena yang akan dikonfirmasi |
| Hasil TRIM: lebih hemat CPU daripada naif2/throttle2, tetapi SLO **tidak berbeda** (n = 3–5 per sel, IK lebar) | `results/eksp4c-*/ringkasan-o6b.txt` | Hasil negatif/tidak beda yang harus dilaporkan jujur |
| Dataset A `cpu-bound` (jeda metrik ±24 s, knee 77,5%, amplifikasi burst) | `cloud-tugas-1/hasil/` | Pendukung/latar, bukan objek utama |
| Literatur terverifikasi ±25 sumber (FIRM, Autothrottle, Sinan, Nguyen 2020, Knative, dst.) | `cloud-tugas-1/catatan-riset.md` | Basis 15+ referensi |

**Kelemahan yang harus ditutup:** jumlah repetisi per sel masih 3–6, jauh dari target 100. Belum ada observation matrix atau traceability matrix. Belum ada *boundary* yang dipetakan secara sistematis, misalnya pada intensitas gangguan berapa CI turun di bawah ambang. Repo belum mengikuti struktur yang diminta.

## 3. Usulan arah (perlu disetujui)
**Jalur: *empirical characterization*** (rekomendasi), dengan TRIM sebagai pembanding sekunder.

Judul kerja (draf, untuk dikonsultasikan ke dosen):
> *An Empirical Characterization of Trace-Based Bottleneck Localization Signals for Microservice Autoscaling under Fault Injection*
> (alternatif Indonesia: *Karakterisasi Empiris Sinyal Lokalisasi Bottleneck Berbasis Trace untuk Autoscaling Microservices pada Gangguan Terinjeksi*)

- **Objek observasi:** rantai keputusan "sinyal → pilihan service → aksi CPU → pemulihan SLO" pada Social Network. Yang diamati adalah sinyal RI, CI, p99 *self-time*, dan *throttle ratio* per service per jendela 15 s, bukan Kubernetes secara umum.
- **Calon RQ:**
  - RQ1 (*behavioral/quantitative*): bagaimana posisi gangguan (berurutan vs paralel) dan jenisnya (CPU vs jaringan) mengubah nilai RI, CI, dan *throttle ratio* service sasaran, serta akurasi pemilihan masing-masing sinyal?
  - RQ2 (*relational/temporal*): bagaimana urutan dan jeda temporal antara injeksi, kenaikan p99 *critical path*, perubahan sinyal, aksi, dan pemulihan? Apakah ada hubungan antara jeda deteksi dan durasi pelanggaran SLO?
  - RQ3 (*boundary/explanatory*): pada intensitas gangguan berapa CI melewati ambang 4,0 (FIRM gagal ↔ berhasil)? Apakah mekanismenya "p50 ikut naik"? Ini diuji dengan **eksperimen satu faktor**, yaitu memvariasikan jumlah worker stress-ng/porsi kuota.
  - RQ4 (*comparative*, opsional): berapa biaya CPU dan dampak SLO dari kebijakan yang memakai tiap sinyal (naif, FIRM-like, throttle, TRIM)?
- **Mengapa bukan *method improvement*:** TRIM belum terbukti lebih baik daripada naif2 dalam SLO. Untuk membuktikannya diperlukan ≥5 kebijakan × beberapa skenario × banyak ulangan, yang tidak realistis sebelum minggu ke-17. Karakterisasi sinyal bisa memakai kebijakan `statis` (observasi pasif, sinyal dihitung kontrafaktual dari log), sehingga satu run cukup untuk menilai semua sinyal sekaligus dan repetisi bisa diperbanyak.
- **Anggaran repetisi:** satu run ±5,8 menit (start-to-start 347 s pada eksperimen utama), jadi ±10 run/jam. 100 run ≈ 10 jam (1 malam). Usulan: 4–5 skenario × 20–25 ulangan observasi pasif (≈100–125 run) + grid *boundary* 5 intensitas × 10 ulangan (≈50 run) + (opsional) perbandingan kebijakan. Justifikasi final dihitung dari varians pilot (lebar IK bootstrap vs n).

## 4. Ketentuan yang harus dipenuhi (ringkasan checklist soal)
- [ ] ≥5 atribut terdefinisi (definisi, satuan, sumber, resolusi, alasan)
- [ ] 3–5 skenario substantif + baseline/kondisi referensi + variabel kontrol
- [ ] ≥3 dimensi observasi; ≥2 analisis antarvariabel; ≥1 investigasi *boundary*/anomali
- [ ] 1 tahap observasi awal; ≥3 temuan (ID, fenomena, kondisi, bukti, kuantifikasi, penjelasan, implikasi, keterbatasan)
- [ ] Justifikasi repetisi (target 100)
- [ ] Observation Matrix + Research Traceability Matrix
- [ ] ≥15 referensi terverifikasi, ≥5 paper dibandingkan mendalam (tabel perbandingan)
- [ ] Jurnal tujuan SINTA ≥4 + screenshot akreditasi + aktivitas terbit 2026; konsultasi judul & jurnal ke dosen
- [ ] Paper sesuai template jurnal; persetujuan dosen; bukti submit minggu ke-17
- [ ] Repository: `README.md, paper/, environment/, applications/, observation/, experiments/, datasets/raw/, datasets/processed/, analysis/, results/` (+ `baseline/`, `proposed-method/`)

## 5. Langkah pengerjaan

### Tahap 1 — Observasi awal (dari data Tugas 1, eksploratif)
- [x] 1.1–1.2 (programmer, 15 Des) → `hasil/observasi-awal/` (inventaris, notebook, 9 gambar, TEMUAN-AWAL.md).
  - Temuan penting: CI < 4 hanya muncul pada media dan user; user-mention tidak, CI-nya 194.
  - Mekanisme pesaing: CI service paralel dihitung dari ±6 trace/jendela, sehingga p99 = maks. Perlu dipisahkan dengan eksperimen satu faktor (sampling Jaeger).
  - Rekomendasi n: 25 run/skenario untuk observasi pasif.
  - Rincian semula: (programmer) Inventaris dataset Tugas 1: run sah per eksperimen, kolom log autoscaler (RI/CI/p99/throttle per service per jendela) → `hasil/observasi-awal/inventaris.md`
- [ ] 1.2 (programmer) Notebook observasi awal: profil temporal satu run representatif per skenario (injeksi → p99 → sinyal → aksi → pulih), distribusi CI/RI/throttle service sasaran vs non-sasaran → grafik fenomena
- [x] 1.3 (penulis, 15 Des) → `hasil/TAHAP1-observasi-awal.md` (10 atribut AT1–AT10, OP1–OP8, FA1–FA6, 4 RQ, H1–H5).
  - Rincian semula: (penulis) Definisi objek, batas sistem, daftar atribut (≥5), fenomena awal, calon RQ → `hasil/TAHAP1-observasi-awal.md`

### Tahap 2 — Literatur dan jurnal tujuan
- [x] 2.1–2.2 (peneliti, 15 Des) → `catatan-riset.md`.
  - 35 referensi: 22 wajib dan 24 terbitan 2021–2026; 11 teks lengkap dibaca (✅), sisanya hanya metadata/abstrak (◐).
  - 7 paper dibandingkan mendalam: FIRM, Autothrottle, Sinan, Sage, CRISP, PBScaler, Fang dkk. 2026.
  - Ancaman kebaruan terbesar: Fang dkk. 2026 (bingkai sama-sama studi empiris RCA) dan PBScaler.
  - Belum dicek: Scopus, IEEE Xplore, ACM DL.
  - Rincian semula: (peneliti) Mulai dari `cloud-tugas-1/catatan-riset.md`; tambah sumber 2021–2026 tentang lokalisasi *root cause*/*critical path* di microservices (mis. Sage, Sinan, CRISP, TraceRCA, MicroRCA, Eadro: **verifikasi dulu**) hingga ≥15 referensi; cek ulang DOI ke Crossref → `catatan-riset.md`
- [ ] 2.2 (peneliti) Baca mendalam ≥5 paper (FIRM, Autothrottle, Sinan, Nguyen 2020, + 1–2 lain): problem, metode, asumsi, atribut, eksperimen, metrik, temuan, keterbatasan → tabel perbandingan
- [x] 2.3 (peneliti) → `hasil/CALON-JURNAL.md` (15 Des). Urutan saran: JUTI (ITS, SINTA 3, wajib Inggris) → JNTETI → JUTIF. Peringkat SINTA belum bisa dicek langsung karena situs memblokir agen (403); pengguna perlu cek manual dan mengambil screenshot. Masa akreditasi JUTI mungkin berakhir akhir 2026, jadi perlu dicek.
  - Rincian semula: (peneliti) Daftar 3–5 calon jurnal SINTA 2–4 bidang informatika/sistem komputer yang menerima topik *cloud*: peringkat SINTA (cek langsung di sinta.kemdiktisaintek.go.id), terbitan 2026, bahasa, template, biaya, waktu *review*
- [ ] 2.4 (pengguna) Pilih jurnal, ambil **screenshot** akreditasi + terbitan 2026, konsultasikan judul & jurnal ke dosen
- [x] 2.5 (penulis, 15 Des) → `hasil/TAHAP2-gap-positioning.md` (tabel 7 paper, gap terbatas, ancaman kebaruan, judul J1–J3).
  - Rincian semula: (penulis) Research gap + positioning (dibatasi pada literatur yang dikaji)

### Tahap 3 — Rancangan eksperimen konfirmatori
- [x] 3.1 (penulis, 15 Des) → `hasil/TAHAP3-rancangan.md` §1 (diagram Mermaid OP1–OP8, caption ID/EN, tabel OP→alat→atribut→berkas).
  - Rincian semula: (penulis) Diagram arsitektur + titik observasi (wrk2, Jaeger, Prometheus/cAdvisor, cgroup throttle, autoscaler log, Kubernetes API)
- [x] 3.2 (penulis, 15 Des) → `hasil/TAHAP3-rancangan.md` §3–§4, §6 (OM1–OM11, traceability RG1–RG4, justifikasi repetisi; kolom bukti diisi setelah Tahap 5).
  - Rincian semula: (penulis) Observation Matrix + Research Traceability Matrix (kolom bukti diisi setelah Tahap 5)
- [x] 3.3 (programmer, 15 Des) → `hasil/eksperimen/PILOT.md` §8: 19 run eksploratif; SD ln CI ≈ 0,25–0,37 → n = 10 per level *boundary*, n = 20 per skenario utama; total ±250 run ≈ 29 jam.
  - Rincian semula: (programmer) Pilot singkat (±10 run) untuk mengestimasi varians → hitung n per sel (lebar IK target) → justifikasi repetisi
- [ ] 3.4 (penulis+programmer) — DRAF SIAP 15 Des: `hasil/eksperimen/PRAREGISTRASI-T2.md` (seed 20261216, sha256 rancangan tercatat) + `rancangan_utama.py`, `run-utama.sh`, `analisis_utama.py` (tes LULUS, uji asap bersih). **Menunggu persetujuan pengguna untuk commit penguncian.** — **Pra-registrasi** `PRAREGISTRASI-T2.md` (hipotesis, skenario, metrik, aturan pengecualian O6/O6b, analisis) di-*commit* **sebelum** data utama

### Tahap 4 — Eksperimen (butuh Docker Desktop aktif dan host tidak dipakai kegiatan lain)
- [x] 4.1 (pengguna, 15 Des) Docker aktif; cluster sehat (lihat `hasil/eksperimen/LINGKUNGAN.md`).
  - Rincian semula: (pengguna) Nyalakan Docker Desktop + WSL integration; cluster dihidupkan ulang (`setup-social.sh`)
- [x] 4.2 (programmer, 15 Des) Mode observasi-pasif v2 (`autoscaler_pasif.py`, `run-pasif.sh`, dll.); tes `uji_fitur_plus.py` LULUS. Sisa: cap waktu monoton (dikerjakan bersama 3.4).
  - Rincian semula: (programmer) Tambah perekaman yang kurang (mis. *timestamp* event Kubernetes, *throttle* per pod resolusi tinggi) + validasi instrumen
- [ ] 4.3 (programmer) Jalankan E-utama (observasi pasif, ±100+ run) dan E-boundary (satu faktor: intensitas gangguan) dengan urutan acak dan metadata per run
- [ ] 4.4 (opsional) E-komparatif kebijakan (TRIM vs naif vs FIRM-like) bila waktu cukup

### Tahap 5 — Analisis
- [ ] 5.1 (programmer) Notebook `.ipynb` analisis: penyelarasan terhadap t0 injeksi, median/IQR/IK bootstrap tingkat run, akurasi sinyal + IK, jeda temporal, kurva CI vs intensitas (*boundary*), uji mekanisme p50
- [ ] 5.2 (programmer) Grafik gaya paper (caption, sumbu, satuan, legenda, ID skenario)
- [ ] 5.3 (penulis) Temuan F1–F≥3 lengkap; jawaban tiap RQ; lengkapi traceability matrix

### Tahap 6 — Paper dan repository
- [ ] 6.1 (penulis) Naskah sesuai template jurnal (struktur §4.1–4.9 soal), bahasa sesuai jurnal
- [ ] 6.2 (programmer) Susun repository reproducibility sesuai struktur soal + README (setup, eksekusi, pengumpulan data, reproduksi grafik/tabel)
- [ ] 6.3 (pemeriksa) Review: kepatuhan checklist soal, angka vs data, sitasi, klaim kausal, format template
- [ ] 6.4 (pengguna) Persetujuan dosen → submit → simpan bukti submit
- [ ] 6.5 Ringkasan konsep kunci untuk persiapan tanya-jawab dosen

## 6. Keputusan yang dibutuhkan dari pengguna
1. **Jalur kontribusi dan objek:** setuju *empirical characterization* sinyal lokalisasi (rekomendasi), atau tetap *method improvement* TRIM, atau pindah ke karakterisasi HPA pada `cpu-bound`?
2. **Tenggat:** tanggal minggu ke-17, serta tanggal konsultasi judul/jurnal dengan dosen.
3. **Kelompok:** masih berdua seperti Tugas 1? Siapa yang mengerjakan bagian apa?
4. **Bahasa paper:** Indonesia atau Inggris (bergantung jurnal)?
5. **Repository:** buat repo GitHub publik terpisah (struktur sesuai soal), atau subfolder di repo ini yang nanti dipublikasikan?
6. **Waktu mesin:** kapan host bisa dipakai ±1–2 malam penuh untuk eksperimen tanpa aktivitas lain?
7. **Aturan AI:** apakah dosen/kampus atau jurnal tujuan punya aturan penggunaan AI dalam penulisan? Banyak jurnal mewajibkan pernyataan penggunaan AI.
