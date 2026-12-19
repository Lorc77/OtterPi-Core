from render import render

DATA = {
    "groups": {
        "dienstlich": {"title": "Dienstlich", "order": 1, "tier": "gateway"},
        "dienste": {"title": "Dienste", "order": 1, "tier": "system"},
    },
    "services": {
        "app": {
            "name": "Test-App",
            "group": "dienstlich",
            "kind": "app",
            "node": "otterpi",
        },
        "planned": {
            "name": "Test-Plan",
            "group": "dienstlich",
            "kind": "app",
            "node": "otterpi",
            "planned": True,
        },
        "buttons": {
            "name": "Test-Buttons",
            "group": "dienstlich",
            "kind": "app",
            "node": "otterpi",
            "buttons": [
                {"label": "Admin", "url": "https://x/admin", "style": "admin"},
                {"label": "Ext", "url": "https://x/ext", "style": "external"},
            ],
        },
        "infra": {
            "name": "Test-Infra",
            "group": "dienste",
            "kind": "platform",
            "node": "otterpi",
        },
    },
}


def test_render_shows_gateway_tier():
    html = render(data=DATA, results={})
    assert "Test-App" in html
    assert "Test-Infra" not in html


def test_render_lamp_state():
    html = render(data=DATA, results={"app": {"state": "yellow"}})
    assert "lamp-small yellow" in html


def test_render_footer_version():
    html = render(data=DATA, results={}, version="9.9.9")
    assert "OtterPi-Core v9.9.9" in html


def test_render_planned_card():
    html = render(data=DATA, results={})
    assert "card-planned" in html


def test_render_admin_button():
    html = render(data=DATA, results={})
    assert "btn btn-admin" in html


def test_render_external_button():
    html = render(data=DATA, results={})
    assert "btn-external" in html
    assert "card-external" in html


def test_render_extern_node_is_grey():
    data = {
        "groups": {
            "dienstlich": {"title": "D", "order": 1, "tier": "gateway"},
        },
        "services": {
            "ext": {
                "name": "Extern",
                "group": "dienstlich",
                "kind": "link",
                "node": "extern",
            },
        },
    }
    html = render(data=data, results={})
    assert "lamp-small grey" in html


def test_render_system_tier():
    html = render(data=DATA, results={}, tier="system")
    assert "Test-Infra" in html
    assert "Test-App" not in html


def test_render_gateway_tier():
    html = render(data=DATA, results={}, tier="gateway")
    assert "Test-App" in html
    assert "Test-Infra" not in html


def test_render_tab_services():
    html = render(data=DATA, results={}, tier="system", tab="services")
    assert "Test-Infra" in html


def test_render_tab_overview_shows_system():
    html = render(data=DATA, results={}, tier="system", tab="overview")
    assert "Test-Infra" not in html
    assert "System" in html


def test_render_tab_performance_shows_card():
    html = render(data=DATA, results={}, tier="system", tab="performance")
    assert "Leistung" in html


MACHINE_STORAGE = {
    "ram": {
        "total_mb": 905,
        "used_mb": 520,
        "available_mb": 384,
        "percent": 57.5,
        "status": "ok",
    },
    "swap": {
        "total_mb": 904,
        "used_mb": 394,
        "available_mb": 510,
        "percent": 43.5,
        "device": "/dev/zram0",
        "type": "zram",
        "state": "aktiv",
        "status": "ok",
    },
    "disk": {
        "size_gb": 58.0,
        "used_gb": 27.2,
        "free_gb": 28.3,
        "percent": 50,
        "status": "ok",
        "source": "/dev/mmcblk0p2",
        "fstype": "ext4",
        "mount_mode": "rw",
        "inode_total": 3828864,
        "inode_used": 263389,
        "inode_percent": 7,
        "inode_status": "ok",
        "sd_model": "SN64G",
        "sd_type": "SD",
        "sd_date": "05/2026",
    },
    "mmc_errors": {"count": 0, "last": None},
    "journal": {"size_mb": 12.3, "days": 10},
    "desktop_memory": {"current_mb": 202.5, "peak_mb": 256.0},
    "diskio": {
        "read_mb": 2.0,
        "write_mb": 1.5,
        "read_rate": 0.5,
        "write_rate": 1.0,
    },
}


