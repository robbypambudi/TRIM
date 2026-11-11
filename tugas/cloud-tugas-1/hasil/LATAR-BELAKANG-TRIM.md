# TRIM: Trace-Guided, Saturation-Gated Autoscaling to Reduce Over-Provisioning in Kubernetes Microservices

## Latar Belakang (draf)

Aplikasi *cloud* modern banyak dibangun dengan arsitektur *microservices*. Satu permintaan pengguna diproses oleh puluhan service kecil yang saling memanggil, sebagian **berurutan** dan sebagian **paralel** (Dragoni dkk., 2017; Gan dkk., 2019). Arsitektur ini memudahkan pengembangan dan *scaling* per komponen, tetapi menyulitkan pengelolaan resource. Ketika *latency* akhir melanggar *Service Level Objective* (SLO), sulit diketahui service mana yang sebenarnya menjadi penyebab.

Mekanisme bawaan Kubernetes, *Horizontal Pod Autoscaler* (HPA), menambah replika berdasarkan pemakaian CPU setiap service secara terpisah (Kubernetes, t.t.). HPA tidak melihat hubungan antarservice, sehingga dapat menambah resource di service yang sibuk tetapi tidak menentukan *latency*, atau terlambat bereaksi terhadap service yang menentukan. Akibatnya, resource sering dialokasikan berlebih (*over-provisioning*) demi menjaga SLO. Praktik ini sudah lama dilaporkan sebagai sumber rendahnya utilisasi klaster (Delimitrou & Kozyrakis, 2014; Rzadca dkk., 2020). Alokasi berlebih berarti biaya lebih tinggi dan, secara tidak langsung, konsumsi energi pusat data yang lebih besar (Masanet dkk., 2020) [PERLU SUMBER: kaitan langsung antara alokasi CPU berlebih di Kubernetes dan konsumsi energi].

FIRM (Qiu dkk., 2020) menawarkan pendekatan yang lebih cermat. FIRM membaca *distributed trace* untuk menemukan **critical path**, yaitu rangkaian panggilan yang menentukan *latency* akhir. FIRM lalu memilih service yang akan diberi resource dengan dua ukuran: *Relative Importance* (RI), yaitu seberapa kuat *latency* sebuah service berkorelasi dengan *latency* akhir, dan *Congestion Intensity* (CI), yaitu rasio p99/p50 *latency* service tersebut. Service dipilih bila keduanya tinggi.

Kami mereplikasi lokalisasi ala FIRM dalam skala kecil pada dua aplikasi DeathStarBench, Hotel Reservation dan Social Network, dengan total 195 run sah. Ada tiga temuan:

1. Lokalisasi berbasis *trace* jauh lebih baik daripada HPA. Pada gangguan CPU, porsi waktu pelanggaran SLO turun dari sekitar 0,69 menjadi sekitar 0,25.
2. **Kriteria CI pada FIRM gagal ketika service di cabang paralel melambat secara merata.** p50 ikut naik sehingga rasio p99/p50 tetap kecil, dan service yang bermasalah tersaring. Akurasi pemilihan FIRM hanya 0,18, padahal RI saja mencapai 0,97.
3. Pemilihan naif (service dengan p99 terbesar) memang tepat pada gangguan CPU, tetapi **terus menambah CPU pada gangguan non-CPU** (*delay* jaringan). Biaya CPU tambahannya hampir lima kali lebih besar (388 vs 79 core·detik) tanpa perbaikan SLO sedikit pun.

Temuan ini menunjukkan bahwa autoscaling yang tepat sasaran harus menjawab **dua pertanyaan berbeda**: (a) service mana yang **menentukan** *latency* akhir, dan (b) apakah menambah CPU **akan menolong** service itu. FIRM menjawab (a) dengan baik melalui RI, tetapi kriteria CI-nya bukan jawaban yang tepat untuk (b). Pendekatan naif dan HPA tidak menjawab keduanya.

