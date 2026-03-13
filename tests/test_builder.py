from cronlens import CronLens


def test_every_5_minutes():
    assert str(CronLens.every(5).minutes) == "*/5 * * * *"


def test_every_2_hours():
    assert str(CronLens.every(2).hours) == "0 */2 * * *"


def test_daily_at_time():
    assert str(CronLens.daily.at(14, 30)) == "30 14 * * *"


def test_weekly_on_monday_at_9():
    assert str(CronLens.weekly.on("monday").at(9, 0)) == "0 9 * * 1"


def test_monthly_on_day_one_midnight():
    assert str(CronLens.monthly.on_day(1).at(0, 0)) == "0 0 1 * *"


def test_hourly_property():
    assert str(CronLens.hourly) == "0 * * * *"


def test_every_2_hours_on_weekdays():
    assert str(CronLens.every(2).hours.on_weekdays()) == "0 */2 * * 1-5"


def test_daily_on_weekdays():
    assert str(CronLens.daily.at(9, 0).on_weekdays()) == "0 9 * * 1-5"


def test_every_15_minutes_between_hours():
    assert str(CronLens.every(15).minutes.between_hours(9, 17)) == "*/15 9-17 * * *"


def test_yearly_month_day_at_time():
    assert str(CronLens.yearly.in_month(6).on_day(15).at(12, 0)) == "0 12 15 6 *"


def test_on_weekends_returns_weekend_days():
    assert str(CronLens.daily.at(10, 0).on_weekends()).endswith(" 0,6")


def test_build_method_matches_str():
    builder = CronLens.every(10).minutes
    assert builder.build() == str(builder)


def test_builder_delegates_validate_explain_next_lint():
    builder = CronLens.every(5).minutes
    assert builder.validate().valid is True
    assert builder.explain() == "Every 5 minutes"
    assert len(builder.next(2)) == 2
    assert builder.lint("linux") == []
