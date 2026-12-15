# Lingkungan eksperimen Tugas 2 (validasi 15 Desember 2026)

Semua angka di bawah dibaca langsung dari cluster atau host pada 15 Desember 2026 (perintah ada di kolom "Sumber").
Lingkungan ini sama dengan Tugas 1 (kode di `cloud-tugas-1/my-experiment/social/`). Tugas 2 tidak mengubah *deployment* apa pun.

## 1. Host dan cluster

| Komponen | Nilai | Sumber |
|---|---|---|
| CPU host | Intel Core i9-12900K, 24 CPU logis | `/proc/cpuinfo`, `nproc` |
| RAM VM WSL2 | 31,2 GiB (`MemTotal` 32 711 620 kB); tidak ada `.wslconfig` (memakai bawaan WSL2) | `/proc/meminfo` |
| Kernel | `6.18.58.1-microsoft-standard-WSL2` | `uname -r` |
| Docker Engine | 29.8.2 | `docker version` |
| kind | v0.33.0 | `kind version` |
| Kubernetes | server v1.37.0, kubectl v1.37.1 | `kubectl version` |
| Runtime node | containerd 2.3.4, OS node Debian 13 (trixie) | `kubectl get nodes -o wide` |
| Node | `mylab99-control-plane`, `mylab99-worker`, `mylab99-worker2`, `mylab99-worker3`, semuanya *Ready* | idem |
| Kapasitas per node | **24 CPU dan 31,2 GiB per node**, karena keempat node kind adalah container di VM yang sama. Kapasitas ini dilaporkan ulang oleh setiap node, bukan dibagi. Node **tidak terisolasi** satu sama lain: semuanya berebut 24 CPU host yang sama | `kubectl get nodes -o jsonpath=…capacity` |
| Beban latar | namespace lain yang hidup: `cloud-dynamics` (4 pod), `rekap-suara` (6 pod), `monitoring`, `ingress-nginx`. Saat diam, total CPU ±0,4 core (`kubectl top`) | `kubectl get pods -A`, `kubectl top` |

## 2. Aplikasi uji (namespace `social-net`, 28 pod)

| Komponen | Image | Catatan |
|---|---|---|
| 10 service C++ | `social-network-inj:6ecb097` (ID `0bd7dca6272a`) | DeathStarBench commit 6ecb097 + stress-ng + iproute2 |
| `unique-id-service` | `social-network-inj:6ecb097-jam` (ID `a26ad09e0643`) | tambalan jam mundur WSL2 (Tugas 1, PRAREGISTRASI-EKSP4B.md). **Dipakai di semua run Tugas 2**, jadi aplikasi sama dengan Eksp. 4b/4c, bukan Eksp. 1–4 |
| nginx-thrift | `yg397/openresty-thrift:xenial` | berkas Lua dari `social-network-berkas:6ecb097` |
| Jaeger | `jaegertracing/all-in-one:1.57.0` | penyimpanan memori; direstart tiap reset |
| Basis data | `mongo:4.4.6`, `memcached:1.6.7`, `redis:6.2.4` | |
| Generator beban | `wrk2-social:6ecb097-p10` (ID `9c35df5d8e7f`), node `mylab99-worker3`, request 2 / limit 4 core | skrip `compose-post.lua` asli |
| Resource service | request 100m, **limit 1000m** untuk 11 service sasaran (dicek tiap run oleh `run-pasif.sh`) | |

Penempatan pod service berubah setelah setiap reset karena dijadwalkan ulang oleh scheduler. Node pod sasaran dicatat per run di `<id>.meta.json` (kolom `node`), dan seluruh perubahan pod ada di `<id>.pod.csv`.

## 3. Instrumen observasi

| Titik observasi | Konfigurasi | Resolusi efektif |
|---|---|---|
| Jaeger *tracing* | sampler `probabilistic`, `param 0.1`, pada 11 service dan nginx (ConfigMap `*-service`, `nginx-thrift`); `bufferFlushInterval 10` | ±250–300 trace per jendela 15 s pada 200 RPS (diukur: 256–299) |
| Autoscaler/pencatat | jendela 15 s; trace diambil untuk [t−18 s, t−3 s] (tunda Jaeger 3 s) | 15 s |
| *Throttle ratio* | Δ`nr_throttled`/Δ`nr_periods` dari `/sys/fs/cgroup/cpu.stat` container, dibaca dengan `kubectl exec` di akhir setiap jendela | 15 s (periode CFS 100 ms) |
| Prometheus | v3.15.0; `scrape_interval` global 5 s; job kubelet `/metrics/cadvisor` 5 s | **±15 s** untuk metrik cAdvisor. Selang perubahan sampel terukur 12,4–18,8 s karena `honor_timestamps: true` memakai cap waktu *housekeeping* cAdvisor. Karena itu throttle dibaca langsung dari cgroup |
| Kubernetes API | watch pod (`pantau_pod.py`) + event namespace (`<id>.events.jsonl`) | watch: milidetik (waktu terima); event: 1 s |
| wrk2 | `-L` (distribusi latency lengkap), `-D exp`, 4 thread, 10 koneksi pada 200 RPS | per run |

## 4. Validasi (uji asap)

1. `scripts/uji-asap.sh` (Tugas 1) **sebelum reset**: `compose` berhasil, tetapi Jaeger **tidak** mencatat satu pun service aplikasi (`{"data":null}`). Setelah 60 POST tambahan, yang tercatat hanya `jaeger-all-in-one`.
   Dugaan: setelah host/cluster dinyalakan ulang, Jaeger dan service hidup kembali dalam urutan yang tidak terjamin, sehingga *reporter* Jaeger tidak mengirim span. Dugaan ini belum diuji lebih jauh.
2. Saat itu pod `compose-post-service` juga ber-**limit 2 core** di status container, padahal spec Deployment 1 core. Ini sisa *in-place resize* dari run Tugas 1 terakhir (kebijakan beraksi lalu run berakhir sebelum turun). Inilah alasan prosedur Tugas 2 selalu diawali reset dan cek kesehatan.
3. Setelah `scripts/reset-social.sh` (41,5 s): semua limit kembali 1 core dan tidak ada HPA. Setelah ±140 POST, Jaeger mencatat ke-13 service (11 service, nginx-web-server, jaeger). Catatan: `uji-asap.sh` hanya menunggu 3 s dan mengirim 1 POST (peluang tersampel 0,1). Akibatnya ia bisa memberi negatif palsu, jadi uji asap Tugas 2 memakai ≥100 POST.
4. `uji_fitur_plus.py` di bawah beban 200 RPS selama 50 s: 701 trace, 11 service; semua nilai `jejak_sn.fitur()` **identik** dengan `fitur_plus()`, dan CI = p99_dicp/p50_dicp untuk semua service → `LULUS`.
5. Run pendek `run-pasif.sh media:cpu:2@60` (15/30/15 s): semua berkas terbentuk, `sehat=ok`, stress-ng terverifikasi berjalan di pod (`cek=stress-ng=3`, yaitu 1 induk + 2 worker), restart 0, kode wrk2 0.
