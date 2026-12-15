# Temuan Awal (Eksploratif): Rantai Gangguan → Sinyal → Pilihan Service → Aksi → Pemulihan pada DeathStarBench Social Network

> RENCANA langkah 1.2. Dokumen ini disusun 15 Desember 2026 dari data Tugas 1 (hanya dibaca) dengan skrip di `analisis/`. Semua angka dapat direproduksi (lihat `README.md`).
> **Status: OBSERVASI EKSPLORATIF.** Data ini sudah pernah dilihat saat Tugas 1, dan sebagian aturan (O6b, definisi "pulih setelah pelanggaran", basis B2) dirumuskan sesudah data ada. Karena itu tidak ada angka di sini yang boleh dipakai sebagai bukti konfirmatori. Fungsinya adalah merumuskan fenomena, RQ, kebutuhan instrumen, dan jumlah repetisi untuk eksperimen Tugas 2 yang dipra-registrasi.

## 0. Cara membaca

- **[FAKTA]** = angka yang langsung terukur dari log. Setiap angka disertai n run, median/IQR, atau IK.
- **[DUGAAN]** = penjelasan yang belum diuji. Setiap dugaan diberi usulan uji.
- **Satuan statistik = RUN.** IK 95% memakai bootstrap persentil dengan *resample* run (bootstrap klaster, 5.000×, seed 20261215). Untuk proporsi biner tingkat run dipakai interval Wilson. Jendela 15 s di dalam satu run **tidak** dianggap independen.
- **Himpunan data:** eksperimen utama, Eksp. 3, Eksp. 4, dan Eksp. 4c. Totalnya 400 run, dan yang sah O6+O6b ada 280 run (6.000 jendela). Eksp. 4b dikeluarkan karena terkontaminasi (lihat `inventaris.md`).
- **Definisi singkat:**
  - RI = PCC antara waktu-sendiri service di *critical path* (CP) dan latency CP.
  - CI = p99/p50 waktu-sendiri saat service berada di CP.
  - *Throttle ratio* = porsi periode CFS yang di-*throttle*.
  - SLO = 12,35 ms (p99 CP per jendela 15 s), CI_MIN = 4,0, THR_MIN = 0,5.
  - "Sasaran" = service yang diinjeksi. Untuk S4 (`text:net:5+media:cpu:2@60`), sasaran = text-service (penyebab latency); media hanya sibuk.
- **Fase jendela:**
  - *normal* = jendela trace berakhir sebelum t0.
  - *injeksi* = jendela seluruhnya di dalam injeksi.
  - *transisi* = jendela yang memotong t0 atau t1.

## 1. Daftar gambar dan tabel

| ID | Berkas (`gambar/`, PNG 300 dpi + PDF) | Caption |
|---|---|---|
| Gbr. A1 | `gbr-a1-profil-temporal-utama` | Profil temporal run representatif eksperimen utama (text/user-mention/media cpu:2, text net:5). Statis (abu) dibandingkan dengan lokalisasi ala FIRM (ungu). Baris dari atas: p99 CP vs SLO, RI, CI, *throttle* (tidak dicatat), dan limit CPU sasaran. Segitiga = aksi naik (isi = ke sasaran); garis putus = pulih. |
| Gbr. A2 | `gbr-a2-profil-temporal-eksp34` | Sama dengan A1 untuk user/url-shorten/post-storage cpu:2, user net:5, S4, dan lonjakan beban +600 RPS. Statis dibandingkan dengan TRIM (trim/trim2). |
| Gbr. B1 | `gbr-b1-distribusi-sinyal` | Distribusi RI, CI, p99 *self-time* CP, dan *throttle ratio* per jendela. Dibandingkan: service sasaran vs non-sasaran, fase normal vs injeksi; berlian = jendela transisi. Hanya run statis sah. |
| Gbr. B2 | `gbr-b2-ri-vs-ci` | RI vs CI service sasaran selama injeksi pada run statis, relatif terhadap filter CI ≥ 4 ala FIRM. Kiri: gangguan CPU. Kanan: gangguan jaringan dan S4. |
| Gbr. B3 | `gbr-b3-sampel-ci` | Perkiraan jumlah trace yang dipakai menghitung CI sasaran per jendela (porsi_cp × n_trace), serta hubungannya dengan CI. |
| Gbr. C | `gbr-c-akurasi-kontrafaktual` | Akurasi pemilihan kontrafaktual enam aturan per skenario. Titik = basis B1 (jendela pemicu run statis) dengan IK 95% bootstrap per run; garis pendek = basis B2 (pemicu pertama semua kebijakan). Panel bawah = porsi "diam". |
| Gbr. D1 | `gbr-d1-jeda-temporal` | Median (IQR) jeda t0 → p99 > SLO → aksi pertama → pulih, per skenario × kebijakan. Jumlah run tersensor ditulis pada label sumbu-y. |
| Gbr. D2 | `gbr-d2-aksi-vs-m1` | Gangguan CPU: waktu aksi pertama vs M1, satu titik per run. |
| Gbr. E | `gbr-e-lebar-ik-vs-n` | Lebar IK 95% yang diharapkan vs n run per sel, dihitung dari SD antar-run tiap sel. Garis titik = target lebar. |

