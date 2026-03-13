"""Cron platform compatibility linter."""

from __future__ import annotations

from cronlens.models import CronExpression, LintWarning
from cronlens.parser import parse_cron
from cronlens.platforms import PLATFORMS

_PLATFORM_ALIASES = {
    "aws": "aws_eventbridge",
    "eventbridge": "aws_eventbridge",
    "github": "github_actions",
    "gha": "github_actions",
    "k8s": "kubernetes",
}


def lint_expression(expr: CronExpression | str, platform: str) -> list[LintWarning]:
    """Lint cron expression compatibility for a target platform."""
    warnings: list[LintWarning] = []

    normalized_platform = _normalize_platform(platform)
    if normalized_platform not in PLATFORMS:
        return [
            LintWarning(
                platform=platform,
                severity="error",
                message=f"Unknown platform: {platform}",
                field=None,
            )
        ]

    rules = PLATFORMS[normalized_platform]

    raw_fields: list[str]
    cron: CronExpression | None = None
    if isinstance(expr, CronExpression):
        cron = expr
        raw_fields = str(expr).split()
    else:
        raw_fields = expr.strip().split()
        if len(raw_fields) in {5, 6}:
            try:
                cron = parse_cron(expr)
            except ValueError:
                cron = None

    field_count = len(raw_fields)

    expected_fields = rules["fields"]
    if isinstance(expected_fields, int):
        allowed_counts = [expected_fields]
    else:
        allowed_counts = list(expected_fields)

    if field_count not in allowed_counts:
        warnings.append(
            LintWarning(
                platform=normalized_platform,
                severity="warning",
                field="expression",
                message=(
                    f"Field count mismatch: expression has {field_count}, "
                    f"platform expects {allowed_counts}"
                ),
            )
        )

    if cron is not None and cron.second is not None and 6 not in allowed_counts and 7 not in allowed_counts:
        warnings.append(
            LintWarning(
                platform=normalized_platform,
                severity="warning",
                field="second",
                message="Seconds field present but platform does not support it",
            )
        )

    dow_token = _extract_dow_token(raw_fields)
    if dow_token is not None:
        if _uses_dow_value(dow_token, 0) and 0 not in rules["dow_sunday"]:
            warnings.append(
                LintWarning(
                    platform=normalized_platform,
                    severity="warning",
                    field="day_of_week",
                    message="Expression uses 0=Sunday but platform expects Sunday as 1",
                )
            )

        if _uses_dow_value(dow_token, 1) and 1 in rules["dow_sunday"] and 0 not in rules["dow_sunday"]:
            # This is okay for those platforms, no warning needed.
            pass

        if _uses_dow_value(dow_token, 7) and normalized_platform in {
            "github_actions",
            "aws_eventbridge",
        }:
            warnings.append(
                LintWarning(
                    platform=normalized_platform,
                    severity="warning",
                    field="day_of_week",
                    message="Day-of-week value 7 is not valid on this platform",
                )
            )

    has_extension = any(any(ch in field for ch in "LW#") for field in raw_fields)
    if has_extension and normalized_platform not in {"quartz"}:
        warnings.append(
            LintWarning(
                platform=normalized_platform,
                severity="warning",
                field="expression",
                message="Non-standard extensions L/W/# detected but unsupported on this platform",
            )
        )

    return warnings


def _normalize_platform(platform: str) -> str:
    key = platform.strip().lower()
    return _PLATFORM_ALIASES.get(key, key)


def _extract_dow_token(fields: list[str]) -> str | None:
    if len(fields) < 5:
        return None
    return fields[-1]


def _uses_dow_value(token: str, target: int) -> bool:
    for part in token.split(","):
        part = part.strip()
        if not part:
            continue

        if "/" in part:
            base, _step = part.split("/", 1)
        else:
            base = part

        if base == "*":
            continue

        if "-" in base:
            left, right = base.split("-", 1)
            if left.isdigit() and right.isdigit():
                start = int(left)
                end = int(right)
                if start <= target <= end:
                    return True
            continue

        if base.isdigit() and int(base) == target:
            return True

    return False
