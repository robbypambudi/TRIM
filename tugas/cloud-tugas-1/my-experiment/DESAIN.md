# Desain Eksperimen: *Bottleneck-Aware Autoscaling* pada Rekapitulasi Suara Berjenjang

**Status:** draf (20 Okt 2026). Fase 0 dan Fase 1 sedang dikerjakan atas persetujuan pengguna. Bagian lain masih menunggu tinjauan kelompok.

**Judul topik:** *Bottleneck-Aware Kubernetes Autoscaling for Interdependent Microservices under Workload Bursts in Hierarchical Vote Tabulation Systems*

## 1. Tujuan

Folder `my-experiment/` memuat semua eksperimen untuk membuktikan tiga hal dengan data:

1. Pada rantai microservice yang saling bergantung, lonjakan (*burst*) unggahan TPS menimbulkan antrean di *lock* baris total nasional. Antrean ini muncul sebelum CPU service mana pun jenuh.
2. HPA berbasis CPU per service tidak bereaksi, atau menambah pod di service yang tidak menolong.
3. Mengubah cara agregasi (A2 atau A3) menghilangkan antrean. Pada A3, harganya adalah *staleness* (data tampil terlambat).

Bukti ini menjadi dasar usulan kontribusi, yaitu autoscaler yang mengetahui letak bottleneck. Autoscaler itu sendiri **tidak wajib** dibangun untuk Tugas 1 (lihat §7).

### Hipotesis

| Kode | Hipotesis | Diuji di |
|---|---|---|
| H1 | Pada A1, saat beban naik, waktu tunggu *lock* naik tajam sebelum CPU service mana pun mencapai 70% limit. | E1 |
| H2 | Pada A1, menambah pod tps, validasi, atau agregasi (2 → 6) menurunkan p95 selama burst kurang dari 10%. | E3 |
| H3 | Pada A1, HPA berbasis CPU tidak menurunkan p95 atau jumlah galat selama burst. Pada A3, HPA menambah pod di service yang benar (validasi). | E4 |
| H4 | Selama burst, A2 dan A3 menurunkan p95 sedikitnya 30% dibanding A1. *Staleness* A3 tidak melebihi `FLUSH_SECONDS` ditambah durasi satu *flush*. | E2 |

## 2. Prinsip

- **Instrumen repo dipakai ulang tanpa perubahan baru:** cluster kind `mylab99`, ingress-nginx (host port 8080), Prometheus (*scrape* 5 detik), `loadgen.py`, dan `collect.py`. Yang baru hanya aplikasi, manifest, query, dan skrip pembungkus. Dengan begitu eksperimen tetap "berbasis instrumen yang tersedia".
- **Semua artefak baru disimpan di `my-experiment/`**, termasuk hasil run. Folder `cloud2023/` tidak disentuh.
- **Namespace terpisah `rekap-suara`**, supaya tidak tercampur dengan `cpu-bound` dan `stateless-api` di `cloud-dynamics`.
- **Hanya cluster lokal.** Cluster dosen (10.28.84.254) tidak dipakai.
- **Gaya kode mengikuti aplikasi repo:** Flask, satu berkas `app.py`, Dockerfile `python:3.12-alpine`. Peran service ditentukan oleh variabel `ROLE`, seperti aplikasi `microservices` di repo.

## 3. Struktur folder

```text
my-experiment/
├── README.md               cara menjalankan (ringkas)
├── DESAIN.md               dokumen ini
├── env.sh                  variabel bersama: KUBECONFIG, PATH ke bin repo, HOST_IP, NAMESPACE
├── app/                    satu image `rekap-suara`; peran lewat ROLE
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
├── db/
│   ├── skema.sql           skema + data wilayah fiktif (10.000 TPS, dibuat dengan generate_series)
│   ├── reset.sql           dijalankan sebelum setiap run
│   └── cek-total.sql       cek konsistensi total vs unggahan
├── k8s/
│   ├── namespace.yaml
│   ├── postgres.yaml
│   ├── layanan.yaml        Fase 1: agregasi + flusher; Fase 2 menambah tps, validasi, publik
│   ├── ingress.yaml
│   ├── servicemonitor.yaml
│   └── hpa-cpu.yaml        baseline E4
├── queries/metrics.env     PromQL untuk collect.py (CPU per service + metrik aplikasi)
├── scenarios/              satu .env per eksperimen
├── scripts/
│   ├── setup.sh            namespace, postgres, skema, build & load image, deploy, uji asap
│   ├── fase1.sh            4 run Fase 1 dengan urutan acak (seed dicatat)
│   ├── atur-mode.sh        pindah A1/A2/A3 + reset tabel
│   ├── jalankan.sh         warm-up → loadgen unggah + loadgen baca → jendela ukur → metadata
│   └── kumpulkan.sh        collect.py dengan queries/metrics.env
├── results/<id-run>/       keluaran per run, formatnya sama dengan repo
└── analisis/               skrip analisis + grafik (go_nogo.py untuk Fase 1)
```

