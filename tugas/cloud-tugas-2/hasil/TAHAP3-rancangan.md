# Tahap 3 — Rancangan Observasi dan Eksperimen Konfirmatori

> RENCANA langkah 3.1 (arsitektur dan titik observasi), 3.2 (*Observation Matrix* dan *Research Traceability Matrix*), serta ringkasan 3.4 (pra-registrasi). Disusun 15 Desember 2026 sebagai bahan naskah §4.5 E (*Observation Framework and System Architecture*), §4.6 A–F (*Experimental Methodology*), dan §4.6 G (*Data Analysis Method*).
> **Dasar:** `TAHAP1-observasi-awal.md` (OP1–OP8, AT1–AT10, FA1–FA6), `TAHAP2-gap-positioning.md` (gap), `eksperimen/PILOT.md` (19 run eksploratif), `eksperimen/LINGKUNGAN.md`, dan `observasi-awal/TEMUAN-AWAL.md`.
> **Dokumen pasangan:** `eksperimen/PRAREGISTRASI-T2.md` memuat RQ, hipotesis, kriteria keputusan, aturan pengecualian, dan rencana analisis yang mengikat. Bila dokumen ini dan pra-registrasi berbeda, **pra-registrasi yang berlaku**.
> Konvensi: [FAKTA] = terukur dari log; [DUGAAN] = belum diuji; [PERLU SUMBER] = belum ada rujukan di `catatan-riset.md`. Sitasi memakai APA 7.

---

## 0. Perubahan rancangan setelah pilot

Pilot 19 run (`PILOT.md` §6) mengubah dugaan mekanisme dari Tahap 1. Ada tiga temuan pilot yang menggeser rancangan. Ketiganya masih eksploratif.

1. **"p50 ikut naik" tidak terlihat pada semua *span* media.** p50 waktu-sendiri semua *span* media hampir tetap (0,15 → 0,16–0,21 ms), sedangkan CI semua *span* naik menjadi 43–368. Kenaikan p50 hanya terjadi di dalam subset *trace* ketika media berada di *critical path* (CP). Dugaan utama bergeser ke **efek seleksi CP**.
2. **Sampel kecil tidak menjelaskan level CI.** Menaikkan *sampling* 0,1 → 1,0 menaikkan n di-CP dari ±6 menjadi ±100 per jendela, tetapi CI di-CP tetap 2,49 (media) dan 3,00 (user).
3. ***Boundary* text berada di bawah grid lama.** CI text sudah 74 pada 1,2 core, sehingga grid text diperluas ke bawah (0,25–1,2 core).

Akibatnya, RQ dan hipotesis Tahap 1 disusun ulang sebagai berikut.

| Tahap 1 | Tahap 3 / pra-registrasi | Alasan |
|---|---|---|
| RQ1 (nilai sinyal dan akurasi per porsi_cp) | **RQ1** tetap; aturan TRIM ditambahkan sebagai kontrafaktual | `autoscaler_pasif.py` mencatat `kf_trim` |
| RQ2 (*boundary* CI + mekanisme p50 vs sampel kecil) | Dipecah: mekanisme menjadi **RQ2** (tiga penjelasan: seleksi CP, p50 ikut naik, sampel kecil); *boundary* pindah ke **RQ3** | Pilot memisahkan dua pertanyaan ini secara empiris |
| RQ3 (urutan temporal + *delay* konstan vs *jitter*) | **RQ3**: urutan pelintasan ambang lintas intensitas dan relatif terhadap t0. **Lengan *jitter* dihapus** dan dipindah ke pekerjaan lanjutan | Anggaran mesin ±29 jam sudah penuh; *jitter* tidak diuji di pilot sehingga n-nya belum bisa dijustifikasi |
| RQ4 (biaya kebijakan, opsional) | Tidak dijalankan sebagai eksperimen konfirmatori | n per sel untuk M1 > 60 (TEMUAN-AWAL §4) |
| H1 | H1a (akurasi), ditambah H1b (porsi lolos CI, memisahkan komponen yang gagal) | — |
| H2a (p50 ikut naik), H2b (sampling), H2c (*boundary* CI) | H2a (efek seleksi), H2b (sampling bukan penyebab), H3a (*boundary* media) | Arah H2a berbalik setelah pilot |
| H3 (*jitter*) | Dihapus | Lihat di atas |
| H4 (*throttle* 0,5 vs SLO) | Masuk ke H3a | — |
| H5 (*self-time* berbasis *span* server) | Analisis eksploratif | *Trace* mentah tersedia, tetapi tidak ada hipotesis berarah |
| — | **H3b** (*boundary* CI text), **H4** (mekanisme pergeseran p50 pada *delay* jaringan) | Pilot §6 butir 2 dan 4 |

---

## 1. Arsitektur sistem dan titik observasi (RENCANA 3.1)

### 1.1 Diagram

