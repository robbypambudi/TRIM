# Bagian 1 — Cloud Experimental Environment: Pelaksanaan dan Dataset

> **Status dokumen (12 Okt 2026): DRAF, eksperimen selesai.**
> Seluruh komponen environment sudah berjalan di mesin lokal (WSL2 + Docker + kind). Matriks eksperimen 3 skenario × 3 replikasi
> sudah dijalankan pada 12 Okt 2026, 05.45–07.26 WIB (11 Okt 22.45 – 12 Okt 00.26 UTC). Hasilnya sudah dikumpulkan, digabung, dan dianalisis.
> Semua angka di dokumen ini dihitung dari berkas di `hasil/dataset/` dengan skrip di `hasil/analisis/`, sehingga bisa diulang.

## 1. Ringkasan

| Komponen yang diminta soal | Instrumen di repo | Status | Bukti |
|---|---|---|---|
| Kubernetes/kind environment | `setup-cluster/kind/1–2` + `setup-cluster/supporting/3–5` | ✅ cluster `mylab99`: 1 control-plane + 3 worker, k8s v1.37.0 | `bukti/01-cluster.txt` |
| Application under test | `cloud-dynamics-applications` | ✅ **cpu-bound** (utama) dan **stateless-api** (baseline) ter-*deploy* dan lolos smoke test | `bukti/04-build-*.log`, `bukti/05-apps.txt` |
| Workload generator | `cloud-dynamics-experiments` (`loadgen.py`) | ✅ 9 run (constant, ramp, burst × 3) dengan total 501.103 request dikirim, ditambah 1 pilot | `bukti/06-experiments.log` |
| Monitoring & metrics collection | kube-prometheus-stack + `cloud-dynamics-metrics/collect.py` | ✅ Prometheus scrape 5 s; 16 query per run, dengan 11 berisi data (5 kosong karena Linkerd tidak dipasang atau metriknya tidak ada) | `bukti/02`, `bukti/03`, `bukti/07-collect.log` |
| Penyimpanan experimental results | `results/<experiment-id>/` | ✅ 10 folder eksperimen, 7,6 MB, disalin ke `hasil/dataset/` | `hasil/dataset/` |
| Analisis (dataset bisa dianalisis) | `cloud-dynamics-analysis-venv` | ✅ `analyze-all.sh` bawaan repo, ditambah grafik dan indikator buatan sendiri | `analisis/output/` |

**Temuan utama:**
1. **Pipeline asli tidak menghasilkan metrik sistem.** Tanpa 2 perbaikan bug (§5.1–5.2), `combined.csv` hanya berisi data client.
2. **Kapasitas cpu-bound ±120 RPS** (2 pod × limit 500m). Pada ramp, ketiga replikasi menembus ambang p95 100 ms di t = 229–234 s, yaitu pada beban **121–123 RPS**. Setelah itu p95 melonjak dari ±14 ms ke ±2,7–4,4 detik (§6.2).
3. **Burst 120 detik menghasilkan degradasi selama ±300 detik.** Sistem baru pulih **186–263 detik setelah burst berakhir**, karena ±16.000 request yang menumpuk harus dikuras dulu (§6.3).
4. **Hasil tidak selalu terulang pada beban yang sama.** Constant 100 RPS sehat di r1 dan r2 (p95 ±15 ms), tetapi **jenuh total di r3** (p95 3,7 s). Kapasitas efektif saat overload lebih rendah daripada saat sehat (§6.1). Ini kandidat kuat fenomena untuk Bagian 2.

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

