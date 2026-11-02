# Laporan Bagian 3: Research Problem

## 1. Observasi yang mendasari

Research problem ini berangkat dari hasil eksperimen di Bagian 2 pada environment yang sama: cluster Kubernetes (kind), aplikasi cpu-bound dengan 2 pod × 0,5 core, Prometheus sebagai sistem monitoring, dan ingress-nginx sebagai pintu masuk request.

| Observasi | Bukti dari eksperimen |
|---|---|
| Latency langsung rusak saat burst | p95 melewati 100 ms hanya **1 detik** setelah beban melonjak ke 250 RPS |
| Gangguan bertahan lebih lama daripada burst | burst 120 detik menimbulkan gangguan **303–383 detik** karena antrean sekitar 16.000 request harus diselesaikan dulu |
| Metrik CPU bereaksi lambat | metrik CPU di Prometheus baru naik setengahnya setelah **23–25 detik** dan hampir penuh setelah **34–46 detik** |
| Ada sinyal lain yang lebih cepat | CPU throttling bereaksi setelah 6–12 detik; jumlah koneksi aktif di ingress-nginx setelah **3 detik** (uji 2.000 worker) |
| Jika request menumpuk di server, banyak yang gagal | pada uji 2.000 worker, **71%** request gagal saat burst karena *timeout* |

## 2. Permasalahan

Cara yang paling umum untuk menambah kapasitas di Kubernetes adalah *Horizontal Pod Autoscaler* (HPA) berbasis pemakaian CPU. HPA bersifat **reaktif**: pod baru ditambahkan setelah metrik menunjukkan beban tinggi. HPA mengecek metrik setiap 15 detik, lalu menghitung jumlah pod dari perbandingan nilai metrik terhadap target (The Kubernetes Authors, n.d.).

Dari observasi di atas, ada dua masalah jika HPA hanya mengandalkan CPU saat terjadi burst.

**Masalah 1: sinyal CPU terlambat.** Waktu sampai pod baru siap melayani kira-kira:

**jeda metrik CPU (23–46 detik) + jeda keputusan HPA (0–15 detik) + waktu pod baru menyala**

Selama waktu itu, setiap detik menambah sekitar 130 request ke antrean. Penelitian sebelumnya juga menemukan bahwa HPA berbasis CPU baru menambah pod pertama sekitar 50 detik setelah beban naik (Nguyen et al., 2020).

**Masalah 2: sinyal CPU mentok di 100%.** Pemakaian CPU tidak bisa melebihi batasnya. Saat beban dua kali kapasitas, CPU tetap terbaca 100%, bukan 200%. Akibatnya HPA tidak tahu seberapa besar kekurangan kapasitas yang sebenarnya, sehingga pod ditambah sedikit demi sedikit (misalnya 2 → 3 → 5 → 8), dan setiap langkah menunggu siklus berikutnya.

Sebaliknya, jumlah request yang masuk (RPS di ingress) atau jumlah koneksi aktif bisa langsung menunjukkan besarnya beban. Dari angka itu jumlah pod yang dibutuhkan bisa dihitung sekaligus.

## 3. Research problem

> Pada aplikasi cpu-bound di Kubernetes yang dibatasi CPU, workload burst yang melebihi kapasitas langsung menaikkan latency, dan gangguannya bertahan 2,5–3,2 kali lebih lama daripada burst karena request menumpuk di antrean. Autoscaling reaktif berbasis CPU (HPA) membutuhkan waktu untuk menambah pod karena metrik CPU terlambat 23–46 detik dan nilainya tertahan di 100%, sehingga selama itu banyak request mengalami latency tinggi atau gagal. Di sisi lain, sinyal berbasis request yang masuk (koneksi aktif dan RPS di ingress) sudah bereaksi dalam hitungan detik. **Belum diketahui seberapa besar penggunaan sinyal tersebut sebagai pemicu autoscaling dapat mengurangi gangguan akibat burst dibanding HPA berbasis CPU, dan berapa tambahan resource yang dibutuhkan.**

Research problem ini termasuk kategori **autoscaling**, dan berkaitan dengan **observability** (pemilihan metrik yang tepat) serta **SLA/QoS management** (menjaga latency di bawah target).

## 4. Research question

**Pertanyaan utama:**

> Bagaimana mendeteksi workload burst lebih awal menggunakan sinyal berbasis request (koneksi aktif atau RPS di ingress) sehingga pod tambahan dapat dialokasikan sebelum aplikasi mengalami penurunan kinerja yang panjang, dan seberapa besar perbaikannya dibanding HPA berbasis CPU?

