"""Ringkasan pilot injeksi Social Network (data latih, O3): menetapkan SLO_MS dan CI_MIN, lalu melihat pilihan
`naif` vs `lokalisasi` per jendela 15 s. Aturan sama dengan Hotel:
  - SLO_MS = 2 x median p99_cp jendela pra-injeksi (t_rel < mulai injeksi) semua skenario.
  - CI_MIN = persentil ke-95 CI semua service (CI > 0) di jendela tanpa injeksi, dibulatkan ke atas ke 0,5.
  - naif       : service dengan p99_ms (all) terbesar.
  - lokalisasi : di antara service dengan CI >= CI_MIN, RI terbesar (tidak beraksi bila tidak ada).
Jendela "beraksi" = p99_cp > SLO_MS (sama dengan pemicu autoscaler).
Pemakaian: python3 -I pilot.py results/pilot-injeksi-...
"""
import csv
import math
import statistics
import sys
from pathlib import Path

D = Path(sys.argv[1])
SVC = ["compose-post", "text", "user", "media", "unique-id", "url-shorten", "user-mention", "post-storage",
       "user-timeline", "home-timeline", "social-graph"]


def persentil(x, p):
    x = sorted(x)
    return x[min(len(x) - 1, max(0, math.ceil(p / 100 * len(x)) - 1))]


data = {}
for f in sorted(D.glob("*.fitur.csv")):
    data[f.name.removesuffix(".fitur.csv")] = list(csv.DictReader(open(f)))

pra, ci_luar = [], []
for sk, baris in data.items():
    mulai = min(int(b["t_rel"]) for b in baris if b["injeksi"] == "1")
    for b in baris:
        if b["injeksi"] == "0":
            if int(b["t_rel"]) < mulai:
                pra.append(float(b["p99_cp_ms"]))
            ci_luar += [float(b[f"{s}-service_ci"]) for s in SVC if b.get(f"{s}-service_ci") not in (None, "")
                        and float(b[f"{s}-service_ci"]) > 0]
SLO = round(2 * statistics.median(pra), 2)
ci95 = persentil(ci_luar, 95)
CI_MIN = math.ceil(ci95 * 2) / 2
print(f"jendela pra-injeksi: {len(pra)}, median p99_cp {statistics.median(pra):.2f} ms -> SLO_MS = {SLO}")
print(f"CI di luar injeksi: n={len(ci_luar)}, p95 = {ci95:.2f} -> CI_MIN = {CI_MIN}")
print()


def pilih(b):
    ada = [s for s in SVC if b.get(f"{s}-service_ri") not in (None, "")]
    naif = max(ada, key=lambda s: float(b[f"{s}-service_p99_ms"]))
    kand = [s for s in ada if float(b[f"{s}-service_ci"]) >= CI_MIN]
    lok = max(kand, key=lambda s: float(b[f"{s}-service_ri"])) if kand else "-"
    return naif, lok


print(f"{'skenario':22} {'inj':>4} {'aksi':>4} {'naif benar':>10} {'lok benar':>9} {'lok diam':>8} {'beda':>4}  "
      f"pilihan (naif/lok) saat injeksi")
for sk, baris in data.items():
    sasaran = sk.split(":")[0]
    inj = [b for b in baris if b["injeksi"] == "1"]
    aksi = [b for b in inj if float(b["p99_cp_ms"]) > SLO]
    p = [pilih(b) for b in aksi]
    print(f"{sk:22} {len(inj):4} {len(aksi):4} {sum(n == sasaran for n, _ in p):10} "
          f"{sum(l == sasaran for _, l in p):9} {sum(l == '-' for _, l in p):8} {sum(n != l for n, l in p):4}  "
          + " ".join(f"{n}/{l}" for n, l in p))
    luar = [b for b in baris if b["injeksi"] == "0" and float(b["p99_cp_ms"]) > SLO]
    if luar:
        print(f"{'':22} di luar injeksi melewati SLO: {len(luar)} jendela, pilihan: "
              + " ".join("/".join(pilih(b)) for b in luar))
