# Penyesuaian terhadap manifest DeathStarBench Hotel Reservation

Sumber: DeathStarBench commit `6ecb097` (27 Jun 2024), `hotelReservation/kubernetes/`. Manifest asli tidak diubah. `gen_manifests.py` membuat `generated/` dengan penyesuaian di bawah.

| # | Penyesuaian | Alasan | Pengaruh ke perilaku SUT |
|---|---|---|---|
| P1 | Image service dibangun dari source commit yang sama (`hotel-reservation-inj:6ecb097`), bukan `deathstarbench/hotel-reservation:latest` | tag `latest` bisa berubah, sehingga tidak reproduksibel | tidak ada; kode sama dengan commit |
| P2 | Image tersebut ditambah `stress-ng` dan `iproute2` (Dockerfile.injektor), dan dipakai **semua** 8 service | injektor harus berada di dalam container sasaran (FIRM, hlm. 814); semua service memakai image yang sama supaya seragam | ukuran image bertambah; tidak ada proses tambahan yang berjalan kecuali saat injeksi |
| P3 | `command: ./geo` → `geo` | binari `go install` ada di `/go/bin` (PATH), bukan di WORKDIR | tidak ada |
| P4 | `JAEGER_SAMPLE_RATIO=0.1` (bawaan 0,01) | butuh *span* cukup untuk RI/CI. Nilai final ditetapkan di F1 setelah overhead diukur | overhead tracing; diukur di F1 |
| P5 | `NET_ADMIN` pada container service | tc netem untuk injeksi delay jaringan | tidak ada kecuali saat injeksi |
| P6 | PV/PVC `hostPath` → `emptyDir` | data di-seed ulang setiap pod dibuat, sehingga kondisi awal run sama | MongoDB menulis ke disk node kind, bukan ke hostPath |
| P7 | Image pihak ketiga dipatok: jaeger `1.57.0`, consul `1.15.4`, memcached `1.6.21` (mongo sudah `4.4.6`); digest di `results/f0-*/image-digest.txt` | reproduksibilitas | versi bisa berbeda dari `latest` saat DeathStarBench dirilis |
| P8 | Node affinity: SUT tidak dijadwalkan di `mylab99-worker3`; wrk2 hanya di `worker3` | memisahkan loadgen dari SUT di level Kubernetes (fisiknya tetap satu host) | — |
| P9 | Namespace `hotel-res`; ingress `hotel.127.0.0.1.sslip.io` dan `jaeger.127.0.0.1.sslip.io` | konsisten dengan repo dosen | wrk2 menembak Service frontend langsung, bukan lewat ingress |
| P10 | wrk2 memakai `clock_gettime(CLOCK_MONOTONIC)` sebagai pengganti `gettimeofday` di `time_us()` (`wrk2/wrk2-monotonic.patch`); image `wrk2-hotel:6ecb097-p10` | jam dinding WSL2 disetel **mundur 0,9–1,7 ms tiap ~30 s** (hv TimeSync; diukur 3 menit, 9 Nov 2026). Akibatnya wrk2 *crash* (`assertion now > actual_latency_start`, `wrk.c:708`; 3 kejadian dalam ±50 run) dan sebagian kecil latency tercatat terlalu kecil | tidak memengaruhi SUT maupun pola beban; hanya alat ukur. **F0, F1, dan F1b pertama (`f1-sampling-20261109T152709Z`) masih memakai wrk2 tanpa patch**: bias ≤ ~1,7 ms pada request yang kebetulan melintasi koreksi jam. Kesimpulan knee F1 tidak terpengaruh karena lonjakan p99 di knee berorde detik |

## Temuan pada benchmark (tidak diubah, perlu keputusan)

**T1 — Username di skrip wrk2 tidak cocok dengan data seed.** `cmd/user/db.go` menyimpan user sebagai `fmt.Sprintf("Cornell_%x", suffix)` dengan `suffix` berupa string, sehingga user 1 tersimpan sebagai `Cornell_31`. Sementara itu `mixed-workload_type_1.lua` login dengan `Cornell_1`, sehingga autentikasi selalu gagal (dicek manual 9 Nov 2026: `Cornell_1` → "Failed", `Cornell_31` → "Login successfully!").

