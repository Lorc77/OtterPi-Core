#!/usr/bin/env python3
"""OtterPi-Core - Gateway-Dienst.

Prueft das Register im Hintergrund und liefert die Seite aus.
Rein lesend: keine Aktionen, kein sudo.

Aufruf:
    python3 gateway.py
    python3 gateway.py --port 8021 --registry /pfad/registry
"""

import argparse
import logging
import subprocess
import sys
import threading
import time
from collections import deque
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "utilities"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checks import check_all
from machine import collect as collect_machine
from render import render
from validate_registry import load_registry

VERSION_FILE = Path(__file__).resolve().parent.parent.parent / "VERSION"


def read_version():
    try:
        return VERSION_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        return "dev"


LOG = logging.getLogger("gateway")

INTERVAL = 30
HISTORY = 100

STATIC = Path(__file__).resolve().parent / "static"
MIME = {
    ".png": "image/png",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
    ".css": "text/css; charset=utf-8",
}

ROUTES = {
    "/": ("gateway", None),
    "/index.html": ("gateway", None),
    "/system": ("system", "overview"),
    "/system/performance": ("system", "performance"),
    "/system/storage": ("system", "storage"),
    "/system/services": ("system", "services"),
    "/system/diagnostics": ("system", "diagnostics"),
}


class State:
    """Register, Pruefergebnisse und Zustandswechsel im Speicher."""

    def __init__(self, registry_dir):
        self.registry_dir = Path(registry_dir)
        self.lock = threading.Lock()
        self.data = None
        self.results = {}
        self.mtime = 0.0
        self.history = deque(maxlen=HISTORY)
        self.version = read_version()
        self.machine = {}
        self.machine_state = {}

    def _registry_mtime(self):
        return max(
            (p.stat().st_mtime for p in self.registry_dir.glob("*.toml")),
            default=0.0,
        )

    def refresh(self):
        mtime = self._registry_mtime()
        with self.lock:
            if self.data is None or mtime != self.mtime:
                self.data, _ = load_registry(self.registry_dir)
                self.mtime = mtime
                LOG.info(
                    "Register geladen (%d Dienste)", len(self.data.get("services", {}))
                )

        results = check_all(self.registry_dir)

        with self.lock:
            thresholds = (self.data or {}).get("thresholds", {})
            # Nur Units des eigenen Knotens - `results` enthaelt nur diese
            units = [
                svc["unit"]
                for name, svc in (self.data or {}).get("services", {}).items()
                if svc.get("unit") and name in results
            ]
        machine = collect_machine(thresholds, self.machine_state, units)

        with self.lock:
            self.machine = machine
            for name, res in results.items():
                old = self.results.get(name, {}).get("state")
                if old and old != res["state"]:
                    self.history.append((time.time(), name, old, res["state"]))
                    LOG.info("%s: %s -> %s", name, old, res["state"])
            self.results = results

    def snapshot(self):
        with self.lock:
            return (
                self.data,
                dict(self.results),
                dict(self.machine),
                list(self.history),
            )


def checker(state, interval):
    while True:
        try:
            state.refresh()
        except Exception:
            LOG.exception("Pruefzyklus fehlgeschlagen")
        time.sleep(interval)


LINES = ("200", "500", "1000")

SPECIAL = {
    "__system__": "System (alle)",
    "__kernel__": "Kernel",
}

SINCE = {
    "1h": "1 hour ago",
    "6h": "6 hours ago",
    "24h": "24 hours ago",
    "3d": "3 days ago",
    "7d": "7 days ago",
    "14d": "14 days ago",
    "30d": "30 days ago",
}


def _option(value, label, current):
    return '<option value="%s"%s>%s</option>' % (
        value,
        " selected" if value == current else "",
        label,
    )


