#!/bin/sh
# Turunan scripts/injeksi.sh Tugas 1 (logika injeksi SAMA). Perbedaan [T2]:
#   1. cap waktu milidetik per pod saat perintah injeksi dikirim -> <log>_pod.csv
#   2. jenis "nol" = tanpa gangguan (kondisi referensi/baseline); hanya menunggu DETIK dan mencatat jendelanya
#   3. tidak ada jenis "beban" (tidak dipakai di Tugas 2)
#   4. [v3] jam monoton CLOCK_BOOTTIME (s, 1 ms) di samping waktu Unix, sebagai kolom ADITIF di akhir:
#      <log>.csv: mulai_mono,selesai_mono ; <log>_pod.csv: t_kirim_mono. Nilai kolom lama tidak berubah.
#   Intensitas cpu "N@L" diurai menjadi --cpu N --cpu-load L (mis. 1@25, 1@50, 2@60, 2@70, 2@80); "N" = --cpu N.
#
#   sh injeksi-t2.sh <svc tanpa -service> cpu <N | N@L> <detik> <log.csv>
#       stress-ng N worker; "N@L" = N worker dengan --cpu-load L% (mis. 2@60 ~ 1,2 core). Limit container 1 core.
#   sh injeksi-t2.sh <svc> net <delay_ms> <detik> <log.csv>     tc netem delay pada eth0 container sasaran
#   sh injeksi-t2.sh nol nol 0 <detik> <log.csv>                  tanpa gangguan
set -eu
SVC=$1; JENIS=$2; INTENSITAS=$3; DETIK=$4; LOG=$5
LOGPOD="${LOG%.csv}_pod.csv"
NAMESPACE=${NAMESPACE:-social-net}
[ -f "$LOG" ] || echo "service,jenis,intensitas,mulai_unix,selesai_unix,pod_terkena,mulai_mono,selesai_mono" > "$LOG"
[ -f "$LOGPOD" ] || echo "service,jenis,intensitas,pod,t_kirim_unix,t_kirim_mono" > "$LOGPOD"
case "$JENIS" in cpu|net|nol) ;; *) echo "jenis tidak dikenal: $JENIS" >&2; exit 2 ;; esac
# Intensitas cpu harus N atau N@L (bilangan bulat); ditolak sebelum apa pun dikirim ke pod.
if [ "$JENIS" = cpu ]; then
  case "$INTENSITAS" in ''|*[!0-9@]*|@*|*@|*@*@*) echo "intensitas cpu tidak sah: $INTENSITAS" >&2; exit 2 ;; esac
fi
ms() { date +%s.%3N; }
mono() { python3 -I -S -c 'import time; print(f"{time.clock_gettime(time.CLOCK_BOOTTIME):.3f}")'; }

t0=$(date +%s); m0=$(mono); akhir=$((t0 + DETIK)); sudah=" "
if [ "$JENIS" = nol ]; then
  echo "$SVC,$JENIS,$INTENSITAS,nol,$(ms),$(mono)" >> "$LOGPOD"
  sleep "$DETIK"
  echo "$SVC,$JENIS,$INTENSITAS,$t0,$(date +%s),0,$m0,$(mono)" >> "$LOG"
  exit 0
fi
while :; do
  now=$(date +%s); sisa=$((akhir - now)); [ $sisa -le 0 ] && break
  for p in $(kubectl -n "$NAMESPACE" get pods -l "service=$SVC-service" \
             --field-selector=status.phase=Running -o jsonpath='{.items[*].metadata.name}'); do
    case "$sudah" in *" $p "*) continue ;; esac
    if [ "$JENIS" = cpu ]; then
      case "$INTENSITAS" in *@*) beban="--cpu-load ${INTENSITAS#*@}" ;; *) beban="" ;; esac
      echo "$SVC,$JENIS,$INTENSITAS,$p,$(ms),$(mono)" >> "$LOGPOD"
      # shellcheck disable=SC2086
      kubectl -n "$NAMESPACE" exec "$p" -- stress-ng --cpu "${INTENSITAS%@*}" $beban --timeout "${sisa}s" --quiet \
        >/dev/null 2>&1 &
    else
      kubectl -n "$NAMESPACE" exec "$p" -- tc qdisc add dev eth0 root netem delay "${INTENSITAS}ms" >/dev/null 2>&1 || continue
      echo "$SVC,$JENIS,$INTENSITAS,$p,$(ms),$(mono)" >> "$LOGPOD"     # net: dicatat SETELAH qdisc terpasang
    fi
    sudah="$sudah$p "
  done
  sleep 2
done
if [ "$JENIS" = net ]; then
  for p in $sudah; do kubectl -n "$NAMESPACE" exec "$p" -- tc qdisc del dev eth0 root >/dev/null 2>&1 || true; done
fi
wait
t1=$(date +%s); m1=$(mono)
echo "$SVC,$JENIS,$INTENSITAS,$t0,$t1,$(echo $sudah | wc -w),$m0,$m1" >> "$LOG"
