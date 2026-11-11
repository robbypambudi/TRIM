"""Analisis tambahan (direncanakan di PRAREGISTRASI.md bagian 5; BUKAN hasil utama).

Pertanyaan: seberapa besar kesalahan `lokalisasi` berasal dari filter CI?
Data: log autoscaler run `statis` (tidak ada aksi, sehingga keadaan sistem tidak dipengaruhi pemilih mana pun).
Jendela dinilai = jendela di dalam injeksi dengan p99_cp > SLO (saat autoscaler akan beraksi).
Pemilih (kontrafaktual, dihitung dari fitur yang sama):
  naif       : p99_ms (all) terbesar
  lokalisasi : CI >= CI_MIN, lalu RI terbesar (tidak memilih bila tidak ada kandidat)
  ri_saja    : RI terbesar, tanpa filter CI
Akurasi = porsi jendela yang memilih service yang diinjeksi; "diam" = lokalisasi tidak punya kandidat.
Pemakaian: python3 -I tambahan_ri.py results/utama-...
"""
import csv
import json
import sys
from pathlib import Path

D = Path(sys.argv[1])
konfig = json.load(open(next(D.glob("*.konfig.json"))))
SLO, CI_MIN = konfig["SLO_MS"], konfig["CI_MIN"]
runs = [r for r in csv.DictReader(open(D / "run.csv")) if r["kebijakan"] == "statis"]
inj = list(csv.DictReader(open(D / "injeksi.csv")))

hasil = {}
for r in runs:
    a, b = int(r["mulai_unix"]), int(r["selesai_unix"])
    ij = next(x for x in inj if a <= int(x["mulai_unix"]) <= b)
    i0, i1 = int(ij["mulai_unix"]), int(ij["selesai_unix"])
    sasaran = ij["service"] + "-service"
    log = list(csv.DictReader(open(D / f"{r['id']}.autoscaler.csv")))
    svc = sorted({k[:-3] for k in log[0] if k.endswith("-service_ri")})
    h = hasil.setdefault(r["skenario"], {"n": 0, "naif": 0, "lokalisasi": 0, "ri_saja": 0, "diam": 0, "salah_lok": {}})
    for w in log:
        if not (i0 < float(w["t_unix"]) <= i1) or not w["p99_cp_ms"] or float(w["p99_cp_ms"]) <= SLO:
            continue
        ada = [s for s in svc if w[f"{s}_ri"] != ""]
        naif = max(ada, key=lambda s: float(w[f"{s}_p99_ms"]))
        ri = max(ada, key=lambda s: float(w[f"{s}_ri"]))
        kand = [s for s in ada if float(w[f"{s}_ci"]) >= CI_MIN]
        lok = max(kand, key=lambda s: float(w[f"{s}_ri"])) if kand else None
        h["n"] += 1
        h["naif"] += naif == sasaran
        h["ri_saja"] += ri == sasaran
        h["lokalisasi"] += lok == sasaran
        h["diam"] += lok is None
        if lok not in (None, sasaran):
            h["salah_lok"][lok] = h["salah_lok"].get(lok, 0) + 1
        h.setdefault("ci_sasaran", []).append(float(w[f"{sasaran}_ci"]))

print(f"SLO {SLO} ms, CI_MIN {CI_MIN}; jendela injeksi dengan p99_cp > SLO pada run statis")
print(f"{'skenario':20} {'n':>3} {'naif':>6} {'lokal':>6} {'RI saja':>8} {'diam':>5}  CI sasaran (min-maks)  salah pilih lokalisasi")
for sk, h in sorted(hasil.items()):
    n = h["n"] or 1
    ci = h.get("ci_sasaran", [0])
    print(f"{sk:20} {h['n']:3} {h['naif'] / n:6.2f} {h['lokalisasi'] / n:6.2f} {h['ri_saja'] / n:8.2f} {h['diam']:5}"
          f"  {min(ci):5.1f}-{max(ci):<5.1f}            {h['salah_lok']}")
