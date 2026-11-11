# Pra-registrasi Eksperimen Utama Social Network (aturan O1)

**Status:** dikunci dengan commit git **sebelum** data eksperimen utama diambil. Perubahan sesudahnya hanya boleh ditulis sebagai "analisis tambahan" dan dipisahkan dari hasil utama.
**Tanggal:** 10 Nov 2026. **Dasar:** `../hotel/PRAREGISTRASI.md` (rancangan sama), hasil F1 (`results/f1-20261110T150643Z/knee.txt`), pilot injeksi (`results/pilot-injeksi-20261110T160833Z/`, diringkas dengan `analisis/pilot.py`).

## 0. Mengapa aplikasi kedua

Di Hotel, `naif` dan `lokalisasi` selalu memilih service yang sama, karena alur `/hotels` hampir berurutan: service yang lambat pasti ada di *critical path*. FIRM dirancang untuk alur dengan panggilan **paralel**. Di alur paralel, service yang lambat belum tentu menentukan *latency* akhir. Endpoint `POST /wrk2-api/post/compose` pada Social Network (DeathStarBench, commit 6ecb097) memiliki dua tahap:

- **Tahap 1, paralel:** user, text, unique-id, dan media. Di dalam text, url-shorten dan user-mention juga paralel.
- **Tahap 2, berurutan:** post-storage → user-timeline → home-timeline (→ social-graph). Urutan ini mengikuti `std::launch::deferred` di `ComposePostHandler.h`.

Pertanyaan, kebijakan, metrik, dan aturan pengecualian **sama dengan Hotel**. Bedanya hanya pada aplikasi, ambang (dihitung ulang dengan aturan yang sama), dan skenario injeksi.

## 1. Pertanyaan penelitian

> Saat satu microservice terganggu, apakah memilih service yang diberi resource **dengan lokalisasi ala FIRM** (RI/CI dari critical path) menghasilkan pelanggaran SLO lebih sedikit daripada **cara naif** dan **HPA berbasis CPU**, tanpa biaya CPU yang lebih besar?

## 2. Kebijakan yang dibandingkan

| Kode | Cara memilih | Aksi | Pemicu |
|---|---|---|---|
| `statis` | tidak ada | tidak ada | — |
| `hpa50`, `hpa70` | HPA Kubernetes per service (11 service sasaran) | tambah replika, maks 3 | rata-rata CPU pod > 500m / 700m |
| `naif` | service dengan p99 *self-time* "all" terbesar (semua panggilan, tanpa melihat critical path; setara dasbor latency per service) | limit CPU +500m in-place, maks 3000m | p99 trace critical path per 15 s > **12,35 ms** |
| `lokalisasi` | di antara service dengan CI ≥ **4,0**, pilih RI terbesar (RI dan CI dari critical path, FIRM Alg. 1) | sama dengan `naif` | sama dengan `naif` |

Satu-satunya perbedaan `naif` dan `lokalisasi` adalah cara memilih service. Aturan turun sama dengan Hotel: limit dikurangi 500m setelah 4 jendela berturut-turut dengan p99 < 0,5 × SLO.

**Asal setiap ambang.** Semua dihitung dari data pilot (data latih) dengan aturan Hotel, lewat `analisis/pilot.py`:
- **SLO_MS 12,35 ms** = 2 × median p99 critical path pada 27 jendela pra-injeksi pilot (6,18 ms).
- **CI_MIN 4,0** = persentil ke-95 CI semua service (CI > 0) di luar jendela injeksi pilot (3,81; n = 416), dibulatkan ke atas ke kelipatan 0,5.
- **Beban 200 RPS** = 50% knee F1. Knee median = 400 RPS, rentang 400–500.
  - *Penyimpangan F1 (dicatat sesudah data dilihat):* langkah 50 RPS hanya mencapai 47,88 RPS di ketiga ulangan. Nilainya identik di setiap ulangan, jadi ini artefak awal-run wrk2, bukan beban berlebih.
  - Langkah itu diperlakukan sebagai pemanasan, sehingga aturan knee dihitung mulai 100 RPS, sama dengan langkah terendah Hotel (lihat docstring `analisis/f1.py`).
  - SLO end-to-end F1 = 18,34 ms. Angka ini hanya dilaporkan; pemicu autoscaler memakai SLO trace di atas.
- **HPA 500m / 700m** = 50% / 70% dari limit 1 core.

## 3. Rancangan

- Beban tetap **200 RPS**, skrip wrk2 `compose-post.lua` asli.
- Satu run: reset (`scripts/reset-social.sh`) → pasang kebijakan → warm-up 60 s @50 RPS → 225 s beban (45 s normal, **120 s injeksi**, 60 s pemulihan).
- **Skenario injeksi.** CPU = stress-ng 2 worker penuh di dalam container, mengenai semua pod service sasaran. Skenario dipilih supaya mencakup tiga posisi di graf panggilan:

| Skenario | Posisi | Di pilot? |
|---|---|---|
| `text:cpu:2` | tahap 1, cabang terpanjang (biasanya di critical path) | ya |
| `media:cpu:2` | tahap 1, paralel, biasanya **tidak** di critical path (RI = 0 saat normal) | ya |
| **`user-mention:cpu:2`** | paralel bertingkat di dalam text | **tidak (uji generalisasi)** |
| `text:net:5` | delay jaringan 5 ms (gangguan non-CPU) | ya |

  Delay 2 ms (dipakai di Hotel) tidak memicu aksi sama sekali di pilot (0/5 jendela melewati SLO), sehingga di sini dipakai 5 ms.
