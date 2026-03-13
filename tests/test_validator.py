from cronlens.validator import validate_expression


def test_valid_standard_expression_is_valid():
    result = validate_expression("*/5 * * * *")
    assert result.valid is True
    assert result.errors == []


def test_invalid_zero_step_rejected():
    result = validate_expression("*/0 * * * *")
    assert result.valid is False
    assert any("Invalid step" in err for err in result.errors)


def test_minute_out_of_range_rejected():
    result = validate_expression("60 * * * *")
    assert result.valid is False
    assert any("minute" in err for err in result.errors)


def test_hour_out_of_range_rejected():
    result = validate_expression("0 25 * * *")
    assert result.valid is False
    assert any("hour" in err for err in result.errors)


def test_day_of_month_out_of_range_rejected():
    result = validate_expression("0 0 32 * *")
    assert result.valid is False


def test_month_out_of_range_rejected():
    result = validate_expression("0 0 * 13 *")
    assert result.valid is False


def test_day_of_week_out_of_range_rejected():
    result = validate_expression("0 0 * * 8")
    assert result.valid is False


def test_invalid_characters_detected():
    result = validate_expression("0 0 * * MON")
    assert result.valid is False
    assert any("Invalid characters" in err for err in result.errors)


def test_range_start_greater_than_end_rejected():
    result = validate_expression("0 10-5 * * *")
    assert result.valid is False
    assert any("start must be <= end" in err for err in result.errors)


def test_empty_expression_invalid():
    result = validate_expression("")
    assert result.valid is False


def test_february_30_warning():
    result = validate_expression("0 0 30 2 *")
    assert result.valid is True
    assert any("February" in warning for warning in result.warnings)


def test_february_29_leap_year_warning():
    result = validate_expression("0 0 29 2 *")
    assert result.valid is True
    assert any("leap years" in warning for warning in result.warnings)
