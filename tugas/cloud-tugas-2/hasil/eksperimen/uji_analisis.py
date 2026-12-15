"""Uji unit bagian statistik analisis_utama.py (tanpa cluster; data sintetis).

  1. logit_mle (Newton, tervektor) = MLE dari scipy.optimize pada data tanpa separasi.
  2. separasi() mengenali separasi sempurna/kuasi dan data seragam; tidak salah tandai data campuran.
  3. isotonik_x50: PAVA + interpolasi linear pada kasus yang dihitung tangan.
  4. kriteria()/putusan(): aturan tiga kategori §4.1 dan "tidak dapat diputuskan" bila n < 8.
  5. boundary(): jalur MLE (data tanpa separasi) dan jalur cadangan isotonik (data terseparasi), IK memuat
     nilai benar pada data sintetis, dan bootstrap deterministik (seed tetap).

Pemakaian:
  uv run --offline --no-project --python 3.12.9 --with pandas==2.3.3 --with numpy==2.5.5 --with scipy==1.18.1 \\
      python -I uji_analisis.py
"""
import pathlib
import sys

import numpy as np
import pandas as pd
from scipy.optimize import minimize

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import analisis_utama as au  # noqa: E402

gagal = []


def cek(ok, pesan):
    print(("  ok   " if ok else "  GAGAL ") + pesan)
    if not ok:
        gagal.append(pesan)


print("1. logit_mle vs scipy")
x = np.array([0, 0.5, 1.0, 1.2, 1.4, 1.6, 2.0, 4.0])
n = np.full(8, 10.0)
k = np.array([0, 1, 3, 4, 6, 7, 9, 10.0])


def nll(b):
    eta = b[0] + b[1] * x
    return -np.sum(k * eta - n * np.log1p(np.exp(eta)))


ref = minimize(nll, [0, 0], method="BFGS", options={"gtol": 1e-10}).x
b0, b1, ok = au.logit_mle(x, k[None], n[None])
cek(ok[0] and abs(b0[0] - ref[0]) < 1e-4 and abs(b1[0] - ref[1]) < 1e-4,
    f"b = ({b0[0]:.5f}, {b1[0]:.5f}) vs scipy ({ref[0]:.5f}, {ref[1]:.5f}); x50 = {-b0[0] / b1[0]:.4f}")

print("2. separasi")
for p, harap in [([0, 0, 1, 1], True), ([0, 0.5, 1, 1], True), ([1, 1, 0, 0], True), ([0, 0, 0, 0], True),
                 ([0, 0.3, 0.6, 1], False), ([0, 1, 0, 1], False), ([0.2, 0, 1, 1], False)]:
    cek(au.separasi(np.array(p, float)) == harap, f"separasi({p}) = {harap}")

print("3. isotonik_x50")
xs = np.array([0, 1, 2, 3.0])
# k=[0,4,3,10]: PAVA menggabung level 1-2 menjadi 0,35; x50 = 2 + (0,5 − 0,35)/(1 − 0,35) × 1
for kk, harap in [([0, 0, 10, 10], 1.5), ([0, 4, 3, 10], 2.0 + 0.15 / 0.65),
                  ([0, 0, 0, 0], np.nan), ([6, 10, 10, 10], 0.0)]:
    v = au.isotonik_x50(xs, np.array(kk, float), np.full(4, 10.0))
    cek((v != v and harap != harap) or abs(v - harap) < 1e-9, f"isotonik_x50(k={kk}) = {v} (harap {harap})")

print("4. kriteria dan putusan")
c = [au.kriteria("a", dict(est=0.3, lo=0.2, hi=0.45), "<", 0.5),
     au.kriteria("b", dict(est=0.5, lo=0.3, hi=0.7), "<", 0.5),
     au.kriteria("c", dict(est=0.8, lo=0.6, hi=0.9), "<", 0.5),
     au.kriteria("d", dict(est=0.95, lo=0.91, hi=0.99), ">", 0.9)]
cek([x["status"] for x in c] == ["didukung", "tidak meyakinkan", "berlawanan", "didukung"],
    f"status = {[x['status'] for x in c]}")
cek(au.putusan([c[0], c[3]], {"s": 10}) == "didukung", "semua didukung -> didukung")
cek(au.putusan(c[:2], {"s": 10}) == "tidak meyakinkan", "ada tidak meyakinkan -> tidak meyakinkan")
cek(au.putusan(c, {"s": 10}) == "ditolak", "ada berlawanan -> ditolak")
cek(au.putusan([c[0]], {"s": 7}).startswith("tidak dapat diputuskan"), "n sah 7 -> tidak dapat diputuskan")
cek(au.putusan([c[0]], {"s": 10}, False).startswith("tidak dapat diputuskan"), "cek manipulasi gagal")

print("5. boundary")
rng = np.random.default_rng(1)
lv = []
for xi in x:                       # P(Y=1) logistik dengan x50 = 1,3 core; 10 run per level
    p = 1 / (1 + np.exp(-3 * (xi - 1.3)))
    lv.append((xi, pd.DataFrame({"y_a": (rng.random(10) < p).astype(float),
                                 "y_b": (rng.random(10) < 1 / (1 + np.exp(-3 * (xi - 2.0)))).astype(float)})))
h, xb = au.boundary(lv, ["a", "b"], "uji", 2000)
cek(h["a"]["metode"] == "logit_mle" and h["a"]["lo"] < 1.3 < h["a"]["hi"],
    f"MLE: x50_a = {h['a']['x50']:.3f} [{h['a']['lo']:.3f}; {h['a']['hi']:.3f}] memuat 1,3; "
    f"cadangan {h['a']['n_cadangan_bootstrap']}/2000")
d = xb["b"] - xb["a"]
cek(np.nanpercentile(d, 2.5) > 0, f"d = x50_b − x50_a: IK bawah {np.nanpercentile(d, 2.5):.3f} > 0 (benar 0,7)")
h2, _ = au.boundary(lv, ["a", "b"], "uji", 2000)
cek(h2["a"]["lo"] == h["a"]["lo"] and h2["a"]["hi"] == h["a"]["hi"], "bootstrap deterministik (seed tetap)")
sep = [(xi, pd.DataFrame({"y_a": np.full(10, float(xi >= 1.2))})) for xi in x]
hs, _ = au.boundary(sep, ["a"], "uji-sep", 500)
cek(hs["a"]["metode"] == "isotonik" and hs["a"]["separasi_data"] == 1 and abs(hs["a"]["x50"] - 1.1) < 1e-9,
    f"separasi -> isotonik, x50 = {hs['a']['x50']} (interpolasi 1,0-1,2 = 1,1)")

print("LULUS" if not gagal else f"GAGAL ({len(gagal)})")
sys.exit(1 if gagal else 0)
