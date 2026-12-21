# Pra-registrasi Tugas 2: karakterisasi sinyal lokalisasi pada Social Network (E-U, E-B1, E-B2, E-S)

## 1. Status

- **Status:** **TERKUNCI** (15 Des 2026), di-*commit* **sebelum** run utama pertama dijalankan. Setelah dikunci, perubahan hanya boleh ditulis sebagai amandemen bertanggal di §10, beserta keterangan apakah data utama sudah dilihat.
- **Tanggal draf:** 15 Desember 2026.
- **Commit penguncian:** kode dan daftar run dikunci di commit `c5871354b795ac64157c3145a059018be3ad9a38` (15 Des 2026); dokumen ini di-*commit* sesudahnya dan sebelum run utama pertama.
- ***Seed*:** `20261216`. Daftar run `rancangan-utama.csv` sha256 `39f6d7e815e0661f38e438fde6f2ba1bd34f67fc5525102e863d5faa5b076112` (250 run; blok 1–10 = 190 run, blok 11–20 = 60 run). *Seed* yang sama dipakai untuk urutan run (`rancangan_utama.py`) dan *bootstrap* (`analisis_utama.py`).
- **Dasar:** `PILOT.md` (19 run), `LINGKUNGAN.md`, `../TAHAP1-observasi-awal.md`, `../TAHAP3-rancangan.md`, `../observasi-awal/TEMUAN-AWAL.md`.
- **Skrip yang dikunci bersama dokumen ini:** `rancangan_utama.py` (membuat daftar run), `run-utama.sh` (menjalankan dan melanjutkan run), `analisis_utama.py` (analisis pra-registrasi). Instrumen per run tetap `run-pasif.sh`, `autoscaler_pasif.py`, `injeksi-t2.sh`, `pantau_pod.py`, dan `prom_ekspor.py`, dengan tambahan cap waktu monoton.

## 2. Status data: eksploratif vs konfirmatori

- **Pilot Tugas 2** (19 run: `results/pilot-t2-20261215T003727Z/`, `results/pilot-t2-sampling-20261215T015554Z/`) dan **seluruh data Tugas 1** (400 run, 280 sah; `../observasi-awal/`) bersifat **eksploratif**.
- Data tersebut **tidak masuk** analisis konfirmatori dalam bentuk apa pun: tidak digabung, tidak dipakai sebagai lengan pembanding, dan tidak dipakai sebagai *prior*.
- Hipotesis di §4 **dirumuskan dari pilot** (terutama `PILOT.md` §6). Ambang keputusan juga ditetapkan sesudah melihat pilot. Hal ini sah karena hipotesis diuji pada **data baru** yang belum ada saat dokumen ini ditulis.
- Naskah wajib menyebut angka pilot dan Tugas 1 sebagai observasi awal, bukan sebagai bukti.

## 3. Pertanyaan penelitian (direvisi setelah pilot)

- **RQ1 (akurasi pemilihan).** Pada gangguan yang diinjeksikan ke service dengan porsi_cp berbeda dan dengan jenis gangguan berbeda (CPU vs *delay* jaringan), seberapa sering tiap aturan memilih service sasaran? Aturan yang dievaluasi secara kontrafaktual: lokalisasi ala FIRM (RI terbesar di antara kandidat dengan CI ≥ 4,0), naif (p99 *self-time* terbesar), RI saja, *throttle* (θ terbesar dengan θ ≥ 0,5), dan TRIM (RI terbesar, hanya bila θ-nya ≥ 0,5).
- **RQ2 (mekanisme CI < 4).** Mengapa CI di-CP service sasaran yang jarang berada di CP (media, user) tetap < 4 saat kekurangan CPU? Tiga penjelasan dibandingkan:
  - (a) **efek seleksi CP**: CI hanya dihitung dari *trace* saat service di CP, dan subset ini hanya berisi panggilan yang lambat;
  - (b) **"p50 ikut naik"**: seluruh distribusi waktu-sendiri bergeser;
  - (c) **sampel kecil**: ±6 *trace* per jendela pada *sampling* 0,1, sehingga p99 = maksimum.
- **RQ3 (*boundary* dan urutan).** Pada intensitas gangguan CPU berapa tiap sinyal melintasi ambangnya (θ ≥ 0,5, sasaran berperingkat RI teratas, CI ≥ 4) dan pada intensitas berapa SLO dilanggar? Bagaimana urutan pelintasan itu, baik lintas intensitas (E-B1, E-B2) maupun dalam waktu relatif terhadap t0 injeksi (E-U)?

