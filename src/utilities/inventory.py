#!/usr/bin/env python3
"""OtterPi-Inventur - read-only Bestandsaufnahme eines Knotens.

Aufruf:
    sudo python3 inventory.py /home/BENUTZER/inventory-HOST.json

Schreibt genau eine Datei (JSON). Aendert sonst nichts am System.
Kompatibel mit Python 3.9 (keine neueren Sprachfeatures).
"""

import json
import os
import re
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

TIMEOUT = 15
SKIP_DIRS = {"node_modules", ".git", "__pycache__", "venv", ".venv", "site-packages"}


def run(cmd, timeout=TIMEOUT):
    """Kommando ausfuehren, (rc, stdout) zurueckgeben. Nie eine Exception."""
    try:
        p = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=timeout,
            universal_newlines=True,
        )
        return p.returncode, p.stdout
    except (OSError, subprocess.SubprocessError):
        return 127, ""


def read(path, limit=200000):
    try:
        with open(str(path), "r", errors="replace") as f:
            return f.read(limit)
    except OSError:
        return ""


def lines(text):
    return [line for line in text.splitlines() if line.strip()]


SECRET_RE = re.compile(
    r"(token|key|password|passwd|secret)=([^&\s\"']+)", re.IGNORECASE
)


def redact(text):
    """Secrets in Kommandozeilen unkenntlich machen."""
    return SECRET_RE.sub(r"\1=REDACTED", text)


def walk_depth(base, max_depth=3):
    """os.walk mit Tiefenbegrenzung und ohne node_modules/.git."""
    b = Path(base)
    if not b.is_dir():
        return
    base_depth = len(b.parts)
    for root, dirs, files in os.walk(str(b)):
        depth = len(Path(root).parts) - base_depth
        if depth >= max_depth:
            dirs[:] = []
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        yield Path(root), dirs, files


def uid_names():
    """UID -> Benutzername aus /etc/passwd (pwd-Modul gibt es nur auf Unix)."""
    m = {}
    for line in lines(read("/etc/passwd")):
        parts = line.split(":")
        if len(parts) >= 3:
            try:
                m[int(parts[2])] = parts[0]
            except ValueError:
                pass
    return m


def collect_system():
    info = {}
    info["hostname"] = run(["hostname"])[1].strip()
    info["kernel"] = run(["uname", "-r"])[1].strip()
    info["arch"] = run(["uname", "-m"])[1].strip()
    info["uptime"] = run(["uptime", "-p"])[1].strip()
    info["model"] = (
        read("/proc/device-tree/model").replace("\x00", "").strip()
        or read("/sys/firmware/devicetree/base/model").replace("\x00", "").strip()
    )
    osr = {}
    for line in lines(read("/etc/os-release")):
        if "=" in line:
            k, v = line.split("=", 1)
            osr[k] = v.strip().strip('"')
    info["os_release"] = osr
    mem = {}
    for line in lines(read("/proc/meminfo")):
        if ":" in line:
            k, v = line.split(":", 1)
            mem[k] = v.strip()
    info["mem_total"] = mem.get("MemTotal")
    info["mem_available"] = mem.get("MemAvailable")
    info["swap_total"] = mem.get("SwapTotal")
    info["journal_disk_usage"] = run(["journalctl", "--disk-usage"])[1].strip()
    return info


def collect_units():
    rc, out = run(
        [
            "systemctl",
            "list-units",
            "--type=service",
            "--state=running",
            "--no-legend",
            "--no-pager",
            "--plain",
        ]
    )
    units = []
    for line in lines(out):
        parts = line.split(None, 4)
        if len(parts) < 5:
            continue
        units.append(
            {
                "unit": parts[0],
                "active": parts[2],
                "sub": parts[3],
                "description": parts[4],
            }
        )
    rc, out = run(
        ["systemctl", "list-unit-files", "--type=service", "--no-legend", "--no-pager"]
    )
    state = {}
    for line in lines(out):
        parts = line.split()
        if len(parts) >= 2:
            state[parts[0]] = parts[1]
    for u in units:
        u["enabled"] = state.get(u["unit"], "?")
    return units


def unit_summary(text):
    out = {}
    for key in (
        "Description",
        "ExecStart",
        "WorkingDirectory",
        "EnvironmentFile",
        "User",
        "Group",
    ):
        m = re.search(r"^" + key + r"\s*=\s*(.+)$", text, re.MULTILINE)
        if m:
            out[key.lower()] = m.group(1).strip()
    return out