**Pertanyaan turunan:**

| No. | Pertanyaan | Yang diukur |
|---|---|---|
| RQ1 | Sinyal mana yang paling tepat sebagai pemicu jika dinilai dari data (kekuatan hubungan dengan latency, *lead time*, dan tidak mentok saat kelebihan beban), dan apakah sinyal itu sering memberi alarm palsu saat tidak ada burst? | korelasi Spearman, *lead time* tiap sinyal, perilaku sinyal di atas kapasitas; jumlah penambahan pod yang tidak perlu |
| RQ2 | Seberapa besar autoscaling berbasis sinyal request mengurangi lama gangguan, ukuran antrean, dan request gagal dibanding HPA berbasis CPU? | lama gangguan, antrean terbesar, % request gagal, lama latency di atas target |
| RQ3 | Berapa tambahan resource yang dipakai? | jumlah pod × lama pemakaian (pod-detik) |

**Hipotesis awal:**

- Sinyal berbasis request mendeteksi burst minimal 10 detik lebih cepat daripada CPU.
- Autoscaling berbasis sinyal request mengurangi lama gangguan minimal 30% dibanding HPA berbasis CPU.
- Pemakaian resource-nya tidak lebih besar, karena pod langsung ditambah dalam jumlah yang tepat, bukan bertahap.

## 5. Hubungan dengan technical environment

Research problem ini bisa diuji langsung di environment yang sudah berjalan:

| Kebutuhan penelitian | Yang sudah ada di environment | Yang perlu ditambahkan |
|---|---|---|
| Aplikasi dan beban burst | aplikasi cpu-bound dan load generator dengan skenario burst | jumlah worker load generator dinaikkan ke ≥ 2.000 agar semua request sampai ke server (sudah diuji 1 kali) |
| Sinyal CPU | Prometheus (cAdvisor) | metrics-server, yang dipakai HPA dan belum terpasang |
| Sinyal request | metrik ingress-nginx: RPS dan koneksi aktif | adapter agar HPA bisa membaca metrik Prometheus (prometheus-adapter atau KEDA) |
| Autoscaling | Kubernetes HPA | konfigurasi HPA untuk tiap jenis sinyal |
| Pengukuran hasil | skrip pengumpulan data dan analisis dari Bagian 1–2 | mencatat jumlah pod dari waktu ke waktu |

## 6. Perkiraan awal dengan model sederhana

Sebelum menjalankan eksperimen, kami membuat model simulasi sederhana untuk memperkirakan hasilnya. Model ini menghitung antrean per detik dan mengikuti aturan HPA (cek setiap 15 detik, target CPU 70%, maksimal 8 pod, pod baru siap 10 detik setelah diputuskan). Tanpa autoscaling, model memperkirakan gangguan 304 detik; hasil ukur sebenarnya 303–316 detik, jadi model cukup sesuai.

| Skenario (hasil model, **bukan hasil ukur**) | Lama gangguan | Pemakaian resource (pod-detik) |
|---|---:|---:|
| Tanpa autoscaling | 304 detik | 1.800 |
| HPA berbasis CPU | 97–121 detik | 4.095–4.155 |
| HPA berbasis RPS ingress | 52 detik | 3.810 |

Model ini menunjukkan dua hal. Pertama, HPA berbasis CPU sudah jauh lebih baik daripada tanpa autoscaling, sehingga pertanyaannya bukan "perlu autoscaling atau tidak", tetapi "sinyal mana yang dipakai". Kedua, HPA berbasis RPS diperkirakan memangkas gangguan sekitar setengahnya tanpa memakai resource lebih banyak. Model ini masih punya asumsi yang perlu dibuktikan, misalnya kapasitas naik sebanding dengan jumlah pod.

## 7. Studi literatur

Penelusuran dilakukan pada 19 Oktober 2026 melalui Google Scholar, Crossref, dan situs penerbit (ACM, IEEE, USENIX, MDPI). Kata kunci yang dipakai antara lain *Kubernetes HPA custom metrics*, *autoscaling burst*, *concurrency-based autoscaling*, dan *overload control*. Setiap sumber di bawah dicek keberadaannya melalui DOI atau halaman resmi penerbit. Literatur dikelompokkan menjadi lima tema.

### 7.1 Autoscaling reaktif dan proaktif

