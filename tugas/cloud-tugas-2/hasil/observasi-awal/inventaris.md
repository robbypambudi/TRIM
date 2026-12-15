# Inventaris Dataset Tugas 1 untuk Observasi Awal Tugas 2

> RENCANA langkah 1.1. Disusun 15 Desember 2026 dari folder `tugas/cloud-tugas-1/my-experiment/social/results/` (hanya dibaca, tidak diubah).
> Semua angka di dokumen ini dihasilkan oleh `analisis/inventaris_data.py` (berkas `keluaran/inventaris-*.csv`) dan divalidasi oleh `analisis/uji_data.py`.
> Status data: **eksploratif**. Data ini dipakai untuk observasi awal, bukan sebagai bukti konfirmatori Tugas 2.

## 1. Ringkasan per eksperimen

Aturan pengecualian run mengikuti pra-registrasi Tugas 1:
- **O6**: run dikeluarkan bila wrk2 gagal (kode ≠ 0) atau ada *restart* pod.
- **O6b** (ditetapkan di `PRAREGISTRASI-EKSP4C.md`): run dikeluarkan bila median p99 *critical path* pada tiga jendela pertama (45 s sebelum gangguan) > SLO 12,35 ms.

O6b ditetapkan sesudah eksperimen utama, Eksp. 3, dan Eksp. 4 selesai. Untuk ketiganya, O6b hanya berstatus analisis sensitivitas. Di observasi awal ini O6 + O6b dipakai sebagai aturan utama, sedangkan O6 saja menjadi sensitivitas (`keluaran/c-akurasi-ringkas-o6saja.csv`, `keluaran/d-jeda-per-run.csv` kolom `sah`).

| Eksperimen | Folder | Run total | Sah O6 | Sah O6+O6b | Skenario | Kebijakan | Ulangan/sel | Seed | Waktu (UTC) |
|---|---|---|---|---|---|---|---|---|---|
| utama (Eksp. 2) | `utama-20261111T014430Z` | 100 | 95 | 95 | text:cpu:2, media:cpu:2, user-mention:cpu:2, text:net:5 | statis, hpa50, hpa70, naif, lokalisasi | 5 | 20261110 | 11 Nov 01:44–11:24 |
| Eksp. 3 | `eksp3-20261111T140130Z` | 120 | 106 | 79 | user:cpu:2, url-shorten:cpu:2, user:net:5, S4 = text:net:5+media:cpu:2@60 | statis, naif, lokalisasi, throttle, trim | 6 | 20261111 | 11 Nov 14:01 – 12 Nov 05:26 |
| Eksp. 4 | `eksp4-20261112T063517Z` | 150 | 120 | 86 | user:cpu:2, user:net:5, S4, semua:beban:600, post-storage:cpu:2 | statis, naif2, throttle2, trim2, trim | 6 | 20261112 | 12 Nov 06:35–21:11 |
| Eksp. 4b | `eksp4b-20261115T095450Z` | 30 | 30 | **4** | semua:beban:600 | statis, naif2, throttle2, trim2, trim | 6 | 20261115 | 15 Nov 09:54–12:52 |
| Eksp. 4c | `eksp4c-20261115T135250Z` | 30 | 30 | 20 | semua:beban:600 | statis, naif2, throttle2, trim2, trim | 6 | 20261116 | 15 Nov 13:52–16:48 |
| **Jumlah** | | **430** | **381** | **284** | | | | | |

Catatan:
- **Eksp. 4b terkontaminasi.** Host dipakai untuk kegiatan lain selama eksperimen. Median p99 pra-gangguan 30,9 ms, padahal SLO 12,35 ms. Data ini hanya dicatat di inventaris dan **tidak** dipakai di analisis a–e.
- Dengan demikian, himpunan analisis berisi **400 run** (utama + Eksp. 3 + Eksp. 4 + Eksp. 4c). Yang sah O6+O6b ada **280 run** dengan 6.000 jendela 15 s.
- **Dua penyebab utama pengecualian:**
  - O6: *crash* `unique-id-service`, karena jam WSL2 melompat mundur. Ini terdiagnosis di `PRAREGISTRASI-EKSP4B.md`. Dampaknya paling berat pada `semua:beban:600` di Eksp. 4, misalnya `trim` 0/6 sah.
  - O6b: p99 pra-gangguan > SLO, terjadi pada 27 run di Eksp. 3 dan 34 run di Eksp. 4.
