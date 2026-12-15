"""Porsi span yang DIBUANG collector Jaeger per run (dasar aturan O7), hanya pustaka standar.

run-pasif.sh v3 menyimpan snapshot penghitung Jaeger (kumulatif sejak Jaeger direstart oleh reset) pada:
  <id>.jaeger-metrik-t0.txt          mulai beban
  <id>.jaeger-metrik-inj.txt         mulai injeksi
  <id>.jaeger-metrik-injselesai.txt  selesai injeksi
  <id>.jaeger-metrik.txt             akhir run (sudah ada sejak v2)
Porsi dibuang pada jendela injeksi = Δ jaeger_collector_spans_dropped_total / Δ jaeger_collector_spans_received_total
(jumlah semua label) antara snapshot "inj" dan "injselesai". Bila snapshot deret tidak ada (run v2/pilot),
dipakai seluruh run (snapshot akhir saja) dan diberi tanda basis = "seluruh_run".

Pemakaian: python3 -I jaeger_buang.py <folder> <id>   -> mencetak basis, Δdibuang, Δditerima, porsi
"""
import pathlib
import sys


def baca(path):
    """{'dibuang': total, 'diterima': total, 'udp_dibuang': total} dari satu snapshot, atau None."""
    p = pathlib.Path(path)
    if not p.exists() or p.stat().st_size == 0:
        return None
    hasil = {"dibuang": 0.0, "diterima": 0.0, "udp_dibuang": 0.0}
    ada = False
    for baris in p.read_text().splitlines():
        if baris.startswith("#") or not baris.strip():
            continue
        nama, _, nilai = baris.rpartition(" ")
        if nama.startswith("jaeger_collector_spans_dropped_total"):
            hasil["dibuang"] += float(nilai)
            ada = True
        elif nama.startswith("jaeger_collector_spans_received_total"):
            hasil["diterima"] += float(nilai)
            ada = True
        elif nama.startswith("jaeger_agent_thrift_udp_server_packets_dropped_total"):
            hasil["udp_dibuang"] += float(nilai)
    return hasil if ada else None


def porsi_dibuang(folder, rid):
    """(basis, Δdibuang, Δditerima, porsi) — porsi None bila data tidak cukup."""
    d = pathlib.Path(folder)
    a, b = baca(d / f"{rid}.jaeger-metrik-inj.txt"), baca(d / f"{rid}.jaeger-metrik-injselesai.txt")
    if a and b:
        basis, dd, dt = "jendela_injeksi", b["dibuang"] - a["dibuang"], b["diterima"] - a["diterima"]
    else:
        z = baca(d / f"{rid}.jaeger-metrik.txt")
        if not z:
            return "tidak_ada", None, None, None
        basis, dd, dt = "seluruh_run", z["dibuang"], z["diterima"]
    return basis, dd, dt, (dd / dt if dt and dt > 0 else None)


if __name__ == "__main__":
    basis, dd, dt, p = porsi_dibuang(sys.argv[1], sys.argv[2])
    print(f"basis={basis} dibuang={dd:.0f} diterima={dt:.0f} porsi={p:.4f}" if p is not None else f"basis={basis} porsi=NA")
