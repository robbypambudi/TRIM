# Bagian 3 — Research Problem: Autoscaling Proaktif terhadap Workload Burst

> **Status dokumen (16 Okt 2026, revisi 3 setelah review `pemeriksa` dan uji K1): DRAF untuk didiskusikan dengan anggota kelompok.**
> Arah dipilih pengguna: **autoscaling proaktif**. Bukti empiris berasal dari `BAGIAN-2-fenomena.md` (termasuk uji sensitivitas §2.5) dan `hasil/analisis/output-bagian2/`. Setiap asumsi teknis dan sumber diverifikasi di `catatan-riset.md`.
> Penanda: *(model)* = keluaran model simulasi `hasil/analisis/bagian3_model.py`, **bukan hasil ukur** · *(asumsi)* = belum diuji, wajib diverifikasi di evaluasi.
> Istilah asing mengikuti glosarium di `BAGIAN-2-fenomena.md`.

## 1. Dari observasi ke masalah

| Langkah | Bukti | Sumber |
|---|---|---|
| **Experiment** | Burst 30 → 250 → 30 RPS selama 120 s ke `cpu-bound` (2 pod × limit 500m, tanpa autoscaling): 6 replikasi dengan pool loadgen 256, ditambah 1 uji dengan 2.000 worker | Bagian 1; Bagian 2 §2.5 |
| **Measurement** | Latency rusak (p95 > 100 ms) **1 s** setelah burst dimulai. Metrik CPU Prometheus baru mencapai 50% kenaikannya setelah **23–25 s** dan 90% setelah **34–46 s**. Throttle ratio > 5% setelah 6–12 s. Bila beban penuh sampai ke server: koneksi aktif nginx naik setelah **3 s**, RPS ingress (`rate[20s]`) > 150 setelah 18 s | `jeda-metrik.csv`, `uji-k1.csv` |
| **Observation** | Antrean di client: burst 120 s menimbulkan degradasi **303–383 s** (2,5–3,2×, 5 run; > 3,5× pada 1 run). Antrean di server dengan timeout: pulih 14 s, tetapi **71% request gagal** saat burst dan throughput sukses turun 38% karena kerja terbuang (timeout dan kerja sia-sia juga tercatat sebagai mekanisme amplifikasi pada *metastable failure*; Huang et al., 2022) | `burst-amplifikasi.csv`, `uji-k1.csv` |
| **Problem** | Selama kapasitas tidak bertambah, kelebihan beban ±133 RPS menjadi backlog (degradasi panjang) atau kegagalan (kerja terbuang). Autoscaler yang menunggu sinyal terlambat membiarkan kerugian itu menumpuk | §2 |

## 2. Mengapa autoscaling reaktif berbasis CPU datang terlambat

Fakta HPA Kubernetes yang relevan (The Kubernetes Authors, n.d.):
- *control loop* berjalan tiap **15 s**;
- `desiredReplicas = ceil[currentReplicas × currentMetricValue / desiredMetricValue]`, dengan toleransi 10%;
- utilisasi CPU dihitung **terhadap *request***, bukan *limit*;
- *scale-up* tanpa jendela stabilisasi; setiap 15 s jumlah pod boleh naik +100% atau +4 pod, **mana yang lebih besar** (`selectPolicy: Max`). *Scale-down* memakai jendela stabilisasi 300 s;
- selama 30 s pertama setelah pod siap (`initial-readiness-delay`), sampel CPU pod itu diperlakukan khusus;
- metrik CPU berasal dari metrics-server, yang mengumpulkan metrik tiap 15 s (Kubernetes SIGs, n.d.).

Waktu dari awal burst sampai kapasitas baru melayani:

```
D  ≈  jeda sinyal          +  control loop HPA  +  start pod             +  siap melayani
      CPU: 23–46 s*           0–15 s               p99 ≤ 5 s**              readiness probe
      koneksi aktif: 3 s*
      RPS ingress: 18 s*
```
\* hasil ukur di Prometheus (Bagian 2 §1.3 dan §2.5). Jeda pipeline metrics-server yang dipakai HPA-CPU **harus diukur sendiri**.
\*\* SLO upstream Kubernetes: p99 per *cluster-day* ≤ 5 s, di luar waktu *pull image* dan init container, sampai container "started" (Kubernetes SIG Scalability, n.d.).