- **Pergeseran *baseline* antareksperimen.** Median p99 pra-gangguan pada run sah adalah 5,84 ms (utama), 8,59 ms (Eksp. 3), 7,73 ms (Eksp. 4), dan 7,86 ms (Eksp. 4c). Karena itu, penggabungan data lintas eksperimen harus dilakukan hati-hati.
- **Image Eksp. 4b/4c berbeda.** `unique-id-service` memakai image bertambalan `social-network-inj:6ecb097-jam`, sehingga aplikasinya tidak identik dengan eksperimen sebelumnya.

## 2. Jumlah run per sel (total / sah O6 / sah O6+O6b)

| Eksperimen, skenario | hpa50 | hpa70 | lokalisasi | naif | naif2 | **statis** | throttle | throttle2 | trim | trim2 |
|---|---|---|---|---|---|---|---|---|---|---|
| utama, text:cpu:2 | 5/4/4 | 5/4/4 | 5/5/5 | 5/5/5 | | **5/5/5** | | | | |
| utama, user-mention:cpu:2 | 5/5/5 | 5/4/4 | 5/5/5 | 5/5/5 | | **5/5/5** | | | | |
| utama, media:cpu:2 | 5/5/5 | 5/5/5 | 5/5/5 | 5/5/5 | | **5/5/5** | | | | |
| utama, text:net:5 | 5/5/5 | 5/5/5 | 5/4/4 | 5/5/5 | | **5/4/4** | | | | |
| eksp3, user:cpu:2 | | | 6/6/4 | 6/6/6 | | **6/5/4** | 6/5/2 | | 6/4/4 | |
| eksp3, url-shorten:cpu:2 | | | 6/4/4 | 6/5/4 | | **6/6/2** | 6/6/4 | | 6/6/5 | |
| eksp3, user:net:5 | | | 6/6/5 | 6/6/5 | | **6/5/4** | 6/5/3 | | 6/6/4 | |
| eksp3, S4 | | | 6/4/2 | 6/6/4 | | **6/5/4** | 6/6/6 | | 6/4/3 | |
| eksp4, user:cpu:2 | | | | | 6/5/3 | **6/6/3** | | 6/4/3 | 6/5/4 | 6/6/4 |
| eksp4, user:net:5 | | | | | 6/6/5 | **6/6/4** | | 6/6/4 | 6/5/3 | 6/5/4 |
| eksp4, S4 | | | | | 6/4/4 | **6/5/3** | | 6/4/4 | 6/6/4 | 6/6/4 |
| eksp4, post-storage:cpu:2 | | | | | 6/5/4 | **6/6/5** | | 6/6/3 | 6/6/5 | 6/5/3 |
| eksp4, semua:beban:600 | | | | | 6/2/2 | **6/4/3** | | 6/5/4 | 6/0/0 | 6/2/1 |
| eksp4b, semua:beban:600 | | | | | 6/6/1 | 6/6/1 | | 6/6/1 | 6/6/1 | 6/6/0 |
| eksp4c, semua:beban:600 | | | | | 6/6/3 | **6/6/4** | | 6/6/4 | 6/6/4 | 6/6/5 |

**Run `statis` sah per skenario** (basis observasi pasif) setelah Eksp. 3 dan 4 digabung untuk skenario yang sama:

| Skenario | n |
|---|---|
| text:cpu:2 | 5 |
| user-mention:cpu:2 | 5 |
| media:cpu:2 | 5 |
| user:cpu:2 | 7 |
| **url-shorten:cpu:2** | **2** |
| post-storage:cpu:2 | 5 |
| text:net:5 | 4 |
| user:net:5 | 8 |
| S4 | 7 |
| semua:beban:600 | 7 (Eksp. 4 + 4c) |

