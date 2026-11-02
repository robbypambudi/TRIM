"""rekap-suara: aplikasi uji rekapitulasi suara berjenjang (my-experiment, Tugas 1).

Satu image; peran ditentukan ROLE, seperti aplikasi `microservices` di repo cloud2023:
  agregasi  mencatat unggahan dan memperbarui total sesuai mode A1/A2/A3 (tabel pengaturan)
  flusher   memindahkan delta ke total tiap FLUSH_SECONDS (A3) dan mengamati sesi PostgreSQL
Peran tps, validasi, dan publik ditambahkan di Fase 2.
"""
import functools, logging, os, random, threading, time
import psycopg
from flask import Flask, jsonify
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from psycopg_pool import ConnectionPool

ROLE = os.getenv("ROLE", "agregasi")
DSN = (f"host={os.getenv('DB_HOST', 'postgres')} dbname={os.getenv('DB_NAME', 'rekap')} "
       f"user={os.getenv('DB_USER', 'rekap')} password={os.getenv('DB_PASSWORD', 'rekap')}")
POOL_MAX = int(os.getenv("POOL_MAX", "10"))
POOL_TIMEOUT = float(os.getenv("POOL_TIMEOUT", "10"))
FLUSH_SECONDS = float(os.getenv("FLUSH_SECONDS", "5"))

B = (.0005, .001, .0025, .005, .01, .025, .05, .1, .25, .5, 1, 2.5, 5, 10)
REQ = Histogram("rekap_request_seconds", "Latency request di service ini", ["layanan"], buckets=B)
INFLIGHT = Gauge("rekap_inflight", "Request yang sedang diproses", ["layanan"])
GALAT = Counter("rekap_galat", "Request yang gagal", ["layanan"])
POOL_WAIT = Histogram("rekap_pool_wait_seconds", "Waktu menunggu koneksi dari pool", ["layanan"], buckets=B)
LOCK_WAIT = Histogram("rekap_lock_wait_seconds", "Waktu SELECT ... FOR UPDATE pada baris total", buckets=B)
MODE_G = Gauge("rekap_mode", "Mode agregasi aktif (1=A1, 2=A2, 3=A3)")
STALENESS = Gauge("rekap_staleness_seconds", "Umur unggahan tertua di delta yang belum masuk total")
STALENESS_FLUSH = Gauge("rekap_staleness_flush_seconds", "Umur unggahan tertua pada flush terakhir")
FLUSH = Histogram("rekap_flush_seconds", "Durasi satu flush", buckets=B)
FLUSH_ROWS = Histogram("rekap_flush_rows", "Jumlah unggahan per flush",
                       buckets=(0, 10, 100, 500, 1000, 2500, 5000, 10000, 25000))
DB_SESI = Gauge("rekap_db_sesi", "Sesi PostgreSQL menurut keadaan", ["keadaan"])

# Log per request dimatikan: di beban ratusan RPS, log werkzeug memakan CPU pod yang sedang diukur.
logging.getLogger("werkzeug").setLevel(logging.WARNING)
app = Flask(__name__)
mode = "A1"
tps_leluhur = {}  # tps_id -> [kelurahan, kecamatan, kabupaten, provinsi, nasional]
tps_dpt = {}


def koneksi():
    """Koneksi autocommit di luar pool; menunggu sampai PostgreSQL siap."""
    while True:
        try:
            return psycopg.connect(DSN, autocommit=True)
        except psycopg.OperationalError:
            time.sleep(1)


def muat_wilayah():
    while True:
        try:
            with koneksi() as c:
                for tps, leluhur, dpt in c.execute("SELECT id, leluhur, dpt FROM wilayah WHERE tingkat = 6"):
                    tps_leluhur[tps], tps_dpt[tps] = leluhur, dpt
            if tps_leluhur:
                return list(tps_leluhur)
        except psycopg.Error:
            pass
        time.sleep(1)


def pantau_mode():
    global mode
    while True:
        try:
            with koneksi() as c:
                while True:
                    mode = c.execute("SELECT nilai FROM pengaturan WHERE kunci = 'mode'").fetchone()[0]
                    MODE_G.set(int(mode[1]))
                    time.sleep(1)
        except psycopg.Error:
            time.sleep(1)


def diukur(f):
    @functools.wraps(f)
    def w(*a, **k):
        INFLIGHT.labels(ROLE).inc()
        t = time.perf_counter()
        try:
            return f(*a, **k)
        except Exception as e:
            GALAT.labels(ROLE).inc()
            return jsonify(galat=type(e).__name__), 503
        finally:
            REQ.labels(ROLE).observe(time.perf_counter() - t)
            INFLIGHT.labels(ROLE).dec()
    return w


