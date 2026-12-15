"""Menjalankan seluruh observasi awal secara berurutan (data dimuat SEKALI lalu dibagikan ke tiap bagian).

Urutan: uji_data (validasi pemuat) -> inventaris -> c -> b -> d -> a -> e (e membaca keluaran c dan d).
Pemakaian (dari folder hasil/observasi-awal/):
  uv run --with pandas==2.3.3 --with matplotlib==3.11.2 --with scipy==1.18.1 python -I analisis/jalankan_semua.py
"""
import pathlib
import subprocess
import sys

DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(DIR))

# 1. uji kewarasan pemuat data (berhenti bila gagal)
subprocess.run([sys.executable, "-I", str(DIR / "uji_data.py")], check=True)

import data_t1 as dt  # noqa: E402
import inventaris_data  # noqa: E402
import a_profil_temporal  # noqa: E402
import b_distribusi_sinyal  # noqa: E402
import c_akurasi_kontrafaktual  # noqa: E402
import d_jeda_temporal  # noqa: E402
import e_varians_repetisi  # noqa: E402

dt.KELUARAN.mkdir(parents=True, exist_ok=True)
print("\n### inventaris"); inventaris_data.main()
runs = dt.muat_semua_run()
jw, js = dt.muat_jendela(runs)
print(f"\n{len(runs)} run, {len(jw)} jendela, {len(js)} baris jendela-service dimuat")
print("\n### (c) akurasi kontrafaktual"); c_akurasi_kontrafaktual.main(runs, jw, js)
print("\n### (b) distribusi sinyal"); b_distribusi_sinyal.main(runs, jw, js)
print("\n### (d) jeda temporal"); d_jeda_temporal.main(runs, jw, js)
print("\n### (a) profil temporal"); a_profil_temporal.main(runs, jw, js)
print("\n### (e) varians dan n per sel"); e_varians_repetisi.main(runs, jw, js)
print("\nSELESAI. Keluaran di keluaran/ dan gambar/.")
