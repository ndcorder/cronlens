from cronlens.linter import lint_expression


def test_aws_warns_for_zero_sunday_numbering():
    warnings = lint_expression("0 9 * * 0", "aws")
    assert any("0=Sunday" in warning.message for warning in warnings)


def test_github_warns_for_dow_7():
    warnings = lint_expression("0 9 * * 7", "github_actions")
    assert any("value 7" in warning.message for warning in warnings)


def test_seconds_field_warns_on_linux():
    warnings = lint_expression("0 0 9 * * *", "linux")
    assert any("Seconds field" in warning.message for warning in warnings)


def test_standard_five_field_linux_has_no_warnings():
    warnings = lint_expression("0 9 * * 1-5", "linux")
    assert warnings == []


def test_standard_five_field_kubernetes_has_no_warnings():
    warnings = lint_expression("0 9 * * 1-5", "kubernetes")
    assert warnings == []


def test_field_count_mismatch_for_aws():
    warnings = lint_expression("0 9 * * *", "aws_eventbridge")
    assert any("Field count mismatch" in warning.message for warning in warnings)


def test_non_standard_extension_warned_on_linux():
    warnings = lint_expression("0 9 L * *", "linux")
    assert any("Non-standard extensions" in warning.message for warning in warnings)


def test_non_standard_extension_allowed_on_quartz():
    warnings = lint_expression("0 0 9 L * ?", "quartz")
    assert not any("Non-standard extensions" in warning.message for warning in warnings)


def test_unknown_platform_returns_error_warning():
    warnings = lint_expression("0 9 * * *", "unknown_platform")
    assert len(warnings) == 1
    assert warnings[0].severity == "error"
