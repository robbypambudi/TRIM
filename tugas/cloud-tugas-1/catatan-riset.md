# Catatan Riset — Tugas 1 (Bagian 2–3: autoscaling proaktif terhadap burst)

> Ditelusuri 16 Okt 2026. Setiap DOI dicek ke Crossref (`api.crossref.org/works/<doi>`): judul, penulis, volume, dan halaman cocok. Dokumentasi resmi dibuka langsung.
> **Tingkat verifikasi:** ✅ isi dibaca langsung (halaman resmi atau teks lengkap) · ◐ hanya abstrak atau metadata yang dicek · ⚠ *preprint*/sumber sekunder, **jangan dijadikan dasar klaim utama**.

## A. Fakta teknis yang dipakai sebagai asumsi

| # | Asumsi di laporan | Status | Bukti (kutipan/ringkasan) | Sumber |
|---|---|---|---|---|
| A1 | HPA mengevaluasi metrik tiap 15 s | ✅ valid | "the default interval is 15 seconds" (`--horizontal-pod-autoscaler-sync-period`) | Kubernetes HPA docs |
| A2 | Rumus HPA `ceil[current × current/desired]`, toleransi 10% | ✅ valid | "within a configurable tolerance, 0.1 by default" | Kubernetes HPA docs |
| A3 | Utilisasi CPU HPA dihitung terhadap *request* | ✅ valid | "the controller calculates the utilization value as a percentage of the equivalent resource request" | Kubernetes HPA docs |
| A4 | *Scale-up* tanpa jendela stabilisasi; *scale-down* 300 s | ✅ valid | scale-up: maks. 100% atau 4 pod per 15 s; scale-down stabilization 300 s | Kubernetes HPA docs |
| A5 | HPA berbasis CPU butuh metrics-server | ✅ valid | metrik resource dari `metrics.k8s.io`, "generally provided by metrics-server" | Kubernetes HPA docs |
| A6 | metrics-server mengumpulkan metrik tiap 15 s | ✅ valid (versi sekarang) | README: "collecting metrics every 15 seconds". Catatan: Nguyen et al. (2020) memakai *scraping period* 60 s (default saat itu) | metrics-server README; Nguyen et al. (2020) |
| A7 | HPA mengabaikan CPU pod yang baru siap selama jangka tertentu | ✅ valid | `--horizontal-pod-autoscaler-initial-readiness-delay` 30 s; `cpu-initialization-period` 5 menit | Kubernetes HPA docs |
| A8 | Pod *start* ≤ 5 s | ✅ valid, **dengan batasan** | SLO upstream: p99 ≤ 5 s *per cluster-day*, **di luar** waktu *pull image* dan init container, sampai container "started" (belum tentu siap melayani) | Kubernetes SIG Scalability SLO |
| A9 | Periode CFS 100 ms; throttling = kuota periode habis | ✅ valid | `cpu.cfs_period_us=100ms`; `nr_throttled` = "Number of times the group has been throttled" | Kernel docs sched-bwc |
| A10 | Throttling pada utilisasi rata-rata rendah **bukan** karena bug kernel lama | ✅ valid | Bug "low cpu usage with high throttling" diperbaiki commit de53fd7aedb1 (Linux 5.4, backport 4.19). Kernel yang dipakai 6.18 | Chiluk (2019), git.kernel.org (HTTP 200); LKML |
| A11 | Throttle ratio berkorelasi dengan latency lebih kuat daripada utilisasi CPU | ✅ didukung literatur | Autothrottle: throttles menunjukkan "a higher correlation than CPU utilization" (§5.3) | Wang et al. (2024) |
| A12 | Jeda metrik CPU Prometheus ±24 s | ✅ **hasil ukur sendiri** (6 respons langkah) | Penyebab (`rate[45s]` + interval housekeeping cAdvisor ±10–15 s) **dugaan**; interval cAdvisor hanya didukung sumber sekunder, jadi tidak dikutip sebagai fakta | `jeda-metrik.csv` |
| A13 | Kapasitas bertambah linear dengan jumlah pod | ⚠ **belum diuji** | Asumsi model §2 Bagian 3; wajib diverifikasi di evaluasi (ingress & host bukan *bottleneck*) | — |
| A14 | HPA-CPU butuh ±60 s untuk menambah kapasitas | ⚠ **perkiraan** | Komponen: jeda metrik + 15 s + start pod. Nguyen et al. (2020) mengamati *scale-up* pertama ±50 s setelah beban naik (scraping 60 s). Harus diukur di environment ini | Nguyen et al. (2020) |