## 4. Aplikasi rekap-suara

### 4.1 Alur

```text
loadgen (GET /unggah) ─► ingress ─► tps ─► validasi ─► agregasi ─► PostgreSQL
loadgen (GET /hasil)  ─► ingress ─► publik ─────────────────────► PostgreSQL
                                    flusher (aktif di A3) ───────► PostgreSQL
```

Semua panggilan antar-service bersifat **sinkron** (HTTP dengan `urllib`, seperti repo). Kalau agregasi lambat, thread di validasi dan tps ikut tertahan. Inilah ketergantungan antar-service yang dimaksud dosen.

### 4.2 Peran service

| Service | Tugas | Beban dominan |
|---|---|---|
| tps | Menerima `GET /unggah`, membuat hasil fiktif untuk TPS acak (suara 3 paslon dan suara tidak sah), lalu meneruskannya ke validasi | ringan |
| validasi | Memeriksa aturan (jumlah suara ≤ DPT TPS) dan menjalankan kerja CPU yang bisa diatur dengan `VALIDASI_CPU_MS`, meniru pemeriksaan formulir | CPU |
| agregasi | Mencatat unggahan dan memperbarui total sesuai mode (§4.4) | *lock* dan DB |
| publik | `GET /hasil`: membaca total nasional dan total per provinsi | baca DB |
| flusher | Setiap `FLUSH_SECONDS` (bawaan 5 detik), memindahkan isi tabel `delta` ke tabel `total`. Hanya 1 replika. | DB |

**Simplifikasi** (dicatat di laporan):
- Loadgen repo hanya mengirim GET ke satu URL, jadi `GET /unggah` menggantikan unggahan formulir.
- Setiap request dianggap satu unggahan, termasuk revisi. Satu TPS boleh mengunggah lebih dari sekali.

### 4.3 Data (PostgreSQL 17)

| Tabel | Isi |
|---|---|
| `wilayah(id, tingkat, induk_id, nama, dpt)` | 1 nasional → 10 provinsi → 50 kabupaten → 200 kecamatan → 1.000 kelurahan → 10.000 TPS, semuanya fiktif |
| `unggahan(id, tps_id, suara_1, suara_2, suara_3, tidak_sah, diterima_at)` | catatan setiap unggahan; hanya ditambah, tidak diubah |
| `total(wilayah_id, suara_1, suara_2, suara_3, tidak_sah, diperbarui_at)` | satu baris per wilayah tingkat 1–5 |
| `delta(id, tps_id, suara_1, suara_2, suara_3, tidak_sah, diterima_at)` | antrean unggahan yang belum masuk total (A3) |
| `pengaturan(kunci, nilai)` | mode aktif (`A1`/`A2`/`A3`); dibaca agregasi dengan cache 1 detik, sehingga mode bisa diganti tanpa *restart* pod |

### 4.4 Tiga varian agregasi

| Mode | Cara kerja | Baris yang diperebutkan | Harga |
|---|---|---|---|
| **A1** sinkron berjenjang | Dalam satu transaksi: simpan unggahan, kunci baris total kelurahan → kecamatan → kabupaten → provinsi → nasional (urutan tetap, untuk mencegah *deadlock*), tambahkan suara, lalu *commit*. | Baris nasional, oleh **setiap** unggahan | tidak ada; data selalu terbaru |
| **A2** total dipecah per provinsi | Sama dengan A1, tetapi berhenti di provinsi. Total nasional dihitung saat dibaca, dari jumlah 10 baris provinsi. | Baris provinsi; perebutannya sekitar 10× lebih jarang | pembacaan sedikit lebih mahal |
| **A3** tertunda | Agregasi hanya menyisipkan baris ke `delta`, tanpa mengunci total. Flusher memindahkan delta ke total dalam satu transaksi. | Tidak ada di jalur unggah | *staleness* |

