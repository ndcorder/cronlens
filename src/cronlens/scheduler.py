"""Compute upcoming run times for cron expressions."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from cronlens.models import CronExpression
from cronlens.parser import parse_cron


def next_runs(
    expr: CronExpression | str,
    n: int = 5,
    after: datetime | None = None,
) -> list[datetime]:
    """Return next ``n`` matching datetimes in UTC."""
    if n <= 0:
        return []

    cron = parse_cron(expr) if isinstance(expr, str) else expr

    start = after.astimezone(UTC) if after is not None else datetime.now(UTC)
    candidate = start.replace(second=0, microsecond=0) + timedelta(minutes=1)
    limit = start + timedelta(days=366 * 4)

    results: list[datetime] = []

    while candidate <= limit and len(results) < n:
        if not _matches(cron.month, candidate.month, "month"):
            candidate = _jump_to_next_month(candidate)
            continue

        if not _day_matches(cron, candidate):
            candidate = _jump_to_next_day(candidate)
            continue

        if not _matches(cron.hour, candidate.hour, "hour"):
            candidate = _jump_to_next_hour(candidate)
            continue

        if not _matches(cron.minute, candidate.minute, "minute"):
            candidate += timedelta(minutes=1)
            continue

        if cron.second is not None and not _matches(cron.second, candidate.second, "second"):
            candidate += timedelta(minutes=1)
            continue

        results.append(candidate)
        candidate += timedelta(minutes=1)

    return results


def _jump_to_next_month(dt: datetime) -> datetime:
    year = dt.year
    month = dt.month + 1
    if month > 12:
        month = 1
        year += 1
    return dt.replace(year=year, month=month, day=1, hour=0, minute=0, second=0, microsecond=0)


def _jump_to_next_day(dt: datetime) -> datetime:
    return (dt + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)


def _jump_to_next_hour(dt: datetime) -> datetime:
    return (dt + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)


def _day_matches(cron: CronExpression, dt: datetime) -> bool:
    dom_match = _matches(cron.day_of_month, dt.day, "day_of_month")
    dow = (dt.weekday() + 1) % 7  # Monday=1 ... Saturday=6, Sunday=0
    dow_match = _matches(cron.day_of_week, dow, "day_of_week")

    if cron.day_of_month == "*" and cron.day_of_week == "*":
        return True
    if cron.day_of_month == "*":
        return dow_match
    if cron.day_of_week == "*":
        return dom_match

    # Vixie cron semantics: DOM and DOW are OR when both are restricted.
    return dom_match or dow_match


def _matches(token: str, value: int, field: str) -> bool:
    if token == "*":
        return True

    for part in token.split(","):
        if _part_matches(part.strip(), value, field):
            return True
    return False


def _part_matches(part: str, value: int, field: str) -> bool:
    if not part:
        return False

    if "/" in part:
        base, step_text = part.split("/", 1)
        if not step_text.isdigit() or int(step_text) <= 0:
            return False
        step = int(step_text)

        if base == "*":
            return _step_match_all(value, step, field)

        if "-" in base:
            start_text, end_text = base.split("-", 1)
            if not (start_text.isdigit() and end_text.isdigit()):
                return False
            start, end = int(start_text), int(end_text)
            return start <= value <= end and ((value - start) % step == 0)

        if base.isdigit():
            start = int(base)
            return value >= start and ((value - start) % step == 0)

        return False

    if "-" in part:
        start_text, end_text = part.split("-", 1)
        if not (start_text.isdigit() and end_text.isdigit()):
            return False
        start, end = int(start_text), int(end_text)
        if field == "day_of_week" and end == 7 and value == 0:
            return start <= 7
        return start <= value <= end

    if not part.isdigit():
        return False

    part_value = int(part)
    if field == "day_of_week" and part_value == 7:
        return value in {0, 7}
    return value == part_value


def _step_match_all(value: int, step: int, field: str) -> bool:
    if field in {"day_of_month", "month"}:
        return (value - 1) % step == 0
    return value % step == 0