> **Pembaruan repo (15 Okt 2026).** rm77 merombak struktur `setup-cluster/` (commit `5814a60 reorganized`, `a6aa698 add k0s`). Skrip yang generik (ingress, cek ingress, Prometheus, Linkerd, `variables.sh`) dipindah ke `setup-cluster/supporting/`. `setup-cluster/kind/` sekarang hanya berisi `1-create-cluster.sh`, `2-set-config.sh`, dan `cluster-config.yaml`. Rm77 juga menambahkan skrip opsional `7-install-netobserv`, `8-install-inspektor-gadget`, `9-install-otel-collector`, serta setup cluster k0s. Folder `research/` (aplikasi, loadgen, collector) **tidak berubah**, sehingga dataset dan patch di laporan ini tetap berlaku. Eksperimen di laporan ini dijalankan dengan commit `9c8c686`. Runbook sudah disesuaikan ke struktur baru.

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
| CPU per request di pod, beban 100 RPS (sehat) | **7,75 dan 7,89 ms** | constant r1, r2 (`indikator-replikasi.csv`) |
| Kapasitas teoretis 2 pod | 1,0 core ÷ 7,8 ms ≈ **128 RPS** | turunan |
| Beban saat knee (p95 > 100 ms) | **121–123 RPS** | ramp r1–r3 |
| Throughput saat jenuh | **108–114 RPS** (≈ 8,8–9,3 ms CPU/request) | ramp r1–r3 |

Overhead Flask, Werkzeug, dan nginx kira-kira **dua kali lipat** biaya hash murni. Estimasi awal saya (200–260 RPS) terlalu tinggi karena hanya menghitung hash. Skenario sudah dikalibrasi ulang sebelum eksperimen utama: ramp sampai 300 RPS dan burst 250 RPS, keduanya ≈ 2× kapasitas.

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

Contoh dua baris pertama `ramp-…-r1/combined.csv` (sebagian kolom):

| timestamp_epoch | target_rps | sent | success | p95_latency_ms | CPU_USAGE_45S | CPU_THROTTLED_RATIO | INGRESS_RPS | INGRESS_LATENCY_P95 |
|---|---|---|---|---|---|---|---|---|
| 1791759119,2 | 10,49 | 11 | 11 | 40,8 | 0,0180 | 0,0 | 5,00 | 0,00975 |
| 1791759120,2 | 10,97 | 10 | 10 | 16,6 | 0,0187 | 0,0 | 5,00 | 0,00975 |

---

## 5. Validasi instrumen: temuan dan perbaikan

Semua temuan di bawah **diuji**, bukan sekadar dibaca dari kode. Perbaikan tersimpan di `patches/` dan sudah diterapkan di salinan lokal repo.

### 5.1 BUG: collector menghasilkan PromQL yang tidak valid ❗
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
| T1 | `achieved_rps` = request **dikirim**, bukan sukses | ramp r1 t=300–590: dikirim 224/s, sukses 112/s | throughput dihitung dari `success` |
| T2 | Latency dicatat saat request **selesai** | lonjakan p95 tampak bergeser ≤ 5 s | tafsirkan dengan jeda; dibandingkan dengan p95 ingress |
| T3 | **Batas in-flight 256 worker dan waktu antre di client tidak diukur** (*coordinated omission*) [PERLU SUMBER] | Hukum Little saat jenuh: X × R = 113 RPS × 2,19 s ≈ **248 in-flight**; burst 255, constant r3 251, semuanya ≈ 256 | **Besar p95 saat jenuh (±2–5 s) ditentukan oleh ukuran pool dan timeout loadgen**, bukan murni oleh server. Yang valid dibandingkan adalah *kapan* latency melonjak dan *throughput*-nya, bukan besar absolut latency saat overload |
| T4 | Request yang tertahan di antrean pool dikuras **setelah** jendela pengukuran | ramp r1: 92.740 dikirim, hanya 58.142 selesai dalam 600 s; run memanjang menjadi 901–957 s | baris drain terakhir dibuang; error rate ramp (0,25–1,9%) **under-estimate** |
| T5 | Metrik cAdvisor kasar dan tertinggal (rate 45 s, sampel ±10–17 s) | CPU mencapai ≥ 98% limit **20–24 s setelah** p95 melewati 100 ms (ramp r1–r3) | analisis lintas sumber memakai jendela ≥ 45 s |
| T6 | Loadgen, kind, dan Prometheus di host yang sama | CPU host rata-rata 7–9% dari 24 thread saat constant r1–r3 | risiko kecil; tidak menjelaskan anomali r3 (§6.1) |
| T7 | Server Flask dev (Werkzeug), 1 proses per pod | biaya per request ±2× hash murni | konsisten di semua run |

