# Kode eksperimen Tugas 2 (observasi pasif sinyal lokalisasi)

Kode di folder ini adalah **turunan** kode Tugas 1 (`../../../cloud-tugas-1/my-experiment/social/`). Kode Tugas 1 tidak diubah; folder ini hanya mengimpor modul dan memanggil skripnya. Rancangan, hipotesis, dan aturan analisis eksperimen utama ada di `PRAREGISTRASI-T2.md`.

| Berkas | Fungsi |
|---|---|
| `autoscaler_pasif.py` | Pencatat per jendela 15 s **tanpa aksi**. Mencatat semua sinyal Tugas 1 (RI, CI, p99 *self-time*, porsi CP, *throttle ratio*) dan kolom baru: pilihan kontrafaktual tiap kebijakan, p50/p99 di-CP (komponen CI), p50 *self-time*, batas jendela Jaeger, status pod/limit sebenarnya, loadavg, dan (v3) jam monoton |
| `pantau_pod.py` | *Watch* pod Kubernetes dengan cap waktu ms (perubahan fase, limit spec/status, restart, penghapusan) + jam monoton |
| `injeksi-t2.sh` | `scripts/injeksi.sh` Tugas 1 + cap waktu ms per pod + jenis `nol` (tanpa gangguan) + jam monoton + validasi intensitas |
| `run-pasif.sh` | Satu run: reset → *warm-up* → cek kesehatan → beban + gangguan → event K8s + `meta.json` |
| `rancangan_utama.py` | **Eksperimen utama:** daftar 250 run dalam blok replikasi teracak (seed tetap) + daftar run pengganti |
| `run-utama.sh` | **Eksperimen utama:** menjalankan daftar run (resume, cek git, sampling, Jaeger 1 core, O7) |
| `analisis_utama.py` | **Eksperimen utama:** analisis pra-registrasi (§4, §6, §7 `PRAREGISTRASI-T2.md`) |
| `jaeger_buang.py` | Porsi *span* yang dibuang collector Jaeger pada jendela injeksi (aturan O7a) |
| `run-pilot.sh`, `ringkas_pilot.py` | Pilot: urutan acak + ringkasan per run (eksploratif) |
| `prom_ekspor.py` | Ekspor deret Prometheus per run (CPU, throttle, limit per container) |
| `set-sampling.sh`, `run-sampling.sh` | Ubah rasio *sampling* Jaeger; driver pilot dengan pemulihan otomatis ke 0,1 |
| `subsampel_ci.py` | CI penuh vs sub-sampel acak dari trace mentah satu run (efek jumlah sampel) |
| `uji_fitur_plus.py` | Tes langsung (butuh Jaeger): nilai lama identik dengan `jejak_sn.fitur()`, CI = p99_dicp/p50_dicp |
| `uji_monoton.py` | Tes luring v3 vs v2 (`uji/acuan-v2/`): kolom lama identik, kolom monoton ada dan naik; `--folder` untuk data nyata |
| `uji_analisis.py` | Tes unit statistik `analisis_utama.py` (MLE vs scipy, separasi, isotonik, aturan keputusan, bootstrap) |
| `uji/` | Salinan v2 sebelum perubahan (acuan regresi) dan *fixture* 6 jendela trace Jaeger nyata |
| `LINGKUNGAN.md`, `PILOT.md`, `PRAREGISTRASI-T2.md` | Validasi lingkungan, laporan pilot, pra-registrasi |

## Cara menjalankan eksperimen utama

Semua perintah dari folder ini. `env-social.sh` membutuhkan `SOCIAL` yang sudah di-*export* (bentuk `SOCIAL=… . ./env-social.sh` tidak meninggalkan `SOCIAL` di shell).

