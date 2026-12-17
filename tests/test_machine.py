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


def _loadavg(tmp_path, value):
    (tmp_path / "loadavg").write_text(value, encoding="utf-8")


def test_load_ok(tmp_path, monkeypatch):
    _loadavg(tmp_path, "0.50 0.40 0.30 1/100 12345\n")
    monkeypatch.setattr(machine, "PROC", tmp_path)
    monkeypatch.setattr(machine.os, "cpu_count", lambda: 4)
    result = machine.collect({"load_warn": 50, "load_crit": 87.5})
    assert result["load"]["1"] == 0.5
    assert result["load"]["status"] == "ok"


def test_load_warn(tmp_path, monkeypatch):
    _loadavg(tmp_path, "2.50 2.00 1.50 1/100 12345\n")
    monkeypatch.setattr(machine, "PROC", tmp_path)
    monkeypatch.setattr(machine.os, "cpu_count", lambda: 4)
    result = machine.collect({"load_warn": 50, "load_crit": 87.5})
    assert result["load"]["status"] == "warn"


def test_load_critical(tmp_path, monkeypatch):
    _loadavg(tmp_path, "3.80 3.50 3.00 1/100 12345\n")
    monkeypatch.setattr(machine, "PROC", tmp_path)
    monkeypatch.setattr(machine.os, "cpu_count", lambda: 4)
    result = machine.collect({"load_warn": 50, "load_crit": 87.5})
    assert result["load"]["status"] == "critical"


def test_load_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(machine, "PROC", tmp_path)
    result = machine.collect({"load_warn": 50, "load_crit": 87.5})
    assert result["load"]["status"] == "unknown"


def test_cpu_first_call(tmp_path, monkeypatch):
    (tmp_path / "stat").write_text("cpu  100 0 100 800 0 0 0 0 0 0\n", encoding="utf-8")
    monkeypatch.setattr(machine, "PROC", tmp_path)
    state = {}
    result = machine.collect({"cpu_warn": 80, "cpu_crit": 95}, state)
    assert result["cpu"]["percent"] is None
    assert result["cpu"]["status"] == "unknown"


def test_cpu_second_call(tmp_path, monkeypatch):
    stat = tmp_path / "stat"
    stat.write_text("cpu  100 0 100 800 0 0 0 0 0 0\n", encoding="utf-8")
    monkeypatch.setattr(machine, "PROC", tmp_path)
    state = {}
    machine.collect({"cpu_warn": 80, "cpu_crit": 95}, state)
    stat.write_text("cpu  200 0 200 1600 0 0 0 0 0 0\n", encoding="utf-8")
    result = machine.collect({"cpu_warn": 80, "cpu_crit": 95}, state)
    assert result["cpu"]["percent"] == 20.0
    assert result["cpu"]["status"] == "ok"


def _meminfo(tmp_path, total, available):
    (tmp_path / "meminfo").write_text(
        f"MemTotal:       {total} kB\n"
        f"MemFree:        {total // 4} kB\n"
        f"MemAvailable:   {available} kB\n",
        encoding="utf-8",
    )


def test_ram_ok(tmp_path, monkeypatch):
    _meminfo(tmp_path, 949616, 400000)
    monkeypatch.setattr(machine, "PROC", tmp_path)
    result = machine.collect({"ram_warn": 70, "ram_crit": 85})
    assert result["ram"]["total_mb"] == 927
    assert result["ram"]["status"] == "ok"


def test_ram_warn(tmp_path, monkeypatch):
    _meminfo(tmp_path, 949616, 200000)
    monkeypatch.setattr(machine, "PROC", tmp_path)
    result = machine.collect({"ram_warn": 70, "ram_crit": 85})
    assert result["ram"]["status"] == "warn"


def test_ram_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(machine, "PROC", tmp_path)
    result = machine.collect({"ram_warn": 70, "ram_crit": 85})
    assert result["ram"]["status"] == "unknown"