Tabel angka ada di `keluaran/`:
- `c-akurasi-ringkas.csv`, `c-akurasi-pemicu-pertama.csv`
- `b-distribusi-sinyal.csv`
- `d-jeda-ringkas.csv`
- `e-varians-sel.csv`, `e-ringkas.csv`
- `a-run-representatif.csv`

## 2. Fenomena yang terlihat

### O1. Filter CI ala FIRM gagal pada service paralel yang jarang berada di *critical path*, bukan pada semua service paralel

**[FAKTA]** Run statis sah, jendela injeksi, service sasaran. Nilai = median antar-run [IK 95%]:

| Skenario (n run) | RI sasaran | CI sasaran | Porsi jendela CI ≥ 4 | porsi_cp | n trace CI / jendela | Akurasi RI+CI (FIRM) B1 | Akurasi RI saja B1 |
|---|---|---|---|---|---|---|---|
| media:cpu:2 (5) | 0,88 [0,83; 0,95] | **2,5** [2,1; 3,8] | 0,26 | 0,027 | **5,9** [4,9; 8,0] | **0,18** [0,08; 0,26] | 0,97 [0,90; 1,00] |
| user:cpu:2 (7) | 0,85 [0,80; 0,88] | **2,4** [1,7; 2,8] | 0,04 | 0,025 | **6,1** [6,0; 10] | **0,06** [0,02; 0,12] | 0,92 [0,87; 0,98] |
| user-mention:cpu:2 (5) | 0,40 [0,26; 0,51] | 194 [105; 208] | 1,00 | 0,15 | 40 [26; 44] | 1,00 [1,00; 1,00] | 0,75 [0,57; 0,93] |
| url-shorten:cpu:2 (**2**) | 0,62 | 92 | 1,00 | 0,40 | 108 | 1,00 | 0,93 |
| text:cpu:2 (5) | 0,63 [0,58; 0,67] | 109 [71; 121] | 1,00 | 0,73 | 179 [176; 255] | 1,00 [1,00; 1,00] | 1,00 [1,00; 1,00] |
| post-storage:cpu:2 (5) | 0,46 [0,36; 0,49] | 121 [64; 137] | 1,00 | 1,00 | 241 [172; 257] | 0,92 [0,83; 1,00] | 0,74 [0,62; 0,85] |

- **Koreksi terhadap rumusan arah penelitian.** CI **user-mention** saat injeksi CPU justru sangat tinggi (median 194). FIRM memilihnya dengan benar di 40/40 jendela. Jadi fenomena "CI < 4 walau RI tinggi" **hanya** terlihat pada **media dan user**. Keduanya adalah service paralel tahap 1 yang hampir tidak pernah di CP (porsi_cp normal ≈ 0), dan saat diinjeksi hanya ≈ 2–3% trace menempatkannya di CP.
- Basis B2 (jendela pemicu pertama, semua kebijakan) konsisten dengan hasil di atas:
  - FIRM: media 0,13 [Wilson 0,04; 0,38] (n = 15 run), user 0,14 [0,06; 0,29] (n = 36).
  - RI saja: 1,00 dan 0,89.
