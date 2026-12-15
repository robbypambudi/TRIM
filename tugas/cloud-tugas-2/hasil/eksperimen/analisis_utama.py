"""Analisis pra-registrasi Tugas 2 (PRAREGISTRASI-T2.md §4, §6, §7). Satu skrip, keluaran CSV + ringkasan teks.

Alur:
  1. Baca setiap run di folder hasil (run.csv, <id>.meta.json, <id>.autoscaler.csv, injeksi_pod.csv, pod.csv,
     snapshot Jaeger). Sel/blok diambil dari meta["utama"] (run-utama.sh); untuk data pilot disimpulkan dari
     skenario + sampling dan diberi label EKSPLORATIF.
  2. Agregasi ke tingkat run (§6.3): median 7 jendela injeksi untuk besaran kontinu, proporsi k/7 untuk akurasi,
     laju diam, dan porsi lolos CI. CI = 0 -> NA; CI run terdefinisi bila >= 3 dari 7 jendela terdefinisi.
  3. Pengecualian berurutan O6 -> O6b -> O7 (§7), alasan pertama dicatat.
  4. IK 95% bootstrap persentil tingkat run, B = 10 000, seed tetap, resampel di dalam sel/level (§6.5).
  5. Hipotesis H1a, H1b, H2a, H2b, H3a, H3b, H4 (§4.2) dan estimand deskriptif §4.3 butir 1-5.
  6. Tiga varian: utama (O6+O6b+O7, replikasi 1-10 untuk analisis lintas blok), sensitivitas tanpa O6b/O7, dan
     sensitivitas boundary dengan semua replikasi sel bersama.

Pemakaian (versi paket dicatat di README.md dan <keluaran>/versi.txt):
  uv run --offline --no-project --python 3.12.9 --with pandas==2.3.3 --with numpy==2.5.5 \\
      python -I analisis_utama.py <folder_hasil> [<folder_hasil> ...] --keluaran <folder_keluaran> [--B 10000]
"""
import argparse
import json
import math
import pathlib
import platform
import sys
import warnings
import zlib

import numpy as np
import pandas as pd

# Median/rerata sel kosong (mis. level tanpa run sah) memang NA; peringatan numpy-nya tidak informatif.
warnings.filterwarnings("ignore", message="Mean of empty slice", category=RuntimeWarning)
EKS = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(EKS))
from jaeger_buang import porsi_dibuang  # noqa: E402
from rancangan_utama import SEL, core  # noqa: E402

# ------------------------------------------------------------------ konstanta pra-registrasi (§4-§7)
SEED = 20261216
B_BAWAAN = 10_000
SLO_MS, CI_MIN, THR_MIN = 12.35, 4.0, 0.5
N_INJ, N_PRA, LAMA_S = 7, 3, 120
MIN_JENDELA_CI = 3              # CI run terdefinisi bila >= 3 dari 7 jendela terdefinisi (§6.3)
MIN_LOLOS = 4                   # Y_RI / Y_CI = 1 bila >= 4 dari 7 jendela (§6.3)
MIN_RUN_SAH = 8                 # < 8 run sah pada sel yang dibutuhkan -> tidak dapat diputuskan (§4.1)
MIN_REPLIKASI = 8               # < 8 replikasi lengkap -> semua hasil eksploratif (§5.4)
O7_BUANG = 0.05
O7_NTRACE = {"0.1": 100, "1.0": 1000}
ATURAN = ["lokalisasi", "naif", "ri_saja", "throttle", "trim"]
SVC_NOL = ["text-service", "media-service", "user-service"]   # nol: text = acuan; media/user untuk boundary/E-S
KOLOM_SINYAL = ["ri", "ci", "thr", "p99_ms", "p50_ms", "p50_dicp_ms", "p99_dicp_ms", "n_dicp", "porsi_cp", "ci_all", "n"]


def sampling_teks(v):
    try:
        return f"{float(v):.1f}"
    except (TypeError, ValueError):
        return "0.1"


def svc_dari(sk):
    return None if sk == "nol" else sk.split(":")[0] + "-service"


def eksperimen_dari(sk, smp):
    """Sel rancangan untuk (skenario, sampling); dipakai bila meta tidak punya "utama" (data pilot)."""
    for eks, _, s, daftar in SEL:
        if s == smp and sk in daftar:
            return eks
    return "lain"


