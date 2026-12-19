#!/usr/bin/env python3
"""OtterPi-Core - Maschinen-Werte.

Liest /proc und /sys. Keine Subprozesse in dieser Stufe.

Aufruf:
    python3 machine.py
"""

import os
import socket
import subprocess
import time
from datetime import datetime
from pathlib import Path

PROC = Path("/proc")
SYS = Path("/sys")
OS_RELEASE = Path("/etc/os-release")
RUNTIME = Path("/run/otterpi")

MONTHS = (
    "Januar",
    "Februar",
    "März",
    "April",
    "Mai",
    "Juni",
    "Juli",
    "August",
    "September",
    "Oktober",
    "November",
    "Dezember",
)

JOURNAL_TTL = 900  # 15 min
BACKUP_TTL = 43200  # 12 h
CERT_TTL = 86400  # 24 h

# Bekannte, harmlose Kernel-Meldungen. Die Fritzbox liefert beim
# CIFS-Mount einen Link-Count von 0 - kein Datenverlust, aber
# dauerhaft im Log und damit ein Dauerbefund in der Ampel.
KERNEL_IGNORE = ("CIFS: VFS: bogus file nlink value 0",)

BACKUPS = {
    "LoggerPi": (
        "/mnt/otterbox/OtterPi/backups_loggerpi-otterpi",
        "batches_*.sql",
    ),
    "SmartHome": (
        "/mnt/otterbox/OtterPi/backups_otterpi-smarthome",
        "smarthome_*.sql",
    ),
    "Foodster": (
        "/mnt/otterbox/OtterPi/backups_otterpi-foodster",
        "foodster_*.sql",
    ),
}


def _read(path, default=""):
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return default


def _run(cmd, timeout=5):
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


def _status(value, warn, crit):
    if value >= crit:
        return "critical"
    if value >= warn:
        return "warn"
    return "ok"


def _cached(state, key, ttl, fn):
    now = time.monotonic()
    entry = state.get(key)
    if entry and now - entry[0] < ttl:
        return entry[1]
    value = fn()
    state[key] = (now, value)
    return value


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
    if len(values) < 5:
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


def _system():
    hostname = socket.gethostname()

    uptime = None
    raw = _read(PROC / "uptime")
    if raw:
        try:
            seconds = int(float(raw.split()[0]))
            days, rest = divmod(seconds, 86400)
            hours, rest = divmod(rest, 3600)
            minutes = rest // 60
            parts = []
            if days:
                parts.append(f"{days} Tag" + ("" if days == 1 else "e"))
            if hours:
                parts.append(f"{hours} Stunde" + ("" if hours == 1 else "n"))
            if minutes or not parts:
                parts.append(f"{minutes} Minute" + ("" if minutes == 1 else "n"))
            uptime = ", ".join(parts)
        except (ValueError, IndexError):
            pass

    boot = None
    for line in _read(PROC / "stat").splitlines():
        if line.startswith("btime "):
            try:
                stamp = int(line.split()[1])
                dt = datetime.fromtimestamp(stamp)
                boot = "%d. %s %d, %02d:%02d Uhr" % (
                    dt.day,
                    MONTHS[dt.month - 1],
                    dt.year,
                    dt.hour,
                    dt.minute,
                )
            except (ValueError, IndexError):
                pass
            break

    os_name = None
    for line in _read(OS_RELEASE).splitlines():
        if line.startswith("PRETTY_NAME="):
            os_name = line.split("=", 1)[1].strip().strip('"')
            break

    kernel = _read(PROC / "sys/kernel/osrelease") or None
    model = _read(PROC / "device-tree/model").replace("\x00", "") or None
    cores = os.cpu_count()

    ram_gb = None
    for line in _read(PROC / "meminfo").splitlines():
        if line.startswith("MemTotal:"):
            try:
                ram_gb = round(int(line.split()[1]) / 1024 / 1024)
            except (ValueError, IndexError):
                pass
            break

    hardware = None
    if model and cores and ram_gb:
        hardware = f"{model} ({cores} Kerne, {ram_gb} GB RAM)"

    return {
        "hostname": hostname,
        "uptime": uptime,
        "boot": boot,
        "os": os_name,
        "kernel": kernel,
        "model": model,
        "cores": cores,
        "ram_gb": ram_gb,
        "hardware": hardware,
    }