class Handler(BaseHTTPRequestHandler):
    state: State

    def do_GET(self):
        if self.path.startswith("/system/diagnostics/log"):
            self.serve_log()
            return
        route = ROUTES.get(self.path)
        if route is None:
            self.serve_static()
            return
        tier, tab = route
        try:
            data, results, machine, history = self.state.snapshot()
            client_ip = self.headers.get("X-Real-IP") or self.client_address[0]
            html = render(
                registry_dir=self.state.registry_dir,
                results=results,
                data=data,
                version=self.state.version,
                tier=tier,
                tab=tab,
                machine=machine,
                client_ip=client_ip,
                history=history,
            )
        except Exception:
            LOG.exception("Rendern fehlgeschlagen")
            self.send_error(500)
            return

        body = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_HEAD(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()

    def serve_log(self):
        query = parse_qs(urlparse(self.path).query)
        unit = (query.get("unit") or [""])[0]
        since = (query.get("since") or ["1h"])[0]
        priority = (query.get("priority") or ["err"])[0]
        limit = (query.get("lines") or ["200"])[0]

        data, _, machine, _ = self.state.snapshot()
        units = {
            svc.get("unit")
            for svc in (data or {}).get("services", {}).values()
            if svc.get("unit")
        }
        if unit not in units and unit not in SPECIAL:
            self.send_error(400, "Unbekannte Unit")
            return

        if since not in SINCE:
            since = "1h"
        if priority not in ("err", "warning", "info"):
            priority = "err"
        if limit not in LINES:
            limit = "200"

        cmd = ["journalctl"]
        if unit == "__kernel__":
            cmd.append("-k")
        elif unit != "__system__":
            cmd.extend(["-u", unit])
        cmd.extend(
            [
                "-p",
                priority,
                "--since",
                SINCE[since],
                "--no-pager",
                "-o",
                "short-iso",
                "-n",
                limit,
            ]
        )

        lines = 0
        try:
            result = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                timeout=5,
                text=True,
            )
            output = result.stdout or "(keine Zeilen)"
            lines = len(result.stdout.splitlines()) if result.stdout else 0
        except (OSError, subprocess.SubprocessError):
            output = "Log-Abfrage fehlgeschlagen."

        journal_days = (machine or {}).get("journal", {}).get("days")
        info = ""
        if journal_days is not None:
            day_word = "Tag" if journal_days == 1 else "Tage"
            line_word = "Zeile" if lines == 1 else "Zeilen"
            info = (
                "<p class='small'>Journal reicht %d %s zurück · "
                "%d %s angezeigt</p>" % (journal_days, day_word, lines, line_word)
            )

        form = (
            '<form method="get" class="log-form">'
            '<input type="hidden" name="unit" value="%s">'
            '<select name="since">%s</select>'
            '<select name="priority">%s</select>'
            '<select name="lines">%s</select>'
            '<button type="submit" class="btn">Anzeigen</button>'
            "</form>"
            % (
                escape(unit),
                "".join(
                    _option(value, label, since)
                    for value, label in (
                        ("1h", "1 Stunde"),
                        ("6h", "6 Stunden"),
                        ("24h", "24 Stunden"),
                        ("3d", "3 Tage"),
                        ("7d", "7 Tage"),
                        ("14d", "14 Tage"),
                        ("30d", "30 Tage"),
                    )
                ),
                "".join(
                    _option(value, label, priority)
                    for value, label in (
                        ("err", "Fehler"),
                        ("warning", "Warnungen"),
                        ("info", "Info"),
                    )
                ),
                "".join(
                    _option(value, label, limit)
                    for value, label in (
                        ("200", "200 Zeilen"),
                        ("500", "500 Zeilen"),
                        ("1000", "1000 Zeilen"),
                    )
                ),
            )
        )

        body = (
            "<!DOCTYPE html><html lang='de'><head><meta charset='UTF-8'>"
            "<meta name='viewport' content='width=device-width, initial-scale=1'>"
            "<link rel='icon' type='image/svg+xml' href='/favicon.svg'>"
            "<title>Log: %s</title>"
            "<link rel='stylesheet' href='/gateway.css'></head><body>"
            "<div class='container'><h1>Log: %s</h1>"
            "<p><a class='btn' href='/system/diagnostics'>← Zurück</a></p>"
            "%s"
            "%s"
            "<pre class='log-output'>%s</pre></div></body></html>"
            % (escape(unit), escape(unit), form, info, escape(output))
        ).encode("utf-8")

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def serve_static(self):
        name = self.path.split("?", 1)[0].lstrip("/")
        path = (STATIC / name).resolve()
        if STATIC.resolve() not in path.parents or not path.is_file():
            self.send_error(404)
            return
        body = path.read_bytes()
        self.send_response(200)
        self.send_header(
            "Content-Type", MIME.get(path.suffix, "application/octet-stream")
        )
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "public, max-age=3600")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        LOG.debug("%s - %s", self.address_string(), format % args)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8020)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--registry", default=None)
    parser.add_argument("--interval", type=int, default=INTERVAL)
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    registry_dir = (
        Path(args.registry)
        if args.registry
        else (Path(__file__).resolve().parent.parent.parent / "registry")
    )

    state = State(registry_dir)
    state.refresh()

    threading.Thread(target=checker, args=(state, args.interval), daemon=True).start()

    Handler.state = state
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    LOG.info("Gateway auf http://%s:%d/", args.host, args.port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
