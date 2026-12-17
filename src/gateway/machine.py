#!/usr/bin/env python3
"""OtterPi-Core - Maschinen-Werte.

Liest /proc und /sys. Keine Subprozesse in dieser Stufe.

Aufruf:
    python3 machine.py
"""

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


def collect(thresholds):
    return {
        "temperature": _temperature(thresholds),
    }


if __name__ == "__main__":
    import json

    print(
        json.dumps(
            collect(
                {
                    "temp_warn": 65,
                    "temp_crit": 80,
                }
            ),
            indent=2,
            ensure_ascii=False,
        )
    )
