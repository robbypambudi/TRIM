# Bagian 2 — Fenomena Workload → Resource → Application Performance

> **Status dokumen (19 Okt 2026): DRAF untuk dipelajari dan disunting.**
> Semua angka di dokumen ini dihitung dari dataset Bagian 1 (18 run: kampanye v2 `hasil/dataset/` + kampanye v1 `hasil/v1-repo-9c8c686/dataset/`) dengan skrip `hasil/analisis/bagian2_fenomena.py`. Satu-satunya eksperimen tambahan adalah **uji sensitivitas pool loadgen** (§2.5, 1 run, 16 Okt 2026, `hasil/dataset-uji-k1/`), yang dianalisis dengan `hasil/analisis/uji_k1.py`.
> Cara mengulang:
> ```bash
> cd hasil/analisis
> <venv>/bin/python bagian2_fenomena.py output-bagian2 ../dataset ../v1-repo-9c8c686/dataset
> ```
> Keluaran (tabel CSV + 3 grafik) ada di `hasil/analisis/output-bagian2/`. Ringkasan teks dibuat dengan mengalihkan keluaran layar: `... > output-bagian2/ringkasan-cetak.txt`. Peringatan `RuntimeWarning: Mean of empty slice` yang muncul berasal dari bin beban tanpa sampel metrik dan tidak memengaruhi hasil.

**Glosarium.** Istilah asing berikut ditulis miring pada penyebutan pertama, lalu dipakai tanpa cetak miring agar mudah dibaca:

| Istilah | Padanan | Istilah | Padanan |
|---|---|---|---|
| *workload* | beban kerja | *throughput* | laju keluaran (request sukses per detik) |
| *latency* | latensi | *burst* | lonjakan beban |
| *ramp* | beban naik bertahap | *backlog* | tumpukan request yang belum selesai |
| *throttling* | penahanan CPU oleh kuota | *overload* | kelebihan beban |
| *knee* | titik patah | *run* | satu kali eksperimen |
| *open-loop* | pengiriman tidak menunggu respons | *timeout* | batas waktu tunggu |

## Ringkasan

System under test: aplikasi **cpu-bound**, 2 pod, masing-masing dibatasi **limit CPU 500m** (total 1 core), **tanpa autoscaling**. Workload: constant 100 RPS, ramp 10→300 RPS, dan burst 30→250→30 RPS. Masing-masing diulang 6 kali (3 di v1, 3 di v2).

| # | Fenomena | Inti bukti | Peran |
|---|---|---|---|
| **1** | **Saturasi non-linear (*knee*)**: CPU naik linear terhadap beban, tetapi latency tetap rendah lalu tiba-tiba melonjak ratusan kali di ±120 RPS. Metrik CPU dari Prometheus baru "melihat" kejenuhan **20–32 s setelah** latency rusak. | 5/6 ramp: knee 120,7–123,6 RPS; p95 naik dari ±13 ms ke 2,7–4,4 s (run ke-6: knee 97,5 RPS, p95 4,9 s). CPU 64% → 98% limit saat beban naik 80 → 120 RPS, p95 naik 21×. | Dasar: memperlihatkan hubungan Workload → Resource → Performance |
| **2** | **Amplifikasi burst**: lonjakan beban **120 detik** menimbulkan degradasi selama **303–383 detik** (2,5–3,2× durasi burst) pada 5 run, dan > 420 detik (> 3,5×) pada 1 run. Setelah beban turun 88%, CPU tetap ±97% selama 2 menit berikutnya. | Terjadi di 6/6 burst; backlog 15.800–19.000 request; estimasi waktu tunggu nyata request saat burst: median 68–104 s, padahal p95 yang dicatat loadgen ≤ 5 s. | **Fenomena utama** (kandidat terkuat untuk Bagian 3) |
| **3** | **Kapasitas saat overload tidak stabil**: dengan CPU sama-sama ±1 core, throughput saat jenuh berkisar 91–120 RPS. | 5 dari 13 run jenuh hanya menghasilkan 91–108 RPS; biaya CPU naik dari 7,7 ms ke 9,0–10,3 ms per request. | Temuan terbuka (penyebab belum diketahui), memperparah fenomena 2 |

**Uji sensitivitas (§2.5, n = 1):** bila pool loadgen dinaikkan dari 256 ke 2.000 worker sehingga antrean pindah ke sisi server, burst yang sama **tidak** menimbulkan degradasi panjang (pulih 14 s), tetapi menimbulkan **71% request gagal saat burst** dan **throughput sukses turun 38%** (±116 → 72 RPS) karena server mengerjakan request yang sudah ditinggal client. Bentuk kerugiannya bergantung pada letak antrean dan *timeout*.

### Peta jawaban terhadap soal

Soal meminta (a) sekurang-kurangnya satu hasil pengukuran, (b) bukti berupa data, dan (c) jawaban atas empat pertanyaan. Letak jawabannya:

