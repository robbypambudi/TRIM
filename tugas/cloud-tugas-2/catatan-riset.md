# Catatan Riset — Tugas 2: Karakterisasi Empiris Sinyal Lokalisasi *Bottleneck* Berbasis *Trace* untuk *Autoscaling Microservices*

> Disusun 15 Des 2026 oleh subagent `peneliti`. Titik awal: `tugas/cloud-tugas-1/catatan-riset.md` (§I FIRM, §J Autothrottle/PEMA, §J.6 Shetty dkk.) dan daftar pustaka `cloud-tugas-1/hasil/LATAR-BELAKANG-TRIM.md`, `ANALISIS-KORELASI-METRIK.md`.
> Cakupan penelusuran: Crossref API, Semantic Scholar API, halaman USENIX, teks arXiv, dan ±6 kueri web. **Ini bukan telusur sistematis.** Belum mencakup pencarian manual di Scopus, IEEE Xplore, ACM DL, atau daftar karya yang mengutip FIRM. Kalimat "tidak ditemukan" berarti tidak ditemukan **pada cakupan ini**.

---

## A. Legenda verifikasi

| Simbol | Arti |
|---|---|
| ✅ | Isi dibaca langsung (teks lengkap PDF/HTML resmi, atau teks arXiv yang sama dengan versi terbit). Angka di §C berasal dari bacaan ini. |
| ◐ | Hanya metadata (Crossref/halaman penerbit) dan/atau abstrak yang dicek. **Jangan kutip angka atau klaim rinci selain isi abstrak.** |
| ⚠ | Pracetak (belum ditelaah sejawat) atau sumber sekunder. Tidak dijadikan dasar klaim. |
| `[PERLU DICEK]` | Ada detail metadata/angka yang belum pasti; cocokkan dengan PDF sebelum dipakai di naskah. |

Catatan nomor halaman:
- FIRM: nomor halaman prosiding (805–825) dari bacaan PDF di Tugas 1 (§I), dicocokkan ulang dengan ekstraksi teks hari ini.
- CRISP dan Autothrottle: nomor halaman cetak dari ekstraksi teks PDF USENIX. Autothrottle bisa meleset ±1 halaman `[PERLU DICEK]`.
- Sage dan Sinan: dibaca dari PDF di situs penulis (Cornell CSL). Hasil ekstraksi Sage **tidak memuat nomor halaman**, jadi dirujuk per bagian (§). Halaman Sinan tersedia.

---

## B. Daftar referensi

### B.1 Tabel ringkas

Kode peran: **W** = wajib (calon pustaka paper), **D** = dibandingkan mendalam di §C, **C** = cadangan.

| # | Sumber | Kelompok | Verifikasi | Cek metadata (15 Des 2026) | Peran |
|---|---|---|---|---|---|
| R1 | Qiu dkk. (2020) FIRM, OSDI | (a)(b) | ✅ PDF USENIX | Halaman USENIX (Tugas 1) + ekstraksi teks hari ini | W, D |
| R2 | Wang dkk. (2024) Autothrottle, NSDI | (a)(d) | ✅ PDF USENIX + arXiv v5 (Tugas 1) | Halaman USENIX | W, D |
| R3 | Zhang dkk. (2021) Sinan, ASPLOS | (a) | ✅ PDF situs penulis | Crossref ✔ | W, D |
| R4 | Gan dkk. (2021) Sage, ASPLOS | (b) | ✅ PDF situs penulis (tanpa no. halaman) | Crossref ✔ | W, D |
| R5 | Zhang dkk. (2022) CRISP, USENIX ATC | (b)(d) | ✅ PDF USENIX | Halaman USENIX ✔ | W, D |
| R6 | Fang dkk. (2026), PACMSE (FSE) | (b)(c) | ✅ HTML arXiv v2 (±90% teks) | Crossref ✔ | W, D |
| R7 | Xie dkk. (2024) PBScaler, IEEE TSC | (a)(b) | ✅ HTML arXiv v3 (pracetak dari versi terbit) | Crossref ✔ | W, D |
| R8 | Gan dkk. (2019) DeathStarBench, ASPLOS | (c) | ◐ metadata (+ dipakai di Tugas 1) | Crossref ✔ | W |
| R9 | Hossen dkk. (2022) PEMA, HPDC | (a) | ◐ abstrak | Crossref ✔ | W |
| R10 | Baarzi & Kesidis (2021) SHOWAR, SoCC | (a) | ◐ abstrak | Crossref ✔ | W |
| R11 | Sachidananda & Sivaraman (2024) Erlang, EuroSys | (a) | ◐ abstrak | Crossref ✔ | W |
| R12 | Li dkk. (2021) TraceRCA, IWQoS | (b) | ◐ abstrak | Crossref ✔ | W |
| R13 | Yu dkk. (2021) MicroRank, WWW | (b) | ◐ abstrak | Crossref ✔ | W |
| R14 | Wu dkk. (2020) MicroRCA, NOMS | (b) | ◐ abstrak | Crossref ✔ | W |
| R15 | Lee dkk. (2023) Eadro, ICSE | (b) | ◐ abstrak | Crossref ✔ (DOI dikoreksi, lihat §F) | W |
| R16 | Yu dkk. (2023) Nezha, ESEC/FSE | (b) | ◐ abstrak | Crossref ✔ | W |
| R17 | Pham dkk. (2024), ASE | (b)(c) | ◐ abstrak (arXiv) | Crossref ✔ | W |
| R18 | Luo dkk. (2021) Alibaba trace, SoCC | (c) | ◐ abstrak | Crossref ✔ | W |
| R19 | Dean & Barroso (2013), CACM | (d) | ◐ metadata | Crossref ✔ | W |
| R20 | Dokumentasi kernel Linux: CFS Bandwidth Control | (d) | ✅ halaman resmi | docs.kernel.org ✔ | W |
| R21 | Nguyen dkk. (2020), Sensors | (a)(c) | ✅ teks lengkap PMC (Tugas 1) | Crossref ✔ | W |
| R22 | Shetty dkk. (2025), SoCC | (a)(d) | ✅ §3.2, §4.1, §5 teks arXiv (Tugas 1) | Crossref ✔ | W |
| R23 | Gan dkk. (2019) Seer, ASPLOS | (b) | ◐ metadata | Crossref ✔ | C |
| R24 | Luo dkk. (2022) Erms, ASPLOS '23 | (a) | ◐ cuplikan (Tugas 1) | Crossref ✔ | C |
| R25 | Chen dkk. (2024) Derm, ISCA | (a) | ◐ cuplikan (Tugas 1) | Crossref ✔ | C |
| R26 | Zhang dkk. (2024) Ursa, HPCA | (a) | ◐ cuplikan (Tugas 1) | Crossref ✔ | C |
| R27 | Rzadca dkk. (2020) Autopilot, EuroSys | (a) | ◐ | Crossref ✔ | C |
| R28 | Straesser dkk. (2022), ICPE | (a)(c) | ◐ | Crossref ✔ | C |
| R29 | Soldani & Brogi (2022), ACM CSUR | (b) survei | ◐ metadata | Crossref ✔ | C |
| R30 | Fu dkk. (2025), ACM CSUR | (b) survei | ◐ metadata | Crossref ✔ | C |
| R31 | Huye dkk. (2023), USENIX ATC | (c) | ◐ abstrak | Halaman USENIX ✔ | C |
| R32 | Yang & Miller (1988), ICDCS | (d) | ◐ metadata | Crossref ✔ | C |
| R33 | Sigelman dkk. (2010) Dapper, laporan teknis Google | (d) | ◐ metadata | Halaman Google Research ✔ | C |
| R34 | Dokumentasi Kubernetes: HPA | (d) | ✅ (Tugas 1, §A) | — | C |
| R35 | Park dkk. (2021) GRAF, CoNEXT | (a) | ◐ cuplikan (Tugas 1) | Crossref Tugas 1; cek ulang hari ini gagal (HTTP 429) `[PERLU DICEK]` | C |

**Rekap:** 35 sumber, 22 wajib dan 13 cadangan. Rinciannya 11 ✅ dan 24 ◐. Tidak ada pracetak murni di daftar ini; R7 dibaca dari arXiv, tetapi versi terbitnya tervalidasi di Crossref. Sebanyak 24 dari 35 terbit 2021–2026.

### B.2 Entri APA 7 (urut abjad)