## B. Peta literatur

| Kelompok | Sumber | Inti | Relevansi |
|---|---|---|---|
| Survei autoscaling | Lorido-Botran et al. (2014) ◐ | 5 kelas teknik: aturan ambang, teori kontrol, RL, teori antrean, *time series* | Kerangka reaktif vs proaktif |
| | Qu et al. (2018) ◐ | Taksonomi autoscaler aplikasi web | idem |
| | Straesser et al. (2022) ◐ | Ada "significant gap" antara autoscaler riset dan yang dipakai di produksi; 6 tantangan produksi | Alasan memilih mekanisme sederhana dan standar (HPA) |
| Proaktif / prediktif | Bauer et al. (2019), Chameleon ◐ | Hybrid: beberapa metode prediktif + *reactive fallback* | Pembanding konsep: prediksi saja tidak cukup |
| | Ju et al. (2021), PPA ◐ | Forecast beban → scale pod di Kubernetes; lebih baik dari autoscaler default | Proaktif berbasis prediksi di Kubernetes |
| | Meng et al. (2026), BASE ◐ | Deteksi burst berbasis prediksi; saat burst, sengaja *overestimate* | Prior art terdekat untuk "burst-aware" |
| | Rzadca et al. (2020), Autopilot ◐ | Autoscaling skala Google berbasis riwayat | Konteks produksi |
| Antrean & kapasitas | Gandhi et al. (2012), AutoScale ◐ | Manajemen kapasitas dinamis yang robust | Dasar teori: scaling dengan *setup time* |
| | Harchol-Balter (2013) (buku) ◐ | Teori antrean untuk sistem komputer | Dasar knee utilisasi–latency |
| | Little (1961) ◐ | L = λW | Validasi in-flight vs latency |
| Sinyal pemicu | Nguyen et al. (2020) ✅ | HPA dengan *Prometheus Custom Metrics* bereaksi lebih cepat dan menambah replika lebih banyak daripada *Resource Metrics*, tetapi menghasilkan lebih banyak request gagal tanpa *readiness probe*; metrik HTTP request saja menghasilkan ±½ kegagalan dibanding request + CPU | **Prior art langsung** untuk "RPS vs CPU sebagai pemicu HPA" |
| | Wang et al. (2024), Autothrottle ✅ | Throttle ratio sebagai target performa per layanan; **skala vertikal** (kuota CFS), kontrol tiap ±1 s | **Prior art langsung** untuk throttle sebagai sinyal |
| | Knative KPA docs ✅ | *Stable window* 60 s + *panic window* 10% (6 s); *panic* jika trafik ≥ 200% kapasitas replika; metrik concurrency/RPS | **Prior art produksi** untuk deteksi burst cepat berbasis request |
| | Qiu et al. (2020) FIRM; Zhang et al. (2021) Sinan ◐ | Manajemen resource berbasis ML untuk SLO microservices | Pendekatan yang lebih berat (ML); di luar cakupan |
| Pengukuran | Schroeder et al. (2006) ◐ | Model *open* vs *closed* memberi perilaku sangat berbeda | Membenarkan loadgen *open-loop* untuk burst |
| | Tene (2013) ◐ (presentasi) | *Coordinated omission* | Koreksi p95 loadgen |
| | Dean & Barroso (2013) ◐ | Pentingnya *tail latency* di sistem skala besar | Alasan memakai p95 |
| Kegagalan saat overload | Bronson et al. (2021) ◐; Huang et al. (2022) ◐ | *Metastable failure*; 22 kasus di 11 organisasi (halaman USENIX). Angka "±35% dipicu lonjakan beban" hanya dari slide presentasi, **tidak** dikutip di laporan | Konteks fenomena 3 |
| Preprint (⚠ tidak dikutip di laporan) | Mis. arXiv 2604.19705, 2608.18390, 2507.05653 | Klaim prediktif > HPA saat spike | Hanya sebagai indikasi tren |