- Saat tidak ada kandidat CI ≥ 4, FIRM "diam" pada 0,56 (media) dan 0,31 (user) jendela pemicu. Sisanya memilih service lain (Gbr. C, panel bawah).
- Garis besar ini cocok dengan `tambahan-ri.txt` Tugas 1. Pemuat Tugas 2 mereproduksinya persis (uji U3).

**[DUGAAN D1, mekanisme CI rendah]** Ada dua penjelasan yang bersaing, dan data yang ada tidak bisa membedakannya karena p50 dan n per service tidak dicatat (celah G3):
- **(a) "p50 ikut naik"** (penjelasan Tugas 1). Seluruh panggilan melambat merata, sehingga p99/p50 kecil.
- **(b) Efek seleksi + sampel kecil.**
  - CI hanya dihitung dari trace saat service berada di CP. Untuk media/user, trace itu justru trace yang lambat, sehingga sampel CI seluruhnya berasal dari ekor distribusi dan rasionya rendah.
  - Selain itu, dengan ≈ 6 trace per jendela, fungsi `_persentil` di `jejak_sn.py` membuat **p99 = nilai maksimum** untuk n ≤ 100 (rumus `ceil(0,99·n) − 1`). Jadi CI = maks/median dari ±6 angka.
  - Hal ini **[FAKTA]** dari kode. Seberapa besar perannya masih **[DUGAAN]**.
- **Uji yang diusulkan:**
  1. Catat p50, p99, dan n per service per jendela.
  2. Hitung ulang CI dari waktu-sendiri **semua** trace (tanpa syarat di-CP) pada data baru.
  3. Lakukan eksperimen satu faktor (RQ3), yaitu variasi intensitas stress-ng pada media/user (porsi_cp akan ikut berubah), lalu lihat apakah CI melintasi 4 bersamaan dengan kenaikan n_cp atau dengan perubahan p50.

### O2. Pada gangguan jaringan (delay konstan), RI dan CI sasaran datar saat *steady state* dan hanya melonjak di jendela transisi

**[FAKTA]** Run statis sah. Nilai = median antar-run [IK 95%]:

| Skenario (n run) | RI injeksi | RI transisi | CI injeksi | CI transisi | p99 *self-time* CP injeksi |
|---|---|---|---|---|---|
| text:net:5 (4) | 0,07 [−0,03; 0,17] | 0,86 [0,85; 0,98] | 1,08 [1,07; 1,08] | 7,6 [7,2; 7,9] | 5,77 ms (normal 0,66) |
| user:net:5 (8) | 0,09 [0,03; 0,12] | 0,85 [0,78; 0,88] | 1,06 [1,06; 1,08] | 1,10 | 5,55 ms (normal 0) |
| S4, text (7) | 0,13 [0,02; 0,20] | 0,78 [0,72; 0,82] | 1,11 [1,09; 1,13] | 7,7 [7,5; 8,2] | 5,97 ms (normal 0,90) |

- Akibatnya akurasi "RI saja" bergantung pada **jendela mana yang dinilai**:
  - Basis B1 (semua jendela pemicu): 0,10 [0,03; 0,14] (text:net:5), 0,14 [0,05; 0,26] (user:net:5), 0,15 [0,13; 0,18] (S4).
  - Basis B2 (jendela pemicu pertama, median t_rel 15,7–16,6 s, yaitu jendela transisi): 0,85, 0,36, dan 0,88.
- Sinyal yang **tetap** menunjuk sasaran pada gangguan jaringan adalah p99 *self-time*:
  - naif: 0,71 [0,56; 0,87] dan 0,97 [0,92; 1,00].
  - p99 *self-time* CP: 0,77 dan 0,97; pada S4 0,70 [0,59; 0,80] vs naif 0,34.
- FIRM tidak pernah memilih sasaran pada gangguan jaringan (0,00) dan diam pada 0,62–0,74 jendela.

**[DUGAAN D2]**
- Delay konstan 5 ms menambah nilai yang **sama** ke setiap trace. Kovarians waktu-sendiri dengan T_CP tidak bertambah, sehingga PCC ≈ 0, dan distribusinya bergeser tanpa melebar, sehingga CI ≈ 1.
- Di jendela transisi, campuran trace sebelum dan sesudah gangguan membentuk distribusi bimodal. Akibatnya RI dan CI melonjak sesaat.
- Jika benar, **RI dan CI pada dasarnya mendeteksi perubahan *variabilitas*, bukan besarnya kontribusi latency.** Ini adalah batas operasional sinyal berbasis korelasi.
- **Uji yang diusulkan:**
  - Bandingkan delay konstan dengan delay ber-*jitter* (`netem delay 5ms 2ms`) pada intensitas rata-rata yang sama, dengan mengubah satu faktor.
  - Pakai jendela lebih pendek atau bergeser agar transisi terpisah. Ini memerlukan trace mentah (celah G4).

