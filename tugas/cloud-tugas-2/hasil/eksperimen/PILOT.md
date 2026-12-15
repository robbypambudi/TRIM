# Pilot Tugas 2: observasi pasif sinyal lokalisasi (RENCANA 3.3 + 4.2)

> **Status: EKSPLORATIF.** Dijalankan 15 Desember 2026, 00:37–02:38 UTC, total 19 run. Angka di sini dipakai untuk merancang dan menetapkan n eksperimen utama. Angka ini **bukan** bukti konfirmatori, dan sebagian besar sel hanya n = 1–3.
> Data mentah:
> - `results/pilot-t2-20261215T003727Z/`: 13 run (grid intensitas)
> - `results/pilot-t2-sampling-20261215T015554Z/`: 6 run (faktor sampling Jaeger)
>
> Ringkasan otomatis ada di `ringkasan.csv` dan `jendela_sasaran.csv` pada setiap folder. Validasi lingkungan ada di `LINGKUNGAN.md`.

## 1. Pemahaman instrumen Tugas 1 (jawaban langkah 2)

- **Kebijakan `statis` sudah mencatat semua sinyal** per service per jendela 15 s: RI, CI, p99 *self-time* "all" (`_p99_ms`), p99 *self-time* CP (`_p99_cp_ms`), porsi_cp, dan *throttle ratio* (`_thr`, sejak Eksp. 3).
  - Semua mode menjalankan `autoscaler.py` yang sama; `statis` hanya tidak beraksi.
  - Definisi: RI = PCC(waktu-sendiri service di CP, T_CP); CI = p99/p50 waktu-sendiri **hanya pada trace saat service berada di CP**; *throttle* = Δnr_throttled/Δnr_periods dari `cpu.stat` cgroup, dibaca dengan `kubectl exec` tepat di akhir jendela.
- **Yang tidak tercatat di Tugas 1:**
  1. pilihan kontrafaktual tiap kebijakan (kolom `terpilih` kosong pada `statis`);
  2. pembilang/penyebut CI (p50, p99 di-CP) dan jumlah sampelnya;
  3. batas jendela Jaeger yang presisi (hanya `t_unix` saat baris ditulis);
  4. status limit/pod sebenarnya;
  5. trace mentah, event Kubernetes, t0 injeksi presisi ms, beban host, dan deret Prometheus.
- Karena itu dibuat **mode observasi-pasif** di folder ini. Kode Tugas 1 tidak diubah; modulnya diimpor apa adanya, sehingga definisi sinyal dan aturan `pilih()` identik.

## 2. Perubahan kode (ringkas)

| Berkas baru | Isi (vs Tugas 1) |
|---|---|
| `autoscaler_pasif.py` (199 baris) | Mengimpor `autoscaler.py` + `jejak_sn.py` Tugas 1. Tidak pernah memanggil `set_limit`. Kolom lama tetap (kompatibel), ditambah: `jendela_mulai/akhir_unix`, `p50_cp_ms`, `p90_cp_ms`, `picu`, `kf_{naif,lokalisasi,throttle,trim,ri_saja}`, `kf_ci_lolos`, `<s>_{n_dicp,p50_dicp_ms,p99_dicp_ms,p50_ms,n,ci_all}`, `<s>_{pod,limit_status_m,restart}`, `loadavg1`, `galat`, serta berkas `<id>.autoscaler.trace.csv.gz` (satu baris per trace: T_CP, cp/all tiap service) |
| `injeksi-t2.sh` | Logika injeksi sama. Ditambah cap waktu ms per pod (`injeksi_pod.csv`) dan jenis `nol` (tanpa gangguan); jenis `beban` dibuang |
| `run-pasif.sh` | Turunan `run-satu.sh` (reset → warm-up 60 s @50 RPS → jeda 20 s → beban 200 RPS; 45 s + 120 s injeksi + SESUDAH). Ditambah: penolakan bila ada autoscaler/injeksi lain, cek kesehatan (HPA, limit 1000m, pod Running), verifikasi gangguan aktif 10 s setelah mulai (`cek`), `pantau_pod.py`, `vmstat 1`, `prom_ekspor.py`, snapshot metrik Jaeger, event K8s, dan `<id>.meta.json` |
| `pantau_pod.py`, `prom_ekspor.py` | *Watch* pod (ms); ekspor `query_range` CPU/throttle/limit per container |
| `run-pilot.sh`, `run-sampling.sh`, `set-sampling.sh` | Urutan acak + *resume*; faktor sampling Jaeger dengan pemulihan otomatis ke 0,1 (`trap`) |
| `ringkas_pilot.py`, `subsampel_ci.py`, `uji_fitur_plus.py` | Ringkasan per run; CI penuh vs sub-sampel dari trace mentah; tes kesetaraan instrumen |