# ------------------------------------------------------------------ 1-3. tingkat run
def baca_run(folder, run, inj_pod):
    rid = run["id"]
    meta = json.load(open(folder / f"{rid}.meta.json"))
    sk = meta["SK"]
    smp = sampling_teks(meta.get("sampling", "0.1"))
    ut = meta.get("utama") or {}
    info = {"id": rid, "folder": folder.name, "skenario": sk, "sampling": smp,
            "sampling_rencana": ut.get("sampling_rencana", smp),
            "eksperimen": ut.get("eksperimen") or eksperimen_dari(sk, smp),
            "blok": int(ut.get("blok", 1)), "pilot": int(not ut), "node": meta.get("node"),
            "id_asal": rid[:-3] if rid.endswith("-g1") else rid, "pengganti": int(rid.endswith("-g1")),
            "core": core(sk) if core(sk) is not None else (0.0 if sk == "nol" else np.nan)}
    # t0 = cap kirim injeksi pertama ke pod sasaran di dalam run ini (§6.1); t1 = t0 + 120 s.
    kirim = inj_pod[(inj_pod.t_kirim_unix >= meta["t0"]) & (inj_pod.t_kirim_unix <= meta["t1"])]
    t0 = float(kirim.t_kirim_unix.min()) if len(kirim) else meta["t_inj"]
    t0m = float(kirim.loc[kirim.t_kirim_unix.idxmin(), "t_kirim_mono"]) \
        if len(kirim) and "t_kirim_mono" in kirim and pd.notna(kirim.t_kirim_mono.min()) else np.nan
    t1 = t0 + LAMA_S
    w = pd.read_csv(folder / f"{rid}.autoscaler.csv", dtype={c: str for c in
                    ["kf_naif", "kf_lokalisasi", "kf_throttle", "kf_trim", "kf_ri_saja", "kf_ci_lolos", "galat"]})
    for c in ["kf_naif", "kf_lokalisasi", "kf_throttle", "kf_trim", "kf_ri_saja", "kf_ci_lolos", "galat"]:
        w[c] = w[c].fillna("")
    inj_w = w[(w.jendela_mulai_unix >= t0) & (w.jendela_akhir_unix <= t1)].head(N_INJ)
    pra_w = w.head(N_PRA)
    info.update({"t0_unix": t0, "t0_mono": t0m, "n_jendela": len(w), "n_inj": len(inj_w),
                 "p99_cp_inj": inj_w.p99_cp_ms.median(), "p50_cp_inj": inj_w.p50_cp_ms.median(),
                 "p99_cp_pra": pra_w.p99_cp_ms.median(), "n_trace_min_inj": inj_w.n_trace.min(),
                 "galat_inj": int((inj_w.galat != "").sum()), "picu_inj": inj_w.picu.mean()})
    sasaran = svc_dari(sk)
    for r in ATURAN:     # laju pemilihan (positif palsu pada nol) = porsi jendela dengan kf_r tidak kosong
        info[f"pilih_{r}"] = (inj_w[f"kf_{r}"] != "").mean() if len(inj_w) else np.nan
    info.update(pengecualian(folder, rid, meta, run, info, inj_w))
    baris = []
    for s in ([sasaran] if sasaran else SVC_NOL):
        b = dict(info, service=s, acuan=int(sasaran is None))
        b.update(sinyal_run(w, inj_w, pra_w, s))
        b.update(latensi_run(w, t0m, s) if sasaran else {})
        baris.append(b)
    return baris


def kolom(df, s, k):
    c = f"{s}_{k}"
    return pd.to_numeric(df[c], errors="coerce") if c in df else pd.Series(np.nan, index=df.index)


def sinyal_run(w, inj_w, pra_w, s):
    n = max(len(inj_w), 1)
    out = {}
    for k in KOLOM_SINYAL:
        x = kolom(inj_w, s, k)
        if k in ("ci", "ci_all"):
            x = x.where(x > 0)                    # CI = 0 -> NA (§6.2)
        out[k] = x.median()
    ci = kolom(inj_w, s, "ci").where(lambda v: v > 0)
    out["n_ci_def"] = int(ci.notna().sum())
    if out["n_ci_def"] < MIN_JENDELA_CI:
        out["ci"] = np.nan
    out["ln_ci"] = math.log(out["ci"]) if out["ci"] == out["ci"] else np.nan
    p50_pra = kolom(pra_w, s, "p50_ms").median()
    out["p50_ms_pra"] = p50_pra
    out["r_all"] = out["p50_ms"] / p50_pra if p50_pra and p50_pra > 0 else np.nan
    out["r_cp"] = out["p50_dicp_ms"] / p50_pra if p50_pra and p50_pra > 0 else np.nan
    for r in ATURAN:
        out[f"akurasi_{r}"] = (inj_w[f"kf_{r}"] == s).sum() / n
        out[f"diam_{r}"] = (inj_w[f"kf_{r}"] == "").sum() / n
    lolos = inj_w.kf_ci_lolos.apply(lambda v: s in v.split(";")).sum()
    out["lolos_ci"] = lolos / n
    out["y_thr"] = float(out["thr"] >= THR_MIN) if out["thr"] == out["thr"] else np.nan
    out["y_slo"] = float(inj_w.p99_cp_ms.median() > SLO_MS)
    out["y_ri"] = float((inj_w.kf_ri_saja == s).sum() >= MIN_LOLOS)
    out["y_ci"] = float(lolos >= MIN_LOLOS)
    return out


def latensi_run(w, t0m, s):
    """Jeda pelintasan pertama L_s (§4.3 butir 5) pada jam monoton; NaN + tersensor bila tidak melintas."""
    if t0m != t0m or "jendela_akhir_mono" not in w:
        return {"lat_tersedia": 0}
    out = {"lat_tersedia": 1}
    akhir_trace, akhir_cg = w.jendela_akhir_mono.astype(float), w.bangun_mono.astype(float)
    syarat = {
        "thr": (kolom(w, s, "thr") >= THR_MIN, akhir_cg),     # jendela cgroup berakhir saat bangun (§6.1)
        "ri": (w.kf_ri_saja == s, akhir_trace),
        "ci": (kolom(w, s, "ci") >= CI_MIN, akhir_trace),
        "slo": (w.p99_cp_ms > SLO_MS, akhir_trace),
        "lokalisasi": (w.kf_lokalisasi == s, akhir_trace),
    }
    for nama, (ok, akhir) in syarat.items():
        cocok = akhir[ok & (akhir > t0m) & (akhir <= t0m + LAMA_S)]
        out[f"L_{nama}"] = float(cocok.min() - t0m) if len(cocok) else np.nan
        out[f"L_{nama}_sensor"] = int(len(cocok) == 0)
    return out


