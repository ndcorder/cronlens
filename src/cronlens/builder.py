"""Fluent builder and high-level CronLens API."""

from __future__ import annotations

from datetime import datetime

from cronlens.explainer import explain_expression
from cronlens.linter import lint_expression
from cronlens.models import CronExpression, LintWarning, ValidationResult
from cronlens.parser import parse_cron
from cronlens.scheduler import next_runs
from cronlens.validator import validate_expression

_DAY_NAME_TO_NUM = {
    "sunday": 0,
    "monday": 1,
    "tuesday": 2,
    "wednesday": 3,
    "thursday": 4,
    "friday": 5,
    "saturday": 6,
}


class CronBuilder:
    """Fluent builder for cron expressions."""

    def __init__(self, every_value: int | None = None) -> None:
        self._minute = "*"
        self._hour = "*"
        self._day_of_month = "*"
        self._month = "*"
        self._day_of_week = "*"
        self._every_value = every_value

    @property
    def minutes(self) -> CronBuilder:
        """Build an every-N-minutes schedule."""
        value = self._require_every()
        self._minute = f"*/{value}"
        self._hour = "*"
        self._day_of_month = "*"
        self._month = "*"
        self._day_of_week = "*"
        return self

    @property
    def hours(self) -> CronBuilder:
        """Build an every-N-hours schedule."""
        value = self._require_every()
        self._minute = "0"
        self._hour = f"*/{value}"
        self._day_of_month = "*"
        self._month = "*"
        self._day_of_week = "*"
        return self

    @property
    def days(self) -> CronBuilder:
        """Build an every-N-days schedule."""
        value = self._require_every()
        self._minute = "0"
        self._hour = "0"
        self._day_of_month = f"*/{value}"
        self._month = "*"
        self._day_of_week = "*"
        return self

    @property
    def daily(self) -> CronBuilder:
        """Build a daily schedule."""
        self._minute = "0"
        self._hour = "0"
        self._day_of_month = "*"
        self._month = "*"
        self._day_of_week = "*"
        return self

    @property
    def weekly(self) -> CronBuilder:
        """Build a weekly schedule."""
        self._minute = "0"
        self._hour = "0"
        self._day_of_month = "*"
        self._month = "*"
        self._day_of_week = "0"
        return self

    @property
    def monthly(self) -> CronBuilder:
        """Build a monthly schedule."""
        self._minute = "0"
        self._hour = "0"
        self._day_of_month = "1"
        self._month = "*"
        self._day_of_week = "*"
        return self

    @property
    def yearly(self) -> CronBuilder:
        """Build a yearly schedule."""
        self._minute = "0"
        self._hour = "0"
        self._day_of_month = "1"
        self._month = "1"
        self._day_of_week = "*"
        return self

    @property
    def hourly(self) -> CronBuilder:
        """Build an hourly schedule at minute 0."""
        self._minute = "0"
        self._hour = "*"
        self._day_of_month = "*"
        self._month = "*"
        self._day_of_week = "*"
        return self

    def at(self, hour: int, minute: int) -> CronBuilder:
        """Set time of day for the expression."""
        if not (0 <= hour <= 23):
            raise ValueError("Hour must be between 0 and 23")
        if not (0 <= minute <= 59):
            raise ValueError("Minute must be between 0 and 59")
        self._hour = str(hour)
        self._minute = str(minute)
        return self

    def on(self, day: str | int) -> CronBuilder:
        """Set day of week (name or numeric)."""
        if isinstance(day, int):
            if not (0 <= day <= 7):
                raise ValueError("Day of week must be between 0 and 7")
            self._day_of_week = str(day)
            return self

        key = day.strip().lower()
        if key not in _DAY_NAME_TO_NUM:
            raise ValueError(f"Unknown day name: {day!r}")
        self._day_of_week = str(_DAY_NAME_TO_NUM[key])
        return self

    def on_day(self, day: int) -> CronBuilder:
        """Set day of month."""
        if not (1 <= day <= 31):
            raise ValueError("Day of month must be between 1 and 31")
        self._day_of_month = str(day)
        return self

    def on_weekdays(self) -> CronBuilder:
        """Restrict schedule to weekdays."""
        self._day_of_week = "1-5"
        return self

    def on_weekends(self) -> CronBuilder:
        """Restrict schedule to weekends."""
        self._day_of_week = "0,6"
        return self

    def in_month(self, month: int) -> CronBuilder:
        """Restrict schedule to one month."""
        if not (1 <= month <= 12):
            raise ValueError("Month must be between 1 and 12")
        self._month = str(month)
        return self

    def between_hours(self, start: int, end: int) -> CronBuilder:
        """Restrict schedule to a range of hours."""
        if not (0 <= start <= 23 and 0 <= end <= 23):
            raise ValueError("Hour range must be between 0 and 23")
        if start > end:
            raise ValueError("Hour start must be <= end")
        self._hour = f"{start}-{end}"
        return self

    def build(self) -> str:
        """Build and return cron expression text."""
        return str(self._to_expression())

    def explain(self) -> str:
        """Explain this cron expression in plain language."""
        return explain_expression(self._to_expression())

    def validate(self) -> ValidationResult:
        """Validate this cron expression."""
        return validate_expression(self._to_expression())

    def next(self, n: int = 5, after: datetime | None = None) -> list[datetime]:
        """Compute next N run timestamps."""
        return next_runs(self._to_expression(), n=n, after=after)

    def lint(self, platform: str) -> list[LintWarning]:
        """Lint expression compatibility for a target platform."""
        return lint_expression(self._to_expression(), platform)

    def _to_expression(self) -> CronExpression:
        return CronExpression(
            minute=self._minute,
            hour=self._hour,
            day_of_month=self._day_of_month,
            month=self._month,
            day_of_week=self._day_of_week,
        )

    def _require_every(self) -> int:
        if self._every_value is None:
            raise ValueError("Call every(n) before interval properties")
        if self._every_value <= 0:
            raise ValueError("Interval must be positive")
        return self._every_value

    def __str__(self) -> str:
        return self.build()