**Versi instrumen di pilot (perlu diperhatikan saat analisis):**
- 3 run pertama (`media-cpu-2at60--1/--2`, `media-cpu-1at50--1`) memakai v1 (tanpa `_n`, `_ci_all`, trace mentah).
- v2 dipasang secara atomik pukul 00:56:35Z. Sejak `media-cpu-2--2` ada trace mentah; sejak run berikutnya ada prom/vmstat.
- Snapshot metrik Jaeger ada sejak `nol-s010--1`.
- Kolom yang ditambahkan hanya bersifat aditif; nilai lama tidak berubah.

**Tes:**
- `uji_fitur_plus.py` (701 trace live): semua nilai `jejak_sn.fitur()` identik, dan CI = p99_dicp/p50_dicp → `LULUS`.
- v1 vs v2 pada trace live: `beda []`.

## 3. Parameter intensitas gangguan (jawaban langkah 3)

`injeksi.sh` menjalankan `stress-ng --cpu N [--cpu-load L] --timeout <sisa>s` **di dalam container** sasaran (berbagi kuota CFS limit 1000m dengan service). Intensitas `N@L` = N worker × L% ≈ N·L/100 core permintaan tambahan. Gangguan jaringan menggunakan `tc qdisc … netem delay <ms>` pada eth0 pod sasaran. Grid yang dipakai di pilot, dalam core permintaan stress: 1@50 = 0,5; 1 = 1,0; 2@60 = 1,2; 2@80 = 1,6; 2 = 2,0; 4 = 4,0. Verifikasi di pod: jumlah proses stress-ng = N + 1 (induk) di semua run (`cek` = 2/3/5).

## 4. Perintah reproduksi

```sh
cd tugas/cloud-tugas-2/hasil/eksperimen
OUT=results/pilot-t2-<UTC>; mkdir -p $OUT
SKENARIO="media:cpu:1@50 media:cpu:1 media:cpu:2@60 media:cpu:2@60#2 media:cpu:2@80 media:cpu:2 media:cpu:2#2 media:cpu:4 \
 text:cpu:2@60 text:cpu:2 text:net:5 user-mention:cpu:2 nol" SEED=20261215 RPS=200 SLO_MS=12.35 CI_MIN=4.0 THR_MIN=0.5 \
 sh run-pilot.sh $OUT >> $OUT/log.txt 2>&1
OUT2=results/pilot-t2-sampling-<UTC>; mkdir -p $OUT2
DAFTAR="1.0|nol|nol-s100--1 0.1|nol|nol-s010--1 1.0|media:cpu:2|media-cpu-2-s100--1 0.1|media:cpu:2|media-cpu-2-s010--1 \
 1.0|user:cpu:2|user-cpu-2-s100--1 0.1|user:cpu:2|user-cpu-2-s010--1" SESUDAH=120 sh run-sampling.sh $OUT2 >> $OUT2/log.txt 2>&1
python3 -I ringkas_pilot.py $OUT ../../../cloud-tugas-1/my-experiment/social/results/utama-20261111T014430Z
python3 -I ringkas_pilot.py $OUT2
python3 -I subsampel_ci.py $OUT2 media-cpu-2-s100--1 0.1 200
```

## 5. Hasil per run

