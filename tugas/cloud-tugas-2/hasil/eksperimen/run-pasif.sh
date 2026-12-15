#!/bin/sh
# Satu run OBSERVASI-PASIF Tugas 2. Prosedur sama dengan scripts/run-satu.sh Tugas 1 (kebijakan `statis`):
#   reset -> warm-up 60 s @50 RPS -> jeda 20 s -> beban tetap RPS selama SEBELUM+LAMA+SESUDAH, gangguan di tengah.
# Bedanya [T2]: autoscaler_pasif.py (semua sinyal + pilihan kontrafaktual, tanpa aksi), pantau_pod.py,
# injeksi-t2.sh (cap waktu ms), cek kesehatan sebelum run, dump event Kubernetes, dan <id>.meta.json.
# [v2, 15 Des 2026] + trace mentah (<id>.autoscaler.trace.csv.gz, dari autoscaler_pasif.py), vmstat host 1 s
# (<id>.vmstat.txt, celah G8), ekspor Prometheus (<id>.prom.csv, G5), dan rasio sampling Jaeger terpasang di meta.
# SESUDAH bawaan tetap 60 s agar sama dengan Tugas 1; observasi awal menyarankan >= 120 s (set SESUDAH=120).
# [v3, 15 Des 2026] Aditif saja (nilai lama tidak berubah): jam monoton CLOCK_BOOTTIME di samping setiap cap waktu
# Unix (meta "mono"), cap mulai/selesai wrk2 dan selesai injeksi, snapshot metrik Jaeger pada t0, mulai injeksi,
# dan selesai injeksi (<id>.jaeger-metrik-{t0,inj,injselesai}.txt; untuk aturan O7 = span dibuang pada jendela
# injeksi), limit CPU Jaeger di meta, serta META_EKSTRA (JSON, mis. dari run-utama.sh) yang disisipkan ke meta.
#
# Pemakaian: sh run-pasif.sh <svc:jenis:intensitas | nol> <folder_keluaran> <id_run>
#   contoh: media:cpu:2@60, text:cpu:2, text:net:5, nol (tanpa gangguan)
set -eu
EKS=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
SOCIAL=${SOCIAL_T1:-$(CDPATH= cd -- "$EKS/../../../cloud-tugas-1/my-experiment/social" && pwd)}
. "$SOCIAL/env-social.sh"
export SOCIAL_T1="$SOCIAL" URL_JAEGER NAMESPACE
SK=$1; OUT=$2; ID=$3
RPS=${RPS:?RPS wajib}; SEBELUM=${SEBELUM:-45}; LAMA=${LAMA:-120}; SESUDAH=${SESUDAH:-60}
export SLO_MS=${SLO_MS:?} CI_MIN=${CI_MIN:?} THR_MIN=${THR_MIN:?}
c=$(( (RPS + 19) / 20 )); [ $c -lt 4 ] && c=4
TOTAL=$((SEBELUM + LAMA + SESUDAH))
mkdir -p "$OUT"
[ -f "$OUT/run.csv" ] || echo "id,skenario,mulai_unix,selesai_unix,kode_wrk,restart_sebelum,restart_sesudah,sehat" > "$OUT/run.csv"
ms() { date +%s.%3N; }
mono() { python3 -I -S -c 'import time; print(f"{time.clock_gettime(time.CLOCK_BOOTTIME):.3f}")'; }
# Snapshot penghitung Jaeger ke berkas: baris pertama komentar berisi cap waktu Unix + monoton saat diambil.
jaeger_metrik() {
  { echo "# t_unix=$(ms) t_mono=$(mono)"
    kubectl -n "$NAMESPACE" exec deploy/jaeger -- wget -qO- localhost:14269/metrics 2>/dev/null \
      | grep -E '^jaeger_(agent_thrift_udp_server_packets_(dropped|processed)_total|collector_spans_(dropped|received|saved_by_svc)_total|collector_queue_length)'
  } > "$1" || true
}
restart_total() { kubectl -n "$NAMESPACE" get pods -l service \
  -o jsonpath='{range .items[*]}{.status.containerStatuses[0].restartCount}{"\n"}{end}' | awk '{s+=$1} END{print s+0}'; }

