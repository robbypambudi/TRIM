# Keputusan Fase 1 (go/no-go)

Run: f1-ramp-4pod-A1-20261020T004913Z-r1, f1-ramp-4pod-A1-20261020T011755Z-r2, f1-ramp-4pod-A3-20261020T005908Z-r1, f1-ramp-4pod-A3-20261020T010834Z-r2

- Pod agregasi: [4]; detik sampai tenang per run: {'-20261020T004913Z-r1': 16, '-20261020T011755Z-r2': 16, '-20261020T005908Z-r1': 31, '-20261020T010834Z-r2': 26}
- Knee A1 per run (bin 25 RPS): [300, 275]; knee A3: [500, 525]
- S1: bin dengan selisih ≥ 30% berurutan terpanjang = 18 (mulai bin 250) → **lolos**
- f1-ramp-4pod-A1-20261020T004913Z-r1: lock wait p95 0.54 → 808.21 ms (×1493.7); CPU agregasi maks 0.283 core; CPU postgres maks 0.451 core; sesi DB {'keadaan=aktif': 0.2, 'keadaan=idle': 7.0, 'keadaan=idle_in_transaction': 0.6, 'keadaan=tunggu_client': 0.0, 'keadaan=tunggu_io': 0.6, 'keadaan=tunggu_lock': 34.2, 'keadaan=tunggu_lwlock': 0.0}
- f1-ramp-4pod-A1-20261020T011755Z-r2: lock wait p95 0.51 → 790.10 ms (×1541.7); CPU agregasi maks 0.275 core; CPU postgres maks 0.438 core; sesi DB {'keadaan=aktif': 0.2, 'keadaan=idle': 9.6, 'keadaan=idle_in_transaction': 0.4, 'keadaan=tunggu_client': 0.2, 'keadaan=tunggu_io': 0.5, 'keadaan=tunggu_lock': 28.0, 'keadaan=tunggu_lwlock': 0.0}
- S2 (lock wait ≥ 5× di semua run A1) → **lolos**
- S3 (CPU agregasi < 0.35 dan postgres < 1.4 core) → **lolos**

**Keputusan: GO**

## Rata-rata per bin (A1 vs A3)

| bin | target | sukses A1 | sukses A3 | p95 A1 (ms) | p95 A3 (ms) | selisih ≥30% |
|---|---|---|---|---|---|---|
| 0 | 18 | 17 | 17 | 12 | 11 |  |
| 25 | 38 | 37 | 37 | 11 | 11 |  |
| 50 | 62 | 61 | 61 | 11 | 11 |  |
| 75 | 88 | 87 | 87 | 11 | 10 |  |
| 100 | 113 | 112 | 112 | 11 | 10 |  |
| 125 | 137 | 137 | 137 | 11 | 11 |  |
| 150 | 163 | 162 | 162 | 12 | 11 |  |
| 175 | 188 | 187 | 187 | 12 | 11 |  |
| 200 | 213 | 212 | 212 | 13 | 12 |  |
| 225 | 237 | 236 | 236 | 14 | 12 |  |
| 250 | 262 | 261 | 262 | 20 | 12 | ya |
| 275 | 288 | 258 | 287 | 1147 | 13 | ya |
| 300 | 312 | 245 | 311 | 3756 | 14 | ya |
| 325 | 337 | 77 | 337 | 5010 | 14 | ya |
| 350 | 363 | 0 | 362 | 5010 | 15 | ya |
| 375 | 387 | 0 | 386 | 5010 | 16 | ya |
| 400 | 413 | 0 | 412 | 5011 | 16 | ya |
| 425 | 438 | 0 | 437 | 5012 | 17 | ya |
| 450 | 462 | 0 | 461 | 5032 | 18 | ya |
| 475 | 487 | 0 | 486 | 5049 | 18 | ya |
| 500 | 512 | 0 | 480 | 5024 | 661 | ya |
| 525 | 538 | 0 | 405 | 5021 | 4431 | ya |
| 550 | 562 | 0 | 336 | 5040 | 5015 | ya |
| 575 | 587 | 0 | 326 | 5056 | 5048 | ya |
| 600 | 613 | 0 | 307 | 5042 | 5041 | ya |
| 625 | 637 | 0 | 342 | 5023 | 5020 | ya |
| 650 | 663 | 0 | 358 | 5040 | 5088 | ya |
| 675 | 685 | 0 | 350 | 5065 | 5168 | ya |