| Pertanyaan soal | Fenomena 1 (knee) | Fenomena 2 (burst) | Fenomena 3 (kapasitas) |
|---|---|---|---|
| Hasil pengukuran / bukti data | grafik `fenomena-1-ramp.png`, tabel §1.1–1.2 | grafik `fenomena-2-burst.png`, tabel §2.1, uji §2.5 | grafik `fenomena-3-kapasitas.png`, tabel §3 |
| Apa yang terjadi? | §1.1 | §2.1, §2.2 | §3.1 |
| Pada kondisi apa? | §1.2 | §2.3 | §3.2 |
| Metrik apa yang menunjukkan? | §1.3, §1.4 | §2.4 | §3.3 |
| Mengapa penting di *cloud computing*? | §4 butir 1–2 | §4 butir 2–4 | §4 butir 5 |

Kaitan dengan contoh fenomena di soal: *resource saturation* dan *latency spike* (fenomena 1); *workload burst*, *throughput degradation*, dan *scaling delay* dalam bentuk keterlambatan metrik (fenomena 2, §1.3, §2.5); *application bottleneck* berupa limit CPU dan perilaku tidak stabil saat overload (fenomena 1 dan 3); *workload variability* antar-replikasi (fenomena 3).

---

## 0. Data dan definisi

| Istilah | Definisi operasional | Sumber kolom |
|---|---|---|
| **Beban ditawarkan** (*offered load*) | Target RPS yang dijadwalkan loadgen (*open-loop*: pengiriman tidak menunggu respons) | `target_rps` |
| **Throughput** | Request sukses per detik | `success` |
| **p95 client** | Persentil-95 latency per detik dari loadgen. Diukur **sejak worker mulai mengirim**, bukan sejak request dijadwalkan | `p95_latency_ms` |
| **Utilisasi CPU** | Jumlah CPU kedua pod ÷ total limit (1 core), dari `rate(container_cpu_usage_seconds_total[45s])` | `metrics/cpu_usage_45s.csv` |
| **Throttling** | Fraksi periode CFS (100 ms) yang kuotanya habis sehingga thread ditahan: `throttled_periods / periods` | `metrics/cpu_throttled_ratio.csv` |
| **Knee** | Detik pertama p95 (median bergerak 5 s) > 100 ms yang bertahan ≥ 30 s | dihitung |
| **Backlog** | Σ terkirim − Σ selesai: request yang sudah dijadwalkan tetapi belum selesai (antre di ThreadPool loadgen + sedang diproses) | dihitung |
| **Waktu tunggu FIFO** | Estimasi waktu dari request **dijadwalkan** sampai **selesai**: request ke-*n* dianggap selesai pada detik pertama ketika Σ selesai ≥ *n*. Resolusi 1 s | dihitung |

**Mengapa perlu "waktu tunggu FIFO"?** `loadgen.py` mencatat latency di dalam `one_request()`, yaitu sejak worker mulai mengirim. Saat 256 worker sudah sibuk, request baru menunggu di antrean `ThreadPoolExecutor` dan waktu tunggu itu **tidak tercatat**. Kesalahan ukur ini dikenal sebagai *coordinated omission* (Tene, 2013). Estimasi FIFO memperbaikinya secara kasar, dengan asumsi urutan selesai ≈ urutan kirim.

---

## 1. Fenomena 1 — Saturasi non-linear: CPU linear, latency patah

![Fenomena 1](analisis/output-bagian2/fenomena-1-ramp.png)

### 1.1 Apa yang terjadi?

Pada skenario ramp, beban naik perlahan dari 10 ke 300 RPS selama 600 detik (+0,48 RPS per detik).

- **Workload → Resource: linear.** Setiap request memakan CPU hampir konstan. Pada constant 100 RPS, biayanya **7,70–7,89 ms CPU per request** (5 dari 6 run). Pada grafik kanan atas, utilisasi CPU naik lurus mengikuti beban.
- **Resource → Performance: sangat tidak linear.** Latency nyaris tidak berubah sampai utilisasi ±80%, lalu naik tajam ketika utilisasi mendekati 100%:

| Beban ditawarkan (bin) | Utilisasi CPU* | Throttling* | p95 client | p95 dibanding bin 80–85 |
|---:|---:|---:|---:|---:|
| 80–85 RPS | 64% | 4% | 12 ms | 1× |
| 100–105 RPS | 82% | 20% | 22 ms | 1,8× |
| 110–115 RPS | 89% | 43% | 38 ms | 3× |
| 115–120 RPS | 96% | 68% | 59 ms | 5× |
| 120–125 RPS | 98% | 85% | 259 ms | 21× |
| 125–130 RPS | 99% | 97% | 843 ms | 69× |
| 130–135 RPS | 100% | 100% | 1.792 ms | 146× |

\*Median 5 ramp normal (tanpa v2 r3) per bin 5 RPS (`ramp-kurva.csv`). Metrik Prometheus digeser −24 s agar sejajar dengan beban (lihat §1.3).