```sh
cd tugas/cloud-tugas-2/hasil/eksperimen
export SOCIAL=$PWD/../../../cloud-tugas-1/my-experiment/social; . $SOCIAL/env-social.sh; export URL_JAEGER

# 0. Tes (sebelum commit/penguncian)
python3 -I uji_monoton.py                    # luring, ±20 s
uv run --offline --no-project --python 3.12.9 --with pandas==2.3.3 --with numpy==2.5.5 --with scipy==1.18.1 \
    python -I uji_analisis.py

# 1. Rancangan (deterministik; sha256 CSV dicatat di rancangan-utama.txt)
python3 -I rancangan_utama.py --seed 20261216 --keluaran rancangan-utama

# 2. Commit kode + PRAREGISTRASI-T2.md + rancangan-utama.csv dahulu: run-utama.sh MENOLAK berjalan bila ada
#    berkas belum di-commit di folder ini (results/ dikecualikan), kecuali IZINKAN_DIRTY=1 (hanya untuk uji).
OUT=results/utama-t2-$(date -u +%Y%m%dT%H%M%SZ)
sh run-utama.sh rancangan-utama.csv $OUT     # ±29 jam; bila terhenti, jalankan ulang perintah yang sama (resume)

# 3. Analisis (juga bisa dijalankan sebagian di tengah eksperimen; label otomatis EKSPLORATIF bila < 8 replikasi)
uv run --offline --no-project --python 3.12.9 --with pandas==2.3.3 --with numpy==2.5.5 \
    python -I analisis_utama.py $OUT --keluaran $OUT/analisis

# 4. Run pengganti (§5.4): sekali, untuk run yang dikecualikan pada blok lengkap, lalu analisis ulang
python3 -I rancangan_utama.py --pengganti $OUT $OUT/analisis/pengecualian.csv
sh run-utama.sh $OUT/pengganti.csv $OUT
```

Uji asap satu run (bukan data): `IZINKAN_DIRTY=1 PILIH='^b01-media-cpu-2-s100$' MAKS_RUN=1 sh run-utama.sh rancangan-utama.csv results/uji-t2-<UTC>`.

**Versi paket analisis (dipakai dan diuji 15 Des 2026):** Python 3.12.9 (dipilih `uv`), pandas 2.3.3, numpy 2.5.5; scipy 1.18.1 hanya untuk `uji_analisis.py`. Semua diambil dari *cache* `uv` (`--offline`), karena PyPI tidak terjangkau dari host. statsmodels tidak tersedia secara luring, jadi regresi logistik MLE ditulis langsung dengan numpy (Newton-Raphson) dan diverifikasi terhadap `scipy.optimize` (selisih koefisien < 1e-4). Skrip instrumen (`*.sh`, `autoscaler_pasif.py`, `rancangan_utama.py`, `jaeger_buang.py`) hanya memakai pustaka standar Python 3 sistem (3.14.4).

### Apa yang dilakukan `run-utama.sh`
- Parameter tetap: RPS = 200, SESUDAH = 120, SLO_MS = 12,35, CI_MIN = 4,0, THR_MIN = 0,5 (SEBELUM = 45, LAMA = 120 dari `run-pasif.sh`).
- Sesi pertama menyalin `rancangan.csv`, `rancangan.txt`, dan `urutan.txt` ke folder hasil, lalu menulis `rancangan.json` (sha256 rancangan, seed, commit git, jumlah berkas *dirty*, parameter, host). Setiap sesi (termasuk *resume*) menambah satu baris ke `sesi.jsonl`. Sesi lanjutan ditolak bila sha256 rancangan berbeda.
- *Resume:* run yang lengkap (ada di `run.csv` + `meta.json` + `autoscaler.csv`) dilewati. Run yang tercatat di `run.csv` tidak pernah diulang otomatis (aturan O6: run yang dikecualikan tidak diganti, kecuali lewat daftar pengganti §5.4).
- *Sampling* Jaeger diganti hanya bila run berikutnya butuh nilai lain (52 pergantian di rancangan ini, ±2,3 s per pergantian). *Sampling* **selalu** dikembalikan ke 0,1 lewat `trap`. Bila dihentikan (Ctrl-C/TERM), proses sisa dibunuh dan Social Network di-reset.
- Sebelum setiap run, limit CPU Jaeger dicek (harus 1 core). Berhenti bila 2 run berturut-turut gagal dijalankan.
- `meta.json` setiap run mendapat blok `"utama"`: `id_run`, `urutan`, `blok`, `urutan_blok`, `eksperimen`, `sel`, `sampling_rencana`, `seed`, `rancangan_sha256`, `git_commit`, `git_dirty_berkas`, `izinkan_dirty`. Porsi *span* Jaeger yang dibuang pada jendela injeksi ditulis ke `log.txt` setiap run.