def pengecualian(folder, rid, meta, run, info, inj_w):
    """O6 -> O6b -> O7 (§7). Mengembalikan flag tiap aturan + alasan pertama."""
    alasan = []
    rs = int(run["restart_sesudah"]) - int(run["restart_sebelum"])
    pod_naik = 0
    p = folder / f"{rid}.pod.csv"
    if p.exists():
        pod = pd.read_csv(p)
        if len(pod):
            pod_naik = int((pod.groupby("pod").restart.max() - pod.groupby("pod").restart.min()).max() > 0)
    if str(run["kode_wrk"]) != "0":
        alasan.append("O6:wrk2")
    if rs > 0 or pod_naik:
        alasan.append("O6:restart")
    if run["sehat"] != "ok":
        alasan.append("O6:sehat")
    cek = str(meta.get("cek", ""))
    sk = meta["SK"]
    if sk == "nol":
        if cek.startswith("nol:"):
            if cek != "nol:stress-ng=0,netem=0":
                alasan.append("O6:cek_nol")
        else:
            info["cek_nol_tidak_diperiksa"] = 1      # instrumen v2 (pilot) tidak memeriksa sel nol
    elif ":cpu:" in sk:
        n = int(sk.split(":")[2].split("@")[0])
        if cek != f"stress-ng={n + 1}":
            alasan.append("O6:cek_cpu")
    elif ":net:" in sk:
        if not cek.startswith("qdisc=") or not cek[6:].isdigit() or int(cek[6:]) < 1:
            alasan.append("O6:cek_net")
    if info["sampling"] != info["sampling_rencana"]:
        alasan.append("O6:sampling")
    o6 = int(bool(alasan))
    o6b = int(info["p99_cp_pra"] > SLO_MS)
    if o6b:
        alasan.append("O6b")
    basis, dd, dt, porsi = porsi_dibuang(folder, rid)
    o7a = int(porsi is not None and porsi > O7_BUANG)
    o7b = int(info["n_inj"] < N_INJ or info["galat_inj"] > 0 or
              info["n_trace_min_inj"] < O7_NTRACE.get(info["sampling"], 100))
    if o7a:
        alasan.append("O7a")
    if o7b:
        alasan.append("O7b")
    return {"O6": o6, "O6b": o6b, "O7a": o7a, "O7b": o7b, "jaeger_basis": basis, "jaeger_buang": porsi,
            "jaeger_dibuang": dd, "jaeger_diterima": dt, "alasan": ";".join(alasan),
            "alasan_pertama": alasan[0] if alasan else "", "kode_wrk": run["kode_wrk"], "restart": rs,
            "pod_restart_naik": pod_naik, "sehat": run["sehat"], "cek": cek}


def baca_semua(folders):
    semua = []
    for f in folders:
        f = pathlib.Path(f)
        runs = pd.read_csv(f / "run.csv", dtype=str).to_dict("records")
        inj_pod = pd.read_csv(f / "injeksi_pod.csv")
        for r in runs:
            if not (f / f"{r['id']}.meta.json").exists():
                continue
            semua += baca_run(f, r, inj_pod)
    return pd.DataFrame(semua)


# ------------------------------------------------------------------ 4. bootstrap
def rng_untuk(nama):
    """Generator per estimand: seed tetap + CRC32 nama, sehingga hasil tidak bergantung pada urutan perhitungan."""
    return np.random.default_rng([SEED, zlib.crc32(nama.encode())])


def statistik(x, jenis):
    return np.median(x, axis=-1) if jenis == "median" else np.mean(x, axis=-1)


def boot1(v, jenis, nama, B):
    v = np.asarray([x for x in v if x == x], float)
    if len(v) == 0:
        return dict(est=np.nan, lo=np.nan, hi=np.nan, n=0)
    idx = rng_untuk(nama).integers(0, len(v), (B, len(v)))
    bs = statistik(v[idx], jenis)
    return dict(est=float(statistik(v, jenis)), lo=float(np.percentile(bs, 2.5)), hi=float(np.percentile(bs, 97.5)),
                n=len(v))


def boot_selisih(v1, v0, jenis, nama, B):
    """stat(v1) - stat(v0), resampel terpisah per lengan (terstratifikasi per sel)."""
    v1 = np.asarray([x for x in v1 if x == x], float)
    v0 = np.asarray([x for x in v0 if x == x], float)
    if len(v1) == 0 or len(v0) == 0:
        return dict(est=np.nan, lo=np.nan, hi=np.nan, n=f"{len(v1)}/{len(v0)}")
    g = rng_untuk(nama)
    bs = statistik(v1[g.integers(0, len(v1), (B, len(v1)))], jenis) - \
        statistik(v0[g.integers(0, len(v0), (B, len(v0)))], jenis)
    return dict(est=float(statistik(v1, jenis) - statistik(v0, jenis)), lo=float(np.percentile(bs, 2.5)),
                hi=float(np.percentile(bs, 97.5)), n=f"{len(v1)}/{len(v0)}")


# ------------------------------------------------------------------ 5a. model boundary (§6.6)
def separasi(p):
    """True bila data biner berkelompok (proporsi per level, x terurut) mengalami separasi sempurna/kuasi:
    ada titik potong dengan semua level di bawahnya 0 dan di atasnya 1 (atau sebaliknya; satu level campuran di
    potongan diperbolehkan = kuasi). Data seluruhnya 0 atau seluruhnya 1 juga termasuk (MLE tidak ada)."""
    p = np.asarray(p)
    for q in (p, 1 - p):
        for j in range(len(q)):
            if np.all(q[:j] == 0) and np.all(q[j + 1:] == 1):
                return True
    return False