- **Workload → throughput: berhenti di plato.** Throughput mengikuti beban sampai ±120 RPS, lalu datar di **108–120 RPS** walaupun beban terus naik sampai 300 RPS (kiri atas). Kelebihan beban tidak dilayani, melainkan menumpuk.

### 1.2 Pada kondisi apa?

| Run | Knee (t) | Beban saat knee | Throttle > 5% mulai | CPU saat throttle > 5% mulai | p95 sebelum → sesudah knee |
|---|---:|---:|---:|---:|---|
| v1 r1 | 234 s | 123,1 RPS | 180 s (54 s sebelum knee) | 68% | 14 ms → 4,4 s |
| v1 r2 | 231 s | 121,7 RPS | 170 s (61 s) | 58% | 14 ms → 4,4 s |
| v1 r3 | 229 s | 120,7 RPS | 183 s (46 s) | 71% | 16 ms → 2,7 s |
| v2 r1 | 231 s | 121,7 RPS | 184 s (47 s) | 69% | 13 ms → 3,2 s |
| v2 r2 | 235 s | 123,6 RPS | 183 s (52 s) | 61% | 14 ms → 3,4 s |
| v2 r3 | 181 s | **97,5 RPS** | 118 s (63 s) | 53% | 15 ms → 4,9 s |

Sumber: `ramp-sinyal.csv`. Fenomena terjadi ketika **beban mendekati kapasitas yang ditentukan limit CPU**. Perkiraan kasarnya 1 core ÷ 7,7–7,9 ms ≈ 127–130 RPS (Bagian 1 §3.1 memakai pembulatan 128 RPS). Kapasitas terukur sedikit lebih rendah (±120 RPS) karena biaya per request naik saat overload (§3).

Throttling sudah muncul pada utilisasi **rata-rata** 53–71%. Menurut dokumentasi kernel, CFS *bandwidth control* memberi kuota per periode (default 100 ms); begitu kuota periode itu habis, thread grup ditahan sampai periode berikutnya (Linux Kernel Documentation, n.d.). Karena itu, **tafsiran kami**: lonjakan kerja di dalam satu periode 100 ms sudah cukup memicu throttling walaupun rata-rata 45 s masih jauh di bawah limit. Ini bukan bug kernel lama yang menyebabkan throttling pada pemakaian CPU rendah; bug itu sudah diperbaiki sejak Linux 5.4 (Chiluk, 2019), sedangkan environment ini memakai kernel 6.18. Literatur juga menemukan bahwa throttle ratio berkorelasi dengan latency lebih kuat daripada utilisasi CPU (Wang et al., 2024). Dugaan kami, antrean request yang menunggu jatah CPU inilah yang membuat latency mulai naik pada utilisasi ±80%.

### 1.3 Sub-temuan: metrik CPU terlambat ±24 detik

Untuk mengukur jeda tiap metrik, kami memakai awal burst (t = 180 s) sebagai uji respons langkah, karena beban melompat seketika dari 30 ke 250 RPS (`jeda-metrik.csv`, 6 run):

| Sinyal | Bereaksi setelah | Penyebab jeda |
|---|---:|---|
| p95 client > 100 ms | **1 s** (resolusi sampel 1 s) | diukur langsung per detik |
| Throttling > 5% | 6–12 s | rasio, sehingga cepat melewati ambang kecil; masih terkena jeda cAdvisor |
| RPS ingress-nginx > 60 | 9–12 s | `rate[20s]`. **Catatan:** di setup ini RPS ingress hanya naik sampai kapasitas (±117 RPS), bukan ke 250 RPS, karena antrean berada di loadgen (lihat §2.2) |
| CPU mencapai 50% kenaikan | **23–25 s** | `rate[45s]` (setengah jendela ≈ 22,5 s); sisanya diduga dari interval pembaruan sampel cAdvisor *(belum diverifikasi dengan sumber primer)* |
| CPU mencapai 90% kenaikan | 34–46 s | idem |

Akibatnya, pada ramp, **metrik CPU ≥ 98% baru terlihat 20–32 detik setelah knee** (`cpu_98pct_lead_s` −20 s sampai −32 s). Artinya, ketika "CPU 100%" terbaca di Prometheus, pengguna sudah mengalami latency berdetik-detik selama setengah menit.

> **Koreksi atas Bagian 1 (H4):** Bagian 1 menulis bahwa metrik client bereaksi lebih cepat daripada metrik CPU. Analisis ini menunjukkan bahwa selisih itu **sebagian besar berasal dari cara metrik dihitung** (jendela rate dan interval cAdvisor), bukan karena CPU "sebenarnya" terlambat jenuh. Setelah digeser 24 s, knee justru terjadi tepat ketika utilisasi mencapai 96–98% (tabel §1.1).