*Koreksi atas dugaan awal (9 Nov 2026):* dugaan bahwa "jalur penulisan reservasi tidak pernah dijalankan" **salah**. `services/frontend/server.go` (reservationHandler) tetap memanggil `MakeReservation` walaupun `CheckUser` mengembalikan salah; yang berubah hanya teks pesan balasan. Bukti: 30 detik @200 RPS dengan skrip asli menambah dokumen `reservation-db.reservation` 81 → 151, dengan skrip perbaikan 151 → 251 (n = 1 per skrip; satu reservasi menulis satu dokumen per malam, jadi jumlahnya bervariasi).

*Keputusan:* karena graf panggilan (frontend → user → reservation → MongoDB) sama untuk kedua skrip, eksperimen **memakai skrip asli** demi komparabilitas dengan DeathStarBench/FIRM. Versi perbaikan (`wrk2/mixed-workload_type_1-t1.lua`, beda di `wrk2/t1.diff`) disediakan di image wrk2 tetapi tidak dipakai kecuali dinyatakan. Perbedaan yang tersisa praktis nol: `CheckUser` hanya mencari di *map* dalam memori yang dimuat sekali dari MongoDB saat start (`services/user/server.go`), jadi user yang tidak ada tidak memicu akses database tambahan.

**T2 — `reservation` panic saat memcached timeout.** `services/reservation/server.go:320` (`CheckAvailability`) memanggil `log.Panic` bila `GetMulti` ke `memcached-reserve` gagal. Diamati 9 Nov 2026 14:10 UTC saat uji kapasitas kasar 2.000–4.000 RPS (jauh di atas knee): `read tcp ...:11211: i/o timeout` → `panic` → container restart (exit 2). Jadi di atas knee aplikasi tidak sekadar melambat, tetapi *crash-restart*.
Dampak: (1) jumlah restart dicatat per langkah/run (`langkah.csv`); (2) restart karena beban di atas knee adalah fenomena SUT, bukan gangguan eksperimen, sehingga tidak otomatis memenuhi kriteria pengecualian O6. Dalam E2–E5 beban dijaga ≤ 70% knee, jadi restart di sana tetap dianggap anomali dan dilaporkan.

**T3 — Restart serentak membuat resolver consul di frontend macet.** Bila semua Deployment di-restart bersamaan, frontend gagal memanggil search (`dial tcp <IP pod lama>:8082: i/o timeout`, log `[Consul resolver] ... bad resolver state`) walaupun katalog consul sudah benar. `scripts/reset-hotel.sh` karena itu me-restart berurutan: consul/jaeger/MongoDB/memcached → service daun → search → frontend.

## Catatan F0 yang diselidiki di F1
- **`timeout 1` di setiap run wrk2 (terjawab, 9 Nov 2026): artefak pencatatan wrk2, bukan request gagal.** `wrk2/src/wrk.c` `check_timeouts()` (tiap 2 s) menghitung *timeout* untuk setiap koneksi yang `c->start`-nya (waktu request terakhir dikirim) lebih tua dari 2 s, termasuk koneksi yang sekadar menganggur. Pada `-c 20 -R 50`, tiap koneksi rata-rata hanya 2,5 req/s dengan jeda eksponensial, sehingga sesekali menganggur > 2 s. Bukti: `-c 20 -R 50` → timeout 1 (2 dari 2 run, latency maks 6,7 ms); `-c 2 -R 50` dan `-c 20 -R 400` → timeout 0. **Aturan untuk F1 dan seterusnya:** jumlah koneksi `c = max(4, ceil(R/20))`, sehingga tiap koneksi ≥ ~12 req/s dan peluang menganggur > 2 s praktis nol. Karena itu, *timeout* yang tetap muncul dengan aturan ini dianggap nyata (latency > 2 s).
- `search` restart 2× saat deploy pertama (dependensi consul belum siap); setelah itu stabil.
