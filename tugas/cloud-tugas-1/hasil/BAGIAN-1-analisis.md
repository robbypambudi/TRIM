# Bagian 1 — Cloud Experimental Environment: Pelaksanaan dan Dataset

> **Status dokumen (16 Okt 2026): DRAF, eksperimen selesai (2 kampanye); disinkronkan dengan Bagian 2.**
> Seluruh komponen environment berjalan di mesin lokal (WSL2 + Docker + kind). Matriks 3 skenario × 3 replikasi dijalankan **dua kali**:
> - **v2 (dataset utama)**: repo rm77 terbaru (`a6aa698`, struktur `kind/` + `supporting/`), cluster dibuat ulang dari nol, 15 Okt 2026 13.30–15.13 WIB → `hasil/dataset/`, `hasil/analisis/output/`, `hasil/bukti/`
> - **v1 (pembanding)**: repo `9c8c686`, 12 Okt 2026 05.45–07.26 WIB → `hasil/v1-repo-9c8c686/`
>
> Folder `research/` (aplikasi, loadgen, collector) identik di kedua versi, sehingga v1 dan v2 bisa digabung menjadi **6 replikasi per skenario**.
> Semua angka dihitung dari berkas dataset dengan skrip di `hasil/analisis/`, sehingga bisa diulang.

## 1. Ringkasan

*Istilah asing (workload, latency, throughput, burst, backlog, throttling, run, dll.) mengikuti glosarium di `BAGIAN-2-fenomena.md`: ditulis miring pada penyebutan pertama, lalu tanpa cetak miring agar mudah dibaca.*

| Komponen yang diminta soal | Instrumen di repo | Status | Bukti (v2) |
|---|---|---|---|
| Kubernetes/kind environment | `setup-cluster/kind/1–2` + `setup-cluster/supporting/3–5` | Berhasil: cluster `mylab99`: 1 control-plane + 3 worker, k8s v1.37.0, dibuat ulang dengan struktur repo terbaru | `bukti/00-versi-repo.txt`, `bukti/01-cluster.txt` |
| Application under test | `cloud-dynamics-applications` | Berhasil: **cpu-bound** (utama) dan **stateless-api** (baseline) ter-*deploy* dan lolos smoke test | `bukti/04-build-deploy-apps.log`, `bukti/05-apps.txt` |
| Workload generator | `cloud-dynamics-experiments` (`loadgen.py`) | Berhasil: 9 run (constant, ramp, burst × 3), total **501.082** request dikirim, ditambah 1 pilot | `bukti/05b-pilot.log`, `bukti/06-experiments.log` |
| Monitoring & metrics collection | kube-prometheus-stack + `cloud-dynamics-metrics/collect.py` | Berhasil: Prometheus scrape 5 s; 16 query per run, 11 berisi data (5 kosong: Linkerd tidak dipasang, metrik tidak ada, atau tidak ada 5xx) | `bukti/02`, `bukti/03`, `bukti/07-collect.log` |
| Penyimpanan experimental results | `results/<experiment-id>/` | Berhasil: 10 folder eksperimen, 7,7 MB, disalin ke `hasil/dataset/` | `hasil/dataset/` |
| Analisis (dataset bisa dianalisis) | `cloud-dynamics-analysis-venv` | Berhasil: `analyze-all.sh` bawaan repo, ditambah grafik dan indikator buatan sendiri | `analisis/output/`, `bukti/08-analyze.log` |

**Temuan utama (v1 + v2, 6 replikasi per skenario):**
1. **Pipeline asli tidak menghasilkan metrik sistem.** Tanpa 2 perbaikan bug (§5.1–5.2), `combined.csv` hanya berisi data client.
2. **Kapasitas cpu-bound ±120 RPS** (2 pod × limit 500m). Pada 5 dari 6 ramp, p95 menembus 100 ms secara permanen di t = 229–235 s, pada beban **120,7–123,6 RPS**. Setelah itu p95 melonjak dari ±14 ms menjadi detik (§6.2).
3. **Burst 120 detik menghasilkan degradasi jauh lebih lama.** Pada 5 dari 6 burst, sistem baru pulih **183–263 s setelah burst berakhir**, karena ±16.000 request yang menumpuk harus dikuras dulu. Pada 1 burst (v2 r3), sistem bahkan **belum pulih** saat jendela 600 s berakhir (§6.2).
4. **Kapasitas saat overload tidak stabil.** Dari 13 run yang mencapai jenuh, 8 run menghasilkan 113–120 RPS, sedangkan 5 run hanya 91–108 RPS (rata-rata fase jenuh; definisi di Bagian 2 §3). Tiga yang paling menyimpang (v1 constant r3, v2 ramp r3, v2 burst r3) hanya ±91–98 RPS. Kondisi host tidak berbeda. Contoh paling jelas: v1 constant r3 jenuh total pada 100 RPS, padahal 5 replikasi constant lainnya sehat (§6.4). Ini kandidat fenomena untuk Bagian 2.

---

## 2. Arsitektur environment