Jumlah ini jauh di bawah target soal, yaitu 100 repetisi bila layak.

## 3. Berkas per run dan kolom yang tersedia

Per run (`<id>` = `<skenario>--<kebijakan>--<ulangan>`):

| Berkas | Isi | Catatan |
|---|---|---|
| `<id>.autoscaler.csv` | 1 baris per jendela 15 s, 15 jendela per run (225 s: 45 s normal, 120 s injeksi, 60 s pemulihan) | Tersedia untuk **semua** kebijakan, termasuk `statis` dan HPA, karena keduanya menjalankan `autoscaler.py` dalam mode `statis` yang hanya mencatat (`scripts/run-satu.sh`). |
| `<id>.autoscaler.csv.konfig.json` | JENDELA 15, TUNDA_JAEGER 3, SLO_MS 12,35, LANGKAH_M 500, LIMIT_AWAL_M 1000, LIMIT_MAKS_M 3000, REQUEST_M 100, TURUN_SETELAH 4, CI_MIN 4,0 | THR_MIN (0,5) **tidak** tersimpan di konfig; nilainya hanya ada di `PRAREGISTRASI-EKSP3.md` dan `setelan`. Mode `ganda` (langkah ×2) juga tidak tercatat di konfig dan disimpulkan dari nama kebijakan. |
| `<id>.autoscaler.err` | stderr autoscaler | Semua kosong (0 dari 430). |
| `<id>.wrk.txt` | keluaran wrk2: ringkasan + spektrum persentil HdrHistogram **agregat seluruh run** | Tidak ada deret waktu latency klien. |

Per eksperimen:

| Berkas | Isi |
|---|---|
| `run.csv` | id, kebijakan, skenario, mulai/selesai unix (1 s), kode wrk, restart sebelum/sesudah, replika akhir |
| `injeksi.csv` | service, jenis (cpu/net/beban), intensitas, mulai/selesai unix (1 s), jumlah pod terkena |
| `metrik-run.csv` | M1–M7 hasil `utama.py`/`eksp3.py`. M3 dan M7 dihitung dari Prometheus; deret Prometheus mentah **tidak** disimpan. |
| Ringkasan | `ringkasan*.txt`, `perbandingan*.csv`, `urutan.txt` (urutan acak), `setelan.txt` (env, seed, commit git), `PENYIMPANGAN.txt`, `log.txt` |

**Kolom `autoscaler.csv`.** Eksperimen utama punya 74 kolom; Eksp. 3, 4, 4b, dan 4c punya 85 kolom.
- **Kolom global:** `t_unix`, `mode`, `n_trace`, `p99_cp_ms` (p99 latency *critical path* ujung-ke-ujung, ms), `aksi` (naik/turun/-), `service`, `limit_baru_m`, `terpilih`.
- **Per service** (11 service sasaran, `jejak_sn.SASARAN`):

| Kolom | Definisi | utama | Eksp. 3/4/4b/4c |
|---|---|---|---|
| `<s>_ri` | RI = PCC(waktu-sendiri s di CP, T_CP) antar-trace dalam jendela | ya | ya |
| `<s>_ci` | CI = p99/p50 waktu-sendiri s, hanya trace saat s di CP | ya | ya |
| `<s>_p99_ms` | p99 *self-time* "all" (semua panggilan, tanpa melihat CP; sinyal `naif`) | ya | ya |
| `<s>_p99_cp_ms` | p99 *self-time* di *critical path* (trace tanpa s di CP dihitung 0) | ya | ya |
| `<s>_porsi_cp` | porsi trace dengan s di CP | ya | ya |
| `limit_<s>_m` | limit CPU s menurut autoscaler (milicore) | ya | ya |
| `<s>_thr` | *throttle ratio* = Δnr_throttled/Δnr_periods cgroup, dibaca langsung tiap akhir jendela | **TIDAK** | ya |