def _hardware():
    rc, out = _run(["vcgencmd", "get_throttled"])
    if rc != 0 or "=" not in out:
        return {
            "available": False,
            "undervoltage": "unknown",
            "freq_limit": "unknown",
            "throttle": "unknown",
            "temp_limit": "unknown",
            "status": "unknown",
        }
    try:
        value = int(out.strip().split("=", 1)[1], 16)
    except ValueError:
        return {
            "available": False,
            "undervoltage": "unknown",
            "freq_limit": "unknown",
            "throttle": "unknown",
            "temp_limit": "unknown",
            "status": "unknown",
        }

    def state(now_bit, occurred_bit):
        if value & now_bit:
            return "critical"
        if value & occurred_bit:
            return "warn"
        return "ok"

    undervoltage = state(0x1, 0x10000)
    freq_limit = state(0x2, 0x20000)
    throttle = state(0x4, 0x40000)
    temp_limit = state(0x8, 0x80000)

    statuses = [undervoltage, freq_limit, throttle, temp_limit]
    if "critical" in statuses:
        status = "critical"
    elif "warn" in statuses:
        status = "warn"
    else:
        status = "ok"

    return {
        "available": True,
        "undervoltage": undervoltage,
        "freq_limit": freq_limit,
        "throttle": throttle,
        "temp_limit": temp_limit,
        "status": status,
    }


def _interface(name):
    if not (SYS / "class/net" / name).exists():
        return "nicht vorhanden"
    if name == "wlan0":
        rc, out = _run(["rfkill", "list", "wlan"])
        if "Soft blocked: yes" in out or "Hard blocked: yes" in out:
            return "blockiert"
    rc, out = _run(["ip", "link", "show", name])
    if "LOWER_UP" in out:
        if name == "eth0":
            carrier = _read(SYS / "class/net" / name / "carrier")
            return "verbunden" if carrier == "1" else "nicht verbunden"
        state = _read(SYS / "class/net" / name / "operstate")
        return "verbunden" if state == "up" else "nicht verbunden"
    if "UP" in out:
        return "nicht verbunden"
    return "deaktiviert"


def _bluetooth():
    rc, out = _run(["rfkill", "list", "bluetooth"])
    if "Soft blocked: yes" in out or "Hard blocked: yes" in out:
        return "blockiert"
    if "Soft blocked: no" in out:
        return "aktiv"
    return "nicht vorhanden"


def _network():
    ipv4 = None
    rc, out = _run(["hostname", "-I"])
    if rc == 0 and out.strip():
        ipv4 = out.split()[0]

    gateway = None
    rc, out = _run(["ip", "route"])
    for line in out.splitlines():
        if line.startswith("default"):
            parts = line.split()
            if len(parts) >= 3:
                gateway = parts[2]
            break

    ipv6 = None
    rc, out = _run(["ip", "-6", "addr", "show", "scope", "global"])
    for line in out.splitlines():
        if "inet6" in line and "fdb" not in line:
            parts = line.split()
            if len(parts) >= 2:
                ipv6 = parts[1].split("/")[0]
            break

    return {
        "ipv4": ipv4,
        "ipv6": ipv6,
        "gateway": gateway,
        "mac": _read(SYS / "class/net/eth0/address") or None,
        "eth0": _interface("eth0"),
        "wlan0": _interface("wlan0"),
        "bluetooth": _bluetooth(),
    }


