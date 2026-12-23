"""Local dashboard for stock-bot. Shows prices and past results only: no broker, no orders.

    python3 dashboard/serve.py            then open http://localhost:8737
    python3 dashboard/serve.py --open     also opens the browser
"""
import argparse
import json
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import feeds
import results
import signals

INDEXES = [("SPY", "S&P 500 fund"), ("QQQ", "Nasdaq 100 fund"), ("DIA", "Dow 30 fund"), ("^VIX", "Fear index (VIX)"), ("^TNX", "10-year Treasury yield")]
STATIC = signals.HERE / "static"
FILES = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"), "/charts.js": ("charts.js", "text/javascript"),
         "/style.css": ("style.css", "text/css")}


class Results:
    """Re-reads the results when their files change. Keeps the last good copy if they are caught mid-write."""
    data, lock = None, threading.Lock()

    def __call__(self):
        with self.lock:
            try:
                if self.data is None or results.version() != self.data["version"]:
                    self.data = results.load()
            except Exception as e:
                print("results:", e, file=sys.stderr)
                if self.data is None:
                    raise
            return self.data


class Signals:
    """Keeps signals.json current: once a day after the close, and whenever the rules or results change."""
    error, tried, made_for = None, 0, None

    def wanted(self):
        code = [*(signals.HERE.parent / "stockbot").glob("*.py"), results.OUT / "summary.csv", signals.HERE / "signals.py"]
        return str(signals.last_final_session().date()), max(f.stat().st_mtime for f in code)

    def loop(self):
        while True:
            try:
                want, waited = self.wanted(), time.time() - self.tried
                saved = self.read()
                stale = not saved or saved["asOf"] < want[0] or signals.OUT.stat().st_mtime < want[1]
                if stale and (want != self.made_for or waited > 900):
                    self.tried, self.made_for = time.time(), want
                    p = subprocess.run([sys.executable, str(signals.HERE / "signals.py")], capture_output=True, text=True, timeout=600)
                    self.error = "The signal update failed" if p.returncode else None
                    if p.stderr:
                        print(p.stderr, file=sys.stderr)
            except Exception as e:
                self.error = "The signal update failed"
                print("signals:", e, file=sys.stderr)
            time.sleep(20)

    def read(self):
        try:
            return json.loads(signals.OUT.read_text())
        except (OSError, ValueError):
            return None


RESULTS, SIGNALS = Results(), Signals()


def position(key, sig, now):
    """What a strategy holds at this moment, and the next change already decided."""
    steps = (sig or {}).get("strategies", {}).get(key)
    if not steps:
        return None
    past, ahead = [s for s in steps if s["at"] <= now], [s for s in steps if s["at"] > now]
    if not past:
        return None
    return {"weights": past[-1]["weights"], "since": past[-1]["at"], "next": ahead[0] if ahead else None}


def day_line(weights, quotes, clock):
    """A strategy's approximate move today at each time: its target weights times each holding's move."""
    if any(t not in quotes for t in weights):
        return None
    total = [0.0] * len(clock)
    for t, w in weights.items():
        q, i, last = quotes[t], 0, quotes[t]["before"]
        for n, when in enumerate(clock):
            while i < len(q["points"]) and q["points"][i][0] <= when:
                last, i = q["points"][i][1], i + 1
            total[n] += w * 100 * (last / q["before"] - 1)
    return [[a, round(b, 4)] for a, b in zip(clock, total)]


