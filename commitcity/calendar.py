"""Calendar validation, date selection, and reproducible sample activity."""
from dataclasses import dataclass
from datetime import date, timedelta
from random import Random


@dataclass(frozen=True)
class Day:
    date: date
    count: int


@dataclass(frozen=True)
class DateRange:
    start: date
    end: date

    def __post_init__(self):
        if self.start > self.end:
            raise ValueError("Start date must be on or before end date.")

    def filter(self, days: list[Day]) -> list[Day]:
        selected = [day for day in days if self.start <= day.date <= self.end]
        if not selected:
            raise ValueError("No calendar days fall within the requested date range.")
        return selected


def parse_calendar(payload: object) -> list[Day]:
    if isinstance(payload, dict) and payload.get("errors"):
        raise ValueError("GitHub GraphQL rejected the query. Check the username, date range, and token access.")
    days = []
    try:
        user = payload["data"]["user"]
        if user is None:
            raise ValueError("GitHub user was not found.")
        weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
        for week in weeks:
            for entry in week["contributionDays"]:
                count = entry["contributionCount"]
                if type(count) is not int or count < 0:
                    raise ValueError("Contribution counts must be nonnegative integers.")
                try:
                    day = date.fromisoformat(entry["date"])
                except (ValueError, TypeError):
                    raise ValueError("The calendar contains an invalid date.") from None
                days.append(Day(day, count))
    except (KeyError, TypeError):
        raise ValueError("Expected a GitHub GraphQL contribution calendar.") from None
    if not days:
        raise ValueError("The contribution calendar is empty.")
    if len({day.date for day in days}) != len(days):
        raise ValueError("The calendar must contain unique contribution dates.")
    return sorted(days, key=lambda day: day.date)


def synthetic_calendar(pattern: str) -> list[Day]:
    """Construct a fictional full-year calendar without any external input."""
    rng = Random(71)
    start = date(2025, 1, 1)
    days = []
    for index in range(365):
        day = start + timedelta(days=index)
        weekday = day.weekday() < 5
        if pattern == "steady":
            chance = 0.75 if weekday else 0.28
        elif pattern == "bursts":
            in_sprint = (index // 7) % 9 in (2, 3, 4)
            chance = (0.89 if weekday else 0.4) if in_sprint else 0.07
        else:
            raise ValueError("Unknown demo pattern.")
        count = rng.choices((1, 2, 3, 5, 8, 13, 21, 34), (18, 20, 18, 15, 10, 7, 3, 1))[0]
        days.append(Day(day, count if rng.random() < chance else 0))
    return days
