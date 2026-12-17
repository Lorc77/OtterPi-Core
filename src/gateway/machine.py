#!/usr/bin/env python3
"""OtterPi-Core - Maschinen-Werte.

Liest /proc und /sys. Keine Subprozesse in dieser Stufe.

Aufruf:
    python3 machine.py
"""

import os
from pathlib import Path

PROC = Path("/proc")
SYS = Path("/sys")


def _read(path, default=""):
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return default


def _status(value, warn, crit):
    if value >= crit:
        return "critical"
    if value >= warn:
        return "warn"
    return "ok"


def _temperature(thresholds):
    raw = _read(SYS / "class/thermal/thermal_zone0/temp")
    if not raw:
        return {"value": None, "status": "unknown"}
    try:
        value = int(raw) / 1000
    except ValueError:
        return {"value": None, "status": "unknown"}
    return {
        "value": round(value, 1),
        "status": _status(value, thresholds["temp_warn"], thresholds["temp_crit"]),
    }


def _load(thresholds):
    raw = _read(PROC / "loadavg")
    if not raw:
        return {"1": None, "5": None, "15": None, "status": "unknown"}
    parts = raw.split()
    try:
        load1, load5, load15 = float(parts[0]), float(parts[1]), float(parts[2])
    except (IndexError, ValueError):
        return {"1": None, "5": None, "15": None, "status": "unknown"}
    cores = os.cpu_count() or 1
    percent = min(load1 / cores * 100, 100)
    return {
        "1": load1,
        "5": load5,
        "15": load15,
        "percent": round(percent, 1),
        "status": _status(percent, thresholds["load_warn"], thresholds["load_crit"]),
    }


def collect(thresholds):
    return {
        "temperature": _temperature(thresholds),
        "load": _load(thresholds),
    }


if __name__ == "__main__":
    import json
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "utilities"))
    from validate_registry import load_registry

    registry = Path(__file__).resolve().parent.parent.parent / "registry"
    data, _ = load_registry(registry)
    print(json.dumps(collect(data["thresholds"]), indent=2, ensure_ascii=False))