**Jawaban langsung atas pertanyaan inventaris:**
- **RI, CI, p99 (all dan CP), dan porsi_cp** per service per jendela tercatat di **semua** eksperimen.
- ***Throttle ratio*** per service per jendela hanya tercatat mulai Eksp. 3. Eksperimen utama (100 run) **tidak** punya data *throttle* per jendela.
- **Kebijakan `statis` juga mencatat semua sinyal**, demikian pula HPA. Karena itu, pemilihan kontrafaktual oleh aturan apa pun bisa dihitung dari run `statis` tanpa campur tangan aksi.

## 4. Resolusi waktu dan volume

| Besaran | Resolusi / nilai |
|---|---|
| Jendela sinyal | 15 s. Jendela trace ≈ [t_unix − 18 s, t_unix − 3 s] karena TUNDA_JAEGER 3 s. `t_unix` dicatat dengan presisi 0,1 s. |
| Mulai/selesai injeksi dan run | detik bulat (1 s). Waktu efektif stress-ng/tc netem di tiap pod tidak tercatat. |
| Trace per jendela (median) | 258 (utama), 268 (Eksp. 3), 270 (Eksp. 4) pada 200 RPS; 552 (Eksp. 4c, lonjakan 800 RPS). Sampling Jaeger 0,1. |
| Sampel CI efektif | = porsi_cp × n_trace. Untuk media dan user saat injeksi CPU nilainya hanya **≈ 6–9 trace per jendela** (lihat TEMUAN-AWAL). |
| *Throttle ratio* | 1 nilai per jendela per service (cgroup `cpu.stat`, akhir jendela). |
| Prometheus | dipakai saat analisis Tugas 1 dengan *step* 5 s untuk M3/M7. **Deret mentahnya tidak ada di folder hasil.** |

**Data kosong:**

| Eksperimen | RI kosong (jendela-service) | *thr* kosong | p99 global kosong (jendela) | Catatan |
|---|---|---|---|---|
| utama | 1 / 16.500 | tidak dicatat | 0 / 1.500 | |
| Eksp. 3 | 2 / 19.800 | 19 / 19.800 | 0 / 1.800 | |
| Eksp. 4 | 32 / 24.750 | 190 / 24.750 | 2 / 2.250 | ada jendela dengan n_trace = 0 |

**Validasi pemuat data (`analisis/uji_data.py`, semua LULUS):**
- (U1) Jumlah run sah sama dengan ringkasan Tugas 1.
- (U2) M1 yang dihitung ulang dari log sama dengan `metrik-run.csv` pada 400/400 run.
- (U3) Akurasi kontrafaktual run statis eksperimen utama sama dengan `tambahan-ri.txt`.
- (U4) `autoscaler.pilih()` yang diputar ulang pada fitur di log menghasilkan service yang sama dengan kolom `terpilih` pada **839/839** aksi. Artinya, log cukup untuk merekonstruksi keputusan autoscaler secara persis.

## 5. Folder lain di `results/`

| Folder | Isi | Peran |
|---|---|---|
| `pilot-injeksi-20261110T160833Z` | 9 run statis (60 s injeksi): text/media/user/unique-id/compose-post/post-storage/home-timeline cpu:2, text:net:2, text:net:5. Format berbeda: `*.fitur.csv` dengan `t_rel` dan tanpa thr. | Sumber ambang SLO 12,35 ms dan CI_MIN 4,0 (data latih) → **jangan** dipakai sebagai data uji. |
| `pilot-eksp3-20261111T132259Z` | 3 run S4 dengan intensitas media 40/60/80% | Pilot intensitas S4 |
| `pilot-eksp4-20261112T055659Z` | 6 run (uji naif2/trim2, s5a/s5b beban, s6 post-storage) | Pilot Eksp. 4 |
| `uji-mode-eksp3` | 2 run uji mode trim/throttle | Uji instrumen |
| `f0-*`, `f1-*` | uji asap, *ramp* beban (knee 400 RPS) | Kalibrasi beban 200 RPS |
| `korelasi-*`, `fi-*` | keluaran analisis Tugas 1 | Bukan data mentah |

## 6. Celah data (atribut yang tidak terekam)