**Perubahan terhadap Tahap 1 (dicatat terbuka).**
- Lengan *delay* konstan vs *jitter* (H3 lama) **dihapus** dan dipindah ke pekerjaan lanjutan. Alasannya: anggaran mesin (±29 jam) sudah penuh, dan lengan ini tidak diuji di pilot sehingga n-nya tidak dapat dijustifikasi.
- Perbandingan biaya kebijakan *closed-loop* (RQ4 lama) tidak dijalankan.
- *Self-time* berbasis *span* server (H5 lama) menjadi analisis eksploratif (§8).

## 4. Hipotesis dan kriteria keputusan

### 4.1 Aturan umum keputusan

- Setiap kriteria memakai **IK 95% *bootstrap* persentil tingkat run** (§6.5).
- Untuk kriteria "X < a", hasilnya:
  - **didukung** bila batas atas IK < a;
  - **berlawanan** bila batas bawah IK ≥ a;
  - **tidak meyakinkan** bila IK memuat a.
  
  Kriteria "X > a" diperlakukan secara simetris.
- Sebuah hipotesis **didukung** hanya bila **semua** kriterianya didukung. Bila ada kriteria yang berlawanan, hipotesis **ditolak**. Selain itu, hipotesis **tidak meyakinkan**. Setiap kriteria tetap dilaporkan terpisah.
- Sebuah hipotesis **tidak dapat diputuskan** bila ada sel yang dibutuhkannya memiliki < 8 run sah setelah pengecualian dan penggantian (§7), atau bila cek manipulasinya gagal.
- Tidak ada koreksi multiplisitas. Semua hipotesis dan semua kriteria dilaporkan apa pun hasilnya, termasuk yang ditolak atau tidak meyakinkan.

### 4.2 Hipotesis

| H | Pernyataan | Data | Statistik tingkat sel | Didukung bila |
|---|---|---|---|---|
| **H1a** | Akurasi aturan lokalisasi rendah pada service berporsi_cp rendah dan tinggi pada service berporsi_cp tinggi | E-U | Rerata antar-run dari akurasi tingkat run (M-AK, §6.3) | media:cpu:2 **dan** user:cpu:2: batas atas IK < 0,5; text:cpu:2 **dan** user-mention:cpu:2: batas bawah IK > 0,9 |
| **H1b** | Kegagalan pada media/user berasal dari filter CI, bukan dari peringkat RI | E-U | Rerata antar-run porsi lolos CI (M-LO) dan akurasi RI saja | M-LO media dan user: batas atas < 0,5; M-LO text dan user-mention: batas bawah > 0,9; akurasi RI saja media dan user: batas bawah > 0,8 |
| **H2a** | Efek seleksi CP: pada media:cpu:2, CI semua *span* tinggi dan p50 semua *span* hampir tetap, sedangkan CI di-CP rendah dan p50 di-CP naik | E-U media:cpu:2 (utama); user:cpu:2 dilaporkan sebagai replikasi dengan kriteria yang sama, tetapi tidak menentukan putusan | Median antar-run dari nilai tingkat run (§6.3) | (i) CI semua *span*: batas bawah > 4; (ii) CI di-CP: batas atas < 4; (iii) R_all = p50 semua *span* inj/pra: batas atas < 1,5; (iv) R_cp = p50 di-CP inj / p50 semua *span* pra: batas bawah > 2 |
| **H2b** | Ukuran sampel bukan penyebab CI < 4: pada *sampling* 1,0, CI di-CP media dan user tetap < 4 | E-S (1,0) | Median antar-run CI di-CP | **Cek manipulasi:** median antar-run n_dicp per jendela ≥ 50 untuk media dan user pada 1,0. **Kriteria:** CI di-CP media **dan** user pada 1,0: batas atas IK < 4 |
| **H3a** | Pada media, *throttle* melintasi 0,5 pada intensitas lebih rendah daripada intensitas pelanggaran SLO, dan CI di-CP tidak melintasi 4 pada level mana pun | E-B1 + `nol` (0 core) + media:cpu:2 (2,0 core) | Titik 50% (x50) dari regresi logistik lintas level (§6.6); median CI di-CP per level | (i) d = x50_SLO − x50_θ: batas bawah IK > 0; (ii) pada setiap level dengan ≥ 5 run ber-CI terdefinisi, median antar-run CI di-CP < 4 (estimasi titik) |
| **H3b** | Pada text, CI di-CP melintasi 4 pada intensitas rendah, di dalam grid 0,25–1,2 core | E-B2 + `nol` (0 core) + text:cpu:2 (2,0 core) | x50_CI dari regresi logistik lintas level | Estimasi titik x50_CI ∈ [0,25; 1,2] core **dan** batas atas IK ≤ 1,2 core |
| **H4** | Pada *delay* jaringan text:net:5, tidak ada *throttle* dan CI di-CP < 4, tetapi p50 semua *span* ikut naik (di sini mekanisme pergeseran p50 yang berlaku) | E-U text:net:5 | Median antar-run | (i) θ sasaran: batas atas < 0,1; (ii) CI di-CP: batas atas < 4; (iii) R_all: batas bawah > 2 |