**Bukti pembanding dari literatur.** Nguyen et al. (2020) mengamati HPA berbasis *Resource Metrics* melakukan *scale-up* pertama ±50 s setelah beban naik (dengan *scraping period* metrics-server 60 s pada saat itu). HPA berbasis *Prometheus Custom Metrics* bereaksi lebih cepat dan menambah replika lebih banyak.

**Masalah tambahan: sinyal CPU tersaturasi.** Setelah *request* disamakan dengan *limit*, utilisasi CPU tidak bisa melebihi 100%. Saat burst, HPA-CPU dengan target 70% hanya melihat rasio 100/70 ≈ 1,43, sehingga jumlah pod naik **bertahap** (2 → 3 → 5 → 8). Setiap langkah menunggu sinyal baru. Nguyen et al. (2020) juga mencatat batas atas utilisasi akibat rasio *limit/request*. Sebaliknya, sinyal berbasis kedatangan (RPS atau koneksi) bisa langsung meminta jumlah pod yang dibutuhkan, **asalkan** beban yang ditawarkan benar-benar sampai ke ingress (Bagian 2 §2.5).

**Kondisi environment saat ini:**
- metrics-server **belum terpasang** di cluster kind (`v1beta1.metrics.k8s.io` tidak ada);
- `cpu-bound` memakai request 100m dan limit 500m. Pada 30 RPS tiap pod memakai ±0,115 core, yaitu ±115% *request*, sehingga HPA-CPU dengan target umum (mis. 70%) akan *scale-up* tanpa burst. Untuk perbandingan yang adil, *request* perlu disamakan dengan *limit*;
- dengan pool loadgen default 256, RPS ingress tertahan di kapasitas (±117 RPS). Evaluasi wajib memakai pool yang cukup besar; 2.000 worker sudah terbukti membuat ingress melihat 250 RPS.

### 2.1 Harga keterlambatan *(model)*

Model fluida per detik (`hasil/analisis/bagian3_model.py`, keluaran `output-bagian2/model-kebijakan-scaling.csv`) memodelkan:
- backlog = kedatangan − layanan;
- kapasitas = pod siap × μ;
- HPA dengan aturan di atas: evaluasi 15 s, target 70%, toleransi 10%, `selectPolicy: Max`, *scale-down* 300 s, maksimal 8 pod;
- pod melayani 10 s setelah keputusan;
- utilisasi CPU maksimal 100%.

Model ini mewakili kasus **antrean di client tanpa timeout** (Bagian 2 §2.1). Kasus antrean di server dengan timeout tidak dimodelkan.

**Validasi:** tanpa autoscaling, model memprediksi degradasi **304 s** (μ = 58,5 RPS/pod), sedangkan hasil ukur 303–316 s pada 4 run normal. Dengan μ = 45 RPS/pod, model memprediksi 440 s, sedangkan hasil ukur run lemah v2 r3 > 420 s.

| Kebijakan *(model)* | Jeda sinyal | Backlog puncak | Durasi degradasi | Rata-rata antre per request burst | Pod-detik (900 s) |
|---|---:|---:|---:|---:|---:|
| Tanpa autoscaling | — | 15.960 | 304 s | 81 s | 1.800 |
| HPA-CPU | 24 s | 6.437 | 97 s | 12 s | 4.095 |
| HPA-CPU | 45 s | 8.432 | 121 s | 19 s | 4.155 |
| HPA-RPS (beban penuh terlihat) | 5–12 s | 3.325 | **52 s** | **3 s** | 3.810 |
| *Kapasitas lemah μ = 45 RPS/pod:* | | | | | |
| Tanpa autoscaling | — | 19.200 | 440 s | 141 s | 1.800 |
| HPA-CPU | 24–45 s | 8.500–10.900 | 130–142 s | 22–31 s | 4.200–4.290 |
| HPA-RPS | 5–12 s | 4.000 | 74 s | 6 s | 4.200 |

