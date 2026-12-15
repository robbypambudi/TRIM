"""Uji instrumen: fitur_plus() harus memberi nilai lama yang IDENTIK dengan jejak_sn.fitur() Tugas 1,
dan CI harus sama dengan p99_dicp / p50_dicp (komponen baru konsisten dengan sinyal lama).

Pemakaian (butuh trace di Jaeger, mis. saat/tepat setelah beban berjalan):
  python3 -I uji_fitur_plus.py <detik_ke_belakang>
"""
import os
import sys
import time

os.environ.setdefault("SLO_MS", "12.35")
os.environ.setdefault("CI_MIN", "4.0")
os.environ.setdefault("THR_MIN", "0.5")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autoscaler_pasif as ap  # noqa: E402

detik = int(sys.argv[1]) if len(sys.argv) > 1 else 60
akhir = int((time.time() - 3) * 1e6)
traces = ap.jejak.ambil_trace(os.environ["URL_JAEGER"], akhir - detik * 1_000_000, akhir)
lama, baru = ap.jejak.fitur(traces), ap.fitur_plus(traces)
assert lama["n_trace"] > 0, "tidak ada trace; jalankan beban dulu"
gagal = 0
for k, v in lama.items():
    if isinstance(v, dict):
        for kk, vv in v.items():
            if baru[k][kk] != vv:
                gagal += 1
                print("BEDA", k, kk, vv, baru[k][kk])
        if baru[k]["p50_dicp_ms"]:
            ci2 = baru[k]["p99_dicp_ms"] / baru[k]["p50_dicp_ms"]
            if abs(ci2 - v["ci"]) > 1e-9:
                gagal += 1
                print("CI tidak konsisten", k, v["ci"], ci2)
    elif baru[k] != v:
        gagal += 1
        print("BEDA", k, v, baru[k])
n_svc = sum(isinstance(v, dict) for v in lama.values())
print(f"n_trace={lama['n_trace']} service={n_svc} p99_cp={lama['p99_cp_ms']:.2f} ms p50_cp={baru['p50_cp_ms']:.2f} ms")
print("LULUS" if gagal == 0 else f"GAGAL ({gagal} selisih)")
sys.exit(1 if gagal else 0)
