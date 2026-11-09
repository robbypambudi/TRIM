# Desain Eksperimen v2: Replikasi Skala Kecil FIRM pada DeathStarBench Hotel Reservation

**Status:** draf (9 Nov 2026), menggantikan studi kasus rekap suara (`DESAIN.md`, tetap disimpan sebagai riwayat dan bukti Fase 1). Belum ada run yang dijalankan dengan desain ini. Pemakaian DeathStarBench sudah disetujui (9 Nov 2026), dengan syarat eksperimen objektif (§7a).

**Referensi utama:** Qiu et al. (2020), FIRM, OSDI 20. Ringkasan isi beserta nomor halaman ada di `../catatan-riset.md` §I.

**Judul kerja:** *Lokalisasi Microservice Penyebab Pelanggaran SLO untuk Autoscaling di Kubernetes: Replikasi Skala Kecil FIRM pada DeathStarBench Hotel Reservation*

## 1. Mengapa studi kasus diganti

| Masalah pada rekap suara | Penanganan di v2 |
|---|---|
| Aplikasi fiktif buatan sendiri, sehingga fenomenanya bisa dianggap "dirancang supaya muncul" | Memakai **Hotel Reservation dari DeathStarBench**, salah satu dari empat benchmark yang dipakai FIRM (§4.1, hlm. 815) |
| Hasil tidak bisa dibandingkan dengan studi lain | Fenomena, metrik, dan baseline mengikuti FIRM, sehingga hasil kita bisa dibandingkan dengan angka FIRM |
| Celah riset hanya didukung literatur basis data | Celah dirumuskan langsung terhadap FIRM (§3) |

Temuan Fase 1 rekap suara (*knee* A1 tidak bergeser saat pod digandakan) tetap dipakai sebagai **bukti pendahuluan** untuk celah G2 (§3).

## 2. Apa yang direplikasi, diadaptasi, dan ditinggalkan dari FIRM

| Komponen FIRM | Di environment kita | Alasan |
|---|---|---|
| DeathStarBench + Train-Ticket, 15 node fisik | **Hotel Reservation saja**, kind `mylab99` di satu laptop (24 thread, 31 GB) | keterbatasan perangkat; Hotel Reservation paling kecil (15 service menurut FIRM) |
| Tracing Jaeger, semua request | Jaeger all-in-one bawaan DeathStarBench; `JAEGER_SAMPLE_RATIO` dinaikkan dari bawaan 0,01 (§5.3) | butuh *span* yang cukup untuk menghitung fitur |
| Critical path (Alg. 1) | **direplikasi**: dihitung dari *trace* Jaeger (API query) | tidak butuh hardware khusus |
| Fitur RI = PCC(Tᵢ, T_CP) dan CI = p99/p50 (Alg. 2) | **direplikasi** | idem |
| Klasifier SVM | **direplikasi** (scikit-learn), dilatih dari kampanye injeksi; pembanding: ambang sederhana atas CI | murah |
| Agen RL DDPG + *transfer learning* | **ditinggalkan** (opsional bila waktu tersisa) | FIRM butuh 2.000–15.000 iterasi, dan 1.000 iterasi ≈ 30 menit (hlm. 816) |
| Aksi: CPU (CFS), Intel MBA/CAT, blkio, tc HTB, replika | **replika** (*scale-out*) dan **limit CPU** | `/sys/fs/resctrl` tidak ada di WSL2, jadi MBA/CAT tidak mungkin |
| Injektor: wrk2, tc, iBench/stress-ng, pmbw, Sysbench, Trickle | wrk2 (variasi beban), **stress-ng** (CPU), **tc netem** (delay jaringan), Sysbench (I/O, opsional) | LLC dan *memory bandwidth* tidak bisa diisolasi di laptop |
| Baseline K8s autoscaling dan AIMD | **keduanya direplikasi** | — |

**Catatan penting tentang injeksi CPU:** semua node kind adalah container di host yang sama. Stressor yang dijalankan di pod lain hanya berebut CPU host, bukan kuota CFS pod sasaran. Karena itu, seperti FIRM (injektor dibundel ke dalam container, hlm. 814), stress-ng dijalankan **di dalam container sasaran** dengan `kubectl exec` (image turunan yang ditambah stress-ng). tc netem membutuhkan *capability* `NET_ADMIN` pada container sasaran.

## 3. Celah riset terhadap FIRM