```mermaid
flowchart LR
  subgraph HOST["Host: WSL2 · i9-12900K 24 thread · 31 GB RAM · Docker"]
    LG["loadgen.py<br/>(open-loop, ThreadPool 256, timeout 5 s)"]
    COL["collect.py"]
    AN["analyze.py + skrip analisis/ (uv venv)"]
    subgraph KIND["kind cluster 'mylab99' (k8s v1.37.0)"]
      CP["control-plane<br/>ingress-nginx v1.9.4<br/>host :8080 → :80"]
      W1["worker"]; W2["worker2"]; W3["worker3"]
      subgraph NS["ns cloud-dynamics"]
        APP["cpu-bound ×2 pod<br/>req 100m / limit 500m CPU"]
        BASE["stateless-api ×2 pod"]
      end
      subgraph MON["ns monitoring"]
        PROM["Prometheus (scrape 5 s)"]; GRAF["Grafana"]
        KSM["kube-state-metrics"]; CAD["kubelet/cAdvisor"]
      end
    end
  end
  LG -- "HTTP cpu-bound.127.0.0.1.sslip.io:8080" --> CP --> APP
  CAD --> PROM; KSM --> PROM; CP -- "nginx metrics" --> PROM
  LG -- "workload.csv + measurement-window.env" --> COL
  PROM -- "query_range (jendela yang sama, step 1 s)" --> COL
  COL -- "combined.csv" --> AN
```

**Alur data penelitian:**

```
run-experiment.sh
  ├─ warm-up 30 detik @5 RPS (dibuang)
  ├─ pengukuran → workload.csv (sisi client, per 1 detik)
  ├─ measurement-window.env (epoch mulai/akhir) + metadata.json
  └─ cool-down 15 detik
collect-experiment.sh → Prometheus query_range [start, end], step 1 detik
  └─ metrics/*.csv (per pod) + combined.csv (join berdasarkan timestamp, toleransi 1,5 detik)
analyze-all.sh → descriptive-statistics.csv per eksperimen + campaign-summary.csv
analisis/bagian1_dataset.py   → grafik 4 panel per eksperimen + ringkasan-dataset.csv
analisis/bagian1_indikator.py → indikator per replikasi + perbandingan-replikasi.png
```

### 2.1 Versi komponen (dari `bukti/`)
- **kind v0.33.0**, Kubernetes v1.37.0, containerd 2.3.4, node image Debian 13
- **ingress-nginx v1.9.4**
- **kube-prometheus-stack 92.3.0**: Prometheus scrape interval 5 s, `cAdvisorInterval` 5 s
- Python 3.14.4 (uv), pandas 2.3.3, matplotlib 3.11.2. Daftar lengkap ada di `analisis/requirements.lock.txt`.
- **Linkerd tidak dipasang.** Metrik sisi server diganti dengan metrik ingress-nginx (§4.2).

### 2.2 Penyesuaian untuk menjalankan secara lokal

> **Pembaruan repo (15 Okt 2026).** rm77 merombak struktur `setup-cluster/` (commit `5814a60 reorganized`, `a6aa698 add k0s`). Skrip yang generik (ingress, cek ingress, Prometheus, Linkerd, `variables.sh`) dipindah ke `setup-cluster/supporting/`. `setup-cluster/kind/` sekarang hanya berisi `1-create-cluster.sh`, `2-set-config.sh`, dan `cluster-config.yaml`. Repositori rm77 juga mendapat skrip opsional `7-install-netobserv`, `8-install-inspektor-gadget`, `9-install-otel-collector`, serta setup cluster k0s. `3-install-ingress.sh` yang baru juga memasang CRD Gateway API, dan ServiceMonitor ingress sekarang dibuat langsung di `5-install-prometheus.sh` (interval 5 s). Cluster **dibuat ulang dari nol** dengan struktur ini untuk kampanye v2. Folder `research/` tidak berubah, sehingga patch 0001/0002 tetap berlaku.

Repo dikonfigurasi untuk cluster lab di `10.28.84.254`. Semua penyesuaian diotomasi di `jalankan-bagian1.sh`:

| Hal | Asli | Lokal | Alasan |
|---|---|---|---|
| `HOST_IP` (`supporting/variables.sh` + export) | `10.28.84.254` | `127.0.0.1` | `variables.sh` tidak mengikuti `export HOST_IP` |
| Port ingress di host | 80/443 | **8080/8443** (`cluster-config.local.yaml`) | port 80 Windows dipakai HTTP.sys (PID 4), kind gagal: `ports are not available` |
| `sudo sysctl` di `1-create-cluster.sh` | dijalankan | dilewati | inotify host sudah cukup (8192 / 1.048.576) |
| Prometheus | scrape bawaan chart | 5 s, cAdvisor 5 s | resolusi waktu (§5.4, T5) |
| Venv analisis | `create-venv.sh` (python3-venv) | **uv** | `ensurepip` tidak tersedia di WSL ini |
| Query metrik | 10 query | **+6 query** (`patches/0002`) | metrik throttling repo kosong (§5.3) |

> Catatan: cluster lab dosen `10.28.84.254` bisa dijangkau dari jaringan ini, tetapi **tidak dipakai** untuk uji beban karena merupakan infrastruktur bersama.

---

