# PROMPT: Build CronLens from scratch

You are Claude Code. Build the entire **CronLens** project autonomously. Do NOT ask any questions. Make all decisions yourself. Follow every step below in order.

---

## Project Overview

**CronLens** is a Python library and CLI tool to build, explain, validate, and lint cron expressions. It provides a fluent builder API, human-readable explanations, validation, next-run computation, and cross-platform compatibility checking.

- **Language:** Python
- **Minimum Python Version:** 3.10
- **Test Framework:** pytest
- **Build Tool:** Hatch with pyproject.toml
- **Working Directory:** /Users/kexxt/code-opensource/cronlens

---

## Step 1: Initialize the Project

Create the project structure:

```bash
cd /Users/kexxt/code-opensource/cronlens
mkdir -p src/cronlens tests
```

### pyproject.toml
```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "cronlens"
version = "0.1.0"
description = "Build, explain, validate, and lint cron expressions"
readme = "README.md"
license = "MIT"
requires-python = ">=3.10"
dependencies = []

[project.scripts]
cronlens = "cronlens.cli:main"

[tool.hatch.build.targets.wheel]
packages = ["src/cronlens"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
```

Install dev dependencies:
```bash
pip install pytest hatch
```

---

## Step 2: Implement Models

### src/cronlens/models.py

```python
from dataclasses import dataclass, field

@dataclass
class CronExpression:
    minute: str = "*"
    hour: str = "*"
    day_of_month: str = "*"
    month: str = "*"
    day_of_week: str = "*"
    second: str | None = None  # For 6-field format

    def __str__(self) -> str:
        parts = []
        if self.second is not None:
            parts.append(self.second)
        parts.extend([self.minute, self.hour, self.day_of_month, self.month, self.day_of_week])
        return " ".join(parts)

@dataclass
class ValidationResult:
    valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

@dataclass
class LintWarning:
    platform: str
    severity: str  # "error", "warning", "info"
    message: str
    field: str | None = None
```

---

## Step 3: Implement Parser

### src/cronlens/parser.py

Parse a cron string into a `CronExpression`:
- Split by whitespace
- 5 fields → standard cron (minute, hour, dom, month, dow)
- 6 fields → with seconds (second, minute, hour, dom, month, dow)
- Raise `ValueError` for other field counts

---

## Step 4: Implement Validator

### src/cronlens/validator.py

Validate a `CronExpression`:
- Check field count (5 or 6 when including seconds)
- For each field, validate:
  - Wildcards: `*`
  - Step values: `*/n` or `n-m/s` — step must be positive
  - Ranges: `n-m` — start <= end, both in valid range
  - Lists: `n,m,o` — each value in valid range
  - Specific values: within range
- Valid ranges:
  - second: 0-59
  - minute: 0-59
  - hour: 0-23
  - day_of_month: 1-31
  - month: 1-12
  - day_of_week: 0-7 (0 and 7 both mean Sunday)
- Logical warnings: day 29-31 + specific months that don't have those days

Return `ValidationResult`.

---

## Step 5: Implement Explainer

### src/cronlens/explainer.py

Convert a `CronExpression` to a human-readable English string.

Handle these patterns:
- `* * * * *` → "Every minute"
- `*/5 * * * *` → "Every 5 minutes"
- `0 * * * *` → "Every hour, at minute 0"
- `0 9 * * *` → "Every day at 9:00 AM"
- `0 9 * * 1-5` → "At 9:00 AM, Monday through Friday"
- `30 14 * * *` → "Every day at 2:30 PM"
- `0 0 1 * *` → "At midnight, on day 1 of every month"
- `0 0 * * 0` → "At midnight, every Sunday"
- `0 */2 * * 1-5` → "Every 2 hours, Monday through Friday"
- `15 10 * * 1,3,5` → "At 10:15 AM, on Monday, Wednesday, and Friday"
- `0 0 1,15 * *` → "At midnight, on the 1st and 15th of every month"
- `0 9 1 1 *` → "At 9:00 AM, on January 1st"