**Catatan perumusan (perbaikan terhadap usulan awal, dilakukan sebelum data utama):**
1. **H2a (iv): penyebut memakai p50 semua *span* pra, bukan p50 di-CP pra.** Pada jendela pra, media hampir tidak pernah berada di CP. Di pilot, median p50 di-CP pra tidak terdefinisi pada 6 dari 10 run media. Pada 30 jendela pra run media, hanya 6 jendela memiliki *trace* dengan media di CP, masing-masing 1–3 *trace*, dengan nilai 0,12–2,2 ms. p50 semua *span* pra adalah acuan normal yang stabil (0,15–0,21 ms).
2. **H1b** ditambahkan untuk memisahkan komponen yang gagal. Pada pilot, kesalahan lokalisasi pada user-mention (1 dari 7 jendela memilih social-graph) berasal dari peringkat RI, bukan dari filter CI (porsi lolos 1,00).
3. **Ambang H1a untuk user-mention dipertahankan > 0,9.** Bukti eksploratif mendukung ambang ini (Tugas 1: 40/40 jendela pemicu; pilot: 6/7), tetapi ada risiko gagal karena kesalahan peringkat RI. Risiko ini dicatat sebelum data utama.
4. **Akurasi memakai rerata, bukan median.** Akurasi tingkat run bernilai diskret (k/7), sehingga median antar-run dan IK-nya mudah menjadi degeneratif (misalnya [1; 1]).

### 4.3 Estimand deskriptif yang dipra-registrasi (tanpa hipotesis berarah)

Estimand berikut dihitung dengan definisi tetap dan dilaporkan sebagai hasil konfirmatori deskriptif. Tidak ada putusan "didukung/ditolak" untuk estimand ini.

1. **RQ1.** Akurasi dan laju diam kelima aturan untuk keenam sel E-U, dengan IK. Pada sel `nol`, yang dilaporkan adalah laju pemilihan positif palsu, yaitu porsi jendela injeksi dengan `kf_r` tidak kosong.
2. **RQ1.** Median RI, CI di-CP, θ, p99 *self-time*, porsi_cp, dan n_dicp sasaran per sel E-U, dengan IK.
3. **RQ2.** Δ ln CI = rerata ln CI di-CP (1,0) − rerata ln CI di-CP (0,1) untuk media dan user, dengan IK *bootstrap*. Lengan 0,1 diambil dari replikasi 1–10 E-U, yaitu blok yang sama dengan E-S.
   - Bila IK Δ > 0, sampel kecil ikut menurunkan CI, tetapi tidak menjelaskan level CI < 4 bila H2b didukung.
   - *Overhead sampling* pada sel `nol` dilaporkan sebagai selisih median p99 CP dan p50 CP (1,0 − 0,1), dengan IK.
4. **RQ3 (lintas intensitas).** x50 untuk keempat *outcome* (θ, RI, CI, SLO) pada media dan text, dengan IK, termasuk urutan titik-titik tersebut. Level 1,0 core pada media sekaligus menjawab apakah stress-ng 1 *worker* penuh memicu θ ≥ 0,5 (`PILOT.md` §6 butir 1).
5. **RQ3 (temporal, E-U).** Untuk setiap run sel CPU dan text:net:5, dihitung jeda pelintasan L_s = (akhir jendela pelintasan pertama) − t0 untuk:
   - θ sasaran ≥ 0,5;
   - sasaran berperingkat RI teratas (`kf_ri_saja` = sasaran);
   - CI di-CP sasaran ≥ 4;
   - p99 CP > SLO;
   - `kf_lokalisasi` = sasaran.
   
   Yang dilaporkan: median L_s per sinyal per sel dengan IK, serta porsi run dengan L_θ ≤ L_SLO, L_RI ≤ L_SLO, dan L_CI ≤ L_SLO. Run tanpa pelintasan sampai t0 + 120 s dicatat **tersensor** (> 120 s) dan dilaporkan terpisah, tidak diberi nilai.