## 3. Application architecture — pemilihan system under test

Keenam aplikasi memakai Flask (server dev Werkzeug, `threaded=True`) di port 8080. Semuanya berjalan dengan **2 replika tetap** (tidak ada HPA), `requests 100m CPU / 64Mi`, dan `limits 500m CPU / 256Mi`.

| Aplikasi | Pekerjaan per request (dari kode) | Resource dominan |
|---|---|---|
| stateless-api | mengembalikan JSON | jaringan / overhead framework |
| **cpu-bound** | `work` × SHA-256 berantai (default 15.000) | **CPU** |
| memory-stateful | menyimpan `kb` KB per request, tidak pernah dilepas | memori (bocor sengaja) |
| database-api | membuka koneksi baru, CREATE IF NOT EXISTS, INSERT, `count(*)` | PostgreSQL |
| cache-api | `INCR` di Redis | jaringan ke Redis |
| microservices | frontend → backend via HTTP | rantai layanan |

**Pilihan: `cpu-bound` sebagai system under test**, dengan `stateless-api` di-*deploy* sebagai baseline (lolos smoke test, belum diberi beban). Alasannya:
1. Setiap request memakan CPU dalam jumlah yang kurang lebih tetap, jadi rantai Workload → Resource → Performance paling mudah dibuktikan.
2. Limit CPU 500m per pod ditegakkan oleh **CFS quota**, sehingga saturasi terlihat langsung sebagai *CPU throttling*.
3. Tidak ada HPA, sehingga kapasitasnya tetap. Ini membuka research problem tentang autoscaling atau burst handling di Bagian 3.

### 3.1 Kapasitas: estimasi vs hasil ukur
| | Nilai | Sumber |
|---|---|---|
| CPU per request, hash saja, di host | 3,83 ms | mikro-benchmark (min. 20 percobaan) |
| CPU per request di pod, beban 100 RPS (sehat) | **7,70–7,89 ms** | 5 run constant yang sehat, v1 + v2 (`indikator-replikasi.csv`) |
| Kapasitas teoretis 2 pod | 1,0 core ÷ 7,7–7,9 ms ≈ **127–130 RPS** (dibulatkan 128 RPS) | turunan |
| Beban saat knee (p95 > 100 ms, bertahan ≥ 30 s) | **120,7–123,6 RPS** | 5 dari 6 ramp |
| Throughput saat jenuh | **113–120 RPS** pada run normal (8,1–8,6 ms CPU/request); **91–108 RPS** pada 5 run lemah (9,0–10,3 ms) | rata-rata fase jenuh, Bagian 2 §3 |

Overhead Flask, Werkzeug, dan nginx kira-kira **dua kali lipat** biaya hash murni. Estimasi awal kami (200–260 RPS) terlalu tinggi karena hanya menghitung hash. Skenario sudah dikalibrasi ulang sebelum eksperimen utama: ramp sampai 300 RPS dan burst 250 RPS, keduanya ≈ 2× kapasitas.

---

## 4. Desain eksperimen

### 4.1 Skenario (`hasil/scenarios/`)

| ID | Profil | Parameter | Durasi | Tujuan |
|---|---|---|---|---|
| E1 | constant | 100 RPS (±80% kapasitas) | 300 s | baseline kondisi stabil, variabilitas |
| E2 | ramp | 10 → 300 RPS linear | 600 s | menemukan titik jenuh (*knee*) |
| E3 | burst | 30 RPS, lalu 250 RPS pada t = 180–300 s | 600 s | respons terhadap lonjakan tanpa autoscaling |

- Setiap skenario diulang **3 replikasi** dengan urutan berselang-seling (E1, E2, E3, E1, …). Sebelum setiap run, deployment di-*restart* lalu ditunggu 30 detik agar kondisi awal sama.
- **Variabel terkontrol:** image aplikasi, `work=15000`, 2 replika, limit 500m/256Mi, topologi 1+3 node, warm-up 30 s @5 RPS, timeout 5 s, 256 worker loadgen, sampling 1 s.
- **Variabel bebas:** profil dan laju workload.
- **Variabel terikat:** throughput, latency (mean/p95), error rate, CPU usage, CPU throttling, CPU pressure, memori.

### 4.2 Metrics yang dikumpulkan

| Metrik | Sumber | Kolom `combined.csv` | Keterangan |
|---|---|---|---|
| Offered load | loadgen | `target_rps`, `sent`, `achieved_rps` | `achieved_rps` = laju request **dikirim**, bukan throughput (T1) |
| Throughput | loadgen | `success` (per detik) | throughput = `success / 1 s` |
| Error rate | loadgen | `failed / (success+failed)` | timeout dan HTTP ≥ 400 dihitung gagal |
| Latency client | loadgen | `mean_latency_ms`, `p95_latency_ms` | per request yang **selesai** di interval tersebut |
| CPU usage | cAdvisor | `CPU_USAGE` (rate 1m, repo) dan **`CPU_USAGE_45S`** (tambahan) | core per pod |
| CPU throttling | cAdvisor | **`CPU_THROTTLED_RATIO`** (tambahan) | fraksi periode CFS 100 ms yang kehabisan kuota |
| CPU pressure | cAdvisor (PSI) | **`CPU_PRESSURE_WAITING`** (tambahan) | detik menunggu CPU per detik |
| Memori | cAdvisor | `MEMORY_WORKING_SET` | byte |
| Jaringan | cAdvisor | `NETWORK_RX/TX` | byte/detik |
| Stabilitas | kube-state-metrics | `RESTARTS`, `READY_PODS` | |
| Sisi server | ingress-nginx | **`INGRESS_RPS`, `INGRESS_5XX_RPS`, `INGRESS_LATENCY_P95`** (tambahan) | pengganti Linkerd |
| Sisi server | Linkerd | `LINKERD_*` | kosong (tidak dipasang) |