Map day numbers to names (0/7=Sunday, 1=Monday, ..., 6=Saturday).
Map month numbers to names.
Use 12-hour format with AM/PM for times.
Handle ranges (`1-5` → "Monday through Friday"), lists (`1,3,5` → "Monday, Wednesday, and Friday"), and steps.

---

## Step 6: Implement Scheduler

### src/cronlens/scheduler.py

Compute next N execution times for a cron expression.

```python
def next_runs(expr: CronExpression, n: int = 5, after: datetime | None = None) -> list[datetime]:
```

Algorithm:
1. Start from `after` (default: `datetime.now(UTC)`), advance to next full minute
2. For each candidate minute:
   - Check if minute, hour, day_of_month, month, day_of_week all match
   - If match, add to results
   - If results count == n, stop
3. Advance by 1 minute
4. Optimization: if month doesn't match, skip to next month. If day doesn't match, skip to next day. If hour doesn't match, skip to next hour.

Implement field matching:
- `*` matches everything
- `*/n` matches when value % n == 0 (for minute/hour) or appropriate for other fields
- `n-m` matches when n <= value <= m
- `n,m,o` matches when value in {n, m, o}
- Specific value: exact match

Limit search to 4 years ahead to avoid infinite loops on impossible expressions.

---

## Step 7: Implement Linter

### src/cronlens/linter.py

### src/cronlens/platforms.py

Define platform rules:

```python
PLATFORMS = {
    "linux": {"fields": 5, "dow_range": (0, 7), "dow_sunday": [0, 7], "notes": "Standard crontab"},
    "aws_eventbridge": {"fields": 6, "dow_range": (1, 7), "dow_sunday": [1], "notes": "Uses ? for day fields, 1=Sun"},
    "github_actions": {"fields": 5, "dow_range": (0, 6), "dow_sunday": [0], "notes": "0=Sun, no 7"},
    "kubernetes": {"fields": 5, "dow_range": (0, 7), "dow_sunday": [0, 7], "notes": "Standard cron"},
    "quartz": {"fields": [6, 7], "dow_range": (1, 7), "dow_sunday": [1], "notes": "Seconds field, 1=Sun, supports L/W/#"},
}
```

Lint checks:
1. **Field count mismatch**: Expression has 5 fields but platform expects 6 (or vice versa)
2. **Day-of-week numbering**: Expression uses 0 for Sunday but platform expects 1 (or vice versa)
3. **Day-of-week value 7**: Not valid on github_actions or aws_eventbridge
4. **Seconds field**: Present but platform doesn't support it (linux, github_actions)
5. **Non-standard extensions**: `L`, `W`, `#` used but platform doesn't support them

Return `list[LintWarning]`.

---

## Step 8: Implement Fluent Builder

### src/cronlens/builder.py

The builder is the most important part. Implement a class that supports method chaining:

```python
class CronBuilder:
    """Fluent builder for cron expressions."""
```

Support these chains:

```python
# Interval-based
CronLens.every(5).minutes          # */5 * * * *
CronLens.every(2).hours            # 0 */2 * * *
CronLens.every(3).days             # 0 0 */3 * *

# Named frequencies
CronLens.daily.at(14, 30)          # 30 14 * * *
CronLens.weekly.on("monday").at(9, 0)    # 0 9 * * 1
CronLens.monthly.on_day(1).at(0, 0)      # 0 0 1 * *
CronLens.hourly                    # 0 * * * *

# Compound
CronLens.every(2).hours.on_weekdays()     # 0 */2 * * 1-5
CronLens.daily.at(9, 0).on_weekdays()     # 0 9 * * 1-5
CronLens.every(15).minutes.between_hours(9, 17)  # */15 9-17 * * *
```

