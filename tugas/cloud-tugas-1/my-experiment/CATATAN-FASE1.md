# Catatan Fase 1: uji kelayakan (go/no-go)

Tanggal: 20 Okt 2026. Cluster lokal `mylab99`, namespace `rekap-suara`. Syarat go ditetapkan di `DESAIN.md` §6 sebelum data diambil. Skrip penilaiannya adalah `analisis/go_nogo.py`.

## 1. Batch 1: 2 pod agregasi, ramp 10→500 RPS (300 detik)

**Run** (00:18–00:43 UTC): `f1-ramp-A1-…001847Z-r1`, `…002450Z-r2`, `f1-ramp-A3-…003119Z-r1`, `…003718Z-r2`. Keluaran analisis ada di `analisis/output-fase1/`.

**Ringkasan:**

| | A1 (satu baris nasional) | A3 (tertunda) |
|---|---|---|
| Knee (throughput < 90% target) | 275 RPS (kedua ulangan) | 325 RPS (kedua ulangan) |
| Throughput sukses setelah 325 RPS | **0**, semua request kena timeout 5 detik | 158–300 req/s |
| p95 lock wait | 0,5–0,9 ms → 370–410 ms di sekitar knee | tidak ada lock |
| Sesi DB di sekitar knee | rata-rata 14–15 menunggu *lock*, ±0,8 *idle in transaction* | – |

**Penilaian syarat:**
- **S1 lolos.** Selisih ≥ 30% terjadi di 10 bin berurutan, mulai 250 RPS.
- **S2 lolos.** Lock wait naik 450–750×.
- **S3 tidak lolos.** CPU pod agregasi di jendela [knee − 15 s, knee + 45 s] mencapai 0,44–0,46 core, di atas ambang 0,35 core (70% limit). CPU postgres maksimum 0,37 core, jauh di bawah ambang 1,4 core.

**Keputusan menurut aturan: belum GO.** Sesuai `DESAIN.md` §6, pod agregasi dinaikkan dari 2 ke 4, lalu uji diulang (batch 2).

**Pengamatan tambahan** (analisis setelah data terlihat, bukan bagian dari syarat):
- Pada bin 275 RPS, CPU per pod A1 (0,35–0,40) hampir sama dengan A3 (0,33–0,35). Pada CPU yang sama, A3 masih melayani semua request (287 req/s), sedangkan A1 sudah turun ke 170–243 req/s dengan antrean pool hampir 1 detik.
- Jendela S3 sampai +45 detik ikut menangkap CPU sesudah kolaps. CPU memang naik di kedua mode setelah titik itu.
- Setelah kolaps, CPU postgres A1 malah turun ke 0, padahal 18–19 sesi menunggu lock. Pemegang lock berstatus *idle in transaction*: ia menunggu thread aplikasinya, yang kalah berebut CPU dan GIL dengan ribuan thread lain. Lock dan CPU saling memperburuk; ini bukan sekadar "lock lambat".

## 2. Masalah prosedur yang ditemukan di batch 1, dan perbaikannya

| Temuan | Bukti | Dampak | Perbaikan |
|---|---|---|---|
| **Request zombie:** server tetap memproses request yang sudah ditinggal klien selama 15–35 detik setelah loadgen berhenti | `rate(rekap_request_seconds_count)` > 0 sampai +35 detik; A3 r2 masih punya 62 delta saat dicek | Sebagian request tercatat setelah TRUNCATE run berikutnya. Total A1 r2 meleset 294 suara, A3 r2 meleset 11.620 suara (= 62 delta tertunda). Jendela pengukuran tetap bersih karena terpisah oleh warm-up 30 detik. | `jalankan.sh` menunggu sampai server tenang, lalu mencatat `detik_sampai_tenang`. `reset.sql` dibuat satu transaksi. |
| **OOMKilled:** satu pod agregasi melewati limit 256Mi | `lastState.terminated.reason = OOMKilled`, 00:29:58Z; sekitar detik ke-270 dari A1 r2 (target ±450 RPS) | Hanya fase setelah kolaps pada A1 r2 | Setiap run dimulai dengan pod baru (`rollout restart`). Limit tidak diubah, karena OOM saat *overload* adalah bagian dari perilaku yang diamati. |
| **Urutan acak tidak efektif:** seed 20261020 menghasilkan A1, A1, A3, A3 | `results/fase1-urutan.txt` | Pergeseran kondisi mesin bisa menumpuk di satu mode | Batch berikutnya memakai urutan ABBA (A1, A3, A3, A1) |
| **Bug analisis:** `dropna()` membuang semua baris lock wait | kolom `series` kosong | Tampil `nan` | `dropna(subset=["value"])` |

