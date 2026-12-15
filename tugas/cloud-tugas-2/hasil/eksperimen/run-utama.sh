#!/bin/sh
# Eksperimen UTAMA Tugas 2 (konfirmatori): menjalankan daftar run dari rancangan_utama.py, satu per satu, memakai
# run-pasif.sh dengan parameter tetap RPS=200, SESUDAH=120, SLO_MS=12.35, CI_MIN=4.0, THR_MIN=0.5.
#
#   - Menolak berjalan bila ada perubahan git yang belum di-commit di folder ini (results/ dikecualikan),
#     kecuali IZINKAN_DIRTY=1 (hanya untuk uji; tercatat di meta dan rancangan.json).
#   - Resume: run yang sudah lengkap (ada di run.csv + meta.json + autoscaler.csv) dilewati. Run yang sudah
#     tercatat di run.csv TIDAK diulang walaupun gagal (aturan O6: run yang dikeluarkan tidak diganti).
#   - Sampling Jaeger diganti hanya bila run berikutnya butuh nilai lain; SELALU dikembalikan ke 0,1 di akhir,
#     juga bila dihentikan (Ctrl-C/TERM). Bila dihentikan di tengah run, proses sisa dibunuh dan Social Network
#     di-reset (menghapus stress-ng/netem yang mungkin tertinggal).
#   - Berhenti bila 2 run berturut-turut gagal dijalankan (run-pasif.sh keluar ≠ 0; run itu bisa diulang saat resume
#     karena belum tercatat di run.csv).
#   - Jaeger harus ber-limit 1 core (sama dengan pilot); dicek sebelum setiap run.
#   - Per run: commit git, status dirty, seed, sha256 rancangan, blok/sel dimasukkan ke <id>.meta.json ("utama"),
#     lalu porsi span Jaeger yang dibuang pada jendela injeksi (aturan O7) ditulis ke log.
#
# Pemakaian:
#   sh run-utama.sh <rancangan.csv> [<folder_hasil>]        (folder bawaan: results/utama-t2-<UTC>)
#   Lanjutkan setelah terhenti: jalankan ulang dengan folder yang sama.
#   Uji: IZINKAN_DIRTY=1 PILIH='^b01-media-cpu-2-s100$' MAKS_RUN=1 sh run-utama.sh rancangan-utama.csv results/uji-t2-<UTC>
#   PILIH = regex id_run (bawaan semua); MAKS_RUN = berhenti setelah N run dijalankan pada sesi ini (0 = semua).
#   Run pengganti (PRAREGISTRASI-T2.md §5.4), setelah blok terakhir dan analisis pengecualian:
#     python3 -I rancangan_utama.py --pengganti <folder> <folder>/analisis/pengecualian.csv
#     sh run-utama.sh <folder>/pengganti.csv <folder>
set -eu
EKS=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
SOCIAL=${SOCIAL_T1:-$(CDPATH= cd -- "$EKS/../../../cloud-tugas-1/my-experiment/social" && pwd)}
. "$SOCIAL/env-social.sh"
export SOCIAL_T1="$SOCIAL" URL_JAEGER NAMESPACE
RANC=$(CDPATH= cd -- "$(dirname -- "$1")" && pwd)/$(basename -- "$1")
OUT=${2:-$EKS/results/utama-t2-$(date -u +%Y%m%dT%H%M%SZ)}
PILIH=${PILIH:-.}
MAKS_RUN=${MAKS_RUN:-0}
IZINKAN_DIRTY=${IZINKAN_DIRTY:-0}
# Parameter tetap eksperimen utama (sama dengan pilot; jangan diubah tanpa mengubah pra-registrasi).
export RPS=200 SESUDAH=120 SLO_MS=12.35 CI_MIN=4.0 THR_MIN=0.5
mkdir -p "$OUT"
catat() { echo "$(date -u +%FT%TZ) $*" | tee -a "$OUT/log.txt"; }
sampling_kini() { kubectl -n "$NAMESPACE" get cm text-service -o jsonpath='{.data.jaeger-config\.yml}' | awk '/param:/{print $2}'; }

