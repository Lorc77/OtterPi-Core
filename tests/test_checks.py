from checks import bind_matches, evaluate, parse_age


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