### 1.4 Metrik yang menunjukkan fenomena
`target_rps` (workload) → `cpu_usage_45s`, `cpu_throttled_ratio` (resource) → `p95_latency_ms`, `success` (performance). Konsistensi dicek dengan metrik ingress-nginx: saat jenuh, RPS ingress berselisih paling banyak 7 RPS dari throughput client (`kapasitas-overload.csv`), sehingga plato bukan artefak loadgen. Konsekuensinya, **RPS ingress di setup ini mengukur throughput server, bukan beban yang ditawarkan**: kelebihan beban tertahan di antrean loadgen sebelum mencapai ingress.

---

## 2. Fenomena 2 (utama) — Amplifikasi burst: 2 menit lonjakan, ±5 menit degradasi

![Fenomena 2](analisis/output-bagian2/fenomena-2-burst.png)

### 2.1 Apa yang terjadi?

Skenario burst memakai beban dasar 30 RPS (±23% kapasitas). Pada t = 180–300 s beban melonjak ke **250 RPS (±2× kapasitas)**, lalu kembali ke 30 RPS.

1. **Saat burst (t = 180–300 s):** p95 menembus 100 ms **1 detik** setelah burst dimulai (resolusi sampel 1 s). Throughput langsung mencapai batas kapasitas (91–118 RPS), sedangkan kelebihan ±130 RPS menumpuk menjadi backlog yang naik linear.
2. **Saat burst berakhir (t = 300 s):** beban turun 88%, tetapi **sistem tidak ikut pulih**. Backlog 15.800–19.000 request harus dikuras dulu dengan kecepatan (kapasitas − 30) RPS. Selama itu throughput tetap di kapasitas, CPU tetap jenuh, dan latency tetap berdetik-detik.
3. **Sistem baru pulih 183–263 s setelah burst berakhir.** Satu run (v2 r3) bahkan tidak pulih sampai jendela pengukuran habis.

| Run | Backlog puncak | Pulih setelah burst berakhir | **Durasi degradasi total** | **Amplifikasi** (degradasi ÷ burst) | CPU rata-rata 120 s setelah beban turun | Waktu tunggu FIFO request saat burst (median / maks) |
|---|---:|---:|---:|---:|---:|---:|
| v1 r1 | 15.819 | 187 s | 307 s | 2,56× | 98% | 68 s / 133 s |
| v1 r2 | 17.754 | 263 s | 383 s | **3,19×** | 97% | 87 s / 178 s |
| v1 r3 | 15.854 | 186 s | 306 s | 2,55× | 98% | 68 s / 134 s |
| v2 r1 | 16.280 | 196 s | 316 s | 2,63× | 96% | 72 s / 141 s |
| v2 r2 | 15.829 | 183 s | 303 s | 2,52× | 98% | 68 s / 133 s |
| v2 r3 | 18.968 | > 300 s | > 420 s | > 3,5× | 96% | 104 s / 208 s |

Sumber: `burst-amplifikasi.csv`. Pada beban 30 RPS, sistem sehat hanya butuh ±23% limit CPU (30 × 7,7 ms), tetapi yang terukur adalah 96–98%. CPU baru turun di bawah 50% limit **217–293 s** setelah beban turun.

**Lamanya degradasi bisa diprediksi dengan model antrean sederhana:**

$$t_{pulih} \approx \frac{\text{backlog}}{\text{kapasitas} - \text{beban dasar}}$$

- v2 r2: 15.829 ÷ (117 − 30) ≈ 182 s; terukur 183 s.
- v1 r2: 17.754 ÷ (101 − 30) ≈ 250 s; terukur 263 s.

Karena penyebutnya adalah **selisih** kapasitas dan beban dasar, waktu pulih sangat sensitif terhadap kapasitas. Menurut model, turunnya kapasitas 22% (117 → 91 RPS, v2 r3) memperpanjang waktu pulih ±70% (182 → ±311 s); hasil ukurnya > 64% (183 → > 300 s, run belum pulih saat jendela berakhir). Di sinilah fenomena 3 memperparah fenomena 2.

### 2.2 Dua lapis pengukuran yang menyesatkan

- **p95 loadgen hanya menunjukkan ±2–5 s**, karena latency dihitung sejak worker mengambil request, bukan sejak request dijadwalkan. Request yang dijadwalkan di tengah burst sebenarnya baru selesai **±1–3,5 menit kemudian** (estimasi FIFO). Berdasarkan hukum Little (Little, 1961), latency **rata-rata** saat jenuh ≈ 256 in-flight ÷ ±117 RPS ≈ 2,2 s; batas atas p95 ditentukan oleh *timeout* 5 s.
- **Rata-rata utilisasi CPU** pada jendela 45 s baru mencapai 90% kenaikan 34–46 s setelah burst dimulai, padahal latency sudah rusak sejak detik pertama.