Survei autoscaling membagi pendekatan menjadi **reaktif** (bertindak setelah metrik melewati ambang) dan **proaktif** (memperkirakan kebutuhan sebelum beban datang) (Lorido-Botran et al., 2014; Qu et al., 2018). HPA di Kubernetes termasuk reaktif (The Kubernetes Authors, n.d.).

Pendekatan proaktif umumnya memprediksi beban dari pola sebelumnya, misalnya Chameleon (Bauer et al., 2019) dan autoscaler proaktif untuk Kubernetes (Ju et al., 2021). Kelemahannya, burst yang datang tiba-tiba tidak punya pola sebelumnya. Karena itu, Urgaonkar et al. (2008) menggabungkan metode prediktif dan reaktif untuk skala waktu panjang dan pendek, lalu mengujinya pada lonjakan mendadak (*flash crowd*) yang menggandakan beban. Chameleon juga tetap memakai mekanisme reaktif sebagai cadangan (Bauer et al., 2019).

**Kaitan dengan penelitian ini:** untuk burst mendadak, yang bisa diperbaiki adalah kecepatan mekanisme reaktif, terutama sinyal yang dipakai.

### 7.2 Dampak burst terhadap kinerja

Mi et al. (2009) menyatakan bahwa burst adalah karakteristik beban yang umum dan sangat merusak kinerja yang dirasakan pengguna, tetapi banyak benchmark tidak menyediakan cara untuk menguji burst. Karena itu, skenario burst yang terkendali seperti di Bagian 1 penting untuk evaluasi.

Saat sistem kelebihan beban, *timeout* dan pekerjaan yang sia-sia dapat membuat sistem sulit pulih (Bronson et al., 2021; Huang et al., 2022). Hal ini sesuai dengan uji 2.000 worker di Bagian 2, ketika 71% request gagal karena *timeout*.

### 7.3 Sinyal pemicu autoscaling

| Penelitian | Sinyal yang dipakai | Temuan utama | Bedanya dengan penelitian ini |
|---|---|---|---|
| Nguyen et al. (2020) | CPU (metrics-server) vs laju request HTTP (Prometheus) | HPA berbasis CPU baru menambah pod pertama sekitar detik ke-50, sedangkan metrik request bereaksi lebih cepat | Beban diuji dari tinggi ke rendah (±1.800 lalu ±600 request/detik), bukan lonjakan dari beban rendah; metrik request memakai rata-rata 1 menit |
| Knative (Knative Authors, n.d.) | jumlah request bersamaan (*concurrency*) | ada mode cepat (*panic mode*) dengan jendela 6 detik saat trafik naik 2× kapasitas | dipakai di platform serverless Knative, bukan HPA standar |
| Baarzi & Kesidis (2021), SHOWAR | antrean penjadwal CPU di kernel (eBPF *run queue latency*) | sinyal tingkat kernel dipakai untuk menentukan jumlah replika, memperbaiki latency p99 sekitar 20% | butuh eBPF; penelitian ini memakai metrik yang sudah ada di Prometheus |
| Wang et al. (2024), Autothrottle | rasio *CPU throttling* | throttling lebih berkaitan dengan latency daripada pemakaian CPU | dipakai untuk mengatur batas CPU (vertikal), bukan menambah pod |
| Ghosh et al. (2024), SurgeGuard | *slack* latency antar-microservice | mekanisme yang ada terlambat mendeteksi pelanggaran QoS saat lonjakan beban, sehingga responsnya terlambat dan resource berlebih | fokus pada rantai microservice; penelitian ini satu layanan di Kubernetes |
| Marković et al. (2026) | latency di ingress NGINX melalui Prometheus dan HPA | dalam simulasi, scaling pertama terjadi setelah ±12–15 detik, dibanding ±90 detik pada HPA berbasis CPU | **hanya simulasi Python**; penulisnya menyebut pengujian di cluster Kubernetes nyata sebagai pekerjaan lanjutan |

Penelitian-penelitian ini sepakat bahwa **CPU bukan sinyal tercepat** saat beban melonjak. Sinyal yang lebih dekat ke request (laju request, concurrency, latency di ingress) atau ke antrean CPU (run queue, throttling) bereaksi lebih awal.

### 7.4 Alternatif selain menambah pod