def test_render_storage_card():
    html = render(
        data=DATA,
        results={},
        tier="system",
        tab="storage",
        machine=MACHINE_STORAGE,
    )
    assert "🧠 RAM" in html
    assert "💾 SD-Karte" in html
    assert "1 GB RAM" in html
    assert "57.5" in html
    assert "SN64G" in html
    assert "zram" in html
    assert "MMC-Fehler" in html
    assert "12.3 MB" in html
    assert "10 Tage" in html
    assert "Desktop (user.slice)" in html
    assert "202.5 MB" in html
    assert "seit Boot" in html
    assert "2.0 MB gelesen" in html
    assert "1.5 MB geschrieben" in html
    assert "0.50 MB/s lesen" in html
    assert "1.00 MB/s schreiben" in html


MACHINE = {
    "system": {
        "hostname": "otterpi",
        "hardware": "Raspberry Pi 4 Model B Rev 1.5 (4 Kerne, 1 GB RAM)",
        "os": "Debian GNU/Linux 13 (trixie)",
        "kernel": "6.18.65+rpt-rpi-v8",
        "boot": "16. December 2026, 01:11 Uhr",
        "uptime": "1 Tag, 21 Stunden, 24 Minuten",
    },
    "kernel_errors": {"count": 0, "last": None},
}


def test_render_system_card():
    html = render(data=DATA, results={}, tier="system", tab="overview", machine=MACHINE)
    assert "Hostname" in html
    assert "otterpi" in html
    assert "Debian GNU/Linux 13 (trixie)" in html
    assert "Kernel-Fehler" in html


MACHINE_NETWORK = {
    "network": {
        "ipv4": "192.168.178.100",
        "ipv6": "2a02:908:1a66:ecc0::1",
        "gateway": "192.168.178.1",
        "mac": "d8:3a:dd:91:f9:71",
        "eth0": "verbunden",
        "wlan0": "blockiert",
        "bluetooth": "blockiert",
    },
    "netdev": {
        "rx_mb": 4.0,
        "tx_mb": 2.0,
        "rx_rate": 1024.0,
        "tx_rate": 512.0,
    },
}


def test_render_network_card():
    html = render(
        data=DATA,
        results={},
        tier="system",
        tab="overview",
        machine=MACHINE_NETWORK,
    )
    assert "🌐 Netzwerk" in html
    assert "192.168.178.100" in html
    assert "lamp-small green" in html
    assert "lamp-small red" in html
    assert "Bluetooth (hci0)" in html
    assert "Traffic seit Boot" in html
    assert "4.0 MB empfangen" in html
    assert "1024.0 KB/s empfangen" in html


MACHINE_PERFORMANCE = {
    "temperature": {"value": 48.7, "status": "ok"},
    "load": {"1": 0.5, "5": 0.4, "15": 0.3, "percent": 12.5, "status": "ok"},
    "cpu": {"percent": 1.5, "status": "ok"},
    "frequency": {
        "current_mhz": 1800,
        "min_mhz": 600,
        "max_mhz": 1800,
        "max_ghz": 1.8,
        "avg_mhz": 795,
        "governor": "ondemand",
    },
}


def test_render_performance_card():
    html = render(
        data=DATA,
        results={},
        tier="system",
        tab="performance",
        machine=MACHINE_PERFORMANCE,
    )
    assert "Leistung" in html
    assert "48.7" in html
    assert "795 MHz Ø" in html
    assert "jetzt: 1800 MHz" in html
    assert "min–max: 600–1800 MHz" in html
    assert "ondemand" in html