> **Batasan interpretasi.** Pada setup ini antrean berada di sisi client (ThreadPool loadgen), sehingga server dan ingress hanya melihat ±256 request bersamaan, dan RPS di ingress tidak pernah melebihi kapasitas. Di sistem nyata, antrean serupa terbentuk di *load balancer*, *accept queue* server, atau berupa *retry* dari client. §2.5 menguji kasus ketika antrean berada di sisi server dan terkena timeout: hasilnya bukan degradasi panjang, melainkan kegagalan massal.

### 2.3 Pada kondisi apa?

Fenomena ini terjadi ketika **beban burst > kapasitas** (250 vs ±117 RPS), **kapasitas tetap** (tidak ada autoscaling, `READY_PODS` = 2 sepanjang run), dan **request tidak dibuang** (open-loop tanpa *admission control*; tingkat gagal 0,0–0,6% pada fase jenuh dan 0,0–1,4% untuk seluruh run). Ketiga kondisi ini terulang di 6 dari 6 burst.

### 2.4 Metrik yang menunjukkan fenomena
`target_rps` vs `success` (selisihnya = laju pertumbuhan backlog), `sent`/`success`/`failed` kumulatif (backlog), `cpu_usage_45s` (jenuh setelah beban turun), `p95_latency_ms` dan estimasi waktu tunggu FIFO.

### 2.5 Uji sensitivitas: bagaimana jika antrean berada di server? (16 Okt 2026, n = 1)

Pemeriksaan internal menemukan bahwa pada §2.1–2.4 ingress hanya melihat ±117 RPS, bukan 250 RPS, karena kelebihan beban tertahan di pool 256 worker loadgen. Untuk menguji ini, kami menjalankan **satu burst identik** (30 → 250 → 30 RPS, burst t = 180–300 s, pod di-restart sebelum run) dengan **2.000 worker**. Pool diatur lewat variabel `LOADGEN_WORKERS` (patch `hasil/patches/0003-...`; default tetap 256). Dua query baru juga ditambahkan: koneksi aktif nginx dan laju status 499 (client menutup koneksi).

![Uji K1](analisis/output-uji-k1/uji-k1.png)

| Ukuran (fase burst t = 210–299 s kecuali disebut lain) | 256 worker (v2 r1 / r2) | **2.000 worker** |
|---|---:|---:|
| RPS yang sampai di ingress | 114 / 118 | **250** |
| Throughput sukses | 114 / 118 | **72** |
| Request gagal saat burst | 0,1% / 0,0% | **71%** (±178 RPS status 499: client *timeout* 5 s) |
| Koneksi aktif nginx | (belum diukur) | ±1.090 |
| CPU deployment | ±0,96 core | ±0,96 core |
| CPU per request **sukses** | 8,4 / 8,1 ms | **13,4 ms** |
| p95 client saat burst | 2,4 / 2,3 s | 5,0 s (= timeout) |
| Backlog puncak | 16.280 / 15.829 | 1.117 |
| Pulih setelah burst berakhir | 196 / 183 s | **14 s** |
| Total request gagal (seluruh run) | 25 / 0 | **20.758 dari 44.364 (47%)** |

Sumber: `analisis/output-uji-k1/uji-k1.csv`.

**Apa yang terjadi:**
1. **Ingress kini melihat beban penuh.** RPS ingress mencapai 250 RPS. Koneksi aktif ±1.090 sesuai hukum Little: 250 RPS × ±4,4 s waktu tinggal (dibatasi timeout 5 s) ≈ 1.100.
2. **Kerja terbuang menurunkan throughput sukses 38%.** Setelah ±7 s, request mulai melewati timeout 5 s. Client menutup koneksi (status 499), tetapi server tetap mengerjakan request itu. CPU tetap ±1 core, sedangkan CPU per request sukses naik dari ±8,3 ms ke 13,4 ms. Ini bentuk *goodput collapse* yang sejalan dengan mekanisme amplifikasi pada *metastable failure*, yaitu *timeout* dan kerja sia-sia (Huang et al., 2022). Kesamaan mekanisme ini **belum** kami uji lebih jauh.
3. **Tidak ada degradasi panjang.** Timeout membuang backlog, sehingga sistem pulih 14 s setelah burst berakhir. Harganya, hampir setengah request dalam run ini gagal.

**Sinyal mana yang bereaksi paling awal** (detik setelah burst dimulai):

| Sinyal | 2.000 worker |
|---|---:|
| p95 client > 100 ms | 1 s |
| Koneksi aktif nginx naik > 100 | **3 s** (≈ satu interval scrape 5 s) |
| Throttle ratio > 5% | 6 s |
| RPS ingress > 150 (`rate[20s]`) | 18 s |

**Kesimpulan uji ini:**
- **K1 terkonfirmasi.** Sinyal RPS ingress hanya bermakna jika beban yang ditawarkan benar-benar sampai ke ingress.
- **Letak antrean menentukan bentuk kerugian.** Antrean di client tanpa timeout menimbulkan degradasi panjang dengan sedikit error (§2.1). Antrean di server dengan timeout menimbulkan pemulihan cepat tetapi banyak error dan kerja terbuang. Keduanya berasal dari akar yang sama, yaitu beban > kapasitas tanpa tambahan kapasitas.
- **Koneksi aktif (*concurrency*) adalah sinyal tercepat** dalam run ini, lebih cepat daripada RPS dengan jendela 20 s.
- **Keterbatasan:** hanya 1 run; belum ada replikasi.