def logit_mle(x, k, n, iterasi=100):
    """MLE logit P = 1/(1+exp(-(b0+b1 x))) untuk data binomial berkelompok, Newton-Raphson tervektor atas
    replikasi. x: (L,), k/n: (R, L). Mengembalikan b0, b1 (R,) dan flag konvergen (R,)."""
    R = k.shape[0]
    b = np.zeros((R, 2))
    ok = np.zeros(R, bool)
    for _ in range(iterasi):
        eta = np.clip(b[:, :1] + b[:, 1:] * x, -30, 30)
        p = 1 / (1 + np.exp(-eta))
        r = k - n * p
        W = n * p * (1 - p)
        g0, g1 = r.sum(1), (r * x).sum(1)
        h00, h01, h11 = W.sum(1), (W * x).sum(1), (W * x * x).sum(1)
        det = h00 * h11 - h01 ** 2
        det = np.where(np.abs(det) < 1e-12, np.nan, det)
        d0, d1 = (h11 * g0 - h01 * g1) / det, (h00 * g1 - h01 * g0) / det
        langkah = np.nan_to_num(np.stack([d0, d1], 1), nan=0.0)
        langkah = np.clip(langkah, -10, 10)
        b = b + langkah
        ok = np.isfinite(det) & (np.abs(langkah).max(1) < 1e-8)
        if ok.all():
            break
    return b[:, 0], b[:, 1], ok


def isotonik_x50(x, k, n):
    """Cadangan (§6.6): regresi isotonik naik (PAVA berbobot n) atas proporsi per level, x50 = interpolasi
    linear titik 0,5. NaN bila kurva tidak mencapai 0,5; x_min bila level terendah sudah >= 0,5."""
    blok = [[k[i] / n[i], n[i], 1] for i in range(len(x)) if n[i] > 0]
    xs = [x[i] for i in range(len(x)) if n[i] > 0]
    j = 0
    while j < len(blok) - 1:                           # pool-adjacent-violators
        if blok[j][0] > blok[j + 1][0]:
            a, b = blok[j], blok[j + 1]
            blok[j] = [(a[0] * a[1] + b[0] * b[1]) / (a[1] + b[1]), a[1] + b[1], a[2] + b[2]]
            del blok[j + 1]
            j = max(j - 1, 0)
        else:
            j += 1
    p = [q for v, _, m in blok for q in [v] * m]
    if not p or max(p) < 0.5:
        return np.nan
    if p[0] >= 0.5:
        return float(xs[0])
    i = next(i for i, q in enumerate(p) if q >= 0.5)
    return float(xs[i - 1] + (0.5 - p[i - 1]) / (p[i] - p[i - 1]) * (xs[i] - xs[i - 1]))


def rentang_level(x, p):
    """(level tertinggi dengan proporsi < 0,5, level terendah dengan proporsi >= 0,5); None bila tidak ada."""
    bawah = [xi for xi, pi in zip(x, p) if pi < 0.5]
    atas = [xi for xi, pi in zip(x, p) if pi >= 0.5]
    return (max(bawah) if bawah else None, min(atas) if atas else None)


def boundary(level_runs, outcomes, nama, B, paksa_isotonik=()):
    """level_runs: list (x, DataFrame run sah pada level itu). Bootstrap terstratifikasi per level dengan indeks run
    yang SAMA untuk semua outcome (selisih x50 berpasangan). Mengembalikan dict per outcome + matriks x50 bootstrap."""
    x = np.array([lv for lv, _ in level_runs], float)
    n = np.array([len(d) for _, d in level_runs], float)
    Y = {o: [d[f"y_{o}"].to_numpy(float) for _, d in level_runs] for o in outcomes}
    g = rng_untuk("boundary:" + nama)
    idx = [g.integers(0, max(len(d), 1), (B, len(d))) for _, d in level_runs]
    hasil, x50_bs = {}, {}
    rentang = (x.min(), x.max())
    for o in outcomes:
        k0 = np.array([np.nansum(y) for y in Y[o]])
        p0 = k0 / np.where(n > 0, n, np.nan)
        kb = np.stack([np.nansum(y[i], axis=1) if len(y) else np.zeros(B) for y, i in zip(Y[o], idx)], 1)
        sep0 = separasi(p0)
        b0, b1, ok0 = logit_mle(x, k0[None, :], n[None, :])
        pakai_iso = sep0 or not ok0[0] or o in paksa_isotonik
        if pakai_iso:
            est = isotonik_x50(x, k0, n)
            metode = "isotonik"
            xb = np.array([isotonik_x50(x, kb[r], n) for r in range(B)])
            n_cadangan = B
        else:
            est = float(-b0[0] / b1[0])
            metode = "logit_mle"
            bb0, bb1, okb = logit_mle(x, kb, np.broadcast_to(n, kb.shape))
            gagal = ~okb | np.array([separasi(kb[r] / n) for r in range(B)])
            xb = np.where(gagal, np.nan, -bb0 / np.where(bb1 == 0, np.nan, bb1))
            for r in np.where(gagal)[0]:                                  # replikasi gagal -> cadangan
                xb[r] = isotonik_x50(x, kb[r], n)
            n_cadangan = int(gagal.sum())
        di_luar = np.mean(~np.isfinite(xb) | (xb < rentang[0]) | (xb > rentang[1]))
        fin = xb[np.isfinite(xb)]
        lo_lv, hi_lv = rentang_level(x, p0)
        hasil[o] = dict(outcome=o, metode=metode, separasi_data=int(sep0), x50=est,
                        lo=float(np.percentile(fin, 2.5)) if len(fin) else np.nan,
                        hi=float(np.percentile(fin, 97.5)) if len(fin) else np.nan,
                        b0=float(b0[0]) if not pakai_iso else np.nan, b1=float(b1[0]) if not pakai_iso else np.nan,
                        n_cadangan_bootstrap=n_cadangan, porsi_di_luar_rentang=float(di_luar),
                        pakai_rentang_level=int(di_luar > 0.05), level_bawah=lo_lv, level_atas=hi_lv,
                        proporsi_per_level=";".join(f"{a:g}:{b:.2f}" for a, b in zip(x, p0)))
        x50_bs[o] = xb
    return hasil, x50_bs


