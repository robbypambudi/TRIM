# Laporan Bagian 2: Fenomena Workload → Resource → Application Performance

*Draf, 19 Oktober 2026. Versi ringkas dari `BAGIAN-2-fenomena.md`; semua angka berasal dari berkas CSV di `hasil/analisis/output-bagian2/`.*

## 1. Pendahuluan

Bagian ini menganalisis hasil eksperimen dari Bagian 1 untuk mencari fenomena pada hubungan *workload* (beban kerja), *resource* (sumber daya), dan *application performance* (kinerja aplikasi).

Sistem yang diuji adalah aplikasi **cpu-bound** di cluster Kubernetes (kind). Aplikasi berjalan dengan **2 pod**, masing-masing dibatasi **0,5 core CPU**, sehingga totalnya 1 core. Tidak ada *autoscaling* (penambahan pod otomatis), jadi jumlah pod selalu tetap 2.

Tiga skenario beban dijalankan, masing-masing 6 kali (3 kali pada percobaan v1 dan 3 kali pada percobaan v2):

| Skenario | Pola beban | Durasi |
|---|---|---|
| Constant | tetap 100 request per detik (RPS) | 300 detik |
| Ramp | naik perlahan dari 10 ke 300 RPS | 600 detik |
| Burst | 30 RPS, melonjak ke 250 RPS selama 120 detik (detik 180–300), lalu kembali ke 30 RPS | 600 detik |

Metrik yang dipakai:

| Kelompok | Metrik | Sumber |
|---|---|---|
| Workload | beban yang dikirim (`target_rps`) | load generator |
| Resource | pemakaian CPU, *CPU throttling* (berapa sering CPU pod ditahan karena jatahnya habis) | Prometheus (cAdvisor) |
| Performance | *latency* p95 (waktu respons 95% request), *throughput* (request sukses per detik), request gagal | load generator dan ingress-nginx |

Dari data tersebut kami menemukan tiga fenomena. Fenomena 2 adalah temuan utama.

## 2. Fenomena 1: Latency melonjak tajam setelah CPU hampir penuh

![Fenomena 1](analisis/output-bagian2/fenomena-1-ramp.png)

### 2.1 Apa yang terjadi?

Pada skenario ramp, pemakaian CPU naik **sebanding** dengan beban. Setiap request memakai CPU yang hampir sama, yaitu 7,7–7,9 ms. Namun, latency **tidak** naik sebanding. Latency hampir tidak berubah sampai CPU sekitar 80%, lalu melonjak tajam ketika CPU mendekati 100%.

Data median dari 5 ramp:

| Beban (RPS) | Pemakaian CPU | CPU throttling | Latency p95 | Kenaikan latency |
|---:|---:|---:|---:|---:|
| 80–85 | 64% | 4% | 12 ms | 1× |
| 100–105 | 82% | 20% | 22 ms | 1,8× |
| 110–115 | 89% | 43% | 38 ms | 3× |
| 115–120 | 96% | 68% | 59 ms | 5× |
| 120–125 | 98% | 85% | 259 ms | 21× |
| 125–130 | 99% | 97% | 843 ms | 69× |
| 130–135 | 100% | 100% | 1.792 ms | 146× |

Dari tabel terlihat bahwa kenaikan beban dari 115 ke 125 RPS (kurang dari 10%) membuat latency naik dari 59 ms menjadi 259 ms. Setelah titik ini, *throughput* berhenti di 108–120 RPS walaupun beban terus dinaikkan sampai 300 RPS. Kelebihan request tidak dilayani dan menumpuk dalam antrean.

### 2.2 Pada kondisi apa fenomena ini terjadi?

Fenomena ini terjadi ketika beban mendekati **kapasitas** aplikasi. Kapasitas ditentukan oleh batas CPU: 1 core ÷ ±7,8 ms per request ≈ 127–130 RPS secara teori, dan sekitar 120 RPS menurut hasil ukur.

Kami menyebut titik ketika latency mulai rusak sebagai *knee* (titik patah), yaitu saat p95 melewati 100 ms dan tidak turun lagi selama minimal 30 detik.