### Rancangan (`rancangan_utama.py`)
19 sel (E-U 6 × n 20; E-B1 6, E-B2 4, E-S 3 × n 10). Blok 1–10 memuat semua 19 sel, sedangkan blok 11–20 hanya memuat 6 sel E-U. Urutan dalam blok r = `random.Random(f"{seed}:{r}").shuffle(...)`; seed string di-*hash* SHA-512 oleh Python, sehingga urutan stabil antar-versi. Total **250 run × 421 s ≈ 29,2 jam** (blok 1–10: 190 run ≈ 22,2 jam).

Urutan dalam blok diacak **penuh**, tidak dikelompokkan per *sampling*. Alasannya:
- mengelompokkan sel E-S akan mencampur lengan *sampling* dengan posisi dalam blok;
- biaya pergantian sangat kecil (ConfigMap ditulis ulang dan berlaku saat reset, yang memang dilakukan setiap run).

### Analisis (`analisis_utama.py`)
Implementasi §4, §6, dan §7 pra-registrasi:
- **Agregasi ke tingkat run:** median 7 jendela injeksi untuk besaran kontinu; proporsi k/7 untuk akurasi, laju diam, dan porsi lolos CI.
- **CI:** CI = 0 diperlakukan sebagai NA. CI tingkat run baru dihitung bila ≥ 3 jendela terdefinisi.
- **Pengecualian:** O6 → O6b → O7 dengan alasan pertama dicatat.
- **IK:** *bootstrap* persentil tingkat run, B = 10 000, resampel di dalam sel/level. Generator per estimand dibuat dari `[seed, CRC32(nama)]`, sehingga hasilnya tidak bergantung pada urutan perhitungan.
- **Analisis lintas blok:** hanya memakai replikasi 1–10.
- ***Boundary*:** regresi logit MLE terhadap core (`nol` = 0). Bila ada separasi atau MLE tidak konvergen, dipakai cadangan isotonik (PAVA) + interpolasi. Bila > 5% x50 *bootstrap* di luar rentang level, hasil dilaporkan sebagai rentang level.
- **Varian:** utama, sensitivitas tanpa O6b/O7, dan sensitivitas *boundary* dengan semua replikasi.

Keluaran di `--keluaran`:
- `keputusan.txt` (ringkasan putusan semua varian) dan `hipotesis.csv` (tiap kriteria + putusan);
- `pengecualian.csv` dan `run_tingkat.csv`;
- `rq1_akurasi.csv`, `rq1_sinyal.csv`, `rq2_sampling.csv`, `boundary_level.csv`, `boundary_x50.csv`, `rq3_latensi.csv`, `rq3_latensi_urutan.csv`;
- `versi.txt`;
- subfolder `sensitivitas_*`.

## Jam monoton (instrumen v3, 15 Des 2026)

Jam dinding WSL2 pernah melompat mundur ±0,17 s (`PILOT.md` §7 butir 3). Karena itu, setiap cap waktu Unix kini didampingi jam monoton **CLOCK_BOOTTIME** dalam detik. Jam ini sama dengan `/proc/uptime` dan tidak pernah melompat. Di Python dibaca dengan `time.clock_gettime(time.CLOCK_BOOTTIME)`; di skrip sh dengan helper `mono()` (Python, resolusi 1 ms).

Semua kolom monoton **aditif** dan diletakkan di akhir. Nilai serta urutan kolom lama tidak berubah; ini dibuktikan oleh `uji_monoton.py`.