## 5. Rancangan

### 5.1 Konstanta (sama untuk semua run)

| Parameter | Nilai |
|---|---|
| Beban | 200 RPS *open-loop* (wrk2 `-D exp`, 4 *thread*, 10 koneksi), *endpoint* `compose-post` |
| Fase | reset → *warm-up* 60 s @50 RPS → jeda 20 s → 45 s pra → **120 s injeksi** → **SESUDAH 120 s** (19 jendela) |
| Jendela | 15 s; *trace* diambil untuk [t−18 s, t−3 s] |
| SLO_MS | 12,35 ms (p99 CP per jendela; ditetapkan di Tugas 1) |
| CI_MIN / THR_MIN | 4,0 / 0,5 (ambang Tugas 1, tidak disetel ulang) |
| Limit CPU | 1000m untuk 11 service sasaran, dicek setiap run |
| *Sampling* Jaeger | 0,1 untuk semua sel **kecuali E-S** (1,0) |
| Jaeger | all-in-one 1.57, **limit 1 core** (sama dengan Tugas 1). Laju *span* terbuang dicatat dan dilaporkan |
| Mode | observasi pasif: tanpa aksi; semua aturan dievaluasi kontrafaktual |
| Image | sama dengan `LINGKUNGAN.md` §2 (termasuk `unique-id-service` bertambalan jam) |

Intensitas CPU dinyatakan sebagai core permintaan nominal stress-ng (N *worker* × L%) di dalam *container* sasaran yang ber-limit 1 core.

| Kode | 1@25 | 1@50 | 1 | 2@60 | 2@70 | 2@80 | 2 | 4 |
|---|---|---|---|---|---|---|---|---|
| Core | 0,25 | 0,5 | 1,0 | 1,2 | 1,4 | 1,6 | 2,0 | 4,0 |

### 5.2 Blok eksperimen dan sel

| Blok | Sel | *Sampling* | n/sel | Run baru |
|---|---|---|---|---|
| **E-U** karakterisasi utama | `nol`, `text:cpu:2`, `media:cpu:2`, `user:cpu:2`, `user-mention:cpu:2`, `text:net:5` | 0,1 | 20 | 120 |
| **E-B1** *boundary* media | `media:cpu:1@50`, `media:cpu:1`, `media:cpu:2@60`, `media:cpu:2@70`, `media:cpu:2@80`, `media:cpu:4`. Level 2,0 core = sel `media:cpu:2` E-U (dipakai bersama) | 0,1 | 10 | 60 |
| **E-B2** *boundary* text | `text:cpu:1@25`, `text:cpu:1@50`, `text:cpu:1`, `text:cpu:2@60` | 0,1 | 10 | 40 |
| **E-S** *sampling* | `nol`, `media:cpu:2`, `user:cpu:2` pada 1,0. Lengan 0,1 = sel E-U yang sama | 1,0 | 10 | 30 |
| **Total** | 19 sel | | | **250** (≈ 29 jam pada 421 s/run) |

Sel `nol` dan `text:cpu:2` E-U juga menjadi level 0 dan 2,0 core pada analisis *boundary* text. Sel `nol` E-U menjadi level 0 pada *boundary* media.

### 5.3 Urutan: blok replikasi teracak

- **Replikasi 1–10:** setiap blok replikasi memuat **satu run dari setiap 19 sel** dalam urutan acak.
- **Replikasi 11–20:** setiap blok hanya memuat **6 sel E-U** dalam urutan acak.
- Urutan dalam blok r dibangkitkan dengan generator acak ber-*seed* `20261216` dan nomor blok. Daftar lengkap disimpan di `urutan.txt` sebelum run pertama.
- Sel E-S mengatur *sampling* 1,0 sebelum reset run tersebut dan mengembalikannya ke 0,1 sesudahnya (`set-sampling.sh`, dengan `trap`). Nilai *sampling* aktual dicatat di `<id>.meta.json`.
- Tujuan rancangan ini: pergeseran lambat (*baseline* antarhari, beban host) tersebar merata ke semua sel, dan penghentian dini tetap menghasilkan data yang seimbang.
- **Analisis utama memakai replikasi 1–10** untuk semua perbandingan lintas blok (E-B1, E-B2, E-S, serta level `nol` dan 2,0 core yang dipakai bersama). Dengan begitu, semua sel yang dibandingkan berasal dari blok waktu yang sama. Replikasi 11–20 dipakai untuk hipotesis yang hanya melibatkan sel E-U (H1a, H1b, H2a, H4, estimand §4.3 butir 1, 2, dan 5). Analisis sensitivitas *boundary* memakai semua replikasi sel bersama.

