from cronlens.explainer import explain_expression


def test_explain_every_minute():
    assert explain_expression("* * * * *") == "Every minute"


def test_explain_every_5_minutes():
    assert explain_expression("*/5 * * * *") == "Every 5 minutes"


def test_explain_daily_at_9_am():
    text = explain_expression("0 9 * * *")
    assert "9:00 AM" in text or "9:00" in text


def test_explain_weekdays_contains_monday_friday():
    text = explain_expression("0 9 * * 1-5")
    assert "Monday" in text
    assert "Friday" in text


def test_explain_1430_contains_230_pm():
    text = explain_expression("30 14 * * *")
    assert "2:30 PM" in text or "14:30" in text


def test_explain_midnight_day_1():
    text = explain_expression("0 0 1 * *")
    assert "midnight" in text.lower()
    assert "day 1" in text.lower() or "1st" in text.lower()


def test_explain_midnight_sunday():
    text = explain_expression("0 0 * * 0")
    assert "Sunday" in text


def test_explain_list_of_weekdays():
    text = explain_expression("15 10 * * 1,3,5")
    assert "Monday" in text
    assert "Wednesday" in text
    assert "Friday" in text


def test_explain_month_day_specific_date():
    text = explain_expression("0 9 1 1 *")
    assert "January" in text
    assert "1" in text


def test_explain_every_2_hours_on_weekdays():
    text = explain_expression("0 */2 * * 1-5")
    assert "Every 2 hours" in text
    assert "Monday" in text


def test_explain_seconds_expression_fallback():
    text = explain_expression("0 */5 * * * *")
    assert "second 0" in text