The builder should:
- Use `@property` for `.minutes`, `.hours`, `.days`, `.daily`, `.weekly`, `.monthly`, `.yearly`, `.hourly`
- Use regular methods for `.at(h, m)`, `.on(day)`, `.on_day(n)`, `.on_weekdays()`, `.on_weekends()`, `.in_month(n)`, `.between_hours(start, end)`
- `.build()` returns the cron string
- `__str__()` also returns the cron string
- `.explain()`, `.validate()`, `.next(n)`, `.lint(platform)` delegate to the respective modules

The `CronLens` class itself should serve as both the builder entry point AND the parser entry point:
```python
# Builder entry
CronLens.every(5).minutes

# Parser entry
CronLens("*/5 * * * *").explain()
```

Implement this by making `CronLens.__init__` accept an optional cron string, and using `@classmethod` or class-level properties for builder entry points. Use `__class_getitem__` or a metaclass if needed, or simply use `@staticmethod`/`@classmethod` methods.

Actually, the cleanest approach: make `CronLens` a class where:
- `CronLens("*/5 * * * *")` creates an instance from a string
- `CronLens.every(5)` is a `@classmethod` that returns a `CronBuilder`
- `CronLens.daily` is a `@classmethod` property — since Python doesn't have classmethod properties easily, use a custom descriptor or make `daily`, `weekly`, etc. classmethods that return builders: `CronLens.daily()` — actually no, the spec says `CronLens.daily.at(14, 30)` without parentheses.

To make `CronLens.daily` work as a property-like access on the class (not instance), use a metaclass or `__init_subclass__`. The simplest approach: use a module-level `CronLens` that is actually an instance of a `CronLensFactory` class with `__call__` for parsing and descriptors for builder entry points. OR, just use class-level descriptors via a metaclass.

Choose the cleanest approach that works. If `CronLens.daily` without parentheses is too complex, use `CronLens.daily()` with parentheses and document it. But try to make it work without parentheses first using `__getattr__` on a metaclass.

---

## Step 9: Implement `__init__.py`

### src/cronlens/__init__.py

Export the public API:
```python
from cronlens.builder import CronLens
from cronlens.models import CronExpression, ValidationResult, LintWarning
```

---

## Step 10: Implement CLI

### src/cronlens/cli.py

Entry point: `main()` function.

Parse `sys.argv` manually (no external CLI library). Support:

```bash
cronlens explain "*/5 * * * *"
cronlens build --every 5m
cronlens build --daily --at 14:30
cronlens build --weekly --on monday --at 9:00
cronlens validate "*/5 * * * *"
cronlens next "0 9 * * 1-5" --count 10
cronlens lint "0 9 * * 0" --platform aws
cronlens --help
cronlens --version
```

For `build`, parse the flags and use the builder API.

Exit codes: 0 = success/valid, 1 = invalid/lint errors, 2 = usage error.

---

## Step 11: Write Tests

### tests/test_builder.py
- `CronLens.every(5).minutes` produces `*/5 * * * *`
- `CronLens.every(2).hours` produces `0 */2 * * *`
- `CronLens.daily.at(14, 30)` produces `30 14 * * *`
- `CronLens.weekly.on("monday").at(9, 0)` produces `0 9 * * 1`
- `CronLens.monthly.on_day(1).at(0, 0)` produces `0 0 1 * *`
- `CronLens.hourly` produces `0 * * * *`
- `CronLens.every(2).hours.on_weekdays()` produces `0 */2 * * 1-5`
- `CronLens.daily.at(9, 0).on_weekdays()` produces `0 9 * * 1-5`
- `CronLens.every(15).minutes.between_hours(9, 17)` produces `*/15 9-17 * * *`
- `CronLens.yearly.in_month(6).on_day(15).at(12, 0)` produces `0 12 15 6 *`
- Test `on_weekends()` produces `0,6` or `6,0`
- At least 12 builder tests

### tests/test_parser.py
- Parse 5-field expression correctly
- Parse 6-field expression (with seconds)
- Reject 3-field expression
- Reject 8-field expression
- Parse complex expressions with ranges, lists, steps

