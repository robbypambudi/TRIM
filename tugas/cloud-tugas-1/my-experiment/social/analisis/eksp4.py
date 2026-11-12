"""Analisis Eksperimen 4 (TRIM dengan langkah x2). Ditulis dan di-commit SEBELUM data utama Eksp. 4 diambil
(lihat PRAREGISTRASI-EKSP4.md). Memakai eksp3.py apa adanya (M1-M7, bootstrap, aturan O6), dengan dua perbedaan:
  - PASANGAN perbandingan sesuai hipotesis H11-H15.
  - Skenario lonjakan beban (jenis "beban") tidak punya service yang diinjeksi, sehingga M5 (akurasi) dan
    M5b (aksi sia-sia) dikosongkan untuk skenario itu.
Pemakaian: python3 -I eksp4.py <folder_hasil> <PROMETHEUS_URL>
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I tidak memuat folder skrip
import eksp3 as e3  # noqa: E402

e3.PASANGAN = [("trim2", "trim"), ("trim2", "naif2"), ("trim2", "throttle2"), ("trim2", "statis"),
               ("naif2", "statis"), ("throttle2", "statis")]
_asli = e3.metrik_run


def metrik_run(d, run, inj, url):
    m = _asli(d, run, inj, url)
    if any(x["jenis"] == "beban" for x in inj):
        m["akurasi"] = m["aksi_sia_sia"] = None
    return m


e3.metrik_run = metrik_run

if __name__ == "__main__":
    e3.main()