def _fan():
    import sys

    fan_lib = "/usr/local/lib/otterpi"
    if fan_lib not in sys.path:
        sys.path.insert(0, fan_lib)

    from fan_control import HYSTERESIS, INTERVAL, STEPS

    period = _read(SYS / "class/pwm/pwmchip0/pwm0/period")
    duty = _read(SYS / "class/pwm/pwmchip0/pwm0/duty_cycle")
    pwm = 0
    try:
        if period and int(period) > 0:
            pwm = int(duty) * 100 // int(period)
    except ValueError:
        pwm = 0

    rpm = 0
    raw = _read(RUNTIME / "fan-rpm")
    if raw.isdigit():
        rpm = int(raw)

    return {
        "rpm": rpm,
        "pwm": pwm,
        "curve": [{"temp": t, "pwm": p} for t, p in STEPS],
        "interval": INTERVAL,
        "hysteresis": HYSTERESIS,
        "status": "ok" if rpm > 0 or pwm == 0 else "critical",
    }


def _disk(thresholds):
    size = used = free = percent = None
    rc, out = _run(["df", "-P", "-B1", "/"])
    for line in out.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 5:
            try:
                size = round(int(parts[1]) / 1073741824, 1)
                used = round(int(parts[2]) / 1073741824, 1)
                free = round(int(parts[3]) / 1073741824, 1)
                percent = int(parts[4].rstrip("%"))
            except ValueError:
                pass
            break

    source = fstype = options = None
    rc, out = _run(["findmnt", "-rn", "-o", "SOURCE,FSTYPE,OPTIONS", "/"])
    parts = out.split()
    if len(parts) >= 3:
        source, fstype, options = parts[0], parts[1], parts[2]

    root_device = source
    if source:
        rc, out = _run(["readlink", "-f", source])
        if rc == 0 and out.strip():
            root_device = out.strip()

    mount_mode = "unknown"
    if options:
        flags = options.split(",")
        if "rw" in flags:
            mount_mode = "rw"
        elif "ro" in flags:
            mount_mode = "ro"

    inode_total = inode_used = inode_percent = None
    rc, out = _run(["df", "-i", "/"])
    for line in out.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 5:
            try:
                inode_total = int(parts[1])
                inode_used = int(parts[2])
                inode_percent = int(parts[4].rstrip("%"))
            except ValueError:
                pass
            break

    sd_model = sd_type = sd_date = None
    if root_device:
        rc, out = _run(["lsblk", "-nro", "PKNAME", root_device])
        parent = out.strip()
        if parent:
            sd_path = SYS / "class/block" / parent / "device"
            sd_model = _read(sd_path / "name") or None
            sd_type = _read(sd_path / "type") or None
            sd_date = _read(sd_path / "date") or None

    return {
        "size_gb": size,
        "used_gb": used,
        "free_gb": free,
        "percent": percent,
        "status": (
            _status(percent, thresholds["disk_warn"], thresholds["disk_crit"])
            if percent is not None
            else "unknown"
        ),
        "source": source,
        "fstype": fstype,
        "mount_mode": mount_mode,
        "inode_total": inode_total,
        "inode_used": inode_used,
        "inode_percent": inode_percent,
        "inode_status": (
            _status(
                inode_percent,
                thresholds["inode_warn"],
                thresholds["inode_crit"],
            )
            if inode_percent is not None
            else "unknown"
        ),
        "sd_model": sd_model,
        "sd_type": sd_type,
        "sd_date": sd_date,
    }