| Run | Beban saat knee | Latency p95 sebelum → sesudah knee |
|---|---:|---|
| v1 r1 | 123,1 RPS | 14 ms → 4,4 s |
| v1 r2 | 121,7 RPS | 14 ms → 4,4 s |
| v1 r3 | 120,7 RPS | 16 ms → 2,7 s |
| v2 r1 | 121,7 RPS | 13 ms → 3,2 s |
| v2 r2 | 123,6 RPS | 14 ms → 3,4 s |
| v2 r3 | 97,5 RPS | 15 ms → 4,9 s |

Lima dari enam run patah pada beban yang hampir sama (120,7–123,6 RPS). Run v2 r3 patah lebih awal; hal ini dibahas di Fenomena 3.

CPU throttling sudah mulai muncul (di atas 5%) ketika pemakaian CPU rata-rata baru 53–71%, sekitar 46–63 detik sebelum knee. Penyebabnya, kernel Linux membagi jatah CPU per periode 100 ms. Jika jatah dalam satu periode habis, proses ditahan sampai periode berikutnya (Linux Kernel Documentation, n.d.). Jadi, walaupun rata-ratanya masih rendah, lonjakan kecil dalam satu periode sudah bisa membuat request menunggu.

### 2.3 Metrik apa yang menunjukkan fenomena ini?

- **Workload:** `target_rps` (beban yang dikirim).
- **Resource:** pemakaian CPU (`CPU_USAGE_45S`) dan rasio throttling (`CPU_THROTTLED_RATIO`).
- **Performance:** latency p95 (`p95_latency_ms`) dan throughput (`success`).

Hasil dari load generator juga kami cocokkan dengan metrik ingress-nginx (sisi server). Selisih throughput keduanya paling banyak 7 RPS, sehingga lonjakan latency memang terjadi di server, bukan kesalahan alat ukur.

**Temuan tambahan: metrik CPU terlambat.** Kami mengukur seberapa cepat setiap metrik bereaksi ketika beban tiba-tiba melonjak (awal burst, 6 run):

| Metrik | Mulai bereaksi setelah |
|---|---:|
| Latency p95 | 1 detik |
| CPU throttling | 6–12 detik |
| Pemakaian CPU (setengah kenaikan) | 23–25 detik |
| Pemakaian CPU (90% kenaikan) | 34–46 detik |

Keterlambatan metrik CPU berasal dari cara Prometheus menghitung rata-rata pemakaian CPU dalam jendela 45 detik. Akibatnya, ketika grafik CPU di Prometheus menunjukkan 100%, pengguna sudah merasakan latency tinggi selama 20–32 detik.

### 2.4 Mengapa penting dalam konteks cloud computing?

- **Kapasitas di cloud ditentukan oleh konfigurasi.** Batas CPU 0,5 core per pod langsung menentukan kapasitas ±120 RPS. Karena batasnya tajam, sedikit kelebihan beban sudah menurunkan kinerja secara besar. Ini memengaruhi keputusan *right-sizing* (menentukan ukuran resource) antara biaya dan kinerja. Latency p95 penting karena layanan besar dinilai dari request yang paling lambat, bukan rata-rata (Dean & Barroso, 2013).
- **Autoscaler berbasis CPU bisa terlambat.** *Horizontal Pod Autoscaler* (HPA) di Kubernetes memutuskan jumlah pod setiap 15 detik berdasarkan perbandingan metrik terhadap target (The Kubernetes Authors, n.d.). Jika metrik CPU sendiri baru bereaksi setelah ±24 detik, pod tambahan datang setelah pengguna sudah terdampak. Penelitian lain juga menemukan bahwa HPA berbasis CPU lebih lambat bereaksi dibanding HPA berbasis metrik request (Nguyen et al., 2020).

## 3. Fenomena 2: Burst 2 menit menimbulkan gangguan sekitar 5 menit

![Fenomena 2](analisis/output-bagian2/fenomena-2-burst.png)

### 3.1 Apa yang terjadi?