Hasilnya, `combined.csv` berisi **25 kolom** (28 setelah kolom turunan dihitung).

### 4.3 Struktur dataset per eksperimen
```
dataset/<profil>-<YYYYMMDDTHHMMSSZ>-r<replikasi>/
├── experiment.env, scenario.env   # salinan konfigurasi (provenance)
├── run.log, metadata.json         # aplikasi, waktu, runtime
├── measurement-window.env         # epoch mulai/akhir pengukuran
├── workload.csv                   # 1 baris/detik, sisi client
├── metrics/*.csv                  # 16 deret waktu Prometheus (per pod)
├── metrics/collection-status.csv  # status + jumlah baris tiap query + PromQL-nya
└── combined.csv                   # dataset analisis (workload + metrik sistem)
```

Contoh dua baris pertama `ramp-…-r1/combined.csv` dari v1 (sebagian kolom; skema v2 identik):

| timestamp_epoch | target_rps | sent | success | p95_latency_ms | CPU_USAGE_45S | CPU_THROTTLED_RATIO | INGRESS_RPS | INGRESS_LATENCY_P95 |
|---|---|---|---|---|---|---|---|---|
| 1791759119,2 | 10,49 | 11 | 11 | 40,8 | 0,0180 | 0,0 | 5,00 | 0,00975 |
| 1791759120,2 | 10,97 | 10 | 10 | 16,6 | 0,0187 | 0,0 | 5,00 | 0,00975 |

---

## 5. Validasi instrumen: temuan dan perbaikan

Semua temuan di bawah **diuji**, bukan sekadar dibaca dari kode. Perbaikan tersimpan di `patches/` dan sudah diterapkan di salinan lokal repo.

### 5.1 BUG: collector menghasilkan PromQL yang tidak valid (kritis)
- **Penyebab:** `collect.py` mengisi `__APP__` dengan `re.escape(app)`. Untuk `cpu-bound`, hasilnya `cpu\-bound`, padahal string PromQL tidak mengenal escape `\-`.
- **Bukti:** `up{job=~"cpu\-bound.*"}` → **HTTP 400** `parse error: unknown escape sequence U+002D '-'`. Query yang sama tanpa backslash berhasil.
- **Dampak:** untuk 5 dari 6 aplikasi (semua yang namanya mengandung `-`), **seluruh metrik gagal secara diam-diam**, dan `combined.csv` hanya berisi data client.
- **Perbaikan** (`patches/0001`): backslash digandakan (`cpu\\-bound`). Setelah diperbaiki, semua query di 10 eksperimen berstatus `ok`.

### 5.2 BUG: `check-environment.sh` dan `run-experiment.sh` menimpa nilai dari pemanggil
- `check-environment.sh` men-*source* `experiment.env` dan selalu mengecek `http://stateless-api.10.28.84.254.sslip.io/`, bukan target yang diuji.
- `run-experiment.sh` menimpa `APPLICATION_NAME` dengan default `cloud-dynamics-app`, padahal collector **menolak** nama default itu.
- `collect-all.sh` tidak bisa menerima nama aplikasi.
- **Perbaikan** (`patches/0001`): nilai dari pemanggil dipertahankan dan diteruskan.

### 5.3 Metrik throttling repo selalu kosong → query tambahan
- Query repo `CPU_THROTTLED` memakai `container_cpu_cfs_throttled_seconds_total`. Metrik ini **tidak ada** di cAdvisor cluster ini, sehingga hasilnya `ok` tetapi 0 baris di semua run.
- **Tambahan** (`patches/0002`, `queries/metrics.env`): `CPU_THROTTLED_RATIO` (throttled_periods / periods), `CPU_PRESSURE_WAITING` (PSI), `CPU_USAGE_45S`, dan 3 metrik ingress-nginx. Semuanya terisi di 10/10 eksperimen.
- **Jendela rate 45 s, bukan 20 s.** Walaupun scrape diset 5 s, cAdvisor (kubelet *housekeeping*) baru memperbarui statistik container setiap ±10–17 s. Dengan `rate[20s]`, deretnya bolong. Pada data ramp, nilai `CPU_USAGE_45S` hanya berubah di 205–239 dari ±900 sampel 1 detik (±25%).

### 5.4 Ancaman validitas pengukuran