**Kaitan dengan literatur:**
- A2 mengikuti ide memecah *record* yang diperebutkan untuk operasi komutatif (Narula et al., 2014).
- A3 terkait dengan penanganan *aggregate field* yang menjadi *hot spot* lewat perubahan inkremental (O'Neil, 1986).

**Pergantian mode saat run:** A1 dan A3 sama-sama menambahkan angka ke `total`, jadi keduanya bisa dipertukarkan saat run tanpa merusak total. Ini diperlukan oleh usulan autoscaler (§7). A2 tidak memelihara baris nasional, jadi A2 hanya dipakai dari awal sampai akhir run.

### 4.5 Batas sumber daya

- **Service:** CPU request 100m dan limit 500m, memori 64Mi/256Mi, 2 replika awal. Nilainya sama dengan aplikasi repo.
- **Pool koneksi DB:** setiap pod agregasi, publik, dan flusher memakai `POOL_MAX=10`. Pool ini juga bisa menjadi antrean (sumber daya *non-CPU*), jadi waktu tunggunya diukur.
- **PostgreSQL:** 1 replika, CPU request 500m dan limit 2 CPU, memori 1Gi. Limit dibuat longgar supaya yang membatasi adalah *lock*, bukan CPU database. Hal ini diperiksa di Fase 1 dari CPU pod postgres.

### 4.6 Metrik aplikasi

Diekspor dengan `prometheus_client` di `/metrics`, lalu diambil Prometheus lewat `ServiceMonitor` berlabel `release: monitoring`.

| Metrik | Jenis | Gunanya |
|---|---|---|
| `rekap_request_seconds{layanan}` | histogram | latency di tiap service |
| `rekap_hilir_seconds{layanan}` | histogram | waktu menunggu service berikutnya (Fase 2). Selisihnya dengan `rekap_request_seconds` adalah waktu kerja service itu sendiri. |
| `rekap_inflight{layanan}` | gauge | request yang sedang diproses, sebagai ukuran antrean per service |
| `rekap_lock_wait_seconds` | histogram | waktu `SELECT … FOR UPDATE` pada baris total (agregasi, A1/A2) |
| `rekap_pool_wait_seconds{layanan}` | histogram | waktu menunggu koneksi dari pool |
| `rekap_staleness_seconds` | gauge | umur unggahan tertua di `delta` yang sudah diterima tetapi belum masuk total. Nilainya 0 jika `delta` kosong, sehingga selalu 0 di A1/A2. |
| `rekap_staleness_flush_seconds` | gauge | umur unggahan tertua pada *flush* terakhir, yaitu *staleness* maksimum per siklus |
| `rekap_flush_seconds`, `rekap_flush_rows` | histogram | durasi dan jumlah baris setiap *flush* |
| `rekap_db_sesi{keadaan}` | gauge | jumlah sesi PostgreSQL yang aktif di CPU, menunggu *lock*, menunggu IO, atau *idle in transaction*. Diamati flusher dari `pg_stat_activity` tiap 0,5 detik. |
| `rekap_mode`, `rekap_galat_total{layanan}` | gauge, counter | mode aktif dan jumlah request gagal |

CPU per service diambil dari cAdvisor, sama dengan Bagian 1. Query-nya ditulis di `queries/metrics.env`.

Label aplikasi memakai nama `layanan`, bukan `service`, karena `service` sudah dipakai Prometheus untuk nama Service Kubernetes.

**Catatan implementasi:**
- Log per request dari werkzeug dimatikan, karena pada beban ratusan RPS log itu memakan CPU pod yang sedang diukur. Pengaturan ini berlaku sama untuk semua mode.
- Pod tidak diberi *readiness probe*, sama seperti aplikasi repo. Probe yang *timeout* saat beban puncak akan mengeluarkan pod dari Service dan mengacaukan pengukuran.

## 5. Beban kerja

- **Unggah:** loadgen repo menembak `GET /unggah` dengan profil `ramp` atau `burst`.
- **Baca:** loadgen kedua menembak `GET /hasil` dengan profil `constant` 10 RPS sepanjang run. Ini mewakili warga yang memantau hasil.
- **Skenario burst "TPS ditutup":**
  - durasi 600 detik, beban dasar 20 RPS;
  - burst ke `B` RPS selama 120 detik, mulai detik ke-180 (bentuknya sama dengan skenario burst Bagian 1);
  - `B` ditetapkan dari *knee* A1 di Fase 1, sekitar 1,5–2× knee.
- **Worker loadgen 2.000.** Pelajaran uji K1: dengan 256 worker, antrean berpindah ke loadgen sehingga latency terukur terlalu rendah.

## 6. Fase dan eksperimen

### Fase 0 — Setup (hari 1)

1. **Pasang metrics-server**, yang dibutuhkan HPA di E4. Pakai manifest resmi dengan opsi `--kubelet-insecure-tls`, karena sertifikat kubelet di kind ditandatangani sendiri. Langkah ini ditunda sampai sebelum E4, karena Fase 1 tidak memakai HPA.
   - Image `postgres:17-alpine` ditarik langsung oleh node, karena `kind load` gagal untuk image multi-platform.
2. **Siapkan database:** namespace `rekap-suara`, PostgreSQL, skema, dan data wilayah.
3. **Deploy aplikasi:**
   - build image `rekap-suara`, muat dengan `kind load`, lalu deploy;
   - ingress `rekap.127.0.0.1.sslip.io:8080` dengan path `/unggah` → tps dan `/hasil` → publik;
   - pasang `ServiceMonitor`.
4. **Uji asap:** `/unggah` dan `/hasil` membalas 200, dan metrik `rekap_*` muncul di Prometheus.

### Fase 1 — Uji kelayakan, go/no-go (hari 1–2)

Rantai lengkap belum diperlukan:
- Ingress diarahkan langsung ke agregasi. Untuk uji ini, agregasi menerima `GET /unggah` dan membuat unggahan sendiri.
- Ramp 10 → 500 RPS selama 300 detik, untuk A1 dan A3, masing-masing 2 ulangan. Batas atas dinaikkan bila *knee* belum terlihat.
- Hasil Fase 1 menetapkan dua angka untuk eksperimen berikutnya: `R_max` (puncak ramp E1, sekitar 2× *knee* A1) dan `B` (puncak burst, §5).

**Syarat go** (ketiganya harus terpenuhi):
1. Pada beban yang sama, throughput sukses atau p95 A1 dan A3 berbeda sedikitnya 30%.
2. Pada A1, p95 `rekap_lock_wait_seconds` naik tajam (≥ 5× dibanding beban rendah) ketika throughput mulai mendatar.
3. Pada saat itu, CPU pod agregasi dan CPU pod postgres masih di bawah 70% limit. Artinya yang membatasi memang *lock*, bukan CPU.

**Kalau tidak lolos:**
1. Jika CPU agregasi yang jenuh lebih dulu, pod agregasi dinaikkan dari 2 ke 4, lalu uji diulang.
2. Jika masih tidak lolos, kasus ini cukup dijadikan desain evaluasi (slide 10–11), dan presentasi memakai data cpu-bound yang sudah ada. Kode tidak diubah agar fenomenanya "muncul".

### Fase 2 — Rantai lengkap (hari 2–4)

- Tambahkan tps, validasi, publik, dan flusher.
- Kalibrasi `VALIDASI_CPU_MS` supaya pada A3 (*lock* sudah tidak ada) validasi menjadi service yang jenuh berikutnya. Dengan begitu perpindahan bottleneck bisa diamati.
- Nilai yang dipakai dan alasannya dicatat di laporan, karena nilai ini adalah setelan eksperimen.

### Fase 3 — Eksperimen utama (hari 5–6)

| ID | Perlakuan | Profil | Ulangan | Pertanyaan |
|---|---|---|---|---|
| E1 | A1, A2, A3; pod tetap 2 | ramp 10 → R_max, 600 detik | 3 | Di mana *knee* tiap arsitektur, dan service mana yang jenuh lebih dulu? (H1) |
| E2 | A1, A2, A3; pod tetap 2 | burst | 5 | Seberapa parah gangguan burst, dan berapa *staleness* A3? (H4) |
| E3 | A1; pod tps, validasi, atau agregasi dinaikkan 2 → 6, satu service per run | burst | 3 | Apakah menambah pod menolong bila bottleneck-nya *lock*? (H2) |
| E4 | A1 dan A3; HPA-CPU di tps, validasi, dan agregasi (target 70%, min 2, max 6) | burst | 5 | Apakah HPA salah sasaran di A1 dan tepat sasaran di A3? (H3) |

- **Jumlah:** 43 run, sekitar 11–12 menit per run, atau **±8–9 jam**. Bisa dijalankan otomatis semalam.
- **Urutan run diacak** di dalam setiap eksperimen, supaya perubahan kondisi mesin tidak menumpuk di satu perlakuan.
- **Sebelum setiap run:** tabel `unggahan`, `delta`, dan `total` dikosongkan. HPA dihapus dan replika dikembalikan ke 2, karena *scale-down* HPA baru terjadi setelah sekitar 5 menit.

### Fase 4 — Analisis (hari 7–8)

- **Ukuran per run:**
  - p50, p95, dan p99 latency;
  - throughput sukses dan jumlah galat (non-200 dan *timeout*);
  - p95 *lock wait*;
  - *inflight* dan CPU per service;
  - pod-detik, sebagai ukuran biaya;
  - *staleness* maksimum dan rata-rata.
- **Letak bottleneck per detik:** service dengan waktu kerja sendiri terbesar (§4.6), dipisahkan antara waktu tunggu *lock* dan waktu menunggu pool.
- **Perbandingan antarperlakuan:**
  - median dengan interval kepercayaan 95% (*bootstrap*) dari semua ulangan;
  - *adaptation effectiveness* untuk E3 dan E4 terhadap A1 dengan 2 pod: AE = (ART_sebelum − ART_sesudah) / ART_sebelum (Imiya Mohottige, 2026).

### Fase 5 — Laporan dan slide (hari 9–10)

Revisi Bagian 1–3 dan susun 12 slide.

## 7. Usulan autoscaler (kontribusi; prototipe opsional)

Siklusnya sama dengan HPA, yaitu setiap 15 detik:
1. **Temukan bottleneck:** hitung waktu kerja sendiri tiap service dan porsi waktu tunggu *lock*.
2. **Bottleneck bisa di-scale:** jika bottleneck-nya service dengan CPU jenuh, tambah pod **service itu saja**.
3. **Bottleneck tidak bisa di-scale:** jika bottleneck-nya *lock* (waktu tunggu *lock* dominan, CPU rendah):
   - jangan tambah pod di hulu;
   - pindahkan agregasi ke A3 selama *staleness* masih di bawah batas `S` (misalnya 10 detik);
   - kembalikan ke A1 setelah burst selesai.

Jika waktu cukup, prototipenya berupa satu skrip Python yang membaca Prometheus, menulis `pengaturan`, dan memanggil `kubectl scale`. Prototipe ini dievaluasi sebagai E5 terhadap E4.

## 8. Risiko

| Risiko | Dampak | Penanganan |
|---|---|---|
| CPU Flask (GIL) jenuh sebelum *lock* | fenomena tidak muncul | go/no-go di Fase 1; tambah pod agregasi |
| Yang jenuh ternyata CPU PostgreSQL, bukan *lock* | salah menyimpulkan penyebab | limit 2 CPU; pantau CPU pod postgres |
| Loadgen menjadi antrean (pelajaran K1) | latency terukur terlalu rendah | 2.000 worker; bandingkan RPS target dengan RPS tercapai |
| Laptop/WSL berbagi CPU dengan proses lain | variasi antar-run | urutan acak, 3–5 ulangan, median + interval kepercayaan |
| *Scale-down* HPA lambat | run berikutnya mulai dengan pod lebih banyak | `jalankan.sh` menghapus HPA dan mengembalikan replika ke 2 |
| Request CPU 100m membuat HPA-CPU mudah terpicu | perilaku HPA bergantung pada setelan | setelan dicatat dan dilaporkan |
| Aplikasi buatan sendiri dianggap keluar dari "arsitektur yang tersedia" | ditolak dosen | konfirmasi ke dosen sebelum Fase 2; instrumen repo tetap dipakai |

## 9. Di luar cakupan

- Autoscaler lengkap, *machine learning*, dan prediksi beban.
- Linkerd atau *service mesh* lain.
- `postgres_exporter`; baru ditambahkan bila *lock wait* dari aplikasi ternyata tidak cukup.
- Cluster dosen.

## 10. Yang perlu diputuskan kelompok

1. Apakah desain ini disetujui, terutama pembagian 5 service, 3 mode, dan syarat go/no-go?
2. Apakah dosen mengizinkan aplikasi buatan sendiri sebagai *system under test* kedua?

## Referensi

Imiya Mohottige, T. (2026). *Performance-aware and data-driven evolution of microservices systems* [Disertasi doktoral, The University of Melbourne]. https://clouds.cis.unimelb.edu.au/students/ThakshilaPhDThesis2026.pdf

Narula, N., Cutler, C., Kohler, E., & Morris, R. (2014). Phase reconciliation for contended in-memory transactions. In *11th USENIX Symposium on Operating Systems Design and Implementation (OSDI 14)* (pp. 511–524). USENIX Association. https://www.usenix.org/conference/osdi14/technical-sessions/presentation/narula

O'Neil, P. E. (1986). The escrow transactional method. *ACM Transactions on Database Systems, 11*(4), 405–430. https://doi.org/10.1145/7239.7265
