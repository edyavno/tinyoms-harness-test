#!/usr/bin/env python3
"""Local pass-through proxy to OpenRouter.
- Pins every JSON request body to the Anthropic provider (no fallbacks).
- Logs per-request usage/cost/provider (never headers or keys) to a JSONL file.
Usage: orproxy.py PORT LOGFILE [PROVIDER]   (PROVIDER defaults to anthropic; added Dec 14, 2026 for the Astra round)
"""
import http.client, json, sys, time, threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

PORT = int(sys.argv[1]); LOG = sys.argv[2]
PIN = {"order": [sys.argv[3] if len(sys.argv) > 3 else "anthropic"], "allow_fallbacks": False}
lock = threading.Lock()
SKIP = {"host", "content-length", "accept-encoding", "connection", "transfer-encoding"}

def log(rec):
    with lock, open(LOG, "a") as f:
        f.write(json.dumps(rec) + "\n")

class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    def log_message(self, *a): pass
    def _go(self):
        n = int(self.headers.get("content-length") or 0)
        body = self.rfile.read(n) if n else b""
        model = None; knobs = {}
        if body:
            try:
                j = json.loads(body); j["provider"] = PIN; model = j.get("model")
                knobs = {k: j.get(k) for k in ("thinking", "reasoning", "output_config", "max_tokens", "max_completion_tokens") if k in j}
                body = json.dumps(j).encode()
            except Exception:
                pass
        hdrs = {k: v for k, v in self.headers.items() if k.lower() not in SKIP}
        hdrs["Accept-Encoding"] = "identity"
        if body: hdrs["Content-Length"] = str(len(body))
        t0 = time.time()
        c = http.client.HTTPSConnection("openrouter.ai", timeout=600)
        c.request(self.command, self.path, body=body or None, headers=hdrs)
        r = c.getresponse()
        self.send_response(r.status)
        for k, v in r.getheaders():
            if k.lower() not in ("transfer-encoding", "content-length", "connection", "content-encoding"):
                self.send_header(k, v)
        self.send_header("Connection", "close"); self.end_headers()
        usage = []; provider = None; buf = b""
        while True:
            chunk = r.read1(65536)
            if not chunk: break
            self.wfile.write(chunk); self.wfile.flush()
            buf += chunk
        txt = buf.decode("utf-8", "replace")
        objs = []
        for line in txt.splitlines():
            line = line.strip()
            if line.startswith("data:"): line = line[5:].strip()
            if line.startswith("{"):
                try: objs.append(json.loads(line))
                except Exception: pass
        if not objs:
            try: objs = [json.loads(txt)]
            except Exception: pass
        for o in objs:
            if not isinstance(o, dict): continue
            provider = o.get("provider") or provider
            resp = o.get("response") if isinstance(o.get("response"), dict) else {}
            provider = provider or resp.get("provider")
            for u in (o.get("usage"), (o.get("message") or {}).get("usage") if isinstance(o.get("message"), dict) else None, resp.get("usage")):
                if isinstance(u, dict): usage.append(u)
        gen = r.getheader("x-generation-id")
        if self.command == "POST":
            log({"ts": t0, "secs": round(time.time() - t0, 2), "path": self.path, "status": r.status, "model": model,
                 "provider": provider, "gen": gen, "knobs": knobs, "usage": usage[-1] if usage else None, "usage_all": usage})
    do_POST = _go; do_GET = _go

ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