Selain autoscaling, kelebihan beban juga bisa ditangani dengan *admission control* atau *load shedding*, yaitu menolak sebagian request saat server penuh. DAGOR, yang dipakai di WeChat, memantau beban tiap layanan dan membuang request saat terjadi kelebihan beban (Zhou et al., 2018). Pendekatan ini menjaga request yang diterima tetap cepat, tetapi sebagian request ditolak. Penelitian ini memilih autoscaling karena tujuannya melayani semua request, tetapi admission control bisa menjadi pembanding di penelitian lanjutan.

### 7.5 Memilih sinyal pemicu berdasarkan data

RQ1 menanyakan sinyal mana yang paling tepat dipakai sebagai pemicu. Beberapa penelitian sudah memilih metrik secara otomatis dari data, bukan berdasarkan dugaan:

| Penelitian | Cara memilih metrik | Hasil | Bedanya dengan penelitian ini |
|---|---|---|---|
| Chen et al. (2023); Chen (2025), RCorrPolicy | korelasi Spearman antarmetrik pada waktu yang sama; metrik yang korelasinya melewati ambang dipakai sebagai masukan prediksi | dengan pemilihan ini, galat prediksi (NRMSE) salah satu model turun dari 16% ke 9,2% | dipakai untuk **prediksi** beban, bukan untuk memicu scaling; tidak memperhitungkan jeda waktu antarmetrik |
| Thalheim et al. (2017), Sieve | mengelompokkan metrik, lalu menguji hubungan sebab-akibat antarmetrik dengan *Granger causality* yang memperhitungkan jeda waktu | pada aplikasi ShareLaTeX, pemicu metrik request (rata-rata request HTTP) dibanding pemicu CPU: pelanggaran SLA turun dari 188 ke 70, aksi scaling turun dari 32 ke 21, tetapi rata-rata pemakaian CPU per komponen naik dari 5,98 ke 9,26 | tidak menguji burst mendadak dan tidak mengukur lama gangguan setelah burst |
| Casalicchio (2019) | membandingkan ukuran pemakaian CPU *relatif* (bagian milik container) dan *absolut* (pemakaian nyata di host) untuk aplikasi CPU-intensive di Kubernetes | kedua ukuran bisa bernilai sangat berbeda dan memengaruhi keputusan scaling | fokus pada jenis ukuran CPU, bukan sinyal berbasis request |
| Taherizadeh & Stankovski (2019) | menggabungkan metrik infrastruktur dan aplikasi dengan ambang yang berubah-ubah | lebih baik dari 7 metode lain, termasuk HPA, dalam response time dan jumlah container | tidak membahas kecepatan reaksi tiap sinyal |
| Wang et al. (2024), Autothrottle | membandingkan korelasi throttling dan pemakaian CPU terhadap latency | throttling lebih berkorelasi dengan latency | dipakai untuk scaling vertikal |

Chen (2025) juga menyebut bahwa mengubah data telemetri menjadi sinyal yang benar-benar bisa dipakai pengendali (*telemetry-to-control*) masih menjadi tantangan terbuka.

**Catatan penting dari data kami:** korelasi pada waktu yang sama bisa menyesatkan. Pada skenario ramp, pemakaian CPU sangat berkorelasi dengan latency karena keduanya naik bersama, tetapi metrik CPU baru terlihat jenuh 20–32 detik *setelah* latency rusak. Karena itu, pemilihan sinyal pemicu perlu memakai tiga kriteria sekaligus:

1. **kekuatan hubungan** dengan latency atau antrean (korelasi Spearman);
2. ***lead time*:** berapa detik sinyal berubah *sebelum* latency melewati target (korelasi dengan jeda waktu atau uji respons langkah);
3. **tidak mentok:** apakah nilai sinyal terus naik ketika beban melebihi kapasitas. Pemakaian CPU tertahan di 100%, sedangkan koneksi aktif dan antrean terus naik.

### 7.6 Celah penelitian

Dari penelusuran di atas, kami belum menemukan penelitian yang:

