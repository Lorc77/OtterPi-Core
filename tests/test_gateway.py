from gateway import _option


def test_option_selected():
    html = _option("1h", "1 Stunde", "1h")
    assert 'value="1h" selected' in html
    assert "1 Stunde" in html


def test_option_not_selected():
    html = _option("6h", "6 Stunden", "1h")
    assert 'value="6h"' in html
    assert "selected" not in html