def _frequency(state):
    base = SYS / "devices/system/cpu/cpu0/cpufreq"
    current = _read(base / "scaling_cur_freq")
    minimum = _read(base / "scaling_min_freq")
    maximum = _read(base / "cpuinfo_max_freq")
    governor = _read(base / "scaling_governor") or None

    def mhz(raw):
        try:
            return int(raw) // 1000 if raw else None
        except ValueError:
            return None

    current_mhz = mhz(current)
    min_mhz = mhz(minimum)
    max_mhz = mhz(maximum)
    max_ghz = round(max_mhz / 1000, 1) if max_mhz else None

    snapshot = {}
    for cpu in range(os.cpu_count() or 1):
        path = SYS / "devices/system/cpu" / f"cpu{cpu}" / "cpufreq/stats/time_in_state"
        for line in _read(path).splitlines():
            parts = line.split()
            if len(parts) != 2:
                continue
            try:
                freq = int(parts[0])
                ticks = int(parts[1])
            except ValueError:
                continue
            snapshot[freq] = snapshot.get(freq, 0) + ticks

    previous = state.get("frequency")
    state["frequency"] = snapshot
    avg_mhz = None
    if previous and snapshot:
        total = 0
        weighted = 0
        for freq, ticks in snapshot.items():
            delta = ticks - previous.get(freq, 0)
            if delta > 0:
                total += delta
                weighted += freq * delta
        if total > 0:
            avg_mhz = round(weighted / total / 1000)

    return {
        "current_mhz": current_mhz,
        "min_mhz": min_mhz,
        "max_mhz": max_mhz,
        "max_ghz": max_ghz,
        "avg_mhz": avg_mhz,
        "governor": governor,
    }


def _time_sync():
    rc, out = _run(["timedatectl", "show", "-p", "NTPSynchronized"])
    if rc != 0:
        return {"synced": None}
    return {"synced": out.strip().endswith("yes")}


def _failed_units():
    rc, out = _run(["systemctl", "--failed", "--no-legend", "--no-pager"])
    if rc != 0:
        return {"count": None, "units": []}
    units = [line.split()[0] for line in out.splitlines() if line.strip()]
    return {"count": len(units), "units": units}


def _kernel_errors():
    rc, out = _run(["dmesg", "--level=err"])
    if rc != 0:
        return {"count": None, "last": None}
    lines = [
        line
        for line in out.splitlines()
        if line.strip() and not any(pattern in line for pattern in KERNEL_IGNORE)
    ]
    return {"count": len(lines), "last": lines[-1] if lines else None}


def _mmc_errors():
    rc, out = _run(["dmesg"])
    if rc != 0:
        return {"count": None, "last": None}
    lines = [
        line for line in out.splitlines() if "mmc" in line and "error" in line.lower()
    ]
    return {"count": len(lines), "last": lines[-1] if lines else None}


def _diskio(state):
    raw = _read(PROC / "diskstats")
    if not raw:
        return {
            "read_mb": None,
            "write_mb": None,
            "read_rate": None,
            "write_rate": None,
        }
    for line in raw.splitlines():
        parts = line.split()
        if len(parts) >= 14 and parts[2].startswith("mmcblk") and "p" not in parts[2]:
            try:
                read_sectors = int(parts[5])
                write_sectors = int(parts[9])
            except ValueError:
                return {
                    "read_mb": None,
                    "write_mb": None,
                    "read_rate": None,
                    "write_rate": None,
                }
            now = time.monotonic()
            previous = state.get("diskio")
            state["diskio"] = (read_sectors, write_sectors, now)
            read_mb = round(read_sectors * 512 / 1048576, 1)
            write_mb = round(write_sectors * 512 / 1048576, 1)
            read_rate = write_rate = None
            if previous is not None:
                prev_read, prev_write, prev_time = previous
                elapsed = now - prev_time
                if elapsed > 0:
                    read_rate = round(
                        (read_sectors - prev_read) * 512 / elapsed / 1048576, 2
                    )
                    write_rate = round(
                        (write_sectors - prev_write) * 512 / elapsed / 1048576, 2
                    )
            return {
                "read_mb": read_mb,
                "write_mb": write_mb,
                "read_rate": read_rate,
                "write_rate": write_rate,
            }
    return {"read_mb": None, "write_mb": None, "read_rate": None, "write_rate": None}


