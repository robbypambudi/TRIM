"""Merekam setiap perubahan pod 11 service sasaran (watch Kubernetes API) dengan cap waktu presisi milidetik.

Satu baris per perubahan objek pod: waktu terima, nama pod, fase, limit CPU di spec dan di status container
(in-place resize terlihat di sini), jumlah restart, dan deletionTimestamp. Berhenti sendiri setelah <detik>.
[v3] Kolom aditif t_mono di akhir: jam monoton CLOCK_BOOTTIME (s) yang diambil tepat sesudah t_unix.

Pemakaian: python3 -I pantau_pod.py <keluaran.csv> <detik>
"""
import os
import subprocess
import sys
import threading
import time

TEMPLAT = ('{.metadata.name}{","}{.status.phase}{","}{.spec.containers[0].resources.limits.cpu}{","}'
           '{.status.containerStatuses[0].resources.limits.cpu}{","}{.status.containerStatuses[0].restartCount}'
           '{","}{.metadata.deletionTimestamp}{"\\n"}')


def main():
    keluaran, detik = sys.argv[1], float(sys.argv[2])
    ns = os.environ.get("NAMESPACE", "social-net")
    p = subprocess.Popen(["kubectl", "-n", ns, "get", "pods", "-l", "service", "--watch", "-o", f"jsonpath={TEMPLAT}"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    threading.Timer(detik, p.terminate).start()     # hentikan watch setelah durasi run
    with open(keluaran, "w") as fh:
        fh.write("t_unix,pod,fase,limit_spec,limit_status,restart,dihapus,t_mono\n")
        for baris in p.stdout:
            t_unix = time.time()
            t_mono = time.clock_gettime(time.CLOCK_BOOTTIME)
            fh.write(f"{t_unix:.3f},{baris.strip()},{t_mono:.3f}\n")
            fh.flush()
    p.wait()


if __name__ == "__main__":
    main()