### O3. *Throttle ratio* memisahkan gangguan CPU dari non-CPU, tetapi tidak menunjuk penyebab pada gangguan campuran

**[FAKTA]** Run statis sah, Eksp. 3/4/4c (eksperimen utama tidak punya *throttle*):
- **Service sasaran saat injeksi CPU:** median 1,00 pada user (n = 7), url-shorten (2), dan post-storage (5). Pada fase normal median 0 (Q3 ≤ 0,02).
- **Service sasaran saat injeksi jaringan:** 0,00 pada user:net:5 (8) dan pada text di S4 (7).
- **Non-sasaran saat injeksi:** porsi jendela-service dengan *throttle* ≥ 0,5 = **0,000** di semua skenario CPU dan jaringan. Satu-satunya pengecualian adalah lonjakan beban (0,091), dan itu berasal dari compose-post (median 1,00).
- **Akurasi aturan *throttle* (B1):** user:cpu:2 0,96 [0,91; 1,00]; post-storage 0,95 [0,90; 1,00]; url-shorten 1,00 (n = 2). Pada user:net:5, aturan ini diam 1,00.
- **Pada S4,** aturan *throttle* memilih **media** (CPU parsial, bukan penentu latency) di 52/53 jendela. TRIM (RI terbesar = text, lalu gerbang *throttle* text = 0) diam pada 0,79 jendela (B1) dan 1,00 (B2, n = 33).

**[DUGAAN D3]**
- Pemisahan 0 vs 1 terlalu bersih karena gangguan dibuat dengan stress-ng 2 worker penuh pada limit 1 core. Ini sudah dicatat sebagai keterbatasan di pra-registrasi Eksp. 3.
- Batas THR_MIN 0,5 belum pernah diuji pada kekurangan CPU parsial (mis. 1,1–1,5 core).
- **Uji yang diusulkan:** grid intensitas CPU, sama dengan RQ3. Dari grid itu dapat dilihat pada intensitas berapa *throttle* sasaran melewati 0,5 dan apakah itu terjadi sebelum atau sesudah p99 melewati SLO.

### O4. Pemilihan naif (p99 *self-time* semua panggilan) "bocor" ke service anak saat pemanggil kekurangan CPU

**[FAKTA]**
- Pada text:cpu:2 (5 run statis, 40 jendela pemicu), naif memilih text 25×, url-shorten 8×, dan user-mention 7×. Akurasinya 0,62 [0,47; 0,78].
- RI saja dan FIRM sama-sama 1,00.
- Pada post-storage:cpu:2, "RI saja" justru lebih buruk (0,74 [0,62; 0,85]) daripada naif (0,95), dan TRIM mewarisi kelemahan itu (0,74; diam 0,26).

**[DUGAAN D4]**
- Waktu-sendiri dihitung dari durasi span **klien** di pemanggil, termasuk jaringan dan antrean (docstring `jejak_sn.py`). Saat text di-*throttle*, durasi span klien ke url-shorten/user-mention ikut membengkak, sehingga sebagian kelambatan text tercatat sebagai milik anaknya.
- **Uji yang diusulkan:** gunakan span sisi **server** untuk waktu-sendiri dan bandingkan kedua definisi pada run yang sama. Ini memerlukan trace mentah (celah G4).

### O5. Urutan temporal: deteksi hampir selalu tepat satu jendela; yang membedakan kebijakan adalah ketepatan dan besar aksi, bukan kecepatan deteksi

**[FAKTA]** Run sah, 280 run (Gbr. D1, `d-jeda-ringkas.csv`):
- **Jeda t0 → jendela pertama p99 > SLO:**
  - Median 15,3–17,2 s di semua skenario CPU, S4, dan beban. Sebarannya: 241 dari 280 run di 15–18 s, artinya **satu jendela**.
  - Pengecualian ada di user:net:5. Median per kebijakan berkisar 16,9–38,9 s dengan IQR lebar, misalnya statis 23,5 [15,9–31,3] s.
