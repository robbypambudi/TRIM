"""Query instan Prometheus, cetak 'label nilai' terurut menurun.
Pemakaian: python3 -I promq.py <PROMETHEUS_URL> <label> <promql> [n]"""
import json
import sys
import urllib.parse
import urllib.request

url, label, q = sys.argv[1:4]
n = int(sys.argv[4]) if len(sys.argv) > 4 else 50
with urllib.request.urlopen(f"{url}/api/v1/query?" + urllib.parse.urlencode({"query": q})) as r:
    hasil = json.load(r)["data"]["result"]
for x in sorted(hasil, key=lambda x: -float(x["value"][1]))[:n]:
    print(f'{x["metric"].get(label, "-"):24s} {float(x["value"][1]):.3f}')