- **G1 — Environment kecil:** FIRM dievaluasi di cluster fisik besar dengan hardware counter. Belum diketahui apakah Insight 1–3 dan fitur lokalisasinya (RI, CI) tetap berlaku pada cluster kecil berbasis container (kind), tanpa perf counter dan tanpa partisi cache/memori. Ini kondisi umum di lab dan *edge*.
- **G2 — Resource yang tidak bisa di-scale:** model resource FIRM hanya mencakup resource fisik (CPU, *memory bandwidth*, LLC, I/O, jaringan), dan semua aksinya menambah resource (hlm. 812–814). Kontensi resource **perangkat lunak** (lock, pool koneksi) tidak dimodelkan. Fase 1 rekap suara menunjukkan bahwa menggandakan pod tidak menggeser *knee*. G2 baru diuji di Hotel Reservation bila pilot (§6, F1) menemukan bottleneck perangkat lunak. **Tidak boleh dipaksakan.**

## 4. Pertanyaan penelitian dan hipotesis

**RQ:** Bagaimana fitur variabilitas latency per service (RI dan CI) dari *tracing* dapat dipakai untuk memilih service yang di-scale, sehingga pelanggaran SLO Hotel Reservation di Kubernetes berkurang dibanding HPA berbasis CPU dan AIMD, dengan biaya CPU yang tidak lebih besar?

| Kode | Hipotesis (mengikuti FIRM) | Rujukan FIRM | Eksperimen |
|---|---|---|---|
| H1 | Saat kontensi non-CPU (delay jaringan) diinjeksikan ke satu service, p99 end-to-end naik, CPU hampir tidak berubah, dan HPA-CPU tidak menambah pod | Fig. 1 | E2 |
| H2 | *Critical path* berpindah sesuai service yang diinjeksi, dengan selisih latency antar-CP yang terukur | Insight 1, Tabel 1 | E2 |
| H3 | Men-*scale* service dengan median latency tertinggi menurunkan p99 lebih sedikit daripada men-*scale* service dengan CI/RI tertinggi | Insight 2, Fig. 4 | E3 |
| H4 | Klasifier RI+CI melokalisasi service yang diinjeksi dengan akurasi yang mendekati FIRM (93%) | §4.2 | E4 |
| H5 | Autoscaler berbasis lokalisasi mengurangi pelanggaran SLO dan waktu mitigasi dibanding HPA-CPU dan AIMD, dengan total limit CPU tidak lebih besar | §4.3–4.4 | E5 |

Angka FIRM hanya dipakai sebagai **acuan pembanding**, bukan target yang harus dicapai. Perbedaan environment wajib disebut setiap kali angka dibandingkan.

## 5. Environment dan instrumen

### 5.1 System under test
- DeathStarBench, commit `6ecb097` (27 Jun 2024), di-clone ke `../eksternal/DeathStarBench` (tidak di-commit).
- Hotel Reservation: 8 service Go (frontend, search, geo, rate, profile, recommendation, reservation, user), 6 MongoDB, 3 memcached, consul, dan jaeger, total **19 pod**.
- Manifest bawaan memakai request 100m dan limit 1.000m CPU untuk semua container, dengan image tag `latest`. **Image dipatok dengan digest** saat pertama kali ditarik, dan digest dicatat di `bukti/`.
- PersistentVolume `hostPath` bawaan diganti `emptyDir`, lalu data di-*seed* ulang setiap run. Dengan begitu kondisi awal semua run sama.
- Namespace `hotel-res`. Frontend (:5000) diekspos lewat ingress-nginx dari repo dosen.

### 5.2 Beban
- **wrk2** dengan `mixed-workload_type_1.lua` bawaan (search 60%, recommend 39%, user 0,5%, reserve 0,5%), open-loop, `-D exp` (kedatangan Poisson). Ini sama dengan generator yang dipakai FIRM.
- wrk2 dijalankan sebagai pod di node kind yang tidak memuat service sasaran (*taint/nodeSelector*). Pemisahan ini hanya di level Kubernetes: secara fisik semua node berbagi host. CPU host dipantau untuk memastikan host tidak jenuh.
- `loadgen.py` dan `collect.py` dari repo tetap dipakai untuk menarik metrik Prometheus pada jendela ukur yang sama, sehingga format dataset konsisten dengan Bagian 1.

### 5.3 Observabilitas
- Prometheus + cAdvisor (repo dosen): CPU, *throttling*, memori, dan jaringan per pod.
- Jaeger: *span* per service untuk critical path, RI, dan CI. `JAEGER_SAMPLE_RATIO` ditetapkan di pilot. Overhead diukur dengan membandingkan throughput dan p99 pada sampling 0,01 dan nilai terpilih. FIRM melaporkan overhead < 0,4% throughput (hlm. 809–810), tetapi angka ini harus diukur ulang di environment kita.
- wrk2 `-L`: distribusi latency end-to-end (HdrHistogram, dikoreksi dari *coordinated omission*).

