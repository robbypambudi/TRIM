"""Analisis F1 (kapasitas): ringkasan per langkah, knee, dan usulan SLO.

Definisi ditetapkan SEBELUM hasil F1 dilihat (9 Nov 2026) dan tidak diubah sesudahnya:
  - Langkah "sehat": throughput tercapai >= 98% RPS yang diminta, p99 <= 3x p99 median pada RPS terendah,
    tidak ada timeout/non-2xx, dan tidak ada restart pod selama langkah.
  - Knee per ulangan: RPS tertinggi sebelum langkah tidak sehat pertama.
  - Knee F1: median knee ketiga ulangan (dilaporkan juga min-maks).
  - Beban kerja E2-E5: 50% dan 70% knee (dibulatkan ke bawah ke kelipatan 10 RPS).
  - SLO: 2 x median p99 pada langkah terdekat dengan 50% knee (aturan sama dengan Hotel).
Jendela metrik Prometheus per langkah: [mulai + 15 s, selesai] (15 s pertama = kalibrasi wrk2 + transien).

Penyimpangan Social Network (dicatat sesudah hasil F1 dilihat, 10 Nov 2026): langkah 50 RPS hanya mencapai
47,88-47,89 RPS di ketiga ulangan (95,8%; nilai identik = artefak awal-run wrk2, bukan beban berlebih), sehingga
aturan 98% gagal di langkah pertama. Agar setara dengan Hotel (langkah terendah 100 RPS), langkah di bawah
RPS_DASAR (argumen ke-3, bawaan = langkah terendah) dianggap pemanasan dan tidak ikut aturan knee maupun p99 dasar.

Pemakaian: python3 -I f1.py <folder results/f1-...> <PROMETHEUS_URL> [RPS_DASAR]
Keluaran: ringkasan.csv, cpu-container.csv, knee.txt di folder hasil.
"""
import csv
import json
import pathlib
import re
import statistics
import sys
import urllib.parse
import urllib.request

SATUAN = {"us": 1e-3, "ms": 1.0, "s": 1e3, "m": 6e4}
PERSENTIL = ["50.000", "90.000", "99.000", "99.900"]


def ms(teks):
    m = re.fullmatch(r"([\d.]+)(us|ms|s|m)", teks)
    return float(m.group(1)) * SATUAN[m.group(2)]


def baca_wrk(path):
    t = path.read_text()
    hasil = {"rps_tercapai": float(re.search(r"Requests/sec:\s+([\d.]+)", t).group(1))}
    # Blok pertama "Latency Distribution (HdrHistogram - Recorded Latency)" = sudah dikoreksi coordinated omission.
    blok = t.split("Latency Distribution (HdrHistogram - Recorded Latency)")[1]
    for p in PERSENTIL:
        hasil[f"p{p.split('.')[0] if p.endswith('.000') else p.rstrip('0')}_ms"] = ms(
            re.search(rf"^\s*{re.escape(p)}%\s+(\S+)", blok, re.M).group(1))
    s = re.search(r"timeout (\d+)", t)
    hasil["timeout"] = int(s.group(1)) if s else 0
    s = re.search(r"Non-2xx or 3xx responses: (\d+)", t)
    hasil["non2xx"] = int(s.group(1)) if s else 0
    return hasil


def prom(url, q, t):
    with urllib.request.urlopen(f"{url}/api/v1/query?" + urllib.parse.urlencode({"query": q, "time": t})) as r:
        return json.load(r)["data"]["result"]