def test_render_card_memory():
    data = {
        "groups": {"dienstlich": {"title": "D", "order": 1, "tier": "gateway"}},
        "services": {
            "app": {
                "name": "Test-App",
                "group": "dienstlich",
                "kind": "app",
                "node": "otterpi",
                "unit": "test.service",
            },
        },
    }
    machine = {
        "service_memory": {
            "test.service": {
                "current_mb": 17.2,
                "peak_mb": 71.8,
                "swap_mb": 18.8,
            },
        },
    }
    html = render(data=data, results={}, tier="system", tab="services", machine=machine)
    assert "17.2 MB" in html
    assert "Peak 71.8 MB" in html
    assert "Swap 18.8 MB" in html


def test_render_card_uptime():
    data = {
        "groups": {"dienstlich": {"title": "D", "order": 1, "tier": "gateway"}},
        "services": {
            "app": {
                "name": "Test-App",
                "group": "dienstlich",
                "kind": "app",
                "node": "otterpi",
                "unit": "test.service",
            },
        },
    }
    machine = {
        "service_uptime": {
            "test.service": {"since": "gestern", "hours": 12.5},
        },
    }
    html = render(data=data, results={}, tier="system", tab="services", machine=machine)
    assert "seit 12.5 h" in html


def test_render_card_uptime_days():
    data = {
        "groups": {"dienstlich": {"title": "D", "order": 1, "tier": "gateway"}},
        "services": {
            "app": {
                "name": "Test-App",
                "group": "dienstlich",
                "kind": "app",
                "node": "otterpi",
                "unit": "test.service",
            },
        },
    }
    machine = {
        "service_uptime": {
            "test.service": {"since": "vorgestern", "hours": 45.4},
        },
    }
    html = render(data=data, results={}, tier="system", tab="services", machine=machine)
    assert "seit 1 T 21 h" in html


def test_render_gateway_hides_values():
    data = {
        "groups": {"dienstlich": {"title": "D", "order": 1, "tier": "gateway"}},
        "services": {
            "app": {
                "name": "Test-App",
                "group": "dienstlich",
                "kind": "app",
                "node": "otterpi",
                "unit": "test.service",
            },
        },
    }
    machine = {
        "service_memory": {"test.service": {"current_mb": 17.2}},
        "service_uptime": {"test.service": {"hours": 12.5}},
    }
    html = render(data=data, results={}, machine=machine)
    assert "card-meta" not in html


def test_render_services_shows_all_groups():
    data = {
        "groups": {
            "dienstlich": {"title": "Dienstlich", "order": 1, "tier": "gateway"},
            "dienste": {"title": "Dienste", "order": 4, "tier": "system"},
        },
        "services": {
            "app": {
                "name": "Test-App",
                "group": "dienstlich",
                "kind": "app",
                "node": "otterpi",
                "unit": "app.service",
            },
            "infra": {
                "name": "Test-Infra",
                "group": "dienste",
                "kind": "platform",
                "node": "otterpi",
                "unit": "infra.service",
            },
        },
    }
    machine = {
        "service_memory": {
            "app.service": {"current_mb": 17.2},
            "infra.service": {"current_mb": 5.0},
        },
    }
    html = render(data=data, results={}, tier="system", tab="services", machine=machine)
    assert "Test-App" in html
    assert "Test-Infra" in html
    assert "17.2 MB" in html
    assert "5.0 MB" in html


def test_render_services_hides_buttons():
    data = {
        "groups": {"dienste": {"title": "Dienste", "order": 4, "tier": "system"}},
        "services": {
            "infra": {
                "name": "Test-Infra",
                "group": "dienste",
                "kind": "platform",
                "node": "otterpi",
                "unit": "infra.service",
                "buttons": [
                    {"label": "Admin", "url": "https://x/admin", "style": "admin"},
                ],
            },
        },
    }
    html = render(data=data, results={}, tier="system", tab="services")
    assert "Test-Infra" in html
    assert "card-actions" not in html