Penelitian ini mengusulkan **TRIM**. TRIM memilih service berdasarkan RI dari *critical path* (*trace-guided*), lalu hanya menambah CPU bila service itu benar-benar kekurangan CPU, yang ditandai oleh *CPU throttling* (*saturation-gated*). Dengan dua syarat ini, TRIM diharapkan menjaga SLO setara pendekatan terbaik sekaligus mengurangi alokasi resource yang sia-sia.

## Rumusan masalah (draf)

1. Seberapa akurat lokalisasi ala FIRM (RI + CI) dibanding pemilihan naif dan HPA dalam memilih service yang perlu diberi resource, pada alur berurutan dan paralel?
2. Apakah TRIM menurunkan pelanggaran SLO dibanding FIRM pada gangguan di service paralel?
3. Apakah TRIM mengurangi *over-provisioning* (biaya CPU tambahan dan alokasi tidak terpakai) dibanding pemilihan naif dan pemilihan berbasis *throttling* saja, tanpa memperlambat deteksi?

> **Catatan status:** Rumusan masalah 1 sudah terjawab oleh Eksperimen 1–2. Rumusan masalah 2–3 baru akan dijawab oleh Eksperimen 3 (belum dijalankan). Kalimat tentang hasil TRIM di atas masih berupa **harapan**. Ubah menjadi klaim hanya bila data Eksperimen 3 mendukung.

## Daftar Pustaka

Delimitrou, C., & Kozyrakis, C. (2014). Quasar: Resource-efficient and QoS-aware cluster management. *Proceedings of the 19th International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS '14)*, 127–144. https://doi.org/10.1145/2541940.2541941

Dragoni, N., Giallorenzo, S., Lluch Lafuente, A., Mazzara, M., Montesi, F., Mustafin, R., & Safina, L. (2017). Microservices: Yesterday, today, and tomorrow. Dalam M. Mazzara & B. Meyer (Ed.), *Present and ulterior software engineering* (hlm. 195–216). Springer. https://doi.org/10.1007/978-3-319-67425-4_12

Gan, Y., Zhang, Y., Cheng, D., Shetty, A., Rathi, P., Katarki, N., Bruno, A., Hu, J., Ritchken, B., Jackson, B., Hu, K., Pancholi, M., He, Y., Clancy, B., Colen, C., Wen, F., Leung, C., Wang, S., Zaruvinsky, L., … Delimitrou, C. (2019). An open-source benchmark suite for microservices and their hardware-software implications for cloud & edge systems. *Proceedings of the 24th International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS '19)*, 3–18. https://doi.org/10.1145/3297858.3304013 [PERLU VERIFIKASI: urutan lengkap nama penulis]

Kubernetes. (t.t.). *Horizontal Pod Autoscaling*. Diakses 11 November 2026, dari https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/

Masanet, E., Shehabi, A., Lei, N., Smith, S., & Koomey, J. (2020). Recalibrating global data center energy-use estimates. *Science, 367*(6481), 984–986. https://doi.org/10.1126/science.aba3758

Qiu, H., Banerjee, S. S., Jha, S., Kalbarczyk, Z. T., & Iyer, R. K. (2020). FIRM: An intelligent fine-grained resource management framework for SLO-oriented microservices. *Proceedings of the 14th USENIX Symposium on Operating Systems Design and Implementation (OSDI '20)*, 805–825. USENIX Association.

Rzadca, K., Findeisen, P., Swiderski, J., Zych, P., Broniek, P., Kusmierek, J., Nowak, P., Strack, B., Witusowski, P., Hand, S., & Wilkes, J. (2020). Autopilot: Workload autoscaling at Google. *Proceedings of the Fifteenth European Conference on Computer Systems (EuroSys '20)*, Article 16. https://doi.org/10.1145/3342195.3387524 [PERLU VERIFIKASI: urutan lengkap nama penulis]
