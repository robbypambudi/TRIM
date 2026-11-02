# Review Kritis sebelum Menyusun Slide Tugas 1

Tanggal: 2 November 2026. Sudut pandang: reviewer/dosen penguji yang membaca slide dan mencari klaim lemah.
Sumber yang diperiksa: `BAGIAN-1-analisis.md`, `LAPORAN-BAGIAN-2-3.md`, `analisis/output-bagian2/*.csv`, `analisis/output-uji-k1/uji-k1.csv`, `analisis/bagian3_model.py`, `my-experiment/CATATAN-FASE1.md`.

Format tiap butir: **Klaim di laporan → Serangan reviewer → Cek ke data → Cara menulisnya di slide.**

---

## A. Klaim yang KUAT (aman ditampilkan tegas)

| # | Klaim | Kenapa kuat |
|---|---|---|
| A1 | Pipeline repo asli tidak menghasilkan metrik sistem; 2 bug diperbaiki (`re.escape` → PromQL HTTP 400; nilai pemanggil tertimpa) | Bukti HTTP 400 terekam, patch tersimpan, setelah perbaikan 16/16 query `ok`. Ini nilai tambah Bagian 1. |
| A2 | Knee latency pada **120,7–123,6 RPS** (5/6 ramp), sesuai kapasitas teoretis 1 core ÷ 7,7–7,9 ms ≈ 127–130 RPS | Konsisten lintas 2 kampanye; ada model pembanding; triangulasi ingress vs client (121 vs 120 RPS). |
| A3 | CPU per request stabil 7,70–7,89 ms pada 5/6 constant | Rentang sempit, 2 kampanye. |
| A4 | Throttling > 5% muncul saat CPU rata-rata baru 53–71% limit, 46–63 s sebelum knee | Sesuai mekanisme CFS (periode 100 ms), terdokumentasi di kernel docs. |
| A5 | Waktu pulih burst cocok dengan model antrean sederhana (v2 r2: model 180 s vs ukur 183 s) | Model dan data independen, selisih < 2%. |

## B. Klaim yang RAWAN diserang, dan cara memperbaikinya

### B1. "Burst 2 menit → gangguan ±5 menit" (Fenomena utama)
- **Serangan:** "Antreannya ada di load generator (pool 256 worker), bukan di server. Bukankah amplifikasi 2,5–3,2× itu artefak alat uji?"
- **Cek data:** Benar sebagian. Dengan 2.000 worker (uji K1, **1 run**), pulih dalam **14 s**, tetapi **71% request gagal** (timeout 5 s) dan throughput sukses turun ke 72 RPS.
- **Cara menulis di slide:** jangan menjual angka "5 menit" sebagai sifat server. Bingkai sebagai **"permintaan yang tidak terlayani tidak hilang, hanya berpindah bentuk"**: antre lama (256 worker) **atau** gagal massal (2.000 worker). Kedua rezim ditampilkan berdampingan. Tandai K1 sebagai uji awal n = 1.

### B2. "Metrik CPU terlambat 23–46 detik, jadi HPA terlambat"
- **Serangan:** "HPA tidak membaca Prometheus `rate[45s]`; HPA membaca metrics-server. Angka 23–46 s adalah jeda pipeline yang Anda pilih sendiri."
- **Cek data:** Benar. metrics-server **belum terpasang**; jeda diukur pada `CPU_USAGE_45S` (Prometheus + cAdvisor housekeeping ±10–17 s). Belum ada pengukuran jeda HPA sungguhan.
- **Cara menulis:** "Di pipeline monitoring kami (Prometheus, rate 45 s), CPU baru naik 50% setelah 23–25 s." Jeda HPA nyata dijadikan **hal yang diukur di evaluasi**, bukan premis. Masalah 2 (CPU tertahan di 100%) tetap kuat karena itu sifat metrik, bukan pipeline.

### B3. "Sinyal berbasis request (RPS ingress) jauh lebih cepat"
- **Serangan:** "Tunjukkan datanya."
- **Cek data (penting, melemahkan hipotesis):**
  - Pada 6 run 256 worker, RPS ingress **tidak naik di atas ±118** saat burst, karena antrean tertahan di client. Sinyal ini **buta** dalam rezim itu.
  - Pada K1 (2.000 worker): koneksi aktif bereaksi dalam **3 s**, throttling **6 s**, RPS ingress ≥ 150 baru **18 s** (lebih lambat daripada throttling!).
  - Throttling (6 run): 6–12 s. CPU 50%: 23–25 s.