**Yang bisa dipelajari dari model:**
1. HPA-CPU saja sudah memangkas degradasi dari ±300 s menjadi ±100–120 s. Pertanyaannya bukan "perlu autoscaling atau tidak", melainkan **sinyal mana yang dipakai**.
2. Pemicu RPS memangkas degradasi lagi ±45–57% dibanding HPA-CPU (52 s vs 97–121 s), dengan pod-detik yang **tidak lebih besar**. Penyebabnya adalah satu langkah besar ke 7 pod, bukan beberapa langkah kecil yang dipicu sinyal CPU tersaturasi.
3. Jeda sinyal 5 s dan 12 s menghasilkan angka yang **sama**, karena keputusan HPA terkuantisasi oleh *control loop* 15 s. Mempercepat sinyal di bawah 15 s tidak membantu tanpa memperpendek loop.

Batasan model: kapasitas diasumsikan linear dengan jumlah pod *(asumsi A13)*, tidak ada kerja terbuang, dan *startup* pod 10 s *(asumsi)*.

## 3. Posisi terhadap literatur (dan apa yang **bukan** kebaruan)

Survei membedakan autoscaling **reaktif** (aturan ambang pada metrik saat ini) dan **proaktif** (memperkirakan kebutuhan sebelum terjadi, mis. *time-series*, teori antrean, RL) (Lorido-Botran et al., 2014; Qu et al., 2018).

| Pendekatan | Contoh | Bedanya dengan tugas ini |
|---|---|---|
| Proaktif berbasis **prediksi beban** | Chameleon (Bauer et al., 2019); PPA di Kubernetes (Ju et al., 2021); Autopilot (Rzadca et al., 2020) | Mengandalkan pola historis. Burst mendadak sulit diprediksi, sehingga Chameleon pun memakai *reactive fallback* |
| Deteksi burst berbasis prediksi | BASE (Meng et al., 2026): memisahkan lonjakan yang dapat diprediksi dari burst tak pasti, lalu sengaja melebihkan alokasi saat burst | Memakai ensemble ML; tugas ini menguji sinyal sederhana yang tersedia di stack standar |
| **Pemicu berbasis request/concurrency**, bukan CPU | HPA + *custom metrics* Prometheus (Nguyen et al., 2020); Knative KPA dengan metrik concurrency/RPS dan *panic window* 6 s yang aktif bila trafik ≥ 200% kapasitas replika (Knative Authors, n.d.) | **Ide ini sudah ada dan sudah dipakai di produksi.** Tugas ini memakainya sebagai baseline yang kuat, bukan sebagai kebaruan |
| **Throttle ratio** sebagai sinyal | Autothrottle (Wang et al., 2024): throttle ratio lebih berkorelasi dengan latency daripada utilisasi CPU; dipakai untuk mengatur kuota CPU per layanan | Autothrottle bekerja **vertikal**. Pemakaian throttle untuk konfirmasi *horizontal scale-up* saat burst belum ditemukan di penelusuran ini |
| Manajemen resource berbasis ML untuk SLO | FIRM (Qiu et al., 2020); Sinan (Zhang et al., 2021) | Jauh lebih berat (pelatihan model); di luar cakupan tugas |
| Teori antrean untuk kapasitas dinamis | AutoScale (Gandhi et al., 2012) | Memberi dasar bahwa waktu *setup* kapasitas menentukan kualitas autoscaling |
| Celah riset vs produksi | Straesser et al. (2022): ada "significant gap" antara autoscaler di literatur dan yang dipakai di produksi | Alasan memilih mekanisme standar (HPA/KEDA) agar hasilnya bisa langsung dipakai |

**Makna "proaktif" di tugas ini:** bertindak berdasarkan **sinyal awal yang mendahului saturasi di metrik utilisasi** (koneksi aktif, RPS ingress, throttle ratio), bukan meramal beban dari riwayat. Dalam taksonomi survei, pendekatan ini paling tepat disebut *reaktif dengan sinyal awal*. Istilah ini perlu disampaikan jujur saat presentasi.