# ------------------------------------------------------------------ 5b. keputusan (§4.1)
def kriteria(nama, ik, op, a, titik=False):
    est, lo, hi = ik["est"], ik["lo"], ik["hi"]
    if titik:
        lo = hi = est
    if est != est:
        status = "tidak meyakinkan"
    elif op == "<":
        status = "didukung" if hi < a else ("berlawanan" if lo >= a else "tidak meyakinkan")
    elif op == ">":
        status = "didukung" if lo > a else ("berlawanan" if hi <= a else "tidak meyakinkan")
    elif op == "<=":
        status = "didukung" if hi <= a else ("berlawanan" if lo > a else "tidak meyakinkan")
    else:
        raise ValueError(op)
    return dict(kriteria=nama, op=op, ambang=a, titik=int(titik), est=est, lo=ik["lo"], hi=ik["hi"],
                n=ik.get("n"), status=status)


def putusan(krit, n_sel, cek_manipulasi=True):
    kurang = {k: v for k, v in n_sel.items() if v < MIN_RUN_SAH}
    if kurang:
        return f"tidak dapat diputuskan (run sah < {MIN_RUN_SAH}: {kurang})"
    if not cek_manipulasi:
        return "tidak dapat diputuskan (cek manipulasi gagal)"
    if not krit:
        return "tidak dapat diputuskan (tidak ada kriteria yang dapat dihitung)"
    st = [k["status"] for k in krit]
    if all(s == "didukung" for s in st):
        return "didukung"
    if any(s == "berlawanan" for s in st):
        return "ditolak"
    return "tidak meyakinkan"


