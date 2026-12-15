# Tahap 1 — Objek, Atribut, dan Observasi Awal (Eksploratif)

> RENCANA langkah 1.3. Disusun 15 Desember 2026 sebagai bahan naskah §4.5 B (*Object of Observation*), §4.5 C (*Observable Attributes*), §4.5 D (*Preliminary Observation*), dan §4.2 C (*Observed Phenomena*).
> **Status: EKSPLORATIF.** Semua angka berasal dari `hasil/observasi-awal/TEMUAN-AWAL.md`, `inventaris.md`, dan berkas di `hasil/observasi-awal/keluaran/`. Datanya adalah data Tugas 1 yang sudah pernah dianalisis, dan sebagian aturan analisis (O6b, `t_pulih2`, basis B2) ditetapkan sesudah data ada. Karena itu, **tidak ada angka di dokumen ini yang boleh dipakai sebagai bukti konfirmatori.** Fungsinya adalah merumuskan fenomena, RQ, hipotesis, dan kebutuhan instrumen untuk eksperimen Tugas 2 yang dipra-registrasi.
> Konvensi: [FAKTA] = terukur dari log; [DUGAAN] = penjelasan yang belum diuji; [PERLU SUMBER] / [PERLU DATA] = belum ada dasar. Sitasi memakai APA 7 dan hanya dari `catatan-riset.md`. Bila jurnal tujuan memakai IEEE (kemungkinan JUTI dan JNTETI, lihat `CALON-JURNAL.md`), sitasi dikonversi saat penulisan naskah.

---

## 1. Objek observasi

### 1.1 Definisi

Objek observasi **bukan** Kubernetes atau DeathStarBench secara umum. Objeknya adalah **rantai keputusan lokalisasi untuk *autoscaling* CPU vertikal**, yaitu urutan berikut pada aplikasi DeathStarBench Social Network (Gan dkk., 2019a):

> gangguan pada satu service → kenaikan p99 *latency critical path* (CP) → perubahan sinyal per service (RI, CI, p99 *self-time*, *throttle ratio*) → service yang dipilih oleh aturan pemilihan → aksi penambahan limit CPU → pemulihan atau tidak pulihnya SLO.

Satuan pengamatan terkecil adalah **satu service dalam satu jendela 15 s**. Satuan statistik (repetisi independen) adalah **satu run**. Siklus satu run dimulai dari *warm-up* tanpa gangguan, berlanjut ke injeksi gangguan selama 120 s, dan berakhir 60 s setelah injeksi dihentikan (15 jendela; `inventaris.md` §3).

Pertanyaan pokoknya adalah **kapan sinyal masukan sebuah *localizer* menunjuk service yang benar**. Kerangka lokalisasi lengkap yang memakai sinyal itu tidak dievaluasi. Sinyal RI dan CI diambil dari FIRM (Qiu dkk., 2020), sedangkan *throttle ratio* mengikuti definisi Autothrottle (Wang dkk., 2024).

### 1.2 Batas sistem

| Di dalam batas (diamati) | Di luar batas (dikendalikan atau tidak dicakup) |
|---|---|
| 11 service logika yang dilewati permintaan `compose-post` (`jejak_sn.SASARAN`): compose-post, text, user, media, unique-id, url-shorten, user-mention, post-storage, user-timeline, home-timeline, social-graph | Generator beban wrk2 (stimulus terkendali, 200 RPS konstan, satu *endpoint* `compose-post`) |
| Pembentukan *trace* Jaeger dan ekstraksi CP per jendela | Injektor gangguan (stress-ng untuk CPU, tc netem untuk *delay* jaringan) |
| Perhitungan sinyal per service per jendela | Basis data (MongoDB, Memcached, Redis), nginx-thrift: dilewati permintaan, tetapi bukan kandidat aksi |
| Aturan pemilihan service (naif, p99 CP, RI saja, RI+CI ala FIRM, *throttle*, TRIM), dievaluasi secara kontrafaktual | Penjadwal Kubernetes, skala horizontal (HPA), memori, I/O, dan jaringan sebagai sumber daya yang diskalakan |
| Limit CPU per service (keadaan aktuator) dan *throttle* CFS per *container* | Host fisik/WSL2 (dicatat sebagai variabel kontrol, bukan objek) |

Struktur graf panggilan `compose-post` hanya dijelaskan sejauh yang terlihat di data. Media dan user adalah service tahap pertama yang dipanggil paralel dan hampir tidak pernah berada di CP (porsi_cp normal ≈ 0). Text memanggil url-shorten dan user-mention (TEMUAN-AWAL O1, O4). Deskripsi graf yang lengkap dan dapat dikutip belum tersedia: **[PERLU SUMBER: dokumentasi/kode DeathStarBench atau teks lengkap Gan dkk., 2019a untuk graf panggilan `compose-post`]** (`catatan-riset.md` §E.5 butir 4).

### 1.3 Input, *state* internal, dan output

| Peran | Besaran | Notasi kerja |
|---|---|---|
| **Input (stimulus)** | Laju permintaan *open-loop* (konstan 200 RPS) | W |
| | Gangguan: service sasaran, jenis (CPU/jaringan/beban), intensitas, waktu mulai t0 dan selesai t1 | G = (s\*, jenis, intensitas, t0, t1) |
| **State internal** | Sinyal per service s per jendela k: RI, CI, p99 *self-time* (semua panggilan dan di CP), porsi_cp, *throttle ratio* | RI_s(k), CI_s(k), P_s(k), c_s(k), θ_s(k) |
| | Limit CPU per service (keadaan aktuator) | L_s(k) |
| | Keputusan aturan r pada jendela k: service terpilih atau "diam" | ŝ_r(k) |
| **Output** | p99 *latency* CP ujung-ke-ujung per jendela dan status pelanggaran SLO (12,35 ms) | Y(k), 1[Y(k) > SLO] |
| | Jeda temporal: t0 → pelanggaran pertama → aksi pertama → pulih | Δ_det, Δ_aksi, Δ_pulih |
| | Biaya CPU (core·s yang dialokasikan) | C |