**Celah yang dituju (klaim hati-hati).** Dari penelusuran ini (`catatan-riset.md` §C), belum ditemukan studi terkontrol yang sekaligus:
1. mengukur jeda tiap sinyal Kubernetes/Prometheus terhadap burst dengan uji respons langkah;
2. memperlihatkan bahwa **letak antrean** (client vs server dengan timeout) mengubah bentuk kerugian burst sekaligus menentukan apakah sinyal berbasis kedatangan dapat dipakai;
3. membandingkan pemicu CPU vs RPS vs concurrency (± konfirmasi throttle) untuk *horizontal* scaling pada burst *open-loop*, dengan pengukuran yang dikoreksi dari *coordinated omission*.

Penelusuran ini terbatas; sebelum presentasi perlu dicek di ACM DL, IEEE Xplore, dan Google Scholar.

## 4. Research problem

> Pada aplikasi *cpu-bound* yang dibatasi limit CPU di Kubernetes, workload burst yang melebihi kapasitas merusak latency dalam 1 detik. Jika antrean berada di client, kerusakan bertahan 2,5–3,2 kali durasi burst. Jika antrean berada di server dengan timeout, 71% request gagal dan throughput sukses turun 38% karena kerja terbuang. Sinyal utilisasi CPU yang dipakai HPA default terlambat puluhan detik dan tersaturasi di 100%, sedangkan sinyal berbasis kedatangan (koneksi aktif, RPS ingress) bereaksi dalam hitungan detik. **Belum diketahui, pada environment ini, seberapa besar pemicu berbasis kedatangan mengurangi degradasi dan kegagalan dibanding HPA berbasis CPU, berapa biaya resource-nya, dan apakah konfirmasi throttle ratio mengurangi *scale-up* palsu tanpa menunda reaksi.**

## 5. Research question

**RQ utama:** Seberapa besar autoscaling horizontal yang dipicu sinyal berbasis kedatangan (koneksi aktif atau RPS ingress, dengan dan tanpa konfirmasi throttle ratio) mengurangi durasi degradasi, backlog, dan request gagal akibat workload burst dibanding HPA berbasis utilisasi CPU, dan berapa biaya resource-nya?

| Sub-RQ | Pertanyaan | Ukuran |
|---|---|---|
| **RQ1** (deteksi) | Berapa jeda tiap sinyal (CPU via metrics-server, CPU via Prometheus, koneksi aktif, RPS ingress, throttle ratio) terhadap burst, dan seberapa sering tiap sinyal memicu *scale-up* palsu pada workload tanpa burst? | Jeda deteksi (respons langkah); jumlah *scale-up* palsu pada constant/variable |
| **RQ2** (dampak) | Berapa pengurangan durasi degradasi, backlog puncak, % request gagal, throughput sukses, dan detik pelanggaran SLO (p95 > 100 ms) dibanding (a) tanpa autoscaling dan (b) HPA-CPU? Apakah model §2.1 memprediksinya? | Durasi degradasi, amplifikasi, % gagal, throughput sukses, detik pelanggaran, waktu tunggu FIFO |
| **RQ3** (biaya) | Berapa pod-detik dan seberapa sering *over-scaling* terjadi pada tiap kebijakan? | Pod-detik per run, replika maksimum, jumlah *scale event* |

**Hipotesis:**
- **H1 (deteksi):** Sinyal berbasis kedatangan melewati ambang ≥ 10 s lebih awal daripada CPU. Data awal: koneksi aktif 3 s dan RPS ingress 18 s, dibanding CPU 23–46 s (n = 1 untuk sinyal kedatangan). Ini konsisten dengan Nguyen et al. (2020).
- **H2 (dampak):** Pemicu berbasis kedatangan mengurangi durasi degradasi ≥ 30% dibanding HPA-CPU. Model memprediksi ±45–57%.
- **H3 (biaya):** Pod-detik pemicu berbasis kedatangan tidak lebih besar daripada HPA-CPU (model: 3.810 vs 4.095–4.155).
- **H4 (konfirmasi):** Konfirmasi throttle ratio mengurangi *scale-up* palsu pada lonjakan kecil tanpa menambah jeda keputusan, karena throttle bereaksi 6–12 s, di dalam satu *control loop* 15 s.
- **H5 (pembatas):** Pada ramp perlahan, keunggulan sinyal awal kecil. Di 5 ramp normal, CPU 70% sudah terlihat 41–53 s sebelum knee, hampir sama dengan throttle 5% (46–61 s).