| # | Isu | Bukti di data | Mitigasi dalam analisis |
|---|---|---|---|
| T1 | `achieved_rps` = request **dikirim**, bukan sukses | v1 ramp r1 t=300–590: dikirim 224/s, sukses 112/s | throughput dihitung dari `success` |
| T2 | Latency dicatat saat request **selesai** | lonjakan p95 tampak bergeser ≤ 5 s | tafsirkan dengan jeda; dibandingkan dengan p95 ingress |
| T3 | **Batas in-flight 256 worker dan waktu antre di client tidak diukur** (*coordinated omission*; Tene, 2013) | Hukum Little (Little, 1961) saat jenuh (ramp, t=320–590): X × R = 120 RPS × 2,12 s ≈ **255** (v2 r1), 252 (v2 r2), 241 (v2 r3), 248 (v1 r1). Semuanya ≈ 256 | **Besar p95 saat jenuh (±2–5 s) ditentukan oleh ukuran pool dan timeout loadgen**, bukan murni oleh server. Yang valid dibandingkan adalah *kapan* latency melonjak, *throughput*, dan waktu pulih |
| T4 | Request yang tertahan di antrean pool dikuras **setelah** jendela pengukuran | v2 ramp r1: 92.781 dikirim, hanya 59.711 selesai dalam 600 s; run memanjang menjadi 873–1.016 s | baris drain terakhir dibuang; error rate ramp (0,26–3,3%) **under-estimate** |
| T5 | Metrik cAdvisor kasar dan tertinggal (rate 45 s, sampel ±10–17 s) | CPU mencapai ≥ 98% limit **20–32 s setelah** knee latency (6 ramp) | analisis lintas sumber memakai jendela ≥ 45 s |
| T6 | Loadgen, kind, dan Prometheus di host yang sama | CPU host rata-rata 6–9% dari 24 thread di semua run v2, *steal* 0 | risiko kecil; tidak menjelaskan run yang lemah (§6.4) |
| T7 | Server Flask dev (Werkzeug), 1 proses per pod | biaya per request ±2× hash murni | konsisten di semua run |

**Triangulasi client vs server.** Metrik ingress-nginx cocok dengan loadgen. Pada v2 ramp r1 t=320–590 s: ingress 121 RPS vs sukses client 120 RPS, p95 ingress 3,5 s vs client 3,2 s (v1 r1: 117 vs 112 RPS, 4,7 vs 4,4 s). Artinya, latency tinggi itu **benar-benar terjadi di sisi server**, bukan artefak client. Catatan: p95 ingress tampak datar di 9,75 ms saat beban ringan karena resolusi *bucket* histogram nginx (bucket 5 ms dan 10 ms).

### 5.5 Catatan interpretasi `combined.csv`
`aggregate()` di collector **merata-ratakan** nilai antar pod. Jadi `CPU_USAGE*` = rata-rata core per pod, dan total aplikasi = nilai × 2. Data per pod tetap tersedia di `metrics/*.csv`, dan dipakai untuk grafik per pod.

---

## 6. Hasil eksperimen

### 6.1 Ringkasan dataset v2 (`analisis/output/ringkasan-dataset.csv`)

| Run | Durasi* | Baris | Dikirim | Sukses | Gagal | Error | Thr. maks | p95 median | p95 maks | CPU rata-rata / maks (% limit) | Throttle maks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| constant r1 | 301 | 300 | 30.000 | 29.999 | 0 | 0,00% | 104 | 17,3 ms | 96 ms | 71 / 81 | 22% |
| constant r2 | 300 | 300 | 30.000 | 29.999 | 0 | 0,00% | 103 | 17,1 ms | 44 ms | 71 / 80 | 18% |
| constant r3 | 302 | 300 | 30.000 | 29.998 | 0 | 0,00% | 104 | 15,3 ms | 113 ms | 72 / 81 | 21% |
| ramp r1 | 873 | 600 | 92.781 | 59.558 | 153 | 0,26% | 136 | 2.246 ms | 5.005 ms | 76 / 100 | 100% |
| ramp r2 | 882 | 600 | 92.780 | 58.570 | 534 | 0,90% | 137 | 3.189 ms | 5.007 ms | 76 / 100 | 100% |
| **ramp r3** | 1.016 | 600 | 92.391 | 50.491 | 1.747 | 3,34% | 122 | 3.726 ms | 5.013 ms | 78 / 100 | 100% |
| burst r1 | 600 | 599 | 44.359 | 44.334 | 25 | 0,06% | 134 | 2.287 ms | 3.515 ms | 61 / 100 | 100% |
| burst r2 | 600 | 599 | 44.352 | 44.352 | 0 | 0,00% | 135 | 533 ms | 3.427 ms | 60 / 100 | 100% |
| **burst r3** | 609 | 600 | 44.359 | 42.943 | 585 | 1,34% | 104 | 3.849 ms | 5.012 ms | 73 / 100 | 100% |

\*Durasi = jendela `measurement-window.env` dalam detik, termasuk waktu drain (T4). Memori maksimum 23–26 MiB di semua run, sehingga memori **tidak** relevan untuk aplikasi ini. `READY_PODS` selalu 2 dan `RESTARTS` 0. Pilot (constant r0, 30 s, 25 RPS) hanya untuk validasi pipeline. Tabel v1 ada di `v1-repo-9c8c686/BAGIAN-1-analisis.md` §6.1.

