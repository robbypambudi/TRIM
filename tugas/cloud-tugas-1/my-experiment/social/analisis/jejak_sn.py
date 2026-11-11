"""Fitur lokalisasi dari trace Jaeger Social Network (generalisasi hotel/analisis/jejak.py untuk panggilan paralel).

Bedanya dengan Hotel:
  - Akar = span `compose_post_client` (punya induk span nginx `/wrk2-api/post/compose`; nginx tidak dihitung).
  - Span C++ Social Network tidak memberi tag span.kind; jenis span dibaca dari akhiran nama
    (`*_server` = sisi service yang dipanggil, `*_client` / `*_cilent` = panggilan keluar).
  - Akar trace adalah span `compose_post_client` di nginx-web-server (permintaan POST /wrk2-api/post/compose).
  - Ada DUA ukuran latency per service, karena di aplikasi paralel keduanya berbeda:
      cp  : waktu sendiri service yang berada di critical path (FIRM Alg. 1), dipakai `lokalisasi`
      all : waktu sendiri service di SEMUA panggilan, tanpa melihat critical path, dipakai `naif`
            (= apa yang terlihat di dasbor latency per service biasa)
    Waktu sendiri = durasi span klien pemanggil (termasuk jaringan) dikurangi panggilan keluar:
      cp  : dikurangi jumlah durasi panggilan keluar yang ada di critical path
      all : dikurangi panjang gabungan (union) interval semua panggilan keluar
Per jendela (sekumpulan trace), per service s: RI = PCC(cp_s, T_CP), CI = p99/p50 cp_s, serta p99 all_s.
"""
import json
import math
import statistics
import urllib.parse
import urllib.request

OPERASI_AKAR = "compose_post_client"
LAYANAN_AKAR = "nginx-web-server"
# Service yang boleh diberi resource oleh autoscaler: semua service logika yang dilewati compose-post.
SASARAN = ("compose-post-service", "text-service", "user-service", "media-service", "unique-id-service",
           "url-shorten-service", "user-mention-service", "post-storage-service", "user-timeline-service",
           "home-timeline-service", "social-graph-service")


def ambil_trace(url_jaeger, mulai_us, selesai_us, batas=5000):
    q = urllib.parse.urlencode({"service": LAYANAN_AKAR, "operation": OPERASI_AKAR,
                                "start": mulai_us, "end": selesai_us, "limit": batas})
    with urllib.request.urlopen(f"{url_jaeger}/api/traces?{q}", timeout=60) as r:
        return json.load(r)["data"]


def _server(s):
    return s["operationName"].endswith("_server")


def _union(interval):
    total, ujung = 0, None
    for a, b in sorted(interval):
        if ujung is None or a > ujung:
            total += b - a
            ujung = b
        elif b > ujung:
            total += b - ujung
            ujung = b
    return total


def latency_per_service(trace):
    """(T_CP us, {komponen: cp us}, {service: all us}) atau None bila trace tidak utuh."""
    proses = {k: v["serviceName"] for k, v in trace["processes"].items()}
    span = {s["spanID"]: s for s in trace["spans"]}
    anak, akar = {}, None
    for s in trace["spans"]:
        ref = [r["spanID"] for r in s["references"] if r["refType"] == "CHILD_OF" and r["spanID"] in span]
        if ref:
            anak.setdefault(ref[0], []).append(s)
        # Span compose_post_client punya induk (dua span nginx "/wrk2-api/post/compose"), jadi tidak dicari
        # sebagai span tanpa induk. Waktu nginx di atasnya tidak dihitung karena nginx bukan sasaran autoscaler.
        if s["operationName"] == OPERASI_AKAR and proses[s["processID"]] == LAYANAN_AKAR:
            akar = s
    if akar is None:
        return None

    def cp_anak(daftar):
        """Panggilan keluar yang berada di critical path (FIRM Alg. 1): mulai dari yang selesai paling akhir,
        mundur ke panggilan yang selesai sebelum panggilan itu mulai; yang tumpang-tindih = paralel, bukan CP."""
        a = sorted(daftar, key=lambda x: x["startTime"] + x["duration"])
        jalur, batas = [], None
        for x in reversed(a):
            akhir = x["startTime"] + x["duration"]
            if batas is None or akhir <= batas:
                jalur.append(x)
                batas = x["startTime"]
        return jalur

    def keluar(srv):
        """Panggilan keluar sebuah span server. Span di proses yang sama yang bukan klien (mis. span kerja internal)
        diturunkan ke anaknya supaya panggilan di dalamnya tetap terhitung."""
        hasil = []
        for k in anak.get(srv["spanID"], []):
            if _server(k):
                hasil.append(k)
            elif any(_server(x) for x in anak.get(k["spanID"], [])) or "_client" in k["operationName"] \
                    or "_cilent" in k["operationName"]:
                hasil.append(k)
            else:
                hasil.extend(keluar(k))
        return hasil

    cp, semua = {}, {}

    def tambah(d, k, v):
        d[k] = d.get(k, 0) + v

    def server_di_bawah(k):
        return next((x for x in anak.get(k["spanID"], []) if _server(x)), None)

    def jelajah(srv, durasi, di_cp):
        nama = proses[srv["processID"]]
        out = keluar(srv)
        tambah(semua, nama, max(durasi - _union([(k["startTime"], k["startTime"] + k["duration"]) for k in out]), 0))
        jalur = {k["spanID"] for k in cp_anak(out)} if di_cp else set()
        jalur_dur = 0
        for k in out:
            pada_cp = k["spanID"] in jalur
            jalur_dur += k["duration"] if pada_cp else 0
            bawah = server_di_bawah(k)
            if bawah is not None:
                jelajah(bawah, k["duration"], pada_cp)
            elif pada_cp:
                tambah(cp, "db:" + nama, k["duration"])
        if di_cp:
            tambah(cp, nama, max(durasi - jalur_dur, 0))

    # Akar ada di nginx (klien); span server pertama di bawahnya adalah compose-post-service.
    pertama = server_di_bawah(akar)
    if pertama is None:
        return None
    jelajah(pertama, akar["duration"], True)
    return akar["duration"], cp, semua


def _persentil(x, p):
    x = sorted(x)
    return x[min(len(x) - 1, max(0, math.ceil(p / 100 * len(x)) - 1))]


def fitur(traces, min_sampel=20):
    data = [d for d in (latency_per_service(t) for t in traces) if d]
    hasil = {"n_trace": len(data)}
    if not data:
        return hasil
    hasil["p99_cp_ms"] = _persentil([d[0] for d in data], 99) / 1000
    for s in SASARAN:
        pas = [(d[1].get(s, 0), d[0]) for d in data]          # 0 = tidak di critical path pada trace itu
        semua = [d[2][s] for d in data if s in d[2]]
        if len(semua) < min_sampel:
            continue
        ls, tcp = [p[0] for p in pas], [p[1] for p in pas]
        try:
            ri = statistics.correlation(ls, tcp)
        except statistics.StatisticsError:
            ri = 0.0
        di_cp = [x for x in ls if x > 0]                        # CI hanya dari trace saat s ada di critical path
        p50 = _persentil(di_cp, 50) if di_cp else 0
        hasil[s] = {"n": len(semua), "porsi_cp": len(di_cp) / len(ls), "ri": ri,
                    "ci": _persentil(di_cp, 99) / p50 if p50 > 0 else 0.0,
                    "p99_cp_ms": _persentil(ls, 99) / 1000, "p99_ms": _persentil(semua, 99) / 1000}
    return hasil
