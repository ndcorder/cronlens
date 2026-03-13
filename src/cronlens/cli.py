"""Command-line interface for CronLens."""

from __future__ import annotations

import sys
from datetime import UTC, datetime

from cronlens.builder import CronLens
from cronlens.explainer import explain_expression
from cronlens.linter import lint_expression
from cronlens.parser import parse_cron
from cronlens.scheduler import next_runs
from cronlens.validator import validate_expression

VERSION = "0.1.0"


HELP_TEXT = """CronLens - Build, explain, validate, and lint cron expressions

Usage:
  cronlens explain "*/5 * * * *"
  cronlens build --every 5m
  cronlens build --daily --at 14:30
  cronlens build --weekly --on monday --at 9:00
  cronlens validate "*/5 * * * *"
  cronlens next "0 9 * * 1-5" --count 10
  cronlens lint "0 9 * * 0" --platform aws
  cronlens --help
  cronlens --version
"""


def main(argv: list[str] | None = None) -> int:
    """Run the cronlens CLI and return process exit code."""
    args = list(argv if argv is not None else sys.argv[1:])

    if not args or args[0] in {"-h", "--help", "help"}:
        print(HELP_TEXT)
        return 0

    if args[0] in {"-v", "--version"}:
        print(VERSION)
        return 0

    command, *rest = args

    try:
        match command:
            case "explain":
                return _cmd_explain(rest)
            case "build":
                return _cmd_build(rest)
            case "validate":
                return _cmd_validate(rest)
            case "next":
                return _cmd_next(rest)
            case "lint":
                return _cmd_lint(rest)
            case _:
                print(f"Unknown command: {command}", file=sys.stderr)
                return 2
    except ValueError as exc:
        print(f"Usage error: {exc}", file=sys.stderr)
        return 2


def _cmd_explain(args: list[str]) -> int:
    if len(args) != 1:
        raise ValueError("explain requires exactly one cron expression")
    print(explain_expression(args[0]))
    return 0


def _cmd_validate(args: list[str]) -> int:
    if len(args) != 1:
        raise ValueError("validate requires exactly one cron expression")

    result = validate_expression(args[0])
    if result.valid:
        print("Valid")
        for warning in result.warnings:
            print(f"warning: {warning}")
        return 0

    print("Invalid")
    for error in result.errors:
        print(f"error: {error}")
    for warning in result.warnings:
        print(f"warning: {warning}")
    return 1


def _cmd_next(args: list[str]) -> int:
    if not args:
        raise ValueError("next requires an expression")

    expression = args[0]
    count = 5

    i = 1
    while i < len(args):
        flag = args[i]
        if flag == "--count":
            if i + 1 >= len(args):
                raise ValueError("--count requires a value")
            count = int(args[i + 1])
            i += 2
            continue
        raise ValueError(f"Unknown flag for next: {flag}")

    runs = next_runs(parse_cron(expression), n=count, after=datetime.now(UTC))
    for run in runs:
        print(run.isoformat())
    return 0


def _cmd_lint(args: list[str]) -> int:
    if not args:
        raise ValueError("lint requires an expression")

    expression = args[0]
    platform = "linux"

    i = 1
    while i < len(args):
        flag = args[i]
        if flag == "--platform":
            if i + 1 >= len(args):
                raise ValueError("--platform requires a value")
            platform = args[i + 1]
            i += 2
            continue
        raise ValueError(f"Unknown flag for lint: {flag}")

    warnings = lint_expression(expression, platform)
    if not warnings:
        print("No lint warnings")
        return 0

    for warning in warnings:
        print(f"{warning.severity}: [{warning.platform}] {warning.message}")

    if any(w.severity in {"warning", "error"} for w in warnings):
        return 1
    return 0


def _cmd_build(args: list[str]) -> int:
    if not args:
        raise ValueError("build requires flags")

    builder = None
    every_spec: str | None = None
    daily = False
    weekly = False
    at: tuple[int, int] | None = None
    on: str | None = None

    i = 0
    while i < len(args):
        flag = args[i]
        if flag == "--every":
            if i + 1 >= len(args):
                raise ValueError("--every requires a value like 5m")
            every_spec = args[i + 1]
            i += 2
            continue
        if flag == "--daily":
            daily = True
            i += 1
            continue
        if flag == "--weekly":
            weekly = True
            i += 1
            continue
        if flag == "--at":
            if i + 1 >= len(args):
                raise ValueError("--at requires HH:MM")
            at = _parse_time(args[i + 1])
            i += 2
            continue
        if flag == "--on":
            if i + 1 >= len(args):
                raise ValueError("--on requires a day name")
            on = args[i + 1]
            i += 2
            continue
        raise ValueError(f"Unknown build flag: {flag}")

    modes = sum(bool(x) for x in [every_spec, daily, weekly])
    if modes != 1:
        raise ValueError("choose exactly one of --every, --daily, or --weekly")

    if every_spec:
        builder = _build_from_every(every_spec)
    elif daily:
        builder = CronLens.daily
    elif weekly:
        builder = CronLens.weekly

    if builder is None:
        raise ValueError("unable to create builder")

    if on:
        builder = builder.on(on)

    if at is not None:
        hour, minute = at
        builder = builder.at(hour, minute)

    print(builder.build())
    return 0


def _build_from_every(spec: str):
    number_text = "".join(ch for ch in spec if ch.isdigit())
    unit_text = "".join(ch for ch in spec if ch.isalpha()).lower()

    if not number_text or not unit_text:
        raise ValueError("--every expects value like 5m, 2h, 3d")

    interval = int(number_text)
    if interval <= 0:
        raise ValueError("--every interval must be positive")

    if unit_text in {"m", "min", "minute", "minutes"}:
        return CronLens.every(interval).minutes
    if unit_text in {"h", "hr", "hour", "hours"}:
        return CronLens.every(interval).hours
    if unit_text in {"d", "day", "days"}:
        return CronLens.every(interval).days

    raise ValueError(f"Unsupported unit in --every: {unit_text}")


def _parse_time(text: str) -> tuple[int, int]:
    if ":" not in text:
        raise ValueError("time must be HH:MM")
    hour_text, minute_text = text.split(":", 1)
    if not (hour_text.isdigit() and minute_text.isdigit()):
        raise ValueError("time must be numeric HH:MM")

    hour = int(hour_text)
    minute = int(minute_text)
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError("time must be within 00:00 to 23:59")
    return hour, minute


if __name__ == "__main__":
    raise SystemExit(main())