```mermaid
flowchart LR
  subgraph STIM["Stimulus terkendali (di luar batas sistem)"]
    WRK["wrk2<br/>200 RPS open-loop, -D exp<br/>endpoint compose-post"]
    INJ["injeksi-t2.sh<br/>stress-ng --cpu N@L (CPU)<br/>tc netem delay (jaringan)<br/>cap waktu ms per pod"]
  end

  subgraph KIND["Cluster kind: 4 node container pada 1 host WSL2 (24 CPU logis)"]
    NGX["nginx-thrift"]
    subgraph SN["Social Network: 11 service sasaran, limit 1 core"]
      CPS["compose-post"]
      HIL["10 service hilir<br/>text, media, user, unique-id,<br/>url-shorten, user-mention, post-storage,<br/>user-timeline, home-timeline, social-graph"]
    end
    DB[("MongoDB, Memcached, Redis<br/>bukan kandidat aksi")]
    JAE[("Jaeger all-in-one 1.57<br/>sampling probabilistik 0,1<br/>limit 1 core")]
    PROM[("Prometheus 3.15<br/>cAdvisor 5 s + kube-state-metrics")]
    API["Kubernetes API server"]
  end

  subgraph OBS["Perangkat observasi pasif (tanpa aksi ke cluster)"]
    PAS["autoscaler_pasif.py<br/>jendela 15 s: RI, CI, p50/p99 di-CP dan semua span,<br/>n_dicp, porsi_cp, throttle, kf_* semua aturan"]
    POD["pantau_pod.py<br/>watch pod (ms)"]
    PE["prom_ekspor.py<br/>query_range per run"]
    VM["vmstat 1 s + loadavg"]
  end

  OUT[("results/&lt;folder&gt;/<br/>berkas per run + meta.json")]

  WRK -->|HTTP| NGX --> CPS --> HIL --> DB
  INJ -->|"t0, t1"| HIL
  NGX -.->|span| JAE
  CPS -.->|span| JAE
  HIL -.->|span| JAE
  JAE -->|"API trace, rentang t-18 s s.d. t-3 s"| PAS
  HIL -.->|"cpu.stat via kubectl exec"| PAS
  API -->|"watch pod + event"| POD
  PROM --> PE
  PAS --> OUT
  POD --> OUT
  PE --> OUT
  VM --> OUT
  WRK -->|"histogram latency"| OUT
  INJ -->|"injeksi_pod.csv"| OUT

  OP1(["OP1"]) -.- WRK
  OP2(["OP2"]) -.- INJ
  OP3(["OP3"]) -.- JAE
  OP4(["OP4"]) -.- PAS
  OP5(["OP5"]) -.- HIL
  OP6(["OP6"]) -.- API
  OP7(["OP7"]) -.- PROM
  OP8(["OP8"]) -.- VM
```

Catatan diagram:
- Panah dari injektor menuju kotak "10 service hilir" karena gangguan pada rancangan ini hanya disasarkan ke service hilir (text, media, user, user-mention). Kotak tersebut **tidak** menggambarkan graf panggilan. Struktur graf yang dapat dikutip belum tersedia **[PERLU SUMBER: dokumentasi/kode DeathStarBench untuk graf panggilan `compose-post`]**. Dari data *trace* hanya diketahui bahwa text memanggil url-shorten dan user-mention, sedangkan media dan user hampir tidak pernah berada di CP (TAHAP1 §1.2).
- Pada run observasi pasif, aktuator limit CPU tidak dipakai. Semua aturan pemilihan dihitung **kontrafaktual** dari sinyal yang sama dalam jendela yang sama.

### 1.2 Deskripsi teks diagram (bahan *caption*)

**Versi Indonesia (±110 kata).**
> **Gambar X.** Arsitektur observasi. Generator wrk2 mengirim 200 permintaan/s *open-loop* ke *endpoint* `compose-post` DeathStarBench Social Network (Gan dkk., 2019) pada *cluster* kind empat node di satu host. Injektor menjalankan stress-ng (gangguan CPU) atau tc netem (*delay* jaringan) di dalam *container* service sasaran dan mencatat cap waktu per pod (OP2). Jaeger menyampel 10% *trace* (OP3). Setiap 15 s, pencatat pasif mengekstraksi *critical path*, menghitung RI, CI, p50/p99 waktu-sendiri, porsi_cp, dan *throttle ratio* dari `cpu.stat` (OP4–OP5), lalu mengevaluasi semua aturan pemilihan secara kontrafaktual tanpa aksi. Status pod dan *event* Kubernetes (OP6), metrik Prometheus (OP7), beban host (OP8), dan histogram *latency* klien (OP1) disimpan per run.

**Versi Inggris (untuk JUTI).**
> **Fig. X.** Observation architecture. wrk2 issues 200 open-loop requests/s to the `compose-post` endpoint of the DeathStarBench Social Network on a four-node kind cluster hosted on a single machine. The injector runs stress-ng (CPU interference) or tc netem (network delay) inside the target service container and records per-pod timestamps (OP2). Jaeger samples 10% of traces (OP3). Every 15 s, a passive recorder extracts the critical path, computes RI, CI, p50/p99 self-time, critical-path share, and the CFS throttle ratio from `cpu.stat` (OP4–OP5), and evaluates all selection rules counterfactually without acting. Pod status and Kubernetes events (OP6), Prometheus metrics (OP7), host load (OP8), and client latency histograms (OP1) are stored per run.

### 1.3 Titik observasi, alat, atribut, resolusi, dan berkas keluaran

Nama berkas mengikuti `PILOT.md` §2 dan `eksperimen/README.md`. `<id>` adalah ID run.

