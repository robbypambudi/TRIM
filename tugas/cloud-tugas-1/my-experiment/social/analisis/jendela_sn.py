"""Fitur lokalisasi per jendela waktu untuk satu run Social Network (salinan hotel/analisis/jendela.py; dipakai pilot).

Pemakaian: python3 -I jendela.py <URL_JAEGER> <mulai_unix> <selesai_unix> [jendela_s] [injeksi_mulai injeksi_selesai] [csv]
Mencetak per jendela: jumlah trace, p99 T_CP, dan per service (RI, CI, p99 self-time).
Bila argumen csv diberikan, fitur juga ditulis ke berkas CSV tersebut (satu baris per jendela).
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import jejak_sn as jejak  # noqa: E402


def per_jendela(url, mulai, selesai, lebar=15):
    hasil = []
    t = mulai
    while t + lebar <= selesai:
        tr = jejak.ambil_trace(url, t * 1_000_000, (t + lebar) * 1_000_000)
        hasil.append((t, jejak.fitur(tr)))
        t += lebar
    return hasil


def main():
    url, mulai, selesai = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    lebar = int(sys.argv[4]) if len(sys.argv) > 4 else 15
    inj = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else None
    print(f"{'t':>4} {'inj':3} {'n':>4} {'p99CP':>7} | " + " | ".join(f"{s.replace('-service', '')[:19]:^19}" for s in jejak.SASARAN))
    print(f"{'':>4} {'':3} {'':>4} {'ms':>7} | " + " | ".join(f"{'RI':>5} {'CI':>5} {'p99':>6}" for _ in jejak.SASARAN))
    csv_path = sys.argv[7] if len(sys.argv) > 7 else None
    baris = []
    for t, f in per_jendela(url, mulai, selesai, lebar):
        b = {"t_rel": t - mulai, "injeksi": int(bool(inj and t + lebar > inj[0] and t < inj[1])),
             "n_trace": f["n_trace"], "p99_cp_ms": f.get("p99_cp_ms")}
        for s in jejak.SASARAN:
            for k in ("ri", "ci", "p99_ms", "p99_cp_ms", "porsi_cp"):
                b[f"{s}_{k}"] = f[s][k] if s in f else None
        baris.append(b)
        tanda = "*" if inj and t + lebar > inj[0] and t < inj[1] else ""
        kol = []
        for s in jejak.SASARAN:
            v = f.get(s)
            kol.append(f"{v['ri']:5.2f} {v['ci']:5.1f} {v['p99_ms']:6.2f}" if v else f"{'-':>19}")
        print(f"{t - mulai:4d} {tanda:3} {f['n_trace']:4d} {f.get('p99_cp_ms', float('nan')):7.2f} | " + " | ".join(kol))
    if csv_path and baris:
        import csv
        with open(csv_path, "w", newline="") as fh:
            w = csv.DictWriter(fh, list(baris[0]))
            w.writeheader()
            w.writerows(baris)


if __name__ == "__main__":
    main()