1. **mengukur langsung keterlambatan tiap sinyal** (CPU, throttling, koneksi aktif, RPS di ingress) di pipeline metrik Kubernetes standar saat terjadi burst. Angka keterlambatan yang kami temukan berasal dari blog praktisi, bukan penelitian yang ditinjau sejawat;
2. **menguji sinyal ingress di cluster nyata.** Penelitian yang paling mirip (Marković et al., 2026) baru berupa simulasi;
3. **membahas pengaruh letak antrean** (di client atau di server) terhadap kegunaan sinyal berbasis request. Di Bagian 2, RPS di ingress tidak naik saat antrean tertahan di load generator;
4. **mengukur lama gangguan setelah burst selesai** (waktu menghabiskan antrean) sebagai ukuran utama, bukan hanya latency saat burst;
5. **memilih sinyal pemicu autoscaling dengan tiga kriteria sekaligus** (kekuatan hubungan, *lead time*, dan tidak mentok saat kelebihan beban). Penelitian yang ada memakai korelasi tanpa jeda waktu (Chen et al., 2023) atau Granger causality (Thalheim et al., 2017), tetapi belum menilai apakah sinyal tertahan di batas atas saat burst.

Ide memakai sinyal berbasis request untuk autoscaling sendiri **bukan hal baru** (Nguyen et al., 2020; Knative Authors, n.d.). Kontribusi penelitian ini adalah pengukuran dan perbandingan terkontrol di cluster Kubernetes nyata untuk kelima celah di atas. Pendekatannya lebih tepat disebut reaktif dengan sinyal yang lebih awal, bukan prediksi. Penelusuran ini masih terbatas, sehingga sebelum presentasi sebaiknya dicek lagi di IEEE Xplore dan ACM Digital Library.

## 8. Rencana pembuktian

- **Perbandingan:** (a) tanpa autoscaling, (b) HPA berbasis CPU, (c) HPA berbasis koneksi aktif, (d) HPA berbasis RPS ingress.
- **Beban:** burst 250 RPS selama 120 detik (sama dengan Bagian 1), ditambah variasi besar dan lama burst. Beban tetap (constant) dipakai untuk mengecek alarm palsu.
- **Pengulangan:** minimal 5 kali per kombinasi, dengan urutan acak.
- **Metrik:** lama gangguan, antrean terbesar, % request gagal, latency p95, waktu sampai pod tambahan siap, dan pod-detik.
- **Persiapan:** pasang metrics-server dan prometheus-adapter/KEDA, samakan *request* dan *limit* CPU pod (500m), tambahkan *readiness probe*, dan gunakan ≥ 2.000 worker load generator.

## 9. Kesimpulan

Eksperimen menunjukkan bahwa burst merusak latency dalam 1 detik, sedangkan metrik CPU yang dipakai HPA baru bereaksi setelah 23–46 detik dan tertahan di 100%. Karena itu, research problem yang kami rumuskan adalah bagaimana mendeteksi burst lebih awal dengan sinyal berbasis request agar pod tambahan datang sebelum gangguan menjadi panjang, serta seberapa besar manfaat dan biayanya dibanding HPA berbasis CPU.

## Daftar Pustaka