| OP | Titik observasi | Alat | Atribut (TAHAP1) | Resolusi waktu | Berkas keluaran |
|---|---|---|---|---|---|
| OP1 | Klien beban | wrk2 `-L -D exp`, 4 *thread*, 10 koneksi | AT1 (W), AT3 (p99 klien) | per run (histogram lengkap) | `<id>.wrk.txt`; kode keluar di `run.csv` (`kode_wrk`) |
| OP2 | Injektor gangguan | `injeksi-t2.sh` (stress-ng / tc netem); verifikasi proses 10 s setelah mulai | AT2 (sasaran, jenis, intensitas, t0, t1) | ms per pod (waktu Unix; jam monoton ditambahkan, lihat §1.4) | `injeksi.csv`, `injeksi_pod.csv` (`t_kirim_unix`); `cek`, `t_inj`, `t0`, `t1` di `<id>.meta.json` |
| OP3 | *Tracing* | Jaeger all-in-one 1.57, *sampler* probabilistik 0,1 (1,0 pada E-S); metrik *collector* | AT1 (`n_trace`), bahan AT4–AT7; laju *span* terbuang | per *trace* (µs), diringkas per 15 s; metrik *collector* per run | `<id>.autoscaler.trace.csv.gz` (satu baris per *trace*), `<id>.jaeger-metrik.txt` |
| OP4 | Pencatat sinyal pasif | `autoscaler_pasif.py` (mengimpor `autoscaler.py` dan `jejak_sn.py` Tugas 1) | AT3 (p99 CP, `picu`), AT4 (RI), AT5 (CI dan komponennya), AT6 (p99 *self-time*), AT7 (porsi_cp, n_dicp), keputusan kontrafaktual `kf_*` | 15 s (*trace* untuk [t−18 s, t−3 s]) | `<id>.autoscaler.csv`, `<id>.autoscaler.csv.konfig.json` |
| OP5 | cgroup CFS | `kubectl exec` membaca `/sys/fs/cgroup/cpu.stat` per *container* di akhir tiap jendela | AT8 (*throttle ratio* θ = Δ`nr_throttled`/Δ`nr_periods`) | 15 s (periode CFS 100 ms) | kolom `<s>_thr` di `<id>.autoscaler.csv` |
| OP6 | Kubernetes API | `pantau_pod.py` (*watch* pod); *event* namespace | AT9 (limit status, restart), status pod | *watch*: ms (waktu terima); *event*: 1 s | `<id>.pod.csv`, `<id>.events.jsonl`; kolom `<s>_pod`, `<s>_limit_status_m`, `<s>_restart` |
| OP7 | Prometheus | `prom_ekspor.py` (`query_range`): cAdvisor (CPU, *throttle*) dan kube-state-metrics (limit *spec*) | AT9 (pemakaian CPU aktual) | *scrape* 5 s, efektif ±15 s | `<id>.prom.csv` |
| OP8 | Host | `vmstat 1`; `/proc/loadavg` per jendela | Variabel kontrol (beban host) | 1 s; 15 s | `<id>.vmstat.txt`; kolom `loadavg1` |
| — | Metadata run | `run-pasif.sh`, *driver* | Parameter, versi kode, node sasaran, kesehatan, *sampling* | per run | `<id>.meta.json`, `run.csv`, `urutan.txt`, `setelan.txt`, `log.txt` |

Atribut AT10 (temporal) tidak punya titik observasi sendiri. Nilainya diturunkan dari OP2 (t0) dan batas jendela OP4 (`jendela_mulai_unix`, `jendela_akhir_unix`).

### 1.4 Sinkronisasi waktu dan penyelarasan

- **Acuan t0** adalah cap waktu kirim perintah injeksi ke pod sasaran (`injeksi_pod.csv`). Semua deret diselaraskan ke t0.
- **Jam monoton.** Pada pilot, jam dinding WSL2 sempat mundur ±0,17 s (`PILOT.md` §7 butir 3). Instrumen utama mencatat jam monoton (CLOCK_BOOTTIME, detik) di samping waktu Unix: `t_kirim_mono` di `injeksi_pod.csv` (t0), `jendela_mulai_mono`/`jendela_akhir_mono`/`bangun_mono`/`t_mono` di `<id>.autoscaler.csv`, `t_mono` di `<id>.pod.csv`, dan blok `mono` di `<id>.meta.json`. Penyelarasan memakai jam monoton.
- **Pergeseran jendela *throttle* terhadap jendela *trace*.** Sinyal *trace* dihitung dari rentang [t−18 s, t−3 s], sedangkan `cpu.stat` dibaca pada t sehingga mencakup [t−15 s, t]. Jendela *throttle* tertinggal 3 s dari jendela *trace* yang dicatat pada baris yang sama [FAKTA dari kode `autoscaler_pasif.py`]. Pada analisis jeda temporal, waktu pelintasan *throttle* memakai akhir jendela cgroup (t), sedangkan sinyal *trace* memakai `jendela_akhir_unix`.
- **Penyimpanan.** Data mentah disimpan apa adanya. Turunan (ringkasan per run, per jendela) dibuat ulang oleh skrip analisis.

### 1.5 Prosedur satu run

| Fase | Durasi | Yang terjadi | Titik observasi aktif |
|---|---|---|---|
| Reset | ±40 s | `reset-social.sh`: semua pod dibuat ulang, limit 1000m, Jaeger kosong; *sampling* diatur sebelum reset bila sel E-S | OP6 |
| *Warm-up* | 60 s | 50 RPS | — |
| Jeda dan cek kesehatan | 20 s | tanpa HPA, 1 pod *Running* per service, limit status 1000m, tanpa qdisc netem | OP6 |
| Pra-gangguan | 45 s | 200 RPS; 3 jendela pertama = jendela pra | OP1, OP3–OP8 |
| Injeksi | 120 s | gangguan di sasaran; verifikasi proses 10 s setelah mulai; 7 jendela penuh di dalam injeksi | semua |
| Pasca-gangguan | 120 s | gangguan dihentikan, beban tetap | OP1, OP3–OP8 |
| Penutupan | — | dump *event*, metrik Jaeger, ekspor Prometheus, `meta.json` | OP3, OP6, OP7 |

Satu run menghasilkan 19 jendela 15 s. Durasi *start-to-start* terukur 421 s (`PILOT.md` §8).

---

## 2. Skenario, kondisi referensi, dan variabel

### 2.1 Skenario observasi

Soal meminta 3–5 skenario yang berbeda secara substantif. Empat blok eksperimen di bawah memenuhi syarat itu karena masing-masing memanipulasi faktor yang berbeda. Rincian sel ada di pra-registrasi §5.