Celah ini perlu ditutup di instrumen Tugas 2 (RENCANA langkah 4.2).

| No | Atribut yang hilang | Dampak pada analisis | Usulan perekaman |
|---|---|---|---|
| G1 | **Timestamp event Kubernetes**: waktu *resize* benar-benar berlaku (`status.containerStatuses[].resources`), waktu HPA mengubah `desiredReplicas`, dan waktu replika baru *Ready* | Jeda "aksi → kapasitas efektif" tidak bisa dipisahkan. Untuk HPA, waktu aksi tidak diketahui sama sekali (bagian d: "tidak tercatat"). | `kubectl get events --watch -o json` + polling status pod/HPA per 1 s ke berkas `k8s-events.jsonl` |
| G2 | **Throttle ratio di eksperimen utama** | Sinyal *throttle* dan TRIM tidak bisa dinilai pada text/media/user-mention cpu:2 dan text:net:5 | Sudah ada sejak Eksp. 3; pastikan aktif di semua run Tugas 2 |
| G3 | **p50 dan n sampel per service per jendela** (pembilang/penyebut CI) | Mekanisme "CI rendah karena p50 ikut naik" vs "karena sampel CI sangat sedikit" **tidak dapat dibedakan** dari data yang ada; n hanya bisa ditaksir dari porsi_cp × n_trace | Tambah kolom `<s>_p50_cp_ms`, `<s>_n_cp` di log |
| G4 | **Trace mentah / durasi per span** | Sinyal tidak bisa dihitung ulang dengan jendela lain (5 s, 30 s) atau definisi lain (CI dengan n minimum) | Simpan ringkasan per trace (T_CP, waktu-sendiri per service, flag di-CP) per jendela ke Parquet/CSV |
| G5 | **Deret Prometheus** (CPU usage, limit, replika per container) | M3/M7 tidak bisa direproduksi tanpa server Prometheus lama; korelasi utilisasi tidak bisa diulang | Ekspor `query_range` per run ke `prom-<id>.csv` segera setelah run |
| G6 | **Deret waktu latency klien (wrk2)** | M4 hanya agregat seluruh run; tidak ada p99 klien per jendela untuk dibandingkan dengan p99 trace | Opsi `--latency` + log per detik, atau HdrHistogram interval |
| G7 | **Waktu efektif gangguan per pod** (stress-ng mulai/selesai, tc qdisc aktif) | t0 = awal *loop* `injeksi.sh`; ada jeda `kubectl exec` yang tidak terukur (perkiraan ±1–2 s) | Catat stempel waktu per pod di `injeksi.csv` |
| G8 | **Beban host** (CPU host/WSL, *steal*, proses lain) | Kontaminasi seperti Eksp. 4b hanya terdeteksi tidak langsung (O6b) | `vmstat 1` / `mpstat` di host selama run |
| G9 | **THR_MIN dan LANGKAH di konfig.json** | Konfigurasi harus disimpulkan dari dokumen lain | Tulis semua parameter env ke konfig.json |
| G10 | **Jejak *turun*** jarang dan tidak divalidasi; tidak ada kolom limit HPA/replika per jendela | Biaya per jendela untuk HPA tidak tersedia dari log | Catat replika per deployment per jendela |

## 7. Implikasi untuk Tugas 2

1. **Data yang ada cukup untuk observasi awal pada tingkat jendela**, yaitu sinyal per service per 15 s di semua kebijakan, dengan keputusan autoscaler yang bisa direkonstruksi persis.
2. **Data yang ada tidak cukup untuk konfirmasi.** Penyebabnya:
   - Run statis sah per skenario hanya 2–8.
   - Ada pergeseran *baseline* antareksperimen.
   - Mekanisme CI (G3) dan jeda aksi→kapasitas (G1) tidak dapat diuji.
3. **Rancangan observasi pasif (`statis`) tetap tepat untuk Tugas 2.** Satu run statis memberi nilai kontrafaktual semua aturan sekaligus (U3/U4 membuktikan rekonstruksinya persis). Syaratnya, G1–G5 ditambahkan sebelum data utama diambil.
