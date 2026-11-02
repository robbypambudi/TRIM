# Keputusan Fase 1 (go/no-go)

Run: f1-ramp-A1-20261020T001847Z-r1, f1-ramp-A1-20261020T002450Z-r2, f1-ramp-A3-20261020T003119Z-r1, f1-ramp-A3-20261020T003718Z-r2

- Pod agregasi: [2]; detik sampai tenang per run: {'-20261020T001847Z-r1': None, '-20261020T002450Z-r2': None, '-20261020T003119Z-r1': None, '-20261020T003718Z-r2': None}
- Knee A1 per run (bin 25 RPS): [275, 275]; knee A3: [325, 325]
- S1: bin dengan selisih ≥ 30% berurutan terpanjang = 10 (mulai bin 250) → **lolos**
- f1-ramp-A1-20261020T001847Z-r1: lock wait p95 0.49 → 372.40 ms (×753.2); CPU agregasi maks 0.438 core; CPU postgres maks 0.374 core; sesi DB {'keadaan=aktif': 0.0, 'keadaan=idle': 6.4, 'keadaan=idle_in_transaction': 0.8, 'keadaan=tunggu_client': 0.0, 'keadaan=tunggu_io': 0.5, 'keadaan=tunggu_lock': 14.0}
- f1-ramp-A1-20261020T002450Z-r2: lock wait p95 0.90 → 410.35 ms (×457.2); CPU agregasi maks 0.455 core; CPU postgres maks 0.345 core; sesi DB {'keadaan=aktif': 0.1, 'keadaan=idle': 5.7, 'keadaan=idle_in_transaction': 0.9, 'keadaan=tunggu_client': 0.0, 'keadaan=tunggu_io': 0.4, 'keadaan=tunggu_lock': 14.8}
- S2 (lock wait ≥ 5× di semua run A1) → **lolos**
- S3 (CPU agregasi < 0.35 dan postgres < 1.4 core) → **tidak lolos**

**Keputusan: NO-GO / perlu tindak lanjut (DESAIN.md §6)**

## Rata-rata per bin (A1 vs A3)

| bin | target | sukses A1 | sukses A3 | p95 A1 (ms) | p95 A3 (ms) | selisih ≥30% |
|---|---|---|---|---|---|---|
| 0 | 18 | 17 | 17 | 11 | 11 |  |
| 25 | 38 | 37 | 37 | 11 | 11 |  |
| 50 | 62 | 61 | 61 | 11 | 10 |  |
| 75 | 88 | 87 | 87 | 11 | 10 |  |
| 100 | 113 | 112 | 112 | 11 | 10 |  |
| 125 | 137 | 137 | 137 | 11 | 11 |  |
| 150 | 163 | 162 | 162 | 11 | 10 |  |
| 175 | 188 | 187 | 187 | 12 | 11 |  |
| 200 | 213 | 211 | 212 | 12 | 11 |  |
| 225 | 237 | 236 | 236 | 13 | 11 |  |
| 250 | 262 | 255 | 262 | 26 | 11 | ya |
| 275 | 288 | 207 | 287 | 2792 | 12 | ya |
| 300 | 312 | 81 | 300 | 4930 | 205 | ya |
| 325 | 337 | 0 | 282 | 5009 | 4316 | ya |
| 350 | 363 | 0 | 228 | 5010 | 5009 | ya |
| 375 | 387 | 0 | 198 | 5010 | 5009 | ya |
| 400 | 413 | 0 | 180 | 5010 | 5009 | ya |
| 425 | 438 | 0 | 158 | 5013 | 5010 | ya |
| 450 | 462 | 0 | 175 | 5011 | 5011 | ya |
| 475 | 487 | 0 | 182 | 5020 | 5010 | ya |
