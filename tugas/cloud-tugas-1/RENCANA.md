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
| Kubernetes/kind | `bin/download.sh`, `setup-cluster/kind/1–2` (khusus kind) + `setup-cluster/supporting/3–4` | Cluster `mylab99`: 1 control-plane + 3 worker, ingress-nginx |
| Monitoring | `setup-cluster/supporting/5-install-prometheus.sh` (+ `6-install-linkerd.sh`, `7-netobserv`, `8-inspektor-gadget`, `9-otel-collector` opsional) | kube-prometheus-stack (Prometheus + Grafana), akses lewat `*.sslip.io` |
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
  - Pengecualian: `setup-cluster/supporting/variables.sh` (dulu `kind/variables.sh`) dan `cloud-dynamics-analysis-venv/config/analysis.env` menimpa HOST_IP, jadi kedua file ini perlu diedit lokal.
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
- [x] D2. (programmer) Matriks inti 3 replikasi: v1 12 Okt 2026 (repo `9c8c686`, arsip `hasil/v1-repo-9c8c686/`); **v2 15 Okt 2026 13.30–15.13 WIB** (repo `a6aa698`, cluster dibuat ulang, dataset utama). Ramp 10→300, burst 30→250:
  - E1 `cpu-bound` constant (baseline)
  - E2 `cpu-bound` ramp 10→300 RPS (mencari titik saturasi; dikalibrasi dari rencana awal 10→200)
  - E3 `cpu-bound` burst 30→250→30 RPS, burst t=180–300 s (dikalibrasi dari rencana awal 10→150)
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
- [x] F2. (pemeriksa) Cek setiap komponen yang diminta Bagian 1 punya bukti (16 Okt 2026: lengkap, kecuali screenshot F3)
- [ ] F3. (pengguna) Screenshot Grafana/Prometheus saat run berjalan
- [ ] F4. (opsional) E4 stateless-api ramp; constant 90/100/110 RPS × lebih banyak replikasi untuk menguji dugaan *metastable* (constant r3)

## Checklist — BAGIAN 2
- [x] G1. (programmer) Skrip `hasil/analisis/bagian2_fenomena.py` → `hasil/analisis/output-bagian2/` (3 grafik + 6 tabel), dari 18 run v1+v2
- [x] G2. (penulis) `hasil/BAGIAN-2-fenomena.md`: fenomena 1 saturasi non-linear + jeda metrik, **fenomena 2 (utama) amplifikasi burst**, fenomena 3 kapasitas overload tidak stabil; 4 pertanyaan soal dijawab per fenomena
- [x] G3. (pengguna) Arah dipilih: **autoscaling proaktif** (16 Okt 2026)

## Checklist — BAGIAN 3
- [x] H1. Draf `hasil/BAGIAN-3-research-problem.md`: problem, RQ + sub-RQ, hipotesis, usulan kontribusi, desain evaluasi, kontribusi yang diharapkan
- [ ] H2. (kelompok) Putuskan: evaluasi dijalankan atau cukup rancangan; KEDA/prometheus-adapter vs skrip sendiri
- [x] H3. Studi literatur + verifikasi semua DOI ke Crossref → `catatan-riset.md`; Bagian 2 & 3 direvisi (16 Okt 2026). Kebaruan dibingkai ulang: pemicu RPS (Nguyen 2020, Knative KPA) dan throttle ratio (Autothrottle, NSDI 24) **sudah ada**; kontribusi = karakterisasi jeda + evaluasi terkontrol
- [ ] H4. (kelompok) Cek kebaruan lanjutan di ACM DL / IEEE Xplore / Google Scholar sebelum presentasi — sebagian dikerjakan 19 Okt (catatan-riset §E); cek manual IEEE/ACM masih perlu
- [x] H5. Perbaikan hasil review (16 Okt 2026): angka & definisi disinkronkan B1–B2–B3; model 2,3·D diganti simulasi `analisis/bagian3_model.py`; uji K1 (burst 2.000 worker, `dataset-uji-k1/`) → B2 §2.5; B3 ditulis ulang (revisi 3)
- [ ] H6. (opsional) Replikasi uji K1 2× lagi bila dipakai sebagai argumen utama di slide
- [ ] F3. (pengguna) Screenshot Grafana — masih terbuka; cluster masih hidup
- [x] G4. (pemeriksa) Review Bagian 1–3 (16 Okt 2026, skor perkiraan 80/100); temuan K1, P1–P9, minor diperbaiki

## Checklist — Eksperimen *bottleneck-aware* (`my-experiment/`)
Topik (20 Okt 2026): *Bottleneck-Aware Kubernetes Autoscaling for Interdependent Microservices under Workload Bursts in Hierarchical Vote Tabulation Systems*. Desain lengkap ada di `my-experiment/DESAIN.md`.
- [x] I0. Folder `my-experiment/` + draf desain (20 Okt 2026)
- [ ] I1. (kelompok) Setujui desain; (dosen) konfirmasi aplikasi buatan sendiri sebagai *system under test* kedua
- [x] I2. Fase 0: namespace `rekap-suara`, PostgreSQL, image, ingress, ServiceMonitor, uji asap (20 Okt). metrics-server ditunda sampai sebelum E4.
- [x] I3. Fase 1: uji kelayakan A1 vs A3 → **GO** (20 Okt; batch 2 pod belum lolos S3, batch 4 pod lolos semua). Lihat `my-experiment/CATATAN-FASE1.md`.
- [ ] I4. Fase 2: rantai lengkap (tps, validasi, agregasi, publik, flusher) + kalibrasi
- [ ] I5. Fase 3: E1–E4 (43 run)
- [ ] I6. Fase 4: analisis; Fase 5: revisi laporan + slide

## Checklist — BAGIAN 4 (presentasi)
- [x] P1. Review kritis sebelum slide → `hasil/REVIEW-KRITIS-SLIDE.md` (2 Nov 2026)
- [x] P2. Deck gaya ITS 21 slide (12 butir inti + 8b, lampiran A–C) → `hasil/Presentasi-Tugas1-Cloud.pptx`; build ulang: `hasil/slide/buat_grafik.py` lalu `buat_deck.py`
- [ ] P3. (pengguna) Isi nama & NRP anggota 2; lampirkan template ITS asli bila ingin logo/footer resmi
- [ ] P4. (pengguna) Screenshot Grafana untuk butir 2 (opsional, masih F3)

## Bagian 3–4 (nanti)
- Bagian 3: peneliti mencari literatur pendukung research problem (autoscaling, burst detection, dsb.).
- Bagian 4: penulis menyusun 12 slide mengikuti struktur soal.

## Keputusan yang sudah diambil (dulu "pertanyaan terbuka")
1. System under test utama `cpu-bound`; `stateless-api` ter-deploy sebagai pembanding (belum dieksperimenkan).
2. Linkerd tidak dipasang; metrik sisi server diganti metrik ingress-nginx.
3. Ramp/burst 10 menit × 3 replikasi × 2 kampanye (v1, v2).