def test_render_job_shows_only_peak():
    data = {
        "groups": {"timer": {"title": "Timer", "order": 2, "tier": "system"}},
        "services": {
            "job": {
                "name": "Test-Job",
                "group": "timer",
                "kind": "job",
                "node": "otterpi",
                "unit": "job.service",
            },
        },
    }
    machine = {
        "service_memory": {
            "job.service": {"current_mb": None, "peak_mb": 9.3, "swap_mb": None},
        },
        "service_uptime": {"job.service": {"hours": None}},
    }
    html = render(data=data, results={}, tier="system", tab="services", machine=machine)
    assert "Peak 9.3 MB (Lauf)" in html
    assert "seit" not in html


MACHINE_OVERVIEW = {
    "hardware": {
        "available": True,
        "undervoltage": "ok",
        "freq_limit": "ok",
        "throttle": "ok",
        "temp_limit": "ok",
        "status": "ok",
    },
    "fan": {"status": "ok", "rpm": 1200, "pwm": 40},
    "disk": {
        "mount_mode": "rw",
        "percent": 50,
        "status": "ok",
        "inode_percent": 7,
        "inode_status": "ok",
    },
    "temperature": {"value": 48.7, "status": "ok"},
    "load": {"1": 0.72, "5": 0.22, "15": 0.12, "status": "ok"},
    "ram": {"percent": 57.5, "status": "ok"},
    "swap": {"percent": 43.5, "status": "ok", "state": "aktiv"},
    "cpu": {"percent": 1.5, "status": "ok"},
    "time_sync": {"synced": True},
    "failed_units": {"count": 0, "units": []},
    "kernel_errors": {"count": 0, "last": None},
    "mmc_errors": {"count": 0, "last": None},
}


def test_render_overview_card():
    html = render(
        data=DATA,
        results={"app": {"state": "green"}},
        tier="system",
        tab="overview",
        machine=MACHINE_OVERVIEW,
    )
    assert "Systemstatus" in html
    assert "OK" in html
    assert "Unterspannung" in html
    assert "Root-Dateisystem" in html
    assert "beschreibbar (rw)" in html
    assert "48.7 °C" in html
    assert "1 / 1 aktiv" in html
    assert "Warnungen" in html
    assert "Fehler" in html
    assert "CPU-Auslastung" in html
    assert "MMC-Fehler" in html
    assert "Failed Units" in html
    assert "Kernel-Fehler" in html
    assert "synchronisiert" in html


def test_render_overview_critical():
    machine = dict(MACHINE_OVERVIEW)
    machine["hardware"] = dict(MACHINE_OVERVIEW["hardware"])
    machine["hardware"]["undervoltage"] = "critical"
    machine["hardware"]["status"] = "critical"
    html = render(
        data=DATA,
        results={},
        tier="system",
        tab="overview",
        machine=machine,
    )
    assert "Kritisch" in html
    assert "lamp red" in html


def test_render_overview_service_warn():
    html = render(
        data=DATA,
        results={"app": {"state": "yellow"}},
        tier="system",
        tab="overview",
        machine=MACHINE_OVERVIEW,
    )
    assert "Warnung" in html
    assert "0 / 1 aktiv" in html


def test_render_overview_hardware_missing():
    machine = dict(MACHINE_OVERVIEW)
    machine["hardware"] = {"available": False, "status": "unknown"}
    html = render(
        data=DATA,
        results={},
        tier="system",
        tab="overview",
        machine=machine,
    )
    assert "Unterspannung" not in html
    assert "Hardware" in html


def test_render_overview_root_ro():
    machine = dict(MACHINE_OVERVIEW)
    machine["disk"] = dict(MACHINE_OVERVIEW["disk"])
    machine["disk"]["mount_mode"] = "ro"
    html = render(
        data=DATA,
        results={},
        tier="system",
        tab="overview",
        machine=machine,
    )
    assert "nicht beschreibbar (ro)" in html
    assert "Kritisch" in html