Baarzi, A. F., & Kesidis, G. (2021). SHOWAR: Right-sizing and efficient scheduling of microservices. Dalam *Proceedings of the ACM Symposium on Cloud Computing (SoCC '21)* (hlm. 427–441). Association for Computing Machinery. https://doi.org/10.1145/3472883.3486999

Chen, L., Luo, S., Lin, C., Mo, Z., Xu, H., Ye, K., & Xu, C. (2024). Derm: SLA-aware resource management for highly dynamic microservices. Dalam *2024 ACM/IEEE 51st Annual International Symposium on Computer Architecture (ISCA)* (hlm. 424–436). IEEE. https://doi.org/10.1109/ISCA59077.2024.00039

Dean, J., & Barroso, L. A. (2013). The tail at scale. *Communications of the ACM, 56*(2), 74–80. https://doi.org/10.1145/2408776.2408794

Fang, A., Zhang, S., Yang, Y., Wu, H., Xu, J., Wang, X., Wang, R., Wang, M., Lu, Q., & He, P. (2026). Rethinking the evaluation of microservice RCA with a fault propagation-aware benchmark. *Proceedings of the ACM on Software Engineering, 3*(FSE), 1605–1627. https://doi.org/10.1145/3797100

Fu, N., Cheng, G., Teng, Y., Dai, G., Yu, S., & Chen, Z. (2025). Intelligent root cause localization in microservice systems: A survey and new perspectives. *ACM Computing Surveys, 57*(12), 1–37. https://doi.org/10.1145/3736755

Gan, Y., Liang, M., Dev, S., Lo, D., & Delimitrou, C. (2021). Sage: Practical and scalable ML-driven performance debugging in microservices. Dalam *Proceedings of the 26th ACM International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS '21)* (hlm. 135–151). Association for Computing Machinery. https://doi.org/10.1145/3445814.3446700

Gan, Y., Zhang, Y., Cheng, D., Shetty, A., Rathi, P., Katarki, N., Bruno, A., Hu, J., Ritchken, B., Jackson, B., Hu, K., Pancholi, M., He, Y., Clancy, B., Colen, C., Wen, F., Leung, C., Wang, S., Zaruvinsky, L., … Delimitrou, C. (2019). An open-source benchmark suite for microservices and their hardware-software implications for cloud & edge systems. Dalam *Proceedings of the 24th International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS '19)* (hlm. 3–18). Association for Computing Machinery. https://doi.org/10.1145/3297858.3304013
> Crossref mencatat 24 penulis. Format APA 7 untuk ≥21 penulis: 19 nama pertama, elipsis, lalu nama terakhir (Delimitrou). Lima penulis yang tidak tertulis: Espinosa, Lin, Liu, Padilla.

Gan, Y., Zhang, Y., Hu, K., Cheng, D., He, Y., Pancholi, M., & Delimitrou, C. (2019). Seer: Leveraging big data to navigate the complexity of performance debugging in cloud microservices. Dalam *Proceedings of the 24th International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS '19)* (hlm. 19–33). Association for Computing Machinery. https://doi.org/10.1145/3297858.3304004

Hossen, M. R., Islam, M. A., & Ahmed, K. (2022). Practical efficient microservice autoscaling with QoS assurance. Dalam *Proceedings of the 31st International Symposium on High-Performance Parallel and Distributed Computing (HPDC '22)* (hlm. 240–252). Association for Computing Machinery. https://doi.org/10.1145/3502181.3531460

Huye, D., Shkuro, Y., & Sambasivan, R. R. (2023). Lifting the veil on Meta's microservice architecture: Analyses of topology and request workflows. Dalam *2023 USENIX Annual Technical Conference (USENIX ATC 23)* (hlm. 419–432). USENIX Association. https://www.usenix.org/conference/atc23/presentation/huye

Lee, C., Yang, T., Chen, Z., Su, Y., & Lyu, M. R. (2023). Eadro: An end-to-end troubleshooting framework for microservices on multi-source data. Dalam *2023 IEEE/ACM 45th International Conference on Software Engineering (ICSE)* (hlm. 1750–1762). IEEE. https://doi.org/10.1109/ICSE48619.2023.00150

Li, Z., Chen, J., Jiao, R., Zhao, N., Wang, Z., Zhang, S., Wu, Y., Jiang, L., Yan, L., Wang, Z., Chen, Z., Zhang, W., Nie, X., Sui, K., & Pei, D. (2021). Practical root cause localization for microservice systems via trace analysis. Dalam *2021 IEEE/ACM 29th International Symposium on Quality of Service (IWQOS)* (hlm. 1–10). IEEE. https://doi.org/10.1109/IWQOS52092.2021.9521340

Linux Kernel Documentation. (t.t.). *CFS bandwidth control*. Diakses 15 Desember 2026, dari https://docs.kernel.org/scheduler/sched-bwc.html

Luo, S., Xu, H., Lu, C., Ye, K., Xu, G., Zhang, L., Ding, Y., He, J., & Xu, C. (2021). Characterizing microservice dependency and performance: Alibaba trace analysis. Dalam *Proceedings of the ACM Symposium on Cloud Computing (SoCC '21)* (hlm. 412–426). Association for Computing Machinery. https://doi.org/10.1145/3472883.3487003

Luo, S., Xu, H., Ye, K., Xu, G., Zhang, L., He, J., Yang, G., & Xu, C. (2022). Erms: Efficient resource management for shared microservices with SLA guarantees. Dalam *Proceedings of the 28th ACM International Conference on Architectural Support for Programming Languages and Operating Systems, Volume 1 (ASPLOS '23)* (hlm. 62–77). Association for Computing Machinery. https://doi.org/10.1145/3567955.3567964
> Crossref mencatat tahun terbit 2022 (terbit daring Desember 2022), meskipun konferensinya ASPLOS 2023.

Kubernetes. (t.t.). *Horizontal Pod Autoscaling*. Diakses 11 November 2026, dari https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/

Nguyen, T.-T., Yeom, Y.-J., Kim, T., Park, D.-H., & Kim, S. (2020). Horizontal pod autoscaling in Kubernetes for elastic container orchestration. *Sensors, 20*(16), Artikel 4621. https://doi.org/10.3390/s20164621

Park, J., Choi, B., Lee, C., & Han, D. (2021). GRAF: A graph neural network based proactive resource allocation framework for SLO-oriented microservices. Dalam *Proceedings of the 17th International Conference on emerging Networking EXperiments and Technologies (CoNEXT '21)* (hlm. 154–167). Association for Computing Machinery. https://doi.org/10.1145/3485983.3494866 `[PERLU DICEK ulang di Crossref]`

Pham, L., Ha, H., & Zhang, H. (2024). Root cause analysis for microservice system based on causal inference: How far are we? Dalam *Proceedings of the 39th IEEE/ACM International Conference on Automated Software Engineering (ASE '24)* (hlm. 706–715). Association for Computing Machinery. https://doi.org/10.1145/3691620.3695065

Qiu, H., Banerjee, S. S., Jha, S., Kalbarczyk, Z. T., & Iyer, R. K. (2020). FIRM: An intelligent fine-grained resource management framework for SLO-oriented microservices. Dalam *14th USENIX Symposium on Operating Systems Design and Implementation (OSDI 20)* (hlm. 805–825). USENIX Association. https://www.usenix.org/conference/osdi20/presentation/qiu

Rzadca, K., Findeisen, P., Swiderski, J., Zych, P., Broniek, P., Kusmierek, J., Nowak, P., Strack, B., Witusowski, P., Hand, S., & Wilkes, J. (2020). Autopilot: Workload autoscaling at Google. Dalam *Proceedings of the Fifteenth European Conference on Computer Systems (EuroSys '20)* (hlm. 1–16). Association for Computing Machinery. https://doi.org/10.1145/3342195.3387524
> Tugas 1 menulis "Article 16". Crossref hanya memberi halaman 1–16. Pilih salah satu secara konsisten, dan cek manual di ACM DL bila memungkinkan.

Sachidananda, V., & Sivaraman, A. (2024). Erlang: Application-aware autoscaling for cloud microservices. Dalam *Proceedings of the Nineteenth European Conference on Computer Systems (EuroSys '24)* (hlm. 888–923). Association for Computing Machinery. https://doi.org/10.1145/3627703.3650084
> Rentang halaman 888–923 diambil dari Crossref. Rentang ini tampak panjang untuk satu makalah `[PERLU DICEK]`. Pracetak sebelumnya berjudul "COLA" (lihat §F).

Shetty, C. C., Chakraborty, S., Franke, H., Shwartz, L., Narayanaswami, C., Gupta, I., & Jha, S. (2025). CPU-limits kill performance: Time to rethink resource control. Dalam *Proceedings of the 2025 ACM Symposium on Cloud Computing (SoCC '25)* (hlm. 125–133). Association for Computing Machinery. https://doi.org/10.1145/3772052.3772219

Sigelman, B. H., Barroso, L. A., Burrows, M., Stephenson, P., Plakal, M., Beaver, D., Jaspan, S., & Shanbhag, C. (2010). *Dapper, a large-scale distributed systems tracing infrastructure* (Laporan teknis). Google. https://research.google/pubs/dapper-a-large-scale-distributed-systems-tracing-infrastructure/

Soldani, J., & Brogi, A. (2022). Anomaly detection and failure root cause analysis in (micro)service-based cloud applications: A survey. *ACM Computing Surveys, 55*(3), 1–39. https://doi.org/10.1145/3501297
> Terbit daring 2022, terbitan cetak 2023. Pilih tahun secara konsisten.

Straesser, M., Grohmann, J., von Kistowski, J., Eismann, S., Bauer, A., & Kounev, S. (2022). Why is it not solved yet? Challenges for production-ready autoscaling. Dalam *Proceedings of the 2022 ACM/SPEC International Conference on Performance Engineering (ICPE '22)* (hlm. 105–115). Association for Computing Machinery. https://doi.org/10.1145/3489525.3511680

Wang, Z., Li, P., Liang, C.-J. M., Wu, F., & Yan, F. Y. (2024). Autothrottle: A practical bi-level approach to resource management for SLO-targeted microservices. Dalam *21st USENIX Symposium on Networked Systems Design and Implementation (NSDI 24)* (hlm. 149–165). USENIX Association. https://www.usenix.org/conference/nsdi24/presentation/wang-zibo

Wu, L., Tordsson, J., Elmroth, E., & Kao, O. (2020). MicroRCA: Root cause localization of performance issues in microservices. Dalam *NOMS 2020 – 2020 IEEE/IFIP Network Operations and Management Symposium* (hlm. 1–9). IEEE. https://doi.org/10.1109/NOMS47738.2020.9110353

Xie, S., Wang, J., Li, B., Zhang, Z., Li, D., & Hung, P. C. K. (2024). PBScaler: A bottleneck-aware autoscaling framework for microservice-based applications. *IEEE Transactions on Services Computing, 17*(2), 604–616. https://doi.org/10.1109/TSC.2024.3376202

Yang, C.-Q., & Miller, B. P. (1988). Critical path analysis for the execution of parallel and distributed programs. Dalam *Proceedings of the 8th International Conference on Distributed Computing Systems* (hlm. 366–373). IEEE. https://doi.org/10.1109/DCS.1988.12538

Yu, G., Chen, P., Chen, H., Guan, Z., Huang, Z., Jing, L., Weng, T., Sun, X., & Li, X. (2021). MicroRank: End-to-end latency issue localization with extended spectrum analysis in microservice environments. Dalam *Proceedings of the Web Conference 2021 (WWW '21)* (hlm. 3087–3098). Association for Computing Machinery. https://doi.org/10.1145/3442381.3449905

Yu, G., Chen, P., Li, Y., Chen, H., Li, X., & Zheng, Z. (2023). Nezha: Interpretable fine-grained root causes analysis for microservices on multi-modal observability data. Dalam *Proceedings of the 31st ACM Joint European Software Engineering Conference and Symposium on the Foundations of Software Engineering (ESEC/FSE '23)* (hlm. 553–565). Association for Computing Machinery. https://doi.org/10.1145/3611643.3616249

Zhang, Y., Hua, W., Zhou, Z., Suh, G. E., & Delimitrou, C. (2021). Sinan: ML-based and QoS-aware resource management for cloud microservices. Dalam *Proceedings of the 26th ACM International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS '21)* (hlm. 167–181). Association for Computing Machinery. https://doi.org/10.1145/3445814.3446693

Zhang, Y., Zhou, Z., Elnikety, S., & Delimitrou, C. (2024). Ursa: Lightweight resource management for cloud-native microservices. Dalam *2024 IEEE International Symposium on High-Performance Computer Architecture (HPCA)* (hlm. 954–969). IEEE. https://doi.org/10.1109/HPCA57654.2024.00077

Zhang, Z., Ramanathan, M. K., Raj, P., Parwal, A., Sherwood, T., & Chabbi, M. (2022). CRISP: Critical path analysis of large-scale microservice architectures. Dalam *2022 USENIX Annual Technical Conference (USENIX ATC 22)* (hlm. 655–672). USENIX Association. https://www.usenix.org/conference/atc22/presentation/zhang-zhizhou

### B.3 Ringkasan isi sumber ◐ (hanya dari abstrak/metadata)

Fakta di bawah ini diambil dari abstrak. Interpretasi saya diberi label **[tafsiran]**.

| # | Isi abstrak (parafrase) | Relevansi |
|---|---|---|
| R8 DeathStarBench | Rangkaian *benchmark* microservices sumber terbuka, termasuk Social Network, beserta implikasinya terhadap perangkat keras dan perangkat lunak | Aplikasi uji kita; sumber deskripsi graf panggilan Social Network |
| R9 PEMA | Manajer resource ringan yang mengurangi resource secara oportunistik. Diuji pada 3 aplikasi prototipe; hemat resource hingga 33% dibanding alokasi *rule-based* komersial. (Tugas 1 §J: memakai utilisasi CPU dan waktu *throttling* per service, ◐ cuplikan) | Prior art *throttling* sebagai penanda kebutuhan CPU |
| R10 SHOWAR | Skala vertikal dari variansi riwayat pemakaian; skala horizontal dengan teori kontrol dan metrik kernel (eBPF *run-queue latency*, Tugas 1). Alokasi membaik hingga 22% dan p99 membaik 20% | Sinyal tingkat kernel untuk *autoscaling* |
| R11 Erlang | Mengalokasikan VM ke seluruh microservice secara kolektif untuk meminimalkan biaya dengan target *latency* ujung-ke-ujung. Diuji di GKE (mode standar dan Autopilot) pada 5 aplikasi; memenuhi target pada 53 dari 63 beban; biaya −19,3% dibanding *autoscaler* termurah berikutnya | Pendekatan "aplikasi-sadar" tanpa lokalisasi per service **[tafsiran]** |
| R12 TraceRCA | Microservice yang banyak dilalui *trace* abnormal dan sedikit dilalui *trace* normal lebih mungkin menjadi akar masalah. Tiga tahap: deteksi anomali *trace*, penambangan service mencurigakan, pemeringkatan. Akurasi top-1 44,8% lebih tinggi daripada metode *unsupervised* mutakhir; ratusan gangguan terinjeksi | Lokalisasi berbasis *trace* tanpa *critical path* |
| R13 MicroRank | *Spectrum analysis* yang diperluas dan dibobot PageRank atas *trace* normal/abnormal; *recall* naik 6–22% | idem |
| R14 MicroRCA | Graf beratribut yang mengaitkan gejala performa dengan utilisasi resource, tanpa instrumentasi aplikasi; di Kubernetes; presisi 89%, MAP 97% | Lokalisasi berbasis metrik + graf |
| R15 Eadro | Gabungan *trace*, log, dan KPI dengan *multi-task learning* untuk deteksi dan lokalisasi; dua *benchmark* | Arah multi-sumber |
| R16 Nezha | Data multimodal diubah menjadi graf kejadian; akurasi top-1 rata-rata 89,77% pada dua aplikasi | idem |
| R17 Pham dkk. | Evaluasi 9 metode *causal discovery* dan 21 metode RCA; "no method stands out in all situations"; hasil pada data sintetis belum tentu mencerminkan dunia nyata | **Prior art studi evaluasi empiris** |
| R18 Luo dkk. | *Trace* Alibaba: graf panggilan *heavy-tailed* dan mirip pohon, banyak *hot-spot*; tiga jenis dependensi panggilan; sebagian besar microservice lebih peka terhadap interferensi CPU daripada memori | Konteks bahwa graf nyata bercabang; dasar fokus CPU |
| R19 Dean & Barroso | *Tail latency* di sistem skala besar; *fan-out* memperbesar dampak ekor | Dasar memakai p99; mekanisme amplifikasi pada cabang paralel |
| R23 Seer | Prediksi QoS berbasis *deep learning* untuk *debugging* microservices (pendahulu Sage) | Cadangan |
| R24–R26 Erms, Derm, Ursa | Target *latency* per service dari graf dependensi (Erms, Derm); manajemen resource analitis yang ringan (Ursa) | Pembanding mutakhir berbasis graf |
| R27 Autopilot | *Autoscaling* skala Google berbasis riwayat | Konteks produksi |
| R28 Straesser dkk. | Ada kesenjangan antara *autoscaler* riset dan produksi; 6 tantangan | Motivasi studi empiris yang dapat direproduksi |
| R29–R30 survei RCA | Survei deteksi anomali dan RCA microservices | Peta kelompok metode (Related Work §A) |
| R31 Huye dkk. | Topologi microservices Meta heterogen dan terus berubah; alur permintaan sangat dinamis; ada faktor yang mengaburkan pengukuran | Ancaman validitas eksternal (graf statis di DeathStarBench) |
| R32 Yang & Miller | Analisis *critical path* untuk eksekusi program paralel/terdistribusi | Dasar konsep CP |
| R33 Dapper | Infrastruktur *tracing* terdistribusi Google | Dasar konsep *span/trace* |
| R35 GRAF | GNN + data *tracing* untuk alokasi proaktif | Arah "*trace* + ML" |

---

## C. Perbandingan mendalam per paper

Ada tujuh paper: lima wajib (FIRM, Autothrottle, Sinan, Sage, CRISP) dan dua tambahan yang mengancam kebaruan (PBScaler, Fang dkk.). Setiap butir **fakta** diberi rujukan bagian/halaman. Bagian **"Relevansi"** dan **"Keterbatasan (tafsiran)"** adalah interpretasi saya.

### C.1 FIRM — Qiu dkk. (2020), OSDI ✅

- **Problem.** Kontensi resource bersama menyebabkan lonjakan *latency* yang melanggar SLO. *Autoscaler* Kubernetes hanya memantau CPU, padahal CPU "does not change much during the latency spike" (hlm. 805, Fig. 1).
- **Metode.** *Tracing coordinator* (Jaeger) → ekstraksi *critical path* (Alg. 1, *longest path*). Alg. 1 menelusuri `lastReturnedChild` lebih dulu, lalu anak lain yang *happens-before* (hlm. 809). Service kritis dipilih oleh SVM inkremental (Alg. 2) atas dua fitur per *instance*: **RI** = PCC(Tᵢ, T_CP) dan **CI** = p99/p50 *latency* service (hlm. 809–810). Pilihan p99 (bukan p70/p80) disengaja untuk menyasar ekor (hlm. 810). Setelah itu RL DDPG menentukan aksi untuk CPU, *memory bandwidth*, LLC, I/O, dan jaringan (hlm. 811–814).
- **Asumsi.** *Critical path* bisa diekstrak dari *trace*. Penyebab SLO berupa kontensi resource fisik, sehingga *bug* dan *misconfiguration* ada di luar cakupan (hlm. 817). Label SVM berasal dari kampanye injeksi yang sasarannya diketahui (hlm. 814); cara pembentukan label tidak dijelaskan rinci.
- **Objek observasi.** *Instance* microservice di *critical path* per jendela waktu.
- **Atribut/sinyal.** *Span latency* per service, *latency* CP, RI, CI, utilisasi resource, rasio pemeliharaan SLO, komposisi permintaan (*state* RL).
- **Eksperimen.** DeathStarBench (Social Network 36 service, Media 38, Hotel 15) dan Train-Ticket (41); 15 node fisik; beban *open-loop* wrk2 (hlm. 815). Injeksi (Tabel 5, hlm. 813–814): beban (wrk2), **delay jaringan (tc)**, CPU (iBench, stress-ng), LLC, *memory bandwidth*, I/O (Sysbench), *bandwidth* jaringan (tc, Trickle). Waktu injeksi eksponensial dengan λ = 0,33 s⁻¹; jenis dan intensitas diacak seragam (hlm. 814). Baseline: Kubernetes *autoscaling* dan AIMD.
- **Metrik.** AUC ROC lokalisasi, akurasi multi-anomali, waktu mitigasi, jumlah pelanggaran SLO, p99, *requested CPU limit*, request gagal.
- **Temuan (angka dari paper).** AUC rata-rata 0,978 untuk anomali tunggal (Fig. 9a, hlm. 815). Akurasi multi-anomali 92–94% per aplikasi, rata-rata 93%, termasuk Social Network (Fig. 9b, hlm. 814–815). Mitigasi rata-rata 1,7 s. Pelanggaran SLO hingga 16× lebih sedikit, p99 hingga 11× lebih rendah, *CPU limit* −29–62% (hlm. 815–817). Akurasi "does not vary significantly" antarjenis anomali, tetapi **tanpa angka per jenis** (hlm. 815). Operasi *scaling* 2,1–45,7 ms (Tabel 6, hlm. 817).
- **Keterbatasan yang terbukti dari isi paper.** (1) Akurasi **tidak dirinci per posisi graf** (berurutan vs paralel) maupun per jenis anomali pada skenario multi-anomali. (2) **Tidak ada jumlah repetisi**, IK, atau variansi. (3) Kasus "p50 ikut naik sehingga CI tetap kecil" **tidak dibahas**. (4) Batasan yang dinyatakan penulis (hlm. 817): *bug*/*misconfig*, resource global, skalabilitas graph DB terpusat.
- **Relevansi.** Sumber langsung definisi RI dan CI yang kita uji. FIRM sudah menyuntikkan delay jaringan, tetapi ruang aksinya mencakup *bandwidth* jaringan (tc HTB), jadi pertanyaan "berapa CPU terbuang bila aksinya hanya CPU" tidak muncul di FIRM **[tafsiran]**. Bukti awal kita (CI gagal pada cabang paralel, akurasi 0,18 vs RI 0,97) mengisi rincian per posisi yang tidak dilaporkan FIRM.

### C.2 Autothrottle — Wang dkk. (2024), NSDI ✅

- **Problem.** Operator *over-provision* demi SLO ujung-ke-ujung. Pemakaian resource per service dan kinerja ujung-ke-ujung berada pada tingkat berbeda dan tidak berkorelasi kuat (§1, hlm. 149). "Maintaining an up-to-date global view of service dependencies can be impractical" (§2.1.1, hlm. 151).
- **Metode.** Dua tingkat. *Captain* per service menyetel kuota CPU agar **rasio *throttle*** (Δ`nr_throttled` / jumlah periode CFS, §3.2.1) mendekati target. Kenaikan bersifat multiplikatif, penurunan seketika, dan ada *rollback* (§3.2, hlm. 152–153). *Tower* (*contextual bandit*) menetapkan target per kelompok service tiap menit (§3.3, hlm. 153–155). **Sengaja tanpa *tracing*** (§3.3).
- **Asumsi.** Komposisi jenis permintaan konstan (§3.3.2; Lampiran A); keputusan *Tower* bersifat satu langkah (§3.3).
- **Atribut/sinyal.** Jumlah *throttle* CFS, pemakaian CPU, RPS (konteks *bandit*), p99 ujung-ke-ujung, dan jumlah *core* teralokasi (biaya).
- **Eksperimen.** Train-Ticket (68 service), Hotel-Reservation (17), Social-Network (28). Cluster 160 *core* (5 VM Azure 32-*core*) dan 512 *core* (10 server fisik) (§5.1, hlm. 156–157). Pola beban diurnal, konstan, *noisy*, dan *bursty* dari *trace* Puffer, Google, dan Twitter (Fig. 3, hlm. 157), ditambah studi 21 hari (§5.4). Baseline: K8s-CPU, K8s-CPU-Fast, Sinan. **Tidak ada injeksi gangguan CPU/jaringan**; uji terberat berupa RPS 600–700 (§5.3).
- **Metrik.** *Core* CPU teralokasi; pelanggaran SLO per jam.
- **Temuan.** Hemat CPU hingga 26,21% (Train-Ticket), 25,93% (Social-Network), dan 7,34% (Hotel) dibanding baseline terbaik (Tabel 1, hlm. 156). Studi 21 hari: hemat hingga 35,2 *core* dan pelanggaran per jam turun 71 → 5 (§5.4, hlm. 159). Korelasi Pearson *latency*–*throttle* lebih tinggi daripada *latency*–utilisasi CPU "in all cases" pada 40 setelan kuota, 300 RPS (§5.3, Fig. 7). Catatan: Pendahuluan (hlm. 150) menulis "13.2×", padahal 71/5 ≈ 14,2× `[PERLU DICEK di PDF]`.
- **Keterbatasan yang terbukti.** Hanya CPU dan hanya skala vertikal; memori, penyimpanan, dan skala horizontal disebut sebagai pekerjaan lanjutan (§6, §7). Tidak ada injeksi gangguan non-CPU, jadi perilaku sinyal *throttle* saat *bottleneck* jaringan **tidak dievaluasi**. Jumlah repetisi tidak dinyatakan; variansi hanya berupa *boxplot* 60 jendela 1 menit (Fig. 8). FIRM disebut di §6 tetapi tidak dijadikan pembanding.
- **Relevansi.** Definisi rasio *throttle* kita sama dengan Autothrottle. Klaim kita bahwa *throttle* membedakan gangguan CPU dari jaringan memperluas Autothrottle ke kondisi gangguan terinjeksi. Argumen "*tracing* bisa menyesatkan" (§2.1.1) masih kualitatif di Autothrottle, sedangkan kita mengujinya secara terkontrol **[tafsiran]**.

### C.3 Sinan — Zhang dkk. (2021), ASPLOS ✅

- **Problem.** Dependensi antar-*tier* menimbulkan pelanggaran QoS berantai dan *backpressure*; efek antrean yang tertunda menyulitkan alokasi (hlm. 167; §2.3, hlm. 169).
- **Metode.** CNN memprediksi *latency* p95–p99 langkah berikutnya, lalu *Boosted Trees* (XGBoost) memprediksi peluang pelanggaran jangka panjang (§3.1–3.2, hlm. 170–171). Masukan: riwayat pemakaian resource per *tier* (CPU, memori, paket jaringan), riwayat *latency*, dan kandidat alokasi CPU. "Per-request tracing is not required" (§3.1). Aksi: batas CPU per *tier* via cgroups dengan interval keputusan 1 s (§4.1, hlm. 172; Tabel 1, hlm. 173).
- **Asumsi.** Microservice sebagian besar *stateless*, sehingga kinerja terutama ditentukan alokasi CPU (§2.1, hlm. 168). Resource lain diatur dengan aturan sederhana (§4.2, hlm. 173). Perubahan topologi menuntut CNN dimodifikasi (hlm. 173).
- **Eksperimen.** Hotel Reservation (QoS 200 ms) dan Social Network (QoS 500 ms) dari DeathStarBench. Cluster lokal (§5.1 menyebut 4 server 80-*core*, sedangkan Lampiran A.2 menyebut 2 server 88-*core*; inkonsisten) dan GCE (93 *container*). Beban Locust dengan kedatangan Poisson, pola diurnal, dan 4 campuran permintaan (§5.5). **Tidak ada injeksi gangguan atau interferensi**; variasinya berupa beban, pola, campuran permintaan, platform, dan perubahan aplikasi. Baseline: AutoScaleOpt, AutoScaleCons, PowerChief.
- **Metrik.** Peluang memenuhi QoS; alokasi CPU rata-rata dan maksimum; RMSE CNN; akurasi BT.
- **Temuan.** Hotel: hemat CPU rata-rata 25,9% (maks. 46,0%). Social Network: rata-rata 59,0% (maks. 68,1%) `[cek ulang pembanding persisnya di hlm. 175]`. RMSE CNN 14,2 ms (Hotel) dan 25,9 ms (Social) (Tabel 2, hlm. 174); akurasi BT 94,1% dan 94,6% (Tabel 3). Penjelasan dengan LIME menunjuk Redis social-graph sebagai *tier* terpenting, bukan *tier* yang paling berat CPU-nya. Penyebabnya persistensi log Redis; mematikannya "eliminated most of the latency spikes" (§5.6, hlm. 177–178).
- **Keterbatasan yang terbukti.** Tidak ada injeksi gangguan. Hanya CPU yang dikelola ML. Repetisi dan IK tidak dilaporkan. Pengumpulan data 8,7–16 jam, dan model perlu *fine-tuning* saat pindah ke GCE (hlm. 174, 176).
- **Relevansi.** Pembanding "tanpa *tracing*, berbasis ML". Studi kasus Redis menunjukkan bahwa *tier* yang tampak sibuk CPU belum tentu penyebab, sejalan dengan fenomena "pemilihan naif boros" **[tafsiran]**.

### C.4 Sage — Gan dkk. (2021), ASPLOS ✅ (dirujuk per bagian; halaman 135–151)

- **Problem.** Dependensi antar-*tier* menimbulkan *backpressure* dan pelanggaran QoS berantai (Abstrak, §1).
- **Metode.** *Causal Bayesian Network* atas graf RPC ditambah *Graphical VAE* untuk membangkitkan kontrafaktual ("seandainya service X normal") (§3.1, §3.3, §3.5). *Unsupervised*: "Sage does not require labeling training data" (§3.1).
- **Asumsi.** Graf RPC tersedia dari *tracing*. Delay jaringan didekati dengan *heartbeat probe*. Propagasi *latency* mengikuti sifat Markov. Akar masalah boleh lebih dari satu service. Nilai "normal" adalah median saat QoS terpenuhi. Cakupannya masalah *deployment*, konfigurasi, dan resource, bukan *bug* desain (§3.2, §4.2–4.3, §7.1, §7.4).
- **Atribut/sinyal.** CPU, *memory bandwidth*, *context switch*, RTT, *packet loss*, *bandwidth*, serta *latency* RPC sisi klien dan server (§3.3.1).
- **Eksperimen.** Dua topologi sintetis Thrift (**Chain** dan **Fanout**) dan tiga aplikasi DeathStarBench (Social Network, Media, Hotel); beban wrk2 *open-loop* (§5.1, §5.3). Injeksi memakai stress-ng dan tc-netem: mikrobenchmark intensif CPU, memori, disk, dan **jaringan** ke service acak, ditambah *bug* konkurensi dan *pool thread*/koneksi yang kurang (§5.3). Ada juga GCE 84 node (188 *container*) (§5.2, §6.5). Baseline: Autoscale Strict/Relax, Oracle, CauseInfer, Microscope, Seer.
- **Metrik.** Akurasi lokalisasi, *false positive/negative*, waktu, dan kepekaan terhadap *sampling*.
- **Temuan.** Akurasi ">93%" (Abstrak); FN 3–4% dan FP 3–5% (§6.1, Fig. 12). Akurasi di GCE tidak berubah (§6.5). Setelah lokalisasi, Sage bertindak: frekuensi CPU, *scale up/out*, membatasi tugas *co-located*, partisi LLC (CAT), atau partisi *bandwidth* jaringan (§4.3, §6.2).
- **Keterbatasan yang terbukti.** *Fan-out* hanya diuji sebagai topologi sintetis, dan akurasi **tidak dilaporkan per posisi panggilan**. Penulis mencatat "a single misbehaving leaf can significantly impact the end-to-end performance", yang sedikit menurunkan akurasi pada Fanout (§6.1, §6.3). Repetisi dan IK tidak disebut; eksperimen aksi berupa satu run 100 menit (§6.2). Sage tidak bisa mengenali kondisi yang belum pernah diamati (§7.4).
- **Relevansi.** Sage adalah satu-satunya paper yang dikaji yang **secara eksplisit membedakan topologi *chain* dan *fan-out***, tetapi hanya pada aplikasi sintetis dan secara agregat. Penelitian kita menguji pembedaan ini pada aplikasi nyata dan per sinyal **[tafsiran]**.

### C.5 CRISP — Zhang dkk. (2022), USENIX ATC ✅

- **Problem.** Interaksi RPC yang bersarang dan asinkron membuat kontributor *latency* ujung-ke-ujung sulit dikenali (§1, hlm. 655). *Tracing* yang ada "collect a deluge of data but provide little insight" (Abstrak).
- **Metode.** *Critical path* (CP) didefinisikan sebagai "a maximal-weight path from S to F" (§4, hlm. 658). Algoritmanya (§5.1, hlm. 659; Listing 1) mengurutkan anak menurut waktu selesai dan mengambil **anak yang selesai terakhir (LFC)** sebagai CP. Setelah itu algoritma mundur ke anak yang selesai tepat sebelum LFC mulai. Waktu yang tidak tertutup anak diatribusikan ke induk (*exclusive time*). **Anak paralel yang tumpang-tindih dengan LFC diabaikan.** Penanganan *clock skew*: lebih dari 50% *trace* menunjukkan tumpang-tindih *sibling* (P50 204 μs, maks. 1.696 μs); ambang *happensBefore* longgar 1 ms; total pemotongan waktu < 5% (§5.2, hlm. 660).
- **Asumsi.** Model data Jaeger, di mana *span* induk tidak memuat informasi dependensi *callee* (§5.1). CP tidak unik dan bisa berganti (§4).
- **Objek observasi dan atribut.** *Exclusive time* di CP per service/API, *inclusive time*, persentil P50/P95/P99 dari *Critical Calling Context Tree* (§5.1.1, §5.3).
- **Eksperimen.** Produksi Uber: ±4.000 microservice, ±40.000 *endpoint*, 400 ribu–1 juta *span*/detik (§1, §3.1). Analisis *bottom-up* atas lebih dari 1 juta *trace* butuh ±4 jam pada 32 *core* (§7.2). Statistik *trace*: rata-rata 112 *span*, panjang CP rata-rata 33 *span*, kedalaman rata-rata 8,5 (§7.2, hlm. 663). Deteksi anomali dibandingkan dengan TraceAnomaly pada 6 service; data abnormal **dibuat secara sintetis** dengan menghapus 20% node dan mengacak durasi (§7.3, hlm. 664).
- **Metrik dan temuan.** Studi kasus createOrder: decideOrderRisk menyumbang ±68% P50 ujung-ke-ujung (§2, hlm. 656). *Recall* deteksi anomali naik, misalnya 0,5 → 0,982 (Tabel 2, hlm. 664); pelatihan hingga 27,77× lebih cepat. Biaya 10 ribu *trace*: 48 s dan 2,1 GB (Tabel 1, hlm. 663).
- **Keterbatasan yang terbukti.** Tidak ada injeksi gangguan nyata dan tidak ada akurasi lokalisasi terhadap *ground truth*: "We did not use real anomalous traces for evaluation" (§7.3, hlm. 664). Tidak ada *autoscaling* (alat analisis luring). Hasil berupa satu run tanpa variansi. Penulis menyatakan CPA "not a performance analysis panacea" (§4, hlm. 658).
- **Relevansi.** Paper ini menjadi **landasan mekanistik** untuk fenomena cabang paralel. Dengan aturan LFC, hanya satu *sibling* paralel yang masuk CP. Bila beberapa *sibling* melambat merata, identitas LFC bisa berganti-ganti antar-*trace*. Hal ini memengaruhi RI (korelasi dengan T_CP) dan p99/p50 per service. Ini dugaan mekanisme yang perlu diuji, bukan klaim CRISP **[tafsiran]**. CRISP juga membandingkan diri dengan FIRM: FIRM tidak punya deployment skala industri (§8, hlm. 665).

### C.6 PBScaler — Xie dkk. (2024), IEEE TSC ✅ (dibaca dari arXiv 2303.14620v3)

- **Problem.** Anomali menjalar lewat panggilan sehingga banyak service tampak abnormal sekaligus. Pada Online Boutique, *scaling* Frontend (abnormal, tetapi bukan *bottleneck*) **tidak** menurunkan pelanggaran SLO, sedangkan *scaling* Recommend (*bottleneck*) menurunkannya (§1–2).
- **Metode.** Deteksi anomali dari P90 per *edge* (Istio/Prometheus, tiap 15 s). Lokalisasi *bottleneck* dengan **TopoRank**: potensial topologi + *personalized PageRank*, dengan bobot transisi dari korelasi Pearson maksimum antara *tail latency* dan metrik lain. Dua teratas dianggap *bottleneck*. Paper ini memakai **metrik, bukan *trace***. Sesudahnya, optimasi GA luring atas jumlah replika dengan prediktor pelanggaran SLO berbasis Random Forest.
- **Asumsi.** Beban stabil selama optimasi singkat; hanya *bottleneck* yang diubah; hanya beban *stateless*.
- **Eksperimen.** 3 mesin fisik (44 *core*), Kubernetes + Istio; Online Boutique dan Train Ticket; maksimum 8 replika. Beban: *trace* Wikipedia (1 jam) dan 5 pola emulasi berdurasi 20 menit. Evaluasi lokalisasi memakai Chaos Mesh (CPU *overload*, *memory overflow*, *network congestion*). **Evaluasi *autoscaling* hanya memakai perubahan beban.** Baseline: KHPA, MicroScaler, SHOWAR (bagian horizontal diimplementasi ulang).
- **Metrik dan temuan.** Laju pelanggaran SLO (porsi waktu P90 > SLO) dan biaya resource. Train Ticket: laju pelanggaran rata-rata ±4,96 poin lebih rendah daripada baseline. Online Boutique: terbaik pada 4 dari 6 beban; KHPA lebih baik pada beban Wiki (4,86% vs 5,69%). Akurasi lokalisasi (AC@k) hanya ada di gambar.
- **Keterbatasan yang terbukti.** Repetisi dan variansi tidak dilaporkan. Gangguan non-CPU hanya dipakai untuk menguji lokalisasi, bukan untuk menilai biaya aksi *scaling*. Posisi graf tidak dianalisis.
- **Relevansi.** **Ancaman kebaruan langsung** untuk argumen "*scaling* service abnormal yang bukan *bottleneck* itu sia-sia". Pembeda kita: (i) PBScaler memakai metrik dan PageRank, sedangkan kita menguji sinyal *trace* CP (RI, CI) dan *throttle*; (ii) PBScaler tidak mengukur biaya CPU saat *bottleneck*-nya non-CPU **[tafsiran]**.

### C.7 Fang dkk. (2026), PACMSE/FSE — studi evaluasi RCA ✅ (HTML arXiv v2)

- **Problem.** Apakah kemajuan RCA mencerminkan algoritma yang lebih baik atau *benchmark* yang terlalu sederhana?
- **Metode.** Analisis empat *benchmark* publik dan perbandingan dengan **SimpleRCA**, yaitu aturan per modalitas: metrik 3-sigma/P95, *trace* P95 ≈ 3× *baseline*, lonjakan kata kunci *error* di log. Service dengan alarm terbanyak dianggap akar masalah (§3.1.2). Penulis juga membangun kerangka pembangkit *benchmark* dengan propagasi gangguan.
- **Temuan.** 86% kasus di *dataset* lama termasuk **Tipe I** (gejala hanya di service yang disuntik) atau **Tipe II** (gejala terlalu lemah) (§3.2.3). SimpleRCA menyamai atau melampaui model mutakhir pada sebagian besar *dataset*, misalnya Nezha-TT 0,93 vs 0,87 dan RE3-TT 0,83 vs 0,50 (Tabel 2). *Dataset* baru: 1.430 kasus tervalidasi dari 9.152 injeksi, 25 jenis gangguan, TrainTicket (50 service), cluster 1 master + 6 worker. Top@1 rata-rata 11 model hanya 0,21, terbaik 0,37 (Abstrak).
- **Keterbatasan yang terbukti.** Tidak menganalisis **posisi graf** (berurutan vs paralel), hanya memakai kedalaman maksimum dan cakupan service sebagai proksi (§4). Repetisi per injeksi tidak dilaporkan. **Tidak ada *autoscaling*/aksi.** Validitas eksternal terbatas pada satu sistem (§7.1).
- **Relevansi.** Ini **ancaman kebaruan terkuat untuk bingkai "studi empiris yang menunjukkan aturan sederhana bisa menyamai metode canggih"**. Fang dkk. juga menunjukkan bahwa pola gejala (lokal vs menjalar) menentukan keberhasilan lokalisasi, sejalan dengan fenomena kita. Pembeda: fokus kita adalah sinyal pemicu *autoscaling* (bukan RCA luring), pemisahan posisi paralel vs berurutan, dan konsekuensi biaya aksi CPU **[tafsiran]**.

---

## D. Tabel perbandingan

| Paper | Problem | Method | Observable attributes | Experiment | Metrics | Findings (angka dari paper) | Limitations (terbukti dari isi) |
|---|---|---|---|---|---|---|---|
| **FIRM** (Qiu dkk., 2020) | Lonjakan *latency* akibat kontensi resource; HPA-CPU buta | CP dari *trace* + SVM(RI, CI) + RL DDPG multi-resource | *Span latency*, T_CP, RI = PCC, CI = p99/p50, utilisasi resource | DSB SN/Media/Hotel + Train-Ticket; 15 node; injeksi CPU, delay & *bandwidth* jaringan, LLC, mem-BW, I/O; acak λ = 0,33 s⁻¹ | AUC, akurasi, pelanggaran SLO, p99, *CPU limit* | AUC 0,978; akurasi 93%; SLO hingga 16× lebih baik; *CPU limit* −29–62% (hlm. 815–817) | Akurasi tidak per posisi graf atau jenis gangguan; tanpa repetisi/IK; kasus p50 ikut naik tidak dibahas |
| **Autothrottle** (Wang dkk., 2024) | *Over-provisioning* demi SLO; *trace* global tidak praktis | Rasio *throttle* per service (*Captain*) + *contextual bandit* (*Tower*); vertikal | `nr_throttled`, CPU, RPS, p99, *core* | TT/Hotel/SN; 160 & 512 *core*; beban diurnal/konstan/*noisy*/*bursty*; **tanpa injeksi gangguan** | *Core* teralokasi, pelanggaran SLO/jam | Hemat CPU hingga 26,21% (TT), 25,93% (SN); 71 → 5 pelanggaran/jam; korelasi *throttle* > utilisasi (§5.3) | Hanya CPU dan vertikal; tidak menguji *bottleneck* non-CPU; repetisi tidak dinyatakan; FIRM bukan pembanding |
| **Sinan** (Zhang dkk., 2021) | Pelanggaran QoS berantai; alokasi sulit | CNN + *Boosted Trees*; batas CPU per *tier* | CPU, memori, paket jaringan, riwayat *latency* (tanpa *trace*) | Hotel, SN; lokal + GCE; Locust; **tanpa injeksi gangguan** | P(QoS), CPU rata-rata/maks., RMSE | Hemat CPU 25,9% (Hotel), 59,0% (SN); RMSE 14,2/25,9 ms | Hanya CPU; tanpa gangguan; tanpa repetisi; perlu *fine-tuning* saat pindah platform |
| **Sage** (Gan dkk., 2021) | Akar masalah QoS berantai | CBN + GVAE kontrafaktual, *unsupervised* | CPU, mem-BW, *context switch*, RTT, *packet loss*, *latency* RPC | Chain & Fanout sintetis + DSB SN/Media/Hotel; GCE 84 node; injeksi CPU, memori, disk, **jaringan**, *bug* | Akurasi, FP/FN | Akurasi > 93%; FP 3–5%, FN 3–4% | *Fan-out* hanya sintetis; akurasi tidak per posisi; tanpa repetisi/IK |
| **CRISP** (Zhang dkk., 2022) | *Trace* banyak tetapi minim wawasan | CPA aturan LFC; *exclusive time*; CCCT | *Span start/end*, *exclusive/inclusive time*, P50/P95/P99 | Produksi Uber ±4.000 service, ±40.000 *endpoint*; anomali **sintetis** (hapus node/acak durasi) | Atribusi % *latency*, *recall*/presisi anomali, waktu proses | decideOrderRisk ±68% P50; *recall* 0,5 → 0,982 | Tanpa akurasi lokalisasi terhadap *ground truth*; tanpa *autoscaling*; anak paralel non-LFC diabaikan; satu run |
| **PBScaler** (Xie dkk., 2024) | *Scaling* service abnormal yang bukan *bottleneck* sia-sia | TopoRank (PageRank + korelasi) + GA luring + RF | P90 per *edge*, CPU, memori, beban (tanpa *trace*) | OB, TT; 44 *core*; Chaos Mesh (CPU, memori, jaringan) **hanya untuk lokalisasi**; *autoscaling* hanya pada perubahan beban | Laju pelanggaran SLO, biaya, AC@k | Pelanggaran −4,96 poin (TT); KHPA unggul pada Wiki | Tanpa repetisi; biaya aksi pada gangguan non-CPU tidak diukur; tanpa analisis posisi |
| **Fang dkk.** (2026) | *Benchmark* RCA terlalu sederhana | Analisis *benchmark* + SimpleRCA + *benchmark* baru | Metrik, *trace*, log | TrainTicket 50 service; 9.152 injeksi, 25 jenis gangguan; 11 model | Top@k, MRR, waktu | 86% kasus Tipe I/II; Top@1 rata-rata 0,21 (maks. 0,37) | Tanpa analisis posisi graf; tanpa *autoscaling*; satu sistem; repetisi tidak dilaporkan |
| *Penelitian ini* | Sinyal lokalisasi mana yang andal sebagai pemicu *autoscaling* CPU per posisi × jenis gangguan | Observasi pasif + kontrafaktual sinyal dari log; uji satu faktor intensitas | RI, CI, p99 *self-time*, rasio *throttle*, p99 ujung-ke-ujung, core·s, jeda temporal | DSB Social Network di kind; CPU stress vs delay jaringan; service berurutan vs paralel; repetisi independen dengan IK *bootstrap* | Akurasi pemilihan per sel + IK, biaya CPU, waktu pelanggaran SLO, jeda | (akan diisi) | Satu aplikasi, emulasi satu host, CPU-only |

---

## E. Research gap dan positioning (dibatasi pada 7 paper §C + 15 sumber ◐ §B.3)

### E.1 Pola keterbatasan yang terlihat

1. **Akurasi lokalisasi belum dirinci per posisi graf.** FIRM melaporkan akurasi agregat (93%, AUC 0,978) tanpa rincian per posisi atau jenis gangguan. Sage menguji *fan-out* hanya pada topologi sintetis dan melaporkan secara agregat. Fang dkk. secara eksplisit tidak menganalisis posisi graf. CRISP tidak mengukur akurasi terhadap *ground truth*.
2. **Perilaku sinyal *throttle* pada *bottleneck* non-CPU belum diuji.** Autothrottle dan Sinan tidak menyuntikkan gangguan. PBScaler menyuntikkan gangguan non-CPU hanya untuk mengevaluasi lokalisasi, bukan aksi *scaling*. Untuk PEMA hanya abstrak yang dibaca, jadi tidak bisa disimpulkan.
3. **Biaya aksi CPU yang sia-sia saat *bottleneck* non-CPU tidak diukur sebagai metrik.** FIRM memiliki aksi jaringan, sehingga pertanyaan ini tidak muncul di sana. PBScaler dan Sinan mengukur biaya total, bukan biaya per jenis gangguan.
4. **Ketidakpastian statistik jarang dilaporkan.** Dari tujuh paper §C, tidak satu pun melaporkan jumlah repetisi independen dan IK untuk metrik utamanya. (Autothrottle hanya memberi *boxplot* antarjendela dalam satu run.)
5. **Kasus "p50 ikut naik" pada CI tidak dibahas di FIRM.** Secara matematis, CI = p99/p50 tidak berubah bila p99 dan p50 naik proporsional. Ini tafsiran saya, bukan isi FIRM.

### E.2 Draf rumusan gap (untuk §4.2-D P4 dan §4.3-C P3)

> Pada literatur yang dikaji, sinyal lokalisasi *bottleneck* untuk pengelolaan resource microservices dievaluasi secara agregat, yaitu akurasi rata-rata lintas service dan jenis gangguan (Qiu dkk., 2020; Gan dkk., 2021), atau dievaluasi tanpa gangguan terinjeksi (Zhang dkk., 2021; Wang dkk., 2024). Belum ditemukan karakterisasi yang memisahkan **posisi service pada graf panggilan (berurutan vs paralel)** dan **jenis gangguan (CPU vs non-CPU)** sebagai faktor terkontrol, lalu mengukur akibatnya terhadap (i) ketepatan masing-masing sinyal (RI, CI, p99 *self-time*, rasio *throttle*) dan (ii) biaya aksi CPU yang tidak memperbaiki SLO, dengan repetisi independen dan estimasi ketidakpastian. Akibatnya, kondisi batas di mana kriteria seperti CI berhenti berlaku tidak diketahui. Kriteria tersebut tetap dipakai sebagai bagian dari kerangka lokalisasi yang lebih besar.

### E.3 Positioning

- **Jalur:** *empirical characterization*, bukan metode baru. TRIM hanya pembanding sekunder (sesuai RENCANA §3).
- **Berbeda dari FIRM/Sage:** kita tidak mengusulkan *localizer*, tetapi mengkarakterisasi **sinyal masukan**-nya per sel posisi × gangguan dan mencari *boundary* (intensitas gangguan saat CI melewati ambang).
- **Berbeda dari Autothrottle/PEMA:** kita menguji *throttle* pada kondisi yang tidak dievaluasi di sana, yaitu *bottleneck* non-CPU terinjeksi, dan pada skala horizontal/kuota dalam satu kerangka bersama sinyal *trace*.
- **Berbeda dari Fang dkk./Pham dkk.:** mereka mengevaluasi RCA luring lintas metode. Kita mengevaluasi sinyal untuk keputusan *autoscaling* daring, termasuk biaya aksi dan jeda temporal.
- **Berbeda dari PBScaler:** mereka memakai metrik dan PageRank serta mengevaluasi *autoscaling* hanya pada perubahan beban. Kita memakai sinyal *trace* CP dan *throttle* pada gangguan terinjeksi.
- **Landasan mekanisme:** aturan LFC (CRISP; Alg. 1 FIRM) dan amplifikasi ekor pada *fan-out* (Dean & Barroso, 2013) menjadi dasar hipotesis mengapa CI dan RI berperilaku berbeda pada cabang paralel.

### E.4 Prior art yang mengancam kebaruan (wajib dibahas di naskah)

| Ancaman | Apa yang sudah ada | Cara menanggapi |
|---|---|---|
| **Fang dkk. (2026)** | Studi empiris: *benchmark* terlalu sederhana dan aturan sederhana menyamai metode canggih; pola gejala menentukan hasil | Akui sebagai bingkai yang sama. Bedakan pada posisi graf, sinyal *autoscaling*, dan biaya aksi |
| **PBScaler (Xie dkk., 2024)** | Menunjukkan *scaling* service abnormal non-*bottleneck* tidak menurunkan SLO | Jangan klaim temuan "naif boros" sebagai hal baru secara umum. Kebaruannya ada pada **gangguan non-CPU + biaya core·s + sinyal *throttle* sebagai pemisah** |
| **Autothrottle (Wang dkk., 2024)** | Rasio *throttle* berkorelasi lebih kuat dengan *latency* daripada utilisasi; argumen bahwa *trace* bisa menyesatkan (§2.1.1) | Sinyal *throttle* bukan kontribusi kita. Kontribusinya adalah bukti terkontrol pada gangguan non-CPU |
| **PEMA (Hossen dkk., 2022)** ◐ | *Throttling* sebagai penanda kebutuhan CPU | Baca teks lengkap sebelum klaim apa pun tentang PEMA |
| **Sage (Gan dkk., 2021)** | Topologi Chain vs Fanout sudah diuji (sintetis); dampak satu *leaf* yang bermasalah | Pembeda: aplikasi nyata, per sinyal, per jenis gangguan, dan repetisi |
| **FIRM** | Injeksi delay jaringan pada Social Network sudah dilakukan | Pembeda: rincian per posisi dan jenis, uji *boundary* CI, serta aksi CPU-only |
| **Pham dkk. (2024)** ◐ | "No method stands out in all situations" | Sejalan; dipakai sebagai pendukung |
| **Shetty dkk. (2025)** | Menganjurkan menghapus *CPU limit*. FIRM, Autothrottle, Ursa, dan SHOWAR tidak bekerja tanpa limit (Tabel 1) | **Ancaman validitas eksternal**: sinyal *throttle* hanya ada bila *CPU limit* dipasang. Nyatakan sebagai batas keberlakuan |
| Ekivalensi matematis CI | Penelaah bisa menganggap "CI tidak berubah bila p50 ikut naik" sudah jelas dengan sendirinya | Nilai tambahnya ada pada kuantifikasi kapan p50 ikut naik (posisi × intensitas), bukan pada identitas rasionya |

### E.5 Celah literatur yang belum terjawab (tugas lanjutan)

1. Telusur sistematis karya yang mengutip FIRM, Autothrottle, dan Sage (Google Scholar "cited by"), khususnya yang mereplikasi lokalisasi FIRM.
2. Teks lengkap PEMA, SHOWAR, Erlang, TraceRCA, MicroRank, dan Eadro belum dibaca. Klaim tentang isinya terbatas pada abstrak.
3. Belum ada sumber telaah-sejawat yang mengukur perilaku CI (p99/p50) secara khusus.
4. Belum ditemukan sumber yang menyebut jenis dan posisi service DeathStarBench Social Network secara rinci (mis. *fan-out* composePost). Ambil dari kode atau dokumentasi DeathStarBench, atau dari Gan dkk. (2019) teks lengkap.
5. Halaman Sage dan Autothrottle perlu dicocokkan dengan PDF.

---

## F. Sumber yang ditolak atau dikoreksi, beserta alasan

| Sumber | Alasan |
|---|---|
| DOI 10.1109/ICSE48619.2023.00151 (tebakan untuk Eadro) | **Salah**: Crossref menunjukkan DOI ini milik *LogReducer* (Yu dkk., ICSE 2023). DOI Eadro yang benar **10.1109/ICSE48619.2023.00150** (dicek via pencarian Crossref) |
| "COLA: Collective autoscaling for cloud microservices" | Tidak ditemukan sebagai terbitan telaah-sejawat dengan judul itu (Crossref terkena *rate limit* pada kueri pertama). Pencarian kedua menemukan karya terbit penulis yang sama, **Erlang** (EuroSys '24), yang dipakai sebagai gantinya. Hubungan COLA ↔ Erlang tidak diverifikasi dan tidak dikutip |
| Dokumentasi Turner dkk. (2010) "CPU bandwidth control for CFS" (Ottawa Linux Symposium) | Tidak sempat diverifikasi; dokumentasi kernel resmi dipakai sebagai gantinya |
| Pracetak arXiv: Dashtbani & Tahvildari (2510.02585), SLO-Scaler (2608.18390), Morphis (2602.01044), ScalerEval (2504.08308), Contrast (2607.19102), *Metric Criticality Identification* (2501.03547), FC-ADL (2512.00844), RCAEval (2412.17015) | Belum ditelaah sejawat atau status terbitnya belum dicek. Hanya boleh dijadikan indikasi tren |
| "Dependency-Aware Predictive Autoscaling for Latency-Sensitive Kubernetes Microservices" (ResearchGate) | Status terbit tidak jelas |
| Artikel Medium (graceful degradation, network latency collapse) dan blog Chaos Mesh | Blog tanpa telaah sejawat |
| TraDE (Buyya dkk., PDF situs penulis) | Metadata terbit belum dicek; topiknya penjadwalan, bukan lokalisasi |
| Artikel IJESTY/IJHIT/IJISAE dari hasil pencarian | Kualitas venue belum jelas dan relevansinya rendah |

---

*Sumber web yang dipakai dalam penelusuran:* [CRISP – USENIX ATC '22](https://www.usenix.org/conference/atc22/presentation/zhang-zhizhou) · [Autothrottle PDF](https://www.usenix.org/system/files/nsdi24-wang-zibo.pdf) · [FIRM PDF](https://www.usenix.org/system/files/osdi20-qiu.pdf) · [Sage PDF](https://www.csl.cornell.edu/~delimitrou/papers/2021.asplos.sage.pdf) · [Sinan PDF](https://www.csl.cornell.edu/~delimitrou/papers/2021.asplos.sinan.pdf) · [Fang dkk. arXiv v2](https://arxiv.org/html/2510.04711v2) · [Halaman FSE 2026](https://conf.researchr.org/details/fse-2026/fse-2026-research-papers/171/Rethinking-the-Evaluation-of-Microservice-RCA-with-a-Fault-Propagation-Aware-Benchmar) · [PBScaler arXiv v3](https://arxiv.org/html/2303.14620v3) · [Pham dkk. arXiv](https://arxiv.org/abs/2408.13729) · [Huye dkk. – USENIX ATC '23](https://www.usenix.org/conference/atc23/presentation/huye) · [Dapper – Google Research](https://research.google/pubs/dapper-a-large-scale-distributed-systems-tracing-infrastructure/) · [CFS Bandwidth Control – kernel docs](https://docs.kernel.org/scheduler/sched-bwc.html) · Crossref API (`api.crossref.org/works/<doi>`) · Semantic Scholar API.