| ID | Blok | Faktor yang diubah | Sel | n/sel | Fenomena yang diamati | RQ |
|---|---|---|---|---|---|---|
| SK1 | **E-U** karakterisasi utama | Sasaran (porsi_cp) × jenis gangguan | nol, text:cpu:2, media:cpu:2, user:cpu:2, user-mention:cpu:2, text:net:5 | 20 | Nilai sinyal sasaran, akurasi tiap aturan, komponen CI, urutan temporal | RQ1, RQ2, RQ3 |
| SK2 | **E-B1** *boundary* media | Intensitas CPU pada service berporsi_cp rendah | 0,5; 1,0; 1,2; 1,4; 1,6; 2,0; 4,0 core | 10 (2,0 core dari E-U) | Titik pelintasan *throttle*, RI, CI, dan SLO | RQ3 |
| SK3 | **E-B2** *boundary* text | Intensitas CPU pada service berporsi_cp tinggi | 0,25; 0,5; 1,0; 1,2 core (+ 2,0 dari E-U) | 10 | Titik pelintasan CI ≥ 4 | RQ3 |
| SK4 | **E-S** *sampling* | Laju *sampling* Jaeger 1,0 vs 0,1 | nol, media:cpu:2, user:cpu:2 pada 1,0 | 10 (lengan 0,1 dari E-U) | CI di-CP pada n besar | RQ2 |

**Kondisi referensi (*baseline*):** sel `nol` (tanpa gangguan, 200 RPS, *sampling* 0,1). Sel ini dipakai sebagai (a) acuan nilai sinyal normal, (b) laju pemilihan positif palsu tiap aturan, dan (c) tingkat intensitas 0 pada analisis *boundary*.

### 2.2 Variabel

| Jenis | Variabel |
|---|---|
| Independen | Sasaran gangguan (dioperasionalkan sebagai porsi_cp), jenis gangguan (CPU vs *delay* jaringan), intensitas CPU (core permintaan nominal = N·L/100), laju *sampling* Jaeger |
| Dependen | Akurasi tiap aturan; RI, CI di-CP, CI semua *span*, p50 di-CP, p50 semua *span*, n_dicp, θ sasaran; p99 CP dan status SLO; jeda pelintasan relatif t0 |
| Dikendalikan | 200 RPS, satu *endpoint*, limit 1000m untuk 11 service, SLO 12,35 ms, CI_MIN 4,0, THR_MIN 0,5, jendela 15 s, durasi fase, image yang sama, reset sebelum setiap run, Jaeger limit 1 core |
| Pengganggu (dicatat, tidak dikendalikan) | Node penempatan pod sasaran (berubah tiap reset), beban host (vmstat, loadavg), pergeseran *baseline* antarhari, *span* terbuang Jaeger |

Pengendalian pengganggu dilakukan dengan **blok replikasi teracak** (pra-registrasi §5.3). Setiap blok memuat satu run dari setiap sel dalam urutan acak, sehingga pergeseran lambat (misalnya *baseline* yang naik antarhari, TEMUAN-AWAL A6) tersebar merata ke semua sel.

---

## 3. *Observation Matrix* (RENCANA 3.2)

Kolom mengikuti SOAL §5: ID, objek, atribut, stimulus, fokus fenomena, metrik/satuan, *observation point*, metode analisis, dan RQ terkait.