def test_render_overview_swap_inactive():
    machine = dict(MACHINE_OVERVIEW)
    machine["swap"] = dict(MACHINE_OVERVIEW["swap"])
    machine["swap"]["state"] = "inaktiv"
    html = render(
        data=DATA,
        results={},
        tier="system",
        tab="overview",
        machine=machine,
    )
    assert "Warnung" in html


def test_render_services_head():
    html = render(
        data=DATA,
        results={
            "app": {"state": "green"},
            "infra": {"state": "red"},
        },
        tier="system",
        tab="services",
        machine={"failed_units": {"count": 0, "units": []}},
    )
    assert "service-summary" in html
    assert "Gesamt" in html
    assert "keine" in html
    assert "service-failed-list" not in html


def test_render_services_head_lists_units():
    html = render(
        data=DATA,
        results={"app": {"state": "green"}},
        tier="system",
        tab="services",
        machine={
            "failed_units": {
                "count": 2,
                "units": ["foo.service", "bar.service"],
            },
        },
    )
    assert "Failed Units" in html
    assert "foo.service" in html
    assert "bar.service" in html
    assert "service-failed-list" in html


def test_render_storage_card_without_rates():
    machine = dict(MACHINE_STORAGE)
    machine["diskio"] = {
        "read_mb": 2.0,
        "write_mb": 1.5,
        "read_rate": None,
        "write_rate": None,
    }
    html = render(
        data=DATA,
        results={},
        tier="system",
        tab="storage",
        machine=machine,
    )
    assert "2.0 MB gelesen" in html
    assert "MB/s" not in html


def test_render_network_card_without_rates():
    machine = dict(MACHINE_NETWORK)
    machine["netdev"] = {
        "rx_mb": 4.0,
        "tx_mb": 2.0,
        "rx_rate": None,
        "tx_rate": None,
    }
    html = render(
        data=DATA,
        results={},
        tier="system",
        tab="overview",
        machine=machine,
    )
    assert "4.0 MB empfangen" in html
    assert "KB/s" not in html


MACHINE_BACKUPS = {
    "backups": {
        "LoggerPi": {
            "file": "batches_2026-12-17.sql",
            "age_hours": 23.5,
            "size_mb": 66.4,
        },
        "SmartHome": {
            "file": "smarthome_2026-12-17.sql",
            "age_hours": 23.4,
            "size_mb": 15.5,
        },
        "Foodster": {
            "file": "foodster_2026-12-17.sql",
            "age_hours": 23.3,
            "size_mb": 0.0,
        },
    },
}


def test_render_backups_card():
    html = render(
        data=DATA,
        results={},
        tier="system",
        tab="overview",
        machine=MACHINE_BACKUPS,
    )
    assert "💾 Backups" in html
    assert "batches_2026-12-17.sql" in html
    assert "66.4 MB" in html


def test_render_backups_card_missing():
    html = render(
        data=DATA,
        results={},
        tier="system",
        tab="overview",
        machine={"backups": {"LoggerPi": {"file": None}}},
    )
    assert "keine Datei" in html


MACHINE_FAN = {
    "fan": {
        "rpm": 1200,
        "pwm": 40,
        "curve": [
            {"temp": 40, "pwm": 0},
            {"temp": 45, "pwm": 20},
            {"temp": 50, "pwm": 40},
            {"temp": 55, "pwm": 60},
            {"temp": 60, "pwm": 80},
            {"temp": 65, "pwm": 100},
        ],
        "interval": 5,
        "hysteresis": 3,
        "status": "ok",
    },
    "temperature": {"value": 48.7, "status": "ok"},
}


def test_render_fan_card():
    html = render(
        data=DATA,
        results={},
        tier="system",
        tab="performance",
        machine=MACHINE_FAN,
    )
    assert "❄️ Kühlung" in html
    assert "1200 RPM" in html
    assert "Hysterese 3 °C" in html
    assert "Intervall:</b> 5 s" in html
    assert "fan-curve-marker" in html


def test_render_lan_shows_etage_button():
    html = render(data=DATA, results={}, client_ip="192.168.178.50")
    assert "etage-nav" in html
    assert "System →" in html