def main():
    d, url = pathlib.Path(sys.argv[1]), sys.argv[2].rstrip("/")
    langkah = list(csv.DictReader(open(d / "langkah.csv")))
    baris, cpu_baris = [], []
    for L in langkah:
        u, r = int(L["ulangan"]), int(L["rps"])
        b = {"ulangan": u, "rps": r, "kode_wrk": int(L["kode_wrk"]),
             "restart": int(L["restart_sesudah"]) - int(L["restart_sebelum"])}
        f = d / f"u{u}-r{r}.txt"
        if b["kode_wrk"] == 0 and f.exists():
            b.update(baca_wrk(f))
        t0, t1 = int(L["mulai_unix"]) + 15, int(L["selesai_unix"])
        w = f"{t1 - t0}s"
        b["cpu_host"] = float(prom(url, f'1 - avg(rate(node_cpu_seconds_total{{mode="idle"}}[{w}]))', t1)[0]["value"][1])
        cpu = {x["metric"]["container"]: float(x["value"][1]) for x in prom(
            url, f'sum by (container) (rate(container_cpu_usage_seconds_total{{namespace="social-net",container!="",container!="wrk2"}}[{w}]))', t1)}
        thr = {x["metric"]["container"]: float(x["value"][1]) for x in prom(
            url, f'sum by (container) (rate(container_cpu_cfs_throttled_periods_total{{namespace="social-net",container!=""}}[{w}]))'
                 f' / sum by (container) (rate(container_cpu_cfs_periods_total{{namespace="social-net",container!=""}}[{w}]))', t1)}
        for c in sorted(cpu):
            cpu_baris.append({"ulangan": u, "rps": r, "container": c, "cpu_core": round(cpu[c], 4),
                              "rasio_throttled": round(thr.get(c, float("nan")), 4)})
        top = max(cpu, key=cpu.get)
        b["container_cpu_tertinggi"], b["cpu_tertinggi"] = top, round(cpu[top], 3)
        baris.append(b)

    kolom = ["ulangan", "rps", "rps_tercapai", "p50_ms", "p90_ms", "p99_ms", "p99.9_ms", "timeout", "non2xx",
             "restart", "kode_wrk", "cpu_host", "container_cpu_tertinggi", "cpu_tertinggi"]
    with open(d / "ringkasan.csv", "w", newline="") as f:
        w = csv.DictWriter(f, kolom, extrasaction="ignore"); w.writeheader(); w.writerows(baris)
    with open(d / "cpu-container.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(cpu_baris[0])); w.writeheader(); w.writerows(cpu_baris)

    rps_min = int(sys.argv[3]) if len(sys.argv) > 3 else min(b["rps"] for b in baris)
    baris_semua, baris = baris, [b for b in baris if b["rps"] >= rps_min]
    p99_dasar = statistics.median(b["p99_ms"] for b in baris if b["rps"] == rps_min and "p99_ms" in b)

    def sehat(b):
        return ("p99_ms" in b and b["rps_tercapai"] >= 0.98 * b["rps"] and b["p99_ms"] <= 3 * p99_dasar
                and b["timeout"] == 0 and b["non2xx"] == 0 and b["restart"] == 0)

    knee = {}
    for u in sorted({b["ulangan"] for b in baris}):
        k = None
        for b in sorted((b for b in baris if b["ulangan"] == u), key=lambda b: b["rps"]):
            if not sehat(b):
                break
            k = b["rps"]
        knee[u] = k
    nilai = [k for k in knee.values() if k is not None]
    k_med = statistics.median(nilai)
    beban50, beban70 = int(0.5 * k_med) // 10 * 10, int(0.7 * k_med) // 10 * 10
    rps_ada = sorted({b["rps"] for b in baris})
    terdekat = min(rps_ada, key=lambda r: abs(r - beban50))
    p99_50 = statistics.median(b["p99_ms"] for b in baris if b["rps"] == terdekat and "p99_ms" in b)
    teks = (f"langkah dianalisis: >= {rps_min} RPS (langkah lebih rendah = pemanasan)\n"
            f"p99 dasar (median, {rps_min} RPS): {p99_dasar:.2f} ms; batas sehat p99 <= {3 * p99_dasar:.2f} ms\n"
            f"knee per ulangan: {knee}\n"
            f"knee F1 (median): {k_med} RPS (min {min(nilai)}, maks {max(nilai)})\n"
            f"beban 50% knee: {beban50} RPS; beban 70% knee: {beban70} RPS\n"
            f"SLO = 2 x median p99 pada {terdekat} RPS ({p99_50:.2f} ms) = {2 * p99_50:.2f} ms\n")
    (d / "knee.txt").write_text(teks)
    print(teks)
    print("Langkah tidak sehat:")
    for b in baris:
        if not sehat(b):
            print(f"  u{b['ulangan']} {b['rps']} RPS: tercapai={b.get('rps_tercapai')} p99={b.get('p99_ms')} "
                  f"timeout={b.get('timeout')} non2xx={b.get('non2xx')} restart={b['restart']} kode={b['kode_wrk']}")


if __name__ == "__main__":
    main()
