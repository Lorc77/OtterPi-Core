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


def _cpu(thresholds, state):
    raw = _read(PROC / "stat")
    if not raw:
        return {"percent": None, "status": "unknown"}
    parts = raw.splitlines()[0].split()
    if not parts or parts[0] != "cpu":
        return {"percent": None, "status": "unknown"}
    try:
        values = [int(x) for x in parts[1:9]]
    except ValueError:
        return {"percent": None, "status": "unknown"}
    total = sum(values)
    idle = values[3] + values[4]
    previous = state.get("stat")
    state["stat"] = (total, idle)
    if previous is None:
        return {"percent": None, "status": "unknown"}
    prev_total, prev_idle = previous
    delta_total = total - prev_total
    delta_idle = idle - prev_idle
    if delta_total <= 0:
        return {"percent": None, "status": "unknown"}
    percent = (delta_total - delta_idle) / delta_total * 100
    return {
        "percent": round(percent, 1),
        "status": _status(percent, thresholds["cpu_warn"], thresholds["cpu_crit"]),
    }


def _ram(thresholds):
    raw = _read(PROC / "meminfo")
    if not raw:
        return {
            "total_mb": None,
            "used_mb": None,
            "available_mb": None,
            "percent": None,
            "status": "unknown",
        }
    values = {}
    for line in raw.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0].endswith(":"):
            try:
                values[parts[0][:-1]] = int(parts[1])
            except ValueError:
                continue
    total = values.get("MemTotal")
    available = values.get("MemAvailable")
    if not total or available is None:
        return {
            "total_mb": None,
            "used_mb": None,
            "available_mb": None,
            "percent": None,
            "status": "unknown",
        }
    used = total - available
    percent = used * 100 / total
    return {
        "total_mb": total // 1024,
        "used_mb": used // 1024,
        "available_mb": available // 1024,
        "percent": round(percent, 1),
        "status": _status(percent, thresholds["ram_warn"], thresholds["ram_crit"]),
    }


def _swap(thresholds):
    raw = _read(PROC / "meminfo")
    if not raw:
        return {
            "total_mb": None,
            "used_mb": None,
            "available_mb": None,
            "percent": None,
            "device": None,
            "type": None,
            "state": None,
            "status": "unknown",
        }
    values = {}
    for line in raw.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0].endswith(":"):
            try:
                values[parts[0][:-1]] = int(parts[1])
            except ValueError:
                continue
    total = values.get("SwapTotal", 0)
    free = values.get("SwapFree", 0)
    used = total - free
    percent = used * 100 / total if total else 0

    device, kind, state = "nicht verfügbar", "unbekannt", "inaktiv"
    for line in _read(PROC / "swaps").splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2:
            device = parts[0]
            kind = parts[1]
            state = "aktiv"
            if device.startswith("/dev/zram"):
                kind = "zram"
            break

    return {
        "total_mb": total // 1024,
        "used_mb": used // 1024,
        "available_mb": free // 1024,
        "percent": round(percent, 1),
        "device": device,
        "type": kind,
        "state": state,
        "status": _status(percent, thresholds["swap_warn"], thresholds["swap_crit"]),
    }


def collect(thresholds, state=None):
    state = state if state is not None else {}
    return {
        "temperature": _temperature(thresholds),
        "load": _load(thresholds),
        "cpu": _cpu(thresholds, state),
        "ram": _ram(thresholds),
        "swap": _swap(thresholds),
    }


if __name__ == "__main__":
    import json
    import sys
    import time

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "utilities"))
    from validate_registry import load_registry

    registry = Path(__file__).resolve().parent.parent.parent / "registry"
    data, _ = load_registry(registry)
    state = {}
    collect(data["thresholds"], state)
    time.sleep(1)
    print(json.dumps(collect(data["thresholds"], state), indent=2, ensure_ascii=False))
