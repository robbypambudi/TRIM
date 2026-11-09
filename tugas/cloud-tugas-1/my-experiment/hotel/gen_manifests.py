"""Membuat manifest Hotel Reservation untuk eksperimen dari manifest bawaan DeathStarBench.

Manifest asli tidak diubah. Setiap penyesuaian di bawah dicatat di k8s/PENYESUAIAN.md
supaya bisa diperiksa dan diulang.

Pemakaian (dari folder hotel/):
  uv run --with pyyaml==6.0.2 python -I gen_manifests.py <folder DSB hotelReservation/kubernetes> <image> <sampling>
"""
import pathlib
import sys

import yaml

SUMBER, IMAGE, SAMPLING = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
KELUAR = pathlib.Path(__file__).parent / "k8s" / "generated"
NAMESPACE = "hotel-res"
NODE_LOADGEN = "mylab99-worker3"  # node khusus wrk2; SUT tidak boleh dijadwalkan di sini

# Image pihak ketiga dipatok ke versi tetap (manifest asli memakai :latest untuk sebagian).
IMAGE_TETAP = {
    "jaegertracing/all-in-one:latest": "jaegertracing/all-in-one:1.57.0",
    "hashicorp/consul:latest": "hashicorp/consul:1.15.4",
    "memcached": "memcached:1.6.21",
}

catatan = []


def ubah_deployment(d):
    spec = d["spec"]["template"]["spec"]
    # SUT dijauhkan dari node loadgen.
    spec["affinity"] = {"nodeAffinity": {"requiredDuringSchedulingIgnoredDuringExecution": {
        "nodeSelectorTerms": [{"matchExpressions": [
            {"key": "kubernetes.io/hostname", "operator": "NotIn", "values": [NODE_LOADGEN]}]}]}}}
    for c in spec["containers"]:
        img = c["image"]
        if img.startswith("deathstarbench/hotel-reservation"):
            c["image"] = IMAGE
            c["imagePullPolicy"] = "Never"  # dimuat dengan `kind load`
            # Binari hasil `go install` ada di /go/bin (PATH), bukan di WORKDIR.
            c["command"] = [x.removeprefix("./") for x in c["command"]]
            env = c.setdefault("env", [])
            env.append({"name": "JAEGER_SAMPLE_RATIO", "value": str(SAMPLING)})
            # tc netem butuh NET_ADMIN; hanya memengaruhi network namespace pod itu sendiri.
            c["securityContext"] = {"capabilities": {"add": ["NET_ADMIN"]}}
        elif img in IMAGE_TETAP:
            c["image"] = IMAGE_TETAP[img]
    # PVC hostPath diganti emptyDir: data di-seed ulang tiap pod dibuat, sehingga kondisi awal run sama.
    for v in spec.get("volumes", []):
        if "persistentVolumeClaim" in v:
            del v["persistentVolumeClaim"]
            v["emptyDir"] = {}
    d.pop("status", None)
    return d


def main():
    KELUAR.mkdir(parents=True, exist_ok=True)
    for lama in KELUAR.glob("*.yaml"):
        lama.unlink()
    n = {"Deployment": 0, "Service": 0, "dibuang": 0}
    for f in sorted(SUMBER.rglob("*.yaml")):
        for d in yaml.safe_load_all(f.read_text()):
            if not d:
                continue
            kind = d.get("kind")
            if kind in ("PersistentVolume", "PersistentVolumeClaim"):
                n["dibuang"] += 1
                continue
            d.setdefault("metadata", {})["namespace"] = NAMESPACE
            d["metadata"].pop("creationTimestamp", None)
            if kind == "Deployment":
                d = ubah_deployment(d)
            elif kind == "Service":
                d.pop("status", None)
            n[kind] = n.get(kind, 0) + 1
            (KELUAR / f"{d['metadata']['name']}-{kind.lower()}.yaml").write_text(
                yaml.safe_dump(d, sort_keys=False))
    print(f"Ditulis ke {KELUAR}: {n}")


if __name__ == "__main__":
    main()
