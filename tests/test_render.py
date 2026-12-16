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