def collect_custom_units():
    d = Path("/etc/systemd/system")
    result = []
    if d.is_dir():
        for p in sorted(d.glob("*.service")):
            result.append({"unit": p.name, "summary": unit_summary(read(str(p)))})
    return result


def collect_ports():
    rc, out = run(["ss", "-tulpn"])
    ports = []
    for line in lines(out):
        if line.startswith("Netid"):
            continue
        parts = line.split()
        if len(parts) < 5:
            continue
        ports.append(
            {
                "proto": parts[0],
                "local": parts[4],
                "process": parts[6] if len(parts) > 6 else "",
            }
        )
    return ports


def collect_nginx():
    result = {"available": [], "enabled": [], "vhosts": []}
    avail = Path("/etc/nginx/sites-available")
    if avail.is_dir():
        result["available"] = sorted(p.name for p in avail.iterdir() if p.is_file())
    en = Path("/etc/nginx/sites-enabled")
    if en.is_dir():
        result["enabled"] = sorted(p.name for p in en.iterdir())
        for p in sorted(en.glob("*")):
            text = read(str(p))
            names = re.findall(r"server_name\s+([^;]+);", text)
            listens = re.findall(r"listen\s+([^;]+);", text)
            proxies = re.findall(r"proxy_pass\s+([^;]+);", text)
            result["vhosts"].append(
                {
                    "file": p.name,
                    "server_names": [n.strip() for g in names for n in g.split()],
                    "listen": [line.strip() for line in listens],
                    "proxy_pass": [x.strip() for x in proxies],
                }
            )
    return result


def collect_paths():
    names = uid_names()
    result = {}
    for base in ("/opt", "/etc", "/var/lib", "/srv", "/usr/local/sbin"):
        b = Path(base)
        if not b.is_dir():
            continue
        entries = []
        for p in sorted(b.iterdir()):
            if p.name.startswith("."):
                continue
            if base == "/etc" and not p.is_dir():
                continue
            try:
                st = p.stat()
            except OSError:
                continue
            entries.append(
                {
                    "name": p.name,
                    "type": "dir" if p.is_dir() else "file",
                    "owner": names.get(st.st_uid, str(st.st_uid)),
                    "size": st.st_size,
                }
            )
        result[base] = entries
    return result


def collect_versions():
    found = []
    for base in ("/opt", "/srv", "/usr/local"):
        for root, _dirs, files in walk_depth(base, 3):
            for name in ("VERSION", "pyproject.toml", "package.json"):
                if name in files:
                    p = root / name
                    found.append({"path": str(p), "value": read(str(p), 400).strip()})
    return found


def collect_databases():
    dbs = []
    for base in ("/var/lib", "/opt", "/srv", "/home"):
        for root, _dirs, files in walk_depth(base, 4):
            for f in files:
                if f.endswith((".sqlite3", ".sqlite", ".db")):
                    p = Path(root) / f
                    try:
                        st = p.stat()
                    except OSError:
                        continue
                    dbs.append(
                        {
                            "path": str(p),
                            "size": st.st_size,
                            "wal": Path(str(p) + "-wal").exists(),
                            "shm": Path(str(p) + "-shm").exists(),
                        }
                    )
    return dbs


def collect_timers():
    rc, out = run(["systemctl", "list-timers", "--all", "--no-legend", "--no-pager"])
    return [line.strip() for line in lines(out)]


def collect_cron():
    """Crontabs und Cron-Verzeichnisse. systemd-Timer stehen separat."""
    result = {"user": [], "root": [], "files": []}
    user = os.environ.get("SUDO_USER") or os.environ.get("USER") or "root"
    for label, who in (("user", user), ("root", "root")):
        rc, out = run(["crontab", "-l", "-u", who])
        result[label] = [
            redact(line) for line in lines(out) if not line.strip().startswith("#")
        ]
    if Path("/etc/crontab").exists():
        result["files"].append(
            {
                "file": "/etc/crontab",
                "content": [
                    redact(line)
                    for line in lines(read("/etc/crontab"))
                    if not line.strip().startswith("#")
                ],
            }
        )
    d = Path("/etc/cron.d")
    if d.is_dir():
        for f in sorted(d.iterdir()):
            if f.is_file():
                result["files"].append(
                    {
                        "file": str(f),
                        "content": [
                            redact(line)
                            for line in lines(read(str(f)))
                            if not line.strip().startswith("#")
                        ],
                    }
                )
    for sub in ("hourly", "daily", "weekly", "monthly"):
        d = Path("/etc/cron." + sub)
        if d.is_dir():
            result["files"].append(
                {
                    "file": str(d),
                    "content": sorted(p.name for p in d.iterdir() if p.is_file()),
                }
            )
    return result


