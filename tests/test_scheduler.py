from datetime import UTC, datetime, timedelta

from cronlens.scheduler import next_runs


BASE = datetime(2025, 1, 1, 8, 34, tzinfo=UTC)


def test_every_minute_runs_are_one_minute_apart():
    runs = next_runs("* * * * *", n=3, after=BASE)
    assert len(runs) == 3
    assert runs[1] - runs[0] == timedelta(minutes=1)
    assert runs[2] - runs[1] == timedelta(minutes=1)


def test_hourly_runs_are_one_hour_apart():
    runs = next_runs("0 * * * *", n=3, after=BASE)
    assert len(runs) == 3
    assert runs[1] - runs[0] == timedelta(hours=1)


def test_daily_nine_am_runs_at_nine():
    runs = next_runs("0 9 * * *", n=3, after=BASE)
    assert all(run.hour == 9 and run.minute == 0 for run in runs)


def test_weekday_schedule_skips_weekends():
    friday = datetime(2025, 1, 3, 10, 0, tzinfo=UTC)  # Friday
    runs = next_runs("0 9 * * 1-5", n=4, after=friday)
    assert len(runs) == 4
    assert all(((run.weekday() + 1) % 7) in {1, 2, 3, 4, 5} for run in runs)


def test_n_parameter_controls_count():
    runs = next_runs("* * * * *", n=7, after=BASE)
    assert len(runs) == 7


def test_returns_list_of_datetimes():
    runs = next_runs("* * * * *", n=2, after=BASE)
    assert isinstance(runs, list)
    assert all(isinstance(run, datetime) for run in runs)


def test_results_are_chronological():
    runs = next_runs("*/15 * * * *", n=10, after=BASE)
    assert runs == sorted(runs)


def test_empty_when_n_is_zero():
    assert next_runs("* * * * *", n=0, after=BASE) == []


def test_month_filter_jumps_forward():
    runs = next_runs("0 0 1 6 *", n=2, after=datetime(2025, 1, 2, 0, 0, tzinfo=UTC))
    assert runs[0].month == 6
    assert runs[0].day == 1
