#!/usr/bin/env python3
"""Bangun deck presentasi Tugas 1 (gaya ITS, mode tanpa template).

Pemakaian (dari folder hasil/slide/):
  uv run --with python-pptx==1.0.2 python buat_deck.py
Keluaran: ../Presentasi-Tugas1-Cloud.pptx

Semua angka berasal dari hasil/LAPORAN-BAGIAN-2-3.md, hasil/BAGIAN-1-analisis.md, dan CSV di
hasil/analisis/output-*/ (lihat REVIEW-KRITIS-SLIDE.md untuk alasan pembingkaian).
"""
from pathlib import Path

from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches

from its_helpers import *  # noqa: F403

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "Presentasi-Tugas1-Cloud.pptx"
ANGGOTA = [("Robby Ulung Pambudi", "NRP 6025252022"), ("[Nama Anggota 2]", "NRP [isi]")]

prs = new_deck()


def content(kicker, title, step):
    s = new_slide(prs)
    chrome(s, step)
    header(s, kicker, title)
    return s


# ---------------------------------------------------------------- COVER
s = new_slide(prs, bg=NAVY)
box(s, 0, 0, 0.55, 11.25, fill=YELLOW, shape=MSO_SHAPE.RECTANGLE)
text(s, 1.40, 1.10, 16, 0.5, "INSTITUT TEKNOLOGI SEPULUH NOPEMBER  ·  MAGISTER INFORMATIKA",
     size=16, color="C9D6EE", weight="SemiBold")
text(s, 1.40, 2.30, 17, 0.6, "TUGAS 1 · KOMPUTASI AWAN (CLOUD COMPUTING)", size=20, color=YELLOW, weight="SemiBold")
text(s, 1.40, 3.00, 17.2, 2.8, "BURST 2 MENIT, GANGGUAN 5 MENIT:\nSINYAL AUTOSCALING YANG TERLAMBAT",
     size=50, color=WHITE, weight="ExtraBold")
text(s, 1.40, 5.95, 16.5, 1.2,
     "Eksperimen Workload → Resource → Application Performance pada aplikasi cpu-bound "
     "di Kubernetes (kind), dan research problem yang lahir darinya",
     size=24, color="DCE5F5")
for i, (nama, nrp) in enumerate(ANGGOTA):
    x = 1.40 + i * 6.2
    box(s, x, 7.90, 5.9, 1.35, fill="2E4C96")
    text(s, x + 0.30, 8.05, 5.4, 0.55, nama, size=21, color=WHITE, weight="SemiBold")
    text(s, x + 0.30, 8.62, 5.4, 0.45, nrp, size=16, color="C9D6EE")
text(s, 1.40, 9.75, 16, 0.5, "November 2026", size=16, color="C9D6EE")
notes(s, "Pembukaan. Perkenalkan kelompok dan judul. Kalimat kunci: kami menjalankan cloud "
         "experimental environment dari repo rm77/cloud2023, mengukur 18 run eksperimen, dan menemukan bahwa "
         "lonjakan beban 2 menit bisa mengganggu pengguna sekitar 5 menit. Dari situ kami merumuskan research "
         "problem tentang sinyal pemicu autoscaling. Alur presentasi mengikuti rantai Experiment → Measurement → "
         "Observation → Problem → Research Question → Contribution → Evaluation; rantai ini selalu terlihat di "
         "pojok kanan atas setiap slide.")

# ---------------------------------------------------------------- DAFTAR ISI
s = new_slide(prs)
chrome(s)
text(s, 0.82, 1.42, 15, 0.45, "PETA PRESENTASI", size=17, color=BLUE, weight="SemiBold")
text(s, 0.82, 1.82, 18, 1.0, "Daftar Isi", size=42, color=NAVY, weight="ExtraBold")
box(s, 0.82, 3.10, 7.6, 6.9, fill=NAVY)
text(s, 1.25, 3.45, 6.8, 0.45, "DATASET YANG DIANALISIS", size=15, color=YELLOW, weight="SemiBold")
text(s, 1.25, 3.95, 6.8, 1.6, "18 run", size=80, color=WHITE, weight="ExtraBold")
text(s, 1.25, 5.65, 6.8, 1.0, "3 skenario × 6 replikasi (2 kampanye: 12 dan 15 Okt 2026) + 1 uji K1",
     size=18, color="DCE5F5")
box(s, 1.25, 7.05, 6.75, 0.03, fill="4A63A8", shape=MSO_SHAPE.RECTANGLE)
text(s, 1.25, 7.30, 6.8, 2.5, [[("System under test: ", True), ("cpu-bound, 2 pod × 0,5 core, tanpa HPA", False)],
                               [("Sampling: ", True), ("1 detik, 25 kolom per baris", False)]],
     size=17, color=WHITE, spacing=10)
items = [("01", "Eksperimen", "Research context, environment, aplikasi, setup, workload, metrics (butir 1–6)"),
         ("02", "Hasil & fenomena", "Knee latency, amplifikasi burst, jeda sinyal (butir 7–8b)"),
         ("03", "Problem & research question", "Mengapa autoscaler terlambat dan terpotong (butir 9)"),
         ("04", "Kontribusi & evaluasi", "Usulan, desain evaluasi, kontribusi yang diharapkan (butir 10–12)"),
         ("05", "Lampiran", "Kapasitas tidak stabil, ancaman validitas, arah lanjutan, referensi")]
for i, (n, t, d) in enumerate(items):
    y = 3.10 + i * 1.40
    box(s, 8.85, y, 10.33, 1.22, fill=BLUE_LT if i < 4 else YELLOW_LT)
    badge(s, 9.15, y + 0.24, n, d=0.74, fill=YELLOW if i < 4 else GOLD, color=NAVY if i < 4 else WHITE, size=19)
    text(s, 10.15, y + 0.14, 8.8, 0.5, t, size=22, color=NAVY, weight="ExtraBold")
    text(s, 10.15, y + 0.62, 8.8, 0.5, d, size=15, color=MUTED)
notes(s, "Presentasi dibagi empat bagian sesuai 12 butir struktur di soal. Slide inti diberi nomor butir 1–12 "
         "mengikuti urutan soal; ada satu slide tambahan (8b) karena fenomena utama butuh dua slide bukti. "
         "Lampiran disiapkan untuk sesi tanya jawab, tidak dipresentasikan kecuali ditanya.")

# ---------------------------------------------------------------- 1. RESEARCH CONTEXT
s = content("1 · Research context", "Burst Itu Biasa, Autoscaler Itu Reaktif", 0)
box(s, 0.82, 3.10, 9.00, 6.90, fill=NAVY)
text(s, 1.30, 3.50, 8.0, 0.5, "PERTANYAAN PEMANTIK", size=16, color=YELLOW, weight="SemiBold")
text(s, 1.30, 4.10, 8.1, 3.6,
     "Jika beban tiba-tiba melonjak 2× kapasitas selama 2 menit, berapa lama pengguna benar-benar "
     "terganggu, dan seberapa cepat Kubernetes menyadarinya?",
     size=30, color=WHITE, weight="ExtraBold")
text(s, 1.30, 8.20, 8.1, 1.5,
     "Kami menjawabnya dengan eksperimen terukur, bukan dugaan: 18 run, data per detik, "
     "sisi client dan sisi server.", size=17, color="DCE5F5")
