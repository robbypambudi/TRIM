"""Post-render manifest helm:
  S2: hapus batas/permintaan memori (nilai null di values global tidak sampai ke subchart).
  S6: beri capability NET_ADMIN pada container 11 service (tc netem untuk injeksi delay; sama dengan Hotel P5).
Pemakaian: helm template ... | python3 -I rapikan.py > manifest.yaml"""
import sys
import yaml

dok = [d for d in yaml.safe_load_all(sys.stdin) if d]
for d in dok:
    spec = d.get("spec", {}).get("template", {}).get("spec", {})
    for c in spec.get("containers", []) + spec.get("initContainers", []):
        for k in ("limits", "requests"):
            c.get("resources", {}).get(k, {}).pop("memory", None)
    if d.get("kind") == "Deployment" and d["metadata"]["name"].endswith("-service"):
        for c in spec["containers"]:
            c.setdefault("securityContext", {}).setdefault("capabilities", {}).setdefault("add", []).append("NET_ADMIN")
yaml.safe_dump_all(dok, sys.stdout, sort_keys=False)