## C. Implikasi terhadap klaim di laporan
1. **"Pakai RPS/throttle sebagai pemicu" bukan ide baru.** Nguyen et al. (2020) sudah membandingkan metrik custom vs resource untuk HPA, Knative sudah punya *panic mode* berbasis request, dan Autothrottle sudah memakai throttle ratio (untuk skala vertikal). Kontribusi tugas ini harus dibingkai sebagai **karakterisasi empiris dan evaluasi terkontrol** di environment rm77, bukan mekanisme baru.
2. **Celah yang masih bisa diklaim (dengan hati-hati):** dari penelusuran terbatas ini, belum ditemukan studi yang (a) mengukur jeda tiap sinyal Kubernetes/Prometheus dengan respons langkah, (b) mengaitkan jeda deteksi dengan amplifikasi degradasi lewat model backlog, dan (c) membandingkan CPU vs RPS vs throttle untuk *horizontal* scaling pada burst *open-loop* dengan koreksi *coordinated omission*. **Ini bukan bukti bahwa studi seperti itu tidak ada**; perlu dicek di ACM DL/IEEE Xplore/Google Scholar sebelum presentasi.
3. **Baseline wajib ditambah:** HPA dengan metrik RPS (sudah ada), dan sebaiknya Knative-style *panic window* (bisa ditiru dengan HPA `behavior` + jendela rate pendek).
4. **Validitas sinyal kedatangan bergantung pada letak antrean** (uji K1, Bagian 2 §2.5): dengan pool loadgen 256, RPS ingress tertahan di kapasitas (±117 RPS); dengan 2.000 worker, ingress melihat 250 RPS dan koneksi aktif bereaksi dalam 3 s. Ini temuan sendiri (n = 1), bukan dari literatur.

## D. Catatan format pustaka (16 Okt 2026)
- Nomor artikel ACM: Gandhi et al. (2012) = *Article 14* (format referensi ACM di makalahnya). Qu et al. (2018), Rzadca et al. (2020), dan Ju et al. (2021): ACM DL menolak akses otomatis (HTTP 403), Crossref/OpenAlex hanya memberi halaman (1–33, 1–16, 1–8). Halaman dipakai; **cek nomor artikel di ACM DL secara manual** bila ingin format APA yang ketat.
- Review `pemeriksa` 16 Okt 2026: 13 DOI lulus Crossref; klaim Nguyen, Autothrottle, Knative, sched-bwc, Huang dicek ke sumber asli dan didukung.

## E. Studi literatur tambahan (19 Okt 2026)
Metadata semua sumber dicek ke Crossref (DOI cocok: judul, penulis, halaman). Tingkat verifikasi mengikuti legenda di atas.

| Sumber | Verifikasi | Isi yang dikutip | Dipakai di |
|---|---|---|---|
| Urgaonkar et al. (2008), TAAS 3(1) | ◐ abstrak | gabungan metode prediktif + reaktif untuk skala waktu panjang/pendek; uji *flash crowd* yang menggandakan beban | LAPORAN-BAGIAN-3 §7.1 |
| Mi et al. (2009), ICAC | ◐ abstrak | burst umum dan merusak kinerja; benchmark tidak menyediakan cara menyuntikkan burst | §7.2 |
| Baarzi & Kesidis (2021), SHOWAR, SoCC | ◐ abstrak + kutipan teks | autoscaling horizontal memakai eBPF *run queue latency*; p99 membaik ±20% | §7.3 |
| Ghosh et al. (2024), SurgeGuard, SC24 | ◐ abstrak | mekanisme yang ada terlambat mendeteksi pelanggaran QoS saat lonjakan | §7.3 |
| Marković et al. (2026), Electronics 15(11) 2336 | ✅ abstrak lengkap | latency ingress NGINX → Prometheus → adapter → HPA; **simulasi Python**; scaling pertama ±12–15 s vs ±90 s (CPU); pengujian di cluster nyata = pekerjaan lanjutan | §7.3, §7.5 (prior art terdekat) |
| Zhou et al. (2018), DAGOR, SoCC | ◐ abstrak | *overload control* / load shedding di WeChat | §7.4 |
| Nguyen et al. (2020) — detail tambahan | ✅ teks lengkap (PMC) | beban uji: ±1.800 req/s selama 100 s lalu ±600 req/s (bukan lonjakan dari rendah); metrik custom `rate(http_requests_total[1m])`; request 100m/limit 200m | §7.3 |