cards = [("1", "Burst adalah pola beban yang umum",
          "Burst merusak kinerja yang dirasakan pengguna, tetapi jarang diuji di benchmark (Mi dkk., 2009).", BLUE_LT, BLUE),
         ("2", "HPA bersifat reaktif",
          "HPA mengevaluasi metrik tiap 15 s; pod baru datang setelah metrik melewati target (The Kubernetes Authors, n.d.).", BLUE_LT, BLUE),
         ("3", "Pengguna menilai dari ekor latency",
          "Layanan besar dinilai dari request paling lambat (p95/p99), bukan rata-rata (Dean & Barroso, 2013).", YELLOW_LT, YELLOW)]
for i, (n, t, d, f, bf) in enumerate(cards):
    y = 3.10 + i * 2.35
    box(s, 10.20, y, 8.98, 2.15, fill=f)
    badge(s, 10.50, y + 0.30, n, fill=bf, color=WHITE if bf == BLUE else NAVY)
    text(s, 11.45, y + 0.30, 7.5, 0.6, t, size=23, color=GOLD if f == YELLOW_LT else NAVY, weight="ExtraBold")
    text(s, 11.45, y + 0.92, 7.45, 1.15, d, size=18, color=NAVY)
notes(s, "Konteks riset. Tiga fakta dari literatur: burst itu umum, autoscaling standar Kubernetes (HPA) "
         "reaktif, dan kualitas layanan dinilai dari tail latency. Kombinasi ketiganya memunculkan pertanyaan di "
         "kiri. Tekankan bahwa seluruh presentasi menjawab pertanyaan itu dengan data dari environment yang kami "
         "jalankan sendiri. Antisipasi pertanyaan 'kenapa burst?': karena burst menguji batas sistem dan kecepatan "
         "reaksi autoscaler sekaligus.")

# ---------------------------------------------------------------- 2. ENVIRONMENT
s = content("2 · Experimental environment", "Satu Host, Satu Cluster, Pipeline Lengkap", 0)
box(s, 0.82, 3.10, 11.75, 6.90, fill=BLUE_LT)
text(s, 1.10, 3.22, 11.3, 0.45, "HOST: WSL2 · i9-12900K (24 thread) · 31 GB RAM · Docker", size=15, color=NAVY, weight="SemiBold")
box(s, 1.10, 3.75, 11.20, 3.75, fill=WHITE, line="B8C4D4")
text(s, 1.35, 3.85, 10.8, 0.4, "kind cluster mylab99 · Kubernetes v1.37.0 · 1 control-plane + 3 worker",
     size=14, color=MUTED, weight="SemiBold")
label_box(s, 1.40, 4.55, 2.85, 1.45, "ingress-nginx", "v1.9.4 · host :8080", fill=NAVY, tsize=18, bsize=13)
label_box(s, 5.15, 4.35, 3.05, 0.85, "cpu-bound pod 1", None, fill=BLUE, tsize=16)
label_box(s, 5.15, 5.35, 3.05, 0.85, "cpu-bound pod 2", None, fill=BLUE, tsize=16)
text(s, 5.15, 6.25, 3.05, 0.4, "limit 500m CPU per pod", size=12, color=MUTED, align=PP_ALIGN.CENTER)
label_box(s, 9.10, 4.55, 2.95, 1.45, "Prometheus", "scrape 5 s · Grafana", fill=NAVY, tsize=18, bsize=13)
label_box(s, 9.10, 6.35, 2.95, 0.95, "cAdvisor · kube-state", None, fill=YELLOW_LT, color=NAVY, tsize=14)
arrow(s, 4.25, 5.27, 5.15, 4.78)
arrow(s, 4.25, 5.27, 5.15, 5.78)
arrow(s, 10.57, 6.35, 10.57, 6.00)
arrow(s, 4.25, 4.90, 9.10, 4.90, color=MUTED, width=1.5)
label_box(s, 1.40, 7.95, 3.30, 1.70, "loadgen.py", "open-loop · 256 worker · timeout 5 s", fill=YELLOW, color=NAVY, tsize=18, bsize=13)
label_box(s, 5.15, 7.95, 3.05, 1.70, "collect.py", "query_range, step 1 s", fill=NAVY, tsize=18, bsize=13)
label_box(s, 9.10, 7.95, 2.95, 1.70, "Dataset", "combined.csv + analisis", fill=BLUE, tsize=18, bsize=13)
arrow(s, 2.82, 7.95, 2.82, 6.00)
arrow(s, 4.70, 8.80, 5.15, 8.80)
arrow(s, 9.10, 5.60, 7.90, 7.95, color=MUTED, width=1.5)
arrow(s, 8.20, 8.80, 9.10, 8.80)
text(s, 1.55, 7.55, 3.0, 0.35, "HTTP request", size=12, color=MUTED)
# kolom kanan
box(s, 12.85, 3.10, 6.33, 3.55, fill=NAVY)
text(s, 13.20, 3.35, 5.7, 0.45, "KOMPONEN YANG DIMINTA SOAL", size=15, color=YELLOW, weight="SemiBold")
text(s, 13.20, 3.90, 5.75, 2.7, ["✓ Kubernetes/kind", "✓ Application under test", "✓ Workload generator",
                                 "✓ Monitoring & metrics", "✓ Penyimpanan hasil"], size=17, color=WHITE, spacing=4)
box(s, 12.85, 6.85, 6.33, 3.15, fill=YELLOW_LT)
text(s, 13.20, 7.05, 5.7, 0.45, "PENYESUAIAN LOKAL", size=15, color=GOLD, weight="SemiBold")
bullets(s, 13.20, 7.55, 5.75, 2.4, ["HOST_IP 10.28.84.254 → 127.0.0.1",
                                    "Port ingress 80 → 8080 (bentrok HTTP.sys)",
                                    "Linkerd tidak dipasang → metrik ingress-nginx"], size=15, space=5)
notes(s, "Environment dijalankan lengkap di satu mesin: cluster kind 4 node, ingress-nginx sebagai pintu masuk, "
         "dua pod cpu-bound, dan kube-prometheus-stack dengan scrape 5 detik. loadgen mengirim request lewat ingress; "
         "collect.py menarik metrik Prometheus untuk jendela waktu yang sama lalu menggabungkannya per detik. "
         "Semua tahap diotomasi di runbook jalankan-bagian1.sh, dengan log tiap tahap di folder bukti/. "
         "Antisipasi pertanyaan 'kenapa tidak memakai cluster lab?': cluster lab adalah infrastruktur bersama, "
         "uji beban sampai jenuh bisa mengganggu pengguna lain.")

# ---------------------------------------------------------------- 3. APPLICATION ARCHITECTURE
s = content("3 · Application architecture", "cpu-bound: Rantai W → R → P Paling Jelas", 0)
rows = [["Aplikasi di repo", "Kerja per request", "Resource dominan"],
        ["stateless-api", "mengembalikan JSON", "jaringan/framework"],
        ["cpu-bound  ★", "15.000× SHA-256 berantai", "CPU"],
        ["memory-stateful", "simpan KB, tidak dilepas", "memori"],
        ["database-api", "koneksi baru + INSERT", "PostgreSQL"],
        ["cache-api", "INCR di Redis", "jaringan ke Redis"],
        ["microservices", "frontend → backend HTTP", "rantai layanan"]]
