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

CSS = """
* { box-sizing: border-box; }

body {
    margin: 0;
    min-height: 100vh;
    font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    background: linear-gradient(rgba(10,20,30,.55), rgba(10,20,30,.70)),
                url("otter2.png");
    background-size: cover;
    background-position: center;
    background-attachment: fixed;
    color: white;
    padding: 30px;
}

.container {
    width: min(1200px, 95%);
    margin: auto;
    background: rgba(20,35,50,.58);
    backdrop-filter: blur(6px);
    border-radius: 25px;
    padding: 40px;
    box-shadow: 0 20px 50px rgba(0,0,0,.4);
}

h1 { text-align: center; margin-top: 0; font-size: 2.5rem; }
.subtitle { text-align: center; color: #b8c7d1; margin-bottom: 35px; }

.section { margin-bottom: 35px; }
.section h2 {
    border-bottom: 1px solid rgba(255,255,255,.15);
    padding-bottom: 8px;
    font-size: 1.3rem;
    margin-bottom: 18px;
}

.grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
    gap: 15px;
}

.card {
    background: rgba(31,41,55,.78);
    border: 1px solid rgba(255,255,255,.08);
    border-radius: 18px;
    padding: 20px;
    display: flex;
    flex-direction: column;
    gap: 10px;
    transition: .2s;
}

.card:hover { border-color: rgba(147,197,253,.35); }

.card-header {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 1.05rem;
    font-weight: 600;
}

.card-header img { width: 22px; height: 22px; }

.card-subtitle {
    color: #9ca3af;
    font-size: .85rem;
    line-height: 1.4;
}

.card-actions {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    margin-top: auto;
    padding-top: 6px;
}

.btn {
    padding: 8px 16px;
    border-radius: 10px;
    background: rgba(147,197,253,.15);
    border: 1px solid rgba(147,197,253,.35);
    color: #bfdbfe;
    text-decoration: none;
    font-size: .85rem;
    transition: .2s;
    white-space: nowrap;
}

.btn:hover {
    background: rgba(147,197,253,.25);
    border-color: rgba(147,197,253,.5);
}

.btn-admin {
    background: rgba(245,158,11,.12);
    border-color: rgba(245,158,11,.35);
    color: #fcd34d;
}

.btn-admin:hover {
    background: rgba(245,158,11,.22);
    border-color: rgba(245,158,11,.55);
}

.card-external {
    margin-left: auto;
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 2px;
}

.btn-external {
    font-size: .75rem;
    color: #9ca3af;
    text-decoration: none;
    white-space: nowrap;
}

.btn-external:hover { color: #bfdbfe; }

.card-planned {
    opacity: .55;
    border-style: dashed;
}

.card-planned:hover { border-color: rgba(255,255,255,.08); }

.placeholder {
    color: #9ca3af;
    text-align: center;
    padding: 40px 0;
}

.lamp {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    margin-left: auto;
    flex: none;
}

.lamp.green  { background: #22c55e; box-shadow: 0 0 6px #22c55e; }
.lamp.yellow { background: #eab308; box-shadow: 0 0 6px #eab308; }
.lamp.red    { background: #ef4444; box-shadow: 0 0 6px #ef4444; }
.lamp.grey   { background: #6b7280; }

footer {
    text-align: center;
    margin-top: 30px;
    color: #d1d5db;
    opacity: .85;
    font-size: .9rem;
}

@media(max-width:700px) {
    body { padding: 15px; }
    .container { width: 100%; padding: 20px; border-radius: 18px; }
    .grid { grid-template-columns: 1fr; }
    h1 { font-size: 2rem; }
}
"""

PAGE = """<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" type="image/svg+xml" href="favicon.svg">
<title>OtterPi</title>
<style>%s</style>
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


def lamp(state):
    state = state if state in LAMP_TITLE else "grey"
    return '<span class="lamp %s" title="%s"></span>' % (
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
        lamp(state),
        escape(svc.get("subtitle", "")),
        buttons,
    )


def render(
    registry_dir=None, results=None, data=None, version="dev", tier="gateway", tab=None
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

    # Tabs: "services" zeigt die Dienste, die anderen warten auf machine.py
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

    if not sections:
        sections.append(
            '<div class="section"><p class="placeholder">'
            "Dieser Tab kommt mit <code>machine.py</code>."
            "</p></div>"
        )

    return PAGE % (CSS, "\n".join(sections), version)


def main():
    print(render())
    return 0


if __name__ == "__main__":
    sys.exit(main())
