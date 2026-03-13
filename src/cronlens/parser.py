"""Cron string parser."""

from cronlens.models import CronExpression


def parse_cron(expression: str) -> CronExpression:
    """Parse cron text into a ``CronExpression``.

    Supports 5-field and 6-field (seconds first) formats.
    """
    text = expression.strip()
    if not text:
        raise ValueError("Cron expression cannot be empty")

    fields = text.split()
    if len(fields) == 5:
        minute, hour, day_of_month, month, day_of_week = fields
        return CronExpression(
            minute=minute,
            hour=hour,
            day_of_month=day_of_month,
            month=month,
            day_of_week=day_of_week,
            second=None,
        )

    if len(fields) == 6:
        second, minute, hour, day_of_month, month, day_of_week = fields
        return CronExpression(
            second=second,
            minute=minute,
            hour=hour,
            day_of_month=day_of_month,
            month=month,
            day_of_week=day_of_week,
        )

    raise ValueError(
        f"Cron expression must have 5 or 6 fields, got {len(fields)}: {expression!r}"
    )