table(s, 0.82, 3.10, 11.0, rows, [3.2, 4.6, 3.2], row_h=0.72, size=16, highlight_rows=(2,))
text(s, 0.82, 8.30, 11.0, 1.6,
     [[("Alasan memilih cpu-bound: ", True),
       ("biaya CPU per request hampir tetap, limit CPU ditegakkan CFS sehingga saturasi terlihat sebagai "
        "throttling, dan tanpa HPA kapasitasnya tetap. stateless-api ter-deploy sebagai baseline.", False)]],
     size=16, color=NAVY)
stat_card(s, 12.20, 3.10, 6.98, 2.15, "≈128 RPS", "kapasitas teoretis = 1 core ÷ 7,7–7,9 ms CPU per request",
          fill=NAVY, ncolor=WHITE, lcolor="DCE5F5")
stat_card(s, 12.20, 5.40, 6.98, 2.15, "120,7–123,6", "RPS saat latency patah (knee), 5 dari 6 ramp",
          fill=YELLOW, ncolor=NAVY, lcolor=NAVY)
box(s, 12.20, 7.70, 6.98, 2.30, fill=BLUE_LT)
text(s, 12.50, 7.85, 6.4, 0.45, "KONFIGURASI (TETAP)", size=15, color=BLUE, weight="SemiBold")
bullets(s, 12.50, 8.30, 6.5, 1.7, ["2 pod · request 100m / limit 500m CPU",
                                   "Flask (Werkzeug) 1 proses per pod",
                                   "tanpa HPA, replika selalu 2"], size=15, space=3)
notes(s, "Repo menyediakan enam arsitektur. Kami memilih cpu-bound karena setiap request membakar CPU dalam jumlah "
         "yang hampir sama, sehingga hubungan beban → CPU → latency paling mudah dibuktikan. Kapasitas bisa dihitung "
         "dulu: 1 core dibagi ±7,8 ms per request ≈ 128 RPS, dan hasil ukur knee 121–124 RPS. Teori dan data cocok, "
         "ini memberi kepercayaan pada instrumen. Catatan jujur: estimasi awal kami 200–260 RPS salah karena hanya "
         "menghitung hash; overhead Flask dan nginx ternyata ±2× biaya hash.")

# ---------------------------------------------------------------- 4. EXPERIMENTAL SETUP
s = content("4 · Experimental setup", "Instrumen Diuji Dulu, Baru Dipercaya", 0)
box(s, 0.82, 3.10, 9.03, 5.40, fill=BLUE_LT)
text(s, 1.17, 3.30, 8.4, 0.5, "DESAIN EKSPERIMEN", size=22, color=BLUE, weight="ExtraBold")
text(s, 1.17, 3.95, 8.4, 4.5,
     [[("Variabel bebas: ", True), ("profil & laju workload (constant, ramp, burst).", False)],
      [("Variabel terikat: ", True), ("throughput, latency p95, error rate, CPU, throttling, PSI, memori.", False)],
      [("Variabel terkontrol: ", True), ("image, work=15000, 2 replika, limit 500m, topologi 1+3 node, "
                                          "256 worker, timeout 5 s, sampling 1 s.", False)],
      [("Protokol per run: ", True), ("restart deployment → tunggu 30 s → warm-up 30 s @5 RPS (dibuang) → "
                                        "ukur → cool-down 15 s. Urutan skenario berselang-seling.", False)],
      [("Replikasi: ", True), ("3 per skenario × 2 kampanye (v1 12 Okt, v2 15 Okt; cluster dibuat ulang).", False)]],
     size=18, color=NAVY, spacing=10)
box(s, 10.15, 3.10, 9.03, 5.40, fill=YELLOW_LT)
badge(s, 10.50, 3.30, "!", fill=YELLOW, color=NAVY)
text(s, 11.40, 3.35, 7.5, 0.6, "BUG YANG KAMI TEMUKAN & PERBAIKI", size=21, color=GOLD, weight="ExtraBold")
bullets(s, 10.55, 4.20, 8.3, 4.2,
        [[("Collector membuat PromQL tidak valid: ", True),
          ("re.escape(\"cpu-bound\") → cpu\\-bound → HTTP 400. 5 dari 6 aplikasi kehilangan seluruh metrik "
           "secara diam-diam.", False)],
         [("Nilai pemanggil tertimpa: ", True),
          ("run-experiment.sh mengganti nama aplikasi dengan default yang justru ditolak collector.", False)],
         [("Metrik throttling repo selalu kosong: ", True),
          ("ditambah 6 query (rasio throttling, PSI, CPU 45 s, RPS/5xx/p95 ingress).", False)]],
        size=18, space=12)
callout(s, "Implikasi:", "tanpa perbaikan ini, combined.csv hanya berisi data client, sehingga fenomena di butir 7–8 "
                         "tidak akan pernah terlihat. Patch tersimpan di hasil/patches/.", y=8.75, h=1.25, size=17)
notes(s, "Sebelum percaya data, kami menguji instrumennya. Dua bug di repo membuat metrik sistem hilang tanpa pesan "
         "galat: collector menghasilkan PromQL dengan escape yang tidak sah, dan nilai konfigurasi pemanggil tertimpa. "
         "Metrik throttling bawaan juga kosong karena nama metriknya tidak ada di cAdvisor cluster ini. Semua perbaikan "
         "ada dalam bentuk patch. Desain eksperimen di kiri memisahkan variabel bebas, terikat, dan terkontrol, "
         "dan setiap run dimulai dari pod yang baru di-restart supaya kondisi awal sama.")

# ---------------------------------------------------------------- 5. WORKLOAD SCENARIO
s = content("5 · Workload scenario", "Tiga Pola Beban, Masing-masing 6 Replikasi", 0)
scen = [("E1", "Constant", "100 RPS · 300 s", "±80% kapasitas. Baseline: apakah sistem stabil di bawah kapasitas?",
         [(0, 0.45), (1, 0.45)], BLUE_LT),
        ("E2", "Ramp", "10 → 300 RPS · 600 s", "Naik linear sampai ±2,4× kapasitas. Mencari titik patah (knee).",
         [(0, 0.95), (1, 0.05)], BLUE_LT),
        ("E3", "Burst", "30 → 250 → 30 RPS · 600 s", "Burst ≈ 2× kapasitas pada t = 180–300 s. Tanpa autoscaling.",
         [(0, 0.85), (0.3, 0.85), (0.3, 0.1), (0.5, 0.1), (0.5, 0.85), (1, 0.85)], YELLOW_LT)]
for i, (code, name, param, desc, prof, f) in enumerate(scen):
    x = 0.82 + i * 6.20
    box(s, x, 3.10, 5.96, 5.45, fill=f)
    badge(s, x + 0.30, 3.35, code, d=0.80, fill=BLUE if f == BLUE_LT else YELLOW,
          color=WHITE if f == BLUE_LT else NAVY, size=18)
    text(s, x + 1.30, 3.38, 4.4, 0.6, name, size=26, color=NAVY, weight="ExtraBold")
    text(s, x + 1.30, 3.98, 4.5, 0.45, param, size=16, color=BLUE if f == BLUE_LT else GOLD, weight="SemiBold")
    gx, gy, gw, gh = x + 0.45, 4.75, 5.05, 1.75
    box(s, gx - 0.15, gy - 0.12, gw + 0.30, gh + 0.30, fill=WHITE)
    box(s, gx, gy + gh - 0.02, gw, 0.03, fill="B8C4D4", shape=MSO_SHAPE.RECTANGLE)
    polyline(s, [(gx + px * gw, gy + py * gh) for px, py in prof], color=NAVY, width=4)
    if code == "E3":
        text(s, gx + 0.3 * gw, gy - 0.05, 0.2 * gw, 0.3, "120 s", size=12, color=GOLD, weight="SemiBold",
             align=PP_ALIGN.CENTER)
    text(s, x + 0.35, 6.85, 5.3, 1.6, desc, size=18, color=NAVY)