### 1.4 Titik observasi

| ID | Titik observasi | Yang direkam | Resolusi | Status |
|---|---|---|---|---|
| OP1 | wrk2 (klien) | Ringkasan dan histogram *latency* agregat per run, kode keluar | per run | Tugas 1; deret waktu per jendela belum ada (G6) |
| OP2 | Injektor (`injeksi.csv`) | Service, jenis, intensitas, mulai/selesai | 1 s | Tugas 1; cap waktu per pod belum ada (G7). Instrumen Tugas 2 (`injeksi-t2.sh`) menambah cap waktu ms per pod |
| OP3 | Jaeger *tracing* (sampling probabilistik 0,1) | *Span* per permintaan → CP, *self-time*, T_CP | per *trace*, diringkas per jendela 15 s | Tugas 1 (hanya ringkasan per jendela); *trace* mentah belum disimpan (G4) |
| OP4 | Pencatat/autoscaler (`<id>.autoscaler.csv`) | Semua sinyal per service, limit, keputusan, p99 CP | 15 s | Tugas 1; komponen CI (p50, p99, n di CP) belum ada (G3). `autoscaler_pasif.py` Tugas 2 menambahkannya |
| OP5 | cgroup `cpu.stat` per *container* | Δ`nr_throttled`/Δ`nr_periods` | 15 s (periode CFS 100 ms) | Tugas 1 mulai Eksp. 3 (G2) |
| OP6 | Kubernetes API | *Event*, status limit pod, *restart* | Tugas 2: ms (*watch*) dan 1 s (*event*) | Tidak ada di Tugas 1 (G1). `pantau_pod.py` Tugas 2 menambahkannya |
| OP7 | Prometheus/cAdvisor | Pemakaian CPU per *container* | ±15 s efektif | Tugas 1 hanya untuk M3/M7; deret mentah tidak disimpan (G5) |
| OP8 | Host | loadavg/beban host | per jendela | Tidak ada di Tugas 1 (G8). Tugas 2 mencatat loadavg |

### 1.5 Diagram objek dan batas sistem

```mermaid
flowchart LR
  subgraph LUAR["Di luar batas: stimulus terkendali"]
    W["wrk2<br/>200 RPS, compose-post"]
    G["Injektor gangguan<br/>stress-ng (CPU) / tc netem (delay)"]
  end
  subgraph SUT["Batas sistem: rantai sinyal → keputusan → pemulihan"]
    APP["Social Network<br/>11 service sasaran<br/>(graf panggilan: [PERLU SUMBER])"]
    J[("Jaeger<br/>sampling 0,1")]
    SIG["Pencatat sinyal per jendela 15 s<br/>RI, CI, p99 self-time,<br/>porsi_cp, throttle ratio"]
    R{"Aturan pemilihan<br/>naif · p99 CP · RI saja ·<br/>RI+CI ala FIRM · throttle · TRIM"}
    ACT["Aktuator limit CPU<br/>(+500m, maks. 3000m)<br/>— pasif pada run statis"]
  end
  W --> APP
  G -. t0, t1 .-> APP
  APP -- span --> J --> SIG
  APP -- cgroup cpu.stat --> SIG
  SIG --> R --> ACT --> APP
  APP == "p99 CP vs SLO 12,35 ms" ==> OUT["Output: pelanggaran SLO,<br/>jeda deteksi/pulih, core·s"]
  OP3(["OP3"]) -.-> J
  OP4(["OP4"]) -.-> SIG
  OP5(["OP5"]) -.-> SIG
  OP6(["OP6"]) -.-> ACT
```

Pada **run `statis`**, aktuator tidak bertindak. Semua aturan tetap dihitung dari sinyal yang sama, sehingga satu run memberi keputusan kontrafaktual semua aturan tanpa saling memengaruhi. Rekonstruksi ini sudah divalidasi: `autoscaler.pilih()` yang diputar ulang cocok dengan kolom `terpilih` pada 839/839 aksi (`inventaris.md` §4, uji U4).

### 1.6 Asumsi dan yang tidak dicakup

- Satu aplikasi, satu *endpoint* (`compose-post`), beban konstan 200 RPS, satu host (kind di WSL2; keempat node berbagi 24 CPU logis yang sama, `LINGKUNGAN.md` §1).
- Gangguan bersifat sintetis dan tunggal (kecuali S4), dengan sasaran yang diketahui. Sasaran inilah yang menjadi *ground truth* akurasi.
- Aksi hanya berupa limit CPU vertikal. Sinyal *throttle* hanya ada bila limit CPU dipasang, sehingga temuan tidak berlaku untuk *deployment* tanpa limit (Shetty dkk., 2025).
- "Lokalisasi ala FIRM" di sini adalah **aturan sederhana** (RI terbesar di antara kandidat dengan CI ≥ 4,0), bukan SVM dan RL milik FIRM (Qiu dkk., 2020). Ambang CI_MIN 4,0 berasal dari pilot Tugas 1 (`inventaris.md` §5). Temuan tentang aturan ini **tidak** otomatis berlaku untuk FIRM.

---

## 2. Atribut observasi

ID atribut memakai awalan **AT** agar tidak tertukar dengan anomali A1–A7 di TEMUAN-AWAL.