**Tidak dikutip (alasan):** preprint arXiv 2026 (2608.18390, 2604.19705, 2609.20874, 2606.20575) karena belum ditinjau sejawat; angka jeda pipeline metrik HPA/KEDA dari blog vendor (ScaleOps, Kedify, DEV) karena tanpa metodologi dan saling bertentangan; Breakwater (OSDI 20) karena nomor halaman belum terverifikasi; Augustyn et al. (2024) karena membahas batas `maxReplicas`, bukan sinyal pemicu.

**Implikasi:** celah §C butir 2 makin kuat. Tidak ditemukan pengukuran peer-reviewed atas jeda sinyal di pipeline metrik Kubernetes; karya terdekat (Marković et al., 2026) baru simulasi. Pengecekan di IEEE Xplore/ACM DL secara manual tetap disarankan.

## F. Pemilihan sinyal pemicu berbasis data (19 Okt 2026, ide dari disertasi Ming Chen)
Metadata dicek ke Crossref; isi dicek seperti tertera.

| Sumber | Verifikasi | Isi yang dikutip | Catatan |
|---|---|---|---|
| Chen (2025), disertasi Univ. Melbourne | ✅ teks lengkap (PDF CLOUDS Lab), dibaca Bab 1, 2.5, 3.4, 3.6.5, 6.6 | RQ: prediksi multi-resource, emulasi dinamika, penjadwalan sadar trafik, scaling 2 skala waktu (AdaScale: loop autoscaling stabil + loop *placement* reaktif cepat; dibandingkan dengan HPA dan NetMARKS). Gap 1: HPA reaktif tertinggal; akurasi prediksi turun pada trafik bursty. Tantangan terbuka C2: *telemetry-to-control* | loop cepat AdaScale untuk **placement**, bukan scaling; jangan disalahkutip |
| Chen et al. (2023), EN-Beats, IEEE CLOUD, pp. 144–154 | ✅ dari Bab 3 disertasi | RCorrPolicy (Algoritma 3.1): korelasi Spearman antarmetrik **pada waktu yang sama**, ambang T; dipakai memilih masukan prediksi (data Bitbrains). Ablasi: NRMSE salah satu model 16% → 9,2% | tidak ada jeda waktu; bukan pemicu scaling |
| Thalheim et al. (2017), Sieve, Middleware, pp. 14–27 | ✅ teks lengkap (arXiv 1709.06686) | k-Shape clustering + Granger causality dengan jeda; autoscaling ShareLaTeX: metrik terpilih `http-requests_Project_id_GET_mean`; Tabel 4 CPU vs Sieve: pelanggaran SLA 188 → 70, aksi scaling 32 → 21, rata-rata CPU per komponen 5,98 → 9,26; SLA p90 < 1.000 ms | bukti terkuat bahwa metrik request yang dipilih dari data mengalahkan CPU |
| Casalicchio (2019), Cluster Computing 22(3) | ◐ abstrak | memilih ukuran performa terbaik untuk memicu autoscaling aplikasi CPU-intensive; ukuran relatif vs absolut bisa sangat berbeda | angka 0,5–0,66× dari versi workshop 2017 hanya terlihat di cuplikan pencarian, **tidak dikutip** |
| Taherizadeh & Stankovski (2019), Computer Journal 62(2) | ◐ abstrak | ambang dinamis + metrik infrastruktur dan aplikasi; lebih baik dari 7 metode termasuk HPA | — |

**Implikasi untuk RQ1:** pilih sinyal dengan 3 kriteria: (1) korelasi Spearman dengan latency/backlog, (2) *lead time* (korelasi berjeda atau respons langkah), (3) tidak mentok di atas kapasitas. Korelasi tanpa jeda saja menyesatkan: di data ramp, CPU berkorelasi tinggi dengan p95 tetapi tertinggal 20–32 s. Analisis ini bisa dikerjakan dari 18 run yang sudah ada (+ 1 run 2.000 worker untuk koneksi aktif).

