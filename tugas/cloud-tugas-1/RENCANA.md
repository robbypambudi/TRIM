# Rencana — Tugas 1 Cloud Experimental Environment

## Pemahaman soal
Tugas ini adalah **mini-riset empiris** dengan rantai yang harus terlihat utuh:
`Experiment → Measurement → Observation → Problem → Research Question → Proposed Contribution → Evaluation`.

- **Bagian 1 (fokus sekarang):** menjalankan instrumen riset dari repo `rm77/cloud2023` sampai menghasilkan dataset.
- **Bagian 2:** mencari satu fenomena Workload → Resource → Performance, dibuktikan dengan data.
- **Bagian 3:** dari fenomena itu, merumuskan satu research problem dan research question.
- **Bagian 4:** presentasi 10–12 slide, 15–20 menit.

## Peta repo → komponen yang diminta Bagian 1
Semua ada di `cloud2023/kubernetes/`:

| Komponen soal | Lokasi di repo | Isi |
|---|---|---|
| Kubernetes/kind | `bin/download.sh`, `setup-cluster/kind/1..4` | Cluster `mylab99`: 1 control-plane + 3 worker, ingress-nginx |
| Monitoring | `setup-cluster/kind/5-install-prometheus.sh` (+ `6-install-linkerd.sh` opsional) | kube-prometheus-stack (Prometheus + Grafana), akses lewat `*.sslip.io` |
| Application under test | `research/cloud-dynamics-applications/` | 6 arsitektur: stateless-api, cpu-bound, memory-stateful, database-api, cache-api, microservices |
| Workload generator | `research/cloud-dynamics-experiments/` (`loadgen.py`) | Profil: constant, ramp, burst, periodic, variable. Hasil: `workload.csv` (target_rps, achieved_rps, sukses/gagal, latency mean/p95) |
| Metrics collection | `research/cloud-dynamics-metrics/` (`collect.py`) | Query Prometheus untuk jendela eksperimen yang sama: CPU, CPU throttling, memori, network, restart, ready pods, (Linkerd RPS/success/p95) → `combined.csv` |
| Penyimpanan hasil | `cloud-dynamics-experiments/results/<experiment-id>/` | `workload.csv`, `metadata.json`, `measurement-window.env`, `metrics/*.csv`, `combined.csv` |
| Analisis | `research/cloud-dynamics-analysis-venv/` | `analyze.py` (statistik deskriptif) + notebook Jupyter |

## Kondisi mesin & penyesuaian yang dibutuhkan
Mesin: WSL2, 24 CPU, 31 GB RAM, disk lega.

**Blocker (perlu tindakan pengguna, butuh sudo atau setting Windows):**
1. **Docker belum terhubung ke WSL.** Aktifkan di Docker Desktop: *Settings → Resources → WSL Integration → aktifkan distro ini*. Pastikan juga RAM Docker ≥ 8 GB.
2. **`python3-venv`/pip belum ada.** Jalankan: `sudo apt install -y python3-venv python3-pip`.
3. **Script `1-create-cluster.sh` memanggil `sudo sysctl`.** Pengguna perlu memasukkan password sudo, atau menjalankan perintah sysctl itu sendiri.
4. Tools lain (kind, kubectl, helm, jq) bisa diunduh tanpa sudo ke `kubernetes/bin/` oleh `download.sh`.

**Penyesuaian konfigurasi (repo diset untuk IP lab dosen `10.28.84.254`):**
- Pakai `export HOST_IP=127.0.0.1` untuk semua langkah; nilai yang di-export mengalahkan file `.env`.
  - Pengecualian: `setup-cluster/kind/variables.sh` dan `cloud-dynamics-analysis-venv/config/analysis.env` menimpa HOST_IP, jadi kedua file ini perlu diedit lokal.
- `CLUSTER_NAME=mylab99` sudah cocok dengan `1-create-cluster.sh`.
- Port 80/443 host dipakai kind untuk ingress. Pastikan tidak bentrok dengan IIS atau web server lain di Windows.
- `scenarios/constant.env` hanya 30 detik dan `REPLICATE=4` di `experiment.env`. Nanti disesuaikan dan dicatat di metadata.

**Temuan awal yang relevan untuk Bagian 2/3:**
- **Tidak ada HPA** di manifest. Replika tetap 2, dengan CPU limit 500m per pod. Fenomena saturasi atau CPU throttling sangat mungkin muncul pada ramp/burst ke `cpu-bound`, dan bisa menjadi pintu masuk research problem tentang autoscaling atau burst detection.
- Prometheus memakai `rate(...[1m])`, sedangkan loadgen mencatat per 1 detik. Ada perbedaan resolusi yang perlu diperhatikan saat menggabungkan dan menganalisis data (bahan diskusi *observability*).

