#!/bin/sh
# Mengubah rasio sampling Jaeger (probabilistik) pada nginx-thrift + 11 service sasaran (faktor eksperimen Tugas 2).
# Keputusan sampling diambil di akar trace (nginx) lalu diteruskan ke service hilir; service ikut diubah agar konsisten.
# Berlaku setelah pod direstart: run-pasif.sh selalu diawali reset-social.sh, yang merestart semua pod ini.
# WAJIB dikembalikan ke 0.1 (nilai Tugas 1, PENYESUAIAN S4) setelah selesai:  sh set-sampling.sh 0.1
#
# Pemakaian: sh set-sampling.sh <rasio 0..1>
set -eu
EKS=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
SOCIAL=${SOCIAL_T1:-$(CDPATH= cd -- "$EKS/../../../cloud-tugas-1/my-experiment/social" && pwd)}
. "$SOCIAL/env-social.sh"
R=$1
for cm in nginx-thrift compose-post-service home-timeline-service media-service post-storage-service \
          social-graph-service text-service unique-id-service url-shorten-service user-mention-service \
          user-service user-timeline-service; do
  kubectl -n "$NAMESPACE" get cm "$cm" -o json | python3 -I -c '
import json, re, sys
cm, r = json.load(sys.stdin), sys.argv[1]
for k, v in cm["data"].items():
    if k.startswith("jaeger-config"):
        # yml: "param: 0.1" ; json: "\"param\": 0.1"
        cm["data"][k] = re.sub(r"(\"?param\"?\s*:\s*)[0-9.]+", lambda m: m.group(1) + r, v)
json.dump(cm, sys.stdout)' "$R" | kubectl replace -f - >/dev/null
done
echo "sampling Jaeger -> $R (nginx: $(kubectl -n "$NAMESPACE" get cm nginx-thrift -o jsonpath='{.data.jaeger-config\.json}' | tr -d ' \n' | grep -o '"param":[0-9.]*'))"