### 5.4 Pelaksanaan, aturan berhenti, dan penggantian

- `run-utama.sh` menjalankan `urutan.txt` dan dapat **melanjutkan (*resume*)**: ID yang sudah tercatat di `run.csv` dilewati. Bila host mati di tengah blok, eksekusi dilanjutkan dari run berikutnya dalam urutan yang sama.
- Host **tidak** dipakai untuk kegiatan lain selama eksperimen (pelajaran dari Eksp. 4b Tugas 1).
- **Aturan berhenti.** Bila waktu habis, eksperimen dihentikan **hanya pada batas blok replikasi yang lengkap**. Minimum yang disyaratkan adalah 8 replikasi lengkap (152 run). Bila kurang dari 8, semua hasil dilaporkan sebagai **eksploratif** dan tidak ada hipotesis yang diputuskan.
- **Penggantian.** Run yang dikecualikan (§7) diulang **satu kali** di akhir, setelah blok terakhir yang dijalankan, dalam urutan acak (*seed* `20261216`). Run pengganti mengisi sel dan nomor replikasi yang sama. Bila run pengganti juga dikecualikan, sel tersebut berkurang satu run. Penggantian tidak dijalankan untuk blok yang tidak lengkap.

## 6. Definisi operasional

### 6.1 Waktu dan jendela

- **t0** adalah cap waktu kirim perintah injeksi ke pod sasaran (`injeksi_pod.csv`, kolom `t_kirim_mono`, jam CLOCK_BOOTTIME dalam detik). t0 ini **berbeda** dari kunci `t0` di `<id>.meta.json`, yang berarti mulai beban. Batas jendela memakai `jendela_mulai_mono`/`jendela_akhir_mono`; akhir jendela θ memakai `bangun_mono` (pergeseran 3 s: *trace* mencakup [T−18, T−3], θ mencakup [T−15, T]). Selanjutnya **t1 = t0 + 120 s**. Semua penyelarasan memakai **jam monoton** yang dicatat berdampingan dengan waktu Unix. Bila jam monoton tidak tersedia untuk suatu run, run tetap dipakai pada analisis tingkat jendela, tetapi dikeluarkan dari estimand jeda (§4.3 butir 5). Hal ini dilaporkan.
- **Jendela injeksi** adalah **7 jendela 15 s pertama yang seluruhnya berada di dalam [t0, t1]** menurut `jendela_mulai_unix` dan `jendela_akhir_unix`.
- **Jendela pra** adalah **3 jendela pertama** run (seluruhnya sebelum t0).
- **Jendela transisi** (memuat t0) dan jendela pasca hanya dipakai untuk estimand jeda dan analisis eksploratif.
- Untuk θ, jendela cgroup berakhir 3 s setelah jendela *trace* pada baris yang sama. Pada estimand jeda, waktu pelintasan θ memakai akhir jendela cgroup.

### 6.2 Nilai per jendela

- **CI = 0 → NA.** Nilai 0 berarti service tidak berada di CP pada jendela itu (konvensi `jejak_sn`), sehingga tidak diperlakukan sebagai angka.
- **Lolos CI** berarti sasaran termuat di `kf_ci_lolos`, yaitu CI ≥ 4,0. Jendela dengan CI = NA dihitung **tidak lolos**, sesuai perilaku aturan.
- **Akurasi aturan r pada jendela k** bernilai 1 bila `kf_r` = service sasaran dan 0 bila memilih service lain atau diam. Akurasi dihitung **tanpa syarat pemicu**, sama dengan kolom `kf_*`.
- **R_all** = median p50 semua *span* sasaran (`<s>_p50_ms`) pada jendela injeksi / median yang sama pada jendela pra.
- **R_cp** = median p50 di-CP sasaran (`<s>_p50_dicp_ms`, jendela terdefinisi) pada jendela injeksi / median p50 semua *span* pada jendela pra.

### 6.3 Agregasi ke tingkat run

Semua statistik diagregasi ke tingkat run lebih dahulu. Jendela tidak pernah diperlakukan sebagai sampel independen.

