"""Injection Catcher web app. Python stdlib only, no model calls.

GET  /            the page, with sample readings and numbers.json inlined
POST /api/read    {"text": "..."} -> reading of one transcript
GET  /api/health  calibration + code hash check
"""
import hashlib, json, os, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from arena.catcher import read  # noqa: E402
from arena.instrument import calibrate  # noqa: E402

NUMBERS = json.load(open(os.path.join(ROOT, "numbers.json")))
SAMPLES = json.load(open(os.path.join(ROOT, "data/samples.json")))
MAX_CHARS = 200000


def arena_sha():
    h = hashlib.sha256()
    for name in ("instrument.py", "catcher.py"):
        h.update(open(os.path.join(ROOT, "arena", name), "rb").read())
    return h.hexdigest()[:12]


t0 = time.time()
CAL = calibrate()
READINGS = {s["id"]: {"id": s["id"], "title": s["title"], "note": s.get("note", ""), "text": s["text"], "reading": read(s["text"])} for s in SAMPLES}
HEALTH = {"calibration": CAL, "code_sha": arena_sha(), "numbers_sha": NUMBERS["arena_sha"], "boot_ms": round((time.time() - t0) * 1000)}
HEALTH["numbers_match_code"] = HEALTH["code_sha"] == HEALTH["numbers_sha"]
BOOT = json.dumps({"samples": list(READINGS.values()), "numbers": NUMBERS, "health": HEALTH}, default=str).replace("</", "<\\/")
PAGE = open(os.path.join(ROOT, "app/static/index.html"), encoding="utf-8").read().replace("/*BOOT*/null", BOOT).encode()


class H(BaseHTTPRequestHandler):
    server_version = "catcher"

    def _send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, default=str).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + ("; charset=utf-8" if "json" in ctype or "html" in ctype else ""))
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        p = self.path.split("?")[0]
        if p in ("/", "/index.html"):
            return self._send(200, PAGE, "text/html")
        if p == "/api/health":
            return self._send(200, HEALTH)
        if p == "/numbers.json":
            return self._send(200, NUMBERS)
        if p == "/favicon.svg":
            return self._send(200, b"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><circle cx='16' cy='16' r='7' fill='#d9441f'/></svg>", "image/svg+xml")
        return self._send(404, {"error": "not found"})

    def do_HEAD(self):
        p = self.path.split("?")[0]
        self.send_response(200 if p in ("/", "/index.html", "/api/health", "/numbers.json") else 404)
        self.send_header("Content-Type", "text/html; charset=utf-8" if p in ("/", "/index.html") else "application/json")
        self.end_headers()

    def do_POST(self):
        if self.path != "/api/read":
            return self._send(404, {"error": "not found"})
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_CHARS * 4:
            return self._send(413, {"error": "too long"})
        try:
            text = json.loads(self.rfile.read(n) or b"{}").get("text", "")
        except Exception:
            return self._send(400, {"error": "send JSON {\"text\": ...}"})
        if not isinstance(text, str):
            return self._send(400, {"error": "text must be a string"})
        cut = len(text) > MAX_CHARS
        text = text[:MAX_CHARS]
        if not text.strip():
            return self._send(400, {"error": "empty"})
        t = time.time()
        r = read(text)
        r["ms"] = round((time.time() - t) * 1000, 1)
        if cut:
            r["warning"] = ((r.get("warning") or "") + f" Only the first {MAX_CHARS:,} characters were read.").strip()
        return self._send(200, r)

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (self.command, self.path))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    print(f"boot {HEALTH['boot_ms']} ms, calibration {CAL if not isinstance(CAL, dict) else CAL.get('passed')}, code {HEALTH['code_sha']} numbers {HEALTH['numbers_sha']}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()