# Tidak boleh ada autoscaler/injeksi lain yang masih hidup (mis. sisa run sebelumnya).
if pgrep -f '^python3 -I [^ ]*autoscaler(_pasif)?\.py|^sh [^ ]*injeksi(-t2)?\.sh ' >/dev/null; then
  echo "ABORT: ada autoscaler/injeksi lain yang berjalan" >&2; exit 3
fi
t_reset=$(ms); m_reset=$(mono)
sh "$SOCIAL/scripts/reset-social.sh" >/dev/null
t_warm=$(ms); m_warm=$(mono)
kubectl -n "$NAMESPACE" exec deploy/wrk2 -- wrk -D exp -t 4 -c "$c" -d 60s -R 50 \
  -s /skrip/compose-post.lua http://nginx-thrift:8080/wrk2-api/post/compose >/dev/null 2>&1 || true
sleep 20

# Cek kesehatan sebelum beban: tanpa HPA, 1 pod Running per service, limit status = 1000m, tidak ada qdisc netem.
sehat=ok
[ -z "$(kubectl -n "$NAMESPACE" get hpa -o name)" ] || sehat="hpa_tersisa"
lim=$(kubectl -n "$NAMESPACE" get pods -l service -o jsonpath='{range .items[*]}{.metadata.labels.service}={.status.containerStatuses[0].resources.limits.cpu}{" "}{end}' \
      | tr ' ' '\n' | grep -- '-service=' | grep -vc -- '-service=1$' || true)
[ "$lim" = 0 ] || sehat="$sehat;limit_bukan_1000m:$lim"
[ "$(kubectl -n "$NAMESPACE" get pods --no-headers | grep -vc ' Running ' || true)" = 0 ] || sehat="$sehat;pod_tidak_running"

rs0=$(restart_total); t0=$(ms); m0=$(mono); t0s=${t0%.*}
jaeger_metrik "$OUT/$ID.jaeger-metrik-t0.txt" &
J0=$!
python3 -I "$EKS/pantau_pod.py" "$OUT/$ID.pod.csv" "$((TOTAL + 10))" 2> "$OUT/$ID.pod.err" &
P=$!
vmstat -n -t 1 "$((TOTAL + 5))" > "$OUT/$ID.vmstat.txt" 2>/dev/null &
V=$!
python3 -I "$EKS/autoscaler_pasif.py" "$OUT/$ID.autoscaler.csv" "$TOTAL" 2> "$OUT/$ID.autoscaler.err" &
A=$!
kode=0
t_wrk_mulai=$(ms); m_wrk_mulai=$(mono)
kubectl -n "$NAMESPACE" exec deploy/wrk2 -- wrk -D exp -t 4 -c "$c" -d "${TOTAL}s" -L -R "$RPS" \
  -s /skrip/compose-post.lua http://nginx-thrift:8080/wrk2-api/post/compose > "$OUT/$ID.wrk.txt" 2>&1 &
W=$!
sleep "$SEBELUM"
t_inj=$(ms); m_inj=$(mono)
if [ "$SK" = nol ]; then
  svc=nol; jenis=nol; inten=0