### 6.2 Indikator per replikasi, v1 + v2 (`indikator-replikasi.csv` di masing-masing folder output)

**Constant 100 RPS** (fase stabil t = 60–290 s)

| Run | Throughput | CPU total (core) | **CPU per request** | p95 median |
|---|---:|---:|---:|---:|
| v1 r1 | 100,0 | 0,775 | 7,75 ms | 14,8 ms |
| v1 r2 | 100,0 | 0,789 | 7,89 ms | 17,3 ms |
| **v1 r3** | 97,6 | 0,977 (= limit) | **10,01 ms** | **3.750 ms** |
| v2 r1 | 100,0 | 0,773 | 7,73 ms | 17,5 ms |
| v2 r2 | 100,0 | 0,770 | 7,70 ms | 17,5 ms |
| v2 r3 | 100,0 | 0,778 | 7,78 ms | 16,1 ms |

Pada 5 dari 6 run, biaya CPU sangat stabil di **7,70–7,89 ms/request**.

**Ramp 10 → 300 RPS** (knee = detik pertama p95, median bergerak 5 s, > 100 ms yang **bertahan ≥ 30 s**; lonjakan sesaat sebelum itu dihitung terpisah)

| Run | Throttle > 5% mulai | Knee | Beban saat knee | Lonjakan sesaat sebelum knee | Throughput jenuh | p95 awal → jenuh |
|---|---|---:|---:|---:|---:|---|
| v1 r1 | t=180 s (97 RPS, CPU 68% limit) | 234 s | 123,1 RPS | 0 | 113 RPS | 14,1 → 4.355 ms |
| v1 r2 | t=170 s (92 RPS, CPU 58% limit) | 231 s | 121,7 RPS | 0 | 108 RPS | 14,4 → 4.361 ms |
| v1 r3 | t=183 s (98 RPS, CPU 71% limit) | 229 s | 120,7 RPS | 0 | 114 RPS | 15,7 → 2.700 ms |
| v2 r1 | t=184 s (98 RPS, CPU 69% limit) | 231 s | 121,7 RPS | 0 | 120 RPS | 13,3 → 3.205 ms |
| v2 r2 | t=183 s (98 RPS, CPU 61% limit) | 235 s | 123,6 RPS | 0 | 117 RPS | 14,3 → 3.419 ms |
| **v2 r3** | t=118 s (67 RPS, CPU 53% limit) | **181 s** | **97,5 RPS** | **2** | **94 RPS** | 14,9 → 4.937 ms |

**Burst 30 → 250 → 30 RPS** (burst t = 180–300 s)

| Run | p95 sebelum | p95 saat burst | Throughput saat burst | Backlog di akhir burst | **Waktu pulih setelah burst berakhir** |
|---|---:|---:|---:|---:|---:|
| v1 r1 | 13,8 ms | 3.262 ms | 118 RPS | 15.698 req | **187 s** |
| v1 r2 | 15,8 ms | 2.638 ms | 102 RPS | 17.609 req | **263 s** |
| v1 r3 | 12,8 ms | 2.342 ms | 117 RPS | 15.718 req | **186 s** |
| v2 r1 | 13,3 ms | 2.388 ms | 114 RPS | 16.150 req | **196 s** |
| v2 r2 | 13,6 ms | 2.309 ms | 117 RPS | 15.697 req | **183 s** |
| **v2 r3** | 16,6 ms | 2.906 ms | **91 RPS** | 18.810 req | **> 300 s (belum pulih saat jendela berakhir)** |

**Cek kewajaran dengan model antrean sederhana.** Waktu pulih ≈ backlog ÷ (throughput − 30 RPS beban normal).
- v2 r2: 15.697 ÷ (117 − 30) ≈ 180 s; hasil ukur 183 s.
- v1 r2: 17.609 ÷ (102 − 30) ≈ 245 s; hasil ukur 263 s.
- v2 r3: 18.810 ÷ (91 − 30) ≈ 308 s, lebih panjang dari 300 s yang tersisa di jendela. Ini konsisten dengan pengamatan bahwa run tersebut belum pulih.

Jadi lamanya degradasi **sangat sensitif terhadap kapasitas saat overload**. Menurut model, turunnya kapasitas sebesar 22% (117 → 91 RPS) membuat waktu pulih bertambah ±70%; hasil ukurnya > 64% (183 s → > 300 s).

*Catatan definisi:* "backlog di akhir burst" di tabel ini menjumlahkan (terkirim − sukses − gagal) hanya selama jendela burst [180, 300) s, sedangkan Bagian 2 memakai "backlog puncak" kumulatif sejak t = 0 (selisih 121–158 request, akibat perbedaan cara penjumlahan). Kesimpulannya tidak berubah.

### 6.3 Grafik