### tests/test_validator.py
- Valid standard expressions return valid=True
- `*/0` returns error (invalid step)
- Out-of-range values detected (minute 60, hour 25, etc.)
- Invalid characters detected
- Range with start > end detected
- Empty string is invalid
- Feb 30 produces warning

### tests/test_explainer.py
- `* * * * *` → "Every minute"
- `*/5 * * * *` → "Every 5 minutes"
- `0 9 * * *` → contains "9:00 AM" or "9:00"
- `0 9 * * 1-5` → contains "Monday" and "Friday"
- `30 14 * * *` → contains "2:30 PM" or "14:30"
- `0 0 1 * *` → contains "midnight" and "day 1"
- `0 0 * * 0` → contains "Sunday"
- `15 10 * * 1,3,5` → contains "Monday" and "Wednesday" and "Friday"
- At least 10 explainer tests

### tests/test_scheduler.py
- Next runs for `* * * * *` are 1 minute apart
- Next runs for `0 * * * *` are 1 hour apart
- Next runs for `0 9 * * *` are at 9:00 each day
- Next runs for `0 9 * * 1-5` skip weekends
- `n` parameter controls count of results
- Returns correct types (list of datetime)
- Results are in chronological order
- At least 8 scheduler tests

### tests/test_linter.py
- `0 9 * * 0` on aws → warning about DOW numbering
- `0 9 * * 7` on github_actions → warning about DOW 7
- 6-field expression on linux → warning about seconds
- Standard 5-field on linux → no warnings
- Standard 5-field on kubernetes → no warnings
- At least 8 linter tests

### tests/test_cli.py
- Test explain subcommand output
- Test validate subcommand with valid expression
- Test validate subcommand with invalid expression (exit code 1)
- Test next subcommand output has correct count
- Test lint subcommand
- At least 6 CLI tests (use `subprocess.run` or call `main()` directly with patched argv)

### tests/test_integration.py
- Full round-trip: build → explain → validate → next
- `CronLens("*/5 * * * *").explain()` works
- `CronLens("*/5 * * * *").validate().valid` is True
- `CronLens("*/5 * * * *").next(3)` returns 3 datetimes
- `CronLens("*/5 * * * *").lint("linux")` returns empty list

Aim for at least 55 test cases total.

---

## Step 12: Create Supporting Files

### .gitignore
```
__pycache__/
*.pyc
*.pyo
dist/
build/
*.egg-info/
.pytest_cache/
.mypy_cache/
.venv/
venv/
```

### README.md
Brief README with:
- Project name and one-line description
- Installation: `pip install cronlens`
- Quick start examples (builder, explain, validate, next, lint)
- CLI usage examples
- License: MIT

### LICENSE
MIT license, copyright 2025 CronLens contributors.

---

## Step 13: Run Tests

```bash
cd /Users/kexxt/code-opensource/cronlens
python -m pytest tests/ -v
```

Fix any failures. Iterate until all tests pass.

---

## Step 14: Commit

```bash
cd /Users/kexxt/code-opensource/cronlens
git init
git add -A
git commit -m "feat: initial implementation of CronLens - cron expression toolkit

- Fluent builder API for constructing cron expressions
- Human-readable explanation of cron expressions
- Syntax validation with detailed error messages
- Next N execution time computation
- Platform-specific linting (Linux, AWS, GitHub Actions, K8s, Quartz)
- CLI with explain, build, validate, next, and lint commands
- Support for 5-field and 6-field (seconds) formats
- Comprehensive pytest test suite with 55+ test cases"
```

---

## Rules

- Do NOT ask any questions. Make all decisions autonomously.
- Do NOT skip any steps.
- If something fails, debug and fix it yourself.
- Use Python 3.10+ features (match statements, `X | Y` union types, dataclasses, etc.).
- Do NOT use any external dependencies for the library itself (only stdlib). pytest is the only dev dependency.
- Use pytest for testing.
- Ensure all tests pass before committing.
- Write clean, well-documented Python code with docstrings on public classes and methods.
- Use type hints throughout.