**Triangulasi client vs server.** Metrik ingress-nginx cocok dengan loadgen. Pada ramp r1 t=60–150 s, ingress 55,5 RPS vs sukses client 60,7 RPS (selisihnya dari lag `rate[20s]`). Pada t=300–590 s: ingress 117 RPS vs client 112 RPS, p95 ingress 4,7 s vs client 4,4 s. Artinya, latency tinggi itu **benar-benar terjadi di sisi server**, bukan artefak client. Catatan: p95 ingress tampak datar di 9,75 ms saat beban ringan karena resolusi *bucket* histogram nginx (bucket 5 ms dan 10 ms).

### 5.5 Catatan interpretasi `combined.csv`
`aggregate()` di collector **merata-ratakan** nilai antar pod. Jadi `CPU_USAGE*` = rata-rata core per pod, dan total aplikasi = nilai × 2. Data per pod tetap tersedia di `metrics/*.csv`, dan dipakai untuk grafik per pod.

---

## 6. Hasil eksperimen

### 6.1 Ringkasan dataset (`analisis/output/ringkasan-dataset.csv`)

| Run | Durasi* | Baris | Dikirim | Sukses | Gagal | Error | Thr. maks | p95 median | p95 maks | CPU rata-rata / maks (% limit) | Throttle maks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| constant r1 | 300 | 300 | 30.000 | 29.999 | 0 | 0,00% | 102 | 14,6 ms | 83 ms | 71 / 79 | 16% |
| constant r2 | 300 | 300 | 30.000 | 29.999 | 0 | 0,00% | 103 | 17,7 ms | 103 ms | 73 / 82 | 17% |
| **constant r3** | 307 | 300 | 30.000 | 29.197 | 204 | 0,69% | 111 | **3.725 ms** | 5.006 ms | 90 / 100 | **100%** |
| ramp r1 | 901 | 600 | 92.740 | 57.031 | 1.111 | 1,91% | 136 | 3.400 ms | 5.009 ms | 76 / 100 | 100% |
| ramp r2 | 957 | 600 | 92.642 | 55.424 | 915 | 1,62% | 130 | 3.352 ms | 5.011 ms | 77 / 100 | 100% |
| ramp r3 | 904 | 600 | 92.679 | 57.182 | 146 | 0,25% | 139 | 2.338 ms | 4.679 ms | 77 / 100 | 100% |
| burst r1 | 600 | 599 | 44.349 | 43.742 | 607 | 1,37% | 135 | 2.174 ms | 5.007 ms | 60 / 100 | 100% |
| burst r2 | 600 | 599 | 44.343 | 44.019 | 324 | 0,73% | 115 | 3.541 ms | 5.007 ms | 70 / 100 | 100% |
| burst r3 | 600 | 599 | 44.350 | 44.078 | 272 | 0,61% | 138 | 1.565 ms | 5.030 ms | 60 / 100 | 100% |

\*Durasi = jendela `measurement-window.env` dalam detik, termasuk waktu drain (T4). Memori maksimum 23–26 MiB di semua run, sehingga memori **tidak** relevan untuk aplikasi ini. `READY_PODS` selalu 2 dan `RESTARTS` 0. Pilot (constant r0, 30 s, 25 RPS) hanya untuk validasi pipeline dan tidak dimasukkan.

### 6.2 Indikator per replikasi (`analisis/output/indikator-replikasi.csv`)

**Constant 100 RPS** (fase stabil t = 60–290 s)

| Replikasi | Throughput | CPU total (core) | **CPU per request** | p95 median |
|---|---:|---:|---:|---:|
| r1 | 100,0 | 0,775 | 7,75 ms | 14,8 ms |
| r2 | 100,0 | 0,789 | 7,89 ms | 17,3 ms |
| r3 | 97,6 | 0,977 (= limit) | **10,01 ms** | **3.750 ms** |

**Ramp 10 → 300 RPS** (knee = detik pertama median bergerak 5 s dari p95 > 100 ms)

| Replikasi | Throttle > 5% mulai | Knee | Beban saat knee | Throughput jenuh | p95 sebelum → sesudah |
|---|---|---:|---:|---:|---|
| r1 | t=180 s (97 RPS, CPU 68% limit) | 234 s | 123,1 RPS | 113 RPS | 14,1 → 4.355 ms |
| r2 | t=170 s (92 RPS, CPU 58% limit) | 231 s | 121,7 RPS | 108 RPS | 14,4 → 4.361 ms |
| r3 | t=183 s (98 RPS, CPU 71% limit) | 229 s | 120,7 RPS | 114 RPS | 15,7 → 2.700 ms |