Pada skenario burst, beban naik dari 30 RPS ke 250 RPS selama 120 detik. Angka 250 RPS sekitar dua kali kapasitas sistem. Yang terjadi:

1. **Saat burst:** latency langsung rusak dalam 1 detik. Sistem hanya mampu melayani 91–118 RPS, sehingga sisa request (±130 per detik) menumpuk menjadi antrean (*backlog*).
2. **Setelah burst selesai:** beban sudah turun ke 30 RPS, tetapi sistem **belum pulih**. Antrean sekitar 16.000 request harus diselesaikan dulu. Selama itu, CPU tetap penuh dan latency tetap tinggi.
3. **Sistem baru pulih 183–263 detik setelah burst selesai.** Jadi gangguan total berlangsung 2,5–3,2 kali lebih lama daripada burst-nya.

| Run | Antrean terbesar (request) | Pulih setelah burst selesai | Total gangguan | Gangguan ÷ durasi burst | CPU 2 menit setelah beban turun |
|---|---:|---:|---:|---:|---:|
| v1 r1 | 15.819 | 187 s | 307 s | 2,56× | 98% |
| v1 r2 | 17.754 | 263 s | 383 s | 3,19× | 97% |
| v1 r3 | 15.854 | 186 s | 306 s | 2,55× | 98% |
| v2 r1 | 16.280 | 196 s | 316 s | 2,63× | 96% |
| v2 r2 | 15.829 | 183 s | 303 s | 2,52× | 98% |
| v2 r3 | 18.968 | > 300 s | > 420 s | > 3,5× | 96% |

Pada beban normal 30 RPS, aplikasi seharusnya hanya memakai sekitar 23% CPU. Namun, setelah burst selesai CPU tetap 96–98% karena masih menyelesaikan antrean. CPU baru turun di bawah 50% sekitar 217–293 detik kemudian.

Lama pemulihan bisa diperkirakan dengan rumus sederhana:

**waktu pulih ≈ jumlah antrean ÷ (kapasitas − beban normal)**

Contoh pada v2 r2: 15.829 ÷ (117 − 30) ≈ 182 detik, sedangkan hasil ukurnya 183 detik. Rumus ini menunjukkan bahwa jika kapasitas sedikit turun, waktu pulih bertambah jauh lebih banyak.

**Uji tambahan: antrean di sisi server.** Pada eksperimen utama, kelebihan request tertahan di load generator, yang hanya punya 256 *worker* (pengirim paralel). Untuk melihat apa yang terjadi jika semua request benar-benar sampai ke server, kami menjalankan satu burst lagi dengan 2.000 worker (1 run, 16 Oktober 2026):

| Ukuran saat burst | 256 worker (v2 r1 / r2) | 2.000 worker |
|---|---:|---:|
| Request yang sampai ke server (ingress) | 114 / 118 RPS | 250 RPS |
| Request sukses per detik | 114 / 118 | 72 |
| Request gagal saat burst | 0,1% / 0% | 71% |
| Pulih setelah burst selesai | 196 / 183 s | 14 s |

Dengan 2.000 worker, sistem cepat pulih, tetapi 71% request gagal karena melewati batas waktu tunggu (*timeout*) 5 detik. Server tetap mengerjakan request yang sudah ditinggalkan client, sehingga CPU tetap penuh tetapi request yang sukses justru turun 38%. Ini sejalan dengan temuan bahwa *timeout* dan pekerjaan sia-sia dapat memperparah kegagalan saat beban berlebih (Huang et al., 2022). Karena baru 1 run, hasil ini kami anggap sebagai uji awal.

### 3.2 Pada kondisi apa fenomena ini terjadi?

Fenomena ini terjadi pada keenam run burst, dengan tiga kondisi:

- beban burst lebih besar dari kapasitas (250 RPS dibanding ±117 RPS);
- jumlah pod tetap 2 karena tidak ada autoscaling;
- request tidak dibuang. Tingkat gagal hanya 0–0,6% saat sistem penuh, sehingga hampir semua kelebihan request masuk antrean.