else
  svc=${SK%%:*}; sisa=${SK#*:}; jenis=${sisa%%:*}; inten=${sisa#*:}
fi
sh "$EKS/injeksi-t2.sh" "$svc" "$jenis" "$inten" "$LAMA" "$OUT/injeksi.csv" &
I=$!
jaeger_metrik "$OUT/$ID.jaeger-metrik-inj.txt" &
J1=$!
# Verifikasi gangguan benar-benar aktif 10 s setelah mulai (jumlah proses stress-ng / qdisc netem di pod sasaran).
sleep 10
cek="-"
if [ "$jenis" = cpu ]; then
  cek="stress-ng=$(kubectl -n "$NAMESPACE" exec "deploy/$svc-service" -- sh -c 'grep -l stress-ng /proc/[0-9]*/comm 2>/dev/null | wc -l' 2>/dev/null || echo gagal)"
elif [ "$jenis" = net ]; then
  cek="qdisc=$(kubectl -n "$NAMESPACE" exec "deploy/$svc-service" -- tc qdisc show dev eth0 2>/dev/null | grep -c netem || echo gagal)"
else
  # [v3] sel nol: pastikan TIDAK ada stress-ng/netem tersisa di keempat service yang pernah menjadi sasaran.
  n_st=0; n_ne=0
  for s4 in text media user user-mention; do
    x=$(kubectl -n "$NAMESPACE" exec "deploy/$s4-service" -- sh -c 'grep -l stress-ng /proc/[0-9]*/comm 2>/dev/null | wc -l; tc qdisc show dev eth0 2>/dev/null | grep -c netem' 2>/dev/null | tr '\n' ' ') || x="gagal gagal"
    set -- $x
    case "${1:-gagal}${2:-gagal}" in *gagal*) n_st=gagal; n_ne=gagal ;; *) [ "$n_st" = gagal ] || { n_st=$((n_st + $1)); n_ne=$((n_ne + $2)); } ;; esac
  done
  cek="nol:stress-ng=$n_st,netem=$n_ne"
fi
wait $I
t_inj_selesai=$(ms); m_inj_selesai=$(mono)
jaeger_metrik "$OUT/$ID.jaeger-metrik-injselesai.txt" &
J2=$!
wait $W || kode=$?
t_wrk_selesai=$(ms); m_wrk_selesai=$(mono)
wait $A || true
t1=$(ms); m1=$(mono)
wait $J0 $J1 $J2 || true
wait $P || true
wait $V || true
# Penghitung Jaeger (span diterima/dibuang) sebelum reset berikutnya menghapusnya; penting bila sampling dinaikkan.
kubectl -n "$NAMESPACE" exec deploy/jaeger -- wget -qO- localhost:14269/metrics 2>/dev/null \
  | grep -E '^jaeger_(agent_thrift_udp_server_packets_(dropped|processed)_total|collector_spans_(dropped|received|saved_by_svc)_total|collector_queue_length)' \
  > "$OUT/$ID.jaeger-metrik.txt" || true
rs1=$(restart_total)
python3 -I "$EKS/prom_ekspor.py" "${t0%.*}" "$((${t1%.*} + 20))" "$OUT/$ID.prom.csv" 2>> "$OUT/$ID.pod.err" || true
sampling=$(kubectl -n "$NAMESPACE" get cm text-service -o jsonpath='{.data.jaeger-config\.yml}' | awk '/param:/{print $2}')
jaeger_limit=$(kubectl -n "$NAMESPACE" get deploy jaeger -o jsonpath='{.spec.template.spec.containers[0].resources.limits.cpu}' 2>/dev/null || echo gagal)
# Event Kubernetes sejak reset run ini (resolusi 1 s; eventTime mikrodetik bila ada), satu event per baris.
kubectl -n "$NAMESPACE" get events -o json 2>/dev/null | python3 -I -c '
import json, sys, datetime as dt
mulai = float(sys.argv[1]) - 5
def t(e):
    s = e.get("eventTime") or e.get("lastTimestamp") or e["metadata"]["creationTimestamp"]
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
for e in sorted((e for e in json.load(sys.stdin)["items"] if t(e) >= mulai), key=t):
    io = e["involvedObject"]
    print(json.dumps({"t_unix": t(e), "jenis": e.get("type"), "alasan": e.get("reason"), "objek": io.get("kind") + "/" +
          io.get("name", ""), "jumlah": e.get("count"), "pesan": e.get("message")}, ensure_ascii=False))
