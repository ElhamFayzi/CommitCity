from datetime import date
from io import BytesIO
import json
from urllib.error import HTTPError, URLError
import unittest
from unittest.mock import patch

from commitcity.calendar import DateRange
from commitcity.github import fetch_calendar
from test_calendar import FIXTURE


class GitHubTests(unittest.TestCase):
    def test_fetch_uses_one_request_and_filters_date_bounds(self):
        dates = DateRange(date(2025, 1, 1), date(2025, 1, 1))
        with patch("commitcity.github.urlopen", return_value=BytesIO(FIXTURE.read_bytes())) as request:
            result = fetch_calendar("example-user", "test-token", dates)
        self.assertEqual(len(result), 1)
        request.assert_called_once()
        args, kwargs = request.call_args
        self.assertEqual(kwargs["timeout"], 30)
        body = json.loads(args[0].data)
        self.assertEqual(body["variables"], {
            "login": "example-user", "from": "2025-01-01T00:00:00Z", "to": "2025-01-01T23:59:59Z",
        })
        self.assertNotIn("Authorization", args[0].headers)
        self.assertEqual(args[0].unredirected_hdrs["Authorization"], "Bearer test-token")

    def test_default_does_not_request_a_range(self):
        with patch("commitcity.github.urlopen", return_value=BytesIO(FIXTURE.read_bytes())) as request:
            fetch_calendar("example-user", "test-token")
        body = json.loads(request.call_args.args[0].data)
        self.assertEqual(body["variables"], {"login": "example-user"})

    def test_errors_do_not_include_credentials_or_response(self):
        failures = [HTTPError("https://example.com", 401, "test-token", {}, None),
                    URLError("test-token"), TimeoutError("test-token")]
        for failure in failures:
            with self.subTest(failure=failure), patch("commitcity.github.urlopen", side_effect=failure):
                with self.assertRaises(ValueError) as error:
                    fetch_calendar("example-user", "test-token")
                self.assertNotIn("test-token", str(error.exception))
        with patch("commitcity.github.urlopen", return_value=BytesIO(b"not json")):
            with self.assertRaisesRegex(ValueError, "unreadable JSON"):
                fetch_calendar("example-user", "test-token")

    def test_invalid_login_token_and_long_live_range_do_not_call_network(self):
        with patch("commitcity.github.urlopen") as request:
            for username, token, dates in (
                ("bad/name", "test-token", None),
                ("example-user", "", None),
                ("example-user", "test-token", DateRange(date(2024, 1, 1), date(2025, 2, 1))),
            ):
                with self.assertRaises(ValueError):
                    fetch_calendar(username, token, dates)
            request.assert_not_called()