| ID | Objek | Atribut | Stimulus | Fokus fenomena | Metrik/satuan | *Observation point* | Metode analisis | RQ terkait |
|---|---|---|---|---|---|---|---|---|
| OM1 | Aturan pemilihan service (lokalisasi ala FIRM, naif, RI saja, *throttle*, TRIM) | AT4, AT5, AT6, AT7, AT8 → keputusan `kf_*` | SK1: gangguan CPU 2 *worker* (2,0 core) pada text, media, user, user-mention; *delay* 5 ms pada text | Ketepatan pemilihan sasaran menurut posisi (porsi_cp) dan jenis gangguan | Akurasi = porsi jendela injeksi dengan pilihan = sasaran (0–1); laju "diam" (0–1) | OP4 (+OP3, OP5) | Agregasi ke tingkat run, lalu rerata antar-run + IK95% *bootstrap* tingkat run; perbandingan antaraturan dalam run yang sama | RQ1 |
| OM2 | Sinyal service sasaran | AT4 RI, AT5 CI di-CP, AT6 p99 *self-time*, AT8 θ | SK1 | Profil nilai sinyal saat injeksi vs pra | RI (−1 s.d. 1), CI (rasio), p99 (ms), θ (0–1) | OP4, OP5 | Median jendela per run → median antar-run + IK95%; distribusi (kotak/titik) per sel | RQ1 |
| OM3 | Posisi service pada CP | AT7 porsi_cp, n_dicp | SK1, SK2 | Seberapa sering sasaran berada di CP dan berapa sampel CI | proporsi; *trace*/jendela | OP3, OP4 | Median per run; hubungan porsi_cp ↔ akurasi lokalisasi lintas sel | RQ1, RQ2 |
| OM4 | Komponen CI | AT5: p50 dan p99 di-CP, p50 semua *span*, CI semua *span* | SK1 (media, user, text:net:5) | Efek seleksi CP vs "p50 ikut naik" | Rasio p50 inj/pra (semua *span*); rasio p50 di-CP inj / p50 semua *span* pra; CI semua *span* vs CI di-CP | OP4 (+OP3 *trace* mentah) | Median antar-run + IK95% terhadap ambang pra-registrasi (H2a, H4) | RQ2 |
| OM5 | Estimator CI terhadap ukuran sampel | AT5, AT7 (n_dicp), AT1 (`n_trace`) | SK4: *sampling* 1,0 vs 0,1 pada nol, media:cpu:2, user:cpu:2 | Apakah CI < 4 hilang bila sampel CI besar | CI di-CP (rasio); selisih ln CI (1,0 − 0,1); n_dicp/jendela | OP3, OP4 | Uji satu faktor; median + IK95%; selisih rerata ln CI + IK *bootstrap* | RQ2 |
| OM6 | Respons sinyal media terhadap intensitas | AT8 θ, AT4 RI, AT5 CI, AT3 p99 CP | SK2: 0–4,0 core pada media (nol = 0) | Batas intensitas tiap sinyal dan urutan pelintasannya | Peluang pelintasan per run (0–1) vs intensitas (core); titik 50% (core) | OP4, OP5 | Regresi logistik lintas level (cadangan: regresi monoton); IK *bootstrap* terstratifikasi; selisih titik 50% *throttle* vs SLO | RQ3 |
| OM7 | Respons CI text terhadap intensitas | AT5 CI, AT3 p99 CP | SK3: 0–2,0 core pada text | Lokasi batas CI ≥ 4 pada service berporsi_cp tinggi | Titik 50% (core) + IK95% | OP4 | Sama dengan OM6 | RQ3 |
| OM8 | Urutan temporal rantai gangguan → sinyal → pelanggaran | AT10 (dari AT2, AT3, AT4, AT5, AT8) | SK1 (sel CPU dan jaringan) | Sinyal mana yang melintas lebih dulu relatif t0 dan relatif pelanggaran SLO pertama | Jeda t0 → jendela pelintasan pertama (s); porsi run dengan urutan tertentu | OP2, OP4, OP5 | Penyelarasan ke t0 (jam monoton); median jeda + IK95%; tabel urutan per run | RQ3 |
| OM9 | Kualitas layanan | AT3 p99 CP, status SLO; p99 klien | SK1–SK4 | Dampak gangguan terhadap SLO (penentu "pelanggaran") | ms; porsi jendela > 12,35 ms | OP1, OP4 | Median antar-run + IK95%; dipakai sebagai kovariat dan *outcome* SLO pada OM6 | RQ1, RQ3 |
| OM10 | Gangguan jaringan | AT5, AT6, AT8, p50 semua *span* | SK1: text:net:5 | Pergeseran distribusi merata (p50 ikut naik) tanpa *throttle* | θ; CI di-CP; rasio p50 semua *span* inj/pra | OP4, OP5 | Median + IK95% terhadap ambang H4 | RQ2 |
| OM11 | Integritas lingkungan dan instrumen (anomali) | AT1 (`n_trace`), *span* terbuang, restart, p99 CP pra, beban host, node penempatan | SK1–SK4 | Run menyimpang: *baseline* tinggi, *span* hilang, restart, gangguan tidak aktif, *overhead sampling* | proporsi run dikecualikan; % *span* terbuang; idle CPU host (%) | OP3, OP6, OP8, metadata | Aturan O6/O6b/O7 pra-registrasi; tabel pengecualian; analisis sensitivitas | semua |

**Cakupan tingkat dan dimensi observasi (SOAL §3.2–§3.3).**

| Tingkat/dimensi | Dipenuhi oleh |
|---|---|
| *Descriptive* | OM2, OM3, OM9 |
| *Quantitative* | OM1, OM2, OM5 (semua dengan IK tingkat run) |
| *Behavioral* | OM6, OM7 (respons terhadap intensitas) |
| *Relational* | OM4 (komponen CI ↔ CI), OM5 (n_dicp ↔ CI), OM8 (urutan temporal) |
| *Explanatory* | OM4, OM5, OM10 (uji mekanisme satu faktor dan bukti mekanistik) |
| *Boundary* | OM6, OM7 |
| Dimensi temporal | OM8 |
| Dimensi statistik | semua OM (median, IK, distribusi antar-run) |
| Dimensi relasional | OM4, OM5, OM8 |
| Dimensi *boundary* | OM6, OM7 |
| Dimensi anomali | OM11; positif palsu pada `nol` (OM1); kontradiksi *throttle* 1 *worker* (`PILOT.md` §6 butir 1) diuji di SK2 level 1,0 core |
| Dimensi komparatif | OM1 (antaraturan), OM5 (antar-*sampling*), OM6 vs OM7 (media vs text) |

Analisis hubungan antarvariabel yang diwajibkan soal (minimal dua): (1) komponen CI ↔ CI dan n_dicp ↔ CI (OM4, OM5); (2) intensitas ↔ peluang pelintasan tiap sinyal (OM6, OM7); (3) urutan temporal sinyal ↔ pelanggaran (OM8). Investigasi *boundary* dipenuhi oleh OM6–OM7, sedangkan investigasi anomali oleh OM11.

---

## 4. *Research Traceability Matrix* (RENCANA 3.2)

### 4.1 Gap yang ditelusuri

Gap diambil dari `TAHAP2-gap-positioning.md` §5. Label **RG** dipakai agar tidak tertukar dengan celah instrumen G1–G10 di Tahap 1.

- **RG1.** Sinyal lokalisasi belum dikarakterisasi per sinyal dengan posisi service (porsi_cp) dan jenis gangguan sebagai faktor terkontrol pada kondisi sistem yang sama (gap butir i–ii).
- **RG2.** Penyebab kegagalan kriteria CI belum diketahui: sifat sistem (p50 ikut naik) atau artefak estimasi (sampel CI kecil dan terseleksi) (paragraf "Konsekuensi").
- **RG3.** Kondisi batas ketika kriteria ambang berhenti atau mulai menunjuk penyebab belum diketahui (paragraf "Konsekuensi").
- **RG4.** Ketidakpastian belum dilaporkan berdasarkan repetisi independen (gap butir iii). RG4 berlaku untuk semua baris di bawah melalui IK tingkat run.

### 4.2 Matriks (kolom sesuai SOAL §5)

Kolom "Finding ID" berisi rencana. ID akhir dapat berubah setelah analisis. Temuan yang tidak didukung data dilaporkan sebagai hasil negatif dengan ID yang sama.