def unggahan_acak():
    tps = random.choice(TPS_IDS)
    hadir = random.randint(tps_dpt[tps] // 2, tps_dpt[tps])
    tidak_sah = random.randint(0, hadir // 50)
    s1 = random.randint(0, hadir - tidak_sah)
    s2 = random.randint(0, hadir - tidak_sah - s1)
    return {"tps_id": tps, "suara": [s1, s2, hadir - tidak_sah - s1 - s2], "tidak_sah": tidak_sah}


def catat(u):
    m = mode
    baris = (u["tps_id"], *u["suara"], u["tidak_sah"])
    t = time.perf_counter()
    with pool.connection() as conn:  # commit saat keluar blok, rollback bila galat
        POOL_WAIT.labels(ROLE).observe(time.perf_counter() - t)
        with conn.cursor() as cur:
            cur.execute("INSERT INTO unggahan (tps_id, suara_1, suara_2, suara_3, tidak_sah) "
                        "VALUES (%s, %s, %s, %s, %s)", baris)
            if m == "A3":
                cur.execute("INSERT INTO delta (tps_id, suara_1, suara_2, suara_3, tidak_sah) "
                            "VALUES (%s, %s, %s, %s, %s)", baris)
                return m
            wilayah = tps_leluhur[u["tps_id"]]
            if m == "A2":
                wilayah = wilayah[:-1]  # tanpa baris nasional; nasional = jumlah provinsi saat dibaca
            # Kunci dengan urutan tetap (id menurun = kelurahan -> nasional) supaya tidak deadlock.
            t = time.perf_counter()
            cur.execute("SELECT 1 FROM total WHERE wilayah_id = ANY(%s) ORDER BY wilayah_id DESC FOR UPDATE",
                        (wilayah,))
            LOCK_WAIT.observe(time.perf_counter() - t)
            cur.execute("UPDATE total SET suara_1 = suara_1 + %s, suara_2 = suara_2 + %s, suara_3 = suara_3 + %s, "
                        "tidak_sah = tidak_sah + %s, diperbarui_at = now() WHERE wilayah_id = ANY(%s)",
                        (*baris[1:], wilayah))
    return m


FLUSH_SQL = """
WITH d AS (DELETE FROM delta RETURNING tps_id, suara_1, suara_2, suara_3, tidak_sah, diterima_at),
     agg AS (SELECT l.wilayah_id, sum(d.suara_1) AS s1, sum(d.suara_2) AS s2,
                    sum(d.suara_3) AS s3, sum(d.tidak_sah) AS ts
             FROM d JOIN wilayah w ON w.id = d.tps_id CROSS JOIN LATERAL unnest(w.leluhur) AS l(wilayah_id)
             GROUP BY l.wilayah_id),
     upd AS (UPDATE total t SET suara_1 = t.suara_1 + agg.s1, suara_2 = t.suara_2 + agg.s2,
                    suara_3 = t.suara_3 + agg.s3, tidak_sah = t.tidak_sah + agg.ts, diperbarui_at = now()
             FROM agg WHERE t.wilayah_id = agg.wilayah_id)
SELECT count(*), coalesce(extract(epoch FROM clock_timestamp() - min(diterima_at)), 0) FROM d
"""
SESI_SQL = """
SELECT CASE WHEN state = 'active' AND wait_event_type IS NULL THEN 'aktif'
            WHEN state = 'active' THEN 'tunggu_' || lower(wait_event_type)
            ELSE replace(state, ' ', '_') END, count(*)
FROM pg_stat_activity
WHERE datname = current_database() AND backend_type = 'client backend' AND pid <> pg_backend_pid()
GROUP BY 1
"""


def jalankan_flusher():
    terakhir, terlihat = time.monotonic(), set()
    while True:
        try:
            with koneksi() as c:
                while True:
                    # Pengamatan sisi database: berapa sesi aktif di CPU, menunggu lock, IO, atau idle dalam transaksi.
                    sesi = dict(c.execute(SESI_SQL).fetchall())
                    terlihat |= set(sesi)
                    for k in terlihat:
                        DB_SESI.labels(k).set(sesi.get(k, 0))
                    STALENESS.set(c.execute("SELECT coalesce(extract(epoch FROM clock_timestamp() - min(diterima_at)), 0) "
                                            "FROM delta").fetchone()[0])
                    if time.monotonic() - terakhir >= FLUSH_SECONDS:
                        terakhir = time.monotonic()
                        t = time.perf_counter()
                        with c.transaction():
                            n, umur = c.execute(FLUSH_SQL).fetchone()
                        FLUSH.observe(time.perf_counter() - t)
                        FLUSH_ROWS.observe(n)
                        if n:
                            STALENESS_FLUSH.set(umur)
                    time.sleep(0.5)
        except psycopg.Error:
            time.sleep(1)


@app.get("/unggah")  # Fase 1: ingress langsung ke agregasi, unggahan dibuat di sini
@diukur
def unggah():
    u = unggahan_acak()
    return jsonify(mode=catat(u), tps_id=u["tps_id"])


@app.get("/health")
def health():
    return "ok\n"


@app.get("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


if ROLE == "agregasi":
    TPS_IDS = muat_wilayah()
    pool = ConnectionPool(DSN, min_size=2, max_size=POOL_MAX, timeout=POOL_TIMEOUT, open=True)
    threading.Thread(target=pantau_mode, daemon=True).start()
elif ROLE == "flusher":
    threading.Thread(target=jalankan_flusher, daemon=True).start()
app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8080")), threaded=True)