- `analisis/output/perbandingan-replikasi.png` (v2) dan `v1-repo-9c8c686/analisis/output/perbandingan-replikasi.png` (v1): ketiga replikasi ramp dan burst ditumpuk. **Grafik utama untuk slide.**
- `analisis/output/<experiment-id>.png`: 4 panel per run, yaitu (1) target vs throughput, (2) p95 client vs p95 ingress (log), (3) CPU per pod (% limit), (4) % periode CFS di-throttle.
- `analisis/output/repo-analyze/`: keluaran `analyze-all.sh` bawaan repo (`campaign-summary.csv` + `descriptive-statistics.csv` per run).

![Perbandingan replikasi v2](analisis/output/perbandingan-replikasi.png)

### 6.4 Pengamatan awal (bahan Bagian 2)

Status hipotesis yang dirumuskan sebelum eksperimen:

| Hipotesis | Status | Bukti (6 replikasi) |
|---|---|---|
| **H1** knee/saturasi: p95 rendah sampai CPU mendekati limit, lalu naik non-linear | **Didukung**, tetapi knee di ±120 RPS, bukan 200–260 seperti estimasi | 5/6 ramp: knee 120,7–123,6 RPS; p95 naik ±200–300× dalam ±40 s |
| **H2** throttling muncul sebelum CPU rata-rata 100% | **Didukung** | throttle > 5% mulai pada CPU 53–71% limit, ±45–65 s sebelum knee |
| **H3** burst tanpa autoscaling menurunkan performa dan pod tidak bertambah | **Didukung, dengan temuan tambahan** | `READY_PODS`=2 sepanjang run; waktu pulih setelah burst berakhir 1,5× sampai > 2,5× durasi burst itu sendiri (durasi degradasi total 2,5–3,2× pada 5 run, > 3,5× pada 1 run; Bagian 2 §2) |
| **H4** metrik client lebih cepat bereaksi daripada metrik CPU Prometheus | **Didukung** | CPU ≥ 98% limit tercapai 20–32 s setelah knee latency. *Catatan Bagian 2 §1.3: jeda ini sebagian besar berasal dari jendela `rate[45s]` + interval cAdvisor (±24 s), bukan karena CPU sebenarnya terlambat jenuh.* |

**Temuan tak terduga: kapasitas saat overload tidak stabil.** Bagian 2 §3 menggolongkan 5 run sebagai "kapasitas rendah" (91–108 RPS). Tiga di antaranya paling menyimpang dari pola umum:

| Run | Gejala | Kapasitas saat jenuh |
|---|---|---|
| v1 constant r3 | jenuh sejak detik pertama pada 100 RPS (p95 178 ms di detik ke-1) dan tidak pulih selama 300 s | ±98 RPS, 10,0 ms CPU/request |
| v2 ramp r3 | dua gangguan sesaat di t≈110 s dan t≈140 s (throughput turun ke ±10 RPS selama ±2 s), knee permanen di 97,5 RPS, throughput turun lagi dari ±115 ke ±90 RPS setelah t≈400 s | ±94 RPS |
| v2 burst r3 | throughput saat burst hanya ±91 RPS, tidak pulih dalam jendela | ±91 RPS |

Penjelasan lain sudah diperiksa dan tidak cocok:
- penempatan pod sama (worker + worker2);
- CPU host 6–9,5% dari 24 thread dengan *steal* 0;
- pemakaian container lain hanya naik ±0,1 core (ingress-nginx dan apiserver);
- tidak ada restart;
- pod di-*restart* sebelum setiap run, sehingga *state* aplikasi tidak terbawa.

Yang terukur: dalam kondisi overload, **biaya CPU per request naik** dari ±7,7 ms (sehat) menjadi 8,1–8,6 ms pada run normal dan 9,0–10,3 ms pada run lemah (rata-rata fase jenuh; Bagian 2 §3). Kapasitas pun turun di bawah beban yang sebelumnya masih bisa dilayani. Pada 100 RPS, sistem berada di zona dua-keadaan: cukup kapasitas jika mulai sehat, tetapi tidak cukup jika sudah telanjur overload. Pola ini cocok dengan konsep *metastable failure* (Bronson et al., 2021). Dugaan mekanismenya adalah ratusan thread Werkzeug per pod yang berebut GIL dan kuota CFS. **Status: hipotesis.** Pemicunya belum diketahui. Kedua run lemah di v2 terjadi di akhir kampanye, tetapi di v1 run lemahnya justru di tengah, sehingga efek urutan belum bisa disimpulkan. Verifikasinya membutuhkan constant 90/100/110 RPS dengan lebih banyak replikasi dan urutan run yang diacak.

---

## 7. Langkah eksekusi (sudah dijalankan)

```sh
cd tugas/cloud-tugas-1/hasil
sh jalankan-bagian1.sh tools        # kind, kubectl, helm, linkerd → cloud2023/kubernetes/bin
sh jalankan-bagian1.sh cluster      # kind (hostPort 8080/8443) + ingress-nginx
sh jalankan-bagian1.sh monitoring   # kube-prometheus-stack, scrape 5 s
sh jalankan-bagian1.sh apps         # build, load, deploy, smoke test
sh jalankan-bagian1.sh pilot        # constant 30 s
sh jalankan-bagian1.sh experiments  # 9 run, ±100 menit
sh jalankan-bagian1.sh collect      # Prometheus → combined.csv
sh jalankan-bagian1.sh analyze      # repo analyze + grafik + indikator → analisis/output, dataset → hasil/dataset
```