| Besaran | Nilai tingkat run |
|---|---|
| Besaran kontinu (RI, CI, θ, p99, p50, n_dicp, porsi_cp, CI semua *span*) | **Median** atas 7 jendela injeksi (jendela NA dibuang) |
| CI di-CP | Terdefinisi bila **≥ 3 dari 7** jendela injeksi terdefinisi; bila tidak, run bernilai NA untuk CI. Jumlah run NA dilaporkan per sel |
| Akurasi, laju diam, porsi lolos CI | **Proporsi** atas 7 jendela injeksi (k/7) |
| *Outcome* biner *boundary* | Y_θ = 1 bila median θ ≥ 0,5; Y_SLO = 1 bila median p99 CP > 12,35 ms; Y_RI = 1 bila akurasi RI saja ≥ 4/7; Y_CI = 1 bila porsi lolos CI ≥ 4/7 |
| Rasio p50 | R_all, R_cp (§6.2) |

### 6.4 Sasaran

Sasaran adalah service yang diinjeksi (`text-service`, `media-service`, `user-service`, `user-mention-service`). Pada sel `nol`, nilai sinyal dilaporkan untuk text-service sebagai acuan (sama dengan pilot). Akurasi tidak didefinisikan pada sel `nol`; yang dilaporkan adalah laju positif palsu.

### 6.5 Ketidakpastian

- IK 95% memakai ***bootstrap* persentil tingkat run** dengan **B = 10 000** dan *seed* `20261216`.
- Run diresampel dengan pengembalian **di dalam sel**. Untuk statistik yang melibatkan beberapa sel (selisih, regresi lintas level), resampel dilakukan terstratifikasi per sel atau level.
- Statistik pusat: **median** untuk besaran kontinu dan **rerata** untuk proporsi tingkat run.
- Selisih ln CI memakai rerata ln CI tingkat run per lengan.

### 6.6 Model *boundary*

- **Model:** logit P(Y = 1) = b0 + b1·x, dengan x adalah intensitas dalam core (`nol` = 0). Model diestimasi dengan *maximum likelihood* per *outcome* dan per service.
- **Titik 50%:** x50 = −b0/b1.
- **IK:** x50 dan d = x50_SLO − x50_θ dihitung ulang pada setiap replikasi *bootstrap* terstratifikasi per level.
- **Data utama:** replikasi 1–10 setiap level, sehingga E-B1 memuat 8 level × 10 run dan E-B2 memuat 6 level × 10 run.
- **Cadangan bila terjadi separasi.** Bila pada data asli estimasi MLE tidak konvergen atau terjadi separasi (sempurna atau kuasi), *outcome* tersebut dianalisis dengan **regresi monoton (isotonik) atas proporsi per level dengan interpolasi linear** untuk x50. Metode yang sama dipakai untuk kedua *outcome* yang dibandingkan pada H3a.
  - Replikasi *bootstrap* yang gagal konvergen memakai metode cadangan, dan jumlahnya dilaporkan.
  - Bila > 5% replikasi tidak menghasilkan x50 di dalam [0; 4] core, x50 dilaporkan sebagai **rentang level** (level tertinggi dengan proporsi < 0,5 sampai level terendah dengan proporsi ≥ 0,5). Dalam kasus ini, H3a (i) hanya didukung bila rentang θ seluruhnya berada di bawah rentang SLO.

## 7. Aturan pengecualian

Aturan diterapkan berurutan, dan setiap run dicatat dengan alasan pertamanya.

| Kode | Run dikecualikan bila |
|---|---|
| **O6** | Kode keluar wrk2 ≠ 0; **atau** ada restart pod selama run (`restart_sesudah` > `restart_sebelum` di `run.csv` atau kenaikan restart di `<id>.pod.csv`); **atau** `sehat` ≠ `ok`; **atau** gangguan tidak terverifikasi aktif (CPU: jumlah proses stress-ng ≠ N + 1; jaringan: tidak ada qdisc netem; sel `nol`: ada stress-ng atau netem pada text, media, user, atau user-mention); **atau** *sampling* aktual di `meta.json` ≠ rencana |
| **O6b** | Median p99 CP pada 3 jendela pra > 12,35 ms |
| **O7** | Integritas data *trace*: (a) *span* terbuang Jaeger > 5% (`jaeger_collector_spans_dropped_total` / total *span* diterima, dari `<id>.jaeger-metrik.txt`); **atau** (b) salah satu dari 7 jendela injeksi memiliki `galat` tidak kosong atau `n_trace` < 100 (*sampling* 0,1) atau < 1000 (*sampling* 1,0) |

