"""Retrieve calendars from GitHub GraphQL without logging credentials or responses."""
import json
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .calendar import DateRange, Day, parse_calendar

ENDPOINT = "https://api.github.com/graphql"
SELECTION = "contributionCalendar { weeks { contributionDays { date contributionCount } } }"


def fetch_calendar(login: str, token: str, dates: DateRange | None = None) -> list[Day]:
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", login):
        raise ValueError("Enter a valid GitHub username, without an @ prefix.")
    if not re.fullmatch(r"[!-~]+", token):
        raise ValueError("Set GITHUB_TOKEN to a valid GitHub access token.")
    variables = {"login": login}
    declarations, arguments = "$login: String!", ""
    if dates is not None:
        if (dates.end - dates.start).days >= 365:
            raise ValueError("A live date range can contain at most 365 inclusive days.")
        declarations += ", $from: DateTime!, $to: DateTime!"
        arguments = "(from: $from, to: $to)"
        variables["from"] = f"{dates.start}T00:00:00Z"
        variables["to"] = f"{dates.end}T23:59:59Z"
    query = (
        f"query CommitCity({declarations}) {{ user(login: $login) {{ "
        f"contributionsCollection{arguments} {{ {SELECTION} }} }} }}"
    )
    request = Request(
        ENDPOINT,
        data=json.dumps({"query": query, "variables": variables}).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "CommitCity"},
    )
    request.add_unredirected_header("Authorization", f"Bearer {token}")
    try:
        with urlopen(request, timeout=30) as response:
            payload = json.load(response)
    except HTTPError as error:
        raise ValueError(f"GitHub returned HTTP {error.code}. Check token access and rate limits.") from None
    except (URLError, TimeoutError):
        raise ValueError("Could not reach GitHub GraphQL.") from None
    except (ValueError, UnicodeError):
        raise ValueError("GitHub returned unreadable JSON.") from None
    days = parse_calendar(payload)
    return dates.filter(days) if dates is not None else days