- **Jeda ke aksi pertama.** Untuk naif, naif2, throttle, throttle2, dan trim pada skenario CPU, aksi pertama terjadi **di jendela yang sama** dengan pelanggaran pertama (deteksi→aksi = 0). Aksi tertunda terjadi pada:
  - lokalisasi pada media: 30,4 [15,4–31,1] s;
  - lokalisasi pada text:net:5: 90,6 s;
  - trim pada S4: 54,3 s, dengan 5/7 run tanpa aksi;
  - trim2 pada post-storage: 30,9 s.
- **Pulih setelah pelanggaran pertama (gangguan CPU)**, median:
  - statis 136–151 s, yaitu 15–30 s **sesudah** injeksi berhenti;
  - naif2 pada user 31,3 s; throttle/throttle2 pada user dan post-storage 38,9–46,3 s (throttle pada url-shorten 106,7 s); trim/trim2 46–62 s; lokalisasi pada text/user-mention 60,5–61,0 s; naif (+500m) 45–84 s;
  - lokalisasi pada media 98,2 s (1 dari 5 run tak pulih).
- **Aksi pertama tepat vs salah sasaran** (gangguan CPU, run beraksi): M1 median 0,23 (tepat, n = 81) vs **0,62** (salah, n = 11). Ini sejalan dengan S3 di `korelasi-sn-lanjut` Tugas 1.
- **Waktu aksi pertama vs M1:** Spearman ρ = +0,23 [IK 95% +0,00; +0,44] (n = 92). Hubungannya lemah dan sebaran waktu aksi sempit.
- **Gangguan jaringan:** tidak ada kebijakan yang mempercepat pemulihan. Pada text:net:5, semua kebijakan pulih ≈ 150 s (30 s setelah injeksi berhenti), M1 0,69–0,72.

**[DUGAAN D5]**
- Pada skenario ini, jendela 15 s merupakan batas bawah waktu deteksi. Variasi M1 antarkebijakan pada gangguan CPU lebih ditentukan oleh (i) apakah aksi pertama tepat sasaran dan (ii) berapa banyak aksi +500m/×2 yang diperlukan sampai limit cukup.
- Pemisahan "keputusan → kapasitas efektif" tidak dapat dilakukan karena waktu *resize* berlaku tidak tercatat (celah G1).
- **Uji yang diusulkan:** rekam event Kubernetes (G1), lalu uraikan jeda pulih menjadi deteksi + keputusan + aktuasi + stabilisasi.

### O6. Lonjakan beban: akar permintaan di-*throttle*, tetapi CI-nya justru di bawah ambang

**[FAKTA]** Run statis sah, lonjakan beban (n = 7; Eksp. 4 + 4c), jendela injeksi:
- compose-post-service: *throttle* 1,00, RI 0,77, CI **3,0**.
- 7 dari 10 service lain: CI 60–216 dengan *throttle* 0 (social-graph, url-shorten, user-mention: CI 4,7–5,3).
- Jika compose-post dianggap sasaran, FIRM memilihnya hanya pada 0,24 jendela (n = 49 jendela), sedangkan naif, RI saja, *throttle*, dan TRIM memilihnya pada 1,00.

**[DUGAAN D6]**
- Penyebab yang mungkin: antrean di akar membuat latency service hilir ikut berekor panjang (CI tinggi), sedangkan waktu-sendiri akar naik merata.
- Ini adalah pola yang sama dengan O1, tetapi muncul pada gangguan beban, bukan injeksi.
- n kecil, dan "sasaran" pada skenario ini tidak didefinisikan di pra-registrasi Tugas 1. Karena itu angka ini hanya petunjuk.

## 3. Pola dan anomali yang belum terjelaskan