DOMAIN_TYPES = {
    0: "whitelist",
    1: "blacklist",
    2: "regex_whitelist",
    3: "regex_blacklist",
}


def collect_pihole():
    """Pi-hole-Blocklisten, eigene Regeln und lokale DNS-Einträge."""
    db = "/etc/pihole/gravity.db"
    if not Path(db).exists():
        return None
    result = {
        "database": db,
        "adlists": [],
        "domainlist": [],
        "gravity_count": None,
        "local_dns": [],
    }
    try:
        con = sqlite3.connect("file:" + db + "?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        cur = con.cursor()
        for row in cur.execute(
            "SELECT id, address, enabled, comment FROM adlist ORDER BY id"
        ):
            result["adlists"].append(
                {
                    "id": row["id"],
                    "address": row["address"],
                    "enabled": bool(row["enabled"]),
                    "comment": row["comment"],
                }
            )
        for row in cur.execute(
            "SELECT type, domain, enabled, comment "
            "FROM domainlist ORDER BY type, domain"
        ):
            result["domainlist"].append(
                {
                    "type": DOMAIN_TYPES.get(row["type"], str(row["type"])),
                    "domain": row["domain"],
                    "enabled": bool(row["enabled"]),
                    "comment": row["comment"],
                }
            )
        try:
            result["gravity_count"] = cur.execute(
                "SELECT COUNT(*) FROM gravity"
            ).fetchone()[0]
        except sqlite3.Error:
            pass
        con.close()
    except sqlite3.Error as exc:
        result["error"] = str(exc)
    hosts = "/etc/pihole/hosts/custom.list"
    if Path(hosts).exists():
        for line in lines(read(hosts)):
            parts = line.split()
            if len(parts) >= 2 and not line.strip().startswith("#"):
                result["local_dns"].append({"ip": parts[0], "host": parts[1]})
    return result


def collect_repos():
    result = []
    if Path("/etc/apt/sources.list").exists():
        result.append(
            {"file": "/etc/apt/sources.list", "content": read("/etc/apt/sources.list")}
        )
    d = Path("/etc/apt/sources.list.d")
    if d.is_dir():
        for f in sorted(d.iterdir()):
            if f.suffix in (".list", ".sources"):
                result.append({"file": str(f), "content": read(str(f))})
    return result


def collect_network():
    return lines(run(["ip", "-brief", "addr"])[1])


def collect_disk():
    return lines(run(["df", "-h"])[1])


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else None
    data = {
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "collected_by": os.environ.get("SUDO_USER") or os.environ.get("USER") or "?",
        "system": collect_system(),
        "network": collect_network(),
        "disk": collect_disk(),
        "units": collect_units(),
        "custom_units": collect_custom_units(),
        "ports": collect_ports(),
        "nginx": collect_nginx(),
        "paths": collect_paths(),
        "versions": collect_versions(),
        "databases": collect_databases(),
        "timers": collect_timers(),
        "cron": collect_cron(),
        "pihole": collect_pihole(),
        "repos": collect_repos(),
        "manual_packages": sorted(lines(run(["apt-mark", "showmanual"])[1])),
        "failed_units": lines(
            run(["systemctl", "--failed", "--no-legend", "--no-pager", "--plain"])[1]
        ),
    }
    text = json.dumps(data, indent=2, ensure_ascii=False)
    if out_path:
        with open(out_path, "w") as f:
            f.write(text + "\n")
        uid = os.environ.get("SUDO_UID")
        gid = os.environ.get("SUDO_GID")
        chown = getattr(os, "chown", None)
        if uid and gid and chown is not None:
            try:
                chown(out_path, int(uid), int(gid))
            except OSError:
                pass
        print("geschrieben: " + out_path)
    else:
        print(text)


if __name__ == "__main__":
    main()