**Burst 30 → 250 → 30 RPS** (burst t = 180–300 s)

| Replikasi | p95 sebelum | p95 saat burst | Throughput saat burst | Backlog di akhir burst | **Waktu pulih setelah burst berakhir** |
|---|---:|---:|---:|---:|---:|
| r1 | 13,8 ms | 3.262 ms | 118 RPS | 15.698 req | **187 s** |
| r2 | 15,8 ms | 2.638 ms | 102 RPS | 17.609 req | **263 s** |
| r3 | 12,8 ms | 2.342 ms | 117 RPS | 15.718 req | **186 s** |

Cek kewajaran waktu pulih r1: backlog ±15.700 request dikuras dengan laju bersih (118 − 30) ≈ 88 RPS, sehingga butuh ≈ 178 s. Hasil ukurnya 187 s. Untuk r2, throughput saat burst yang lebih rendah (102 RPS) menghasilkan backlog lebih besar dan laju kuras lebih kecil, sehingga pulihnya juga lebih lama.

### 6.3 Grafik

- `analisis/output/perbandingan-replikasi.png`: ketiga replikasi ramp dan burst ditumpuk. **Grafik utama untuk slide.**
- `analisis/output/<experiment-id>.png`: 4 panel per run, yaitu (1) target vs throughput, (2) p95 client vs p95 ingress (log), (3) CPU per pod (% limit), (4) % periode CFS di-throttle.
- `analisis/output/repo-analyze/`: keluaran `analyze-all.sh` bawaan repo (`campaign-summary.csv` + `descriptive-statistics.csv` per run).

![Perbandingan replikasi](analisis/output/perbandingan-replikasi.png)

### 6.4 Pengamatan awal (bahan Bagian 2)

Status hipotesis yang dirumuskan sebelum eksperimen:

| Hipotesis | Status | Bukti |
|---|---|---|
| **H1** knee/saturasi: p95 rendah sampai CPU mendekati limit, lalu naik non-linear | ✅ **didukung**, tetapi knee di ±120 RPS, bukan 200–260 seperti estimasi | §6.2 ramp; p95 naik ±300× dalam ±40 s |
| **H2** throttling muncul sebelum CPU rata-rata 100% | ✅ **didukung** | throttle > 5% mulai pada CPU 58–71% limit, ±50–60 s sebelum knee |
| **H3** burst tanpa autoscaling menurunkan performa dan pod tidak bertambah | ✅ **didukung, dengan temuan tambahan** | `READY_PODS`=2 sepanjang run; degradasi berlangsung **±1,5–2,2× lebih lama dari burst-nya** |
| **H4** metrik client lebih cepat bereaksi daripada metrik CPU Prometheus | ✅ **didukung** | CPU ≥ 98% limit tercapai 20–24 s setelah knee latency |

**Temuan tak terduga, yaitu constant r3.** Dengan beban yang sama (100 RPS), r1 dan r2 sehat, tetapi r3 sudah tertinggal sejak detik pertama (86 sukses dari 100, p95 178 ms) dan **tidak pernah pulih** selama 300 detik. Penjelasan lain sudah diperiksa dan tidak cocok:
- penempatan pod sama di ketiga run (worker + worker2);
- CPU host hanya 9,5%;
- tidak ada restart;
- pod ketiga `…5fjnk` di grafik hanyalah pod lama yang sedang dimatikan dan hanya muncul pada 1 sampel.

Yang terukur: **biaya CPU per request naik dari ±7,8 ms (sehat) menjadi ±10 ms (overload)**. Ramp juga menunjukkan hal yang sama, yaitu throughput jenuh 108–114 RPS lebih rendah daripada beban saat knee (121–123 RPS). Artinya, kapasitas sistem **turun ketika sedang overload**. Dugaan penyebabnya adalah sekitar 128 thread per pod yang berebut GIL dan kuota CFS. Pada 100 RPS, sistem berada di zona dua-keadaan: cukup kapasitas jika mulai dalam keadaan sehat, tetapi tidak cukup jika sudah telanjur overload. Pola ini cocok dengan konsep *metastable failure* (Bronson et al., 2021). **Status: hipotesis.** Penyebab overload awal di r3 belum diketahui. Verifikasinya membutuhkan constant 90/100/110 RPS dengan lebih banyak replikasi.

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

