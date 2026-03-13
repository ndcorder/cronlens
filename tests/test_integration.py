from datetime import datetime

from cronlens import CronLens


def test_full_round_trip_build_explain_validate_next():
    expr = CronLens.every(5).minutes
    text = str(expr)
    parsed = CronLens(text)

    assert parsed.validate().valid is True
    assert "Every 5 minutes" in parsed.explain()
    assert len(parsed.next(3)) == 3


def test_cronlens_instance_explain_works():
    assert CronLens("*/5 * * * *").explain() == "Every 5 minutes"


def test_cronlens_instance_validate_true():
    assert CronLens("*/5 * * * *").validate().valid is True


def test_cronlens_instance_next_count():
    runs = CronLens("*/5 * * * *").next(3)
    assert len(runs) == 3


def test_cronlens_instance_lint_linux_empty():
    assert CronLens("*/5 * * * *").lint("linux") == []


def test_cronlens_str_round_trip():
    cron = CronLens("0 9 * * 1-5")
    assert str(cron) == "0 9 * * 1-5"


def test_builder_next_accepts_after_argument():
    after = datetime.fromisoformat("2025-01-01T00:00:00+00:00")
    runs = CronLens.every(30).minutes.next(2, after=after)
    assert len(runs) == 2
    assert runs[0] > after
