"""Standard cron expressions for APScheduler, which numbers weekdays differently and combines days its own way."""
from typing import Any
from zoneinfo import ZoneInfo

from apscheduler.triggers.combining import OrTrigger
from apscheduler.triggers.cron import CronTrigger

DAYS = ["sun", "mon", "tue", "wed", "thu", "fri", "sat"]


def _weekday_number(text: str) -> int:
    text = text.strip().lower()
    if text in DAYS:
        return DAYS.index(text)
    if text.isdigit() and int(text) <= 7:
        return int(text)  # 0 and 7 are both Sunday.
    raise ValueError(f"'{text}' is not a day of the week. Use 0 to 7 or sun to sat.")


def _weekdays(field: str) -> str:
    """'1-5' -> 'mon,tue,wed,thu,fri'"""
    if field in ("*", "?"):
        return "*"
    chosen = set()
    for part in field.split(","):
        span, _, step = part.partition("/")
        if step and (not step.isdigit() or int(step) < 1):
            raise ValueError(f"'{part}' has a step that is not a number.")
        if span == "*":
            low, high = 0, 6
        elif "-" in span:
            first, _, last = span.partition("-")
            low, high = _weekday_number(first), _weekday_number(last)
            if high < low:
                high += 7
        else:
            low = _weekday_number(span)
            high = 6 if step else low
        chosen |= {day % 7 for day in range(low, high + 1, int(step or 1))}
    return ",".join(DAYS[day] for day in sorted(chosen))


def make_trigger(expression: str, zone: str) -> Any:
    fields = expression.split()
    if len(fields) != 5:
        raise ValueError("A schedule needs five parts: minute, hour, day, month and weekday, such as 0 9 * * 1-5.")
    try:
        tz = ZoneInfo(zone)
    except (KeyError, ValueError, OSError):
        raise ValueError(f"'{zone}' is not a known time zone.")
    minute, hour, day, month, weekday = fields
    day, weekday = "*" if day == "?" else day, _weekdays(weekday)
    make = lambda d, w: CronTrigger(minute=minute, hour=hour, day=d, month=month, day_of_week=w, timezone=tz)
    try:
        if day != "*" and weekday != "*":
            # Cron runs when either one matches.
            return OrTrigger([make(day, "*"), make("*", weekday)])
        return make(day, weekday)
    except ValueError as exc:
        raise ValueError(f"The schedule '{expression}' can't be read: {exc}")