- **Cara menulis:** jangan klaim "RPS paling cepat". Yang didukung data: **koneksi aktif (3 s, n = 1) dan throttling (6–12 s, n = 6) lebih awal daripada CPU (23–25 s)**. RPS ingress justru dilemahkan oleh jendela `rate()`-nya sendiri. Ini menjadi argumen kuat untuk RQ1 (pemilihan sinyal), bukan untuk mengasumsikan jawabannya. Hipotesis "≥ 10 s lebih cepat" dijaga sebagai hipotesis.

### B4. Angka latency absolut (p95 2–5 s)
- **Serangan:** "p95 Anda tertahan di 5 s karena timeout. Itu angka alat, bukan sistem."
- **Cek data:** Hukum Little saat jenuh: X × R ≈ 120 × 2,12 ≈ 255 ≈ ukuran pool 256. Ada *coordinated omission* (Tene, 2013).
- **Cara menulis:** besaran utama di slide adalah **kapan latency patah, throughput, waktu pulih, backlog**. p95 absolut cukup disebut "detik-an" dengan catatan.

### B5. Model simulasi HPA (304 / 97–121 / 52 detik)
- **Serangan:** "Ini hasil eksperimen atau tebakan?"
- **Cek:** model fluida, asumsi kapasitas linear terhadap jumlah pod (belum diuji). Hasil HPA-RPS identik untuk jeda 5 s dan 12 s, artinya model tidak sensitif terhadap jeda sinyal (keterbatasan model).
- **Cara menulis:** label besar **"MODEL, BUKAN HASIL UKUR"**, warna kuning. Dipakai hanya untuk memotivasi ukuran efek dan desain evaluasi.

### B6. Fenomena 3 (kapasitas jenuh tidak stabil, "metastable")
- **Serangan:** "Penyebabnya apa? Kenapa disebut metastable?"
- **Cek:** 5/13 run jenuh; penyebab belum diketahui; kemungkinan server dev Werkzeug (ratusan thread + GIL). Urutan run tidak diacak.
- **Cara menulis:** taruh di **slide lampiran** sebagai temuan sampingan + hipotesis, bukan inti. Manfaatnya: menjelaskan kenapa v2 burst r3 tidak pulih.

### B7. Ukuran sampel dan penggabungan v1 + v2
- **Serangan:** "n = 6, tanpa uji statistik; v1 dan v2 beda versi repo."
- **Cek:** folder `research/` identik; cluster dibuat ulang. Tidak ada interval kepercayaan.
- **Cara menulis:** laporkan **median + rentang (min–maks)** dan jumlah run yang mendukung ("5 dari 6"). Sebut terus terang di slide keterbatasan.

### B8. Kebaruan kontribusi
- **Serangan:** "Autoscaling berbasis request sudah ada (Knative KPA, Nguyen dkk., 2020). Apa barunya?"
- **Cara menulis:** kontribusi = **karakterisasi jeda sinyal di pipeline Kubernetes standar saat burst + evaluasi terkontrol di cluster nyata**, termasuk efek letak antrean (client vs server) dan durasi pemulihan sebagai metrik utama. Akui terang-terangan bahwa idenya tidak baru.

### B9. Kelengkapan bukti Bagian 1
- **Celah:** screenshot Grafana/Prometheus (checklist F3) belum ada.
- **Cara menulis:** slide environment memakai bukti `kubectl get nodes`, status 16 query, dan grafik dari data Prometheus. **Disarankan pengguna mengambil 1 screenshot Grafana** sebelum presentasi.

### B10. Konsistensi definisi antardokumen
- "Backlog di akhir burst" (B1 §6.2: 15.697–18.810) ≠ "backlog puncak" (B2: 15.819–18.968), selisih 121–158 karena cara penjumlahan. **Slide memakai satu definisi saja: backlog puncak (Bagian 2).**

## C. Keputusan penyusunan slide

1. **Rantai soal dibuat eksplisit**: strip kecil "Experiment → Measurement → Observation → Problem → RQ → Contribution → Evaluation" dengan langkah aktif disorot di slide inti.
2. **12 slide inti mengikuti urutan soal persis**, lalu cover, daftar isi, lampiran (detail), referensi, penutup. "Rinci" disalurkan ke catatan pembicara dan lampiran agar durasi 15–20 menit tetap terjaga.
3. Fenomena utama = **amplifikasi burst** + **jeda sinyal**; Fenomena 1 menjadi slide hasil; Fenomena 3 masuk lampiran.
4. RQ dirumuskan ulang sedikit agar netral terhadap sinyal: "sinyal mana" (koneksi aktif, throttling, RPS ingress) sebagai hal yang diuji.
5. Eksperimen rekap-suara (`my-experiment/`) = **1 slide lampiran "arah lanjutan"**, dengan status jujur: Fase 1, 2 ulangan per mode, belum ada burst/HPA.
6. Semua angka di slide diambil dari CSV keluaran skrip, bukan diketik ulang dari ingatan.
