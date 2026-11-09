# hotel/: eksperimen v2 (DeathStarBench Hotel Reservation, referensi FIRM)

Desain: `../DESAIN-FIRM-hotel.md`. Penyesuaian manifest dan temuan benchmark (T1–T3): `k8s/PENYESUAIAN.md`.

```sh
# dari folder hotel/; butuh Docker Desktop (integrasi WSL aktif) dan cluster kind mylab99
git -C ../../eksternal/DeathStarBench submodule update --init --depth 1 wrk2/deps/luajit   # sekali saja
sh scripts/setup-hotel.sh 2>&1 | tee setup.log   # F0: build image, deploy 19 pod + wrk2, uji asap
sh scripts/uji-asap.sh                            # uji asap saja
sh scripts/reset-hotel.sh                         # kembalikan SUT ke kondisi awal (restart berurutan)

# metrics-server (untuk HPA di E5), sekali saja
helm repo add metrics-server https://kubernetes-sigs.github.io/metrics-server/
helm install metrics-server metrics-server/metrics-server --version 3.13.1 -n kube-system \
  --set 'args={--kubelet-insecure-tls}' --wait

# F1: ramp kapasitas (3 ulangan, ~70 menit), lalu analisis
sh scripts/f1-ramp.sh 3 2>&1 | tee results/f1-ramp.log
python3 -I analisis/f1.py results/f1-<waktu> http://prometheus.127.0.0.1.sslip.io:8080
```

| Folder | Isi |
|---|---|
| `images/` | Dockerfile image service (+ stress-ng, tc) dan image wrk2 |
| `wrk2/` | salinan skrip Lua asli DeathStarBench + versi perbaikan T1 (cadangan, tidak dipakai) |
| `k8s/` | generator manifest, manifest tambahan, catatan penyesuaian |
| `scripts/` | setup, uji asap, reset, F1 |
| `analisis/` | skrip analisis (stdlib Python saja) |
| `results/` | bukti per fase: `f0-<waktu>/`, `f1-<waktu>/` |
