# Laporan Bagian 2: Fenomena Workload → Resource → Application Performance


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


# Daftar Pustaka

Baarzi, A. F., & Kesidis, G. (2021). SHOWAR: Right-sizing and efficient scheduling of microservices. In *Proceedings of the ACM Symposium on Cloud Computing (SoCC '21)* (pp. 427–441). Association for Computing Machinery. https://doi.org/10.1145/3472883.3486999

Bauer, A., Herbst, N., Spinner, S., Ali-Eldin, A., & Kounev, S. (2019). Chameleon: A hybrid, proactive auto-scaling mechanism on a level-playing field. *IEEE Transactions on Parallel and Distributed Systems, 30*(4), 800–813. https://doi.org/10.1109/TPDS.2018.2870389

Bronson, N., Aghayev, A., Charapko, A., & Zhu, T. (2021). Metastable failures in distributed systems. In *Proceedings of the Workshop on Hot Topics in Operating Systems (HotOS '21)* (pp. 221–227). Association for Computing Machinery. https://doi.org/10.1145/3458336.3465286

Casalicchio, E. (2019). A study on performance measures for auto-scaling CPU-intensive containerized applications. *Cluster Computing, 22*(3), 995–1006. https://doi.org/10.1007/s10586-018-02890-1

Chen, M. (2025). *Demand prediction and service scaling methods for microservices in dynamic computing environments* [Disertasi doktoral, The University of Melbourne]. https://clouds.cis.unimelb.edu.au/students/MingPhDThesis2025.pdf

Chen, M., Read, M. R., Arroba, P., & Buyya, R. (2023). EN-Beats: A novel ensemble learning-based method for multiple resource predictions in cloud. In *2023 IEEE 16th International Conference on Cloud Computing (CLOUD)* (pp. 144–154). IEEE. https://doi.org/10.1109/CLOUD60044.2023.00025

Dean, J., & Barroso, L. A. (2013). The tail at scale. *Communications of the ACM, 56*(2), 74–80. https://doi.org/10.1145/2408776.2408794

Ghosh, A., Yadwadkar, N. J., & Erez, M. (2024). Fast and efficient scaling for microservices with SurgeGuard. In *SC24: International Conference for High Performance Computing, Networking, Storage and Analysis* (pp. 1–15). IEEE. https://doi.org/10.1109/SC41406.2024.00103

Huang, L., Magnusson, M., Muralikrishna, A. B., Estyak, S., Isaacs, R., Aghayev, A., Zhu, T., & Charapko, A. (2022). Metastable failures in the wild. In *16th USENIX Symposium on Operating Systems Design and Implementation (OSDI 22)* (pp. 73–90). USENIX Association. https://www.usenix.org/conference/osdi22/presentation/huang-lexiang

Ju, L., Singh, P., & Toor, S. (2021). Proactive autoscaling for edge computing systems with Kubernetes. In *Proceedings of the 14th IEEE/ACM International Conference on Utility and Cloud Computing Companion* (pp. 1–8). Association for Computing Machinery. https://doi.org/10.1145/3492323.3495588

Knative Authors. (n.d.). *Additional autoscaling configuration for Knative Pod Autoscaler*. Knative Documentation. Diakses 16 Oktober 2026, dari https://knative.dev/docs/serving/autoscaling/kpa-specific/

Linux Kernel Documentation. (n.d.). *CFS bandwidth control*. Diakses 16 Oktober 2026, dari https://docs.kernel.org/scheduler/sched-bwc.html

Lorido-Botran, T., Miguel-Alonso, J., & Lozano, J. A. (2014). A review of auto-scaling techniques for elastic applications in cloud environments. *Journal of Grid Computing, 12*(4), 559–592. https://doi.org/10.1007/s10723-014-9314-7

Marković, M., Soleša, D., & Karabašević, D. (2026). A simulation-based latency-aware autoscaling model for LMS platforms in Kubernetes environments. *Electronics, 15*(11), Article 2336. https://doi.org/10.3390/electronics15112336

Mi, N., Casale, G., Cherkasova, L., & Smirni, E. (2009). Injecting realistic burstiness to a traditional client-server benchmark. In *Proceedings of the 6th International Conference on Autonomic Computing (ICAC '09)* (pp. 149–158). Association for Computing Machinery. https://doi.org/10.1145/1555228.1555267

Nguyen, T.-T., Yeom, Y.-J., Kim, T., Park, D.-H., & Kim, S. (2020). Horizontal pod autoscaling in Kubernetes for elastic container orchestration. *Sensors, 20*(16), Article 4621. https://doi.org/10.3390/s20164621

Qu, C., Calheiros, R. N., & Buyya, R. (2018). Auto-scaling web applications in clouds: A taxonomy and survey. *ACM Computing Surveys, 51*(4), 1–33. https://doi.org/10.1145/3148149

Taherizadeh, S., & Stankovski, V. (2019). Dynamic multi-level auto-scaling rules for containerized applications. *The Computer Journal, 62*(2), 174–197. https://doi.org/10.1093/comjnl/bxy043

Tene, G. (2013). *How NOT to measure latency* [Presentasi konferensi]. QCon London 2013. https://qconlondon.com/london-2013/qconlondon.com/london-2013/presentation/How%20NOT%20to%20Measure%20Latency.html

Thalheim, J., Rodrigues, A., Akkus, I. E., Bhatotia, P., Chen, R., Viswanath, B., Jiao, L., & Fetzer, C. (2017). Sieve: Actionable insights from monitored metrics in distributed systems. In *Proceedings of the 18th ACM/IFIP/USENIX Middleware Conference* (pp. 14–27). Association for Computing Machinery. https://doi.org/10.1145/3135974.3135977

The Kubernetes Authors. (n.d.). *Horizontal Pod Autoscaling*. Kubernetes Documentation. Diakses 16 Oktober 2026, dari https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/

Urgaonkar, B., Shenoy, P., Chandra, A., Goyal, P., & Wood, T. (2008). Agile dynamic provisioning of multi-tier Internet applications. *ACM Transactions on Autonomous and Adaptive Systems, 3*(1), 1–39. https://doi.org/10.1145/1342171.1342172

Wang, Z., Li, P., Liang, C.-J. M., Wu, F., & Yan, F. Y. (2024). Autothrottle: A practical bi-level approach to resource management for SLO-targeted microservices. In *21st USENIX Symposium on Networked Systems Design and Implementation (NSDI 24)* (pp. 149–165). USENIX Association. https://www.usenix.org/conference/nsdi24/presentation/wang-zibo

Zhou, H., Chen, M., Lin, Q., Wang, Y., She, X., Liu, S., Gu, R., Ooi, B. C., & Yang, J. (2018). Overload control for scaling WeChat microservices. In *Proceedings of the ACM Symposium on Cloud Computing (SoCC '18)* (pp. 149–161). Association for Computing Machinery. https://doi.org/10.1145/3267809.3267823
