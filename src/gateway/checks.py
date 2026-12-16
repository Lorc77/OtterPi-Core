#!/usr/bin/env python3
"""OtterPi-Core - Check-Engine.

Liest das Register und prueft jeden Dienst generisch.

Aufruf:
    python3 checks.py            # Tabelle auf stdout
    python3 checks.py --json     # JSON auf stdout
"""

import json
import os
import sqlite3
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "utilities"))
from validate_registry import load_registry

TIMEOUT = 5
HARD = ("unit", "timer", "port", "http")


def run(cmd, timeout=TIMEOUT):
    try:
        p = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=timeout,
            text=True,
        )
        return p.returncode, p.stdout
    except (OSError, subprocess.SubprocessError):
        return 127, ""


def lines(text):
    return [line for line in text.splitlines() if line.strip()]


def parse_age(s):
    units = {"s": 1, "m": 60, "h": 3600, "d": 86400}
    return int(s[:-1]) * units[s[-1]]


def check_unit(svc):
    unit = svc.get("unit")
    if not unit:
        return None
    rc, out = run(["systemctl", "is-active", unit])
    state = out.strip()
    return {"ok": state == "active", "state": state}


def check_result(svc):
    unit = svc.get("unit")
    if not unit:
        return None
    rc, out = run(["systemctl", "show", "-p", "Result", "--value", unit])
    result = out.strip()
    return {"ok": result == "success", "result": result}


def check_timer(svc):
    timer = svc.get("timer")
    if not timer:
        return None
    rc, out = run(["systemctl", "is-active", timer])
    state = out.strip()
    return {"ok": state == "active", "state": state}


def check_port(svc):
    port = svc.get("port")
    if not port:
        return None
    rc, out = run(["ss", "-ltnH"])
    for line in lines(out):
        parts = line.split()
        if len(parts) >= 4 and parts[3].endswith(":" + str(port)):
            return {"ok": True, "local": parts[3]}
    return {"ok": False}


def bind_matches(bind, local):
    """Passt die erwartete Bind-Adresse zur tatsaechlichen?

    `ss` zeigt `*` fuer alle Interfaces, `0.0.0.0` fuer IPv4-alle
    und `[::]` fuer IPv6-alle. Ein Dienst, der auf 0.0.0.0 bindet,
    darf also als `*` erscheinen.
    """
    addr = local.rsplit(":", 1)[0]
    if bind == addr:
        return True
    if bind == "0.0.0.0" and addr in ("*", "0.0.0.0", "[::]"):
        return True
    return False


def check_bind(svc):
    port = svc.get("port")
    bind = svc.get("bind")
    if not port or not bind:
        return None
    rc, out = run(["ss", "-ltnH"])
    found = [
        line.split()[3]
        for line in lines(out)
        if len(line.split()) >= 4 and line.split()[3].endswith(":" + str(port))
    ]
    if not found:
        return None  # check_port meldet das Fehlen bereits
    if any(bind_matches(bind, local) for local in found):
        return {"ok": True, "local": found[0]}
    return {"ok": False, "local": found[0], "expected": bind}


def check_http(svc):
    url = svc.get("health_url")
    if not url:
        return None
    rc, out = run(
        [
            "curl",
            "-fsS",
            "-o",
            "/dev/null",
            "-w",
            "%{http_code}",
            "--max-time",
            "2",
            url,
        ]
    )
    return {"ok": rc == 0, "code": out.strip()}


def check_heartbeat(svc):
    kind = svc.get("heartbeat")
    target = svc.get("heartbeat_target")
    max_age = svc.get("max_age")
    if not kind or not target or not max_age:
        return None
    limit = parse_age(max_age)

    if kind in ("file_age", "log_age"):
        try:
            age = time.time() - os.path.getmtime(target)
        except OSError:
            return {"ok": False, "reason": "fehlt"}
        return {"ok": age <= limit, "age": int(age)}

    if kind == "sqlite_max":
        path, _, rest = target.partition(":")
        table, _, column = rest.partition(":")
        if not table or not column:
            return {"ok": False, "reason": "target braucht path:table:column"}
        try:
            con = sqlite3.connect("file:" + path + "?mode=ro", uri=True)
            row = con.execute("SELECT MAX(" + column + ") FROM " + table).fetchone()
            con.close()
        except sqlite3.Error as exc:
            return {"ok": False, "reason": str(exc)}
        if not row or row[0] is None:
            return {"ok": False, "reason": "leer"}
        value = row[0]
        try:
            ts = float(value)
        except (TypeError, ValueError):
            try:
                ts = datetime.fromisoformat(str(value)).timestamp()
            except ValueError:
                return {"ok": False, "reason": "Zeitstempel nicht lesbar"}
        age = time.time() - ts
        return {"ok": age <= limit, "age": int(age)}

    return {"ok": False, "reason": "unbekannter Typ: " + kind}


_JOURNAL_CACHE = {}
JOURNAL_TTL = 300


def check_journal(svc):
    unit = svc.get("unit")
    if not unit:
        return None
    now = time.time()
    cached = _JOURNAL_CACHE.get(unit)
    if cached and now - cached[0] < JOURNAL_TTL:
        return cached[1]
    rc, out = run(
        ["journalctl", "-u", unit, "-p", "err", "-b", "--no-pager", "-o", "cat"]
    )
    ignore = svc.get("journal_ignore", [])
    errors = [line for line in lines(out) if not any(p in line for p in ignore)]
    result = {"ok": len(errors) == 0, "errors": len(errors)}
    _JOURNAL_CACHE[unit] = (now, result)
    return result


def evaluate(svc):
    checks = {}
    unit_check = check_result if svc.get("kind") == "job" else check_unit
    for name, fn in (
        ("unit", unit_check),
        ("timer", check_timer),
        ("port", check_port),
        ("bind", check_bind),
        ("http", check_http),
        ("heartbeat", check_heartbeat),
        ("journal", check_journal),
    ):
        result = fn(svc)
        if result is not None:
            checks[name] = result

    if not checks:
        return {"state": "grey", "checks": {}}

    if any(not c["ok"] for c in checks.values()):
        if any(not checks[k]["ok"] for k in HARD if k in checks):
            return {"state": "red", "checks": checks}
        return {"state": "yellow", "checks": checks}

    return {"state": "green", "checks": checks}


def local_node(data):
    hostname = run(["hostname"])[1].strip()
    for name, node in data.get("nodes", {}).items():
        if node.get("host") == hostname:
            return name
    return None


def check_all(registry_dir):
    data, _ = load_registry(Path(registry_dir))
    node = local_node(data)
    services = {
        k: v for k, v in data.get("services", {}).items() if v.get("node") == node
    }
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = dict(
            zip(services.keys(), pool.map(evaluate, services.values()), strict=False)
        )
    return results


def main():
    registry_dir = Path(__file__).resolve().parent.parent.parent / "registry"
    results = check_all(registry_dir)

    if "--json" in sys.argv:
        print(json.dumps(results, indent=2, ensure_ascii=False))
        return 0

    symbols = {"green": "gruen ", "yellow": "gelb  ", "red": "rot   ", "grey": "grau  "}
    for name, res in sorted(results.items()):
        print("%-24s %s" % (name, symbols.get(res["state"], res["state"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
