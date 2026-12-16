#!/usr/bin/env python3
"""Validiert das OtterPi-Core-Register.

Liest registry/*.toml, prueft Pflichtfelder, erlaubte Werte und
Querverweise. Gibt einen Bericht aus und endet mit Exit-Code 1,
wenn Fehler gefunden wurden.

Aufruf (aus dem Repo-Wurzelverzeichnis):
    python3 src/utilities/validate_registry.py
    python3 src/utilities/validate_registry.py pfad/zum/registry
"""

import sys
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:
    raise SystemExit("Python 3.11 oder neuer erforderlich (tomllib).") from None

KINDS = {"app", "platform", "job", "link"}
ACCESS = {"public", "lan", "vpn", "meshcentral"}
TIERS = {"gateway", "system"}
EXTERNAL = "extern"
SCHEMA = "otterpi-core/1"

GROUP_KEYS = {"title", "order", "tier"}

NODE_REQUIRED = ("role", "host", "os")
DEVICE_REQUIRED = ("node", "type", "connection")
SERVICE_REQUIRED = ("name", "group", "kind", "node")

NODE_KEYS = {
    "role",
    "host",
    "hw",
    "arch",
    "ram_mb",
    "swap",
    "os",
    "kernel",
    "ip_lan",
    "ip_v6",
    "access",
    "critical",
    "cooling",
    "notes",
    "system",
}

DEVICE_KEYS = {
    "node",
    "type",
    "model",
    "connection",
    "address",
    "params",
    "role",
    "interval",
    "stale_after",
    "security",
    "critical",
    "docs",
    "notes",
    "provider",
}

SERVICE_KEYS = {
    "name",
    "icon",
    "subtitle",
    "group",
    "kind",
    "access",
    "node",
    "buttons",
    "planned",
    "unit",
    "timer",
    "port",
    "bind",
    "health_url",
    "version_file",
    "heartbeat",
    "heartbeat_target",
    "max_age",
    "journal_ignore",
    "vhosts",
    "repo",
    "path",
    "config",
    "data",
    "backup",
    "target",
    "schedule",
    "script",
    "state",
    "depends_on",
    "critical",
    "notes",
    "docs",
}


def load_registry(base):
    files = sorted(base.glob("*.toml"))
    if not files:
        raise SystemExit("Keine TOML-Dateien in " + str(base))

    data = {}
    for path in files:
        with path.open("rb") as handle:
            part = tomllib.load(handle)
        for key, value in part.items():
            if key in data:
                raise SystemExit(
                    "Abschnitt '" + key + "' doppelt definiert (" + path.name + ")"
                )
            data[key] = value
    return data, files


def check_required(kind, name, entry, required, errors):
    for field in required:
        if field not in entry:
            errors.append(kind + "." + name + ": Pflichtfeld '" + field + "' fehlt")


def check_unknown(kind, name, entry, allowed, warnings):
    for field in entry:
        if field not in allowed:
            warnings.append(kind + "." + name + ": unbekanntes Feld '" + field + "'")


def main():
    base = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("registry")
    data, files = load_registry(base)

    errors = []
    warnings = []

    meta = data.get("meta", {})
    groups = data.get("groups", {})
    nodes = data.get("nodes", {})
    devices = data.get("devices", {})
    services = data.get("services", {})

    if meta.get("schema") != SCHEMA:
        errors.append("meta.schema muss '" + SCHEMA + "' sein")

    for name, group in groups.items():
        check_unknown("groups", name, group, GROUP_KEYS, warnings)
        if group.get("tier") not in TIERS:
            errors.append("groups." + name + ": tier muss 'gateway' oder 'system' sein")

    for name, node in nodes.items():
        check_required("nodes", name, node, NODE_REQUIRED, errors)
        check_unknown("nodes", name, node, NODE_KEYS, warnings)

    for name, dev in devices.items():
        check_required("devices", name, dev, DEVICE_REQUIRED, errors)
        check_unknown("devices", name, dev, DEVICE_KEYS, warnings)
        target = dev.get("node")
        if target and target != EXTERNAL and target not in nodes:
            errors.append("devices." + name + ": unbekannter Knoten '" + target + "'")

    for name, svc in services.items():
        check_required("services", name, svc, SERVICE_REQUIRED, errors)
        check_unknown("services", name, svc, SERVICE_KEYS, warnings)

        group = svc.get("group")
        if group and group not in groups:
            errors.append("services." + name + ": unbekannte Gruppe '" + group + "'")

        kind = svc.get("kind")
        if kind and kind not in KINDS:
            errors.append("services." + name + ": unbekannter kind '" + kind + "'")

        access = svc.get("access")
        if access and access not in ACCESS:
            errors.append("services." + name + ": unbekannter access '" + access + "'")

        target = svc.get("node")
        if target and target != EXTERNAL and target not in nodes:
            errors.append("services." + name + ": unbekannter Knoten '" + target + "'")

        for dep in svc.get("depends_on", []):
            if dep not in services:
                errors.append(
                    "services." + name + ": depends_on '" + dep + "' existiert nicht"
                )

        if kind == "app" and "unit" not in svc:
            warnings.append("services." + name + ": kind=app ohne unit")
        if kind == "app" and "version_file" not in svc:
            warnings.append("services." + name + ": kein version_file")
        if kind == "app" and svc.get("bind") == "0.0.0.0":
            warnings.append("services." + name + ": App bindet auf 0.0.0.0")
        if svc.get("planned") and "unit" in svc:
            warnings.append("services." + name + ": planned, aber unit gesetzt")

    print("OtterPi-Core · Register-Validierung")
    print("-" * 42)
    print(
        "Dateien:  " + str(len(files)) + " (" + ", ".join(f.name for f in files) + ")"
    )
    print()
    print("Knoten:   " + str(len(nodes)))
    print("Geräte:   " + str(len(devices)))
    print("Dienste:  " + str(len(services)))
    print()

    if errors:
        print("FEHLER: " + str(len(errors)))
        for item in errors:
            print("  x " + item)
    else:
        print("OK: keine Fehler")

    if warnings:
        print()
        print("Hinweise: " + str(len(warnings)))
        for item in warnings:
            print("  ! " + item)

    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