---

## 3. Fenomena 3 (terbuka) — Kapasitas saat overload tidak stabil

![Fenomena 3](analisis/output-bagian2/fenomena-3-kapasitas.png)

### 3.1 Apa yang terjadi?

Semua run yang jenuh memakai CPU sama-sama ±0,94–0,98 core, tetapi throughput-nya berbeda jauh (`kapasitas-overload.csv`, rata-rata pada fase jenuh):

| Kelompok | Run | Throughput saat jenuh | CPU per request |
|---|---|---:|---:|
| Sehat (constant 100 RPS) | 5 run | 100 RPS | 7,70–7,89 ms |
| Jenuh, kapasitas normal | 8 run | 113–120 RPS | 8,09–8,60 ms |
| **Jenuh, kapasitas rendah** | v1 ramp r2, v1 burst r2, v1 constant r3, v2 ramp r3, v2 burst r3 | **91–108 RPS** | **9,0–10,3 ms** |

- **Apa yang terjadi:** saat overload, core yang sama menghasilkan lebih sedikit request. Biaya per request naik ±4–11% pada run normal (8,09–8,60 ms) dan ±15–32% pada run lemah (9,0–10,3 ms), dibanding ±7,8 ms pada kondisi sehat.
- **Paling mencolok:** v1 constant r3 jenuh pada 100 RPS selama 300 s, padahal 5 replikasi lain sehat pada beban yang sama. Ini pola dua keadaan yang mirip *metastable failure* (Bronson et al., 2021): sistem bisa "terjebak" dalam keadaan buruk pada beban yang biasanya masih sanggup ia layani. Studi lanjutan menemukan 22 kegagalan semacam ini di 11 organisasi, sebagian dipicu lonjakan beban (Huang et al., 2022). Namun, kesamaan pola **belum** membuktikan mekanismenya sama.

### 3.2 Pada kondisi apa?

- Hanya muncul **saat sistem jenuh** (beban ≥ kapasitas). Pada 5 run constant 100 RPS yang sehat, biaya per request stabil 7,70–7,89 ms.
- Muncul pada 5 dari 13 run jenuh, tersebar di ketiga profil (ramp, burst, constant) dan di kedua kampanye (v1 dan v2). Jadi fenomena ini tidak terikat pada satu profil beban atau satu kampanye.
- Konfigurasi, image, dan beban yang ditawarkan sama di semua run. Pemicunya belum diketahui.

### 3.3 Metrik yang menunjukkan fenomena

`success` (throughput saat jenuh), `cpu_usage_45s` (CPU tetap ±1 core), CPU per request = CPU (ms/s) ÷ throughput (kolom `cpu_ms_per_req`), serta `psi_waiting` sebagai pembeda yang dicoba (belum berhasil membedakan).

### 3.4 Penjelasan sementara

- **Yang sudah dikesampingkan** (lihat Bagian 1 §6.4): penempatan pod, beban host (CPU 6–9,5%, *steal* 0), restart, dan container lain.
- **Status: hipotesis.** Dugaan mekanismenya adalah ratusan thread server berebut kuota CFS dan GIL Python, ditambah *overhead* *context switch* saat throttling. Ini belum dibuktikan. PSI CPU *waiting* (`psi_waiting`) sama tingginya (±0,09–0,12) di run normal dan lemah, sehingga belum bisa membedakan keduanya.

---

## 4. Mengapa penting dalam konteks *cloud computing*?

