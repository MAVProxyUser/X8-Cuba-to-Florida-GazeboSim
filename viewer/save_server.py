#!/usr/bin/env python3
"""Tiny local server for the X8 component editor: serves the repo over GET and
accepts POST /save to write the edited component layout to disk, so the browser
editor can hand its JSON straight back to the repo. Localhost only.
    python3 viewer/save_server.py        # serves repo root on 127.0.0.1:8787
"""
import http.server, socketserver, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # repo root
SAVE = os.path.join(ROOT, "viewer", "components_edited.json")
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8787

class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)
    def do_POST(self):
        if self.path == "/save":
            n = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(n)
            try:
                data = json.loads(body)                       # validate it is JSON
                with open(SAVE, "w") as f:
                    json.dump(data, f, indent=1)
                self.send_response(200); self.end_headers()
                self.wfile.write(b'{"ok":true}')
                sys.stderr.write(f"[save] wrote {len(data)} parts -> {SAVE}\n")
            except Exception as e:
                self.send_response(400); self.end_headers()
                self.wfile.write(str(e).encode())
        else:
            self.send_response(404); self.end_headers()
    def log_message(self, *a):
        pass

socketserver.TCPServer.allow_reuse_address = True
with socketserver.TCPServer(("127.0.0.1", PORT), H) as s:
    sys.stderr.write(f"serving {ROOT} on http://127.0.0.1:{PORT}  (POST /save -> {SAVE})\n")
    s.serve_forever()