| ID | Kategori | Atribut dan definisi | Satuan | Sumber data | Resolusi | Alasan pemilihan | Status (celah) |
|---|---|---|---|---|---|---|---|
| AT1 | *Workload* | Laju permintaan *open-loop* W dan jumlah *trace* tersampel per jendela `n_trace` | RPS; *trace*/jendela | wrk2 `-R`; log pencatat | per run; 15 s | Variabel kontrol. `n_trace` menentukan ukuran sampel semua sinyal (median 258–270 pada 200 RPS) | Terekam di Tugas 1 |
| AT2 | *Workload* (stimulus) | Gangguan G: sasaran s\*, jenis, intensitas (jumlah *worker* stress-ng terhadap limit, atau *delay* netem), t0, t1 | –; ms; s | `injeksi.csv` | 1 s | Faktor yang dimanipulasi; t0 menjadi titik penyelarasan semua jeda | Terekam, tetapi waktu efektif per pod belum ada (**G7**, ditambah di Tugas 2) |
| AT3 | *Performance* | p99 *latency* CP ujung-ke-ujung Y(k) dan M1 = porsi jendela dengan Y(k) > SLO 12,35 ms | ms; proporsi | Jaeger → pencatat | 15 s | Output utama dan pemicu aksi. Latency CP dipilih karena FIRM menilai SLO pada ekor (Qiu dkk., 2020; Dean & Barroso, 2013) | Terekam; *latency* klien per jendela belum ada (**G6**) |
| AT4 | *State* (sinyal) | RI_s = PCC antara *self-time* s di CP (0 bila s tidak di CP) dan T_CP antar-*trace* dalam jendela | tanpa satuan, [−1, 1] | Jaeger → `jejak_sn.fitur()` | 15 s | Fitur relevansi FIRM (Qiu dkk., 2020); sinyal yang diuji | Terekam di Tugas 1 |
| AT5 | *State* (sinyal) | CI_s = p99/p50 *self-time* s, **hanya** dari *trace* saat s di CP | rasio (≥ 1) | idem | 15 s | Fitur kontribusi/ekor FIRM; gagal pada media/user (FA1) | Nilai rasio terekam. **Pembilang, penyebut, dan n di CP tidak terekam (G3)**, sehingga mekanisme FA1 tidak dapat diuji. Ditambah di Tugas 2 |
| AT6 | *Performance* per service | p99 *self-time* s: (a) semua panggilan (sinyal naif) dan (b) di CP | ms | idem | 15 s | Pembanding yang tidak bergantung korelasi; tetap menunjuk sasaran pada gangguan jaringan (FA2) | Terekam; definisi *self-time* sisi server belum bisa dihitung karena *trace* mentah tidak disimpan (**G4**) |
| AT7 | *State* (struktur) | porsi_cp_s = porsi *trace* dengan s di CP; n_cp_s = jumlah *trace* tersebut | proporsi; *trace* | idem | 15 s | Operasionalisasi "posisi" service pada graf. Menentukan ukuran sampel CI | porsi_cp terekam; **n_cp hanya bisa ditaksir** (porsi_cp × n_trace) (**G3**) |
| AT8 | *Resource* | *Throttle ratio* θ_s = Δ`nr_throttled`/Δ`nr_periods` cgroup CFS | proporsi [0, 1] | `cpu.stat` (Linux Kernel Documentation, t.t.; Wang dkk., 2024) | 15 s | Pembeda kekurangan CPU vs non-CPU (FA3) | Hanya mulai Eksp. 3; eksperimen utama tidak punya (**G2**) |
| AT9 | *Resource*/*state* aktuator | Limit CPU L_s(k) dan biaya C = Σ L·Δt; pemakaian CPU aktual | milicore; core·s | log pencatat; Prometheus | 15 s; ±15 s | Biaya aksi yang tidak memperbaiki SLO | Limit menurut autoscaler terekam. Waktu limit benar-benar berlaku (**G1**) dan deret Prometheus (**G5**) tidak ada |
| AT10 | *Temporal* | Δ_det = t0 → jendela pertama Y > SLO; Δ_aksi = t0 → aksi pertama; Δ_pulih = pelanggaran pertama → 3 jendela berturut-turut Y ≤ SLO (`t_pulih2`); deteksi per sinyal = t0 → sinyal sasaran melewati ambang | s | turunan AT2, AT3, AT4–AT8 | kelipatan ≈ 15 s | Dimensi temporal dan relasional (urutan kejadian) | Dapat dihitung dari data Tugas 1. Pemisahan "keputusan → kapasitas efektif" butuh **G1** |

Atribut pendukung yang dicatat sebagai variabel kontrol: beban host dan loadavg (**G8**), parameter konfigurasi lengkap termasuk THR_MIN dan mode langkah (**G9**), serta replika dan limit per *deployment* per jendela (**G10**).

**Dugaan hubungan antaratribut yang akan diuji (bahan §4.5 C P4).**
1. Akurasi aturan RI+CI turun bila porsi_cp sasaran (AT7) rendah, karena CI (AT5) sasaran tetap di bawah 4,0 walaupun RI (AT4) tinggi.
2. Pada *delay* konstan, RI dan CI sasaran mendeteksi perubahan **variabilitas**, bukan besarnya tambahan *latency*. Akibatnya keduanya hanya menyala di jendela transisi.
3. θ (AT8) sasaran ≥ 0,5 hanya pada kekurangan CPU. Intensitas kekurangan CPU parsial yang membuat θ melewati 0,5 belum diketahui.
4. Pada gangguan CPU, waktu pulih (AT10) dan M1 (AT3) lebih ditentukan oleh ketepatan aksi pertama daripada oleh kecepatan deteksi.

---

## 3. Ringkasan observasi awal

### 3.1 Tujuan

Observasi awal dilakukan untuk (i) memeriksa apakah fenomena Tugas 1 masih tampak setelah aturan eksklusi run diterapkan seragam dan ketidakpastian dihitung per run, (ii) menemukan pola atau anomali yang belum dijelaskan, (iii) menentukan atribut yang belum terekam, dan (iv) memperkirakan jumlah repetisi untuk eksperimen konfirmatori. Tidak ada eksperimen baru yang dijalankan pada tahap ini.

### 3.2 Data dan prosedur

- **Himpunan data.** Data berasal dari eksperimen utama, Eksp. 3, Eksp. 4, dan Eksp. 4c Tugas 1, berjumlah **400 run**. Setelah aturan O6 (wrk2 gagal atau pod *restart*) dan O6b (median p99 pra-gangguan > SLO) diterapkan, tersisa **280 run sah** dengan **6.000 jendela** 15 s. Eksp. 4b (30 run) dikeluarkan karena terkontaminasi: host dipakai untuk kegiatan lain, dan median p99 pra-gangguan mencapai 30,9 ms (`inventaris.md` §1).
- **Skenario.** Ada sepuluh skenario. Enam adalah gangguan CPU `cpu:2` (stress-ng 2 *worker* pada limit 1 core) di text, media, user-mention, user, url-shorten, dan post-storage. Dua adalah *delay* jaringan 5 ms (text, user). Satu adalah gangguan campuran S4 (`text:net:5 + media:cpu:2@60`). Satu lagi adalah lonjakan beban `semua:beban:600`.
- **Basis kontrafaktual.** Run `statis` sah per skenario hanya **2–8** (url-shorten:cpu:2 hanya 2). Basis B1 adalah semua jendela pemicu pada run statis. Basis B2 adalah jendela pemicu pertama semua kebijakan, sebelum ada aksi.
- **Statistik.** Satuan statistik adalah run. IK 95% memakai bootstrap persentil klaster per run (5.000×, seed 20261215), atau interval Wilson untuk proporsi biner per run. Jendela dalam satu run **tidak** dianggap independen.
- **Validasi pemuat data.** Uji U1–U4 semuanya lulus: jumlah run sah, M1 pada 400/400 run, akurasi kontrafaktual yang sama dengan Tugas 1, dan *replay* keputusan 839/839.
- **Reproduksi.** Skrip ada di `hasil/observasi-awal/analisis/`, dan notebooknya `observasi_awal.ipynb`.

### 3.3 Fenomena awal (FA1–FA6)

Label **FA** (fenomena awal) dipakai agar tidak tertukar dengan temuan konfirmatori F1, F2, dan seterusnya di naskah akhir. Angka berupa median antar-run [IK 95%] kecuali dinyatakan lain.

**FA1 — Filter CI ≥ 4 gagal pada service yang jarang berada di CP, bukan pada semua service paralel** (TEMUAN O1; Gbr. B2, B3, C). [FAKTA] Pada jendela injeksi CPU di run statis, hasilnya sebagai berikut:

| Sasaran (n run) | RI | CI | porsi_cp | n *trace* CI/jendela | Akurasi RI+CI (B1) | Akurasi RI saja (B1) |
|---|---|---|---|---|---|---|
| media:cpu:2 (5) | 0,88 [0,83; 0,95] | **2,5** [2,1; 3,8] | 0,027 | **5,9** [4,9; 8,0] | **0,18** [0,08; 0,26] | 0,97 [0,90; 1,00] |
| user:cpu:2 (7) | 0,85 [0,80; 0,88] | **2,4** [1,7; 2,8] | 0,025 | **6,1** [6,0; 10] | **0,06** [0,02; 0,12] | 0,92 [0,87; 0,98] |
| user-mention:cpu:2 (5) | 0,40 [0,26; 0,51] | 194 [105; 208] | 0,15 | 40 [26; 44] | 1,00 [1,00; 1,00] | 0,75 [0,57; 0,93] |
| text:cpu:2 (5) | 0,63 [0,58; 0,67] | 109 [71; 121] | 0,73 | 179 [176; 255] | 1,00 [1,00; 1,00] | 1,00 [1,00; 1,00] |
| post-storage:cpu:2 (5) | 0,46 [0,36; 0,49] | 121 [64; 137] | 1,00 | 241 [172; 257] | 0,92 [0,83; 1,00] | 0,74 [0,62; 0,85] |
| url-shorten:cpu:2 (**2**) | 0,62 | 92 | 0,40 | 108 | 1,00 | 0,93 |

Basis B2 konsisten dengan hasil ini. Akurasi RI+CI adalah 0,13 [Wilson 0,04; 0,38] untuk media (n = 15 run) dan 0,14 [0,06; 0,29] untuk user (n = 36), sedangkan RI saja mencapai 1,00 dan 0,89. Ketika tidak ada kandidat dengan CI ≥ 4, aturan RI+CI tidak memilih apa pun ("diam") pada 0,56 (media) dan 0,31 (user) jendela pemicu.

**FA2 — Pada *delay* jaringan konstan, RI dan CI sasaran datar saat *steady state* dan hanya melonjak di jendela transisi** (TEMUAN O2; Gbr. A1, A2, B1). [FAKTA]
- **text:net:5 (n = 4).** RI turun ke 0,07 [−0,03; 0,17] saat injeksi, tetapi 0,86 [0,85; 0,98] di jendela transisi. CI 1,08 [1,07; 1,08] saat injeksi vs 7,6 [7,2; 7,9] di transisi. Sementara itu, p99 *self-time* di CP naik dari 0,66 ms (normal) ke 5,77 ms.
- **user:net:5 (n = 8) dan S4 (n = 7).** Pola RI-nya sama: 0,09 vs 0,85 dan 0,13 vs 0,78.
- **Akurasi RI saja bergantung pada basis evaluasi.** Pada B1 nilainya 0,10 [0,03; 0,14], 0,14 [0,05; 0,26], dan 0,15 [0,13; 0,18], tetapi pada B2 (jendela pemicu pertama, yaitu jendela transisi) 0,85, 0,36, dan 0,88.
- **p99 *self-time* tetap menunjuk sasaran.** Akurasinya 0,77 dan 0,97 pada kedua skenario *delay*, dan 0,70 [0,59; 0,80] pada S4.
- **Aturan RI+CI tidak pernah memilih sasaran** pada gangguan jaringan (0,00).

**FA3 — *Throttle ratio* memisahkan gangguan CPU dari non-CPU, tetapi tidak menunjuk penyebab pada gangguan campuran** (TEMUAN O3; Gbr. B1). [FAKTA, hanya Eksp. 3/4/4c]
- **Sasaran saat injeksi CPU.** Median θ = 1,00 pada user (n = 7), url-shorten (2), dan post-storage (5). Pada fase normal median 0 (Q3 ≤ 0,02).
- **Sasaran saat injeksi jaringan.** θ = 0,00 pada user:net:5 (8) dan pada text di S4 (7).
- **Non-sasaran.** Porsi jendela-service dengan θ ≥ 0,5 adalah 0,000 pada semua skenario CPU dan jaringan.
- **Akurasi aturan *throttle* (B1).** Nilainya 0,96 [0,91; 1,00] (user:cpu:2) dan 0,95 [0,90; 1,00] (post-storage). Pada user:net:5 aturan ini selalu diam (1,00).
- **Gangguan campuran S4.** Aturan *throttle* memilih media (CPU parsial, bukan penentu *latency*) pada 52/53 jendela.

**FA4 — Pemilihan naif "bocor" ke service anak saat pemanggil kekurangan CPU** (TEMUAN O4; Gbr. C). [FAKTA]
- **text:cpu:2** (5 run, 40 jendela pemicu). Naif memilih text 25×, url-shorten 8×, dan user-mention 7×, sehingga akurasinya 0,62 [0,47; 0,78]. RI saja dan RI+CI sama-sama 1,00.
- **post-storage:cpu:2.** Polanya berbalik: RI saja 0,74 [0,62; 0,85] lebih rendah daripada naif 0,95.

**FA5 — Deteksi hampir selalu tepat satu jendela; yang membedakan kebijakan adalah ketepatan aksi pertama** (TEMUAN O5; Gbr. D1, D2). [FAKTA]
- **Jeda t0 → pelanggaran pertama.** Median 15,3–17,2 s pada skenario CPU, S4, dan beban; 241 dari 280 run berada di rentang 15–18 s. Pengecualiannya user:net:5, misalnya statis 23,5 s [IQR 15,9–31,3].
- **Ketepatan aksi pertama.** Pada gangguan CPU, M1 median 0,23 bila aksi pertama tepat sasaran (n = 81 run) vs 0,62 bila salah sasaran (n = 11).
- **Waktu aksi pertama vs M1.** Korelasinya lemah: Spearman ρ = +0,23 [IK 95% +0,00; +0,44] (n = 92).
- **Gangguan jaringan.** Tidak ada kebijakan yang mempercepat pemulihan. Pada text:net:5 semua kebijakan pulih ≈ 150 s, dengan M1 0,69–0,72.

**FA6 — Pada lonjakan beban, service akar di-*throttle* tetapi CI-nya di bawah ambang** (TEMUAN O6; Gbr. A2). [FAKTA, n = 7]
- **compose-post.** θ = 1,00, RI 0,77, tetapi CI 3,0.
- **Akurasi aturan RI+CI.** Bila compose-post dianggap sasaran, aturan ini memilihnya pada 0,24 dari 49 jendela.
- **Status.** "Sasaran" pada skenario ini tidak didefinisikan di pra-registrasi Tugas 1, sehingga angka ini hanya petunjuk.

### 3.4 Pola dan anomali yang belum terjelaskan

**(1) Mekanisme CI < 4 pada media dan user: dua penjelasan bersaing.** Data Tugas 1 tidak dapat membedakan keduanya karena p50, p99, dan n per service tidak dicatat (G3).

- **Mekanisme (a), "p50 ikut naik"** (penjelasan Tugas 1). Seluruh panggilan ke service sasaran melambat merata, sehingga p99 dan p50 naik hampir proporsional dan rasionya tetap kecil.
- **Mekanisme (b), "efek seleksi dan sampel kecil".**
  - *Seleksi.* CI hanya dihitung dari *trace* saat service berada di CP. Untuk media dan user, *trace* itu justru *trace* yang lambat, sehingga seluruh sampel CI berasal dari ekor distribusi.
  - *Sampel kecil.* [FAKTA dari kode] CI dihitung dari ≈ 6 *trace* per jendela (media 5,9 [4,9; 8,0]; user 6,1 [6,0; 10]), dan fungsi `_persentil` di `jejak_sn.py` memakai indeks `ceil(0,99·n) − 1`. Untuk n < 100 indeks ini selalu menunjuk elemen terakhir, sehingga **p99 = nilai maksimum** dan CI = maksimum/median dari ±6 angka.¹
  - *Tanpa batas minimum.* Ambang minimum sampel (`min_sampel = 20`) hanya diterapkan pada jumlah semua panggilan service, bukan pada jumlah *trace* di CP. Jadi tidak ada batas minimum sampel untuk CI.
  - Seberapa besar peran (b) dibanding (a) masih [DUGAAN].
- **Prediksi yang membedakan keduanya** (diuji di Tahap 4):
  - Jika (a) dominan, CI yang dihitung dari **semua** panggilan (tanpa syarat di CP) juga < 4, dan p50 di CP naik jauh dibanding fase normal.
  - Jika (b) dominan, CI dari semua panggilan ≥ 4, dan CI di CP **naik** ketika n_cp diperbesar tanpa mengubah gangguan, misalnya dengan menaikkan laju *sampling* Jaeger.
  - Kedua mekanisme bisa bekerja bersama. Yang perlu diukur adalah porsi masing-masing.

¹ TEMUAN-AWAL menulis "n ≤ 100". Pemeriksaan ulang rumus memberi batas yang tepat n ≤ 99: pada n = 100, indeksnya 98, yaitu elemen kedua terbesar. Perbedaan ini tidak memengaruhi kasus media/user (n ≈ 6).

**(2) Koreksi: user-mention tidak mengalami CI < 4.** Rumusan arah penelitian di RENCANA §2 menyebut kegagalan CI pada "service paralel yang melambat merata". Data menunjukkan CI user-mention saat injeksi CPU justru sangat tinggi (194 [105; 208]), dan aturan RI+CI memilihnya dengan benar di 40/40 jendela. Fenomena "RI tinggi tetapi CI < 4" **hanya** terlihat pada media dan user. Keduanya hampir tidak pernah berada di CP (porsi_cp normal ≈ 0, saat injeksi ≈ 0,025–0,027). Karena itu, "posisi" dioperasionalkan sebagai **porsi_cp**, bukan label paralel/berurutan.

**(3) Anomali lain yang memengaruhi rancangan** (TEMUAN §3):
- **A2.** user:net:5 berada di dekat ambang: p99 CP saat injeksi 12,2 ms vs SLO 12,35 ms, dan M1 statis bimodal (0,15–0,83; n = 8). Skenario ini cocok untuk investigasi *boundary*, tetapi buruk sebagai pembanding kebijakan.
- **A3.** M1 bimodal pada beberapa sel kebijakan, misalnya user:cpu:2 throttle2: 0,08; 0,17; 0,92. Median saja tidak memadai.
- **A4.** Banyak run tersensor "tak pulih", termasuk statis pada beban 7/7. Periode pasca-injeksi 60 s terlalu pendek.
- **A5–A6.** Ada 11 run dengan pelanggaran sebelum injeksi, dan *baseline* bergeser antareksperimen (median p99 pra-gangguan 5,84 → 8,59 ms). Penyebabnya belum diketahui [DUGAAN: *state* basis data atau beban host]. Data lintas hari tidak boleh digabung tanpa blok.
- **A7.** Akurasi berbeda besar antara basis B1 dan B2 (FA2), sehingga basis evaluasi harus ditetapkan di pra-registrasi.

**(4) Dugaan mekanisme FA2, FA3, dan FA4** (belum diuji):
- **FA2.** *Delay* konstan menambah nilai yang sama ke setiap *trace*. Kovarians dengan T_CP tidak bertambah (RI ≈ 0) dan distribusi bergeser tanpa melebar (CI ≈ 1). Lonjakan di transisi berasal dari campuran *trace* sebelum dan sesudah t0.
- **FA3.** Pemisahan 0 vs 1 terlalu bersih karena intensitasnya penuh (2 *worker* pada 1 core).
- **FA4.** *Self-time* dihitung dari *span* klien pemanggil, termasuk jaringan dan antrean. Akibatnya kelambatan text sebagian tercatat sebagai milik anaknya.

### 3.5 Implikasi untuk rancangan eksperimen Tugas 2

1. **Instrumen** harus menutup G1 (*event* dan status limit Kubernetes), G3 (p50, p99, dan n di CP), G7 (cap waktu injeksi per pod), dan G8 (beban host) sebelum data utama diambil. Instrumen untuk butir-butir ini sudah disiapkan di `hasil/eksperimen/` (`autoscaler_pasif.py`, `pantau_pod.py`, `injeksi-t2.sh`). G4 (*trace* mentah) diperlukan untuk H5.
2. **Desain observasi pasif** (`statis`) dipertahankan, karena satu run menilai semua aturan sekaligus (U4: 839/839).
3. **Jumlah repetisi awal** (TEMUAN §4, dihitung ulang setelah pilot):
   - **25 run per skenario** untuk observasi pasif. Ukuran ini mencukupi P75 konservatif untuk akurasi (21), jeda deteksi (9), dan CI sasaran (10).
   - **≥ 10 run per tingkat** untuk grid intensitas, lalu kurva dimodelkan dengan regresi logistik.
   - Perbandingan kebijakan dengan M1 pada W = 0,10 butuh ≥ 60 run per sel (median konservatif), sehingga tidak realistis sebelum minggu ke-17.
4. **Periode pasca-injeksi** diperpanjang menjadi ≥ 120 s (A4), dan basis evaluasi B1/B2 ditetapkan di pra-registrasi (A7).

---

## 4. Calon RQ yang direvisi, hipotesis, dan batas kesimpulan

### 4.1 Revisi terhadap RENCANA §3

| RQ di RENCANA | Revisi | Alasan dari observasi awal |
|---|---|---|
| RQ1: posisi (berurutan vs paralel) × jenis gangguan | Posisi dioperasionalkan sebagai **porsi_cp** sasaran | FA1 dan koreksi user-mention (§3.4 butir 2) |
| RQ2: urutan dan jeda temporal | Dipersempit ke jeda **per sinyal** (kapan sinyal sasaran melewati ambang relatif terhadap t0 dan pelanggaran pertama) serta efek jendela transisi | FA2, FA5: deteksi pelanggaran selalu ≈ 1 jendela; variasi justru ada pada sinyal |
| RQ3: *boundary* CI, mekanisme "p50 ikut naik" | Menguji **dua** mekanisme pesaing dengan dua faktor tunggal terpisah (intensitas dan laju *sampling*) | §3.4 butir 1 |
| RQ4: biaya kebijakan (opsional) | Tetap opsional dan sekunder | TEMUAN §4: n per sel untuk M1 tidak realistis |

### 4.2 Calon RQ (dapat dijawab secara empiris)

- **RQ1 (*quantitative/behavioral*).** Pada gangguan CPU dan *delay* jaringan yang diinjeksikan ke service dengan porsi_cp berbeda, berapa nilai RI, CI, p99 *self-time*, dan *throttle ratio* service sasaran, serta berapa akurasi pemilihan masing-masing aturan (naif, p99 CP, RI saja, RI+CI, *throttle*) beserta IK 95% tingkat run?
- **RQ2 (*explanatory/boundary*).** Pada service dengan porsi_cp rendah (media, user), pada intensitas gangguan CPU berapa CI sasaran melewati 4,0? Seberapa besar CI < 4 dijelaskan oleh kenaikan p50 dan seberapa besar oleh ukuran sampel kecil dengan seleksi *trace* di CP?
- **RQ3 (*relational/temporal*).** Bagaimana urutan dan jeda antara t0, pelanggaran SLO pertama, dan saat tiap sinyal sasaran melewati ambangnya? Apakah respons RI dan CI terhadap gangguan jaringan bergantung pada variabilitas *delay* (konstan vs ber-*jitter*) dan bukan pada besarnya?
- **RQ4 (*comparative*, opsional).** Pada dua skenario CPU, berapa biaya CPU (core·s) dan porsi run "pulih ≤ 60 s" dari kebijakan yang memakai sinyal berbeda?

### 4.3 Hipotesis untuk eksperimen konfirmatori (calon isi pra-registrasi)

| ID | Hipotesis (arah dan kriteria) | Desain uji | RQ | Asal |
|---|---|---|---|---|
| H1 | Akurasi RI+CI (B1) < 0,5 pada media:cpu:2 dan user:cpu:2, serta > 0,9 pada text:cpu:2 dan user-mention:cpu:2. Didukung bila batas IK 95% berada di sisi ambang yang sesuai | Observasi pasif, 25 run/skenario, urutan acak | RQ1 | FA1 |
| H2a | Mekanisme (a): pada media/user saat injeksi, CI dari **semua** panggilan < 4 dan p50 di CP ≥ 2× p50 normal [ambang 2× masih usulan, ditetapkan sebelum data] | Komponen CI dicatat (G3) pada run H1 | RQ2 | §3.4 |
| H2b | Mekanisme (b): pada intensitas tetap, median CI di CP naik bersama n_cp ketika laju *sampling* Jaeger dinaikkan (mis. 0,1 → 0,5 → 1,0) | Satu faktor: laju *sampling*. Kendala: *overhead tracing* bisa ikut berubah [DUGAAN], jadi p99 CP dan beban host dipantau | RQ2 | §3.4 |
| H2c | Ada intensitas gangguan CPU pada media/user yang membuat median CI sasaran melewati 4,0. Titik potong diestimasi dengan regresi logistik | Satu faktor: intensitas (porsi kuota/jumlah *worker*), ≥ 10 run per tingkat | RQ2 | FA1, K2 |
| H3 | Pada rata-rata *delay* yang sama, *delay* ber-*jitter* menaikkan RI dan CI sasaran saat *steady state* dibanding *delay* konstan | Satu faktor: konstan vs *jitter* (mis. 5 ms vs 5 ± 2 ms) | RQ3 | FA2, K3 |
| H4 | Median θ sasaran melewati 0,5 pada intensitas CPU tertentu. Dilaporkan apakah titik ini mendahului atau menyusul titik saat p99 CP melewati SLO (pertanyaan *boundary*, tanpa arah) | Grid intensitas H2c | RQ1, RQ2 | FA3, K4 |
| H5 (opsional) | *Self-time* berbasis *span* server mengurangi "kebocoran" naif pada text:cpu:2 | Butuh *trace* mentah (G4) | RQ1 | FA4, K6 |

### 4.4 Yang **belum boleh** disimpulkan

1. **Semua angka FA1–FA6 bersifat eksploratif.** Angka ini dipakai untuk merumuskan H1–H5, bukan untuk mengujinya. Naskah harus menyebutnya sebagai observasi awal.
2. **Klaim kausal tentang mekanisme CI < 4 belum boleh dibuat.** Baik (a) maupun (b) belum diuji.
3. **"FIRM gagal" tidak boleh diklaim.** Yang diamati adalah aturan sederhana RI+CI dengan ambang 4,0 hasil kalibrasi sendiri, bukan SVM dan RL milik Qiu dkk. (2020).
4. **TRIM atau kebijakan mana pun tidak boleh diklaim lebih baik dalam SLO.** n per sel 3–5, IK lebar, dan M1 bimodal (A3).
5. **"Aksi salah sasaran menyebabkan M1 lebih tinggi" tidak boleh diklaim.** FA5 bersifat observasional, dan kebijakan juga berbeda dalam langkah dan gerbang.
6. **Batas *throttle* pada kekurangan CPU parsial belum diketahui.** Pemisahan 0/1 hanya teramati pada intensitas penuh.
7. **Generalisasi tidak boleh dibuat.** Data berasal dari satu aplikasi, satu *endpoint*, satu host, dan gangguan sintetis, tanpa limit CPU yang dicabut (Shetty dkk., 2025). Hasilnya tidak boleh digeneralisasi ke produksi.
8. **FA6 (lonjakan beban) belum boleh disimpulkan.** "Sasaran" skenario ini tidak terdefinisi sebelumnya dan n = 7.

---

## 5. Draf paragraf naskah (bahan §4.5 B–D)

*Catatan: draf berbahasa Indonesia. Bila jurnal tujuan JUTI (wajib Inggris), paragraf ini diterjemahkan.*

**§4.5 B, P1 — Objek.** Objek observasi penelitian ini adalah rantai keputusan lokalisasi untuk *autoscaling* CPU vertikal pada DeathStarBench Social Network (Gan dkk., 2019a). Rantai tersebut dimulai dari gangguan pada satu service, berlanjut ke kenaikan *latency critical path* dan perubahan sinyal per service, lalu ke pemilihan service oleh aturan lokalisasi, dan berakhir pada pemulihan SLO. Satuan pengamatan adalah satu service dalam satu jendela 15 s, sedangkan satuan repetisi adalah satu run.

**§4.5 B, P2 — Komponen dan interaksi.** Generator beban mengirim 200 permintaan per detik ke *endpoint* `compose-post`. Jaeger mencatat 10% *trace*. Pada setiap jendela, pencatat mengekstraksi *critical path* dengan aturan anak yang selesai terakhir (Qiu dkk., 2020; Z. Zhang dkk., 2022), lalu menghitung RI, CI, p99 *self-time*, dan porsi_cp untuk 11 service, serta membaca *throttle ratio* dari cgroup (Linux Kernel Documentation, t.t.; Wang dkk., 2024). Aturan pemilihan dievaluasi secara kontrafaktual pada run tanpa aksi, sehingga semua aturan dinilai pada kondisi sistem yang sama.

**§4.5 B, P3 — Batas.** Observasi dibatasi pada satu aplikasi, satu *endpoint*, satu host emulasi, dan aksi berupa limit CPU. Skala horizontal, memori, I/O, dan *deployment* tanpa limit CPU tidak dianalisis. Sinyal *throttle* hanya ada bila limit dipasang (Shetty dkk., 2025).

**§4.5 D, P1–P2 — Tujuan dan prosedur.** Observasi awal memakai 280 run sah dari 400 run Tugas 1 pada sepuluh skenario gangguan. Tujuannya merumuskan fenomena dan kebutuhan instrumen, bukan menguji hipotesis. Ketidakpastian dihitung per run dengan bootstrap klaster.

**§4.5 D, P3 — Fenomena.** Pada gangguan CPU, aturan RI+CI hanya memilih media dengan benar pada 0,18 [0,08; 0,26] jendela pemicu, sedangkan RI saja mencapai 0,97 [0,90; 1,00]. Penyebabnya adalah CI media yang tetap 2,5 walaupun RI-nya 0,88. Pola yang sama terjadi pada user (0,06 vs 0,92). Sebaliknya, pada user-mention, text, dan post-storage, CI ≥ 4 di semua jendela injeksi. Pada *delay* jaringan konstan, RI dan CI sasaran hanya melonjak di jendela transisi.

**§4.5 D, P4 — Anomali.** CI media dan user dihitung dari ±6 *trace* per jendela, sehingga p99 sama dengan nilai maksimum. Data awal belum dapat membedakan apakah CI rendah disebabkan oleh p50 yang ikut naik atau oleh sampel kecil yang seluruhnya berasal dari ekor distribusi.

**§4.5 D, P5 — Arah lanjutan.** Eksperimen konfirmatori mencatat komponen CI dan memvariasikan satu faktor pada satu waktu, yaitu intensitas gangguan dan laju *sampling*. Setiap kondisi diulang secara independen untuk menguji apakah pola awal tetap muncul.

---

## 6. Konsep kunci (persiapan tanya-jawab)

- **Mengapa objeknya "rantai keputusan", bukan Kubernetes?** Soal (§3.1) meminta subsistem dengan input, *state*, dan output yang jelas. Rantai sinyal → pilihan → pemulihan memiliki ketiganya dan dapat diamati per jendela.
- **Mengapa posisi diukur dengan porsi_cp?** Label "paralel" tidak cukup: user-mention juga bukan service berurutan utama, tetapi CI-nya tinggi. Yang membedakan media/user adalah seberapa jarang service itu berada di CP.
- **Dua mekanisme CI rendah.** (a) Seluruh distribusi bergeser sehingga rasio tetap kecil. (b) Hanya *trace* lambat yang masuk sampel CI, dan dengan ±6 sampel p99 sama dengan maksimum. Uji pembedanya: hitung CI dari semua panggilan, dan naikkan n lewat laju *sampling*.
- **Mengapa eksploratif?** Data sudah pernah dilihat dan aturan analisis dibuat sesudahnya. Konfirmasi memerlukan data baru dengan pra-registrasi.

---

## Daftar Pustaka

Dean, J., & Barroso, L. A. (2013). The tail at scale. *Communications of the ACM, 56*(2), 74–80. https://doi.org/10.1145/2408776.2408794

Gan, Y., Zhang, Y., Cheng, D., Shetty, A., Rathi, P., Katarki, N., Bruno, A., Hu, J., Ritchken, B., Jackson, B., Hu, K., Pancholi, M., He, Y., Clancy, B., Colen, C., Wen, F., Leung, C., Wang, S., Zaruvinsky, L., … Delimitrou, C. (2019a). An open-source benchmark suite for microservices and their hardware-software implications for cloud & edge systems. Dalam *Proceedings of the 24th International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS '19)* (hlm. 3–18). Association for Computing Machinery. https://doi.org/10.1145/3297858.3304013

Linux Kernel Documentation. (t.t.). *CFS bandwidth control*. Diakses 15 Desember 2026, dari https://docs.kernel.org/scheduler/sched-bwc.html

Qiu, H., Banerjee, S. S., Jha, S., Kalbarczyk, Z. T., & Iyer, R. K. (2020). FIRM: An intelligent fine-grained resource management framework for SLO-oriented microservices. Dalam *14th USENIX Symposium on Operating Systems Design and Implementation (OSDI 20)* (hlm. 805–825). USENIX Association. https://www.usenix.org/conference/osdi20/presentation/qiu

Shetty, C. C., Chakraborty, S., Franke, H., Shwartz, L., Narayanaswami, C., Gupta, I., & Jha, S. (2025). CPU-limits kill performance: Time to rethink resource control. Dalam *Proceedings of the 2025 ACM Symposium on Cloud Computing (SoCC '25)* (hlm. 125–133). Association for Computing Machinery. https://doi.org/10.1145/3772052.3772219

Wang, Z., Li, P., Liang, C.-J. M., Wu, F., & Yan, F. Y. (2024). Autothrottle: A practical bi-level approach to resource management for SLO-targeted microservices. Dalam *21st USENIX Symposium on Networked Systems Design and Implementation (NSDI 24)* (hlm. 149–165). USENIX Association. https://www.usenix.org/conference/nsdi24/presentation/wang-zibo

Zhang, Z., Ramanathan, M. K., Raj, P., Parwal, A., Sherwood, T., & Chabbi, M. (2022). CRISP: Critical path analysis of large-scale microservice architectures. Dalam *2022 USENIX Annual Technical Conference (USENIX ATC 22)* (hlm. 655–672). USENIX Association. https://www.usenix.org/conference/atc22/presentation/zhang-zhizhou

> Catatan: sufiks "2019a" dipakai karena Gan dkk. (2019) juga merujuk Seer di dokumen Tahap 2. Bila Seer tidak dikutip di naskah akhir, sufiks dihapus.
