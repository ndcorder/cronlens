from cronlens.cli import main


def test_cli_explain_outputs_text(capsys):
    code = main(["explain", "*/5 * * * *"])
    out = capsys.readouterr().out
    assert code == 0
    assert "Every 5 minutes" in out


def test_cli_validate_valid_expression(capsys):
    code = main(["validate", "*/5 * * * *"])
    out = capsys.readouterr().out
    assert code == 0
    assert "Valid" in out


def test_cli_validate_invalid_expression(capsys):
    code = main(["validate", "*/0 * * * *"])
    out = capsys.readouterr().out
    assert code == 1
    assert "Invalid" in out


def test_cli_next_outputs_requested_count(capsys):
    code = main(["next", "0 9 * * 1-5", "--count", "4"])
    out = capsys.readouterr().out.strip().splitlines()
    assert code == 0
    assert len(out) == 4


def test_cli_lint_command_warns_and_nonzero(capsys):
    code = main(["lint", "0 9 * * 0", "--platform", "aws"])
    out = capsys.readouterr().out
    assert code == 1
    assert "warning" in out.lower() or "error" in out.lower()


def test_cli_build_every_5m(capsys):
    code = main(["build", "--every", "5m"])
    out = capsys.readouterr().out.strip()
    assert code == 0
    assert out == "*/5 * * * *"


def test_cli_build_daily_at(capsys):
    code = main(["build", "--daily", "--at", "14:30"])
    out = capsys.readouterr().out.strip()
    assert code == 0
    assert out == "30 14 * * *"


def test_cli_build_weekly_on_day_at(capsys):
    code = main(["build", "--weekly", "--on", "monday", "--at", "9:00"])
    out = capsys.readouterr().out.strip()
    assert code == 0
    assert out == "0 9 * * 1"


def test_cli_help(capsys):
    code = main(["--help"])
    out = capsys.readouterr().out
    assert code == 0
    assert "Usage:" in out