def _netdev(state):
    raw = _read(PROC / "net/dev")
    if not raw:
        return {"rx_mb": None, "tx_mb": None, "rx_rate": None, "tx_rate": None}
    for line in raw.splitlines()[2:]:
        if ":" not in line:
            continue
        name, _, rest = line.partition(":")
        if name.strip() != "eth0":
            continue
        parts = rest.split()
        if len(parts) >= 9:
            try:
                rx_bytes = int(parts[0])
                tx_bytes = int(parts[8])
            except ValueError:
                return {"rx_mb": None, "tx_mb": None, "rx_rate": None, "tx_rate": None}
            now = time.monotonic()
            previous = state.get("netdev")
            state["netdev"] = (rx_bytes, tx_bytes, now)
            rx_mb = round(rx_bytes / 1048576, 1)
            tx_mb = round(tx_bytes / 1048576, 1)
            rx_rate = tx_rate = None
            if previous is not None:
                prev_rx, prev_tx, prev_time = previous
                elapsed = now - prev_time
                if elapsed > 0:
                    rx_rate = round((rx_bytes - prev_rx) / elapsed / 1024, 1)
                    tx_rate = round((tx_bytes - prev_tx) / elapsed / 1024, 1)
            return {
                "rx_mb": rx_mb,
                "tx_mb": tx_mb,
                "rx_rate": rx_rate,
                "tx_rate": tx_rate,
            }
    return {"rx_mb": None, "tx_mb": None, "rx_rate": None, "tx_rate": None}


def _journal_uncached():
    size_mb = None
    rc, out = _run(["journalctl", "--disk-usage"])
    if rc == 0:
        for token in out.split():
            if token and token[-1] in "KMG":
                try:
                    value = float(token[:-1])
                except ValueError:
                    continue
                unit = token[-1]
                if unit == "G":
                    value *= 1024
                elif unit == "K":
                    value /= 1024
                size_mb = round(value, 1)
                break

    days = None
    rc, out = _run(["journalctl", "--list-boots", "--no-pager"])
    if rc == 0:
        lines = [line for line in out.splitlines() if line.strip()]
        if len(lines) >= 2:
            parts = lines[1].split()
            if len(parts) >= 5:
                try:
                    first = datetime.strptime(" ".join(parts[3:5]), "%Y-%m-%d %H:%M:%S")
                    days = (datetime.now() - first).days
                except ValueError:
                    days = None

    return {"size_mb": size_mb, "days": days}


def _journal(state):
    return _cached(state, "journal", JOURNAL_TTL, _journal_uncached)


def _backups_uncached():
    result = {}
    for name, (path, pattern) in BACKUPS.items():
        rc, out = _run(
            [
                "find",
                path,
                "-maxdepth",
                "1",
                "-name",
                pattern,
                "-printf",
                "%T@ %s %f\n",
            ],
            timeout=5,
        )
        if rc != 0 or not out.strip():
            result[name] = {"file": None, "age_hours": None, "size_mb": None}
            continue
        lines = sorted(
            (line for line in out.splitlines() if line.strip()), reverse=True
        )
        stamp, _, rest = lines[0].partition(" ")
        size, _, filename = rest.partition(" ")
        try:
            age = round((time.time() - float(stamp)) / 3600, 1)
        except ValueError:
            age = None
        try:
            size_mb = round(int(size) / 1048576, 1)
        except ValueError:
            size_mb = None
        result[name] = {"file": filename, "age_hours": age, "size_mb": size_mb}
    return result


def _backups(state):
    return _cached(state, "backups", BACKUP_TTL, _backups_uncached)


def _memory_values(entry):
    def to_mb(value):
        try:
            return round(int(value) / 1048576, 1)
        except (TypeError, ValueError):
            return None

    return {
        "current_mb": to_mb(entry.get("MemoryCurrent")),
        "peak_mb": to_mb(entry.get("MemoryPeak")),
        "swap_mb": to_mb(entry.get("MemorySwapCurrent")),
    }