| ID | Anomali [FAKTA] | Dugaan / tindak lanjut |
|---|---|---|
| A1 | **M2 (waktu pulih Tugas 1) bisa ≈ 1 s** pada user:net:5 (naif2 median 1,6 s; trim2 1,1 s). Penyebabnya, M2 tidak mensyaratkan pelanggaran terjadi lebih dulu. | Untuk Tugas 2, definisi pulih diganti menjadi "pulih setelah pelanggaran pertama" (`t_pulih2`). Pada sel yang sama hasilnya menjadi 106,6 s dan 113,6 s. |
| A2 | **user:net:5 berada di dekat ambang.** p99 CP median saat injeksi 12,2 ms, sedangkan SLO 12,35 ms. M1 statis bimodal: 0,15; 0,15; 0,17; 0,23; 0,25; 0,50; 0,54; 0,83 (n = 8). | Skenario ini adalah kasus *boundary* alami. Varians M1-nya sangat besar (SD hingga 0,38), sehingga cocok sebagai bahan investigasi *boundary*, tetapi buruk sebagai skenario pembanding kebijakan. |
| A3 | **M1 bimodal pada beberapa sel kebijakan**, misalnya user:cpu:2 throttle2: 0,08; 0,17; 0,92. Run cenderung "pulih cepat" atau "tidak pulih sama sekali". | Ringkasan median/rata-rata kurang tepat. Pertimbangkan metrik biner "pulih ≤ X s" dan analisis per mode. |
| A4 | **Banyak run tersensor "tak pulih"**, termasuk statis (text:cpu 2/5, post-storage 3/5, beban 7/7). | Periode pasca-injeksi hanya 60 s (4 jendela), padahal kriteria pulih butuh 3 jendela berturut-turut. Usul: perpanjang pasca-injeksi menjadi ≥ 120 s. |
| A5 | **11 run** punya "pelanggaran pertama" di t_rel 1–2 s, yaitu jendela yang hampir seluruhnya pra-injeksi. Contohnya user:cpu:2 lokalisasi dengan aksi pertama median 9,0 s. | *Baseline* Eksp. 3/4 lebih tinggi (median p99 pra 8,6/7,7 ms vs 5,8 ms di utama), sehingga sesekali sudah melewati SLO sebelum injeksi. Perlu kontrol beban host (G8) dan kriteria O6b yang lebih ketat atau *warm-up* lebih panjang. |
| A6 | ***Baseline* bergeser antareksperimen** (5,8 → 8,6 ms) walaupun konfigurasi sama. | Penyebabnya belum diketahui (*state* database? beban host?). Ini menjadi variabel kontrol yang harus dicatat. Jangan menggabungkan data lintas hari tanpa blok. |
| A7 | **B1 vs B2 berbeda besar** pada RI saja di jaringan (0,10 vs 0,85). | Dijelaskan oleh O2 (jendela transisi). Basis evaluasi harus ditetapkan di pra-registrasi. |

## 4. Variabilitas antar-run dan jumlah repetisi yang dibutuhkan

**Rumus.** n = ⌈(2·1,96·SD/W)²⌉, dengan W = lebar IK 95% yang diinginkan.
- SD dihitung antar-run per sel, dan sel dengan n < 3 tidak dinilai.
- "Konservatif" = memakai batas atas 80% SD (khi-kuadrat), karena SD diestimasi dari hanya 3–8 run.
- Target lebar ditetapkan sebelum melihat hasil bagian ini.

| Metrik | Target W | Sel | n sekarang (median) | SD antar-run: median / P75 / maks | n perlu: median / P75 (SD titik) | n perlu: median / P75 (konservatif) | Sel cukup pada n = 20 (simulasi) |
|---|---|---|---|---|---|---|---|
| Akurasi pemilihan per run (B1) | 0,20 | 40 | 5 | 0,065 / 0,11 / 0,34 | 3 / 9 | 6 / 21 | 0,97 |
| M1 pelanggaran SLO | 0,10 | 56 | 5 | 0,11 / 0,24 / 0,46 | 23 / 90 | 60 / 217 | 0,55 |
| M1 (bila W dilonggarkan ke 0,20) | 0,20 | 56 | 5 | sama | 6 / 23 | 15 / 55 | — |
| Jeda t0 → p99 > SLO | 15 s | 56 | 5 | 0,39 / 6,8 / 39 s | 2 / 4 | 2 / 9 | 0,91 |
| Jeda t0 → aksi pertama | 15 s | 33 | 5 | 0,39 / 7,3 / 40 s | 2 / 4 | 2 / 11 | 0,94 |
| Jeda t0 → pulih (setelah pelanggaran) | 15 s | 44 | 4 | 9,1 / 23,9 / 61 s | 6 / 39 | 19 / 147 | 0,66 |
| CI sasaran (sel median < 10) | 1,0 | 5 | 7 | 0,03 / 0,57 / 0,73 | 2 / 6 | 2 / 10 | 1,00 |

