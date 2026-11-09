"""Fitur lokalisasi ala FIRM dari trace Jaeger (Qiu et al., 2020, Alg. 1 dan 2).

Untuk setiap trace:
  - critical path (CP) dihitung rekursif: di bawah sebuah span, mulai dari anak yang selesai paling akhir,
    lalu mundur ke anak yang selesai sebelum anak tersebut mulai (anak yang tumpang-tindih = paralel, bukan CP).
  - latency service s pada trace = jumlah "waktu sendiri" setiap pemanggilan s yang ada di CP:
    durasi span klien pemanggil s (termasuk jaringan) dikurangi durasi panggilan keluar s yang ada di CP.
    Akses MongoDB/memcached dihitung sebagai komponen tersendiri ("db:..."), bukan waktu sendiri service.
  - T_CP = durasi span server akar (frontend).
Untuk sekumpulan trace (satu jendela waktu), per service s:
  - RI_s = korelasi Pearson antara latency s dan T_CP (Relative Importance, FIRM Alg. 2)
  - CI_s = p99/p50 latency s (Congestion Intensity)
  - p50, p99 latency s.
"""
import json
import math
import statistics
import urllib.parse
import urllib.request

SERVICE = ("frontend", "search", "geo", "rate", "profile", "recommendation", "reservation", "user")


def ambil_trace(url_jaeger, mulai_us, selesai_us, batas=5000):
    q = urllib.parse.urlencode({"service": "frontend", "start": mulai_us, "end": selesai_us, "limit": batas})
    with urllib.request.urlopen(f"{url_jaeger}/api/traces?{q}", timeout=60) as r:
        return json.load(r)["data"]


def _jenis(span):
    for t in span["tags"]:
        if t["key"] == "span.kind":
            return t["value"]
    return None


OPERASI_AKAR = "HTTP GET /hotels"   # 60% beban; melewati search, geo, rate, reservation, profile
SASARAN = ("search", "geo", "rate", "reservation", "profile")


def latency_per_service(trace, operasi=OPERASI_AKAR):
    """Kembalikan (T_CP dalam us, {komponen: latency CP dalam us}) atau None bila trace tidak utuh
    atau bukan operasi akar yang diminta. Fitur dihitung per jenis request supaya korelasi tidak
    tercampur antar-endpoint yang strukturnya berbeda."""
    proses = {k: v["serviceName"] for k, v in trace["processes"].items()}
    span = {s["spanID"]: s for s in trace["spans"]}
    anak = {}
    akar = None
    for s in trace["spans"]:
        ref = [r["spanID"] for r in s["references"] if r["refType"] == "CHILD_OF" and r["spanID"] in span]
        if ref:
            anak.setdefault(ref[0], []).append(s)
        elif proses[s["processID"]] == "frontend" and _jenis(s) == "server" and s["operationName"] == operasi:
            akar = s
    if akar is None:
        return None

    def cp_anak(s):
        """Anak langsung s yang berada di critical path (FIRM Alg. 1)."""
        a = sorted(anak.get(s["spanID"], []), key=lambda x: x["startTime"] + x["duration"])
        jalur, batas = [], None
        for x in reversed(a):
            akhir = x["startTime"] + x["duration"]
            if batas is None or akhir <= batas:
                jalur.append(x)
                batas = x["startTime"]
        return jalur

    hasil = {}

    def tambah(k, v):
        hasil[k] = hasil.get(k, 0) + v

    def jelajah_server(srv, durasi_dari_pemanggil):
        """srv: span server sebuah service; durasi_dari_pemanggil: durasi span klien yang memanggilnya."""
        nama = proses[srv["processID"]]
        keluar = 0
        for k in cp_anak(srv):
            keluar += k["duration"]
            server_bawah = [x for x in anak.get(k["spanID"], []) if _jenis(x) == "server"]
            if server_bawah:
                jelajah_server(server_bawah[0], k["duration"])
            else:  # MongoDB / memcached: tidak punya span server
                tambah("db:" + k["operationName"].split("_")[0] + ":" + nama, k["duration"])
        tambah(nama, max(durasi_dari_pemanggil - keluar, 0))

    jelajah_server(akar, akar["duration"])
    return akar["duration"], hasil


def _persentil(x, p):
    x = sorted(x)
    return x[min(len(x) - 1, max(0, math.ceil(p / 100 * len(x)) - 1))]


def fitur(traces, min_sampel=20):
    """Fitur per service untuk satu jendela. Service dengan < min_sampel trace dilewati."""
    data = [d for d in (latency_per_service(t) for t in traces) if d]
    hasil = {"n_trace": len(data)}
    if not data:
        return hasil
    hasil["p99_cp_ms"] = _persentil([d[0] for d in data], 99) / 1000
    for s in SERVICE[:1] + SASARAN:
        pasangan = [(d[1][s], d[0]) for d in data if s in d[1]]
        if len(pasangan) < min_sampel:
            continue
        ls, tcp = [p[0] for p in pasangan], [p[1] for p in pasangan]
        try:
            ri = statistics.correlation(ls, tcp)
        except statistics.StatisticsError:  # varians nol
            ri = 0.0
        p50, p99 = _persentil(ls, 50), _persentil(ls, 99)
        hasil[s] = {"n": len(ls), "ri": ri, "ci": p99 / p50 if p50 > 0 else float("inf"),
                    "p50_ms": p50 / 1000, "p99_ms": p99 / 1000}
    return hasil
