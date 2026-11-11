# Penyesuaian terhadap chart helm DeathStarBench Social Network (commit 6ecb097)

Semua penyesuaian ada di `values-eksperimen.yaml` dan `rapikan.py`. Prinsipnya: menyamakan perlakuan dengan studi kasus Hotel dan membuat deployment reprodusibel. Logika aplikasi tidak diubah.

| Kode | Penyesuaian | Alasan |
|---|---|---|
| S1 | initContainer `nginx-thrift` dan `media-frontend` tidak lagi menjalankan `git clone` fork `dimoibiehg/DeathStarBench`, tetapi menyalin berkas dari image `social-network-berkas:6ecb097` (`images/Dockerfile.berkas`) | Fork tidak dipatok ke commit, jadi isi skrip Lua bisa berubah sewaktu-waktu. Berkas kini diambil dari commit yang sama dengan source service. |
| S2 | CPU: request 100m, limit 1 core untuk semua container. Batas memori 128Mi dihapus (`rapikan.py`) | Sama dengan Hotel. Nilai `null` di values global tidak diteruskan helm ke subchart, jadi dihapus setelah render. |
| S3 | 11 service C++ memakai image lokal `social-network-inj:6ecb097` (source commit dipatok + stress-ng + iproute2) | Bawaan chart memakai `:latest` dari Docker Hub yang tidak dipatok. Injektor dibundel seperti di Hotel dan FIRM. |
| S4 | Sampling Jaeger 0,1 | Sama dengan Hotel; bawaan chart juga 0,1. |
| S5 | Jaeger dipatok ke `all-in-one:1.57.0` | Bawaan chart `:latest`; versi disamakan dengan Hotel. |
| S6 | `NET_ADMIN` pada container 11 service (`rapikan.py`) | tc netem untuk injeksi delay jaringan; sama dengan Hotel P5 |
| S7 | `Dockerfile.berkas.dockerignore` | `.dockerignore` bawaan socialNetwork hanya mengizinkan source C++, sehingga berkas Lua/HTML tidak masuk konteks build |

Generator beban: wrk2 dengan patch jam monotonic P10 (lihat `../hotel/k8s/PENYESUAIAN.md`), skrip Lua asli (dicek dengan `cmp` di `setup-social.sh`).
