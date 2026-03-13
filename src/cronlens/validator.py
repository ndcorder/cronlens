"""Cron expression validator."""

from __future__ import annotations

import re
from dataclasses import dataclass

from cronlens.models import CronExpression, ValidationResult
from cronlens.parser import parse_cron

_ALLOWED_PATTERN = re.compile(r"^[0-9*/,\-]+$")


@dataclass(frozen=True)
class _FieldSpec:
    min_value: int
    max_value: int


_FIELD_SPECS: dict[str, _FieldSpec] = {
    "second": _FieldSpec(0, 59),
    "minute": _FieldSpec(0, 59),
    "hour": _FieldSpec(0, 23),
    "day_of_month": _FieldSpec(1, 31),
    "month": _FieldSpec(1, 12),
    "day_of_week": _FieldSpec(0, 7),
}


def validate_expression(expr: CronExpression | str) -> ValidationResult:
    """Validate a cron expression and return errors/warnings."""
    errors: list[str] = []
    warnings: list[str] = []

    cron: CronExpression
    if isinstance(expr, CronExpression):
        cron = expr
    else:
        try:
            cron = parse_cron(expr)
        except ValueError as exc:
            return ValidationResult(valid=False, errors=[str(exc)])

    field_values: list[tuple[str, str]] = []
    if cron.second is not None:
        field_values.append(("second", cron.second))
    field_values.extend(
        [
            ("minute", cron.minute),
            ("hour", cron.hour),
            ("day_of_month", cron.day_of_month),
            ("month", cron.month),
            ("day_of_week", cron.day_of_week),
        ]
    )

    for field_name, token in field_values:
        spec = _FIELD_SPECS[field_name]
        _validate_field(token, field_name, spec.min_value, spec.max_value, errors)

    _add_calendar_warnings(cron, warnings)

    return ValidationResult(valid=not errors, errors=errors, warnings=warnings)


def _validate_field(
    token: str,
    field_name: str,
    min_value: int,
    max_value: int,
    errors: list[str],
) -> None:
    if token == "*":
        return

    if not _ALLOWED_PATTERN.match(token):
        errors.append(f"Invalid characters in {field_name}: {token!r}")
        return

    for part in token.split(","):
        if not part:
            errors.append(f"Empty segment in {field_name}: {token!r}")
            continue
        _validate_segment(part, field_name, min_value, max_value, errors)


def _validate_segment(
    part: str,
    field_name: str,
    min_value: int,
    max_value: int,
    errors: list[str],
) -> None:
    if "/" in part:
        base, step_text = part.split("/", 1)
        if not step_text.isdigit() or int(step_text) <= 0:
            errors.append(f"Invalid step in {field_name}: {part!r}")
            return
        step = int(step_text)
        if step <= 0:
            errors.append(f"Step must be positive in {field_name}: {part!r}")
            return

        if base == "*":
            return
        if "-" in base:
            _validate_range(base, field_name, min_value, max_value, errors)
            return
        if base.isdigit():
            value = int(base)
            _validate_numeric(value, field_name, min_value, max_value, errors)
            return

        errors.append(f"Invalid step base in {field_name}: {part!r}")
        return

    if "-" in part:
        _validate_range(part, field_name, min_value, max_value, errors)
        return

    if not part.isdigit():
        errors.append(f"Invalid value in {field_name}: {part!r}")
        return

    value = int(part)
    _validate_numeric(value, field_name, min_value, max_value, errors)


def _validate_range(
    part: str,
    field_name: str,
    min_value: int,
    max_value: int,
    errors: list[str],
) -> None:
    left, right = part.split("-", 1)
    if not left.isdigit() or not right.isdigit():
        errors.append(f"Invalid range in {field_name}: {part!r}")
        return

    start = int(left)
    end = int(right)
    if start > end:
        errors.append(f"Range start must be <= end in {field_name}: {part!r}")

    _validate_numeric(start, field_name, min_value, max_value, errors)
    _validate_numeric(end, field_name, min_value, max_value, errors)


def _validate_numeric(
    value: int,
    field_name: str,
    min_value: int,
    max_value: int,
    errors: list[str],
) -> None:
    if not (min_value <= value <= max_value):
        errors.append(
            f"Out-of-range value in {field_name}: {value} (expected {min_value}-{max_value})"
        )


def _expand_simple_token(token: str) -> set[int] | None:
    """Expand simple numeric tokens into concrete values.

    Returns ``None`` if token cannot be expanded cheaply.
    """
    if token == "*":
        return None

    values: set[int] = set()
    for part in token.split(","):
        if part.isdigit():
            values.add(int(part))
            continue
        if "-" in part and "/" not in part:
            start_text, end_text = part.split("-", 1)
            if start_text.isdigit() and end_text.isdigit():
                values.update(range(int(start_text), int(end_text) + 1))
                continue
        return None
    return values


def _add_calendar_warnings(cron: CronExpression, warnings: list[str]) -> None:
    dom_values = _expand_simple_token(cron.day_of_month)
    month_values = _expand_simple_token(cron.month)

    if not dom_values or not month_values:
        return

    short_30 = {4, 6, 9, 11}

    for day in sorted(dom_values):
        if day == 31 and short_30.intersection(month_values):
            warnings.append(
                "Day 31 used with a month that has only 30 days (Apr, Jun, Sep, Nov)"
            )
            break

    if any(day >= 30 for day in dom_values) and 2 in month_values:
        warnings.append("Day 30 or 31 used with February")

    if 29 in dom_values and 2 in month_values:
        warnings.append("February 29 schedule only runs on leap years")
