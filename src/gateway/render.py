#!/usr/bin/env python3
"""OtterPi-Core - Gateway-Renderer.

Liest das Register und die Check-Ergebnisse, baut die Kacheln.
Reine Funktion: Register rein, HTML raus. Kein HTTP, kein Cache.

Aufruf:
    python3 render.py            # HTML auf stdout
    python3 render.py > x.html   # in eine Datei
"""

import ipaddress
import os
import sys
from datetime import datetime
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


def _uptime_text(hours):
    if hours >= 24:
        days, rest = divmod(int(round(hours)), 24)
        return "seit %d T %d h" % (days, rest)
    return "seit %.1f h" % hours


def card(name, svc, state, memory=None, uptime=None, show_buttons=True):
    classes = "card"
    if svc.get("planned"):
        classes += " card-planned"

    buttons = ""
    if show_buttons:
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

    # Jobs laufen als oneshot: kein Current, kein Swap, keine Laufzeit.
    # Vom letzten Lauf bleibt nur der Peak.
    is_job = svc.get("kind") == "job"
    meta_parts = []
    if memory:
        if not is_job and memory.get("current_mb") is not None:
            meta_parts.append("%.1f MB" % memory["current_mb"])
        if memory.get("peak_mb") is not None:
            label = "Peak %.1f MB (Lauf)" if is_job else "Peak %.1f MB"
            meta_parts.append(label % memory["peak_mb"])
        if not is_job and memory.get("swap_mb"):
            meta_parts.append("Swap %.1f MB" % memory["swap_mb"])
    if not is_job and uptime and uptime.get("hours") is not None:
        meta_parts.append(_uptime_text(uptime["hours"]))

    meta_html = ""
    if meta_parts:
        meta_html = '<div class="card-meta">%s</div>' % " · ".join(meta_parts)

    actions_html = ""
    if buttons:
        actions_html = '<div class="card-actions">%s</div>' % buttons

    return (
        '<div class="%s">'
        '<div class="card-header">%s %s%s</div>'
        '<div class="card-subtitle">%s</div>'
        "%s"
        "%s"
        "</div>"
    ) % (
        classes,
        escape(svc.get("icon", "")),
        escape(svc.get("name", name)),
        lamp(state, small=True),
        escape(svc.get("subtitle", "")),
        meta_html,
        actions_html,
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
    netdev = machine.get("netdev", {})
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
        ("Bluetooth (hci0)", network.get("bluetooth")),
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

    traffic_parts = []
    if netdev.get("rx_mb") is not None:
        traffic_parts.append("%.1f MB empfangen" % netdev["rx_mb"])
    if netdev.get("tx_mb") is not None:
        traffic_parts.append("%.1f MB gesendet" % netdev["tx_mb"])
    traffic_text = " / ".join(traffic_parts) or "—"

    rate_parts = []
    if netdev.get("rx_rate") is not None:
        rate_parts.append("%.1f KB/s empfangen" % netdev["rx_rate"])
    if netdev.get("tx_rate") is not None:
        rate_parts.append("%.1f KB/s gesendet" % netdev["tx_rate"])
    rate_text = " / ".join(rate_parts) or "—"

    return (
        '<div class="card card-tight"><h2>🌐 Netzwerk</h2>\n%s\n'
        '<p style="margin-top:28px;"><b>Interfaces:</b></p>\n%s\n'
        '<p class="small"><b>Traffic seit Boot:</b> %s · '
        "<b>jetzt:</b> %s</p>\n</div>" % (body, lines, traffic_text, rate_text)
    )


def _card_backups(machine):
    backups = machine.get("backups", {})
    rows = []
    for name, entry in backups.items():
        file = entry.get("file")
        if not file:
            rows.append("<p><b>Backup %s:</b> keine Datei</p>" % escape(name))
            continue
        age = entry.get("age_hours")
        size = entry.get("size_mb")
        rows.append(
            "<p><b>Backup %s:</b> %s · %s h · %s MB</p>"
            % (
                escape(name),
                escape(file),
                "—" if age is None else age,
                "—" if size is None else size,
            )
        )
    body = "\n".join(rows) or "<p>Keine Backup-Ziele konfiguriert.</p>"
    return '<div class="card"><h2>💾 Backups</h2>\n%s\n</div>' % body


def _fill_class(status):
    return status if status in ("ok", "warn", "critical") else "unknown"


def _card_performance(machine):
    temp = machine.get("temperature", {})
    load = machine.get("load", {})
    cpu = machine.get("cpu", {})
    freq = machine.get("frequency", {})

    temp_value = temp.get("value")
    temp_percent = min(temp_value or 0, 100)

    load_rows = []
    for label, key in (("1 min Ø", "1"), ("5 min Ø", "5"), ("15 min Ø", "15")):
        value = load.get(key)
        percent = min((value or 0) / (os.cpu_count() or 1) * 100, 100)
        load_rows.append(
            '<div class="load-line"><span>%s</span>'
            '<div class="load-bar">'
            '<div class="bar-marker" style="left:50%%;"></div>'
            '<div class="bar-marker" style="left:87.5%%;"></div>'
            '<div class="load-fill fill-%s" style="width:%s%%"></div>'
            "</div><span>%s</span></div>"
            % (
                label,
                _fill_class(load.get("status", "unknown")),
                round(percent, 1),
                value if value is not None else "—",
            )
        )

    cpu_percent = cpu.get("percent")
    cpu_row = (
        '<div class="usage-line">'
        '<div class="bar">'
        '<div class="bar-marker" style="left:80%%;"></div>'
        '<div class="bar-marker" style="left:95%%;"></div>'
        '<div class="fill fill-%s" style="width:%s%%"></div>'
        "</div><span>%s</span></div>"
        % (
            _fill_class(cpu.get("status", "unknown")),
            cpu_percent or 0,
            ("%.1f %%" % cpu_percent) if cpu_percent is not None else "—",
        )
    )

    freq_parts = []
    if freq.get("avg_mhz") is not None:
        freq_parts.append("%s MHz Ø" % freq["avg_mhz"])
    if freq.get("current_mhz") is not None:
        freq_parts.append("jetzt: %s MHz" % freq["current_mhz"])
    if freq.get("min_mhz") is not None and freq.get("max_mhz") is not None:
        freq_parts.append("min–max: %s–%s MHz" % (freq["min_mhz"], freq["max_mhz"]))
    if freq.get("governor"):
        freq_parts.append(escape(freq["governor"]))
    freq_text = " · ".join(freq_parts) or "—"

    return (
        '<div class="card"><h2>⚡️ Leistung</h2>\n'
        "<p><b>CPU-Temperatur:</b></p>\n"
        '<div class="usage-line">'
        '<div class="bar">'
        '<div class="bar-marker" style="left:65%%;"></div>'
        '<div class="bar-marker" style="left:80%%;"></div>'
        '<div class="fill fill-%s" style="width:%s%%"></div>'
        "</div><span>%s °C</span></div>\n"
        "<p><b>CPU-Auslastung:</b></p>\n%s\n"
        "<p><b>CPU-Last:</b></p>\n%s\n"
        '<p class="small"><b>CPU-Frequenz:</b><br>%s</p>\n'
        "</div>"
        % (
            _fill_class(temp.get("status", "unknown")),
            temp_percent,
            temp_value if temp_value is not None else "—",
            cpu_row,
            "\n".join(load_rows),
            freq_text,
        )
    )


def _card_fan(machine):
    fan = machine.get("fan", {})
    temp = machine.get("temperature", {})
    rpm = fan.get("rpm") or 0
    pwm = fan.get("pwm") or 0
    curve = fan.get("curve") or []

    rpm_bar = min(rpm * 100 // 5000, 100)

    points = []
    if curve:
        left_cls = " curve-current" if pwm == 0 else ""
        points.append(
            '<span class="fan-curve-point fan-curve-point-temp%s" '
            'style="left:0%%">&lt;%s °C</span>'
            '<span class="fan-curve-point fan-curve-point-pwm%s" '
            'style="left:0%%">0 %%</span>' % (left_cls, curve[0].get("temp"), left_cls)
        )
    for index, point in enumerate(curve):
        pos = point.get("pwm", 0)
        cls = " curve-current" if point.get("pwm") == pwm else ""
        if index == len(curve) - 1:
            label = "&gt;%s °C" % point.get("temp")
        else:
            label = "%s °C" % point.get("temp")
        points.append(
            '<span class="fan-curve-point fan-curve-point-temp%s" '
            'style="left:%s%%">%s</span>'
            '<span class="fan-curve-point fan-curve-point-pwm%s" '
            'style="left:%s%%">%s %%</span>'
            % (cls, pos, label, cls, pos, point.get("pwm"))
        )

    markers = "".join(
        '<div class="bar-marker" style="left:%s%%;"></div>' % point.get("pwm")
        for point in curve[:-1]
    )

    current = (
        '<div class="fan-curve-current" style="left:%s%%">'
        '<span class="fan-curve-arrow">▲</span>'
        '<span class="fan-curve-current-value">'
        "%s °C<br>%s %% PWM<br>%s RPM"
        "</span></div>" % (pwm, temp.get("value"), pwm, rpm)
    )

    return (
        '<div class="card"><h2>❄️ Kühlung</h2>\n'
        "<p><b>Lüfterdrehzahl:</b></p>\n"
        '<div class="usage-line"><div class="bar">'
        '<div class="bar-marker" style="left:50%%;"></div>'
        '<div class="bar-marker" style="left:80%%;"></div>'
        '<div class="fill fill-%s" style="width:%s%%"></div>'
        "</div><span>%s RPM</span></div>\n"
        '<p class="small" style="text-align:right; margin-top:-8px;">'
        "5000 RPM max.</p>\n"
        "<p><b>Lüfterkennlinie:</b></p>\n"
        '<div class="fan-curve">\n'
        '<div class="fan-curve-axis">\n%s\n</div>\n'
        '<div class="fan-curve-bar">\n%s\n'
        '<div class="fan-curve-marker" style="left:%s%%"></div>\n'
        "</div>\n%s\n</div>\n"
        '<p class="small" style="margin-top:16px;"><b>Regelung:</b> '
        "Hysterese %s °C · <b>Intervall:</b> %s s</p>\n"
        "</div>"
        % (
            _fill_class(fan.get("status", "unknown")),
            rpm_bar,
            rpm,
            "\n".join(points),
            markers,
            pwm,
            current,
            fan.get("hysteresis"),
            fan.get("interval"),
        )
    )


def _usage_bar(percent, status, markers, small=False):
    marker_html = "".join(
        '<div class="bar-marker" style="left:%s%%;"></div>' % m for m in markers
    )
    value = ("%.1f" % percent) if percent is not None else "—"
    bar_class = "load-bar" if small else "bar"
    fill_class = "load-fill" if small else "fill"
    return (
        '<div class="usage-line"><div class="%s">%s'
        '<div class="%s fill-%s" style="width:%s%%"></div>'
        "</div><span>%s %%</span></div>"
        % (
            bar_class,
            marker_html,
            fill_class,
            _fill_class(status),
            percent or 0,
            value,
        )
    )


def _card_storage(machine):
    ram = machine.get("ram", {})
    swap = machine.get("swap", {})
    disk = machine.get("disk", {})
    mmc_errors = machine.get("mmc_errors", {})
    journal = machine.get("journal", {})
    diskio = machine.get("diskio", {})
    desktop = machine.get("desktop_memory", {})

    ram_bar = _usage_bar(ram.get("percent"), ram.get("status", "unknown"), (70, 85))
    swap_bar = _usage_bar(
        swap.get("percent"), swap.get("status", "unknown"), (50, 80), small=True
    )
    disk_bar = _usage_bar(disk.get("percent"), disk.get("status", "unknown"), (75, 90))
    inode_bar = _usage_bar(
        disk.get("inode_percent"),
        disk.get("inode_status", "unknown"),
        (80, 90),
        small=True,
    )

    journal_text = _value_text(journal.get("size_mb"), "MB")
    journal_days = journal.get("days")
    if journal_days is not None:
        days_html = "%d Tage" % journal_days
        if journal_days < 7:
            days_html = '<span class="text-warn">%s</span>' % days_html
        journal_text += " · " + days_html

    io_parts = []
    if diskio.get("read_mb") is not None:
        io_parts.append("%.1f MB gelesen" % diskio["read_mb"])
    if diskio.get("write_mb") is not None:
        io_parts.append("%.1f MB geschrieben" % diskio["write_mb"])
    io_text = " / ".join(io_parts) or "—"

    rate_parts = []
    if diskio.get("read_rate") is not None:
        rate_parts.append("%.2f MB/s lesen" % diskio["read_rate"])
    if diskio.get("write_rate") is not None:
        rate_parts.append("%.2f MB/s schreiben" % diskio["write_rate"])
    rate_text = " / ".join(rate_parts) or "—"

    return (
        '<div class="card"><h2>🧠 RAM</h2>\n'
        "<p><b>%s GB RAM (%s MB nutzbar)</b></p>\n"
        "%s\n"
        "<p>%s MB genutzt / %s MB verfügbar</p>\n"
        "<p><b>zram-Swap (%s MB gesamt)</b></p>\n"
        "%s\n"
        "<p>%s MB genutzt / %s MB verfügbar</p>\n"
        '<div class="inode-info"><b>Swap-Gerät:</b> %s · '
        "<b>Typ:</b> %s · <b>Status:</b> %s</div>\n"
        '<div class="inode-info"><b>Desktop (user.slice):</b> %s · '
        "<b>Peak:</b> %s</div>\n"
        "</div>"
        % (
            round((ram.get("total_mb") or 0) / 1024),
            ram.get("total_mb") or "—",
            ram_bar,
            ram.get("used_mb") or "—",
            ram.get("available_mb") or "—",
            swap.get("total_mb") or "—",
            swap_bar,
            swap.get("used_mb") or "—",
            swap.get("available_mb") or "—",
            escape(swap.get("device") or "—"),
            escape(swap.get("type") or "—"),
            escape(swap.get("state") or "—"),
            _value_text(desktop.get("current_mb"), "MB"),
            _value_text(desktop.get("peak_mb"), "MB"),
        )
    ) + (
        '<div class="card"><h2>💾 SD-Karte</h2>\n'
        '<div class="usage-line" style="margin-top:0;">'
        "<b>Modell: %s · Typ: %s (%s GB gesamt)</b>"
        '<span class="small"><b>Herstellung:</b> %s</span></div>\n'
        "%s\n"
        "<p>%s GB genutzt / %s GB verfügbar</p>\n"
        "<p><b>Inodes (%s gesamt)</b></p>\n"
        "%s\n"
        "<p>%s genutzt / %s verfügbar</p>\n"
        '<div class="inode-info"><b>Root-Partition:</b> %s · '
        "<b>Dateisystem:</b> %s · <b>Status:</b> %s</div>\n"
        '<div class="inode-info"><b>MMC-Fehler:</b> %s</div>\n'
        '<div class="inode-info"><b>Journal:</b> %s · '
        "<b>Disk-I/O seit Boot:</b> %s · <b>jetzt:</b> %s</div>\n"
        "</div>"
        % (
            escape(disk.get("sd_model") or "—"),
            escape(disk.get("sd_type") or "—"),
            disk.get("size_gb") or "—",
            escape(disk.get("sd_date") or "—"),
            disk_bar,
            disk.get("used_gb") or "—",
            disk.get("free_gb") or "—",
            disk.get("inode_total") or "—",
            inode_bar,
            disk.get("inode_used") or "—",
            (disk.get("inode_total") or 0) - (disk.get("inode_used") or 0) or "—",
            escape(disk.get("source") or "—"),
            escape(disk.get("fstype") or "—"),
            escape(disk.get("mount_mode") or "—"),
            _count_text(mmc_errors, "last"),
            journal_text,
            io_text,
            rate_text,
        )
    )


def _status_text(state):
    return {
        "ok": "OK",
        "warn": "Warnung",
        "critical": "Fehler",
    }.get(state, "unbekannt")


def _flag_text(state):
    return {
        "ok": "OK",
        "warn": "früher",
        "critical": "jetzt",
    }.get(state, "unbekannt")


def _value_text(value, unit=""):
    if value is None:
        return "—"
    return ("%s %s" % (value, unit)).strip()


def _load_text(load):
    values = [load.get(key) for key in ("1", "5", "15")]
    return " / ".join("—" if value is None else str(value) for value in values)


def _count_state(count, bad="critical"):
    if count is None:
        return "unknown"
    return "ok" if count == 0 else bad


def _count_text(entry, key):
    count = entry.get("count")
    if count is None:
        return "unbekannt"
    if count == 0:
        return "keine"
    value = entry.get(key)
    return value if value else str(count)


def _card_overview(machine, results):
    hardware = machine.get("hardware", {})
    fan = machine.get("fan", {})
    disk = machine.get("disk", {})
    temp = machine.get("temperature", {})
    load = machine.get("load", {})
    ram = machine.get("ram", {})
    swap = machine.get("swap", {})
    cpu = machine.get("cpu", {})
    time_sync = machine.get("time_sync", {})
    failed_units = machine.get("failed_units", {})
    kernel_errors = machine.get("kernel_errors", {})
    mmc_errors = machine.get("mmc_errors", {})

    counts = {"green": 0, "yellow": 0, "red": 0, "grey": 0}
    for res in results.values():
        state = res.get("state", "grey")
        counts[state] = counts.get(state, 0) + 1

    services_state = "ok"
    if counts["red"]:
        services_state = "critical"
    elif counts["yellow"]:
        services_state = "warn"

    mount = disk.get("mount_mode")
    root_state = {"rw": "ok", "ro": "critical"}.get(mount, "unknown")
    mount_text = {
        "rw": "beschreibbar (rw)",
        "ro": "nicht beschreibbar (ro)",
    }.get(mount, "unbekannt")

    swap_state = swap.get("status", "unknown")
    if swap.get("state") != "aktiv":
        swap_state = "warn"

    synced = time_sync.get("synced")
    if synced is None:
        time_state, time_text = "unknown", "unbekannt"
    elif synced:
        time_state, time_text = "ok", "synchronisiert"
    else:
        time_state, time_text = "warn", "nicht synchronisiert"

    failed_state = _count_state(failed_units.get("count"))
    kernel_state = _count_state(kernel_errors.get("count"), bad="warn")
    mmc_state = _count_state(mmc_errors.get("count"))

    integrity = [
        (
            "Hardware",
            hardware.get("status", "unknown"),
            _status_text(hardware.get("status")),
            "integrity-line",
        ),
    ]
    if hardware.get("available"):
        integrity += [
            (
                "Unterspannung",
                hardware.get("undervoltage", "unknown"),
                _flag_text(hardware.get("undervoltage")),
                "integrity-subline",
            ),
            (
                "Frequenzbegrenzung",
                hardware.get("freq_limit", "unknown"),
                _flag_text(hardware.get("freq_limit")),
                "integrity-subline",
            ),
            (
                "Drosselung",
                hardware.get("throttle", "unknown"),
                _flag_text(hardware.get("throttle")),
                "integrity-subline",
            ),
            (
                "Temperatur-Limit",
                hardware.get("temp_limit", "unknown"),
                _flag_text(hardware.get("temp_limit")),
                "integrity-subline",
            ),
        ]
    integrity += [
        (
            "Lüfter (Status)",
            fan.get("status", "unknown"),
            _status_text(fan.get("status")),
            "integrity-subline",
        ),
        (
            "Root-Dateisystem",
            root_state,
            mount_text,
            "integrity-line integrity-gap",
        ),
        (
            "MMC-Fehler (SD)",
            mmc_state,
            _count_text(mmc_errors, "last"),
            "integrity-line",
        ),
        (
            "Kernel-Fehler",
            kernel_state,
            _count_text(kernel_errors, "last"),
            "integrity-line",
        ),
        ("Zeit", time_state, time_text, "integrity-line"),
    ]

    resources = [
        (
            "CPU-Temperatur",
            temp.get("status", "unknown"),
            _value_text(temp.get("value"), "°C"),
            "integrity-line",
        ),
        (
            "CPU-Auslastung",
            cpu.get("status", "unknown"),
            _value_text(cpu.get("percent"), "%"),
            "integrity-line",
        ),
        (
            "CPU-Last",
            load.get("status", "unknown"),
            _load_text(load),
            "integrity-line",
        ),
        (
            "Lüfter (RPM)",
            fan.get("status", "unknown"),
            _value_text(fan.get("rpm"), "RPM"),
            "integrity-line",
        ),
        (
            "RAM",
            ram.get("status", "unknown"),
            _value_text(ram.get("percent"), "%"),
            "integrity-line",
        ),
        (
            "zram-Swap",
            swap_state,
            _value_text(swap.get("percent"), "%"),
            "integrity-line",
        ),
        (
            "SD-Karte",
            disk.get("status", "unknown"),
            _value_text(disk.get("percent"), "%"),
            "integrity-line",
        ),
        (
            "Inodes",
            disk.get("inode_status", "unknown"),
            _value_text(disk.get("inode_percent"), "%"),
            "integrity-line",
        ),
        (
            "Dienste",
            services_state,
            "%d / %d aktiv" % (counts["green"], len(results)),
            "integrity-line integrity-gap",
        ),
        (
            "Failed Units",
            failed_state,
            _count_text(failed_units, "units"),
            "integrity-line",
        ),
    ]

    states = [row[1] for row in integrity + resources]
    errors = sum(1 for state in states if state == "critical")
    warnings = sum(1 for state in states if state in ("warn", "unknown"))
    if errors:
        global_state, global_text = "critical", "Kritisch"
    elif warnings:
        global_state, global_text = "warn", "Warnung"
    else:
        global_state, global_text = "ok", "OK"

    def rows(items):
        return "\n".join(
            '<p class="%s"><span>%s %s</span><span>%s</span></p>'
            % (cls, lamp(_lamp_class(state), small=True), escape(label), escape(text))
            for label, state, text, cls in items
        )

    return (
        '<div class="card"><h2><span>🛡️ Systemstatus</span>'
        '<span class="card-state">%s&nbsp; %s</span>'
        '<span class="card-counts"><b>Warnungen: %d · Fehler: %d</b></span></h2>\n'
        '<div class="integrity-grid">\n'
        '<div class="integrity-list">\n<p><b>Integrität</b></p>\n%s\n</div>\n'
        '<div class="resource-list">\n<p><b>Betrieb</b></p>\n%s\n</div>\n'
        "</div>\n</div>"
        % (
            lamp(_lamp_class(global_state)),
            escape(global_text),
            warnings,
            errors,
            rows(integrity),
            rows(resources),
        )
    )


def _card_services_head(machine, results, services):
    counts = {"green": 0, "yellow": 0, "red": 0, "grey": 0}
    for name in services:
        state = results.get(name, {}).get("state", "grey")
        counts[state] = counts.get(state, 0) + 1

    failed = machine.get("failed_units", {})
    failed_count = failed.get("count")
    if failed_count is None:
        failed_text = "unbekannt"
    elif failed_count == 0:
        failed_text = "keine"
    else:
        failed_text = str(failed_count)

    states = "\n".join(
        '<div class="service-stat">'
        '<div class="stat-value %s">%d</div>'
        '<div class="stat-label">%s</div>'
        "</div>" % (state, counts[state], label)
        for state, label in (
            ("green", _status_text("ok")),
            ("yellow", _status_text("warn")),
            ("red", _status_text("critical")),
            ("grey", _status_text("unknown")),
        )
    )

    units = failed.get("units") or []
    list_html = ""
    if units:
        list_html = '<ul class="service-failed-list">%s</ul>' % "".join(
            "<li>%s</li>" % escape(unit) for unit in units
        )

    return (
        '<div class="card"><h2>⚙️ Dienste</h2>\n'
        '<div class="service-summary">\n'
        '<div class="service-stats">\n%s\n</div>\n'
        '<div class="service-totals">\n'
        '<div class="service-stat">'
        '<div class="stat-value">%d</div>'
        '<div class="stat-label">Gesamt</div>'
        "</div>\n"
        '<div class="service-stat">'
        '<div class="stat-value">%s</div>'
        '<div class="stat-label">Failed Units</div>'
        "</div>\n"
        "</div>\n</div>\n"
        "%s\n</div>" % (states, len(services), escape(failed_text), list_html)
    )


def _card_system(machine):
    system = machine.get("system", {})
    kernel_errors = machine.get("kernel_errors", {})
    rows = [
        ("Hostname", system.get("hostname")),
        ("Hardware", system.get("hardware")),
        ("OS", system.get("os")),
        ("Kernel", system.get("kernel")),
        ("Kernel-Fehler", _count_text(kernel_errors, "last")),
        ("Letzter Start", system.get("boot")),
        ("Uptime", system.get("uptime")),
    ]
    body = "\n".join(
        "<p><b>%s:</b><br>%s</p>" % (escape(label), escape(str(value or "—")))
        for label, value in rows
    )
    return '<div class="card card-tight"><h2>🖥️ System</h2>\n%s\n</div>' % body


def _finding_text(check, detail):
    if check in ("unit", "timer"):
        return "%s: %s" % (check, detail.get("state", "?"))
    if check == "result":
        return "result: %s" % detail.get("result", "?")
    if check == "port":
        return "port: lauscht nicht"
    if check == "bind":
        return "bind: lauscht auf %s, erwartet %s" % (
            detail.get("local", "?"),
            detail.get("expected", "?"),
        )
    if check == "http":
        return "http: %s" % detail.get("code", "?")
    if check == "heartbeat":
        if "reason" in detail:
            return "heartbeat: %s" % detail["reason"]
        return "heartbeat: %s s alt" % detail.get("age", "?")
    if check == "journal":
        return "journal: %s Fehler" % detail.get("errors", "?")
    return "%s: %s" % (check, detail)


def _card_findings(results, services):
    order = {"red": 0, "yellow": 1, "grey": 2}
    rows = []
    for name in services:
        res = results.get(name, {})
        state = res.get("state", "grey")
        if state == "green":
            continue
        label = services.get(name, {}).get("name", name)
        failed = [
            (check, detail)
            for check, detail in res.get("checks", {}).items()
            if not detail.get("ok")
        ]
        if not failed:
            rows.append((state, label, "keine prüfbaren Checks", None))
            continue
        unit = services.get(name, {}).get("unit")
        for check, detail in failed:
            rows.append((state, label, _finding_text(check, detail), unit))
    rows.sort(key=lambda row: order.get(row[0], 3))

    if not rows:
        body = '<p class="placeholder">Keine Befunde.</p>'
    else:
        body = "\n".join(
            '<div class="finding"><span class="lamp-small %s"></span>'
            "<b>%s</b> <span>%s</span>%s</div>"
            % (
                state,
                escape(label),
                escape(text),
                (
                    '<a class="btn-log" href="/system/diagnostics/log?unit=%s">'
                    "Log</a>" % escape(unit)
                    if unit
                    else ""
                ),
            )
            for state, label, text, unit in rows
        )
    return '<div class="card"><h2>🩺 Befunde</h2>\n%s\n</div>' % body


def _card_history(history):
    if not history:
        body = '<p class="placeholder">Keine Zustandswechsel seit dem Start.</p>'
    else:
        body = "\n".join(
            '<div class="history-line">'
            '<span class="history-time">%s</span>'
            '<span class="history-name">%s</span>'
            '<span class="history-change">%s → %s</span>'
            "</div>"
            % (
                datetime.fromtimestamp(stamp).strftime("%d.%m. %H:%M"),
                escape(name),
                escape(old),
                escape(new),
            )
            for stamp, name, old, new in reversed(history)
        )
    return '<div class="card"><h2>🕘 Zustandswechsel</h2>\n%s\n</div>' % body


def _card_logs(services):
    options = (
        '<option value="__system__">System (alle)</option>'
        '<option value="__kernel__">Kernel</option>'
    ) + "".join(
        '<option value="%s">%s</option>'
        % (escape(svc.get("unit")), escape(svc.get("name", name)))
        for name, svc in sorted(
            services.items(), key=lambda item: item[1].get("name", item[0])
        )
        if svc.get("unit")
    )
    return (
        '<div class="card"><h2>📜 Logs</h2>\n'
        '<form method="get" action="/system/diagnostics/log" class="log-form">'
        '<select name="unit">%s</select>'
        '<button type="submit" class="btn">Anzeigen</button>'
        "</form>\n</div>" % options
    )


TABS = (
    ("overview", "🛡️ Übersicht", "/system"),
    ("performance", "⚡️ Leistung", "/system/performance"),
    ("storage", "💾 Speicher", "/system/storage"),
    ("services", "⚙️ Dienste", "/system/services"),
    ("diagnostics", "🩺 Diagnose", "/system/diagnostics"),
)


def _tabs(tab):
    links = "".join(
        '<a class="%s" href="%s">%s</a>'
        % ("tab active" if key == tab else "tab", href, label)
        for key, label, href in TABS
    )
    return '<nav class="tabs">%s</nav>' % links


LAN_NETS = (
    ipaddress.ip_network("192.168.178.0/24"),
    ipaddress.ip_network("2a02:908:1a66:ecc0::/64"),
    ipaddress.ip_network("fdb7:145b:1d9f:0::/64"),
    ipaddress.ip_network("127.0.0.1/32"),
    ipaddress.ip_network("::1/128"),
)


def _is_lan(ip):
    if not ip:
        return False
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return any(addr in net for net in LAN_NETS)


def _etage_buttons(tier):
    if tier == "gateway":
        return '<div class="etage-nav"><a class="btn" href="/system">System →</a></div>'
    return '<div class="etage-nav"><a class="btn" href="/">← Gateway</a></div>'


def render(
    registry_dir=None,
    results=None,
    data=None,
    version="dev",
    tier="gateway",
    tab=None,
    machine=None,
    client_ip=None,
    history=None,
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
        group_tier = groups.get(group, {}).get("tier", "gateway")
        if tab != "services" and group_tier != tier:
            continue
        by_group.setdefault(group, []).append((name, svc))

    # Tabs: "services" zeigt die Dienste, die anderen die Maschine
    if tab in ("overview", "performance", "storage", "diagnostics"):
        by_group = {}

    # Werte nur auf Etage 2 - die Einstiegsseite ist oeffentlich (ADR-005)
    show_values = tier == "system"
    memory_by_unit = (machine or {}).get("service_memory", {}) if show_values else {}
    uptime_by_unit = (machine or {}).get("service_uptime", {}) if show_values else {}

    def group_key(g):
        group = groups.get(g, {})
        return (group.get("tier", "gateway") != "gateway", group.get("order", 99))

    sections = []
    if tab == "services":
        sections.append(_card_services_head(machine or {}, results, services))
    for gname in sorted(by_group, key=group_key):
        title = groups.get(gname, {}).get("title", gname)
        cards = "\n".join(
            card(
                name,
                svc,
                results.get(name, {}).get("state", "grey"),
                memory_by_unit.get(svc.get("unit")),
                uptime_by_unit.get(svc.get("unit")),
                show_buttons=not show_values,
            )
            for name, svc in by_group[gname]
        )
        sections.append(
            '<div class="section">\n<h2>%s</h2>\n<div class="grid">\n%s\n</div>\n</div>'
            % (escape(title), cards)
        )

    if tab == "overview":
        sections.append(_card_overview(machine or {}, results))
        sections.append(
            '<div class="card-grid">\n%s\n%s\n</div>'
            % (_card_system(machine or {}), _card_network(machine or {}))
        )
        sections.append(_card_backups(machine or {}))
    if tab == "performance":
        sections.append(
            '<div class="card-grid">\n%s\n%s\n</div>'
            % (_card_performance(machine or {}), _card_fan(machine or {}))
        )
    if tab == "storage":
        sections.append(
            '<div class="card-grid">\n%s\n</div>' % _card_storage(machine or {})
        )
    if tab == "diagnostics":
        sections.append(_card_findings(results, services))
        sections.append(
            '<div class="card-grid">\n%s\n%s\n</div>'
            % (_card_history(history or []), _card_logs(services))
        )

    if not sections:
        sections.append(
            '<div class="section"><p class="placeholder">'
            "Dieser Tab kommt mit <code>machine.py</code>."
            "</p></div>"
        )

    if tier == "system":
        sections.insert(0, _tabs(tab))

    if _is_lan(client_ip):
        sections.append(_etage_buttons(tier))

    return PAGE % ("\n".join(sections), version)


def main():
    print(render())
    return 0


if __name__ == "__main__":
    sys.exit(main())