## 6. Usulan kontribusi (untuk slide 10)

Kontribusi berupa **karakterisasi dan evaluasi terkontrol**, bukan mekanisme baru:
1. **Karakterisasi jeda sinyal** di stack standar (kind + kube-prometheus-stack + metrics-server) dengan uji respons langkah, beserta syarat validitasnya: sinyal kedatangan hanya valid jika antrean tidak tertahan di client.
2. **Model harga keterlambatan** (§2.1) yang memperhitungkan *control loop*, aturan *scale-up*, dan saturasi sinyal CPU, lalu divalidasi terhadap hasil ukur.
3. **Konfigurasi HPA berbasis sinyal kedatangan yang dapat diulang:** HPA dengan *external metric* koneksi aktif atau RPS ingress (via prometheus-adapter atau KEDA). Varian dengan throttle ratio dipakai sebagai syarat konfirmasi, mengikuti temuan Autothrottle bahwa throttle berkorelasi dengan latency (Wang et al., 2024). Target replika dihitung dari model kapasitas terukur, `ceil(λ_ingress / (μ_pod × target))`, dengan μ_pod = 45–58,5 RPS (run lemah sampai normal). Memakai μ terendah lebih aman, dengan biaya ±1 pod tambahan.

## 7. Desain evaluasi (untuk slide 11)

**Persiapan:**
- pasang metrics-server serta prometheus-adapter atau KEDA;
- `cpu-bound`: *request* = *limit* = 500m, tambah *readinessProbe* (Nguyen et al., 2020 menunjukkan bahwa tanpa *readiness probe* *scale-up* menghasilkan request gagal);
- loadgen: `LOADGEN_WORKERS` ≥ 2.000 (patch 0003). Di setiap run, verifikasi bahwa RPS ingress mencapai beban yang ditawarkan;
- ukur **T_start** (keputusan → pod Ready → menerima trafik);
- **uji asumsi linearitas (A13):** constant pada 3, 4, dan 6 pod untuk memastikan kapasitas ≈ μ × jumlah pod dan bahwa ingress serta host tidak menjadi *bottleneck*;
- `minReplicas` 2, `maxReplicas` 8.

**Variabel:**

| Faktor | Level |
|---|---|
| Kebijakan | (0) tanpa autoscaling, **dijalankan ulang** dengan konfigurasi baru (bukan data Bagian 1, karena request, readinessProbe, dan pool loadgen berbeda); (1) HPA-CPU target 70%; (2) HPA koneksi aktif; (3) HPA RPS ingress; (4) (2) atau (3) + konfirmasi throttle |
| Workload | burst 250 RPS × 120 s (sama dengan Bagian 1); variasi 180/350 RPS dan 60 s; ramp 10→300; constant dan variable (untuk *scale-up* palsu) |
| Replikasi | ≥ 5 per sel; semua kebijakan dalam **blok acak** yang sama |

**Metrik:** durasi degradasi, amplifikasi, backlog puncak, % request gagal, throughput sukses, detik pelanggaran SLO, p95 + waktu tunggu FIFO, jeda deteksi, waktu sampai pod tambahan pertama Ready, pod-detik, dan jumlah *scale event*. Metrik ini mengikuti gagasan bahwa elastisitas perlu diukur dari ketepatan dan ketepatan waktu penyediaan resource, bukan hanya performa (Herbst et al., 2013).