### 3.3 Metrik apa yang menunjukkan fenomena ini?

- Selisih `target_rps` dan `success` menunjukkan seberapa cepat antrean bertambah.
- Jumlah kumulatif `sent`, `success`, dan `failed` menunjukkan besar antrean.
- `CPU_USAGE_45S` menunjukkan CPU tetap penuh setelah beban turun.
- `p95_latency_ms` menunjukkan latency selama gangguan.

**Catatan pengukuran.** Load generator mencatat latency sejak request mulai dikirim oleh worker, bukan sejak request dijadwalkan. Waktu menunggu di antrean load generator tidak ikut tercatat. Kesalahan ukur ini disebut *coordinated omission* (Tene, 2013). Akibatnya, p95 yang tercatat hanya 2–5 detik, padahal menurut perkiraan kami request yang dikirim di tengah burst baru selesai 1–3,5 menit kemudian.

### 3.4 Mengapa penting dalam konteks cloud computing?

- **Gangguan lebih lama daripada burst-nya.** Grafik beban hanya menunjukkan lonjakan 2 menit, padahal pengguna terganggu sekitar 5 menit. Pelanggaran SLO (target kinerja layanan) jadi lebih lama daripada yang terlihat dari beban.
- **Autoscaling yang terlambat tetap mahal.** Setiap detik sebelum pod tambahan siap menambah antrean. Antrean ini harus diselesaikan dulu walaupun beban sudah turun.
- **Hati-hati saat mengurangi pod.** CPU tetap tinggi setelah beban turun karena sistem masih menyelesaikan antrean. Autoscaler yang hanya melihat beban masuk bisa mengurangi pod terlalu cepat.
- **Resource tetap dibayar walaupun hasilnya terbuang.** Pada uji 2.000 worker, CPU penuh tetapi sebagian besar hasilnya tidak dipakai karena client sudah *timeout*. Pada model bayar sesuai pemakaian, biaya tetap keluar.

## 4. Fenomena 3: Kapasitas saat beban berlebih tidak stabil

![Fenomena 3](analisis/output-bagian2/fenomena-3-kapasitas.png)

### 4.1 Apa yang terjadi?

Pada semua run yang mencapai batas, CPU yang dipakai sama, yaitu sekitar 1 core. Namun, jumlah request yang bisa dilayani berbeda cukup jauh:

| Kelompok | Run | Throughput saat penuh | CPU per request |
|---|---|---:|---:|
| Normal (tidak penuh) | 5 run constant | 100 RPS | 7,70–7,89 ms |
| Penuh, kapasitas normal | 8 run | 113–120 RPS | 8,09–8,60 ms |
| Penuh, kapasitas rendah | v1 ramp r2, v1 burst r2, v1 constant r3, v2 ramp r3, v2 burst r3 | 91–108 RPS | 9,0–10,3 ms |

Artinya, saat beban berlebih, setiap request membutuhkan CPU lebih banyak (naik 15–32% pada run yang lemah). Contoh paling jelas adalah v1 constant r3: run ini penuh pada beban 100 RPS selama 300 detik, padahal 5 run lain dengan beban yang sama berjalan normal.

### 4.2 Pada kondisi apa fenomena ini terjadi?

- Hanya muncul saat sistem penuh (beban ≥ kapasitas).
- Muncul pada 5 dari 13 run yang penuh, di ketiga skenario dan di kedua percobaan (v1 dan v2).
- Pengaturan, aplikasi, dan beban sama di semua run. Kami sudah memeriksa penempatan pod, beban komputer host (CPU 6–9,5%), restart pod, dan container lain; tidak ada yang berbeda. Penyebabnya belum diketahui.

### 4.3 Metrik apa yang menunjukkan fenomena ini?

- `success` (throughput saat penuh).
- `CPU_USAGE_45S` (CPU tetap sekitar 1 core).
- CPU per request, dihitung dari pemakaian CPU dibagi throughput.

### 4.4 Mengapa penting dalam konteks cloud computing?