def _blocks(out):
    """Zerlegt `systemctl show` in Blöcke - eine Leerzeile trennt.

    Die Reihenfolge der Properties hängt vom Aufruf ab: Bei
    `-p Id -p MemoryCurrent` steht `Id` am Ende, bei
    `-p Id -p ActiveEnterTimestamp` am Anfang. Die Leerzeile ist
    die einzige verlässliche Grenze.
    """
    blocks = []
    current = {}
    for line in out.splitlines():
        if not line.strip():
            if current:
                blocks.append(current)
                current = {}
            continue
        if "=" not in line:
            continue
        key, _, value = line.partition("=")
        current[key] = value
    if current:
        blocks.append(current)
    return blocks


def service_memory(units):
    if not units:
        return {}
    rc, out = _run(
        [
            "systemctl",
            "show",
            "-p",
            "Id",
            "-p",
            "MemoryCurrent",
            "-p",
            "MemoryPeak",
            "-p",
            "MemorySwapCurrent",
        ]
        + list(units),
        timeout=10,
    )
    if rc != 0:
        return {}
    result = {}
    for block in _blocks(out):
        unit = block.get("Id")
        if unit:
            result[unit] = _memory_values(block)
    return result


def _desktop_memory():
    rc, out = _run(
        [
            "systemctl",
            "show",
            "-p",
            "MemoryCurrent",
            "-p",
            "MemoryPeak",
            "user.slice",
        ]
    )
    if rc != 0:
        return {"current_mb": None, "peak_mb": None}
    values = {}
    for line in out.splitlines():
        if "=" in line:
            key, _, value = line.partition("=")
            values[key] = value
    return _memory_values(values)


def _uptime_value(entry):
    since = entry.get("ActiveEnterTimestamp") or None
    stamp = entry.get("ActiveEnterTimestampMonotonic", "")
    if not stamp or stamp == "0":
        return {"since": since, "hours": None}
    try:
        entered = int(stamp) / 1000000
    except ValueError:
        return {"since": since, "hours": None}
    try:
        uptime = float(_read(PROC / "uptime").split()[0])
    except (ValueError, IndexError):
        return {"since": since, "hours": None}
    return {"since": since, "hours": round((uptime - entered) / 3600, 1)}


def service_uptime(units):
    if not units:
        return {}
    rc, out = _run(
        [
            "systemctl",
            "show",
            "-p",
            "Id",
            "-p",
            "ActiveEnterTimestamp",
            "-p",
            "ActiveEnterTimestampMonotonic",
        ]
        + list(units),
        timeout=10,
    )
    if rc != 0:
        return {}
    result = {}
    for block in _blocks(out):
        unit = block.get("Id")
        if unit:
            result[unit] = _uptime_value(block)
    return result


def collect(thresholds, state=None, units=None):
    state = state if state is not None else {}
    result = {
        "temperature": _temperature(thresholds),
        "load": _load(thresholds),
        "cpu": _cpu(thresholds, state),
        "ram": _ram(thresholds),
        "swap": _swap(thresholds),
        "system": _system(),
        "hardware": _hardware(),
        "network": _network(),
        "fan": _fan(),
        "disk": _disk(thresholds),
        "frequency": _frequency(state),
        "time_sync": _time_sync(),
        "failed_units": _failed_units(),
        "kernel_errors": _kernel_errors(),
        "mmc_errors": _mmc_errors(),
        "diskio": _diskio(state),
        "netdev": _netdev(state),
        "journal": _journal(state),
        "backups": _backups(state),
        "desktop_memory": _desktop_memory(),
    }
    if units:
        result["service_memory"] = service_memory(units)
        result["service_uptime"] = service_uptime(units)
    return result


if __name__ == "__main__":
    import json
    import sys
    import time

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "utilities"))
    from validate_registry import load_registry

    registry = Path(__file__).resolve().parent.parent.parent / "registry"
    data, _ = load_registry(registry)
    units = [
        svc["unit"] for svc in data.get("services", {}).values() if svc.get("unit")
    ]
    state = {}
    collect(data["thresholds"], state, units)
    time.sleep(1)
    print(
        json.dumps(
            collect(data["thresholds"], state, units), indent=2, ensure_ascii=False
        )
    )
