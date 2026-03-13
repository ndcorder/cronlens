# CronLens

**Build, explain, validate, and lint cron expressions in one library.**

Provides a fluent API for building cron expressions, human-readable explanations, validation, next-run computation, and cross-platform compatibility checking.

## Technical Details

| Attribute | Value |
|-|-|
| Language | Python |
| Target | Python 3.10+ |
| Distribution | PyPI |
| Test framework | pytest |
| Build tool | Hatch / pyproject.toml |

## Architecture

```
cronlens/
  pyproject.toml
  LICENSE
  README.md
  src/
    cronlens/
      __init__.py              # Public API exports
      builder.py               # Fluent builder API
      parser.py                # Parse cron expression into parts
      validator.py             # Validate cron syntax
      explainer.py             # Human-readable explanations
      scheduler.py             # Compute next N execution times
      linter.py                # Platform-specific compatibility warnings
      models.py                # Data models (CronExpression, CronField, etc.)
      platforms.py             # Platform definitions and rules
      cli.py                   # CLI entry point
  tests/
      __init__.py
      test_builder.py
      test_parser.py
      test_validator.py
      test_explainer.py
      test_scheduler.py
      test_linter.py
      test_cli.py
      test_integration.py
```

## Fluent Builder API

The builder uses method chaining to construct cron expressions.

### Entry Points

```python
from cronlens import CronLens

# Start with a frequency
CronLens.every(5).minutes                    # */5 * * * *
CronLens.every(2).hours                      # 0 */2 * * *
CronLens.every(3).days                       # 0 0 */3 * *

# Start with a named frequency
CronLens.daily.at(14, 30)                    # 30 14 * * *
CronLens.weekly.on("monday").at(9, 0)        # 0 9 * * 1
CronLens.monthly.on_day(1).at(0, 0)          # 0 0 1 * *
CronLens.yearly.in_month(6).on_day(15).at(12, 0)  # 0 12 15 6 *
CronLens.hourly                              # 0 * * * *

# Compound
CronLens.every(2).hours.on_weekdays()        # 0 */2 * * 1-5
CronLens.daily.at(9, 0).on_weekdays()        # 0 9 * * 1-5
CronLens.every(15).minutes.between_hours(9, 17)  # */15 9-17 * * *
```

### Builder Methods

- `.every(n)` — Start building with interval
- `.minutes` / `.hours` / `.days` — Set the field for the interval
- `.daily` / `.weekly` / `.monthly` / `.yearly` / `.hourly` — Named frequencies
- `.at(hour, minute)` — Set specific time
- `.on(day_name)` — Set day of week (accepts string or int)
- `.on_day(n)` — Set day of month
- `.on_weekdays()` — Monday through Friday (1-5)
- `.on_weekends()` — Saturday and Sunday (0,6)
- `.in_month(n)` — Set month
- `.between_hours(start, end)` — Hour range
- `.build()` — Return the cron expression string
- `.explain()` — Return human-readable explanation
- `.validate()` — Return validation result
- `.next(n=5)` — Return next N execution times
- `.lint(platform="linux")` — Return platform-specific warnings

The builder produces a `CronExpression` object. Calling `str()` on it or `.build()` returns the cron string.

## Parsing Existing Expressions

```python
expr = CronLens("*/5 * * * *")
expr.explain()    # "Every 5 minutes"
expr.validate()   # ValidationResult(valid=True, errors=[])
expr.next(5)      # [datetime, datetime, ...]
expr.lint("aws")  # [LintWarning(...)]
```

## CronExpression Model

```python
@dataclass
class CronExpression:
    minute: str
    hour: str
    day_of_month: str
    month: str
    day_of_week: str
    second: str | None = None  # For 6-field format
```

Supports both 5-field (standard) and 6-field (with seconds) formats.

## Explainer

Produces natural English descriptions:

| Expression | Explanation |
|-|-|
| `* * * * *` | Every minute |
| `*/5 * * * *` | Every 5 minutes |
| `0 * * * *` | Every hour, at minute 0 |
| `0 9 * * *` | Every day at 9:00 AM |
| `0 9 * * 1-5` | At 9:00 AM, Monday through Friday |
| `30 14 * * *` | Every day at 2:30 PM |
| `0 0 1 * *` | At midnight, on day 1 of every month |
| `0 0 * * 0` | At midnight, every Sunday |
| `0 9 1 1 *` | At 9:00 AM, on January 1st |
| `0 */2 * * 1-5` | Every 2 hours, Monday through Friday |
| `15 10 * * 1,3,5` | At 10:15 AM, on Monday, Wednesday, and Friday |
| `0 0 1,15 * *` | At midnight, on the 1st and 15th of every month |

Handles all standard cron syntax: `*`, `*/n`, `n-m`, `n,m,o`, specific values.

## Validator

Returns a `ValidationResult`:
```python
@dataclass
class ValidationResult:
    valid: bool
    errors: list[str]
```

Checks:
- Correct number of fields (5 or 6)
- Each field within valid range (minute: 0-59, hour: 0-23, day: 1-31, month: 1-12, dow: 0-7)
- Valid syntax (no invalid characters)
- Logical consistency (e.g., February 30th is flagged as a warning)
- Step values are valid (e.g., `*/0` is invalid)

## Scheduler (Next Execution Times)

Given a cron expression and a reference time (default: now), computes the next N execution times.

Algorithm:
1. Start from reference time, advance to next minute
2. Check if the time matches the cron expression
3. If yes, add to results
4. Advance by one minute and repeat
5. Optimization: skip ahead when fields don't match (e.g., if month doesn't match, jump to next month)

Returns a list of `datetime` objects in UTC (or the specified timezone).

## Linter (Platform Compatibility)

Checks cron expressions against platform-specific rules.

### Supported Platforms

| Platform | Field Count | DOW Range | Notes |
|-|-|-|-|
| `linux` | 5 | 0-7 (0,7=Sun) | Standard crontab |
| `aws_eventbridge` | 6 (with year) | 1-7 (1=Sun) | Different DOW numbering, supports `?`, `L`, `W` |
| `github_actions` | 5 | 0-6 (0=Sun) | No 7 for Sunday |
| `kubernetes` | 5 | 0-7 | Standard cron |
| `quartz` | 6-7 (with seconds, optional year) | 1-7 (1=Sun) | Supports `?`, `L`, `W`, `#` |

### Lint Warnings

```python
@dataclass
class LintWarning:
    platform: str
    severity: str  # "error", "warning", "info"
    message: str
    field: str | None
```

Examples:
- `CronLens("0 9 * * 0").lint("aws")` → Warning: "AWS EventBridge uses 1-7 for day-of-week where 1=Sunday. Your expression uses 0 which may not behave as expected."
- `CronLens("*/5 * * * * *").lint("linux")` → Error: "Standard Linux cron does not support seconds field (6 fields detected)."
- `CronLens("0 9 * * 7").lint("github_actions")` → Warning: "GitHub Actions uses 0-6 for day-of-week. Value 7 is not valid."

## CLI

Entry point via `cronlens` command (configured in pyproject.toml).

### Commands

```bash
# Explain a cron expression
cronlens explain "*/5 * * * *"
# Output: Every 5 minutes

# Build from natural language hints
cronlens build --every 5m
cronlens build --daily --at 14:30
cronlens build --weekly --on monday --at 9:00

# Validate
cronlens validate "bad cron expression"
# Output: Invalid: Expected 5 or 6 fields, got 3

# Next execution times
cronlens next "0 9 * * 1-5" --count 10

# Lint for a platform
cronlens lint "0 9 * * 0" --platform aws
# Output: WARNING: AWS EventBridge uses 1-7 for DOW...
```

### Exit Codes
- 0: Success / valid
- 1: Invalid expression or lint errors
- 2: Usage error