| Berkas | Kolom/kunci baru |
|---|---|
| `<id>.autoscaler.csv` | `bangun_unix`, `bangun_mono` (saat pencatat bangun = akhir jendela cgroup), `selisih_unix_mono` (berubah = jam dinding melompat), `jendela_mulai_mono`, `jendela_akhir_mono` (batas jendela trace dipetakan ke jam monoton), `t_mono` (pasangan `t_unix`) |
| `<id>.autoscaler.csv.konfig.json` | `mulai_unix`, `mulai_mono` |
| `<id>.pod.csv` | `t_mono` |
| `injeksi.csv` | `mulai_mono`, `selesai_mono` |
| `injeksi_pod.csv` | `t_kirim_mono` (t0 pra-registrasi §6.1 = `t_kirim_unix`/`t_kirim_mono` pertama run itu) |
| `<id>.meta.json` | `mono.{t_reset, t_warm, t0, t_wrk_mulai, t_inj, t_inj_selesai, t_wrk_selesai, t1}`; cap Unix baru `t_wrk_mulai`, `t_inj_selesai`, `t_wrk_selesai`; `jaeger_limit_cpu`; blok `utama` |
| `<id>.jaeger-metrik-{t0,inj,injselesai}.txt` | snapshot penghitung Jaeger; baris pertama `# t_unix=… t_mono=…` |

Catatan penamaan: kunci `t0` di `meta.json` adalah **mulai beban** (warisan v1). Ini berbeda dari t0 pra-registrasi, yaitu kirim injeksi pertama di `injeksi_pod.csv`.

**Pergeseran jendela θ vs trace (dikonfirmasi dari kode).** Pada baris jendela yang pencatatnya bangun pada waktu T (`bangun_unix`/`bangun_mono`):
- trace diambil untuk **[T − 18 s, T − 3 s]** (`jendela_mulai_unix`, `jendela_akhir_unix`; tunda Jaeger 3 s, warisan Tugas 1);
- `cpu.stat` dibaca pada T dan dibandingkan dengan bacaan pada T − 15 s, sehingga θ mencakup **[T − 15 s, T]**. Batas sebenarnya sedikit lebih lambat karena 11 `kubectl exec` paralel butuh ±0,3–1 s.

Jadi jendela θ tertinggal 3 s di belakang jendela trace pada baris yang sama. Pada estimand jeda (§4.3 butir 5), akhir jendela θ = `bangun_mono`, sedangkan akhir jendela trace = `jendela_akhir_mono`.

## Aturan O7a: *span* Jaeger yang dibuang
`run-pasif.sh` v3 mengambil snapshot penghitung Jaeger (kumulatif sejak Jaeger direstart oleh reset) saat mulai beban, mulai injeksi, selesai injeksi, dan akhir run. `jaeger_buang.py` menghitung porsi dibuang dengan rumus Δ`jaeger_collector_spans_dropped_total` / Δ`jaeger_collector_spans_received_total` antara snapshot `inj` dan `injselesai` (basis `jendela_injeksi`). Run lama tanpa snapshot berderet memakai snapshot akhir (basis `seluruh_run`). Basis yang dipakai dilaporkan di `pengecualian.csv`.

Snapshot `injselesai` diambil sesaat setelah injeksi berakhir. *Span* dari permintaan di akhir jendela injeksi yang dikirim beberapa detik kemudian dapat masuk ke selisih berikutnya, sehingga angkanya adalah pendekatan.

## Berkas per run (`results/<folder>/`)
- **Per run:** `<id>.autoscaler.csv` (+ `.konfig.json`, `.trace.csv.gz`), `<id>.wrk.txt`, `<id>.prom.csv`, `<id>.vmstat.txt`, `<id>.jaeger-metrik*.txt`, `<id>.pod.csv`, `<id>.events.jsonl`, `<id>.meta.json`.
- **Bersama:** `run.csv`, `injeksi.csv`, `injeksi_pod.csv`, `log.txt`.
- **Eksperimen utama:** `rancangan.csv`, `rancangan.txt`, `rancangan.json`, `urutan.txt`, `sesi.jsonl`.
- **Pilot:** `urutan.txt`, `setelan.txt`.

## Kompleksitas
- **Pencatatan per jendela:** O(T·S), dengan T trace (±300) × S *span* (±30 per trace), ditambah 12 panggilan `kubectl` paralel. Satu jendela selesai < 2 s.
- **Analisis:** O(B·n) per estimand untuk *bootstrap* median/rerata (tervektor numpy). Model *boundary* memakai Newton tervektor atas B replikasi dengan 8 level, sedangkan cadangan isotonik O(B·L). Seluruh analisis pilot (19 run, B = 10 000, tiga varian) selesai < 2 s.