## G. Apakah "War KRS" unik? (19 Okt 2026)
| Sumber | Verifikasi | Isi | Implikasi |
|---|---|---|---|
| Nguyen Huu, V. L., & Bui, M. Q. (2025). A service-oriented microservice framework for university course registration system. *Procedia Computer Science, 269*, 1249–1258. https://doi.org/10.1016/j.procs.2025.09.066 | ✅ abstrak (OpenAlex) | KRS dipecah jadi service finding/enrolling/scheduling/authenticating, Docker Swarm + Kong API gateway + Prometheus/Grafana; "stable under high concurrency" dibanding monolit | **KRS sebagai microservice sudah pernah dibuat** dengan stack serupa. Tidak terlihat (dari abstrak) studi lock, koordinasi lintas service, atau perpindahan bottleneck |
| Dokumentasi vendor/blog flash sale (Alibaba PolarDB "Hotspot updates", HackerNoon, Hello Interview–Shopify) | ◐ sumber praktisi | *Hot row* pada stok, `SELECT … FOR UPDATE` vs `UPDATE … WHERE stok > 0`, retry storm, Redis gate | Varian V1/V2 (lock satu kuota) **identik dengan masalah flash sale yang sudah umum** → tidak cukup unik |
| Jurnal Indonesia (SIAK Undiksha + Kubernetes HA; SIAKAD UHO) | ◐ cuplikan | Lonjakan akses saat KRS membebani server tunggal | Masalah KRS umum dibahas dari sisi infrastruktur, bukan koordinasi antar-service |

**Kesimpulan:** domain KRS saja tidak unik. Keunikan harus datang dari sifat koordinasi khas KRS: (1) validasi lintas service (kuota, bentrok jadwal, prasyarat, batas SKS) untuk satu keputusan; (2) pengajuan paket beberapa kelas sekaligus yang saling membatasi → banyak *hot row* dikunci dalam satu transaksi (risiko *deadlock*, urutan lock); (3) *add/drop* dan *waitlist* → beban yang bergantung antar-pengguna (kursi yang dilepas memicu promosi orang lain).

## H. Kasus rekapitulasi suara berjenjang (19 Okt 2026)
| Sumber | Verifikasi | Isi | Dipakai untuk |
|---|---|---|---|
| O'Neil, P. E. (1986). The escrow transactional method. *ACM TODS, 11*(4), 405–430. https://doi.org/10.1145/7239.7265 | ✅ Crossref; ◐ isi dari cuplikan | metode transaksi untuk *aggregate field* yang menjadi *hot spot*: perubahan inkremental tanpa saling blokir | dasar varian agregasi tertunda/inkremental |
| Narula, N., Cutler, C., Kohler, E., & Morris, R. (2014). Phase reconciliation for contended in-memory transactions. *OSDI 14*, 511–524. https://www.usenix.org/conference/osdi14/technical-sessions/presentation/narula | ◐ halaman USENIX + cuplikan | record yang diperebutkan dipecah per core (fase *split*) lalu digabung (rekonsiliasi), hanya untuk operasi komutatif; throughput hingga 38× pada microbenchmark, dengan latency lebih tinggi untuk sebagian transaksi | dasar varian *sharded counter* |
| Berita & skripsi tentang Sirekap 2024 (NU Online, UGM, Unisri, Undip, Unsoed) | ◐ sumber sekunder | keluhan login/unggah lambat, beban server tinggi | motivasi saja; **jangan kutip angka trafik atau klaim penyebab** |
| Pola *sharded counter* (blog/skill system design), paten voting real-time | ◐ praktisi/paten | hot counter → pecah per shard, cache di memori | konteks, tidak dikutip sebagai bukti |

**Kesimpulan penelusuran:** belum ditemukan benchmark microservice atau studi performa peer-reviewed untuk rekapitulasi suara berjenjang. Masalah *hot aggregate* sendiri klasik di basis data (O'Neil 1986; Narula et al. 2014), jadi kebaruan kasus = menerapkannya pada microservice berjenjang + burst + pilihan scaling, bukan masalah hot counter itu sendiri.