callout(s, "Kalibrasi:", "estimasi awal (200–260 RPS, hash saja) terlalu tinggi. Setelah pilot, skenario disetel ke "
                         "≈2× kapasitas terukur supaya fenomena saturasi pasti muncul. Total v2: 501.082 request.",
        y=8.75, h=1.25, size=17)
notes(s, "Tiga pola beban dari soal. Constant 100 RPS menguji kestabilan di bawah kapasitas. Ramp 10 ke 300 RPS "
         "menyapu seluruh rentang untuk menemukan knee. Burst 30 ke 250 RPS selama 120 detik meniru lonjakan mendadak "
         "sekitar dua kali kapasitas. Setiap skenario 3 replikasi di dua kampanye, jadi 6 replikasi. Parameter burst "
         "dan ramp ditentukan setelah pilot, bukan ditebak.")

# ---------------------------------------------------------------- 6. METRICS & DATA COLLECTION
s = content("6 · Metrics dan data collection", "Satu Baris per Detik, Dua Sumber Data", 1)
steps = [("run-experiment", "warm-up, ukur, simpan jendela waktu (epoch)"),
         ("workload.csv", "sisi client per 1 s: target, sent, success, failed, p95"),
         ("collect.py", "Prometheus query_range [awal, akhir], step 1 s"),
         ("metrics/*.csv", "16 query per run, status tiap query dicatat"),
         ("combined.csv", "join per timestamp (toleransi 1,5 s), 25 kolom"),
         ("Analisis", "skrip Python (uv) → grafik & indikator")]
for i, (t, d) in enumerate(steps):
    x = 0.82 + i * 3.14
    fill = NAVY if i in (0, 5) else BLUE
    label_box(s, x, 3.15, 2.80, 1.05, t, None, fill=fill, tsize=17)
    box(s, x, 4.35, 2.80, 1.95, fill=BLUE_LT)
    text(s, x + 0.20, 4.48, 2.40, 1.75, d, size=16, color=NAVY)
    if i < 5:
        chevron(s, x + 2.86, 3.45)
rows = [["Kelompok", "Metrik (kolom combined.csv)", "Sumber"],
        ["Workload", "target_rps, sent, achieved_rps", "loadgen"],
        ["Resource", "CPU_USAGE_45S, CPU_THROTTLED_RATIO, CPU_PRESSURE (PSI), memori", "cAdvisor"],
        ["Performance", "p95_latency_ms, success (throughput), failed (error rate)", "loadgen"],
        ["Sisi server", "INGRESS_RPS, INGRESS_LATENCY_P95, koneksi aktif", "ingress-nginx"]]
table(s, 0.82, 6.55, 18.36, rows, [3.0, 11.86, 3.5], row_h=0.66, size=15)
notes(s, "Data dikumpulkan dari dua sisi. Sisi client dari loadgen, sisi server dari Prometheus. collect.py menarik "
         "metrik untuk jendela waktu yang sama lalu menggabungkannya per detik menjadi combined.csv dengan 25 kolom. "
         "Dua catatan metodologi: throughput dihitung dari success, bukan achieved_rps (itu laju kirim); dan CPU "
         "memakai jendela rate 45 detik karena cAdvisor hanya memperbarui statistik setiap 10–17 detik. Jendela ini "
         "nanti penting untuk menafsirkan jeda sinyal CPU. Tanda bahwa dataset bisa dianalisis: metrik ingress cocok "
         "dengan loadgen, misalnya 121 vs 120 RPS saat jenuh.")

# ---------------------------------------------------------------- 7. RESULTS
s = content("7 · Experimental results", "CPU Naik Linear, Latency Patah di ±120 RPS", 1)
s.shapes.add_picture(str(HERE / "grafik/ramp.png"), Inches(0.82), Inches(3.20), width=Inches(11.40))
text(s, 0.82, 9.05, 11.4, 0.9,
     "Ramp 10→300 RPS, 6 replikasi (garis tipis) dan median (tebal). Area kuning = rentang knee. "
     "CPU digeser −24 s untuk mengoreksi jeda metrik.", size=14, color=MUTED)
stat_card(s, 12.60, 3.10, 6.58, 2.20, "21×", "kenaikan p95 saat CPU 98% (59 → 259 ms hanya dari 115 → 125 RPS)",
          fill=NAVY, ncolor=YELLOW, lcolor=WHITE)
stat_card(s, 12.60, 5.45, 6.58, 2.20, "5 dari 6", "ramp patah di 120,7–123,6 RPS; throughput berhenti di 108–120 RPS",
          fill=BLUE_LT)
stat_card(s, 12.60, 7.80, 6.58, 2.20, "53–71%", "CPU rata-rata saat throttling > 5% mulai; 46–63 s sebelum knee",
          fill=YELLOW_LT, ncolor=GOLD)
notes(s, "Hasil utama ramp. CPU naik sebanding beban (7,7–7,9 ms per request), tetapi latency tidak: datar sampai "
         "CPU ±80%, lalu melonjak 21 kali begitu CPU 98%. Setelah knee, throughput berhenti di ±120 RPS, sisanya "
         "menumpuk. Throttling CFS sudah muncul ketika rata-rata CPU baru 53–71% karena kuota dihitung per periode "
         "100 ms. Constant 100 RPS stabil di 5 dari 6 run. Hati-hati menyebut angka p95 absolut setelah knee (detik-an) "
         "karena dibatasi pool 256 worker dan timeout 5 detik; yang kami klaim adalah lokasi knee dan throughput.")

# ---------------------------------------------------------------- 8. PHENOMENON
s = content("8 · Observed phenomenon", "Burst 2 Menit, Gangguan ±5 Menit", 2)
s.shapes.add_picture(str(HERE / "grafik/burst.png"), Inches(0.82), Inches(3.15), width=Inches(11.40))
text(s, 0.82, 9.55, 11.4, 0.5, "Run v2 r2. Kuning = burst; abu-abu = beban sudah normal tetapi antrean masih dikuras.",
     size=14, color=MUTED)
stat_card(s, 12.60, 3.10, 6.58, 2.20, "2,5–3,2×", "lama gangguan ÷ lama burst (5 run); v2 r3 belum pulih > 300 s",
          fill=NAVY, ncolor=YELLOW, lcolor=WHITE)
stat_card(s, 12.60, 5.45, 6.58, 2.20, "±16.000", "request menumpuk di puncak (15.819–18.968); CPU tetap 96–98% setelah beban turun",
          fill=BLUE_LT)
stat_card(s, 12.60, 7.80, 6.58, 2.20, "182 ≈ 183 s",
          "model: pulih ≈ antrean ÷ (kapasitas − beban normal) vs hasil ukur", fill=YELLOW_LT, ncolor=GOLD)