Baarzi, A. F., & Kesidis, G. (2021). SHOWAR: Right-sizing and efficient scheduling of microservices. In *Proceedings of the ACM Symposium on Cloud Computing (SoCC '21)* (pp. 427–441). Association for Computing Machinery. https://doi.org/10.1145/3472883.3486999

Bauer, A., Herbst, N., Spinner, S., Ali-Eldin, A., & Kounev, S. (2019). Chameleon: A hybrid, proactive auto-scaling mechanism on a level-playing field. *IEEE Transactions on Parallel and Distributed Systems, 30*(4), 800–813. https://doi.org/10.1109/TPDS.2018.2870389

Bronson, N., Aghayev, A., Charapko, A., & Zhu, T. (2021). Metastable failures in distributed systems. In *Proceedings of the Workshop on Hot Topics in Operating Systems (HotOS '21)* (pp. 221–227). Association for Computing Machinery. https://doi.org/10.1145/3458336.3465286

Casalicchio, E. (2019). A study on performance measures for auto-scaling CPU-intensive containerized applications. *Cluster Computing, 22*(3), 995–1006. https://doi.org/10.1007/s10586-018-02890-1

Chen, M. (2025). *Demand prediction and service scaling methods for microservices in dynamic computing environments* [Disertasi doktoral, The University of Melbourne]. https://clouds.cis.unimelb.edu.au/students/MingPhDThesis2025.pdf

Chen, M., Read, M. R., Arroba, P., & Buyya, R. (2023). EN-Beats: A novel ensemble learning-based method for multiple resource predictions in cloud. In *2023 IEEE 16th International Conference on Cloud Computing (CLOUD)* (pp. 144–154). IEEE. https://doi.org/10.1109/CLOUD60044.2023.00025

Ghosh, A., Yadwadkar, N. J., & Erez, M. (2024). Fast and efficient scaling for microservices with SurgeGuard. In *SC24: International Conference for High Performance Computing, Networking, Storage and Analysis* (pp. 1–15). IEEE. https://doi.org/10.1109/SC41406.2024.00103

Huang, L., Magnusson, M., Muralikrishna, A. B., Estyak, S., Isaacs, R., Aghayev, A., Zhu, T., & Charapko, A. (2022). Metastable failures in the wild. In *16th USENIX Symposium on Operating Systems Design and Implementation (OSDI 22)* (pp. 73–90). USENIX Association. https://www.usenix.org/conference/osdi22/presentation/huang-lexiang

Ju, L., Singh, P., & Toor, S. (2021). Proactive autoscaling for edge computing systems with Kubernetes. In *Proceedings of the 14th IEEE/ACM International Conference on Utility and Cloud Computing Companion* (pp. 1–8). Association for Computing Machinery. https://doi.org/10.1145/3492323.3495588

Knative Authors. (n.d.). *Additional autoscaling configuration for Knative Pod Autoscaler*. Knative Documentation. Diakses 16 Oktober 2026, dari https://knative.dev/docs/serving/autoscaling/kpa-specific/

Lorido-Botran, T., Miguel-Alonso, J., & Lozano, J. A. (2014). A review of auto-scaling techniques for elastic applications in cloud environments. *Journal of Grid Computing, 12*(4), 559–592. https://doi.org/10.1007/s10723-014-9314-7

Marković, M., Soleša, D., & Karabašević, D. (2026). A simulation-based latency-aware autoscaling model for LMS platforms in Kubernetes environments. *Electronics, 15*(11), Article 2336. https://doi.org/10.3390/electronics15112336

Mi, N., Casale, G., Cherkasova, L., & Smirni, E. (2009). Injecting realistic burstiness to a traditional client-server benchmark. In *Proceedings of the 6th International Conference on Autonomic Computing (ICAC '09)* (pp. 149–158). Association for Computing Machinery. https://doi.org/10.1145/1555228.1555267

Nguyen, T.-T., Yeom, Y.-J., Kim, T., Park, D.-H., & Kim, S. (2020). Horizontal pod autoscaling in Kubernetes for elastic container orchestration. *Sensors, 20*(16), Article 4621. https://doi.org/10.3390/s20164621

Qu, C., Calheiros, R. N., & Buyya, R. (2018). Auto-scaling web applications in clouds: A taxonomy and survey. *ACM Computing Surveys, 51*(4), 1–33. https://doi.org/10.1145/3148149

Taherizadeh, S., & Stankovski, V. (2019). Dynamic multi-level auto-scaling rules for containerized applications. *The Computer Journal, 62*(2), 174–197. https://doi.org/10.1093/comjnl/bxy043

Thalheim, J., Rodrigues, A., Akkus, I. E., Bhatotia, P., Chen, R., Viswanath, B., Jiao, L., & Fetzer, C. (2017). Sieve: Actionable insights from monitored metrics in distributed systems. In *Proceedings of the 18th ACM/IFIP/USENIX Middleware Conference* (pp. 14–27). Association for Computing Machinery. https://doi.org/10.1145/3135974.3135977

The Kubernetes Authors. (n.d.). *Horizontal Pod Autoscaling*. Kubernetes Documentation. Diakses 16 Oktober 2026, dari https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/

Urgaonkar, B., Shenoy, P., Chandra, A., Goyal, P., & Wood, T. (2008). Agile dynamic provisioning of multi-tier Internet applications. *ACM Transactions on Autonomous and Adaptive Systems, 3*(1), 1–39. https://doi.org/10.1145/1342171.1342172

Wang, Z., Li, P., Liang, C.-J. M., Wu, F., & Yan, F. Y. (2024). Autothrottle: A practical bi-level approach to resource management for SLO-targeted microservices. In *21st USENIX Symposium on Networked Systems Design and Implementation (NSDI 24)* (pp. 149–165). USENIX Association. https://www.usenix.org/conference/nsdi24/presentation/wang-zibo

Zhou, H., Chen, M., Lin, Q., Wang, Y., She, X., Liu, S., Gu, R., Ooi, B. C., & Yang, J. (2018). Overload control for scaling WeChat microservices. In *Proceedings of the ACM Symposium on Cloud Computing (SoCC '18)* (pp. 149–161). Association for Computing Machinery. https://doi.org/10.1145/3267809.3267823
