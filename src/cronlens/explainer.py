"""Human-readable cron expression explanations."""

from __future__ import annotations

from cronlens.models import CronExpression
from cronlens.parser import parse_cron

_DAY_NAMES = {
    0: "Sunday",
    1: "Monday",
    2: "Tuesday",
    3: "Wednesday",
    4: "Thursday",
    5: "Friday",
    6: "Saturday",
    7: "Sunday",
}

_MONTH_NAMES = {
    1: "January",
    2: "February",
    3: "March",
    4: "April",
    5: "May",
    6: "June",
    7: "July",
    8: "August",
    9: "September",
    10: "October",
    11: "November",
    12: "December",
}


def explain_expression(expr: CronExpression | str) -> str:
    """Return a human-readable explanation for a cron expression."""
    cron = parse_cron(expr) if isinstance(expr, str) else expr

    if str(cron) == "* * * * *":
        return "Every minute"

    if cron.second is not None:
        return _explain_with_seconds(cron)

    minute, hour, dom, month, dow = (
        cron.minute,
        cron.hour,
        cron.day_of_month,
        cron.month,
        cron.day_of_week,
    )

    if minute.startswith("*/") and hour == dom == month == dow == "*":
        step = minute.split("/", 1)[1]
        return f"Every {step} minutes"

    if minute == "0" and hour == dom == month == dow == "*":
        return "Every hour, at minute 0"

    if hour.startswith("*/") and minute == "0" and dom == month == "*":
        step = hour.split("/", 1)[1]
        if dow == "1-5":
            return f"Every {step} hours, Monday through Friday"
        return f"Every {step} hours"

    if dom == month == dow == "*" and _is_int(minute) and _is_int(hour):
        time_text = _format_time(int(hour), int(minute))
        return f"Every day at {time_text}"

    if dom == "*" and month == "*" and dow != "*" and _is_int(minute) and _is_int(hour):
        time_text = _format_time(int(hour), int(minute))
        dow_phrase = _describe_day_of_week(dow)
        if time_text == "midnight":
            return f"At midnight, every {dow_phrase}"
        if "through" in dow_phrase or "and" in dow_phrase:
            return f"At {time_text}, {dow_phrase}"
        return f"At {time_text}, every {dow_phrase}"

    if dom != "*" and month == "*" and dow == "*" and _is_int(minute) and _is_int(hour):
        time_text = _format_time(int(hour), int(minute))
        dom_phrase = _describe_day_of_month(dom)
        if time_text == "midnight":
            return f"At midnight, on {dom_phrase} of every month"
        return f"At {time_text}, on {dom_phrase} of every month"

    if dom != "*" and month != "*" and dow == "*" and _is_int(minute) and _is_int(hour):
        time_text = _format_time(int(hour), int(minute))
        dom_phrase = _describe_day_of_month(dom)
        month_phrase = _describe_month(month)
        return f"At {time_text}, on {month_phrase} {dom_phrase}"

    return (
        "Runs at minute "
        f"{minute}, hour {hour}, day-of-month {dom}, month {month}, day-of-week {dow}"
    )


def _explain_with_seconds(cron: CronExpression) -> str:
    if cron.second == "*" and cron.minute == cron.hour == cron.day_of_month == cron.month == cron.day_of_week == "*":
        return "Every second"
    return (
        "Runs at second "
        f"{cron.second}, minute {cron.minute}, hour {cron.hour}, "
        f"day-of-month {cron.day_of_month}, month {cron.month}, day-of-week {cron.day_of_week}"
    )


def _format_time(hour: int, minute: int) -> str:
    if hour == 0 and minute == 0:
        return "midnight"

    meridiem = "AM" if hour < 12 else "PM"
    hour12 = hour % 12
    if hour12 == 0:
        hour12 = 12
    return f"{hour12}:{minute:02d} {meridiem}"


def _describe_day_of_week(token: str) -> str:
    if token in {"1-5", "MON-FRI"}:
        return "Monday through Friday"

    if "-" in token and "," not in token and _all_ints(token.split("-")):
        start, end = (int(x) for x in token.split("-", 1))
        return f"{_day_name(start)} through {_day_name(end)}"

    if "," in token and _all_ints(token.split(",")):
        names = [_day_name(int(x)) for x in token.split(",")]
        return _and_join(names)

    if _is_int(token):
        return _day_name(int(token))

    return f"days {token}"


def _describe_day_of_month(token: str) -> str:
    if "," in token and _all_ints(token.split(",")):
        days = [_ordinal(int(x)) for x in token.split(",")]
        return _and_join(days)
    if _is_int(token):
        day = int(token)
        if day == 1:
            return "day 1"
        return _ordinal(day)
    return f"day(s) {token}"


def _describe_month(token: str) -> str:
    if _is_int(token):
        month = int(token)
        return _MONTH_NAMES.get(month, token)
    return token


def _day_name(day: int) -> str:
    return _DAY_NAMES.get(day, f"Day-{day}")


def _ordinal(n: int) -> str:
    if 10 <= n % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def _and_join(items: list[str]) -> str:
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return f"{', '.join(items[:-1])}, and {items[-1]}"


def _is_int(value: str) -> bool:
    return value.isdigit()


def _all_ints(values: list[str]) -> bool:
    return all(v.isdigit() for v in values)
