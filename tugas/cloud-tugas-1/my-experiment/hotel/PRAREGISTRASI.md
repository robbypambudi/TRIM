# Pra-registrasi Eksperimen Utama (aturan O1)

**Status:** dikunci dengan commit git **sebelum** data eksperimen utama diambil. Perubahan sesudahnya hanya boleh ditulis sebagai "analisis tambahan" dan dipisahkan dari hasil utama.
**Tanggal:** 10 Nov 2026. **Dasar:** `../DESAIN-FIRM-hotel.md`, hasil F1 (`results/f1-20261109T142046Z/HASIL-F1.md`), pilot injeksi (`results/pilot-injeksi-20261109T184127Z/`).

## 1. Pertanyaan penelitian

> Saat satu microservice terganggu, apakah memilih service yang diberi resource **dengan lokalisasi ala FIRM** (RI/CI dari critical path) menghasilkan pelanggaran SLO lebih sedikit daripada **cara naif** (service dengan p99 self-time terbesar) dan **HPA berbasis CPU**, tanpa biaya CPU yang lebih besar?

## 2. Kebijakan yang dibandingkan

| Kode | Cara memilih | Aksi | Pemicu |
|---|---|---|---|
| `statis` | tidak ada | tidak ada | — |
| `hpa50`, `hpa70` | HPA Kubernetes per service (5 service sasaran) | tambah replika, maks 3 | rata-rata CPU pod > 500m / 700m |
| `naif` | p99 self-time terbesar | limit CPU +500m in-place, maks 3000m | p99 trace `/hotels` per 15 s > 17,92 ms |
| `lokalisasi` | di antara service dengan CI ≥ 5,0, RI terbesar | sama dengan `naif` | sama dengan `naif` |

`naif` dan `lokalisasi` hanya berbeda pada cara memilih service. Turun: limit dikurangi 500m setelah 4 jendela berturut-turut dengan p99 < 0,5 × 17,92 ms. Batas resource per service sama untuk semua kebijakan (3 core).

**Asal setiap ambang (ditetapkan dari data latih, bukan data uji, O3):**
- **17,92 ms** = 2 × median p99 trace `/hotels` pada jendela pra-injeksi pilot (8,96 ms). Ini aturan yang sama dengan SLO F1 (2 × p99 dasar), diterapkan pada metrik trace.
- **CI_MIN 5,0** = persentil ke-95 CI semua service di luar jendela injeksi pilot (4,7), dibulatkan ke atas.
- **500m / 700m HPA** = 50% / 70% dari limit 1 core (O2: dua setelan).

## 3. Rancangan

- Beban tetap **370 RPS** (50% knee F1), wrk2 skrip asli, patch P10.
- Satu run: reset → pasang kebijakan → warm-up 60 s @100 RPS → 225 s beban (45 s normal, **120 s injeksi**, 60 s pemulihan).
- **Skenario injeksi:**
  - `geo:cpu:2`, `rate:cpu:2` (dipakai di pilot)
  - **`reservation:cpu:2` (tidak pernah dilihat di pilot; uji generalisasi)**
  - `geo:net:2` (delay 2 ms, gangguan non-CPU)

  CPU = stress-ng 2 worker penuh di dalam container. Gangguan mengenai **semua pod** service sasaran, termasuk replika baru.
- 4 skenario × 5 kebijakan × **5 ulangan = 100 run**. Urutan diacak per blok ulangan (seed 20261110, `urutan.txt`).
- Analisis: `analisis/utama.py` (di-commit bersama dokumen ini).

## 4. Metrik (definisi lengkap di docstring `analisis/utama.py`)

| Kode | Metrik | Arah lebih baik |
|---|---|---|
| M1 | porsi jendela 15 s yang melanggar SLO (injeksi + 60 s) | kecil |
| M2 | waktu pulih sejak injeksi mulai (tersensor bila tidak pulih) | kecil |
| M3 | biaya CPU tambahan: ∫(limit × replika − 5 core) dt | kecil |
| M4 | p99 end-to-end wrk2 seluruh run | kecil |
| M5 | akurasi pemilihan service saat beraksi (naif, lokalisasi) | besar |

Perbandingan: berpasangan per (skenario, ulangan). Selisih median + IK bootstrap 95%. "Berbeda" hanya bila IK tidak memuat 0.

## 5. Hipotesis dan kriteria

| H | Pernyataan | Didukung bila |
|---|---|---|
| H1 | Pada `geo:net:2`, HPA tidak menambah replika dan tidak menurunkan M1 dibanding `statis` | replika akhir tetap 1 di semua run `hpa*` dan IK selisih M1 (`hpa70`−`statis`) memuat 0 |
| H2 | Pada skenario CPU, `lokalisasi` menurunkan M1 dibanding `statis` dan `hpa70` | IK selisih M1 < 0 di ketiga skenario CPU |
| H3 | `lokalisasi` lebih baik dari `naif` (pertanyaan inti) | IK selisih M1 (`lokalisasi`−`naif`) < 0 di minimal satu skenario, dan tidak > 0 di skenario lain |
| H4 | Biaya CPU `lokalisasi` tidak lebih besar dari `hpa70` | IK selisih M3 (`lokalisasi`−`hpa70`) tidak > 0 di skenario CPU |
| H5 | Pada `geo:net:2`, `lokalisasi` beraksi lebih jarang daripada `naif` (CPU tidak bisa mengatasi delay jaringan, sehingga aksi = pemborosan) | median jumlah aksi `lokalisasi` < `naif` dan M3 `lokalisasi` < `naif` (IK) |

**Prediksi jujur dari pilot (ditulis sebelum data utama):** pada gangguan CPU, kedua cara memilih service yang sama (20/20 jendela pilot), sehingga **H3 kemungkinan tidak didukung** untuk skenario CPU. Perbedaan yang diharapkan hanya pada `geo:net:2`: CI service sasaran turun ke ~1,3, sehingga `lokalisasi` tidak beraksi (H5). Hasil apa pun dilaporkan (O8).

## 6. Pengecualian run (O6)

Run dikeluarkan hanya bila wrk2 gagal (kode ≠ 0) atau ada restart pod. Run yang dikeluarkan tetap dicantumkan beserta alasannya. Run yang dikeluarkan **tidak** diganti dengan run baru, kecuali bila semua kebijakan pada blok ulangan yang sama ikut diulang.

## 7. Keterbatasan yang sudah diketahui

- Satu aplikasi dan satu mesin; beban konstan.
- Pilot hanya memberi 29 jendela injeksi, jadi ambang bisa kurang stabil.
- Pemicu `naif`/`lokalisasi` memakai p99 trace (sampling 10%), sedangkan HPA memakai CPU. Perbedaan sinyal ini adalah bagian dari yang dibandingkan.
- In-place resize mengubah limit, sedangkan HPA menambah replika: jenis aksinya berbeda. Biaya (M3) dihitung dengan satuan yang sama (core-detik).
