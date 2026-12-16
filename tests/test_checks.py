import os
import sqlite3
import time
from datetime import UTC, datetime

import checks
from checks import bind_matches, check_heartbeat, evaluate, parse_age
from validate_registry import load_registry


def test_bind_matches_local():
    assert bind_matches("127.0.0.1", "127.0.0.1:4430") is True


def test_bind_matches_wildcard():
    assert bind_matches("127.0.0.1", "*:4430") is False


def test_bind_matches_all_interfaces():
    assert bind_matches("0.0.0.0", "*:4430") is True


def test_parse_age_minutes():
    assert parse_age("30m") == 1800


def test_parse_age_hours():
    assert parse_age("2h") == 7200


def test_evaluate_without_checks_is_grey():
    assert evaluate({})["state"] == "grey"


def fake_run_factory(
    ss_output="LISTEN 0 511 127.0.0.1:4430 0.0.0.0:*", unit_state="active"
):
    def fake_run(cmd, timeout=5):
        if cmd[0] == "systemctl" and cmd[1] == "is-active":
            return 0, unit_state
        if cmd[0] == "systemctl" and cmd[1] == "show":
            return 0, "success"
        if cmd[0] == "ss":
            return 0, ss_output
        if cmd[0] == "journalctl":
            return 0, ""
        if cmd[0] == "curl":
            return 0, "200"
        return 127, ""

    return fake_run


def test_evaluate_green(monkeypatch):
    monkeypatch.setattr(checks, "run", fake_run_factory())
    checks._JOURNAL_CACHE.clear()
    result = evaluate({"unit": "test.service", "port": 4430, "bind": "127.0.0.1"})
    assert result["state"] == "green"


def test_evaluate_yellow_bind(monkeypatch):
    monkeypatch.setattr(
        checks, "run", fake_run_factory(ss_output="LISTEN 0 511 *:4430 *:*")
    )
    checks._JOURNAL_CACHE.clear()
    result = evaluate({"unit": "test.service", "port": 4430, "bind": "127.0.0.1"})
    assert result["state"] == "yellow"


def test_evaluate_red_unit(monkeypatch):
    monkeypatch.setattr(checks, "run", fake_run_factory(unit_state="inactive"))
    checks._JOURNAL_CACHE.clear()
    result = evaluate({"unit": "test.service"})
    assert result["state"] == "red"


def test_check_heartbeat_sqlite(tmp_path):
    db = tmp_path / "test.sqlite3"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE batches (created_at TEXT)")
    con.execute("INSERT INTO batches VALUES (?)", (datetime.now(UTC).isoformat(),))
    con.commit()
    con.close()

    result = check_heartbeat(
        {
            "heartbeat": "sqlite_max",
            "heartbeat_target": f"{db}:batches:created_at",
            "max_age": "30m",
        }
    )
    assert result is not None
    assert result["ok"] is True


def test_check_heartbeat_file_age_ok(tmp_path):
    f = tmp_path / "heartbeat"
    f.write_text("x")
    result = check_heartbeat(
        {
            "heartbeat": "file_age",
            "heartbeat_target": str(f),
            "max_age": "30m",
        }
    )
    assert result is not None
    assert result["ok"] is True


def test_check_heartbeat_file_age_stale(tmp_path):
    f = tmp_path / "heartbeat"
    f.write_text("x")
    old = time.time() - 3600
    os.utime(f, (old, old))
    result = check_heartbeat(
        {
            "heartbeat": "file_age",
            "heartbeat_target": str(f),
            "max_age": "30m",
        }
    )
    assert result is not None
    assert result["ok"] is False


def test_check_journal_cache(monkeypatch):
    calls = []

    def fake_run(cmd, timeout=5):
        calls.append(cmd)
        return 0, ""

    monkeypatch.setattr(checks, "run", fake_run)
    checks._JOURNAL_CACHE.clear()
    svc = {"unit": "test.service"}
    checks.check_journal(svc)
    checks.check_journal(svc)
    assert len(calls) == 1


def test_load_registry(tmp_path):
    (tmp_path / "services.toml").write_text(
        '[services.x]\nname = "X"\n', encoding="utf-8"
    )
    data, files = load_registry(tmp_path)
    assert data["services"]["x"]["name"] == "X"
    assert len(files) == 1