# ------------------------------------------------------------------ 5c. analisis satu varian
def analisis(df, out, B, varian):
    out.mkdir(parents=True, exist_ok=True)
    if varian == "sensitivitas_tanpa_O6b_O7":
        df = df.assign(sah=1 - df.O6)
    else:
        df = df.assign(sah=1 - (df.O6 | df.O6b | df.O7a | df.O7b))
    # Run pengganti hanya dipakai bila run asalnya dikecualikan (cegah hitung ganda pada varian sensitivitas).
    asal_sah = set(df[(df.pengganti == 0) & (df.sah == 1)].id)
    df.loc[(df.pengganti == 1) & df.id_asal.isin(asal_sah), "sah"] = 0
    sah = df[df.sah == 1]
    blok_maks_lintas = 10 if varian != "sensitivitas_boundary_semua_replikasi" else 99

    def sel(eks, sk, smp, svc=None, blok_maks=99):
        d = sah[(sah.eksperimen == eks) & (sah.skenario == sk) & (sah.sampling == smp) & (sah.blok <= blok_maks)]
        return d[d.service == (svc or svc_dari(sk) or "text-service")]

    tabel_krit, teks = [], []
    eu = [sk for e, _, s, d in SEL if e == "E-U" for sk in d]

    # --- §4.3 butir 1-2: RQ1 akurasi/laju diam + sinyal per sel E-U
    ak, sn = [], []
    for sk in eu:
        d = sel("E-U", sk, "0.1")
        for r in ATURAN:
            if sk == "nol":
                ak.append(dict(sel=sk, aturan=r, besaran="positif_palsu",
                               **boot1(d.drop_duplicates("id")[f"pilih_{r}"], "mean", f"fp:{sk}:{r}", B)))
            else:
                ak.append(dict(sel=sk, aturan=r, besaran="akurasi", **boot1(d[f"akurasi_{r}"], "mean", f"ak:{sk}:{r}", B)))
                ak.append(dict(sel=sk, aturan=r, besaran="laju_diam", **boot1(d[f"diam_{r}"], "mean", f"di:{sk}:{r}", B)))
        for k in ["ri", "ci", "thr", "p99_ms", "porsi_cp", "n_dicp", "ci_all", "lolos_ci"]:
            sn.append(dict(sel=sk, service=svc_dari(sk) or "text-service", besaran=k,
                           **boot1(d[k], "mean" if k == "lolos_ci" else "median", f"sn:{sk}:{k}", B)))
    pd.DataFrame(ak).to_csv(out / "rq1_akurasi.csv", index=False)
    pd.DataFrame(sn).to_csv(out / "rq1_sinyal.csv", index=False)

    n_eu = {sk: len(sel("E-U", sk, "0.1")) for sk in eu}

    # --- H1a
    k1 = [kriteria(f"akurasi lokalisasi {s}", next(a for a in ak if a["sel"] == s and a["aturan"] == "lokalisasi"
                                                   and a["besaran"] == "akurasi"), op, v)
          for s, op, v in [("media:cpu:2", "<", 0.5), ("user:cpu:2", "<", 0.5),
                           ("text:cpu:2", ">", 0.9), ("user-mention:cpu:2", ">", 0.9)]]
    hip = [("H1a", k1, {s: n_eu[s] for s in ["media:cpu:2", "user:cpu:2", "text:cpu:2", "user-mention:cpu:2"]}, True)]
    # --- H1b
    k1b = [kriteria(f"porsi lolos CI {s}", next(x for x in sn if x["sel"] == s and x["besaran"] == "lolos_ci"), op, v)
           for s, op, v in [("media:cpu:2", "<", 0.5), ("user:cpu:2", "<", 0.5),
                            ("text:cpu:2", ">", 0.9), ("user-mention:cpu:2", ">", 0.9)]]
    k1b += [kriteria(f"akurasi RI saja {s}", next(a for a in ak if a["sel"] == s and a["aturan"] == "ri_saja"
                                                  and a["besaran"] == "akurasi"), ">", 0.8)
            for s in ["media:cpu:2", "user:cpu:2"]]
    hip.append(("H1b", k1b, {s: n_eu[s] for s in ["media:cpu:2", "user:cpu:2", "text:cpu:2", "user-mention:cpu:2"]},
                True))

    # --- H2a (media:cpu:2 menentukan putusan; user:cpu:2 = replikasi, dilaporkan)
    h2a_tab = []
    for s, peran in (("media:cpu:2", "putusan"), ("user:cpu:2", "replikasi")):
        d = sel("E-U", s, "0.1")
        kk = [kriteria(f"[{s}] CI semua span", boot1(d.ci_all, "median", f"h2a:{s}:ci_all", B), ">", CI_MIN),
              kriteria(f"[{s}] CI di-CP", boot1(d.ci, "median", f"h2a:{s}:ci", B), "<", CI_MIN),
              kriteria(f"[{s}] R_all", boot1(d.r_all, "median", f"h2a:{s}:r_all", B), "<", 1.5),
              kriteria(f"[{s}] R_cp", boot1(d.r_cp, "median", f"h2a:{s}:r_cp", B), ">", 2.0)]
        h2a_tab += [dict(k, peran=peran) for k in kk]
        if peran == "putusan":
            hip.append(("H2a", kk, {s: len(d)}, True))
        else:
            teks.append(f"H2a replikasi user:cpu:2 (tidak menentukan putusan): "
                        f"{putusan(kk, {s: len(d)})}")

    # --- H2b + §4.3 butir 3 (lengan 0,1 dari replikasi 1-10 E-U)
    rq2 = []
    k2b, n2b, manip = [], {}, True
    for s in ("media:cpu:2", "user:cpu:2"):
        d1 = sel("E-S", s, "1.0", blok_maks=blok_maks_lintas)
        d0 = sel("E-U", s, "0.1", blok_maks=blok_maks_lintas)
        n2b[f"E-S {s}"] = len(d1)
        nd = float(d1.n_dicp.median()) if len(d1) else np.nan
        manip = manip and nd == nd and nd >= 50
        rq2.append(dict(besaran=f"cek manipulasi median n_dicp {s} (1,0)", est=nd, lo=np.nan, hi=np.nan, n=len(d1),
                        status="lulus" if nd == nd and nd >= 50 else "gagal"))
        k2b.append(kriteria(f"CI di-CP {s} pada sampling 1,0", boot1(d1.ci, "median", f"h2b:{s}", B), "<", CI_MIN))
        rq2.append(dict(besaran=f"Δ ln CI {s} (1,0 − 0,1)", **boot_selisih(d1.ln_ci, d0.ln_ci, "mean", f"dln:{s}", B)))
    hip.append(("H2b", k2b, n2b, manip))
    n1 = sel("E-S", "nol", "1.0", blok_maks=blok_maks_lintas).drop_duplicates("id")
    n0 = sel("E-U", "nol", "0.1", blok_maks=blok_maks_lintas).drop_duplicates("id")
    for k in ("p99_cp_inj", "p50_cp_inj"):
        rq2.append(dict(besaran=f"overhead nol: selisih median {k} (1,0 − 0,1) [ms]",
                        **boot_selisih(n1[k], n0[k], "median", f"ovh:{k}", B)))
    pd.DataFrame(rq2).to_csv(out / "rq2_sampling.csv", index=False)

    # --- H3a, H3b + §4.3 butir 4 (boundary lintas intensitas)
    def level_media():
        lv = [(0.0, sel("E-U", "nol", "0.1", "media-service", blok_maks_lintas))]
        lv += [(core(sk), sel("E-B1", sk, "0.1")) for sk in next(d for e, _, _, d in SEL if e == "E-B1")]
        lv.append((2.0, sel("E-U", "media:cpu:2", "0.1", blok_maks=blok_maks_lintas)))
        return sorted(lv, key=lambda t: t[0])

    def level_text():
        lv = [(0.0, sel("E-U", "nol", "0.1", "text-service", blok_maks_lintas))]
        lv += [(core(sk), sel("E-B2", sk, "0.1")) for sk in next(d for e, _, _, d in SEL if e == "E-B2")]
        lv.append((2.0, sel("E-U", "text:cpu:2", "0.1", blok_maks=blok_maks_lintas)))
        return sorted(lv, key=lambda t: t[0])

    lv_tab, x50_tab = [], []
    bnd = {}
    for svc, lv in (("media", level_media()), ("text", level_text())):
        lv = [(x, d) for x, d in lv if len(d)]
        for x, d in lv:
            ci_def = d.ci.dropna()
            lv_tab.append(dict(service=svc, core=x, n_sah=len(d), n_ci_def=len(ci_def),
                               median_ci=float(ci_def.median()) if len(ci_def) else np.nan,
                               **{f"p_{o}": float(d[f"y_{o}"].mean()) for o in ("thr", "ri", "ci", "slo")}))
        if len(lv) < 2:
            continue
        h, xb = boundary(lv, ["thr", "ri", "ci", "slo"], svc, B)
        # H3a: metode yang sama untuk θ dan SLO -> bila salah satu memakai isotonik, keduanya isotonik.
        if svc == "media" and {h["thr"]["metode"], h["slo"]["metode"]} == {"isotonik", "logit_mle"}:
            h2, xb2 = boundary(lv, ["thr", "slo"], svc + ":h3a", B, paksa_isotonik=("thr", "slo"))
            h.update(h2)
            xb.update(xb2)
        bnd[svc] = (lv, h, xb)
        for o, r in h.items():
            x50_tab.append(dict(service=svc, **r))
        urut = sorted((r["x50"], o) for o, r in h.items() if r["x50"] == r["x50"])
        teks.append(f"Urutan x50 {svc} (core): " + " < ".join(f"{o}={v:.2f}" for v, o in urut))
    pd.DataFrame(lv_tab).to_csv(out / "boundary_level.csv", index=False)
    pd.DataFrame(x50_tab).to_csv(out / "boundary_x50.csv", index=False)

    if "media" in bnd:
        lv, h, xb = bnd["media"]
        d_bs = xb["slo"] - xb["thr"]
        fin = d_bs[np.isfinite(d_bs)]
        pakai_rentang = h["thr"]["pakai_rentang_level"] or h["slo"]["pakai_rentang_level"]
        if pakai_rentang:
            t, s_ = h["thr"], h["slo"]
            if t["level_atas"] is not None and s_["level_bawah"] is not None and t["level_atas"] <= s_["level_bawah"]:
                st = "didukung"
            elif s_["level_atas"] is not None and t["level_bawah"] is not None and s_["level_atas"] <= t["level_bawah"]:
                st = "berlawanan"
            else:
                st = "tidak meyakinkan"
            ki = dict(kriteria="(i) rentang level θ seluruhnya di bawah rentang SLO (>5% x50 bootstrap di luar rentang)",
                      op="rentang", ambang=np.nan, titik=0, est=np.nan, lo=np.nan, hi=np.nan, n=len(lv),
                      status=st, catatan=f"θ [{t['level_bawah']}, {t['level_atas']}], "
                                         f"SLO [{s_['level_bawah']}, {s_['level_atas']}]")
        else:
            ki = kriteria("(i) d = x50_SLO − x50_θ", dict(est=h["slo"]["x50"] - h["thr"]["x50"],
                          lo=float(np.percentile(fin, 2.5)) if len(fin) else np.nan,
                          hi=float(np.percentile(fin, 97.5)) if len(fin) else np.nan, n=len(lv)), ">", 0.0)
        kii = []
        for x, d in lv:
            ci_def = d.ci.dropna()
            if len(ci_def) >= 5:
                kii.append(kriteria(f"(ii) median CI di-CP media pada {x:g} core",
                                    dict(est=float(ci_def.median()), lo=np.nan, hi=np.nan, n=len(ci_def)),
                                    "<", CI_MIN, titik=True))
        hip.append(("H3a", [ki] + kii, {f"media {x:g} core": len(d) for x, d in level_media()}, True))
    if "text" in bnd:
        lv, h, xb = bnd["text"]
        c = h["ci"]
        if c["pakai_rentang_level"]:
            lo_lv, hi_lv = c["level_bawah"], c["level_atas"]
            if lo_lv is not None and hi_lv is not None and lo_lv >= 0.25 and hi_lv <= 1.2:
                st = "didukung"
            elif hi_lv is None or (lo_lv is not None and lo_lv >= 1.2) or hi_lv < 0.25:
                st = "berlawanan"
            else:
                st = "tidak meyakinkan"
            k3b = [dict(kriteria="x50_CI text sebagai rentang level di dalam [0,25; 1,2]", op="rentang",
                        ambang=np.nan, titik=0, est=np.nan, lo=np.nan, hi=np.nan, n=len(lv), status=st,
                        catatan=f"rentang [{lo_lv}, {hi_lv}]")]
        else:
            x50 = c["x50"]
            di_dalam = x50 == x50 and 0.25 <= x50 <= 1.2
            k3b = [dict(kriteria="estimasi titik x50_CI text di dalam [0,25; 1,2] core", op="∈", ambang=np.nan,
                        titik=1, est=x50, lo=c["lo"], hi=c["hi"], n=len(lv),
                        status="didukung" if di_dalam else ("tidak meyakinkan" if x50 != x50 else "berlawanan")),
                   # hanya batas atas IK yang diuji (lo = hi = batas atas IK)
                   kriteria("batas atas IK x50_CI text", dict(est=c["hi"], lo=c["hi"], hi=c["hi"], n=len(lv)),
                            "<=", 1.2)]
        hip.append(("H3b", k3b, {f"text {x:g} core": len(d) for x, d in level_text()}, True))

    for h, lv_fn in (("H3a", level_media), ("H3b", level_text)):
        if not any(x[0] == h for x in hip):                   # < 2 level berisi: tetap dilaporkan
            hip.append((h, [], {f"{h} {x:g} core": len(d) for x, d in lv_fn()}, True))

    # --- H4
    d = sel("E-U", "text:net:5", "0.1")
    k4 = [kriteria("θ text", boot1(d.thr, "median", "h4:thr", B), "<", 0.1),
          kriteria("CI di-CP text", boot1(d.ci, "median", "h4:ci", B), "<", CI_MIN),
          kriteria("R_all text", boot1(d.r_all, "median", "h4:r_all", B), ">", 2.0)]
    hip.append(("H4", k4, {"text:net:5": len(d)}, True))

    # --- §4.3 butir 5: jeda pelintasan (E-U, sel CPU + text:net:5)
    lat, lat_r = [], []
    for sk in [s for s in eu if s != "nol"]:
        d = sel("E-U", sk, "0.1")
        d = d[d.lat_tersedia == 1] if "lat_tersedia" in d else d.iloc[0:0]
        for sgl in ("thr", "ri", "ci", "slo", "lokalisasi"):
            ik = boot1(d[f"L_{sgl}"] if len(d) else [], "median", f"lat:{sk}:{sgl}", B)
            lat.append(dict(sel=sk, sinyal=sgl, n_run_jam_monoton=len(d),
                            n_tersensor=int(d[f"L_{sgl}_sensor"].sum()) if len(d) else 0, **ik))
        for sgl in ("thr", "ri", "ci"):
            v = []
            for _, r in d.iterrows():
                a, b = r[f"L_{sgl}"], r["L_slo"]
                if a != a and b != b:
                    continue                                       # keduanya tersensor: tidak terdefinisi
                v.append(1.0 if (b != b) or (a == a and a <= b) else 0.0)
            lat_r.append(dict(sel=sk, besaran=f"porsi run L_{sgl} <= L_SLO", **boot1(v, "mean", f"latr:{sk}:{sgl}", B)))
    pd.DataFrame(lat).to_csv(out / "rq3_latensi.csv", index=False)
    pd.DataFrame(lat_r).to_csv(out / "rq3_latensi_urutan.csv", index=False)

    # --- ringkasan hipotesis
    for h, kk, n_sel, manip in hip:
        for k in kk:
            tabel_krit.append(dict(hipotesis=h, **k))
        tabel_krit.append(dict(hipotesis=h, kriteria="PUTUSAN", status=putusan(kk, n_sel, manip),
                               n=json.dumps(n_sel, ensure_ascii=False)))
    pd.DataFrame(tabel_krit + [dict(hipotesis="H2a-replikasi", **k) for k in h2a_tab if k["peran"] == "replikasi"]) \
        .to_csv(out / "hipotesis.csv", index=False)
    return hip, teks, df