class _CronLensMeta(type):
    @property
    def daily(cls) -> CronBuilder:  # noqa: N805
        return CronBuilder().daily

    @property
    def weekly(cls) -> CronBuilder:  # noqa: N805
        return CronBuilder().weekly

    @property
    def monthly(cls) -> CronBuilder:  # noqa: N805
        return CronBuilder().monthly

    @property
    def yearly(cls) -> CronBuilder:  # noqa: N805
        return CronBuilder().yearly

    @property
    def hourly(cls) -> CronBuilder:  # noqa: N805
        return CronBuilder().hourly


class CronLens(metaclass=_CronLensMeta):
    """Primary CronLens API.

    - ``CronLens("*/5 * * * *")`` parses an existing expression.
    - ``CronLens.every(5).minutes`` builds expressions fluently.
    """

    def __init__(self, expression: str) -> None:
        self.expression = parse_cron(expression)

    @classmethod
    def every(cls, value: int) -> CronBuilder:
        """Start an interval builder chain."""
        return CronBuilder(every_value=value)

    def explain(self) -> str:
        """Explain the parsed expression."""
        return explain_expression(self.expression)

    def validate(self) -> ValidationResult:
        """Validate the parsed expression."""
        return validate_expression(self.expression)

    def next(self, n: int = 5, after: datetime | None = None) -> list[datetime]:
        """Return next N runs for the parsed expression."""
        return next_runs(self.expression, n=n, after=after)

    def lint(self, platform: str) -> list[LintWarning]:
        """Lint parsed expression compatibility for a target platform."""
        return lint_expression(self.expression, platform)

    def __str__(self) -> str:
        return str(self.expression)