| *Research gap* | RQ | Metode | *Observation ID* | Skenario | Metrik | *Finding ID* | Bukti | Kesimpulan |
|---|---|---|---|---|---|---|---|---|
| RG1, RG4 | RQ1 | Observasi pasif; evaluasi kontrafaktual lima aturan per jendela; uji H1a, H1b | OM1, OM2, OM3, OM9 | SK1 | Akurasi tiap aturan, laju diam, porsi lolos CI; RI, CI, θ, p99 *self-time* sasaran | F1 (akurasi lokalisasi menurut porsi_cp), F2 (komponen yang gagal: filter CI vs peringkat RI) | diisi setelah Tahap 5 | diisi setelah Tahap 5 |
| RG2, RG4 | RQ2 | Bukti mekanistik dari komponen CI (H2a); eksperimen satu faktor *sampling* (H2b) | OM4, OM5, OM3 | SK1, SK4 | CI semua *span*, CI di-CP, rasio p50 (semua *span*, di-CP), n_dicp, selisih ln CI | F3 (efek seleksi CP), F4 (peran ukuran sampel) | diisi setelah Tahap 5 | diisi setelah Tahap 5 |
| RG2, RG4 | RQ2 | Bukti mekanistik pada gangguan non-CPU (H4) | OM10 | SK1 (text:net:5) | θ, CI di-CP, rasio p50 semua *span* | F5 (pergeseran distribusi pada *delay* jaringan) | diisi setelah Tahap 5 | diisi setelah Tahap 5 |
| RG3, RG4 | RQ3 | Satu faktor intensitas; regresi logistik lintas level; selisih titik 50% (H3a, H3b) | OM6, OM7, OM9 | SK2, SK3 (+ nol, sel 2,0 core dari SK1) | Titik 50% *throttle*, RI, CI, SLO (core); median CI per level | F6 (urutan *boundary* media vs text) | diisi setelah Tahap 5 | diisi setelah Tahap 5 |
| RG1, RG3 | RQ3 | Penyelarasan ke t0 dengan jam monoton; estimand deskriptif pra-registrasi | OM8 | SK1 | Jeda t0 → pelintasan tiap sinyal (s); urutan per run | F7 (urutan temporal sinyal vs pelanggaran) | diisi setelah Tahap 5 | diisi setelah Tahap 5 |
| RG4 | semua | Aturan pengecualian dan analisis sensitivitas | OM11 | SK1–SK4 | Porsi run dikecualikan, % *span* terbuang, *overhead sampling* | (pendukung validitas, bukan temuan) | diisi setelah Tahap 5 | diisi setelah Tahap 5 |

### 4.3 Rincian penelusuran per hipotesis (pendamping matriks)

Tabel ini merinci rantai RQ → hipotesis → atribut → eksperimen → analisis → gambar/tabel rencana → temuan. Kriteria keputusan lengkap ada di pra-registrasi §4.

| RQ | Hipotesis | Atribut | Skenario/eksperimen | Analisis | Gambar/tabel rencana | Temuan |
|---|---|---|---|---|---|---|
| RQ1 | H1a: akurasi lokalisasi < 0,5 (media, user) dan > 0,9 (text, user-mention) | AT4, AT5, AT7 | SK1 | Rerata akurasi tingkat run + IK *bootstrap* | Tab. R1 (akurasi 5 aturan × 6 sel), Gbr. R2 (*forest plot* akurasi) | F1 |
| RQ1 | H1b: porsi lolos CI ≥ 4 < 0,5 (media, user) dan > 0,9 (text, user-mention); akurasi RI saja > 0,8 (media, user) | AT4, AT5 | SK1 | idem | Tab. R1, Gbr. R2 | F2 |
| RQ1 | (deskriptif) akurasi naif, *throttle*, TRIM; laju positif palsu pada `nol` | AT6, AT8 | SK1 | idem | Tab. R1 | F1, F2 |
| RQ2 | H2a: efek seleksi CP pada media (user sebagai replikasi) | AT5, AT7 | SK1 | Median + IK terhadap ambang | Gbr. R3 (p50 semua *span* vs p50 di-CP, pra vs inj), Tab. R2 | F3 |
| RQ2 | H2b: *sampling* bukan penyebab CI < 4 | AT1, AT5, AT7 | SK4 (+ lengan 0,1 dari SK1) | Median + IK; selisih ln CI | Gbr. R4 (CI di-CP vs n_dicp per lengan) | F4 |
| RQ2 | H4: pergeseran p50 pada text:net:5 | AT5, AT6, AT8 | SK1 | Median + IK terhadap ambang | Tab. R2 | F5 |
| RQ3 | H3a: *throttle* melintas sebelum SLO pada media; CI media tidak pernah melintas | AT3, AT4, AT5, AT8 | SK2 | Regresi logistik; IK *bootstrap* selisih titik 50% | Gbr. R5 (kurva peluang pelintasan 4 sinyal vs intensitas, media), Tab. R3 | F6 |
| RQ3 | H3b: batas CI text di dalam 0,25–1,2 core | AT5 | SK3 | idem | Gbr. R5 (panel text), Tab. R3 | F6 |
| RQ3 | (estimand deskriptif) jeda pelintasan relatif t0 | AT10 | SK1 | Median jeda + IK; porsi urutan | Gbr. R6 (garis waktu pelintasan per sinyal), Tab. R4 | F7 |
| — | — | — | — | — | Gbr. R1 = diagram arsitektur §1.1 | — |

---

## 5. Definisi metrik utama

Definisi operasional yang mengikat ada di pra-registrasi §6. Ringkasannya sebagai berikut.

