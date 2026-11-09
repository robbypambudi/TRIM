# my-experiment: eksperimen *bottleneck-aware autoscaling* (rekap suara)

Folder ini menampung **semua** eksperimen untuk topik:

> *Bottleneck-Aware Kubernetes Autoscaling for Interdependent Microservices under Workload Bursts in Hierarchical Vote Tabulation Systems*

**Pembaruan (9 Nov 2026):** studi kasus diganti ke DeathStarBench Hotel Reservation dengan FIRM (Qiu et al., 2020) sebagai referensi utama; lihat `DESAIN-FIRM-hotel.md`. Bagian di bawah adalah riwayat studi kasus rekap suara.

**Status (20 Okt 2026):** Fase 0 (setup) selesai. Fase 1 (uji kelayakan A1 vs A3) selesai dengan keputusan **GO**; hasilnya ada di `CATATAN-FASE1.md`. Desain lengkap ada di `DESAIN.md`.

## Aturan folder

- Semua artefak baru disimpan di sini: aplikasi, manifest, skenario, skrip, hasil run, dan analisis. Strukturnya ada di `DESAIN.md` §3.
- Instrumen repo `../cloud2023/` (kind, Prometheus, `loadgen.py`, `collect.py`) dipakai apa adanya dan tidak diubah.
- Semua eksperimen hanya dijalankan di cluster lokal `mylab99`, di namespace `rekap-suara`.

## Cara menjalankan

Semua perintah dijalankan dari folder `my-experiment/`. Skrip sudah mengatur `KUBECONFIG`, `PATH` (kind/kubectl dari repo), dan URL lewat `env.sh`.

```sh
sh scripts/setup.sh                                   # Fase 0: postgres + skema, image, agregasi + flusher, ingress, ServiceMonitor
sh scripts/jalankan.sh scenarios/asap.env A1          # uji asap pipeline (30 RPS, 30 detik)
sh scripts/fase1.sh scenarios/f1-ramp-4pod.env       # Fase 1: ramp A1/A3 × 2 ulangan, urutan ABBA (±40 menit)
uv run --with pandas==2.3.3 --with matplotlib==3.11.2 \
  python analisis/go_nogo.py -o output-fase1-4pod results/f1-ramp-4pod-*   # syarat go/no-go
```

Perintah lain:
- `sh scripts/atur-mode.sh A1|A2|A3`: mengosongkan tabel lalu mengganti mode.
- `sh scripts/kumpulkan.sh results/<id-run>`: menarik ulang metrik sebuah run.
- Shell interaktif: `ME=$(pwd) . ./env.sh`, lalu misalnya `psql_rekap -f - < db/cek-total.sql`.

Setiap run disimpan di `results/<skenario>-<mode>-<waktu>-r<ulangan>/`, dengan format yang sama dengan repo (`workload.csv`, `measurement-window.env`, `metadata.json`, `metrics/`, `combined.csv`) ditambah `cek-total.txt` dan `pods-awal.txt`/`pods-akhir.txt`.

Catatan: PostgreSQL memakai `emptyDir`. Bila pod postgres dibuat ulang, jalankan `setup.sh` lagi.
