"""Membuat notebook observasi_awal.ipynb yang memanggil modul analisis (bukan menyalin kodenya).

Pemakaian (dari folder hasil/observasi-awal/):
  uv run --with nbformat==5.11.1 python -I analisis/buat_notebook.py
  uv run --with pandas==2.3.3 --with matplotlib==3.11.2 --with scipy==1.18.1 --with nbconvert==7.18.0 \
      --with ipykernel jupyter nbconvert --to notebook --execute --inplace observasi_awal.ipynb
"""
import pathlib

import nbformat as nbf

AKAR = pathlib.Path(__file__).resolve().parent.parent
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell

sel = [
    md("# Observasi awal Tugas 2 (eksploratif) — data Tugas 1, DeathStarBench Social Network\n\n"
       "Notebook ini **memanggil** modul di `analisis/` (logika ada di sana, bukan di notebook), sehingga hasilnya "
       "sama dengan menjalankan `analisis/jalankan_semua.py`. Semua data dibaca dari folder Tugas 1 (hanya baca).\n\n"
       "**Status:** eksploratif. Angka di sini dipakai untuk merumuskan fenomena, RQ, dan jumlah repetisi; "
       "bukan bukti konfirmatori."),
    code("import sys, pathlib\n"
         "sys.path.insert(0, str(pathlib.Path('analisis').resolve()))\n"
         "import pandas as pd\n"
         "from IPython.display import Image, display\n"
         "import data_t1 as dt\n"
         "pd.set_option('display.width', 200); pd.set_option('display.max_columns', 30)\n"
         "print('data Tugas 1:', dt.AKAR_T1)"),
    md("## 0. Validasi pemuat data\nHasil pemuat harus cocok dengan angka yang dilaporkan Tugas 1 "
       "(jumlah run sah, M1, `tambahan-ri.txt`, dan replay `autoscaler.pilih()`)."),
    code("import subprocess\n"
         "r = subprocess.run([sys.executable, '-I', 'analisis/uji_data.py'], capture_output=True, text=True)\n"
         "print(r.stdout[-1500:])"),
    md("## 1. Inventaris dataset"),
    code("import inventaris_data\ninventaris_data.main()\n"
         "pd.read_csv('keluaran/inventaris-sel.csv').pivot_table(index=['eksperimen','skenario'], columns='kebijakan', "
         "values='n_O6_O6b')"),
    md("## Muat semua run dan jendela (sekali)"),
    code("runs = dt.muat_semua_run()\njw, js = dt.muat_jendela(runs)\n"
         "print(len(runs), 'run;', len(jw), 'jendela;', len(js), 'baris jendela-service')"),
    md("## (a) Profil temporal run representatif"),
    code("import a_profil_temporal\na_profil_temporal.main(runs, jw, js)\n"
         "display(Image('gambar/gbr-a1-profil-temporal-utama.png', width=900))\n"
         "display(Image('gambar/gbr-a2-profil-temporal-eksp34.png', width=900))"),
    md("## (b) Distribusi sinyal: sasaran vs non-sasaran, normal vs injeksi"),
    code("import b_distribusi_sinyal\nrb = b_distribusi_sinyal.main(runs, jw, js)\n"
         "for g in ('gbr-b1-distribusi-sinyal', 'gbr-b2-ri-vs-ci', 'gbr-b3-sampel-ci'):\n"
         "    display(Image(f'gambar/{g}.png', width=900))"),
    md("## (c) Akurasi pemilihan kontrafaktual per sinyal (IK bootstrap tingkat run)"),
    code("import c_akurasi_kontrafaktual\nrc, p2 = c_akurasi_kontrafaktual.main(runs, jw, js)\n"
         "display(Image('gambar/gbr-c-akurasi-kontrafaktual.png', width=900))\n"
         "rc.pivot_table(index='skenario', columns='aturan', values='akurasi').round(2)"),
    md("## (d) Jeda temporal t0 → p99 > SLO → aksi → pulih"),
    code("import d_jeda_temporal\npr, rd = d_jeda_temporal.main(runs, jw, js)\n"
         "display(Image('gambar/gbr-d1-jeda-temporal.png', width=900))\n"
         "display(Image('gambar/gbr-d2-aksi-vs-m1.png', width=450))"),
    md("## (e) Varians antar-run dan jumlah run per sel"),
    code("import e_varians_repetisi\nre = e_varians_repetisi.main(runs, jw, js)\n"
         "display(Image('gambar/gbr-e-lebar-ik-vs-n.png', width=900))\n"
         "pd.read_csv('keluaran/e-ringkas.csv')"),
]
nb = nbf.v4.new_notebook(cells=sel, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3",
                                                             "language": "python"}})
nbf.write(nb, AKAR / "observasi_awal.ipynb")
print("ditulis:", AKAR / "observasi_awal.ipynb")