| Kode | Metrik | Definisi | Satuan | Sumber |
|---|---|---|---|---|
| M-AK | Akurasi aturan r | Porsi dari 7 jendela injeksi dengan `kf_r` = service sasaran, dihitung per run | proporsi | OP4 |
| M-DM | Laju diam aturan r | Porsi jendela injeksi dengan `kf_r` kosong | proporsi | OP4 |
| M-LO | Porsi lolos CI | Porsi jendela injeksi dengan sasaran termuat di `kf_ci_lolos` | proporsi | OP4 |
| M-CI | CI di-CP | p99/p50 waktu-sendiri sasaran pada *trace* saat sasaran di CP (definisi FIRM sebagaimana diimplementasikan di Tugas 1; Qiu dkk., 2020); CI = 0 → NA | rasio | OP4 |
| M-CA | CI semua *span* | p99/p50 waktu-sendiri sasaran pada semua panggilan | rasio | OP4 |
| M-P50 | Rasio p50 | p50 semua *span* inj/pra; p50 di-CP inj / p50 semua *span* pra | rasio | OP4 |
| M-TH | *Throttle ratio* | Δ`nr_throttled`/Δ`nr_periods` per jendela (Linux Kernel Documentation, t.t.; Wang dkk., 2024) | proporsi | OP5 |
| M-SLO | Status SLO | p99 CP per jendela > 12,35 ms | biner; ms | OP4 |
| M-X50 | Titik pelintasan | Intensitas dengan peluang pelintasan tingkat run = 0,5 menurut model lintas level | core | turunan |
| M-LAG | Jeda pelintasan | Akhir jendela pelintasan pertama − t0 | s (resolusi 15 s) | turunan OP2, OP4, OP5 |

Ambang CI_MIN 4,0 dan THR_MIN 0,5 adalah ambang Tugas 1 dan **tidak disetel ulang** (`PRAREGISTRASI-EKSP3.md` Tugas 1 §2). Aturan "lokalisasi" adalah aturan sederhana "RI terbesar di antara kandidat dengan CI ≥ 4,0", bukan SVM dan RL milik FIRM (Qiu dkk., 2020).

---

## 6. Justifikasi jumlah repetisi

**Satuan repetisi.** Satu repetisi independen adalah **satu run** yang diawali reset penuh. Jendela 15 s di dalam run **tidak** dihitung sebagai repetisi karena saling bergantung secara temporal. Semua statistik diagregasi ke tingkat run lebih dahulu.

**Rumus.** Ukuran sampel per sel dihitung dari lebar IK 95% yang ditargetkan:

n = ⌈(2 · z · SD / W)²⌉, dengan z = 1,96 dan W = lebar penuh IK.

Rumus ini sama dengan yang dipakai di TEMUAN-AWAL §4. Rujukan statistiknya belum tercatat **[PERLU SUMBER: buku teks statistik untuk ukuran sampel berbasis lebar IK dan *bootstrap* persentil]**.

**Variasi dari pilot** (`PILOT.md` §8). SD antar-run ln CI media:cpu:2 bernilai 0,155 (n = 3, *sampling* 0,1), 0,48 pada pasangan 2@60, dan 0,25–0,29 pada 5 run statis Tugas 1. Rentang yang dipakai adalah **SD ≈ 0,25–0,37**. Untuk akurasi tingkat run, SD antar-run median 0,065 dan P75 0,11 (TEMUAN-AWAL §4).

**Perhitungan.**

| Blok | Pertanyaan yang harus diputuskan | Target | Perhitungan (SD = 0,37, kasus terburuk) | n |
|---|---|---|---|---|
| E-B1, E-B2, E-S | Median CI di atas atau di bawah 4 | Setengah-lebar ≤ 0,23 pada skala ln. Nilai ini separuh jarak median media ke ambang: ln 4 − ln 2,5 ≈ 0,47 | ⌈(2·1,96·0,37/0,46)²⌉ = ⌈9,9⌉ | **10 per level** |
| E-U | Banyak keluaran sekaligus (akurasi, CI, komponen CI, jeda) dengan presisi lebih ketat | Setengah-lebar ≤ 0,165 pada skala ln (±18%) | ⌈(2·1,96·0,37/0,33)²⌉ = ⌈19,3⌉ | **20 per sel** |
| E-U (akurasi) | Akurasi terhadap ambang 0,5 dan 0,9 | W = 0,20 | SD P75 0,11 → ⌈(2·1,96·0,11/0,20)²⌉ = ⌈4,6⌉; konservatif 21 (TEMUAN-AWAL §4) | 20 memadai |

Dengan n = 10, setengah-lebar IK ln CI menjadi 0,15–0,23 (±16–26%). Dengan n = 20, nilainya 0,11–0,16.

**Mengapa *boundary* tidak dianalisis per sel.** Di dekat titik pelintasan, *outcome* biner per run mendekati p = 0,5. Setengah-lebar 0,15 untuk satu proporsi membutuhkan n ≈ 43 per level. Karena itu *boundary* diestimasi dengan **regresi logistik lintas level** (10 run per level dipadukan menjadi 70–80 run per kurva), bukan dengan menguji tiap level secara terpisah.

**Total dan waktu mesin.**

| Blok | Sel | n/sel | Run |
|---|---|---|---|
| E-U | 6 | 20 | 120 |
| E-B1 (tanpa level 2,0 core yang dipakai bersama E-U) | 6 | 10 | 60 |
| E-B2 | 4 | 10 | 40 |
| E-S | 3 | 10 | 30 |
| **Total** | 19 | — | **250** |

Dengan 421 s per run, total waktunya 250 × 421 s ≈ 105 000 s ≈ **29 jam** (tiga malam ±10 jam). Replikasi 1–10 memuat 19 run per blok (190 run ≈ 22 jam). Replikasi 11–20 hanya memuat 6 sel E-U (60 run ≈ 7 jam).