**Analisis:** median dengan interval kepercayaan *bootstrap* per sel. Kebijakan dibandingkan dengan uji Mann–Whitney berpasangan, lalu dikoreksi Holm untuk perbandingan ganda. Pada n = 5 vs 5, p dua sisi terkecil yang mungkin ≈ 0,008. Setelah koreksi Holm untuk beberapa perbandingan, signifikansi hanya tercapai bila kedua kelompok terpisah sempurna, sehingga ukuran efek (selisih median + CI) dilaporkan sebagai hasil utama.

**Ancaman validitas:**
- satu aplikasi dan satu host;
- letak antrean dan timeout mengubah bentuk kerugian (Bagian 2 §2.5), jadi hasil hanya berlaku untuk konfigurasi loadgen yang diuji. Pilihan generator *open-loop* dibenarkan untuk burst, tetapi perilakunya berbeda dari sistem *closed* (Schroeder et al., 2006);
- jeda cAdvisor spesifik versi;
- fenomena 3 (kapasitas tidak stabil) menambah varians.

## 8. Kontribusi yang diharapkan (untuk slide 12)
1. **Data empiris** seberapa terlambat sinyal-sinyal Kubernetes bereaksi terhadap burst, dan berapa harganya dalam detik degradasi dan request gagal.
2. **Perbandingan terkontrol** HPA-CPU vs HPA berbasis sinyal kedatangan di environment rm77 yang dapat diulang.
3. **Pedoman praktis:** kapan sinyal awal layak dipakai (burst mendadak, antrean terlihat di server), kapan tidak memberi keuntungan (ramp perlahan, atau antrean tertahan di client), dan apakah throttle ratio layak dijadikan konfirmasi.

## 9. Hal yang perlu diputuskan kelompok
- Apakah evaluasi benar-benar dijalankan (soal hanya meminta *evaluation design*)?
- Implementasi: KEDA atau prometheus-adapter?
- Pengecekan kebaruan lanjutan di database ilmiah (`catatan-riset.md` §C butir 2).
- Uji K1 baru 1 run. Bila dipakai sebagai argumen utama di slide, tambahkan 2 replikasi lagi (±25 menit).

---

## Daftar Pustaka

Bauer, A., Herbst, N., Spinner, S., Ali-Eldin, A., & Kounev, S. (2019). Chameleon: A hybrid, proactive auto-scaling mechanism on a level-playing field. *IEEE Transactions on Parallel and Distributed Systems, 30*(4), 800–813. https://doi.org/10.1109/TPDS.2018.2870389

Gandhi, A., Harchol-Balter, M., Raghunathan, R., & Kozuch, M. A. (2012). AutoScale: Dynamic, robust capacity management for multi-tier data centers. *ACM Transactions on Computer Systems, 30*(4), Article 14. https://doi.org/10.1145/2382553.2382556