Catatan O7 (a): instrumen mengambil snapshot penghitung *collector* Jaeger saat mulai beban, mulai injeksi, dan selesai injeksi (`<id>.jaeger-metrik-{t0,inj,injselesai}.txt`), sehingga O7 (a) dihitung pada selang injeksi. Hanya untuk run tanpa snapshot itu dipakai laju seluruh run, dan basisnya dilaporkan. O7 (b) juga berlaku bila jumlah jendela injeksi yang tercatat kurang dari 7. Ambang n_trace pada O7 (b) kira-kira 60% dan 40% dari minimum pilot (162 dan 2371).

**Pelaporan.** Semua pengecualian dilaporkan per sel dan per alasan. Hasil utama dihitung setelah pengecualian. Hasil tanpa pengecualian O6b dan O7 disajikan sebagai analisis sensitivitas.

## 8. Analisis eksploratif yang diizinkan

Analisis berikut boleh dilakukan, tetapi harus diberi label **eksploratif** di naskah dan tidak boleh dipakai untuk memutuskan H1–H4.

1. Akurasi pada jendela pemicu saja (`picu` = 1), sebagai pembanding basis B1 Tugas 1.
2. CI dengan definisi persentil lain (interpolasi, p90/p50), dihitung ulang dari *trace* mentah.
3. Sub-sampel *offline* dari run *sampling* 1,0 (`subsampel_ci.py`).
4. *Self-time* berbasis *span* server untuk "kebocoran" pemilihan naif ke service anak (H5 lama; FA4).
5. Analisis jendela transisi pada text:net:5 (FA2).
6. Penyapuan ambang CI_MIN dan THR_MIN (kurva ketepatan vs ambang).
7. Pengaruh node penempatan pod sasaran dan beban host (vmstat, loadavg), termasuk sensitivitas tanpa run dengan median idle CPU host < 50% pada jendela injeksi.
8. Intensitas efektif dari pemakaian CPU Prometheus vs intensitas nominal.
9. Model *boundary* pada skala log intensitas, dan model yang memakai semua replikasi.
10. Hubungan antarjendela di dalam run (misalnya korelasi silang θ dan p99 CP), dengan catatan bahwa jendela saling bergantung.

## 9. Ancaman validitas dan penyimpangan yang sudah diketahui

### 9.1 Ancaman validitas

- **Internal.**
  - Pod sasaran dijadwalkan ulang ke node berbeda setiap reset, padahal semua node berbagi CPU host yang sama. Node dicatat di `meta.json`, dan pengaruhnya diperiksa secara eksploratif.
  - *Sampling* 1,0 menambah beban Jaeger dan aplikasi, sehingga pada E-S ukuran sampel tercampur dengan *overhead*. Karena itu *overhead* pada `nol` dilaporkan (§4.3 butir 3) dan O7 diterapkan.
  - Evaluasi kontrafaktual mengabaikan umpan balik. Pada sistem *closed-loop*, aksi mengubah sinyal berikutnya, sehingga akurasi di sini adalah ketepatan keputusan pada sistem tanpa aksi, bukan kinerja autoscaler.
  - Jendela θ bergeser 3 s dari jendela *trace* (§6.1).
- **Konstruk.**
  - CI diestimasi dengan fungsi persentil Tugas 1. Untuk n ≤ 99, p99 sama dengan nilai maksimum. Yang diuji adalah estimator **sebagaimana diimplementasikan**, bukan CI teoretis.
  - "Sasaran = penyebab" adalah *ground truth* buatan. Pada text:cpu:2, service anak juga ikut melambat (FA4).
  - Intensitas adalah nominal, karena stress-ng berbagi kuota 1 core dengan service.
  - Posisi dioperasionalkan sebagai porsi_cp, bukan sebagai struktur graf yang terdokumentasi.
- **Eksternal.**
  - Satu aplikasi, satu *endpoint*, beban konstan 200 RPS, satu *cluster* kind di satu host, dan limit CPU 1 core.
  - Aturan "lokalisasi" adalah aturan ambang sederhana, bukan FIRM (SVM + RL).
  - Temuan tentang *throttle* tidak berlaku untuk *deployment* tanpa limit CPU.
- **Kesimpulan.**
  - Ada banyak hipotesis tanpa koreksi multiplisitas.
  - *Bootstrap* median dengan n = 10 bersifat kasar (diskret).
  - Model logistik linear pada intensitas bisa salah spesifikasi. Karena itu skala log diperiksa secara eksploratif.

