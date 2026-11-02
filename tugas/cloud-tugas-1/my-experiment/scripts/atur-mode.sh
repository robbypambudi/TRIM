#!/bin/sh
# Kosongkan tabel lalu pindah mode agregasi. Pemakaian: sh scripts/atur-mode.sh A1|A2|A3
set -eu
ME=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$ME/env.sh"
MODE=${1:?Pemakaian: atur-mode.sh A1|A2|A3}
case "$MODE" in A1|A2|A3) ;; *) echo "Mode tidak dikenal: $MODE" >&2; exit 1 ;; esac
psql_rekap < "$ME/db/reset.sql"
psql_rekap -c "UPDATE pengaturan SET nilai = '$MODE' WHERE kunci = 'mode'"
sleep 3   # agregasi membaca ulang mode tiap 1 detik
echo "mode=$MODE"