**Hubungan dengan target 100 repetisi di soal.** Soal menargetkan 100 repetisi "jika layak" dan menegaskan bahwa sampel *time series* tidak sama dengan eksperimen independen.
- **Jumlah total run independen ≥ 100.** Rancangan lengkap memuat 250 run. Bila eksperimen berhenti pada batas minimum 8 replikasi, masih ada 152 run.
- **n per sel dipilih dari lebar IK, bukan dari angka 100.** 100 run untuk setiap 19 sel berarti 1900 run × 421 s ≈ 222 jam (±9 hari mesin tanpa henti). Itu tidak layak sebelum minggu ke-17.
- **Tambahan presisinya kecil.** Setengah-lebar IK berskala 1/√n. Menaikkan n dari 20 ke 100 hanya mempersempit setengah-lebar ln CI dari ±0,16 menjadi ±0,07, padahal keputusan "di atas/di bawah 4" sudah aman pada ±0,23.
- **Untuk kurva *boundary*, satuan informasinya adalah kurva.** E-B1 memadukan 80 run (8 level termasuk nol), dan E-B2 memadukan 60 run (6 level termasuk nol dan 2,0 core).

**Aturan berhenti.** Eksperimen hanya boleh dihentikan pada batas blok replikasi yang lengkap, minimal setelah 8 replikasi. Urutan blok membuat penghentian dini tetap menghasilkan data seimbang di semua sel (pra-registrasi §5.4).

---

## 7. Pemenuhan ketentuan minimum soal §3.4

| Ketentuan | Status rancangan |
|---|---|
| ≥ 5 atribut terdefinisi | AT1–AT10 (TAHAP1 §2), dipakai di OM1–OM11 |
| 3–5 skenario substantif | SK1–SK4 (§2.1) + kondisi referensi `nol` |
| ≥ 3 dimensi observasi | Temporal, statistik, relasional, *boundary*, anomali, komparatif (§3) |
| ≥ 2 analisis hubungan antarvariabel | OM4/OM5, OM6/OM7, OM8 |
| ≥ 1 investigasi *boundary*/anomali | OM6–OM7 (*boundary*), OM11 (anomali) |
| 1 tahap *preliminary observation* | TAHAP1 + pilot (eksploratif, tidak masuk analisis konfirmatori) |
| ≥ 3 temuan empiris | Rencana F1–F7 (bergantung hasil Tahap 5) |
| Justifikasi repetisi | §6 |
| *Raw dataset*, skrip, *notebook* | Berkas per run (§1.3); `rancangan_utama.py`, `run-utama.sh`, `analisis_utama.py`; *notebook* Tahap 5 |

---

## 8. Hal yang perlu dicek sebelum data utama

1. Nama kolom jam monoton dan cara `analisis_utama.py` memakainya (§1.4).
2. Laju *span* terbuang Jaeger hanya tersedia per run (snapshot penghitung *collector* di akhir run, sejak Jaeger direstart oleh reset), bukan per jendela injeksi. Aturan O7 di pra-registrasi disesuaikan dengan keterbatasan ini.
3. `TAHAP2-gap-positioning.md` §7 kontribusi butir 3 masih menyebut perbandingan *delay* konstan vs *jitter*. Butir itu perlu disesuaikan dengan penghapusan lengan *jitter*.
4. Rujukan dokumentasi alat (wrk2, Jaeger, Prometheus, kube-state-metrics, kind, stress-ng, tc netem) belum ada di `catatan-riset.md` **[PERLU SUMBER]**. Sementara ini, penggunaan wrk2, Jaeger, stress-ng, dan tc pada lingkungan serupa dirujuk ke FIRM (Qiu dkk., 2020) dan Sage (Gan dkk., 2021).

---

## Daftar Pustaka

Gan, Y., Liang, M., Dev, S., Lo, D., & Delimitrou, C. (2021). Sage: Practical and scalable ML-driven performance debugging in microservices. Dalam *Proceedings of the 26th ACM International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS '21)* (hlm. 135–151). Association for Computing Machinery. https://doi.org/10.1145/3445814.3446700

Gan, Y., Zhang, Y., Cheng, D., Shetty, A., Rathi, P., Katarki, N., Bruno, A., Hu, J., Ritchken, B., Jackson, B., Hu, K., Pancholi, M., He, Y., Clancy, B., Colen, C., Wen, F., Leung, C., Wang, S., Zaruvinsky, L., … Delimitrou, C. (2019). An open-source benchmark suite for microservices and their hardware-software implications for cloud & edge systems. Dalam *Proceedings of the 24th International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS '19)* (hlm. 3–18). Association for Computing Machinery. https://doi.org/10.1145/3297858.3304013

Linux Kernel Documentation. (t.t.). *CFS bandwidth control*. Diakses 15 Desember 2026, dari https://docs.kernel.org/scheduler/sched-bwc.html

Qiu, H., Banerjee, S. S., Jha, S., Kalbarczyk, Z. T., & Iyer, R. K. (2020). FIRM: An intelligent fine-grained resource management framework for SLO-oriented microservices. Dalam *14th USENIX Symposium on Operating Systems Design and Implementation (OSDI 20)* (hlm. 805–825). USENIX Association. https://www.usenix.org/conference/osdi20/presentation/qiu

Wang, Z., Li, P., Liang, C.-J. M., Wu, F., & Yan, F. Y. (2024). Autothrottle: A practical bi-level approach to resource management for SLO-targeted microservices. Dalam *21st USENIX Symposium on Networked Systems Design and Implementation (NSDI 24)* (hlm. 149–165). USENIX Association. https://www.usenix.org/conference/nsdi24/presentation/wang-zibo

> Catatan: dokumen Tahap 1 memakai "Gan dkk., 2019a" karena Seer juga dirujuk di Tahap 2. Dokumen ini tidak mengutip Seer, jadi sufiks tidak dipakai. Seragamkan saat penulisan naskah.