1. **Kapasitas di cloud adalah konfigurasi, bukan sifat bawaan.** Limit CPU 500m per pod menetapkan "dinding" di ±120 RPS. Fenomena 1 menunjukkan dinding itu **tajam**: tambahan beban 10% di dekat dinding melipatgandakan latency puluhan kali. Akibatnya, *right-sizing* dan *overprovisioning* adalah tawar-menawar langsung antara biaya dan SLO. Dampaknya terasa di *tail latency* (p95/p99), yang menentukan pengalaman pengguna di layanan skala besar (Dean & Barroso, 2013).
2. **Utilisasi rata-rata adalah sinyal yang terlambat dan kasar.** *Horizontal Pod Autoscaler* (HPA) Kubernetes menghitung replika dari rasio metrik saat ini terhadap target, dengan *control loop* tiap 15 s secara default, dan utilisasi CPU dihitung relatif terhadap *request* pod (The Kubernetes Authors, n.d.). Studi HPA menunjukkan *scale-up* pertama berbasis metrik CPU terjadi ±50 s setelah beban naik, dengan periode *scraping* metrics-server 60 s, dan lebih lambat daripada HPA berbasis *custom metric* (Nguyen et al., 2020). Jika metrik CPU sendiri baru bereaksi ±24 s (§1.3), lalu ditambah waktu *scheduling* dan *startup* pod baru, kapasitas tambahan datang **setelah** degradasi berjalan. Pada burst 120 s, kapasitas yang datang terlambat ±1 menit hanya bisa menolong separuh burst.
3. **Kerusakan akibat burst lebih lama daripada burst-nya.** Degradasi 2,5–3,2× durasi burst berarti bahwa:
   - SLO dilanggar lebih lama daripada yang terlihat dari grafik beban;
   - CPU tetap tinggi 3–5 menit setelah beban yang ditawarkan turun. Ini mencerminkan kerja nyata (menguras backlog), sehingga *scale-up* pada fase itu justru mempercepat pemulihan. Yang perlu diwaspadai adalah *scale-down*: autoscaler yang menilai dari beban masuk saja bisa mengurangi pod sebelum backlog habis;
   - bila antrean berada di server dan client memasang timeout, backlog berubah menjadi **kerja terbuang**: pada uji §2.5, 71% request gagal saat burst dan throughput sukses turun 38%, padahal CPU tetap penuh. Dalam model bayar-per-pemakaian, resource itu tetap dibayar walaupun hasilnya tidak dipakai.
4. **Observabilitas menentukan kesimpulan.** Dua alat ukur yang "benar" (p95 loadgen dan CPU Prometheus) sama-sama meremehkan dampak burst, satu karena *coordinated omission* dan satu karena jendela rata-rata. Keputusan operasional (alert, autoscaling, laporan SLA) yang dibangun di atas metrik ini akan bias. Pilihan model beban juga berpengaruh: generator *open-loop* seperti di sini memperlihatkan efek burst yang tidak akan terlihat pada generator *closed-loop* (Schroeder et al., 2006).
5. **Ketidakstabilan saat overload (fenomena 3) membuat kapasitas sulit diprediksi.** Perencanaan kapasitas biasanya mengasumsikan throughput maksimum yang tetap. Data menunjukkan kapasitas efektif bisa turun ±20% tepat pada saat paling dibutuhkan.

---

## 5. Ancaman validitas

| Ancaman | Dampak | Mitigasi / status |
|---|---|---|
| Latency loadgen tidak termasuk waktu antre (*coordinated omission*) | p95 saat overload diremehkan | Ditambah estimasi waktu tunggu FIFO (§0); resolusi 1 s, mengasumsikan urutan FIFO |
| Antrean ada di client, bukan di server | Besaran waktu tunggu spesifik untuk setup ini; RPS ingress tertahan di kapasitas | Diuji di §2.5 (2.000 worker, n = 1): bentuk kerugian berubah (error dan kerja terbuang, bukan degradasi panjang) |
| Pergeseran −24 s pada kurva ramp adalah estimasi | Nilai CPU per bin beban bisa bergeser ±1 bin (±5 RPS) | Lag diukur empiris dari respons langkah 6 burst (23–25 s); tabel lead time memakai waktu mentah tanpa pergeseran |
| Satu jenis aplikasi (cpu-bound) dan satu konfigurasi (2 pod × 500m) | Generalisasi terbatas | Arsitektur lain (mis. `stateless-api`) dan variasi limit/replika bisa ditambahkan di Bagian 3/evaluasi |
| 6 replikasi, urutan run tidak diacak | Fenomena 3 belum bisa dipisahkan dari efek urutan | Diakui sebagai hipotesis |
| kind di satu mesin (WSL2) | Semua node berbagi CPU fisik | Host hanya terpakai 6–9,5%, *steal* 0 (Bagian 1) |

---

## 6. Jembatan ke Bagian 3 (bahan diskusi, belum keputusan)

Rantai yang sudah terbukti oleh data:

```
Workload burst 2× kapasitas
  → Resource: CPU mencapai limit, throttling, backlog menumpuk
     (metrik CPU baru terlihat jenuh ±24 s kemudian)
  → Performance: latency rusak dalam 1 s, dan rusaknya bertahan 2,5–3,2× durasi burst (5 run; > 3,5× pada 1 run)
```

Kandidat arah *research problem*, dari fenomena utama (2):

| Arah | Pertanyaan awal | Hubungan dengan data |
|---|---|---|
| **Autoscaling proaktif / deteksi burst dini** | Sinyal apa (throttling, laju pertumbuhan backlog, RPS ingress) yang paling cepat mendeteksi burst, dan berapa lama degradasi bisa dipangkas jika *scale-up* dipicu oleh sinyal itu dibanding oleh utilisasi CPU? | Throttling bereaksi 6–12 s, CPU 23–46 s (§1.3); koneksi aktif 3 s dan RPS ingress 18 s bila beban penuh sampai ke server (§2.5) |
| **Admission control / load shedding** | Berapa banyak request yang harus ditolak saat burst agar sistem pulih segera setelah burst berakhir, dan apa *trade-off*-nya terhadap tingkat gagal? | Waktu pulih ≈ backlog ÷ (kapasitas − beban dasar) (§2.1) |
| **Observability untuk SLO** | Bagaimana mengukur latency yang benar-benar dialami pengguna di bawah burst tanpa *coordinated omission*? | p95 loadgen ≤ 5 s vs waktu tunggu 68–104 s (§2.2) |