### 5.4 SLO
SLO tidak diambil dari FIRM. SLO **diturunkan dari data pilot**: p99 end-to-end pada beban 50% *knee* tanpa injeksi, dikali faktor tertentu (misalnya 2×). Nilai dan alasannya dicatat sebelum E2 dijalankan.

## 6. Fase dan eksperimen

| Fase | Isi | Keluaran |
|---|---|---|
| F0 Setup | Pull image dan patok digest, deploy 19 pod, seed data, Jaeger, ingress, wrk2 pod, uji asap keempat endpoint | `bukti/`, uji asap lulus |
| F1 Kapasitas | Ramp wrk2 tanpa injeksi, 3 ulangan; cari *knee* dan service yang jenuh lebih dulu; pilih sampling Jaeger; cek kandidat bottleneck perangkat lunak (G2), misalnya pool koneksi memcached/MongoDB | *knee*, SLO, beban kerja E2–E5 |
| E2 Karakterisasi | Beban tetap 50–70% *knee*. Injeksi CPU atau delay jaringan ke satu service (geo, rate, profile, search) per run, plus run tanpa injeksi, ≥5 ulangan, urutan acak | H1, H2 |
| E3 Scale yang salah vs benar | Injeksi seperti E2, lalu tambah pod 1 → 2 pada (a) service dengan median latency tertinggi atau (b) service dengan CI/RI tertinggi | H3 |
| E4 Lokalisasi | Kampanye injeksi acak (jenis, sasaran, intensitas; interval eksponensial seperti FIRM, disesuaikan dengan panjang run). Latih SVM dan bandingkan dengan ambang CI. Validasi silang per run, bukan per sampel, supaya tidak bocor | TPR/FPR, akurasi (H4) |
| E5 Evaluasi autoscaler | Kampanye injeksi yang sama untuk tiga kebijakan: HPA-CPU (target 70%), AIMD limit CPU per container, dan autoscaler berbasis lokalisasi; ≥5 ulangan | H5 |

**Prosedur setiap run:** reset data, kembalikan replika dan limit ke nilai awal, hapus HPA, warm-up, jendela ukur, tunggu server tenang. Ini mengikuti pelajaran Fase 1 tentang *request zombie*.

## 7. Metrik evaluasi