def fmt(v, n=3):
    if v is None or (isinstance(v, float) and v != v):
        return "NA"
    return f"{v:.{n}f}" if isinstance(v, (float, np.floating)) else str(v)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", nargs="+")
    ap.add_argument("--keluaran", required=True)
    ap.add_argument("--B", type=int, default=B_BAWAAN)
    arg = ap.parse_args()
    out = pathlib.Path(arg.keluaran)
    out.mkdir(parents=True, exist_ok=True)
    df = baca_semua(arg.folder)
    pilot = bool(df.pilot.max())
    # Replikasi lengkap (§5.4): blok 1-10 dengan ke-19 sel sudah dijalankan.
    n_sel_blok = df[df.pengganti == 0].drop_duplicates("id").groupby("blok").id.nunique()
    lengkap = int(sum(n_sel_blok.get(b, 0) >= 19 for b in range(1, 11)))
    label = ("EKSPLORATIF (data pilot/uji, bukan data konfirmatori)" if pilot else
             f"EKSPLORATIF (replikasi lengkap {lengkap} < {MIN_REPLIKASI}; §5.4)" if lengkap < MIN_REPLIKASI else
             f"KONFIRMATORI ({lengkap} replikasi lengkap)")
    df.drop_duplicates("id")[["id", "folder", "eksperimen", "skenario", "sampling", "sampling_rencana", "blok",
                              "pengganti", "O6", "O6b", "O7a", "O7b", "alasan_pertama", "alasan", "jaeger_basis",
                              "jaeger_buang", "kode_wrk", "restart", "pod_restart_naik", "sehat", "cek",
                              "p99_cp_pra", "n_inj", "n_trace_min_inj", "galat_inj"]] \
        .assign(dikecualikan=lambda d: (d.O6 | d.O6b | d.O7a | d.O7b).astype(int)) \
        .to_csv(out / "pengecualian.csv", index=False)
    df.to_csv(out / "run_tingkat.csv", index=False)
    teks = [f"Analisis pra-registrasi Tugas 2 — {label}",
            f"Masukan: {', '.join(arg.folder)}",
            f"Run: {df.id.nunique()}  replikasi lengkap (blok 1-10): {lengkap}  B = {arg.B}  seed = {SEED}", ""]
    pk = df.drop_duplicates("id")
    teks.append("Pengecualian (alasan pertama): " + (", ".join(
        f"{k} = {v}" for k, v in pk[pk.alasan_pertama != ""].alasan_pertama.value_counts().items()) or "tidak ada"))
    teks.append("Basis O7(a): " + ", ".join(f"{k} = {v}" for k, v in pk.jaeger_basis.value_counts().items()))
    if "cek_nol_tidak_diperiksa" in pk and pk.cek_nol_tidak_diperiksa.fillna(0).sum():
        teks.append(f"Catatan: {int(pk.cek_nol_tidak_diperiksa.fillna(0).sum())} run nol tanpa cek stress-ng/netem "
                    "(instrumen v2)")
    for varian, sub in (("utama", out), ("sensitivitas_tanpa_O6b_O7", out / "sensitivitas_tanpa_O6b_O7"),
                        ("sensitivitas_boundary_semua_replikasi", out / "sensitivitas_boundary_semua_replikasi")):
        hip, catatan, d = analisis(df, sub, arg.B, varian)
        teks += ["", f"=== Varian: {varian} (run sah: {d[d.sah == 1].id.nunique()}) ==="]
        for h, kk, n_sel, manip in hip:
            hasil = putusan(kk, n_sel, manip)
            teks.append(f"{h}: {hasil.split(' (')[0].upper()}{hasil[len(hasil.split(' (')[0]):]}")
            teks.append(f"    n sah per sel = {n_sel}")
            for k in kk:
                ambang = "" if k["op"] in ("∈", "rentang") else f" {k['op']} {fmt(k['ambang'], 2)}"
                teks.append(f"    - {k['kriteria']}{ambang}: est {fmt(k['est'])} "
                            f"[{fmt(k['lo'])}; {fmt(k['hi'])}] -> {k['status']}"
                            + (f" ({k['catatan']})" if k.get("catatan") else ""))
        teks += [f"  {c}" for c in catatan]
    (out / "keputusan.txt").write_text("\n".join(teks) + "\n")
    (out / "versi.txt").write_text(
        f"python {platform.python_version()}\nnumpy {np.__version__}\npandas {pd.__version__}\n"
        f"seed {SEED}\nB {arg.B}\nlabel {label}\nperintah {' '.join(sys.argv)}\n")
    print("\n".join(teks))


if __name__ == "__main__":
    main()