Arah yang dipilih untuk Bagian 3 adalah **autoscaling proaktif / deteksi burst dini** (lihat `BAGIAN-3-research-problem.md`). Pilihan ini tetap perlu dikonfirmasi bersama anggota kelompok.

---

## Daftar Pustaka

Bronson, N., Aghayev, A., Charapko, A., & Zhu, T. (2021). Metastable failures in distributed systems. In *Proceedings of the Workshop on Hot Topics in Operating Systems (HotOS '21)* (pp. 221–227). Association for Computing Machinery. https://doi.org/10.1145/3458336.3465286

Chiluk, D. (2019). *sched/fair: Fix low cpu usage with high throttling by removing expiration of cpu-local slices* (Commit de53fd7aedb1) [Kode sumber]. Linux kernel. https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/commit/?id=de53fd7aedb100f03e5d2231cfce0e4993282425

Dean, J., & Barroso, L. A. (2013). The tail at scale. *Communications of the ACM, 56*(2), 74–80. https://doi.org/10.1145/2408776.2408794

Huang, L., Magnusson, M., Muralikrishna, A. B., Estyak, S., Isaacs, R., Aghayev, A., Zhu, T., & Charapko, A. (2022). Metastable failures in the wild. In *16th USENIX Symposium on Operating Systems Design and Implementation (OSDI 22)* (pp. 73–90). USENIX Association. https://www.usenix.org/conference/osdi22/presentation/huang-lexiang

Linux Kernel Documentation. (n.d.). *CFS bandwidth control*. Diakses 16 Oktober 2026, dari https://docs.kernel.org/scheduler/sched-bwc.html

Little, J. D. C. (1961). A proof for the queuing formula: L = λW. *Operations Research, 9*(3), 383–387. https://doi.org/10.1287/opre.9.3.383

Nguyen, T.-T., Yeom, Y.-J., Kim, T., Park, D.-H., & Kim, S. (2020). Horizontal pod autoscaling in Kubernetes for elastic container orchestration. *Sensors, 20*(16), Article 4621. https://doi.org/10.3390/s20164621

Schroeder, B., Wierman, A., & Harchol-Balter, M. (2006). Open versus closed: A cautionary tale. In *3rd Symposium on Networked Systems Design & Implementation (NSDI 06)*. USENIX Association. https://www.usenix.org/conference/nsdi-06/open-versus-closed-cautionary-tale

Tene, G. (2013). *How NOT to measure latency* [Presentasi konferensi]. QCon London 2013. https://qconlondon.com/london-2013/qconlondon.com/london-2013/presentation/How%20NOT%20to%20Measure%20Latency.html

The Kubernetes Authors. (n.d.). *Horizontal Pod Autoscaling*. Kubernetes Documentation. Diakses 16 Oktober 2026, dari https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/

Wang, Z., Li, P., Liang, C.-J. M., Wu, F., & Yan, F. Y. (2024). Autothrottle: A practical bi-level approach to resource management for SLO-targeted microservices. In *21st USENIX Symposium on Networked Systems Design and Implementation (NSDI 24)* (pp. 149–165). USENIX Association. https://www.usenix.org/conference/nsdi24/presentation/wang-zibo

---

## Lampiran berkas (`hasil/analisis/output-bagian2/`)

| Berkas | Isi |
|---|---|
| `fenomena-1-ramp.png` | 4 panel vs beban: throughput, CPU + throttling, p95, serta p95 vs utilisasi CPU |
| `fenomena-2-burst.png` | 4 panel vs waktu: throughput, backlog, CPU, p95 + waktu tunggu FIFO |
| `fenomena-3-kapasitas.png` | Throughput vs CPU saat jenuh, per run |
| `jeda-metrik.csv` | Waktu reaksi tiap metrik terhadap lonjakan beban |
| `ramp-sinyal.csv` | Waktu tiap sinyal melewati ambang vs knee (kolom `_lead_s` positif = mendahului knee) |
| `ramp-kurva.csv` | Nilai per bin 5 RPS untuk tiap ramp |
| `burst-amplifikasi.csv` | Backlog, waktu pulih, amplifikasi, CPU setelah burst, waktu tunggu FIFO |
| `kapasitas-overload.csv` | Throughput, CPU, CPU/request, % gagal, RPS ingress, PSI per run |
| `ringkasan-cetak.txt` | Keluaran teks skrip |
| `../output-uji-k1/uji-k1.csv`, `uji-k1.png` | Uji sensitivitas pool loadgen (§2.5) |