# --- 1. Status git (results/ dan berkas cache dikecualikan) -------------------------------------------------------
commit=$(git -C "$EKS" rev-parse HEAD)
dirty=$(git -C "$EKS" status --porcelain --untracked-files=all -- . ':(exclude)results' | wc -l)
if [ "$dirty" != 0 ] && [ "$IZINKAN_DIRTY" != 1 ]; then
  echo "TOLAK: $dirty berkas di $EKS belum di-commit (lihat git status). Commit dulu, atau IZINKAN_DIRTY=1 untuk uji." >&2
  exit 4
fi

# --- 2. Kunci folder (cegah dua run-utama pada folder yang sama) -----------------------------------------------------
if ! mkdir "$OUT/.kunci" 2>/dev/null; then
  echo "TOLAK: $OUT/.kunci ada (run-utama lain sedang berjalan, atau sisa sesi terhenti: hapus manual bila yakin)" >&2
  exit 5
fi
SELESAI_NORMAL=0
pulihkan() {
  [ "${SUDAH_PULIH:-0}" = 1 ] && return 0
  SUDAH_PULIH=1
  if [ "$SELESAI_NORMAL" != 1 ]; then
    catat "DIHENTIKAN: membunuh proses sisa lalu reset Social Network"
    pkill -f '^python3 -I [^ ]*(autoscaler_pasif|pantau_pod)\.py' 2>/dev/null || true
    pkill -f '^sh [^ ]*(injeksi-t2|run-pasif)\.sh' 2>/dev/null || true
    pkill -f 'exec deploy/wrk2' 2>/dev/null || true
    pkill -f 'vmstat -n -t 1' 2>/dev/null || true
    pkill -f 'stress-ng --cpu' 2>/dev/null || true
    sh "$SOCIAL/scripts/reset-social.sh" >> "$OUT/log.txt" 2>&1 || catat "reset gagal"
  fi
  sh "$EKS/set-sampling.sh" 0.1 >> "$OUT/log.txt" 2>&1 || echo "GAGAL memulihkan sampling 0.1!" >&2
  catat "sampling akhir: $(sampling_kini)"
  rmdir "$OUT/.kunci" 2>/dev/null || true
}
trap pulihkan EXIT
trap 'pulihkan; exit 130' INT TERM

# --- 3. Rancangan: salin sekali, lalu setiap sesi wajib memakai rancangan yang sama ---------------------------------
sha=$(sha256sum "$RANC" | cut -d' ' -f1)
seed=$(sed -n 's/^Rancangan eksperimen utama Tugas 2 — seed \([0-9]*\).*/\1/p' "${RANC%.csv}.txt" 2>/dev/null || true)
seed=${seed:-tidak_diketahui}
if [ "$RANC" = "$(CDPATH= cd -- "$OUT" && pwd)/pengganti.csv" ]; then
  [ -f "$OUT/rancangan.json" ] || { echo "TOLAK: pengganti.csv tanpa rancangan.json di $OUT" >&2; exit 6; }
  seed=$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["seed"])' "$OUT/rancangan.json")
  catat "daftar PENGGANTI $sha"
elif [ -f "$OUT/rancangan.json" ]; then
  sha_lama=$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["rancangan_sha256"])' "$OUT/rancangan.json")
  if [ "$sha_lama" != "$sha" ]; then
    echo "TOLAK: rancangan berbeda dari sesi pertama ($sha_lama vs $sha)" >&2; exit 6
  fi
else
  cp "$RANC" "$OUT/rancangan.csv"
  # urutan.txt (§5.3): id, skenario, sampling dalam urutan eksekusi; disimpan sebelum run pertama.
  awk -F, 'NR > 1 {print $1, $7, $8}' "$RANC" > "$OUT/urutan.txt"
  [ -f "${RANC%.csv}.txt" ] && cp "${RANC%.csv}.txt" "$OUT/rancangan.txt"
  RANC="$RANC" sha="$sha" seed="$seed" commit="$commit" dirty="$dirty" IZINKAN_DIRTY="$IZINKAN_DIRTY" \
  PILIH="$PILIH" MAKS_RUN="$MAKS_RUN" python3 -I -c '