Catatan: baris terakhir `bukti/06-experiments.log` berisi `Syntax error: "}" unexpected`. Pesan ini muncul karena `jalankan-bagian1.sh` disunting saat `sh` masih membacanya (sh membaca skrip baris demi baris). Kesembilan run sudah selesai sebelum pesan itu muncul. Folder hasilnya lengkap, dan `sh -n` menyatakan skrip valid.

### Checklist bukti untuk laporan/slide
- [x] `kubectl get nodes -o wide`, 4 node Ready (`bukti/01-cluster.txt`)
- [x] Pod monitoring berjalan (`bukti/03-monitoring.txt`)
- [x] Build, deploy, dan smoke test cpu-bound + stateless-api (`bukti/04-*`, `bukti/05-apps.txt`)
- [x] Log 9 eksperimen (`bukti/06-experiments.log`), collect (`07`), analyze (`08`)
- [x] `collection-status.csv` per run: 16 query `ok`, 11 berisi data
- [x] Contoh baris `combined.csv` dengan kolom CPU terisi (§4.3)
- [x] `campaign-summary.csv` dan `descriptive-statistics.csv` (`analisis/output/repo-analyze/`)
- [x] Grafik per run dan grafik perbandingan replikasi
- [ ] **Screenshot Grafana/Prometheus** saat eksperimen berjalan. *Perlu diambil manual oleh pengguna*, misalnya dengan menjalankan ulang satu ramp lalu membuka `http://grafana.127.0.0.1.sslip.io:8080`.

---

## 8. Keterbatasan
- Hanya satu arsitektur yang diberi beban (cpu-bound). Ramp stateless-api sebagai pembanding belum dijalankan (opsional).
- 3 replikasi cukup untuk memperlihatkan konsistensi, tetapi belum cukup untuk uji statistik yang kuat.
- Latency absolut saat overload dibatasi oleh instrumen (T3). Klaim kuantitatif sebaiknya memakai throughput, waktu knee, dan waktu pulih.
- Lingkungan lokal satu host (kind di Docker/WSL2), bukan cluster multi-mesin seperti di lab.

## 9. Lampiran berkas
| Berkas | Isi |
|---|---|
| `jalankan-bagian1.sh` | runbook otomatis per tahap |
| `scenarios/cpu-{constant,ramp,burst}.env` | skenario E1–E3 |
| `patches/0001-perbaikan-pipeline-lokal.patch` | perbaikan §5.1–5.2 |
| `patches/0002-query-throttling-psi-ingress.patch` | query tambahan §5.3 |
| `dataset/` | 10 folder eksperimen (data mentah + `combined.csv`) |
| `analisis/bagian1_dataset.py` | grafik 4 panel + `ringkasan-dataset.csv` |
| `analisis/bagian1_indikator.py` | indikator per replikasi + `perbandingan-replikasi.png` |
| `analisis/requirements.lock.txt` | versi paket Python (uv) |
| `analisis/output/` | semua grafik dan tabel ringkasan |
| `bukti/01–08` | log setiap tahap |
| `pilot-lokal/` | pilot loadgen di luar Kubernetes (validasi awal) |

## Daftar Pustaka

Bronson, N., Aghayev, A., Charapko, A., & Zhu, T. (2021). Metastable failures in distributed systems. In *Proceedings of the Workshop on Hot Topics in Operating Systems (HotOS '21)* (pp. 221–227). ACM. https://doi.org/10.1145/3458336.3465286 *[verifikasi DOI dan halaman sebelum dikumpulkan]*

Little, J. D. C. (1961). A proof for the queuing formula: L = λW. *Operations Research, 9*(3), 383–387. https://doi.org/10.1287/opre.9.3.383

*Coordinated omission* (T3): [PERLU SUMBER]. Istilah ini dipopulerkan oleh Gil Tene (Azul Systems) dalam presentasi "How NOT to Measure Latency". Cari sumber tertulis yang bisa disitasi.