### 9.2 Penyimpangan dan keterbatasan yang sudah diketahui sebelum data

1. **Jam dinding WSL2 dapat mundur** (±0,17 s di pilot). Karena itu penyelarasan memakai cap waktu monoton (§6.1).
2. **p99 CP dasar** sebelum injeksi bernilai 5,9–11,9 ms (median ±8 ms) di pilot, lebih tinggi daripada pilot Tugas 1 (6,18 ms) yang menjadi dasar SLO 12,35 ms. Margin ke SLO tipis, sehingga O6b dapat mengecualikan lebih banyak run dan Y_SLO pada intensitas rendah dapat bising. SLO **tidak** diubah agar sebanding dengan Tugas 1.
3. **Satu *cluster* kind di satu host.** Keempat node tidak terisolasi dan berbagi 24 CPU logis.
4. **Jaeger dibatasi 1 core.** Pada *sampling* 1,0, *collector* membuang 0,8–1,4% *span* di pilot. Batas ini sengaja tidak dinaikkan agar lingkungan sama dengan Tugas 1. Laju *span* terbuang dilaporkan per run.
5. Ada catatan Tugas 1 yang menyatakan 1 *worker* penuh tidak memicu *throttling*, sedangkan pilot memberi θ = 0,52 (n = 1). Level 1,0 core pada E-B1 menjawab hal ini secara deskriptif.
6. `unique-id-service` memakai image bertambalan jam (sama dengan Eksp. 4b/4c Tugas 1).

## 10. Amandemen

| Tanggal | Perubahan | Data utama sudah dilihat? | Alasan |
|---|---|---|---|
| 2026-12-15 | Catatan proses: *runner* berhenti sekali sesudah run urutan 1 karena sinyal stop dari koordinator, lalu dilanjutkan (*resume*) 05:49 UTC. Run urutan 1 lengkap dan sah. | Tidak | Kesalahan operasional; tidak mengubah rancangan atau analisis |
| 2026-12-21 | Catatan proses: eksperimen dijeda 2026-12-15 13:33 UTC sesudah 67 run (blok 1–3 lengkap, blok 4 sebagian) atas permintaan pengguna. Run urutan 68 (`b04-media-cpu-2-s010`) terputus dan tidak tercatat; berkas parsialnya dipindah ke `results/.../_terputus/` dan run diulang dengan ID yang sama. Cluster dihidupkan ulang, `reset-social.sh`, cek kesehatan dan Jaeger lolos sebelum *resume*. Jeda ±6 hari antarblok ditangani oleh rancangan blok replikasi; efek blok dilaporkan sebagai analisis eksploratif. | Tidak (hanya kolom kualitas: kode wrk2, restart, sehat, porsi span dibuang) | Jeda permintaan pengguna; rancangan dan analisis tidak berubah |

Daftar periksa koordinator sebelum penguncian:
- [x] Isi hash commit dan *seed*.
- [ ] Pastikan nama kolom jam monoton cocok dengan §6.1.
- [ ] Pastikan `analisis_utama.py` mengimplementasikan §6 dan §7 persis seperti tertulis.
- [ ] Simpan `urutan.txt` sebelum run pertama.
- [ ] Commit kode dalam keadaan bersih (`dirty=0`).

## Lampiran A. Tafsiran operasional yang ditetapkan sebelum data (15 Des 2026)

Tafsiran berikut sudah tertanam di `analisis_utama.py` dan ditetapkan sebelum data utama diambil:
1. H3a dengan metode rentang level: "pelintasan θ di bawah pelanggaran SLO" berarti level atas rentang θ ≤ level bawah rentang SLO.
2. H3b dengan metode rentang level: didukung bila level bawah ≥ 0,25 dan level atas ≤ 1,2 core.
3. Batas pencarian x50 untuk text adalah [0; 2] core (level tertinggi E-B2 dan sel E-U text:cpu:2), bukan [0; 4].
4. Estimand jeda RQ3: pasangan run yang kedua sinyalnya tersensor dibuang dari penghitungan porsi L_s ≤ L_SLO, dan jumlahnya dilaporkan.
5. Pengacakan penuh di dalam blok (tidak dikelompokkan per laju *sampling*); generator blok r = `random.Random(f"{seed}:{r}")`. Run dihentikan otomatis bila 2 run berturut-turut gagal.

