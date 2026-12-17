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
    assert "lamp yellow" in html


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
    assert "lamp grey" in html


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


def test_render_tab_overview_placeholder():
    html = render(data=DATA, results={}, tier="system", tab="overview")
    assert "Test-Infra" not in html
    assert "machine.py" in html
