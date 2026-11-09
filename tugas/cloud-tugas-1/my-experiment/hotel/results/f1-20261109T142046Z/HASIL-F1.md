# Hasil F1 — Kapasitas Hotel Reservation (9 Nov 2026)

**Setelan:** 19 pod, 1 replika per service, limit CPU 1 core per container (bawaan DeathStarBench), `JAEGER_SAMPLE_RATIO=0.1`, skrip beban asli `mixed-workload_type_1.lua`, wrk2 `-D exp -t 4 -c max(4, ⌈R/20⌉) -L`, 60 s per langkah + jeda 30 s, 3 ulangan, SUT di-*reset* (restart berurutan) sebelum setiap ulangan. Mulai 14:20:46 UTC, selesai 15:26:32 UTC (`setelan.txt`).
**Definisi knee dan SLO** ditetapkan di `analisis/f1.py` sebelum data dilihat.

## Data per langkah

| RPS diminta | tercapai (u1/u2/u3) | p50 median (ms) | p99 (u1/u2/u3, ms) | CPU host |
|---|---|---|---|---|
| 100 | 100 / 100 / 100 | 1.73 | 6.86 / 6.85 / 6.59 | 4% |
| 200 | 199 / 199 / 199 | 1.50 | 6.38 / 6.26 / 6.44 | 6% |
| 300 | 298 / 298 / 298 | 1.47 | 6.55 / 6.81 / 6.44 | 8% |
| 400 | 398 / 398 / 398 | 1.49 | 6.48 / 6.45 / 6.62 | 9% |
| 500 | 499 / 499 / 499 | 1.50 | 6.91 / 6.81 / 6.99 | 11% |
| 600 | 597 / 597 / 597 | 1.52 | 7.57 / 7.36 / 7.33 | 13% |
| 650 | 642 / 644 / 645 | 1.52 | 7.76 / 7.59 / 7.78 | 14% |
| 700 | 698 / 698 / 698 | 1.53 | 8.32 / 8.44 / 8.17 | 15% |
| 750 | 635 / 744 / 744 | 1.61 | 10,600 / 16.85 / 8.90 | 16% |
| 800 | 591 / 650 / 782 | 5,330 | 17,780 / 14,540 / 1,700 | 16% |
| 850 | 602 / 637 / 641 | 8,070 | 18,500 / 18,480 / 17,300 | 16% |
| 900 | 595 / 644 / 640 | 9,070 | 21,890 / 19,330 / 19,630 | 16% |
| 1000 | 593 / 618 / 639 | 13,410 | 25,950 / 24,490 / 23,710 | 16% |

Tidak ada restart pod, kegagalan wrk2, *timeout*, atau respons non-2xx di seluruh 39 langkah. CPU host maksimum 17%, jauh di bawah ambang pengecualian O6 (80%).

## Temuan

1. **Knee = 750 RPS** (median; per ulangan 700 / 750 / 750). Batas "sehat": p99 ≤ 3 × 6,85 ms = 20,55 ms dan throughput ≥ 98%.
2. **Transisinya tajam.** p99 naik pelan dari 6,9 ms (100 RPS) ke 8,3 ms (700 RPS), lalu melonjak ke detik hanya 50 RPS kemudian. Di 750–800 RPS hasil antarulangan sangat berbeda (p99 9 ms vs 10,6 s), sehingga daerah ini tidak stabil dan tidak boleh dipakai sebagai beban eksperimen.
3. **Di atas knee, throughput turun (*congestion collapse*).** Throughput tercapai jatuh ke ~590–650 RPS, lebih rendah dari kapasitas di 700 RPS. Antrean menumpuk, bukan sekadar tertahan di kapasitas maksimum.
4. **Service yang jenuh lebih dulu: `reservation`, karena limit CPU.** Median CPU dan rasio periode ter-*throttle*:

   | RPS | reservation | frontend | search |
   |---|---|---|---|
   | 400 | 0,30 core, 0% | 0,35 core, 0% | 0,22 core, 0% |
   | 700 | 0,67 core, 3% | 0,61 core, 0% | 0,38 core, 0% |
   | 750 | 0,73 core, 11% | 0,65 core, 0% | 0,34 core, 0% |
   | 800 | **1,00 core, 100%** | 0,47 core, 0% | 0,34 core, 0% |

   Throttling sudah mulai (11%) sebelum rata-rata CPU mencapai limit, karena pemakaian CPU bersifat *bursty* dalam periode CFS 100 ms.
