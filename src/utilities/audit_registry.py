#!/usr/bin/env python3
"""Audit: Register gegen Inventur.

Vergleicht den Soll-Zustand (registry/*.toml) mit dem Ist-Zustand
eines Knotens (inventory-*.json).

Aufruf (aus dem Repo-Wurzelverzeichnis):
    python3 src/utilities/audit_registry.py inventur/inventory-otterpi.json
    python3 src/utilities/audit_registry.py inventur/inventory-observer.json

Exit-Code 1, wenn das Register etwas behauptet, das nicht existiert.
"""

import json
import posixpath
import sys
from pathlib import Path

from validate_registry import load_registry

# Reine Aliase: derselbe Dienst unter zwei Namen.
ALIASES = {
    "sshd.service": "ssh.service",
    "syslog.service": "rsyslog.service",
    "display-manager.service": "lightdm.service",
}

DB_SUFFIXES = (".sqlite3", ".sqlite", ".db")


def find_node(nodes, hostname):
    for name, node in nodes.items():
        if node.get("host") == hostname:
            return name
    return None


def expected_units(services, node_name, node):
    units = set()
    for svc in services.values():
        if svc.get("node") == node_name and "unit" in svc:
            units.add(svc["unit"])
    for unit in node.get("system", {}).get("units", []):
        units.add(unit)
    return units


def own_units(inventory):
    """Units aus /etc/systemd/system, ohne D-Bus-Aliase."""
    units = set()
    for entry in inventory.get("custom_units", []):
        name = entry.get("unit", "")
        if not name or name.startswith("dbus-"):
            continue
        units.add(ALIASES.get(name, name))
    return units


def running_units(inventory):
    return {u.get("unit") for u in inventory.get("units", []) if u.get("unit")}


def extract_version(value):
    for line in value.splitlines():
        stripped = line.strip()
        if stripped.startswith("version"):
            _, _, rest = stripped.partition("=")
            return rest.strip().strip('"')
    return value.splitlines()[0].strip() if value else ""


def path_status(value, paths):
    """ok | missing | skip (Elternverzeichnis nicht in der Inventur)."""
    parent = posixpath.dirname(value)
    if parent not in paths:
        return "skip"
    names = {e.get("name") for e in paths[parent]}
    return "ok" if posixpath.basename(value) in names else "missing"


def main():
    if len(sys.argv) < 2:
        raise SystemExit(
            "Aufruf: audit_registry.py <inventory.json> [registry-verzeichnis]"
        )

    inventory_path = Path(sys.argv[1])
    registry_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("registry")

    data, _ = load_registry(registry_dir)
    inventory = json.loads(inventory_path.read_text(encoding="utf-8"))

    nodes = data.get("nodes", {})
    services = data.get("services", {})

    system = inventory.get("system", {})
    hostname = system.get("hostname", "?")
    node_name = find_node(nodes, hostname)
    if node_name is None:
        raise SystemExit("Kein Knoten mit host = '" + hostname + "' im Register")

    node = nodes[node_name]

    expected = expected_units(services, node_name, node)
    own = own_units(inventory)
    running = running_units(inventory)

    orphans = sorted(own - expected)
    ghosts = sorted(expected - own - running)

    versions = {
        v.get("path"): v.get("value", "") for v in inventory.get("versions", [])
    }
    paths = inventory.get("paths", {})
    databases = {d.get("path") for d in inventory.get("databases", [])}

    node_services = sorted(
        name for name, svc in services.items() if svc.get("node") == node_name
    )

    print("OtterPi-Core · Audit")
    print("-" * 46)
    print("Knoten:   " + node_name + " (" + hostname + ")")
    print("OS:       " + system.get("os_release", {}).get("PRETTY_NAME", "?"))
    print("Inventur: " + inventory_path.name)
    print("Stand:    " + inventory.get("collected_at", "?"))
    print()
    print("Dienste im Register: " + str(len(node_services)))
    print("Units erwartet:      " + str(len(expected)))
    print("Eigene Units:        " + str(len(own)))
    print()

    if orphans:
        print("Waisen (laeuft, steht nicht im Register): " + str(len(orphans)))
        for unit in orphans:
            print("  ! " + unit)
    else:
        print("Waisen: keine")

    print()

    if ghosts:
        print("Geister (im Register, nicht auf dem System): " + str(len(ghosts)))
        for unit in ghosts:
            print("  x " + unit)
    else:
        print("Geister: keine")

    print()
    print("Versionen:")
    for name in node_services:
        version_file = services[name].get("version_file")
        if not version_file:
            continue
        value = versions.get(version_file)
        if value is None:
            print("  ! " + name + ": " + version_file + " nicht in der Inventur")
        else:
            print("  ok " + name + ": " + extract_version(value))

    print()
    print("Pfade:")
    path_errors = 0
    for name in node_services:
        svc = services[name]

        install = svc.get("path")
        if install:
            status = path_status(install, paths)
            if status == "ok":
                print("  ok " + name + ": " + install)
            elif status == "missing":
                print("  x " + name + ": " + install + " nicht gefunden")
                path_errors += 1
            else:
                print("  ? " + name + ": " + install + " (nicht geprueft)")

        data_path = svc.get("data")
        if data_path and data_path.endswith(DB_SUFFIXES):
            if data_path in databases:
                print("  ok " + name + ": " + data_path)
            else:
                print("  x " + name + ": " + data_path + " nicht gefunden")
                path_errors += 1

    print()
    if ghosts or path_errors:
        print("Ergebnis: Register weicht vom System ab")
        return 1
    print("Ergebnis: Register passt zum System")
    return 0


if __name__ == "__main__":
    sys.exit(main())