Nilai = **median service sasaran pada 7 jendela injeksi** (jendela yang seluruhnya di dalam injeksi). Keterangan kolom:
- p99 self = p99 waktu-sendiri "all".
- p50 all / p50 di-CP = p50 waktu-sendiri pada semua span / hanya saat di CP, ditulis pra→inj.
- p99 CP = p99 T_CP trace, ditulis pra (3 jendela pertama)→inj.
- kf = porsi jendela injeksi saat aturan kontrafaktual memilih sasaran, ditulis lokalisasi (FIRM) / naif / RI saja / TRIM.
- Untuk run `nol`, acuan adalah text-service.
- Durasi = reset s.d. selesai.

**Blok A: grid intensitas (sampling 0,1, SESUDAH 60 s)**

| Run | Skenario | CI | CI≥4 (porsi jendela) | RI | throttle | p99 self (ms) | p50 all pra→inj (ms) | p50 di-CP inj (ms) | n di-CP/jendela | p99 CP pra→inj (ms) | wrk p99 (ms) | kf lok/naif/RI/trim | durasi (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| media-cpu-1at50--1 | media:cpu:1@50 | 0 (tak di CP) | 0,00 | 0,00 | 0,05 | 0,44 | 0,19→0,20 | 0,21 | 0 | 11,86→8,83 | 10,85 | 0/0/0/0 | 348 |
| media-cpu-1--1 | media:cpu:1 | 0 (tak di CP) | 0,00 | 0,00 | **0,52** | 0,39 | 0,15→0,16 | 2,70 | 0 | 6,31→8,41 | 9,63 | 0/0/0/0 | 349 |
| media-cpu-2at60--1 | media:cpu:2@60 | 2,68 | 0,43 | 0,27 | 0,76 | 1,11 | 0,15→0,17 | 4,03 | 2 | 9,74→9,56 | 11,82 | 0,43/0,29/0,14/0,14 | 349 |
| media-cpu-2at60--2 | media:cpu:2@60 | 1,36 | 0,00 | 0,61 | 0,74 | 1,49 | 0,21→0,18 | 5,33 | 2 | 9,10→7,86 | 10,64 | 0/0,71/0,14/0,14 | 349 |
| media-cpu-2at80--1 | media:cpu:2@80 | 2,01 | 0,14 | 0,88 | 0,89 | 6,96 | 0,15→0,16 | 14,61 | 4 | 8,85→**14,99** | 15,92 | 0,14/0,71/1/1 | 351 |
| media-cpu-2--1 | media:cpu:2 | 2,25 | 0,14 | 0,94 | 1,00 | 23,44 | 0,15→0,16 | 17,99 | 9 | 8,99→26,96 | 29,07 | 0,14/1/1/1 | 349 |
| media-cpu-2--2 | media:cpu:2 | 3,07 | 0,43 | 0,94 | 1,00 | 18,99 | 0,16→0,16 | 13,90 | 6 | 7,03→25,36 | 28,33 | 0,43/1/1/1 | 349 |
| media-cpu-4--1 | media:cpu:4 | 2,67 | 0,00 | 0,99 | 1,00 | 62,63 | 0,15→0,17 | 28,90 | 18 | 8,02→65,38 | 61,57 | 0/1/1/1 | 348 |
| text-cpu-2at60--1 | text:cpu:2@60 | 74,4 | 1,00 | 0,78 | 0,81 | 31,84 | 0,37→0,42 | 0,44 | 230 | 8,83→39,42 | 38,72 | 1/1/1/1 | 349 |
| text-cpu-2--1 | text:cpu:2 | 111,4 | 1,00 | 0,74 | 1,00 | 49,86 | 0,34→0,44 | 0,48 | 237 | 6,79→59,66 | 58,56 | 1/0,86/1/1 | 349 |
| text-net-5--1 | text:net:5 | 1,16 | 0,00 | 0,47 | 0,00 | 5,86 | 0,35→5,40 | 5,42 | 244 | 8,96→19,90 | 40,96 | 0/0,29/0/0 | 348 |
| user-mention-cpu-2--1 | user-mention:cpu:2 | 155,1 | 1,00 | 0,31 | 1,00 | 32,72 | 0,18→0,21 | 0,21 | 225 | 5,96→59,54 | 57,47 | 0,86/1/0,71/0,71 | 347 |
| nol--1 | nol (acuan text) | 2,16 | 0,14 | 0,74 | 0,00 | 0,76 | 0,36→0,36 | 0,39 | 249 | 6,97→6,52 | 9,08 | – | 349 |

**Blok B: faktor sampling Jaeger (SESUDAH 120 s; urutan 1,0/0,1 berselang-seling)**

| Run | Skenario | sampling | n trace/jendela | n di-CP sasaran | CI (di-CP) | CI semua span pra→inj | RI | throttle | p50 di-CP inj (ms) | p99 CP pra→inj (ms) | wrk p99 (ms) | kf lok/naif/RI/trim | durasi (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| nol-s010--1 | nol | 0,1 | 245 | 234 | 2,20 | 2,76→2,27 | 0,60 | 0 | 0,39 | 8,25→7,21 | 9,45 | – | 409 |
| nol-s100--1 | nol | 1,0 | 2939 | 2938 | 2,20 | 2,17→2,20 | 0,69 | 0 | 0,40 | 6,94→7,54 | 10,53 | – | 410 |
| media-cpu-2-s010--1 | media:cpu:2 | 0,1 | 245 | 6 | 2,63 | 1,90→103,8 | 0,92 | 1,00 | 12,04 | 7,67→24,25 | 18,83 | 0,14/1/1/1 | 409 |
| media-cpu-2-s100--1 | media:cpu:2 | 1,0 | 2944 | **106** | **2,49** | 2,35→147,4 | 0,97 | 1,00 | 19,33 | 8,09→31,51 | 28,90 | 0/1/1/1 | 412 |
| user-cpu-2-s010--1 | user:cpu:2 | 0,1 | 246 | 6 | 2,05 | 2,16→67,7 | 0,87 | 1,00 | 10,02 | 5,87→15,59 | 13,62 | 0/1/1/1 | 409 |
| user-cpu-2-s100--1 | user:cpu:2 | 1,0 | 2973 | **98** | **3,00** | 2,41→117,2 | 0,96 | 1,00 | 14,36 | 7,36→25,65 | 21,25 | 0/1/1/1 | 411 |

**Kelengkapan log:**
- 19/19 run: kode wrk2 0, restart 0, `sehat=ok`, gangguan terverifikasi aktif.
- 15 jendela/run (19 dengan SESUDAH 120); 7 jendela injeksi dan 3 jendela pra di setiap run.
- `galat` Jaeger 0; n_trace minimum 162/jendela (sampling 0,1) dan 2371 (sampling 1,0).
- `pod.csv` 27 baris/run; event K8s 163–183/run; `*.err` kosong.
- O6b (median p99 CP tiga jendela pertama > 12,35 ms) tidak terpicu: maksimum 11,86 ms.

## 6. Pengamatan *boundary* dan mekanisme (eksploratif)

1. **CI ala FIRM pada media tidak melintasi 4,0 pada intensitas mana pun** (0,5–4,0 core; median per run 1,4–3,1; porsi jendela CI≥4 hanya 0–0,43).
   - Sementara itu, sinyal lain melintasi batasnya secara monoton seiring intensitas:
     - *throttle*: 0,05 → **0,52 (1 worker)** → 0,75 → 0,89 → 1,00;
     - RI: 0 → 0,27/0,61 → 0,88 → 0,94 → 0,99;
     - p99 CP melewati SLO di antara 1,2 dan 1,6 core (9,6 → 15,0 ms);
     - n di-CP: 0 → 2 → 4 → 6–9 → 18.
   - Urutan *boundary* yang teramati: *throttle* ≥ 0,5 (1,0 core) **mendahului** pelanggaran SLO (1,6 core).
   - Pada 1 worker penuh, *throttle* = 0,52 walaupun p99 tidak terpengaruh. Ini bertentangan dengan catatan Tugas 1 di `injeksi.sh` ("1 worker penuh tidak memicu throttling"). Perlu diulang.
2. **Text (berurutan) sudah jauh di atas ambang pada intensitas terendah yang diuji** (CI 74 pada 1,2 core; 111 pada 2,0), sedangkan pada `nol` CI text 2,16 (1 dari 7 jendela ≥ 4, yaitu positif palsu). Jadi *boundary* text ada di bawah 1,2 core, dan grid text harus diperluas ke bawah.
3. **Mekanisme CI rendah pada service paralel (media, user): yang didukung adalah efek seleksi CP, bukan "p50 ikut naik", dan bukan semata sampel kecil.**
   - (a) p50 waktu-sendiri **semua span** media hampir tidak berubah (0,15 → 0,16–0,21 ms), sedangkan p99-nya naik ratusan kali. Akibatnya CI semua span = 43 (1,6 core), 104–147 (2,0), dan 368 (4,0), jauh di atas 4.
   - (b) "p50 ikut naik" hanya terjadi **di dalam subset trace saat media berada di CP** (p50 di-CP 0,2 → 12–29 ms). Subset ini hanya berisi trace yang media-nya lambat, karena media hanya menjadi CP saat ia lambat (porsi_cp ±3–4%).
   - (c) Menaikkan sampling 0,1 → 1,0 menaikkan n di-CP dari 6 menjadi ±100/jendela (p99 tidak lagi = maksimum). Namun CI tetap 2,49 (media) dan 3,00 (user).
   - (d) Sub-sampel *offline* 10% dari trace run 1,0 yang **sama** (`*.subsampel.txt`, B = 200): median CI 2,1–2,9 vs penuh 2,2–3,6. Sampel kecil hanya menambah sebaran (P10–P90 ±1,5–4,8) dan peluang CI≥4 per jendela 4–18%.
   - Kesimpulan sementara: sampel kecil memperbesar varians, tetapi bukan penyebab level CI < 4.
   - Ini masih eksploratif (n = 1 per sel sampling). Uji konfirmatori: faktor sampling × n run (§8).
4. **Gangguan jaringan:** CI text 1,16 dan *throttle* 0, sesuai O2 di observasi awal. p50 semua span naik 0,35 → 5,40 ms (pergeseran merata), jadi di sini mekanisme "p50 ikut naik" memang berlaku.
5. **Overhead sampling 1,0 (n = 1, tidak konklusif):** pada `nol`, p99 CP 7,54 vs 7,21 ms dan wrk2 p99 10,53 vs 9,45 ms (+11%). Pada media/user, p99 lebih tinggi di sampling 1,0 (31,5 vs 24,3; 25,7 vs 15,6 ms), tetapi pod sasaran ada di node berbeda (worker3, tempat wrk2, vs worker). Overhead dan penempatan masih tercampur.

## 7. Masalah yang ditemui

1. **Jaeger tidak menerima span setelah cluster dinyalakan ulang** (hanya `jaeger-all-in-one`); pulih setelah `reset-social.sh`. Selain itu, `uji-asap.sh` (1 POST, tunggu 3 s) bisa memberi negatif palsu (lihat `LINGKUNGAN.md`).
2. **Sisa kebijakan Tugas 1:** `compose-post-service` ber-limit 2 core sebelum pilot. Sekarang dicegah oleh reset + cek `limit_bukan_1000m` di setiap run.
3. **Lompatan jam dinding WSL2:** di `media-cpu-2at80--1`, cap waktu `t_kirim` (446,205) < `t_inj` (446,373), padahal diambil sesudahnya, artinya jam mundur ±0,17 s. Penyelarasan ke t0 aman pada resolusi jendela 15 s, tetapi jeda sub-detik (RQ2) perlu jam monoton. Saran: catat `/proc/uptime` atau `CLOCK_MONOTONIC` di samping waktu Unix.
4. **Sampling 1,0 mendekati kapasitas Jaeger** (limit 1 core): collector membuang 24 963 (1,4%) dan 14 430 (0,8%) span; n_trace ±2940 dari ±3000 yang diharapkan. Jeda pemrosesan per jendela naik menjadi 4,6–7,8 s sesudah akhir jendela (masih < 15 s). Trace mentah 2,4 MB/run (vs 0,2 MB).
5. **Prometheus:** `container_spec_cpu_quota` tidak diekspos kubelet, sehingga limit diambil dari kube-state-metrics (spec) dan status resize dari log/`pod.csv`. Resolusi efektif cAdvisor ±15 s.
6. **CI = 0 berarti "tidak terdefinisi"** (service tidak pernah di CP pada jendela itu; konvensi `jejak_sn`). Ini harus diperlakukan sebagai NA di analisis, bukan sebagai nilai 0.
7. **p99 CP dasar** sebelum injeksi 5,9–11,9 ms (median ±8 ms), lebih tinggi daripada pilot Tugas 1 (6,18 ms) yang menjadi dasar SLO 12,35 ms. Margin ke SLO tipis. Beban host rendah (vmstat idle ≥ 73%).
8. **Pola `pgrep` menolak run** karena cocok dengan baris perintah pemanggil; sudah diperbaiki (`^python3 -I …|^sh …`).
9. Kode belum di-*commit* (`dirty`). Commit **sebelum** pra-registrasi dan data utama.

## 8. Rekomendasi grid, n per sel, dan perkiraan jam

**Variasi antar-run (dasar n):**
- ln CI media:cpu:2: SD 0,155 (n = 3, sampling 0,1); pasangan 2@60: 0,48; Tugas 1 (5 run statis): 0,25–0,29. Dipakai SD ≈ 0,25–0,37.
- p99 CP media:cpu:2: SD 1,4 ms.
- Setengah-lebar IK 95% ln CI: n = 10 → 0,15–0,23 (±16–26%); n = 20 → 0,11–0,16.
  - Jarak median media ke ambang di skala ln = ln 4 − ln 2,5 ≈ 0,47. Dengan n = 10, pertanyaan "di bawah atau di atas 4" dapat diputuskan.
- Untuk proporsi biner tingkat run di sekitar p = 0,5, setengah-lebar 0,15 butuh n ≈ 43. Karena itu kurva *boundary* sebaiknya dianalisis dengan **regresi logistik/monoton lintas level** (n per level 10, dipadukan), bukan per sel.

**Usulan (semua sampling 0,1 kecuali E-S; SESUDAH 120 s; satu rancangan acak per blok):**

| Eksperimen | Faktor dan level | n/sel | Run |
|---|---|---|---|
| E-B1 *boundary* media (paralel) | 1@50, 1, 2@60, **2@70**, 2@80, 2, 4 (0,5–4 core) | 10 | 70 |
| E-B2 *boundary* text (berurutan) | **1@25, 1@50, 1**, 2@60 (grid diperluas ke bawah) | 10 | 40 |
| E-S sampling (pemisah mekanisme) | sampling 1,0 untuk nol, media:cpu:2, user:cpu:2 (lengan 0,1 diambil dari E-U/E-B1) + sub-sampel *offline* | 10 | 30 |
| E-U karakterisasi utama | nol, text:cpu:2, media:cpu:2, user:cpu:2, user-mention:cpu:2, text:net:5 | 20 | 120 (−10 sel media:cpu:2 bersama E-B1 = 110) |
| **Total** | | | **±250 run** |

**Perkiraan jam:**
- Durasi start-to-start terukur: 359 s (SESUDAH 60) dan 421 s (SESUDAH 120, termasuk ganti sampling).
- Total 250 × 421 s ≈ **29 jam**, atau 3 malam ±10 jam.
- Versi minimal ≈ **23 jam** (≈ 196 run): E-B1 tanpa 1@50 (6 level) dan n = 8 untuk E-B1/E-B2/E-S; E-U 5 skenario × 20 tanpa user-mention (CI-nya sudah stabil ≫ 4 di Tugas 1 dan pilot).
- Pilot ini sendiri memakan ±2 jam (00:37:31–02:38:01 UTC, 19 run).

**Sebelum data utama:**
1. Commit kode.
2. Pra-registrasi grid ini, aturan NA untuk CI = 0, dan definisi jendela injeksi.
3. Pertimbangkan menaikkan limit CPU Jaeger, atau memakai 0,5, untuk lengan sampling tinggi; ini perubahan lingkungan yang harus dicatat.
4. Tambahkan cap waktu monoton.
5. Ulangi verifikasi *throttle* 1 worker penuh.
