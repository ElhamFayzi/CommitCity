from contextlib import redirect_stderr, redirect_stdout
from datetime import date
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from commitcity.calendar import Day, synthetic_calendar
from commitcity.cli import main
from commitcity.config import load_config
from commitcity.render import render
from test_calendar import FIXTURE


class RenderingTests(unittest.TestCase):
    def test_day_and_night_share_geometry_and_use_distinct_paint(self):
        days = synthetic_calendar("steady")[:28]
        roots = [ET.fromstring(render(days, load_config(), theme, synthetic=True)) for theme in ("dark", "light")]
        shapes = [[node.get("points") for node in root.findall(".//{*}polygon")] for root in roots]
        self.assertEqual(*shapes)
        self.assertNotEqual(*(root.find("{*}rect").get("fill") for root in roots))
        self.assertTrue(all("Synthetic" in root.findtext("{*}desc") for root in roots))
        self.assertTrue(all(root.find(".//{*}script") is None for root in roots))

    def test_zero_day_has_one_flat_face_and_empty_input_fails(self):
        root = ET.fromstring(render([Day(date(2025, 1, 1), 0)], load_config()))
        self.assertEqual(len(root.findall(".//{*}polygon")), 1)
        with self.assertRaisesRegex(ValueError, "empty"):
            render([], load_config())

    def test_legacy_fixed_theme(self):
        root = ET.fromstring(render([Day(date(2025, 1, 1), 1)], load_config(), "sunset"))
        self.assertEqual(root.find("{*}rect").get("fill"), "#211327")
        self.assertIsNone(root.find(".//{*}pattern"))

    def test_animation_visibility_and_svg_escaping(self):
        config = load_config()
        config["display"].update(title="<&>", show_day_details=False, show_total=False,
                                 show_grid=False, show_windows=False, show_platform=False, show_labels=False)
        config["animation"]["fade"] = True
        root = ET.fromstring(render([Day(date(2025, 1, 1), 45)], config, width=720, height=500))
        self.assertEqual((root.get("width"), root.get("height")), ("720", "500"))
        self.assertEqual(root.findtext("{*}title"), "<&> contribution skyline")
        self.assertEqual(len(root.findall(".//{*}title")), 1)
        self.assertIsNone(root.find(".//{*}path"))
        self.assertIsNone(root.find(".//{*}pattern"))
        self.assertIn("prefers-reduced-motion", root.findtext("{*}style"))
        self.assertNotIn("45 contributions", root.findtext("{*}desc"))

    def test_configuration_is_merged_and_rejects_malformed_values(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "appearance.json"
            config.write_text('{"palettes":{"dark":{"ink":"#ffffff"}}}')
            loaded = load_config(config)
            self.assertEqual(loaded["palettes"]["dark"]["ink"], "#ffffff")
            self.assertIn("ground", loaded["palettes"]["dark"])
            for bad in ([], {"unknown": 2}, {"buildings": {"tile_size": 1.2}},
                        {"display": {"show_total": "false"}}, {"animation": {"duration": float("nan")}},
                        {"buildings": {"max_height": 5}}, {"palettes": {"light": {"ink": "url(evil)"}}}):
                config.write_text(json.dumps(bad))
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    load_config(config)


class CLITests(unittest.TestCase):
    def test_fixture_output_and_check_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "nested" / "city.svg"
            output = StringIO()
            with redirect_stdout(output):
                result = main(["--fixture", str(FIXTURE), "--output", str(target), "--check-calendar"])
            self.assertEqual(result, 0)
            self.assertFalse(target.exists())
            self.assertIn("2 calendar days · 4 contributions", output.getvalue())
            with redirect_stdout(StringIO()):
                result = main(["--fixture", str(FIXTURE), "--output", str(target), "--theme", "both",
                               "--from", "2025-01-01", "--to", "2025-01-01"])
            self.assertEqual(result, 0)
            for file in (target, target.with_stem("city-light")):
                self.assertEqual(len(ET.parse(file).findall(".//{*}polygon")), 3)

    def test_both_themes_fetch_once(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "city.svg"
            with patch.dict("os.environ", {"GITHUB_TOKEN": "test-token"}, clear=True), \
                    patch("commitcity.cli.fetch_calendar", return_value=[Day(date(2025, 1, 1), 4)]) as fetch, \
                    redirect_stdout(StringIO()):
                result = main(["--user", "example-user", "--theme", "both", "--output", str(output)])
            self.assertEqual(result, 0)
            fetch.assert_called_once()
            self.assertTrue(output.with_stem("city-light").exists())

    def test_offline_demo_without_credentials(self):
        with patch.dict("os.environ", {}, clear=True), redirect_stdout(StringIO()) as output:
            self.assertEqual(main(["--demo", "--last", "7d", "--check-calendar"]), 0)
        self.assertIn("7 calendar days", output.getvalue())

    def test_missing_user_and_conflicting_range_are_readable_errors(self):
        with patch.dict("os.environ", {}, clear=True), redirect_stderr(StringIO()) as output:
            self.assertEqual(main([]), 1)
        self.assertIn("Supply --user", output.getvalue())
        with redirect_stderr(StringIO()) as output:
            self.assertEqual(main(["--demo", "--from", "2025-01-01", "--to", "2025-01-02", "--last", "2"]), 1)
        self.assertIn("--last cannot", output.getvalue())
