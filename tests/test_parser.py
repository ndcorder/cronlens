import pytest

from cronlens.parser import parse_cron


def test_parse_5_field_expression():
    expr = parse_cron("*/5 * * * *")
    assert expr.second is None
    assert expr.minute == "*/5"
    assert expr.hour == "*"
    assert expr.day_of_week == "*"


def test_parse_6_field_expression():
    expr = parse_cron("0 */5 * * * *")
    assert expr.second == "0"
    assert expr.minute == "*/5"


def test_parse_rejects_3_fields():
    with pytest.raises(ValueError):
        parse_cron("* * *")


def test_parse_rejects_8_fields():
    with pytest.raises(ValueError):
        parse_cron("* * * * * * * *")


def test_parse_complex_ranges_lists_steps():
    expr = parse_cron("15,30 9-17 */2 1,6,12 1-5")
    assert str(expr) == "15,30 9-17 */2 1,6,12 1-5"


def test_parse_rejects_empty_string():
    with pytest.raises(ValueError):
        parse_cron("   ")