Sel tersulit:
- **Akurasi:** user:net:5/RI saja (SD 0,34 → n 46).
- **M1:** user:cpu:2/throttle2 (SD 0,46 → n 324), user:net:5/naif2 dan trim2 (n ≈ 220).
- **Pulih:** user:net:5/lokalisasi (n 251).

**Usulan n per sel (bahan justifikasi repetisi, RENCANA 3.3).** Angka ini dihitung ulang setelah pilot Tugas 2.

1. **E-utama, observasi pasif (`statis`): 25 run per skenario.**
   - Ukuran ini mencukupi P75 konservatif untuk akurasi (21), jeda deteksi (9), dan CI sasaran (10).
   - Pada simulasi bootstrap, 97% sel akurasi sudah memenuhi W = 0,20 pada n = 20.
   - Dengan 4–5 skenario, totalnya 100–125 run (±10–12 jam, 347 s per run). Jumlah ini sejalan dengan anggaran di RENCANA §3, dan jumlah total run mendekati target 100 dari soal.
2. **E-boundary (grid intensitas): ≥ 10 run per tingkat** untuk kurva CI dan *throttle* (CI: P75 konservatif 10).
   - Di dekat titik potong, akurasi per run mendekati 0,5 dan SD bisa mencapai ±0,34 (setara n ≈ 46 untuk W = 0,20).
   - Karena itu lebih efisien memakai **banyak tingkat dengan 10 run** lalu memodelkan kurva (regresi logistik terhadap intensitas), daripada sedikit tingkat dengan banyak run.
3. **E-komparatif kebijakan (opsional): ≥ 25–30 run per sel bila memakai M1 dengan W = 0,20.**
   - Dengan W = 0,10, kebutuhannya ≥ 60 per sel (median konservatif), dan sel bimodal butuh > 200. Ini tidak realistis sebelum minggu ke-17.
   - Bila tetap dijalankan, batasi ke 2–3 kebijakan × 2 skenario CPU, dan laporkan M1 bersama metrik biner "pulih ≤ 60 s".
4. **Hindari user:net:5 sebagai skenario pembanding kebijakan** (A2), tetapi pakai sebagai titik *boundary*.

Catatan:
- Jendela 15 s **tidak** dihitung sebagai repetisi. Semua n di atas adalah run independen.
- SD diestimasi dari 3–8 run per sel dan sebagian lintas eksperimen dengan *baseline* berbeda (A6). Karena itu, angka n hanya patokan awal, bukan hasil akhir.

## 5. Yang perlu dikonfirmasi oleh eksperimen baru (usulan masukan untuk RQ dan pra-registrasi)

| No | Klaim eksploratif | Uji konfirmatori yang diusulkan | Terkait |
|---|---|---|---|
| K1 | Filter CI gagal (CI < 4) pada sasaran dengan porsi_cp rendah (media, user) dan berhasil pada sasaran dengan porsi_cp tinggi (text, user-mention, url-shorten, post-storage) | E-utama pasif, 25 run/skenario, dengan p50, p99, dan n_cp dicatat. Hipotesis: akurasi FIRM < 0,5 pada media dan user, > 0,9 pada text dan user-mention | O1, RQ1 |
| K2 | Mekanisme CI rendah: efek seleksi/sampel kecil vs "p50 ikut naik" | Satu faktor: intensitas stress-ng (mis. 1,0; 1,2; 1,5; 2,0; 3,0 core) pada media/user. Ukur CI, p50, n_cp, dan CI-semua-trace | D1, RQ3 |
| K3 | RI/CI tidak peka terhadap delay konstan, tetapi peka terhadap variabilitas | Satu faktor: delay 5 ms konstan vs 5 ± 2 ms (*jitter*) pada service yang sama | O2, D2 |
| K4 | *Throttle* ≥ 0,5 memisahkan CPU vs non-CPU dengan sempurna pada stress-ng penuh, tetapi belum diketahui pada kekurangan CPU parsial | Grid intensitas K2 sekaligus mencatat kurva *throttle* | O3, D3 |
| K5 | Deteksi selalu satu jendela; pemulihan ditentukan ketepatan aksi pertama | Rekam event Kubernetes (G1); uraikan jeda pulih | O5, D5, RQ2 |
| K6 | Kebocoran waktu-sendiri ke service anak (naif pada text:cpu) | Bandingkan definisi waktu-sendiri berbasis span klien vs span server (butuh trace mentah, G4) | O4, D4 |

