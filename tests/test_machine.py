import machine


def _zone(tmp_path, value):
    zone = tmp_path / "class/thermal/thermal_zone0"
    zone.mkdir(parents=True)
    (zone / "temp").write_text(value, encoding="utf-8")


def test_temperature_ok(tmp_path, monkeypatch):
    _zone(tmp_path, "52000\n")
    monkeypatch.setattr(machine, "SYS", tmp_path)
    result = machine.collect({"temp_warn": 65, "temp_crit": 80})
    assert result["temperature"]["value"] == 52.0
    assert result["temperature"]["status"] == "ok"


def test_temperature_warn(tmp_path, monkeypatch):
    _zone(tmp_path, "70000\n")
    monkeypatch.setattr(machine, "SYS", tmp_path)
    result = machine.collect({"temp_warn": 65, "temp_crit": 80})
    assert result["temperature"]["status"] == "warn"


def test_temperature_critical(tmp_path, monkeypatch):
    _zone(tmp_path, "85000\n")
    monkeypatch.setattr(machine, "SYS", tmp_path)
    result = machine.collect({"temp_warn": 65, "temp_crit": 80})
    assert result["temperature"]["status"] == "critical"


def test_temperature_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(machine, "SYS", tmp_path)
    result = machine.collect({"temp_warn": 65, "temp_crit": 80})
    assert result["temperature"]["status"] == "unknown"