Catatan kampanye v2 (`bukti/`):
- Tahap `monitoring` sempat gagal karena `check-prometheus.sh` mendapat HTTP 503: Prometheus belum siap beberapa detik setelah rollout.
- Tahap `apps` sempat gagal karena smoke test mendapat HTTP 404: ingress-nginx belum memuat Ingress yang baru dibuat. Log percobaan pertama ada di `bukti/04a-…-percobaan1.log`.
- Kedua kegagalan itu bersifat sementara (*race condition*). Runbook sudah diberi loop tunggu/retry, lalu dijalankan ulang dari tahap yang gagal. Semua tahap berikutnya selesai dengan exit code 0.
- Catatan `Syntax error` di log v1 terjadi karena runbook disunting saat sedang dijalankan. Di v2 hal itu tidak terulang.

### Checklist bukti untuk laporan/slide
- [x] `kubectl get nodes -o wide`, 4 node Ready (`bukti/01-cluster.txt`)
- [x] Pod monitoring berjalan (`bukti/03-monitoring.txt`)
- [x] Build, deploy, dan smoke test cpu-bound + stateless-api (`bukti/04-*`, `bukti/05-apps.txt`)
- [x] Versi repo (`bukti/00-versi-repo.txt`), log pilot (`05b`), 9 eksperimen (`06`), collect (`07`), analyze (`08`)
- [x] `collection-status.csv` per run: 16 query `ok`, 11 berisi data
- [x] Contoh baris `combined.csv` dengan kolom CPU terisi (§4.3)
- [x] `campaign-summary.csv` dan `descriptive-statistics.csv` (`analisis/output/repo-analyze/`)
- [x] Grafik per run dan grafik perbandingan replikasi
- [ ] **Screenshot Grafana/Prometheus** saat eksperimen berjalan. *Perlu diambil manual oleh pengguna*, misalnya dengan menjalankan ulang satu ramp lalu membuka `http://grafana.127.0.0.1.sslip.io:8080`.

---

## 8. Keterbatasan
- Hanya satu arsitektur yang diberi beban (cpu-bound). Ramp stateless-api sebagai pembanding belum dijalankan (opsional).
- 6 replikasi per skenario (2 kampanye) cukup untuk memperlihatkan pola dan penyimpangannya, tetapi belum cukup untuk uji statistik yang kuat. Urutan run tidak diacak.
- Latency absolut saat overload dibatasi oleh instrumen (T3). Klaim kuantitatif sebaiknya memakai throughput, waktu knee, dan waktu pulih.
- Lingkungan lokal satu host (kind di Docker/WSL2), bukan cluster multi-mesin seperti di lab.

## 9. Lampiran berkas
| Berkas | Isi |
|---|---|
| `jalankan-bagian1.sh` | runbook otomatis per tahap |
| `scenarios/cpu-{constant,ramp,burst}.env` | skenario E1–E3 |
| `patches/0001-perbaikan-pipeline-lokal.patch` | perbaikan §5.1–5.2 |
| `patches/0002-query-throttling-psi-ingress.patch` | query tambahan §5.3 |
| `patches/0003-loadgen-workers-dan-query-concurrency.patch` | opsi `LOADGEN_WORKERS` (default 256) + query koneksi aktif & status 499, untuk uji K1 di Bagian 2 §2.5 |
| `dataset-uji-k1/` | 1 run burst dengan 2.000 worker (16 Okt 2026) |
| `dataset/` | v2: 10 folder eksperimen (data mentah + `combined.csv`) |
| `v1-repo-9c8c686/` | kampanye v1: dataset, output analisis, bukti, dan laporan versi 12 Okt |
| `analisis/bagian1_dataset.py` | grafik 4 panel + `ringkasan-dataset.csv` |
| `analisis/bagian1_indikator.py` | indikator per replikasi (knee bertahan ≥ 30 s) + `perbandingan-replikasi.png` |
| `analisis/requirements.lock.txt` | versi paket Python (uv) |
| `analisis/output/` | semua grafik dan tabel ringkasan |
| `bukti/00–08` | log setiap tahap (v2); `bukti/09-uji-k1-2000-worker.log` untuk uji K1 |
| `pilot-lokal/` | pilot loadgen di luar Kubernetes (validasi awal) |

## Daftar Pustaka

Bronson, N., Aghayev, A., Charapko, A., & Zhu, T. (2021). Metastable failures in distributed systems. In *Proceedings of the Workshop on Hot Topics in Operating Systems (HotOS '21)* (pp. 221–227). Association for Computing Machinery. https://doi.org/10.1145/3458336.3465286

Little, J. D. C. (1961). A proof for the queuing formula: L = λW. *Operations Research, 9*(3), 383–387. https://doi.org/10.1287/opre.9.3.383

Tene, G. (2013). *How NOT to measure latency* [Presentasi konferensi]. QCon London 2013. https://qconlondon.com/london-2013/qconlondon.com/london-2013/presentation/How%20NOT%20to%20Measure%20Latency.html