## 6. Keterbatasan

- **n kecil.**
  - Run statis sah per skenario hanya 2–8. url-shorten:cpu:2 hanya punya **2** run statis sah, sehingga IK-nya tidak informatif.
  - Pada sel kebijakan, n setelah O6+O6b turun ke 0–6 (mis. `trim` beban di Eksp. 4: 0).
- **Data yang sudah dilihat.**
  - Semua skenario sudah pernah dianalisis di Tugas 1, dan TRIM dirancang setelah melihat Eksp. 2.
  - O6b, `t_pulih2`, basis B2, dan target W dirumuskan sesudah data ada. Maka seluruh dokumen ini eksploratif.
- **Eksp. 4b terkontaminasi** (host dipakai bermain; p99 pra-gangguan median 30,9 ms) dan **tidak dipakai**. Eksp. 4c adalah pengulangannya dengan image `unique-id` bertambalan.
- **Penggabungan lintas eksperimen** (user:cpu:2, user:net:5, S4 dari Eksp. 3 + 4) mengabaikan pergeseran *baseline* (A6).
- ***Throttle* tidak tersedia di eksperimen utama.** Akibatnya aturan *throttle* dan TRIM tidak dinilai pada text/media/user-mention cpu:2 dan text:net:5.
- **Resolusi 15 s.** Semua jeda bersifat diskret (kelipatan ≈ 15 s). Waktu efektif gangguan per pod dan waktu *resize* berlaku tidak tercatat.
- **Pembulatan log** (RI 3 desimal, CI 2 desimal) dapat mengubah urutan pada nilai seri. Dampaknya nol pada uji replay (839/839 cocok).
- **Lingkungan.** Satu mesin (kind di WSL2), satu endpoint (`compose-post`), beban konstan 200 RPS, dan gangguan sintetis (stress-ng, tc netem). Generalisasi ke sistem produksi tidak dapat diklaim.
- **Bukan bukti kausal.** Hubungan seperti "aksi salah sasaran → M1 lebih tinggi" bersifat observasional. Kebijakan yang berbeda juga berbeda dalam hal lain (langkah, gerbang).

## 7. Ringkasan konsep kunci (persiapan tanya-jawab)

- **Mengapa kontrafaktual dari run statis sah?**
  - Log autoscaler mencatat semua sinyal semua service di setiap jendela, termasuk pada mode statis.
  - Aturan pemilihan Tugas 1 diputar ulang persis (uji U4: 839/839 cocok), sehingga satu run statis bisa menilai enam aturan sekaligus tanpa saling memengaruhi.
- **Mengapa IK per run?** Jendela dalam satu run saling bergantung (gangguan dan keadaan sistem yang sama). Me-*resample* jendela akan membuat IK terlalu sempit.
- **RI vs CI.** RI mengukur seberapa *seiring* kelambatan service dengan latency total, sedangkan CI mengukur seberapa *berekor* kelambatannya. Keduanya mengukur variabilitas, bukan besarnya kontribusi. Itulah sebabnya keduanya bisa "buta" terhadap delay konstan (O2).
- **Mengapa CI media/user rendah?** Ada dua kemungkinan: p50 ikut naik, atau CI dihitung dari ≈ 6 trace yang semuanya lambat (p99 = maksimum). Data Tugas 1 belum bisa memisahkan keduanya, jadi inilah yang akan diuji.
- **Mengapa 25 run per skenario?** Dari SD antar-run, 25 run memberi lebar IK 95% ≤ 0,20 untuk akurasi pada ≥ 75% sel (konservatif), ≤ 15 s untuk jeda deteksi, dan ≤ 1,0 untuk CI di dekat ambang.