import json, os, platform, datetime as dt
e = os.environ
print(json.dumps({
    "rancangan": e["RANC"], "rancangan_sha256": e["sha"], "seed": e["seed"],
    "git_commit": e["commit"], "git_dirty_berkas": int(e["dirty"]), "izinkan_dirty": e["IZINKAN_DIRTY"] == "1",
    "parameter": {k: e[k] for k in ("RPS", "SESUDAH", "SLO_MS", "CI_MIN", "THR_MIN")},
    "pilih": e["PILIH"], "maks_run": e["MAKS_RUN"],
    "dibuat_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "host": platform.node(), "kernel": platform.release(), "python": platform.python_version()}, indent=1))
' > "$OUT/rancangan.json"
fi
# Satu baris per sesi (sesi pertama dan setiap resume).
echo "{\"mulai_utc\": \"$(date -u +%FT%TZ)\", \"git_commit\": \"$commit\", \"git_dirty_berkas\": $dirty, \"izinkan_dirty\": $IZINKAN_DIRTY, \"pilih\": \"$PILIH\", \"maks_run\": $MAKS_RUN}" >> "$OUT/sesi.jsonl"
catat "sesi mulai: rancangan $sha seed $seed commit $commit dirty=$dirty folder $OUT"

# --- 4. Loop run --------------------------------------------------------------------------------------------------
lengkap() {
  [ -f "$OUT/run.csv" ] && grep -q "^$1," "$OUT/run.csv" && [ -f "$OUT/$1.meta.json" ] && [ -f "$OUT/$1.autoscaler.csv" ]
}
dijalankan=0
gagal_berturut=0
# Kolom rancangan: id_run,urutan,blok,urutan_blok,eksperimen,sel,skenario,sampling,core_stress,dipakai_juga
# (delapan kolom pertama tidak pernah berisi koma; sisanya ditampung di `sisa`).
while IFS=, read -r id urutan blok ublok eks sel sk smp sisa; do
  [ "$id" = id_run ] && continue
  echo "$id" | grep -Eq -- "$PILIH" || continue
  if lengkap "$id"; then continue; fi
  if [ -f "$OUT/run.csv" ] && grep -q "^$id," "$OUT/run.csv"; then
    catat "$id tercatat di run.csv tetapi berkas tidak lengkap: TIDAK diulang (periksa manual)"; continue
  fi
  if [ "$MAKS_RUN" != 0 ] && [ "$dijalankan" -ge "$MAKS_RUN" ]; then break; fi
  jl=$(kubectl -n "$NAMESPACE" get deploy jaeger -o jsonpath='{.spec.template.spec.containers[0].resources.limits.cpu}')
  case "$jl" in 1|1000m) ;; *) catat "TOLAK: limit CPU Jaeger = '$jl' (harus 1 core)"; exit 7 ;; esac
  if [ "$(sampling_kini)" != "$smp" ]; then
    catat "ganti sampling $(sampling_kini) -> $smp"
    sh "$EKS/set-sampling.sh" "$smp" >> "$OUT/log.txt" 2>&1
  fi
  catat "mulai $id (urutan $urutan, blok $blok/$ublok, $sel)"
  META_EKSTRA=$(printf '{"id_run": "%s", "urutan": %s, "blok": %s, "urutan_blok": %s, "eksperimen": "%s", "sel": "%s", "sampling_rencana": "%s", "seed": "%s", "rancangan_sha256": "%s", "git_commit": "%s", "git_dirty_berkas": %s, "izinkan_dirty": %s}' \
    "$id" "$urutan" "$blok" "$ublok" "$eks" "$sel" "$smp" "$seed" "$sha" "$commit" "$dirty" "$IZINKAN_DIRTY")
  export META_EKSTRA
  if sh "$EKS/run-pasif.sh" "$sk" "$OUT" "$id" < /dev/null >> "$OUT/log.txt" 2>&1; then
    gagal_berturut=0
    catat "selesai $id; Jaeger $(python3 -I "$EKS/jaeger_buang.py" "$OUT" "$id"); sampling meta=$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["sampling"])' "$OUT/$id.meta.json")"
  else
    catat "$id GAGAL (kode $?)"
    gagal_berturut=$((gagal_berturut + 1))
    # Dua kegagalan berturut-turut = masalah lingkungan (cluster mati, proses sisa): berhenti, jangan habiskan daftar.
    if [ "$gagal_berturut" -ge 2 ]; then catat "BERHENTI: 2 run gagal berturut-turut"; exit 8; fi
  fi
  dijalankan=$((dijalankan + 1))
done < "$RANC"
SELESAI_NORMAL=1
catat "sesi selesai: $dijalankan run dijalankan"