Perencanaan kapasitas biasanya menganggap kapasitas maksimum selalu sama. Data ini menunjukkan kapasitas bisa turun sekitar 20% tepat ketika beban sedang tinggi. Penurunan ini juga memperparah Fenomena 2: pada v2 r3, kapasitas 91 RPS membuat sistem tidak pulih sampai pengukuran selesai. Pola sistem yang "terjebak" dalam kondisi buruk pada beban yang biasanya masih sanggup dilayani mirip dengan *metastable failure* (Bronson et al., 2021). Namun, kesamaan pola ini belum membuktikan penyebabnya sama, jadi kami masih menganggapnya sebagai hipotesis.

## 5. Kesimpulan

| Fenomena | Jenis fenomena (sesuai soal) | Bukti utama |
|---|---|---|
| 1. Latency melonjak setelah CPU hampir penuh | *resource saturation*, *latency spike*, *application bottleneck*, keterlambatan metrik (*scaling delay*) | Knee pada 120,7–123,6 RPS di 5 dari 6 ramp; latency naik 21× saat CPU 98%; metrik CPU terlambat 23–46 detik |
| 2. Burst 2 menit menimbulkan gangguan ±5 menit | *workload burst*, *throughput degradation* | Gangguan 303–383 detik pada 5 run; antrean ±16.000 request; uji 2.000 worker: 71% request gagal |
| 3. Kapasitas saat beban berlebih tidak stabil | *workload variability*, *throughput degradation* | 5 dari 13 run penuh hanya 91–108 RPS; CPU per request naik 15–32% |

Ketiga fenomena menunjukkan bahwa hubungan workload, resource, dan performance tidak linear. Pemakaian CPU naik sebanding dengan beban, tetapi latency patah di dekat batas CPU, dan kerusakannya bertahan lebih lama daripada lonjakan beban. Temuan ini menjadi dasar Bagian 3, yaitu bagaimana autoscaling bisa bereaksi lebih cepat terhadap burst.

**Keterbatasan:**

- hanya satu aplikasi (cpu-bound) dengan satu konfigurasi (2 pod × 0,5 core);
- cluster berjalan di satu komputer (kind di WSL2);
- latency saat penuh dipengaruhi batas worker dan timeout load generator;
- uji 2.000 worker baru 1 run.

## Daftar Pustaka

Bronson, N., Aghayev, A., Charapko, A., & Zhu, T. (2021). Metastable failures in distributed systems. In *Proceedings of the Workshop on Hot Topics in Operating Systems (HotOS '21)* (pp. 221–227). Association for Computing Machinery. https://doi.org/10.1145/3458336.3465286

Dean, J., & Barroso, L. A. (2013). The tail at scale. *Communications of the ACM, 56*(2), 74–80. https://doi.org/10.1145/2408776.2408794

Huang, L., Magnusson, M., Muralikrishna, A. B., Estyak, S., Isaacs, R., Aghayev, A., Zhu, T., & Charapko, A. (2022). Metastable failures in the wild. In *16th USENIX Symposium on Operating Systems Design and Implementation (OSDI 22)* (pp. 73–90). USENIX Association. https://www.usenix.org/conference/osdi22/presentation/huang-lexiang

Linux Kernel Documentation. (n.d.). *CFS bandwidth control*. Diakses 16 Oktober 2026, dari https://docs.kernel.org/scheduler/sched-bwc.html

Nguyen, T.-T., Yeom, Y.-J., Kim, T., Park, D.-H., & Kim, S. (2020). Horizontal pod autoscaling in Kubernetes for elastic container orchestration. *Sensors, 20*(16), Article 4621. https://doi.org/10.3390/s20164621

Tene, G. (2013). *How NOT to measure latency* [Presentasi konferensi]. QCon London 2013. https://qconlondon.com/london-2013/qconlondon.com/london-2013/presentation/How%20NOT%20to%20Measure%20Latency.html

The Kubernetes Authors. (n.d.). *Horizontal Pod Autoscaling*. Kubernetes Documentation. Diakses 16 Oktober 2026, dari https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/
