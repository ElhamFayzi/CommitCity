"""Command-line interface shared by python -m commitcity and the installed script."""
import argparse
from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import sys

from .calendar import DateRange, parse_calendar, synthetic_calendar
from .config import load_config
from .github import fetch_calendar
from .render import FIXED_PALETTES, render


def iso_date(value: str) -> date:
    try:
        day = date.fromisoformat(value)
        if day.isoformat() == value:
            return day
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("Expected a date in YYYY-MM-DD format.")


def positive_size(value: str) -> int:
    try:
        size = int(value)
        if 1 <= size <= 10000:
            return size
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("Expected an integer between 1 and 10000.")


def last_days(value: str) -> int:
    if not re.fullmatch(r"[0-9]{1,3}d?", value):
        raise argparse.ArgumentTypeError("Expected a day count, such as 30 or 30d.")
    days = int(value.removesuffix("d"))
    if not 1 <= days <= 365:
        raise argparse.ArgumentTypeError("Expected 1 to 365 days.")
    return days


def date_range(args, newest: date) -> DateRange | None:
    if (args.start is None) != (args.end is None):
        raise ValueError("Specify both --from and --to.")
    if args.last and args.start:
        raise ValueError("--last cannot be combined with --from or --to.")
    if args.last:
        return DateRange(newest - timedelta(days=args.last - 1), newest)
    if args.start is not None:
        return DateRange(args.start, args.end)
    return None


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="commitcity", description="Render a GitHub contribution calendar as an SVG cityscape.")
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument("--user", help="GitHub username (or set GITHUB_USERNAME)")
    sources.add_argument("--fixture", type=Path, help="Read a saved GraphQL calendar JSON file")
    sources.add_argument("--demo", nargs="?", const="steady", choices=("steady", "bursts"),
                         help="Render synthetic data without a GitHub token")
    parser.add_argument("--from", dest="start", type=iso_date, metavar="DATE", help="Inclusive start date")
    parser.add_argument("--to", dest="end", type=iso_date, metavar="DATE", help="Inclusive end date")
    parser.add_argument("--last", type=last_days, metavar="DAYS", help="Select a trailing date window")
    parser.add_argument("--theme", choices=("dark", "light", "both", "midnight", *FIXED_PALETTES),
                        default="dark", help="Appearance (default: dark)")
    parser.add_argument("--config", type=Path, help="JSON overrides for appearance and animation")
    parser.add_argument("--output", type=Path, default=Path("output/commitcity.svg"), help="Output SVG path")
    parser.add_argument("--width", type=positive_size, help="Intrinsic SVG width in pixels")
    parser.add_argument("--height", type=positive_size, help="Intrinsic SVG height in pixels")
    parser.add_argument("--check-calendar", action="store_true", help="Report the calendar range and total without rendering")
    args = parser.parse_args(argv)

    try:
        if args.demo:
            days = synthetic_calendar(args.demo)
        elif args.fixture is not None:
            try:
                days = parse_calendar(json.loads(args.fixture.read_text(encoding="utf-8")))
            except (json.JSONDecodeError, UnicodeError):
                raise ValueError("Fixture must be valid UTF-8 JSON.") from None
        else:
            login = args.user or os.environ.get("GITHUB_USERNAME")
            if not login:
                raise ValueError("Supply --user, set GITHUB_USERNAME, or select --demo or --fixture.")
            date_window = date_range(args, datetime.now(timezone.utc).date())
            days = fetch_calendar(login, os.environ.get("GITHUB_TOKEN", ""), date_window)
        if args.demo or args.fixture is not None:
            date_window = date_range(args, days[-1].date)
            if date_window is not None:
                days = date_window.filter(days)
        if args.check_calendar:
            print(f"Calendar: {days[0].date} through {days[-1].date}")
            print(f"{len(days)} calendar days · {sum(day.count for day in days):,} contributions")
            return 0

        if args.output.suffix.lower() != ".svg":
            raise ValueError("--output must have an .svg extension.")
        config = load_config(args.config)
        if args.theme == "both":
            outputs = (("dark", args.output), ("light", args.output.with_stem(args.output.stem + "-light")))
        else:
            outputs = (("dark" if args.theme == "midnight" else args.theme, args.output),)
        images = [(path, render(days, config, theme, width=args.width, height=args.height,
                                synthetic=bool(args.demo))) for theme, path in outputs]
        for path, svg in images:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(svg, encoding="utf-8")
            print(f"Wrote {path}")
    except (ValueError, OSError, OverflowError) as error:
        print(f"commitcity: {error}", file=sys.stderr)
        return 1
    return 0