def test_render_public_hides_etage_button():
    html = render(data=DATA, results={}, client_ip="91.99.98.96")
    assert "etage-nav" not in html


def test_render_system_shows_gateway_button():
    html = render(
        data=DATA,
        results={},
        tier="system",
        tab="overview",
        client_ip="192.168.178.50",
    )
    assert "etage-nav" in html
    assert "← Gateway" in html


def test_render_tabs_on_system():
    html = render(data=DATA, results={}, tier="system", tab="overview")
    assert 'class="tabs"' in html
    assert "Übersicht" in html
    assert "Leistung" in html
    assert "Diagnose" in html
    assert "tab active" in html


def test_render_no_tabs_on_gateway():
    html = render(data=DATA, results={})
    assert 'class="tabs"' not in html


def test_render_overview_card_grid():
    html = render(
        data=DATA,
        results={},
        tier="system",
        tab="overview",
        machine=MACHINE_OVERVIEW,
    )
    assert "card-grid" in html


def test_render_findings():
    data = {
        "groups": {"dienstlich": {"title": "D", "order": 1, "tier": "gateway"}},
        "services": {
            "app": {
                "name": "Test-App",
                "group": "dienstlich",
                "kind": "app",
                "node": "otterpi",
            },
            "infra": {
                "name": "Test-Infra",
                "group": "dienstlich",
                "kind": "app",
                "node": "otterpi",
            },
        },
    }
    html = render(
        data=data,
        results={
            "app": {
                "state": "red",
                "checks": {"unit": {"ok": False, "state": "inactive"}},
            },
            "infra": {
                "state": "green",
                "checks": {"unit": {"ok": True, "state": "active"}},
            },
        },
        tier="system",
        tab="diagnostics",
    )
    assert "Befunde" in html
    assert "Test-App" in html
    assert "unit: inactive" in html
    assert "Test-Infra" not in html


def test_render_findings_empty():
    data = {
        "groups": {"dienstlich": {"title": "D", "order": 1, "tier": "gateway"}},
        "services": {
            "app": {
                "name": "Test-App",
                "group": "dienstlich",
                "kind": "app",
                "node": "otterpi",
            },
        },
    }
    html = render(
        data=data,
        results={"app": {"state": "green", "checks": {}}},
        tier="system",
        tab="diagnostics",
    )
    assert "Keine Befunde" in html


def test_render_history():
    html = render(
        data=DATA,
        results={},
        tier="system",
        tab="diagnostics",
        history=[(1700000000.0, "app", "green", "red")],
    )
    assert "Zustandswechsel" in html
    assert "green → red" in html


def test_render_history_empty():
    html = render(
        data=DATA,
        results={},
        tier="system",
        tab="diagnostics",
        history=[],
    )
    assert "Keine Zustandswechsel" in html


def test_render_findings_log_link():
    data = {
        "groups": {"dienstlich": {"title": "D", "order": 1, "tier": "gateway"}},
        "services": {
            "app": {
                "name": "Test-App",
                "group": "dienstlich",
                "kind": "app",
                "node": "otterpi",
                "unit": "test.service",
            },
        },
    }
    html = render(
        data=data,
        results={
            "app": {
                "state": "red",
                "checks": {"unit": {"ok": False, "state": "inactive"}},
            },
        },
        tier="system",
        tab="diagnostics",
    )
    assert "/system/diagnostics/log?unit=test.service" in html


def test_render_logs_card():
    data = {
        "groups": {"dienstlich": {"title": "D", "order": 1, "tier": "gateway"}},
        "services": {
            "app": {
                "name": "Test-App",
                "group": "dienstlich",
                "kind": "app",
                "node": "otterpi",
                "unit": "test.service",
            },
        },
    }
    html = render(
        data=data,
        results={},
        tier="system",
        tab="diagnostics",
    )
    assert "Logs" in html
    assert 'action="/system/diagnostics/log"' in html
    assert 'value="test.service"' in html