notes(s, "Fenomena utama. Apa yang terjadi: burst 120 detik ke 250 RPS melebihi kapasitas 117 RPS, ±130 request per "
         "detik menumpuk. Setelah beban kembali 30 RPS, sistem masih harus menguras ±16.000 request; CPU tetap penuh dan "
         "latency tetap tinggi selama 183–263 detik. Kondisinya: beban > kapasitas, pod tetap 2, request tidak dibuang. "
         "Metriknya: selisih target_rps dan success, backlog kumulatif, CPU_USAGE_45S, p95. Rumus antrean sederhana "
         "memprediksi waktu pulih 182 s dan hasil ukur 183 s, jadi ini perilaku antrean yang bisa dijelaskan, bukan "
         "kebetulan. Mengapa penting: pelanggaran SLO berlangsung lebih lama daripada yang terlihat dari grafik beban, "
         "dan autoscaler yang mengurangi pod berdasarkan beban masuk akan terlalu cepat scale-down.")

# ---------------------------------------------------------------- 8b. PHENOMENON (2)
s = content("8b · Observed phenomenon", "Kelebihan Beban Tidak Hilang, Hanya Pindah", 2)
text(s, 0.82, 3.10, 8.9, 0.5, "Di mana antrean berada mengubah bentuk kerusakan", size=19, color=NAVY, weight="ExtraBold")
rows = [["Saat burst 250 RPS", "256 worker (2 run)", "2.000 worker (1 run)"],
        ["Request tiba di ingress", "114 / 118 RPS", "250 RPS"],
        ["Sukses per detik", "114 / 118", "72"],
        ["Gagal (timeout 5 s)", "0,1% / 0%", "71%"],
        ["Pulih setelah burst", "196 / 183 s", "14 s"],
        ["Antrean ada di", "load generator", "server"]]
table(s, 0.82, 3.70, 8.90, rows, [3.3, 2.8, 2.8], row_h=0.70, size=16, highlight_rows=(3,))
text(s, 0.82, 8.00, 8.9, 0.7, "Pulih cepat bukan berarti baik: 71% request gagal dan CPU penuh mengerjakan request "
                              "yang sudah ditinggal client (Huang dkk., 2022).", size=14, color=MUTED)
text(s, 10.15, 3.10, 9.0, 0.5, "Kapan tiap sinyal bereaksi setelah burst mulai (detik)", size=19, color=NAVY,
     weight="ExtraBold")
cats = ["Latency p95 > 100 ms (6 run)", "Koneksi aktif ingress* (1 run)", "CPU throttling > 5% (6–12 s)",
        "RPS ingress ≥ 150* (1 run)", "CPU naik 50% (23–25 s)", "CPU naik 90% (34–46 s)"]
bar_chart(s, 10.15, 3.60, 9.03, 4.95, cats, [1, 3, 10, 18, 24, 38], highlight=[1, 2], horizontal=True, label_size=14)
text(s, 10.15, 8.55, 9.03, 0.5, "Median; * = uji 2.000 worker. CPU = Prometheus rate 45 s, bukan metrics-server.",
     size=13, color=MUTED)
callout(s, "Temuan:", "koneksi aktif dan throttling bereaksi 2–8× lebih awal daripada CPU. RPS ingress tidak otomatis "
                      "lebih cepat, dan buta jika antrean tertahan di client.", y=9.05, h=1.0, size=16)
notes(s, "Slide ini menjawab keberatan yang paling mungkin: apakah gangguan 5 menit itu artefak load generator? "
         "Sebagian ya: dengan 256 worker antrean ada di client. Kami menguji 2.000 worker supaya semua request sampai ke "
         "server. Hasilnya sistem pulih dalam 14 detik, tetapi 71% request gagal. Jadi beban yang tidak terlayani tidak "
         "hilang, hanya berubah dari antre lama menjadi gagal massal. Kanan: kecepatan tiap sinyal. CPU di pipeline "
         "Prometheus kami baru naik setengahnya setelah 23–25 detik, sementara throttling 6–12 detik dan koneksi aktif "
         "3 detik. Jujur: RPS ingress justru 18 detik dan uji 2.000 worker baru 1 run, jadi ini bahan research question, "
         "bukan kesimpulan.")

# ---------------------------------------------------------------- 9. PROBLEM & RQ
s = content("9 · Research problem dan research question", "Autoscaler Melihat Terlambat dan Terpotong", [3, 4])
box(s, 0.82, 3.10, 9.03, 2.55, fill=BLUE_LT)
badge(s, 1.12, 3.35, "1")
text(s, 2.05, 3.35, 7.6, 0.6, "Sinyal CPU terlambat", size=22, color=NAVY, weight="ExtraBold")
text(s, 2.05, 3.95, 7.6, 1.6, "Di pipeline kami, CPU baru naik 50% setelah 23–25 s, padahal latency rusak dalam "
                              "1 s. Setiap detik keterlambatan menambah ±130 request ke antrean.", size=18, color=NAVY)
box(s, 0.82, 5.85, 9.03, 2.55, fill=BLUE_LT)
badge(s, 1.12, 6.10, "2")
text(s, 2.05, 6.10, 7.6, 0.6, "Sinyal CPU terpotong di 100%", size=22, color=NAVY, weight="ExtraBold")
text(s, 2.05, 6.70, 7.6, 1.6, "Beban 2× kapasitas tetap terbaca 100%, bukan 200%. HPA tidak tahu besar kekurangannya, "
                              "jadi pod ditambah bertahap, tiap langkah menunggu siklus 15 s.", size=18, color=NAVY)
box(s, 10.15, 3.10, 9.03, 5.30, fill=NAVY)
text(s, 10.55, 3.35, 8.3, 0.5, "RESEARCH QUESTION", size=16, color=YELLOW, weight="SemiBold")
text(s, 10.55, 3.90, 8.3, 4.4,
     "Sinyal awal mana (koneksi aktif, CPU throttling, atau RPS ingress) yang paling tepat memicu "
     "autoscaling saat burst, seberapa besar ia memperpendek gangguan dibanding HPA berbasis CPU, "
     "dan berapa biaya resource-nya?", size=23, color=WHITE, weight="SemiBold")
subs = [("RQ1", "Pemilihan sinyal", "korelasi, lead time, tidak mentok, alarm palsu"),
        ("RQ2", "Dampak", "lama gangguan, antrean puncak, % gagal"),
        ("RQ3", "Biaya", "pod-detik, scaling yang tidak perlu")]
for i, (c, t, d) in enumerate(subs):
    x = 0.82 + i * 6.21
    box(s, x, 8.60, 5.94, 1.40, fill=YELLOW_LT)
    badge(s, x + 0.25, 8.88, c, d=0.85, fill=YELLOW, color=NAVY, size=15)
    text(s, x + 1.30, 8.72, 4.5, 0.5, t, size=19, color=GOLD, weight="ExtraBold")
    text(s, x + 1.30, 9.25, 4.5, 0.7, d, size=15, color=NAVY)
notes(s, "Dari observasi ke masalah. Masalah 1: sinyal CPU terlambat. Kami sengaja menyebut 'di pipeline kami', karena "
         "HPA memakai metrics-server, bukan Prometheus, dan jeda metrics-server belum kami ukur; itu bagian evaluasi. "
         "Masalah 2 lebih fundamental: CPU tidak bisa melebihi limit, jadi saat beban 2× kapasitas HPA hanya melihat "
         "100%. Research question dirumuskan netral: kami tidak mengasumsikan sinyal mana yang menang, karena data "
         "slide 8b menunjukkan RPS ingress tidak selalu lebih cepat. Kategori: autoscaling, dengan kaitan ke "
         "observability dan SLA/QoS management.")