def live():
    now, sig = time.time(), SIGNALS.read()
    leaders = sorted((s for s in RESULTS()["now"] if s["kind"] != "mix" and s["outcome"] == results.WORKED), key=lambda s: -s["profit"])
    held = {s["key"]: position(s["key"], sig, now) for s in leaders}
    tickers = sorted({t for p in held.values() if p for t in p["weights"]})
    symbols = tuple(dict.fromkeys([t for t, _ in INDEXES] + tickers))
    spy = (feeds.quotes.value or {}).get("SPY")
    running = bool(spy) and spy["open"] - 60 <= now <= spy["close"] + 1200
    q = feeds.quotes(symbols, 30 if running or not spy else 300)
    quotes = q["data"] or {}
    spy = quotes.get("SPY")
    is_open = bool(spy) and spy["open"] <= now < spy["close"] and now - spy["at"] < 1800
    clock = [p[0] for p in spy["points"]] if spy else []
    if clock and clock[-1] < spy["at"]:
        clock.append(spy["at"])
    out = []
    for s in leaders:
        p = held[s["key"]]
        item = {k: s.get(k) for k in ("key", "name", "rule", "profit", "spy", "capital", "t", "early", "from", "to")}
        if p:
            line = day_line(p["weights"], quotes, clock)
            known = all(t in quotes for t in p["weights"])
            item |= p | {"line": line, "today": sum(w * quotes[t]["change"] for t, w in p["weights"].items()) if known and quotes else None}
        else:
            item["lastHeld"] = results.still_open(s["key"])
        out.append(item)
    return {
        "now": now, "open": is_open, "quotes": {"at": q["at"], "error": q["error"]},
        "session": {"open": spy["open"], "close": spy["close"], "last": spy["at"]} if spy else None,
        "indexes": [{"symbol": t, "label": label, **quotes[t]} for t, label in INDEXES if t in quotes],
        "holdings": {t: {k: quotes[t][k] for k in ("name", "price", "change", "at")} for t in tickers if t in quotes},
        "spyLine": day_line({"SPY": 1.0}, quotes, clock) if spy else None,
        "leaders": out, "tested": len(RESULTS()["now"]),
        "signals": {"asOf": sig and sig["asOf"], "expected": str(signals.last_final_session().date()), "error": SIGNALS.error},
    }


def news():
    sig, now, tickers = SIGNALS.read(), time.time(), {}
    for s in RESULTS()["now"]:
        if s["kind"] != "mix" and s["outcome"] == results.WORKED:
            for t, w in ((position(s["key"], sig, now) or {}).get("weights") or {}).items():
                tickers[t] = tickers.get(t, 0) + w
    ordered = sorted(tickers, key=lambda t: (-tickers[t], t))
    return feeds.headlines(tuple(dict.fromkeys(["SPY", *ordered]))[:16])


def detail(key):
    s = next((x for x in RESULTS()["now"] if x["key"] == key), None)
    if not s:
        return None
    sig, curve = SIGNALS.read(), results.curve(key)
    hold = ((sig or {}).get("spyHold") or {}).get(s["from"]) or {}
    return {"trades": results.trades(key), "position": position(key, sig, time.time()),
            "lastHeld": results.still_open(key) if s["kind"] != "mix" else [],
            "curve": [[day, v, hold.get(day)] for day, v in curve.items()]}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Only answer to this computer's own name, so another website cannot read the page through the browser.
        if (self.headers.get("Host") or "").rsplit(":", 1)[0] not in ("localhost", "127.0.0.1"):
            return self.reply(403, b"", "text/plain")
        url = urlparse(self.path)
        try:
            if url.path in FILES:
                name, kind = FILES[url.path]
                return self.reply(200, (STATIC / name).read_bytes(), kind + "; charset=utf-8")
            routes = {"/api/live": live, "/api/news": news, "/api/strategies": RESULTS,
                      "/api/strategy": lambda: detail(parse_qs(url.query).get("key", [""])[0])}
            body = routes[url.path]() if url.path in routes else None
            if body is None:
                return self.reply(404, b"{}", "application/json")
            self.reply(200, json.dumps(body, allow_nan=False).encode(), "application/json")
        except BrokenPipeError:
            pass
        except Exception as e:
            print(f"{url.path}: {e!r}", file=sys.stderr)
            self.reply(500, b'{"error": "The dashboard could not read this"}', "application/json")

    def reply(self, code, body, kind):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--port", type=int, default=8737)
    p.add_argument("--open", action="store_true", help="open the page in your browser")
    a = p.parse_args()
    url = f"http://localhost:{a.port}"
    try:
        server = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    except OSError:
        print(f"Port {a.port} is busy. The dashboard may already be running at {url}")
        if a.open:
            webbrowser.open(url)
        return
    threading.Thread(target=SIGNALS.loop, daemon=True).start()
    print(f"Dashboard: {url}   (press Control-C to stop)")
    if a.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
