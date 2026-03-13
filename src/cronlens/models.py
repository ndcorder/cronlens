"""Data models used across CronLens."""

from dataclasses import dataclass, field


@dataclass
class CronExpression:
    """Structured cron expression representation."""

    minute: str = "*"
    hour: str = "*"
    day_of_month: str = "*"
    month: str = "*"
    day_of_week: str = "*"
    second: str | None = None

    def __str__(self) -> str:
        """Return expression as 5-field or 6-field cron text."""
        parts: list[str] = []
        if self.second is not None:
            parts.append(self.second)
        parts.extend(
            [self.minute, self.hour, self.day_of_month, self.month, self.day_of_week]
        )
        return " ".join(parts)


@dataclass
class ValidationResult:
    """Result object returned by expression validation."""

    valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class LintWarning:
    """Platform compatibility warning raised by linting."""

    platform: str
    severity: str
    message: str
    field: str | None = None