5. **Celah G2 tidak muncul.** Bottleneck adalah resource fisik (kuota CPU), bukan lock atau pool koneksi. Sesuai §3 desain ("tidak boleh dipaksakan"), G2 **tidak diuji** di Hotel Reservation dan cukup dicatat sebagai keterbatasan.

## Keputusan untuk E2–E5 (dari aturan yang ditetapkan sebelumnya)

| Parameter | Nilai | Dasar |
|---|---|---|
| Beban 50% knee | **370 RPS** | 0,5 × 750, dibulatkan ke bawah |
| Beban 70% knee | **520 RPS** | 0,7 × 750, dibulatkan ke bawah |
| SLO p99 end-to-end | **12,96 ms** (≈ 13 ms) | 2 × median p99 pada 400 RPS (6,48 ms), langkah terdekat dengan 50% knee |

## Keterbatasan

- Langkah ramp naik berurutan (tidak diacak) karena tujuannya mencari knee; SUT di-*reset* di awal setiap ulangan. Data reservasi bertambah selama ulangan (lihat `langkah.csv` kolom `reservasi_sesudah`).
- Satu laptop: node kind berbagi CPU host. Isolasi wrk2 hanya di level Kubernetes.
- Sampling Jaeger 0,1 selama F1; overhead-nya diukur terpisah (F1b).

## Sampling Jaeger (F1b)

Data: `../f1-sampling-20261109T160020Z/` (wrk2 dengan patch P10). Beban 520 RPS (70% knee), 3 ulangan per nilai, urutan acak (seed 20261109), SUT di-*reset* sebelum setiap run, 9/9 run sukses tanpa restart. Percobaan pertama (`../f1-sampling-20261109T152709Z/`, wrk2 tanpa patch) dihentikan sebagai acuan karena 2 dari 9 run gagal akibat *crash* wrk2 (P10); datanya tetap disimpan.

| Sampling | p50 (ms) | p99 (ms) | p99,9 (ms) | CPU 8 service (core) | CPU Jaeger (core) |
|---|---|---|---|---|---|
| 0,01 (bawaan) | 1,51 (1,48–1,53) | 6,51 (6,49–6,58) | 9,06 (8,57–9,52) | 1,77 (1,71–1,81) | 0,003 |
| 0,1 | 1,48 (1,46–1,53) | 6,59 (6,42–6,60) | 9,11 (8,80–9,70) | 1,79 (1,60–1,84) | 0,009 |
| 1,0 | 1,61 (1,60–1,62) | 6,82 (6,80–7,02) | 9,90 (9,85–10,06) | 1,82 (1,65–1,90) | 0,077 |

Nilai = median (min–maks) dari 3 run. *Throughput* tidak dibandingkan karena wrk2 *open-loop* dengan laju tetap (519,3 RPS di semua run).

- **0,1 vs 0,01:** selisih p99 +0,08 ms (+1,2%), dan rentang ketiga run saling tumpang-tindih. Dengan n = 3, **overhead tidak bisa dibedakan dari variasi antarrun.**
- **1,0 vs 0,01:** p50 +0,10 ms (+6,6%) dan p99 +0,31 ms (+4,8%), dengan rentang yang tidak tumpang-tindih. Overhead terukur, walaupun tetap kecil.

**Keputusan: `JAEGER_SAMPLE_RATIO = 0,1`** untuk E2–E5. Catatan kejujuran: aturan pemilihan ini tidak ditulis sebelum data dilihat. Alasannya: (1) overhead tidak terdeteksi terhadap bawaan; (2) jumlah *trace* cukup untuk RI/CI. Pada 370–520 RPS, sampling 0,1 menghasilkan ~555–780 *trace* per jendela 15 detik, sedangkan 0,01 hanya ~55–78, terlalu sedikit untuk p99 per service yang stabil.