# ---------------------------------------------------------------- 10. PROPOSED CONTRIBUTION
s = content("10 · Proposed contribution", "Ukur Jeda Sinyal, Lalu Bandingkan Adil", 5)
steps = [("Karakterisasi", "Ukur jeda tiap sinyal (CPU via metrics-server, throttling, koneksi aktif, RPS ingress) "
                           "pada burst terkendali."),
         ("Seleksi sinyal", "Tiga kriteria sekaligus: korelasi dengan latency, lead time, dan tidak mentok saat "
                            "kelebihan beban."),
         ("Autoscaler", "HPA dengan sinyal terpilih lewat prometheus-adapter atau KEDA; pod dihitung langsung "
                        "dari besar beban."),
         ("Evaluasi", "Bandingkan dengan HPA-CPU di cluster nyata, termasuk efek letak antrean (client vs server).")]
for i, (t, d) in enumerate(steps):
    x = 0.82 + i * 4.67
    label_box(s, x, 3.15, 4.30, 1.05, t, None, fill=NAVY if i in (0, 3) else BLUE, tsize=19)
    box(s, x, 4.35, 4.30, 2.45, fill=BLUE_LT)
    text(s, x + 0.25, 4.50, 3.80, 2.2, d, size=18, color=NAVY)
    if i < 3:
        chevron(s, x + 4.34, 3.45)
box(s, 0.82, 7.05, 18.36, 2.15, fill=YELLOW_LT)
text(s, 1.20, 7.20, 5, 0.5, "HIPOTESIS (DIUJI, BELUM TERBUKTI)", size=16, color=GOLD, weight="SemiBold")
text(s, 1.20, 7.70, 17.6, 1.5,
     [[("H1 ", True), ("Sinyal terpilih mendeteksi burst ≥ 10 s lebih awal daripada CPU.   ", False),
       ("H2 ", True), ("Lama gangguan turun ≥ 30% dibanding HPA-CPU.   ", False),
       ("H3 ", True), ("Pod-detik tidak lebih besar, karena pod ditambah sekaligus dalam jumlah tepat.", False)]],
     size=19, color=NAVY)
text(s, 0.82, 9.35, 18.36, 0.7,
     "Posisi: sinyal berbasis request bukan ide baru (Nguyen dkk., 2020; Knative KPA); throttling berkorelasi dengan "
     "latency (Wang dkk., 2024); sinyal ingress baru diuji lewat simulasi (Marković dkk., 2026). Kebaruan kami = "
     "pengukuran dan perbandingan terkendali di cluster nyata.", size=15, color=MUTED)
notes(s, "Usulan kontribusi berbentuk empat langkah. Pertama, karakterisasi: berapa detik jeda tiap sinyal di pipeline "
         "Kubernetes standar saat burst. Kedua, seleksi sinyal dengan tiga kriteria; korelasi saja menyesatkan, karena "
         "CPU sangat berkorelasi dengan latency di ramp padahal terlambat 20–32 detik. Ketiga, autoscaler HPA dengan "
         "sinyal terpilih. Keempat, evaluasi terkendali. Kami terbuka bahwa ide sinyal request sudah ada; yang belum ada "
         "adalah pengukuran jeda dan perbandingan langsung di cluster nyata, termasuk pengaruh letak antrean.")

# ---------------------------------------------------------------- 11. EVALUATION DESIGN
s = content("11 · Evaluation design", "Lima Konfigurasi, Burst yang Sama", 6)
confs = [("K0", "Tanpa autoscaling", "baseline; datanya sudah ada (6 run burst)"),
         ("K1", "HPA berbasis CPU", "metrics-server, target 70%; pembanding utama"),
         ("K2", "HPA koneksi aktif", "nginx_ingress active connections via adapter"),
         ("K3", "HPA throttling ratio", "throttled_periods / periods per pod"),
         ("K4", "HPA RPS ingress", "rate request ingress; uji efek letak antrean")]