## Checklist pengerjaan — BAGIAN 1

### A. Persiapan environment
- [x] A1. Docker aktif; venv memakai **uv** (pengganti python3-venv)
- [x] A2. (programmer) Jalankan `bin/download.sh` (kind, kubectl, helm, linkerd), set PATH, install `jq`
- [x] A3. (programmer) Penyesuaian HOST_IP lokal — diotomasi di runbook, didokumentasikan di `BAGIAN-1-analisis.md` §2.2

### B. Cluster + monitoring
- [x] B1. (programmer) `1-create-cluster.sh` → `2-set-config.sh` → `kubectl get nodes` (4 node Ready)
- [x] B2. (programmer) `3-install-ingress.sh` → `4-cek-ingress.sh`
- [x] B3. (programmer) `5-install-prometheus.sh` → `check-prometheus.sh` OK; Grafana bisa dibuka
- [ ] B4. (opsional, dilewati) Linkerd — diganti metrik ingress-nginx

### C. Application under test
- [x] C1. (programmer) `build-and-load.sh stateless-api` + `cpu-bound` → `deploy.sh` → `smoke-test.sh`
  - **Usulan system under test utama: `cpu-bound`**, karena paling mudah memperlihatkan Workload→CPU→Latency. Pembanding baseline: `stateless-api`.

### D. Eksperimen workload
- [x] D1. (programmer) Uji coba singkat: constant 30 detik → pastikan `workload.csv` terisi
- [x] D2. (programmer) Matriks inti 3 replikasi selesai 12 Okt 2026 05.45–07.26 WIB (ramp 10→300, burst 30→250):
  - E1 `cpu-bound` constant (baseline)
  - E2 `cpu-bound` ramp 10→200 RPS (mencari titik saturasi)
  - E3 `cpu-bound` burst 10→150 RPS (mencari latency spike)
  - (opsional) E4 `stateless-api` ramp sebagai pembanding arsitektur

### E. Metrics + dataset
- [x] E1. (programmer) `collect-all.sh results/` → setiap eksperimen punya `metrics/*.csv` dan `combined.csv`
- [x] E2. (programmer) uv venv + `analyze-all.sh` → `campaign-summary.csv`
- [x] E3. (programmer) Salin dataset dan ringkasannya ke `hasil/dataset/`; buat 2–3 grafik awal (RPS vs CPU vs p95 latency) sebagai bukti dataset dapat dianalisis

### F. Dokumentasi & review Bagian 1
- [x] F0. Analisis instrumen + desain eksperimen + validasi pipeline → `hasil/BAGIAN-1-analisis.md` (12 Okt 2026)
- [x] F0b. Bug collector & check-environment terbukti dan diperbaiki → `hasil/patches/`
- [x] F0c. Pilot loadgen lokal di luar k8s (knee ±260 RPS, tanpa limit CPU) → `hasil/pilot-lokal/`
- [x] F0d. Runbook otomatis + skenario terkalibrasi → `hasil/jalankan-bagian1.sh`, `hasil/scenarios/`
- [x] F1. Diperbarui dengan hasil nyata di `hasil/BAGIAN-1-analisis.md` (dulu direncanakan sebagai `hasil/BAGIAN-1-laporan.md`): arsitektur environment, langkah, konfigurasi, struktur dataset, screenshot/bukti
- [ ] F2. (pemeriksa) Cek setiap komponen yang diminta Bagian 1 punya bukti
- [ ] F3. (pengguna) Screenshot Grafana/Prometheus saat run berjalan
- [ ] F4. (opsional) E4 stateless-api ramp; constant 90/100/110 RPS × lebih banyak replikasi untuk menguji dugaan *metastable* (constant r3)

## Bagian 2–4 (nanti)
- Bagian 2: peneliti + programmer menganalisis `combined.csv` (knee point, throttling vs latency, burst response).
- Bagian 3: peneliti mencari literatur pendukung research problem (autoscaling, burst detection, dsb.).
- Bagian 4: penulis menyusun 12 slide mengikuti struktur soal.

## Pertanyaan terbuka untuk pengguna
1. Apakah boleh pakai `cpu-bound` sebagai system under test utama (+ `stateless-api` sebagai pembanding)?
2. Apakah Linkerd mau dipasang? Manfaatnya: metrik latency/success-rate dari sisi server. Kekurangannya: setup lebih berat.
3. Berapa lama satu eksperimen boleh berjalan? Ramp/burst default 10 menit × 3 replikasi ≈ 1,5 jam total.