| Metrik | Definisi | Asal |
|---|---|---|
| Tingkat pelanggaran SLO | porsi jendela 1 detik dengan p99 > SLO | FIRM |
| p50, p95, p99 end-to-end | dari wrk2 `-L` | FIRM, Bagian 1 |
| Waktu mitigasi | dari mulai pelanggaran SLO sampai p99 kembali di bawah SLO | FIRM Fig. 10(b) |
| Total limit CPU dan pod-detik | jumlah limit CPU semua container sepanjang run | FIRM Fig. 11(b) |
| Request gagal/*timeout* | dari wrk2 | FIRM Fig. 11(c) |
| TPR, FPR, akurasi lokalisasi | terhadap *ground truth* injeksi | FIRM §4.2 |
| AE (*adaptation effectiveness*) | (ART_sebelum − ART_sesudah) / ART_sebelum | Imiya Mohottige (2026) |

Perbandingan antarperlakuan memakai median dengan interval kepercayaan 95% (*bootstrap*) dari ≥5 ulangan.

## 7a. Aturan objektivitas (wajib, ditetapkan sebelum data E2 diambil)

Tujuannya: hasil tidak boleh "diarahkan" supaya usulan kita terlihat menang.

| # | Aturan | Cara memeriksanya |
|---|---|---|
| O1 | **Pra-registrasi.** Hipotesis H1–H5, definisi metrik, aturan SLO, kriteria "hipotesis didukung", dan skrip analisis di-*commit* ke git **sebelum** data E2 diambil | hash commit dicatat di `bukti/`; perubahan sesudahnya ditulis sebagai "analisis tambahan", terpisah dari hasil utama |
| O2 | **Baseline diberi kesempatan yang adil.** HPA-CPU dicoba dengan target 50% dan 70%; parameter AIMD diambil dari literatur yang dirujuk FIRM. Anggaran *tuning* (jumlah run percobaan) untuk baseline sama dengan untuk usulan kita | daftar setelan yang dicoba beserta hasilnya dilaporkan semua |
| O3 | **Data latih terpisah dari data uji.** SVM dan ambang autoscaler hanya disetel dari F1 dan E4. E5 memakai jadwal injeksi dengan *seed* baru yang belum pernah dilihat | *seed* tiap kampanye dicatat; E5 tidak dibuka sebelum setelan dikunci |
| O4 | **Perlakuan dibandingkan berpasangan.** Ketiga kebijakan di E5 menerima jadwal injeksi dan beban yang identik (*seed* sama) | jadwal injeksi disimpan per run |
| O5 | **Urutan run diacak** (atau ABBA) dan setiap perlakuan diulang ≥ 5 kali | `urutan.txt` per eksperimen |
| O6 | **Tidak ada run yang dibuang diam-diam.** Run hanya dikeluarkan bila memenuhi kriteria yang ditulis sekarang: CPU host > 80%, pod restart di luar injeksi, atau kegagalan loadgen. Run yang dikeluarkan tetap dilaporkan | `status-run.csv` |
| O7 | **Ground truth otomatis.** Waktu, sasaran, jenis, dan intensitas injeksi dicatat oleh skrip, bukan ditulis tangan | log injektor |
| O8 | **Hasil negatif dilaporkan.** Bila hipotesis tidak didukung, atau usulan kalah dari baseline, itu ditulis apa adanya | — |
| O9 | **Ukuran efek, bukan hanya "lebih baik".** Selisih median + interval kepercayaan 95% (*bootstrap*); klaim "lebih baik" hanya bila interval tidak memuat 0 | skrip analisis |
| O10 | **Kondisi dibuat sama.** Reset data, replika, limit, dan HPA sebelum setiap run; versi image dipatok dengan digest | `pods-awal.txt`, digest di `bukti/` |

## 8. Usulan kontribusi

1. **Replikasi terbuka Insight 1–3 FIRM** pada cluster kecil, lengkap dengan skrip dan dataset.
2. **Autoscaler ringan berbasis lokalisasi:** setiap 15 detik (sama dengan HPA), hitung CP, RI, dan CI dari Jaeger. Klasifier menunjuk service penyebab, lalu hanya service itu yang di-scale (replika, atau limit CPU bila CPU-nya di-*throttle*). Ini menggantikan RL FIRM dengan aturan yang jujur disebut **reaktif berbasis aturan**.
3. **(Bersyarat, G2)** Bila F1 menemukan bottleneck perangkat lunak, uji apakah lokalisasi tetap benar dan apakah aksi menambah resource memang tidak menolong.

## 9. Risiko

| Risiko | Penanganan |
|---|---|
| Laptop terlalu kecil untuk 19 pod + Jaeger + Prometheus + wrk2 | F0/F1 memantau CPU dan memori host; turunkan beban atau sampling |
| Loadgen dan SUT berbagi CPU host | pantau CPU host; batalkan run bila host > 80% |
| Overhead tracing mengubah perilaku | ukur overhead (§5.3); sampling sama untuk semua perlakuan |
| Stress-ng di luar container tidak menimbulkan kontensi kuota | injeksi di dalam container sasaran (§2) |
| Image `latest` berubah | patok digest |
| Insight FIRM tidak muncul di environment kecil | dilaporkan apa adanya sebagai temuan (G1). Kode tidak diubah agar fenomena "muncul" |
| Hasil bias ke usulan sendiri | aturan objektivitas §7a |

## 10. Di luar cakupan
- RL, *transfer learning*, dan Train-Ticket/Social Network (opsional bila waktu tersisa).
- Partisi LLC dan *memory bandwidth* (tidak didukung hardware/OS environment ini).
- Cluster dosen.

## 11. Yang perlu diputuskan
1. Persetujuan kelompok atas H1–H5 dan urutan fase.
2. ~~Konfirmasi pemakaian DeathStarBench~~ disetujui 9 Nov 2026.

## Referensi

Gan, Y., Zhang, Y., Cheng, D., Shetty, A., Rathi, P., Katarki, N., Bruno, A., Hu, J., Ritchken, B., Jackson, B., Hu, K., Pancholi, M., He, Y., Clancy, B., Colen, C., Wen, F., Leung, C., Wang, S., Zaruvinsky, L., … Delimitrou, C. (2019). An open-source benchmark suite for microservices and their hardware-software implications for cloud & edge systems. In *Proceedings of the Twenty-Fourth International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS '19)* (pp. 3–18). ACM. https://doi.org/10.1145/3297858.3304013

Imiya Mohottige, T. (2026). *Performance-aware and data-driven evolution of microservices systems* [Disertasi doktoral, The University of Melbourne]. https://clouds.cis.unimelb.edu.au/students/ThakshilaPhDThesis2026.pdf

Qiu, H., Banerjee, S. S., Jha, S., Kalbarczyk, Z. T., & Iyer, R. K. (2020). FIRM: An intelligent fine-grained resource management framework for SLO-oriented microservices. In *14th USENIX Symposium on Operating Systems Design and Implementation (OSDI 20)* (pp. 805–825). USENIX Association. https://www.usenix.org/conference/osdi20/presentation/qiu
