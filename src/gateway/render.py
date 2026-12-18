#!/usr/bin/env python3
"""OtterPi-Core - Gateway-Renderer.

Liest das Register und die Check-Ergebnisse, baut die Kacheln.
Reine Funktion: Register rein, HTML raus. Kein HTTP, kein Cache.

Aufruf:
    python3 render.py            # HTML auf stdout
    python3 render.py > x.html   # in eine Datei
"""

import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "utilities"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checks import check_all
from validate_registry import load_registry

LAMP_TITLE = {
    "green": "läuft",
    "yellow": "läuft, aber auffällig",
    "red": "läuft nicht",
    "grey": "nicht prüfbar",
}

PAGE = """<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" type="image/svg+xml" href="favicon.svg">
<title>OtterPi</title>
<link rel="stylesheet" href="/gateway.css">
</head>
<body>
<div class="container">
<h1>🦦 OtterPi-Gateway</h1>
<div class="subtitle">Private Infrastructure · Services · Status</div>
%s
<footer>🦦 Makki Services · OtterPi-Core v%s</footer>
</div>
</body>
</html>
"""


def lamp(state, small=False):
    state = state if state in LAMP_TITLE else "grey"
    cls = "lamp-small" if small else "lamp"
    return '<span class="%s %s" title="%s"></span>' % (
        cls,
        state,
        escape(LAMP_TITLE[state]),
    )


def card(name, svc, state):
    classes = "card"
    if svc.get("planned"):
        classes += " card-planned"

    normal = []
    external = []
    for b in svc.get("buttons", []):
        style = b.get("style", "")
        if style == "external":
            external.append(
                '<a class="btn-external" href="%s" target="_blank" '
                'rel="noopener">%s</a>'
                % (escape(b.get("url", "")), escape(b.get("label", "")))
            )
        else:
            normal.append(
                '<a class="%s" href="%s" target="_blank" rel="noopener">%s</a>'
                % (
                    "btn btn-admin" if style == "admin" else "btn",
                    escape(b.get("url", "")),
                    escape(b.get("label", "")),
                )
            )

    buttons = "".join(normal)
    if external:
        buttons += '<div class="card-external">%s</div>' % "".join(external)

    return (
        '<div class="%s">'
        '<div class="card-header">%s %s%s</div>'
        '<div class="card-subtitle">%s</div>'
        '<div class="card-actions">%s</div>'
        "</div>"
    ) % (
        classes,
        escape(svc.get("icon", "")),
        escape(svc.get("name", name)),
        lamp(state, small=True),
        escape(svc.get("subtitle", "")),
        buttons,
    )


def _lamp_class(state):
    return {"ok": "green", "warn": "yellow", "critical": "red"}.get(state, "grey")


def _network_state(value):
    return {
        "verbunden": "ok",
        "nicht verbunden": "warn",
        "blockiert": "critical",
        "deaktiviert": "unknown",
        "nicht vorhanden": "unknown",
    }.get(value, "unknown")


def _card_network(machine):
    network = machine.get("network", {})
    rows = [
        ("IPv4", network.get("ipv4")),
        ("Gateway", network.get("gateway")),
        ("IPv6", network.get("ipv6")),
        ("MAC (eth0)", network.get("mac")),
    ]
    body = "\n".join(
        "<p><b>%s:</b><br>%s</p>" % (escape(label), escape(str(value or "—")))
        for label, value in rows
    )
    interfaces = [
        ("LAN (eth0)", network.get("eth0")),
        ("WLAN (wlan0)", network.get("wlan0")),
    ]
    lines = "\n".join(
        '<div class="network-line"><span>%s:</span><span>'
        '<span class="lamp-small %s"></span>%s</span></div>'
        % (
            escape(label),
            _lamp_class(_network_state(value)),
            escape(value or "—"),
        )
        for label, value in interfaces
    )
    return (
        '<div class="card"><h2>🌐 Netzwerk</h2>\n%s\n'
        '<p style="margin-top:28px;"><b>Interfaces:</b></p>\n%s\n</div>' % (body, lines)
    )


def _card_system(machine):
    system = machine.get("system", {})
    rows = [
        ("Hostname", system.get("hostname")),
        ("Hardware", system.get("hardware")),
        ("OS", system.get("os")),
        ("Kernel", system.get("kernel")),
        ("Letzter Start", system.get("boot")),
        ("Uptime", system.get("uptime")),
    ]
    body = "\n".join(
        "<p><b>%s:</b><br>%s</p>" % (escape(label), escape(str(value or "—")))
        for label, value in rows
    )
    return '<div class="card"><h2>🖥 System</h2>\n%s\n</div>' % body


def render(
    registry_dir=None,
    results=None,
    data=None,
    version="dev",
    tier="gateway",
    tab=None,
    machine=None,
):
    base = (
        Path(registry_dir)
        if registry_dir
        else (Path(__file__).resolve().parent.parent.parent / "registry")
    )

    if data is None:
        data, _ = load_registry(base)
    if results is None:
        results = check_all(base)

    groups = data.get("groups", {})
    services = data.get("services", {})

    by_group = {}
    for name, svc in services.items():
        group = svc.get("group", "")
        if groups.get(group, {}).get("tier", "gateway") != tier:
            continue
        by_group.setdefault(group, []).append((name, svc))

    # Tabs: "services" zeigt die Dienste, die anderen die Maschine
    if tab in ("overview", "performance", "storage"):
        by_group = {}

    sections = []
    for gname in sorted(by_group, key=lambda g: groups.get(g, {}).get("order", 99)):
        title = groups.get(gname, {}).get("title", gname)
        cards = "\n".join(
            card(name, svc, results.get(name, {}).get("state", "grey"))
            for name, svc in by_group[gname]
        )
        sections.append(
            '<div class="section">\n<h2>%s</h2>\n<div class="grid">\n%s\n</div>\n</div>'
            % (escape(title), cards)
        )

    if tab == "overview":
        sections.append(_card_system(machine or {}))
        sections.append(_card_network(machine or {}))

    if not sections:
        sections.append(
            '<div class="section"><p class="placeholder">'
            "Dieser Tab kommt mit <code>machine.py</code>."
            "</p></div>"
        )

    return PAGE % ("\n".join(sections), version)


def main():
    print(render())
    return 0


if __name__ == "__main__":
    sys.exit(main())