' "$t_reset" > "$OUT/$ID.events.jsonl" || true
echo "$ID,$SK,$t0s,${t1%.*},$kode,$rs0,$rs1,$sehat" >> "$OUT/run.csv"

# Metadata run (json): parameter, cap waktu tiap fase, versi kode, penempatan pod sasaran, kesehatan.
node=$( [ "$svc" = nol ] && echo - || kubectl -n "$NAMESPACE" get pods -l "service=$svc-service" -o jsonpath='{.items[0].spec.nodeName}')
ID="$ID" SK="$SK" RPS="$RPS" SEBELUM="$SEBELUM" LAMA="$LAMA" SESUDAH="$SESUDAH" t_reset="$t_reset" t_warm="$t_warm" \
t0="$t0" t_inj="$t_inj" t1="$t1" kode="$kode" rs0="$rs0" rs1="$rs1" sehat="$sehat" cek="$cek" node="$node" sampling="$sampling" \
git_t2="$(git -C "$EKS" rev-parse HEAD 2>/dev/null) dirty=$(git -C "$EKS" status --porcelain . 2>/dev/null | wc -l)" \
t_wrk_mulai="$t_wrk_mulai" t_inj_selesai="$t_inj_selesai" t_wrk_selesai="$t_wrk_selesai" jaeger_limit="$jaeger_limit" \
m_reset="$m_reset" m_warm="$m_warm" m0="$m0" m_wrk_mulai="$m_wrk_mulai" m_inj="$m_inj" m_inj_selesai="$m_inj_selesai" \
m_wrk_selesai="$m_wrk_selesai" m1="$m1" META_EKSTRA="${META_EKSTRA:-}" \
python3 -I -c '
import json, os, subprocess
e = os.environ
ver = subprocess.run(["kubectl", "version", "-o", "json"], capture_output=True, text=True).stdout
meta = {k: e[k] for k in ("ID", "SK", "RPS", "SEBELUM", "LAMA", "SESUDAH", "SLO_MS", "CI_MIN", "THR_MIN", "kode",
                          "rs0", "rs1", "sehat", "cek", "node", "git_t2", "sampling")}
meta.update({k: float(e[k]) for k in ("t_reset", "t_warm", "t0", "t_inj", "t1")})
meta["durasi_run_s"] = round(meta["t1"] - meta["t_reset"], 1)
meta["k8s_server"] = json.loads(ver)["serverVersion"]["gitVersion"] if ver else None
meta["loadavg_akhir"] = open("/proc/loadavg").read().split()[:3]
# [v3] tambahan (aditif): cap wrk2/selesai injeksi (Unix), jam monoton tiap fase, limit Jaeger, META_EKSTRA.
meta.update({k: float(e[k]) for k in ("t_wrk_mulai", "t_inj_selesai", "t_wrk_selesai")})
pasangan = {"t_reset": "m_reset", "t_warm": "m_warm", "t0": "m0", "t_wrk_mulai": "m_wrk_mulai", "t_inj": "m_inj",
            "t_inj_selesai": "m_inj_selesai", "t_wrk_selesai": "m_wrk_selesai", "t1": "m1"}
meta["mono"] = {t: float(e[m]) for t, m in pasangan.items()}     # nama kunci = nama cap Unix pasangannya
meta["mono"]["jam"] = "CLOCK_BOOTTIME (s)"
meta["jaeger_limit_cpu"] = e["jaeger_limit"]
if e.get("META_EKSTRA"):
    meta["utama"] = json.loads(e["META_EKSTRA"])
print(json.dumps(meta, indent=1))' > "$OUT/$ID.meta.json"
echo "$ID $SK kode=$kode sehat=$sehat cek=$cek $(grep -E '^ +99.000%' "$OUT/$ID.wrk.txt" | tr -s ' ')"
