# Tiruan endpoint cpu-bound (logika sama: n x sha256) memakai stdlib, untuk validasi loadgen saja.
import hashlib, json, sys
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        x=b"cloud-dynamics"
        for _ in range(15000): x=hashlib.sha256(x).digest()
        b=json.dumps({"application":"cpu-bound-mock"}).encode()
        self.send_response(200); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self,*a): pass
ThreadingHTTPServer(("127.0.0.1",int(sys.argv[1])),H).serve_forever()
