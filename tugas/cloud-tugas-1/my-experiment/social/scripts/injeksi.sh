#!/bin/sh
# Menyuntikkan gangguan ke DALAM container service sasaran (FIRM, hlm. 814) selama durasi tertentu.
# Gangguan mengenai SEMUA pod service itu, termasuk pod baru yang muncul selama injeksi (dicek tiap 2 s),
# supaya kebijakan yang menambah replika tidak "menang" hanya karena replika barunya bersih.
# Ground truth (O7) ditulis otomatis ke berkas log.
#
#   sh scripts/injeksi.sh <service tanpa akhiran -service> cpu <jumlah_worker> <detik> <log.csv>
#       stress-ng N worker beban penuh (memakan kuota CFS container sasaran). Pilot 9 Nov 2026:
#       1 worker --cpu-load 80-100 hampir tidak berdampak (p99 run 6,8-7,2 ms), jadi dipakai worker penuh.
#       [Eksp. 3] intensitas "N@L" = N worker dengan beban L% (stress-ng --cpu-load L), mis. 2@60 = ~1,2 core.
#       Catatan: 1 worker penuh (= limit 1 core) tidak memicu throttling; throttling baru muncul bila permintaan > limit.
#   sh scripts/injeksi.sh <service tanpa akhiran -service> net <delay_ms> <detik> <log.csv>
#       tc netem delay pada eth0 container sasaran (paket keluar dari pod)
set -eu
SOCIAL=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$SOCIAL/env-social.sh"
SVC=$1; JENIS=$2; INTENSITAS=$3; DETIK=$4; LOG=$5
[ -f "$LOG" ] || echo "service,jenis,intensitas,mulai_unix,selesai_unix,pod_terkena" > "$LOG"
case "$JENIS" in cpu|net) ;; *) echo "jenis tidak dikenal: $JENIS" >&2; exit 2 ;; esac

t0=$(date +%s); akhir=$((t0 + DETIK)); sudah=" "
while :; do
  now=$(date +%s); sisa=$((akhir - now)); [ $sisa -le 0 ] && break
  for p in $(kubectl -n "$NAMESPACE" get pods -l "service=$SVC-service" \
             --field-selector=status.phase=Running -o jsonpath='{.items[*].metadata.name}'); do
    case "$sudah" in *" $p "*) continue ;; esac
    if [ "$JENIS" = cpu ]; then
      case "$INTENSITAS" in *@*) beban="--cpu-load ${INTENSITAS#*@}" ;; *) beban="" ;; esac
      # shellcheck disable=SC2086
      kubectl -n "$NAMESPACE" exec "$p" -- stress-ng --cpu "${INTENSITAS%@*}" $beban --timeout "${sisa}s" --quiet \
        >/dev/null 2>&1 &
    else
      kubectl -n "$NAMESPACE" exec "$p" -- tc qdisc add dev eth0 root netem delay "${INTENSITAS}ms" >/dev/null 2>&1 || continue
    fi
    sudah="$sudah$p "
  done
  sleep 2
done
if [ "$JENIS" = net ]; then
  for p in $sudah; do kubectl -n "$NAMESPACE" exec "$p" -- tc qdisc del dev eth0 root >/dev/null 2>&1 || true; done
fi
wait
t1=$(date +%s)
echo "$SVC,$JENIS,$INTENSITAS,$t0,$t1,$(echo $sudah | wc -w)" >> "$LOG"