## 3. Batch 2: 4 pod agregasi, ramp 10→696 RPS (420 detik, kemiringan sama)

**Run** (00:49–01:28 UTC, urutan ABBA): `f1-ramp-4pod-A1-…004913Z-r1`, `f1-ramp-4pod-A3-…005908Z-r1`, `…010834Z-r2`, `f1-ramp-4pod-A1-…011755Z-r2`. Keluaran analisis ada di `analisis/output-fase1-4pod/`.

Kualitas data:
- Total suara konsisten di keempat run, dan tidak ada delta yang tertunda.
- Tidak ada pod yang restart.
- Lama sampai server tenang: A1 16 detik, A3 26–31 detik.

**Penilaian syarat:**
- **S1 lolos.** Selisih ≥ 30% terjadi di 18 bin berurutan, mulai 250 RPS.
- **S2 lolos.** Lock wait p95 naik dari 0,5 ms ke 790–810 ms, atau sekitar 1.500×.
- **S3 lolos.** CPU pod agregasi maksimum 0,28 core (< 0,35), dan CPU postgres maksimum 0,45 core (< 1,4).

**Keputusan: GO.**

## 4. Kesimpulan Fase 1

| | 2 pod agregasi | 4 pod agregasi | Perubahan |
|---|---|---|---|
| Knee A1 | 275 / 275 RPS | 300 / 275 RPS | **hampir tidak bergeser** |
| Knee A3 | 325 / 325 RPS | 500 / 525 RPS | **+55–60%** |
| CPU per pod agregasi di knee A1 | 0,35–0,40 core | ±0,28 core | turun, tetapi knee tetap |
| Sesi DB menunggu lock setelah knee A1 | 14–19 dari ±20 koneksi | 28–39 dari ±40 koneksi | hampir semua koneksi pool ikut mengantre |
| Throughput A1 setelah kolaps | 0 | 0 | menambah pod tidak mencegah kolaps |

**Yang dapat disimpulkan:**
1. **Pada A1, bottleneck-nya adalah lock baris total, dan lock ini tidak bisa diatasi dengan menambah pod.** Menggandakan pod agregasi menggandakan kapasitas CPU, tetapi knee A1 tetap di 275–300 RPS. Di titik itu CPU per pod hanya ±0,28 core. Menambah pod hanya menambah jumlah koneksi yang ikut mengantre lock (dari ±20 menjadi ±40).
2. **Pada A3, bottleneck-nya CPU agregasi, dan CPU bisa di-scale.** Knee A3 naik dari 325 ke 500–525 RPS, dan CPU per pod A3 mencapai limit 0,5 core saat kolaps. Inilah perpindahan bottleneck yang ingin diteliti: setelah lock dihilangkan, bottleneck pindah ke sumber daya yang bisa di-scale.
3. **Kegagalannya berupa kolaps, bukan sekadar lambat.** Setelah knee, throughput sukses A1 jatuh ke 0. Semua request menunggu lebih dari 5 detik, ditinggal klien, tetapi tetap diproses server (request zombie).
4. **Implikasi untuk HPA (hipotesis untuk E4, belum diuji):**
   - Utilisasi HPA dihitung terhadap *request* CPU (100m). CPU ±0,28 core berarti utilisasi sekitar 280%, sehingga HPA berbasis CPU kemungkinan besar akan **menambah pod agregasi**.
   - Batch 2 menunjukkan tindakan itu tidak menolong. Jadi bentuk kegagalan yang diperkirakan adalah "HPA salah sasaran", bukan "HPA diam".

**Batasan:**
- Hanya 2 ulangan per mode, dan ramp dari batch 1 dan batch 2 berbeda panjangnya (kemiringannya sama).
- Ambang S3 dinilai dengan jendela [knee − 15 s, knee + 45 s] dari `rate()` 45 detik. Ini sudah ditetapkan sebelumnya; analisis per bin di §1 hanya pelengkap.
- Ini baru satu service (agregasi) tanpa rantai tps → validasi. Pengaruh ketergantungan antar-service baru diuji di Fase 2.

**Angka untuk fase berikutnya** (`DESAIN.md` §6):
- Knee A1 ≈ 275–300 RPS.
- `R_max` (puncak ramp E1) ≈ 2× knee ≈ 600 RPS.
- `B` (puncak burst) ≈ 1,5–2× knee ≈ 450–550 RPS.