Herbst, N. R., Kounev, S., & Reussner, R. (2013). Elasticity in cloud computing: What it is, and what it is not. In *Proceedings of the 10th International Conference on Autonomic Computing (ICAC '13)* (pp. 23–27). USENIX Association. https://www.usenix.org/conference/icac13/technical-sessions/presentation/herbst

Huang, L., Magnusson, M., Muralikrishna, A. B., Estyak, S., Isaacs, R., Aghayev, A., Zhu, T., & Charapko, A. (2022). Metastable failures in the wild. In *16th USENIX Symposium on Operating Systems Design and Implementation (OSDI 22)* (pp. 73–90). USENIX Association. https://www.usenix.org/conference/osdi22/presentation/huang-lexiang

Ju, L., Singh, P., & Toor, S. (2021). Proactive autoscaling for edge computing systems with Kubernetes. In *Proceedings of the 14th IEEE/ACM International Conference on Utility and Cloud Computing Companion* (pp. 1–8). Association for Computing Machinery. https://doi.org/10.1145/3492323.3495588

Knative Authors. (n.d.). *Additional autoscaling configuration for Knative Pod Autoscaler*. Knative Documentation. Diakses 16 Oktober 2026, dari https://knative.dev/docs/serving/autoscaling/kpa-specific/

Kubernetes SIG Scalability. (n.d.). *Pod startup latency SLI/SLO details*. GitHub kubernetes/community. Diakses 16 Oktober 2026, dari https://github.com/kubernetes/community/blob/master/sig-scalability/slos/pod_startup_latency.md

Kubernetes SIGs. (n.d.). *Kubernetes Metrics Server* [Repositori perangkat lunak]. GitHub. Diakses 16 Oktober 2026, dari https://github.com/kubernetes-sigs/metrics-server

Lorido-Botran, T., Miguel-Alonso, J., & Lozano, J. A. (2014). A review of auto-scaling techniques for elastic applications in cloud environments. *Journal of Grid Computing, 12*(4), 559–592. https://doi.org/10.1007/s10723-014-9314-7

Meng, C., Tong, H., Wu, T., Pan, M., Yu, Y., & Jiang, Y. (2026). BASE: Burst-adaptive autoscaling via stacked ensembles for SLO assurance and cost efficiency. *IEEE Transactions on Services Computing, 19*(2), 963–976. https://doi.org/10.1109/TSC.2026.3668105

Nguyen, T.-T., Yeom, Y.-J., Kim, T., Park, D.-H., & Kim, S. (2020). Horizontal pod autoscaling in Kubernetes for elastic container orchestration. *Sensors, 20*(16), Article 4621. https://doi.org/10.3390/s20164621

Qiu, H., Banerjee, S. S., Jha, S., Kalbarczyk, Z. T., & Iyer, R. K. (2020). FIRM: An intelligent fine-grained resource management framework for SLO-oriented microservices. In *14th USENIX Symposium on Operating Systems Design and Implementation (OSDI 20)* (pp. 805–825). USENIX Association. https://www.usenix.org/conference/osdi20/presentation/qiu

Qu, C., Calheiros, R. N., & Buyya, R. (2018). Auto-scaling web applications in clouds: A taxonomy and survey. *ACM Computing Surveys, 51*(4), 1–33. https://doi.org/10.1145/3148149

Rzadca, K., Findeisen, P., Swiderski, J., Zych, P., Broniek, P., Kusmierek, J., Nowak, P., Strack, B., Witusowski, P., Hand, S., & Wilkes, J. (2020). Autopilot: Workload autoscaling at Google. In *Proceedings of the Fifteenth European Conference on Computer Systems (EuroSys '20)* (pp. 1–16). Association for Computing Machinery. https://doi.org/10.1145/3342195.3387524

Schroeder, B., Wierman, A., & Harchol-Balter, M. (2006). Open versus closed: A cautionary tale. In *3rd Symposium on Networked Systems Design & Implementation (NSDI 06)*. USENIX Association. https://www.usenix.org/conference/nsdi-06/open-versus-closed-cautionary-tale

Straesser, M., Grohmann, J., von Kistowski, J., Eismann, S., Bauer, A., & Kounev, S. (2022). Why is it not solved yet? Challenges for production-ready autoscaling. In *Proceedings of the 2022 ACM/SPEC International Conference on Performance Engineering (ICPE '22)* (pp. 105–115). Association for Computing Machinery. https://doi.org/10.1145/3489525.3511680

The Kubernetes Authors. (n.d.). *Horizontal Pod Autoscaling*. Kubernetes Documentation. Diakses 16 Oktober 2026, dari https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/

Wang, Z., Li, P., Liang, C.-J. M., Wu, F., & Yan, F. Y. (2024). Autothrottle: A practical bi-level approach to resource management for SLO-targeted microservices. In *21st USENIX Symposium on Networked Systems Design and Implementation (NSDI 24)* (pp. 149–165). USENIX Association. https://www.usenix.org/conference/nsdi24/presentation/wang-zibo

Zhang, Y., Hua, W., Zhou, Z., Suh, G. E., & Delimitrou, C. (2021). Sinan: ML-based and QoS-aware resource management for cloud microservices. In *Proceedings of the 26th ACM International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS '21)* (pp. 167–181). Association for Computing Machinery. https://doi.org/10.1145/3445814.3446693