for i, (c, t, d) in enumerate(confs):
    y = 3.10 + i * 0.95
    box(s, 0.82, y, 11.0, 0.82, fill=BLUE_LT if i else YELLOW_LT)
    badge(s, 1.00, y + 0.08, c, d=0.66, fill=BLUE if i else YELLOW, color=WHITE if i else NAVY, size=14)
    text(s, 1.90, y, 3.9, 0.82, t, size=18, color=NAVY, weight="ExtraBold", anchor=MSO_ANCHOR.MIDDLE)
    text(s, 5.85, y, 5.8, 0.82, d, size=16, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
box(s, 0.82, 7.95, 11.0, 2.05, fill=YELLOW_LT)
text(s, 1.15, 8.08, 10.4, 0.45, "PERKIRAAN MODEL ANTREAN · BUKAN HASIL UKUR", size=15, color=GOLD, weight="SemiBold")
text(s, 1.15, 8.55, 10.4, 1.4,
     [[("Lama gangguan: ", True), ("tanpa autoscaling 304 s (ukur: 303–316 s) · HPA-CPU 97–121 s · "
                                   "HPA-RPS 52 s.", False)],
      [("Asumsi belum teruji: ", True), ("kapasitas naik linear terhadap jumlah pod.", False)]],
     size=17, color=NAVY, spacing=6)
box(s, 12.15, 3.10, 7.03, 4.60, fill=NAVY)
text(s, 12.50, 3.30, 6.4, 0.5, "METRIK EVALUASI", size=17, color=WHITE, weight="ExtraBold")
text(s, 12.50, 3.90, 6.4, 3.8,
     [[("Kinerja", True)], "lama gangguan, antrean puncak, % gagal, detik p95 di atas SLO",
      [("Kecepatan", True)], "waktu deteksi burst, waktu sampai pod baru siap",
      [("Biaya", True)], "pod-detik; scale-up tak perlu pada beban constant"],
     size=18, color=WHITE, spacing=8)
tb = s.shapes[-1].text_frame
for idx in (0, 2, 4):
    tb.paragraphs[idx].runs[0].font.color.rgb = RGBColor.from_string(YELLOW)
box(s, 12.15, 7.85, 7.03, 2.15, fill=BLUE_LT)
text(s, 12.50, 7.98, 6.4, 0.45, "PROTOKOL", size=15, color=BLUE, weight="SemiBold")
bullets(s, 12.50, 8.42, 6.5, 1.6, ["burst 250 RPS × 120 s + variasi besar/durasi",
                                   "≥ 5 ulangan per konfigurasi, urutan acak",
                                   "≥ 2.000 worker; request = limit 500m"], size=16, space=3)
notes(s, "Desain evaluasi menguji lima konfigurasi dengan burst yang sama seperti eksperimen Bagian 1, sehingga K0 "
         "sudah punya data. K1 adalah pembanding utama: HPA CPU standar dengan metrics-server, yang sekaligus mengukur "
         "jeda HPA sungguhan. K2–K4 adalah kandidat sinyal awal dari slide 8b. Beban constant dipakai untuk menghitung "
         "alarm palsu. Model antrean kami memperkirakan HPA-CPU sudah memangkas gangguan dari 304 ke ±100 detik, jadi "
         "pertanyaannya bukan perlu autoscaling atau tidak, tetapi sinyal mana. Angka model hanya untuk menentukan ukuran "
         "efek yang realistis, bukan klaim hasil.")

# ---------------------------------------------------------------- 12. EXPECTED CONTRIBUTION
s = content("12 · Expected contribution", "Yang Akan Dihasilkan Penelitian Ini", [5, 6])
exp = [("1", "KARAKTERISASI", "Tabel jeda tiap sinyal di pipeline Kubernetes standar saat burst, dengan dataset dan "
                              "skrip yang bisa diulang.", BLUE_LT, BLUE),
       ("2", "BUKTI TERKENDALI", "Berapa detik dan berapa persen gangguan yang dihemat sinyal awal dibanding HPA-CPU, "
                                 "beserta biaya pod-detiknya.", BLUE_LT, BLUE),
       ("3", "PANDUAN PRAKTIS", "Durasi pemulihan sebagai metrik utama, dan letak antrean (client vs server) sebagai "
                                "penentu sinyal mana yang bisa dipakai.", YELLOW_LT, YELLOW)]
for i, (n, t, d, f, bf) in enumerate(exp):
    x = 0.82 + i * 6.21
    box(s, x, 3.10, 5.94, 5.35, fill=f)
    badge(s, x + 0.35, 3.40, n, d=1.00, fill=bf, color=WHITE if bf == BLUE else NAVY, size=28)
    text(s, x + 0.35, 4.65, 5.3, 0.5, t, size=17, color=GOLD if f == YELLOW_LT else BLUE, weight="SemiBold")
    text(s, x + 0.35, 5.20, 5.25, 3.1, d, size=23, color=NAVY)
callout(s, "Rantai:", "burst 2× kapasitas (Experiment) → antrean ±16.000, CPU terlambat 23–25 s (Measurement) → "
                      "gangguan 2,5–3,2× (Observation) → sinyal mana memicu lebih awal? (RQ) → 5 konfigurasi (Evaluation).",
        y=8.70, h=1.30, size=16)
notes(s, "Penutup inti. Tiga kontribusi yang diharapkan: karakterisasi jeda sinyal, bukti terkendali tentang manfaat "
         "dan biaya, serta panduan praktis tentang metrik pemulihan dan letak antrean. Bar bawah merangkum seluruh rantai "
         "dari eksperimen sampai evaluasi dengan angka nyata. Kalau ditanya 'apa yang paling meyakinkan dari data "
         "Anda', jawab: knee yang konsisten di 121–124 RPS dan waktu pulih yang cocok dengan model antrean.")

# ---------------------------------------------------------------- DIVIDER LAMPIRAN
s = new_slide(prs, bg=NAVY)
box(s, 0, 0, 0.55, 11.25, fill=YELLOW, shape=MSO_SHAPE.RECTANGLE)
text(s, 1.40, 3.20, 17, 1.4, "LAMPIRAN", size=72, color=WHITE, weight="ExtraBold")
text(s, 1.40, 4.75, 17, 0.6, "Detail untuk sesi tanya jawab", size=26, color=YELLOW, weight="SemiBold")
text(s, 1.40, 5.55, 16, 1.4, "A. Kapasitas saat jenuh tidak stabil  ·  B. Ancaman validitas  ·  "
                             "C. Arah lanjutan: bottleneck non-CPU  ·  Referensi", size=20, color="DCE5F5")

# ---------------------------------------------------------------- A. KAPASITAS TIDAK STABIL
s = content("Lampiran A · Fenomena tambahan", "Saat Jenuh, Kapasitas Bisa Turun ±20%", 2)
rows = [["Kelompok", "Run", "Throughput saat penuh", "CPU per request"],
        ["Tidak jenuh", "5 run constant", "100 RPS", "7,70–7,89 ms"],
        ["Jenuh, kapasitas normal", "8 run", "113–120 RPS", "8,09–8,60 ms"],
        ["Jenuh, kapasitas rendah", "5 run (ketiga skenario, v1 & v2)", "91–108 RPS", "9,0–10,3 ms"]]
table(s, 0.82, 3.10, 18.36, rows, [4.6, 6.0, 3.9, 3.86], row_h=0.80, size=17, highlight_rows=(3,))
box(s, 0.82, 6.55, 9.03, 2.0, fill=BLUE_LT)
text(s, 1.17, 6.70, 8.4, 1.8, [[("Yang sudah disingkirkan: ", True),
                                ("penempatan pod, beban host (CPU 6–9,5%, steal 0), restart, container lain. "
                                 "Konfigurasi identik di semua run.", False)]], size=18, color=NAVY)
box(s, 10.15, 6.55, 9.03, 2.0, fill=YELLOW_LT)
text(s, 10.50, 6.70, 8.4, 1.8, [[("Hipotesis (belum terbukti): ", True),
                                 ("pola mirip metastable failure (Bronson dkk., 2021); dugaan ratusan thread Werkzeug "
                                  "berebut GIL dan kuota CFS.", False)]], size=18, color=NAVY)
callout(s, "Dampak:", "kapasitas 91 RPS membuat v2 burst r3 tidak pulih sampai jendela berakhir. Turun 22% kapasitas → "
                      "waktu pulih naik > 64%.", y=8.75, h=1.25, size=17)
notes(s, "Temuan sampingan yang tidak kami jadikan inti karena penyebabnya belum diketahui. Pada 5 dari 13 run yang jenuh, "
         "CPU yang terpakai sama (±1 core), tetapi throughput lebih rendah, artinya biaya CPU per request naik. Contoh "
         "paling jelas adalah v1 constant r3 yang jenuh pada 100 RPS padahal lima run lain sehat. Kami menyebutnya mirip "
         "metastable failure, tetapi hanya sebagai hipotesis. Verifikasinya perlu constant 90/100/110 RPS dengan lebih "
         "banyak replikasi dan urutan acak.")

# ---------------------------------------------------------------- B. ANCAMAN VALIDITAS
s = content("Lampiran B · Analisis kritis", "Ancaman Validitas dan Mitigasinya", 1)
text(s, 0.82, 3.05, 7.3, 0.45, "KETERBATASAN", size=16, color=GOLD, weight="SemiBold")
text(s, 8.92, 3.05, 10.2, 0.45, "MITIGASI / CARA MENAFSIRKAN", size=16, color=BLUE, weight="SemiBold")
pairs = [("p95 saat jenuh dibatasi pool 256 worker & timeout 5 s (coordinated omission; Tene, 2013)",
          [("Klaim memakai ", False), ("lokasi knee, throughput, waktu pulih", True), ("; Little: 120 × 2,12 s ≈ 256", False)]),
         ("Antrean burst tertahan di client, bukan server",
          [("Uji K1 2.000 worker", True), (" (1 run); evaluasi memakai ≥ 2.000 worker", False)]),
         ("Jeda CPU berasal dari pipeline Prometheus (rate 45 s, cAdvisor 10–17 s)",
          [("Jeda HPA nyata ", False), ("diukur di evaluasi", True), (" dengan metrics-server", False)]),
         ("n = 6 per skenario, urutan tidak diacak",
          [("Laporkan ", False), ("median + rentang", True), ("; evaluasi ≥ 5 ulangan, urutan acak", False)]),
         ("Satu host kind, satu aplikasi, server dev Werkzeug",
          [("Klaim dibatasi pada setup ini; ", False), ("generalisasi", True), (" = pekerjaan lanjut", False)])]
for i, (k, m) in enumerate(pairs):
    y = 3.55 + i * 1.31
    box(s, 0.82, y, 7.35, 1.16, fill=YELLOW_LT)
    text(s, 1.07, y, 6.9, 1.16, k, size=17, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
    chevron(s, 8.37, y + 0.33, w=0.38, h=0.50)
    box(s, 8.92, y, 10.26, 1.16, fill=BLUE_LT)
    text(s, 9.17, y, 9.8, 1.16, [m], size=19, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
notes(s, "Slide ini menunjukkan bahwa kami sadar batas data kami. Yang paling penting: angka p95 absolut saat jenuh "
         "adalah angka alat ukur, terbukti dengan hukum Little (120 RPS × 2,12 s ≈ 256 = ukuran pool). Karena itu semua "
         "klaim kuantitatif memakai lokasi knee, throughput, dan waktu pulih. Jeda CPU 23–25 detik juga berasal dari "
         "pipeline Prometheus kami, sehingga jeda HPA yang sebenarnya menjadi hal yang diukur di evaluasi.")

# ---------------------------------------------------------------- C. ARAH LANJUTAN
s = content("Lampiran C · Arah lanjutan (pilot)", "Bila Bottleneck Bukan CPU, HPA Salah Sasaran", 2)
text(s, 0.82, 3.10, 18.3, 0.9,
     "Aplikasi buatan sendiri \"rekap-suara\" (Flask + PostgreSQL, namespace terpisah, instrumen repo yang sama). "
     "A1 = satu baris total nasional (lock), A3 = agregasi tertunda (tanpa lock). Ramp, 2 ulangan per mode.",
     size=16, color=NAVY)
rows = [["Knee (throughput < 90% target)", "2 pod agregasi", "4 pod agregasi", "Perubahan"],
        ["A1: lock baris total", "275 / 275 RPS", "300 / 275 RPS", "hampir tidak bergeser"],
        ["A3: tanpa lock", "325 / 325 RPS", "500 / 525 RPS", "+55–60%"]]
table(s, 0.82, 4.15, 18.36, rows, [5.6, 4.0, 4.0, 4.76], row_h=0.80, size=17, highlight_rows=(1,))
box(s, 0.82, 6.70, 9.03, 1.85, fill=BLUE_LT)
text(s, 1.17, 6.85, 8.4, 1.6, [[("Temuan pilot: ", True),
                                ("pada A1, menggandakan pod hanya menambah koneksi yang ikut antre lock "
                                 "(±20 → ±40); throughput setelah kolaps tetap 0.", False)]], size=18, color=NAVY)
box(s, 10.15, 6.70, 9.03, 1.85, fill=YELLOW_LT)
text(s, 10.50, 6.85, 8.4, 1.6, [[("Status jujur: ", True),
                                 ("baru Fase 1 (uji kelayakan, keputusan GO). Belum ada burst, rantai microservice, "
                                  "maupun HPA. Hipotesis \"HPA salah sasaran\" belum diuji.", False)]], size=18, color=NAVY)
callout(s, "Kaitan:", "melengkapi RQ utama. Sinyal awal hanya berguna bila bottleneck-nya bisa di-scale; "
                      "pada bottleneck lock, menambah pod tidak menolong.", y=8.75, h=1.25, size=17)
notes(s, "Arah lanjutan yang sedang kami rintis di my-experiment. Pertanyaannya: bagaimana jika bottleneck bukan CPU? Pada "
         "mode A1 semua transaksi mengantre lock satu baris, sehingga menggandakan pod tidak menggeser knee. Pada A3 lock "
         "dihilangkan dan knee naik 55–60% saat pod digandakan. Ini masih pilot dengan 2 ulangan per mode, jadi kami "
         "tampilkan sebagai arah, bukan hasil.")

# ---------------------------------------------------------------- REFERENSI
s = new_slide(prs)
chrome(s)
header(s, "Penutup", "Referensi")
refs = [
    "Bronson, N., Aghayev, A., Charapko, A., & Zhu, T. (2021). Metastable failures in distributed systems. HotOS '21, 221–227. https://doi.org/10.1145/3458336.3465286",
    "Dean, J., & Barroso, L. A. (2013). The tail at scale. Communications of the ACM, 56(2), 74–80. https://doi.org/10.1145/2408776.2408794",
    "Huang, L., Magnusson, M., Muralikrishna, A. B., Estyak, S., Isaacs, R., Aghayev, A., Zhu, T., & Charapko, A. (2022). Metastable failures in the wild. OSDI 22, 73–90. USENIX Association.",
    "Knative Authors. (n.d.). Additional autoscaling configuration for Knative Pod Autoscaler. Diakses 16 Oktober 2026, dari https://knative.dev/docs/serving/autoscaling/kpa-specific/",
    "Little, J. D. C. (1961). A proof for the queuing formula: L = λW. Operations Research, 9(3), 383–387. https://doi.org/10.1287/opre.9.3.383",
    "Marković, M., Soleša, D., & Karabašević, D. (2026). A simulation-based latency-aware autoscaling model for LMS platforms in Kubernetes environments. Electronics, 15(11), 2336. https://doi.org/10.3390/electronics15112336",
    "Mi, N., Casale, G., Cherkasova, L., & Smirni, E. (2009). Injecting realistic burstiness to a traditional client-server benchmark. ICAC '09, 149–158. https://doi.org/10.1145/1555228.1555267",
    "Nguyen, T.-T., Yeom, Y.-J., Kim, T., Park, D.-H., & Kim, S. (2020). Horizontal pod autoscaling in Kubernetes for elastic container orchestration. Sensors, 20(16), 4621. https://doi.org/10.3390/s20164621",
    "Tene, G. (2013). How NOT to measure latency [Presentasi]. QCon London 2013.",
    "The Kubernetes Authors. (n.d.). Horizontal Pod Autoscaling. Diakses 16 Oktober 2026, dari https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/",
    "Wang, Z., Li, P., Liang, C.-J. M., Wu, F., & Yan, F. Y. (2024). Autothrottle: A practical bi-level approach to resource management for SLO-targeted microservices. NSDI 24, 149–165. USENIX Association.",
]
for i, r in enumerate(refs):
    col, row = divmod(i, 6)
    x, y = 0.82 + col * 9.33, 3.10 + row * 1.16
    badge(s, x, y + 0.05, str(i + 1), d=0.45, size=12)
    text(s, x + 0.60, y, 8.45, 1.10, r, size=14, color=NAVY)
notes(s, "Daftar pustaka lengkap (24 entri, APA 7) ada di LAPORAN-BAGIAN-2-3.md; slide ini memuat sumber yang dikutip "
         "di slide. Semua DOI sudah dicek ke Crossref pada 16–19 Oktober 2026.")

# ---------------------------------------------------------------- PENUTUP
s = new_slide(prs, bg=NAVY)
box(s, 0, 0, 0.55, 11.25, fill=YELLOW, shape=MSO_SHAPE.RECTANGLE)
text(s, 1.40, 3.40, 17, 1.6, "TERIMA KASIH", size=80, color=WHITE, weight="ExtraBold")
text(s, 1.40, 5.10, 17, 0.6, "Data, skrip, dan log tersedia di repositori tugas (hasil/).", size=20, color="DCE5F5")
box(s, 1.40, 6.30, 12.0, 0.95, fill=YELLOW, radius=0.5)
text(s, 1.40, 6.30, 12.0, 0.95, "  ·  ".join(n for n, _ in ANGGOTA), size=22, color=NAVY, weight="SemiBold",
     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

prs.save(OUT)
print("tersimpan:", OUT, "|", len(prs.slides), "slide")