- 4 skenario × 5 kebijakan × **5 ulangan = 100 run**. Urutan diacak per blok ulangan dengan seed 20261110 (`urutan.txt`).
- Perintah: `SKENARIO="text:cpu:2 media:cpu:2 user-mention:cpu:2 text:net:5" RPS=200 SLO_MS=12.35 CI_MIN=4.0 sh scripts/run-utama.sh results/utama-<waktu>`.
- Analisis memakai `analisis/utama.py`, yang di-commit bersama dokumen ini.

## 4. Metrik

Metrik sama dengan Hotel; definisi lengkap ada di docstring `analisis/utama.py`.

| Kode | Metrik | Arah lebih baik |
|---|---|---|
| M1 | porsi jendela 15 s yang melanggar SLO (injeksi + 60 s) | kecil |
| M2 | waktu pulih sejak injeksi mulai (tersensor bila tidak pulih) | kecil |
| M3 | biaya CPU tambahan: ∫(limit × replika − 11 core) dt | kecil |
| M4 | p99 end-to-end wrk2 seluruh run | kecil |
| M5 | akurasi pemilihan service saat beraksi (naif, lokalisasi) | besar |

Perbandingan dilakukan berpasangan per (skenario, ulangan): selisih median + IK bootstrap 95%. "Berbeda" hanya bila IK tidak memuat 0.

## 5. Hipotesis dan kriteria

| H | Pernyataan | Didukung bila |
|---|---|---|
| H1 | Pada `text:net:5`, HPA tidak menurunkan M1 dibanding `statis` | IK selisih M1 (`hpa70`−`statis`) memuat 0 |
| H2 | Pada skenario CPU, `lokalisasi` menurunkan M1 dibanding `statis` dan `hpa70` | IK selisih M1 < 0 di ketiga skenario CPU |
| H3 | `lokalisasi` lebih baik dari `naif` (pertanyaan inti) | IK selisih M1 (`lokalisasi`−`naif`) < 0 di minimal satu skenario, dan tidak > 0 di skenario lain |
| H4 | Biaya CPU `lokalisasi` tidak lebih besar dari `hpa70` | IK selisih M3 (`lokalisasi`−`hpa70`) tidak > 0 di skenario CPU |
| H5 | Pada `text:net:5`, `lokalisasi` beraksi lebih jarang daripada `naif` | median jumlah aksi `lokalisasi` < `naif` dan M3 `lokalisasi` < `naif` (IK) |

**Prediksi jujur dari pilot** (ditulis sebelum data utama; jendela yang beraksi = p99 critical path > SLO):

| Skenario pilot | `naif` benar | `lokalisasi` benar | `lokalisasi` tidak beraksi |
|---|---|---|---|
| text:cpu:2 | 4/4 | 4/4 | 0 |
| media:cpu:2 | 4/4 | 0/4 (memilih user-mention) | 1 |
| unique-id:cpu:2 | 4/4 | 0/4 | 1 |
| user:cpu:2 | 4/4 | 0/4 | 3 |
| text:net:5 | (CPU tidak menolong) | — | 4/5 |

- Saat service paralel diberi beban CPU penuh, service itu **memang** menjadi critical path (RI ≈ 0,99). Namun CI-nya rendah (1,6–3,8), karena lambatnya merata (p50 ikut naik), sehingga rasio p99/p50 kecil.
- Akibatnya, filter CI ≥ 4,0 menyingkirkan service yang sebenarnya bermasalah. Ini berbeda dari asumsi FIRM bahwa gangguan selalu tampak sebagai variabilitas tinggi.
- Maka **H3 kemungkinan tidak didukung, dan bisa terbalik** (`naif` lebih baik) pada `media:cpu:2`. Pada `text:cpu:2`, keduanya diperkirakan setara. Untuk `user-mention:cpu:2` tidak ada prediksi.
- H5 diperkirakan didukung.
- Hasil apa pun tetap dilaporkan (O8). Algoritma **tidak** diubah untuk "memperbaiki" temuan ini sebelum run utama, karena itu berarti menyetel metode pada data yang sama dengan yang dipakai untuk menilainya.

**Analisis tambahan yang sudah direncanakan** (dipisahkan dari hasil utama):
- Dari log autoscaler (RI, CI, p99 per service per jendela), dihitung pilihan kontrafaktual **"RI saja" (tanpa filter CI)**. Tujuannya mengukur seberapa besar kesalahan berasal dari filter CI.
- Analisis ini hanya mengukur akurasi pemilihan, bukan efek ke SLO.

## 6. Pengecualian run (O6)

Run dikeluarkan hanya bila wrk2 gagal (kode ≠ 0) atau ada restart pod. Run yang dikeluarkan tetap dicantumkan beserta alasannya. Run yang dikeluarkan **tidak** diganti dengan run baru, kecuali bila semua kebijakan pada blok ulangan yang sama ikut diulang.

## 7. Keterbatasan yang sudah diketahui

- **Lingkungan:** satu mesin (kind di WSL2), beban konstan, satu endpoint (compose-post).
- **Pod wrk2:** berada di node worker3 bersama sebagian service sasaran, sehingga generator beban ikut berebut CPU node.
- **Data pilot:** hanya 1 run per skenario (4–5 jendela injeksi per skenario), sehingga ambang dan prediksi bisa kurang stabil.
- **Trace:** sampling Jaeger 0,1 (sekitar 270–310 trace per jendela 15 s pada 200 RPS).
- **Reset:** tidak me-restart database user, social-graph, dan media. Isinya hanya dibaca oleh compose-post.
- **Jenis aksi berbeda:** in-place resize mengubah limit, sedangkan HPA menambah replika. Biaya (M3) dihitung dengan satuan yang sama, yaitu core-detik.
