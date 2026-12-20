"""Defaults and validation for user-supplied appearance settings."""
from copy import deepcopy
import json
import math
from pathlib import Path
import re

DARK = {
    "background": "#070b15", "ink": "#f1f5f9", "ground": "#161f2e",
    "roof": "#52d8f5", "right": "#12223c", "left": "#203554",
    "muted": "#94a3b8", "grid": "#263550", "roof_low": "#24549c",
    "roof_medium": "#3688e4", "windows": "#9be7f5",
    "accent": "#52d8f5", "edge": "#070b15", "shadow": "#000000",
}
LIGHT = {
    "background": "#F1F5FC", "ink": "#28344F", "ground": "#E0EAF5",
    "roof": "#A9E0F3", "right": "#5482B3", "left": "#80ACD2",
    "muted": "#485A78", "grid": "#AABED8", "roof_low": "#7CB1D9",
    "roof_medium": "#92C8E9", "windows": "#183E69",
    "accent": "#175889", "edge": "#C1D2E5", "shadow": "#506F94",
}
DEFAULTS = {
    "projection": {"week_x": 21, "week_y": 3.9, "weekday_x": -18, "weekday_y": 12},
    "buildings": {"tile_size": 0.82, "min_height": 8, "max_height": 150,
                  "height_power": 0.65, "window_fraction": 0.72},
    "display": {"title": "CommitCity", "show_total": True, "show_labels": True,
                "show_command": True, "show_day_details": True, "show_windows": True,
                "show_grid": True, "grid_size": 60, "show_platform": True},
    "animation": {"fade": False, "duration": 0.8},
    "palettes": {"dark": DARK, "light": LIGHT},
}
BOUNDS = {
    "week_x": (5, 60), "week_y": (0, 30), "weekday_x": (-60, -5), "weekday_y": (1, 40),
    "tile_size": (0.2, 1), "min_height": (1, 300), "max_height": (1, 300),
    "height_power": (0.1, 3), "window_fraction": (0, 1), "grid_size": (12, 200),
    "duration": (0.1, 5),
}


def _apply(target: dict, changes: object, prefix: str = "") -> None:
    if not isinstance(changes, dict):
        raise ValueError(f"{prefix or 'Configuration'} must be a JSON object.")
    for key, value in changes.items():
        field = f"{prefix}.{key}" if prefix else key
        if key not in target:
            raise ValueError(f"Unknown configuration key: {field}")
        default = target[key]
        if isinstance(default, dict):
            _apply(default, value, field)
        elif type(default) is bool:
            if type(value) is not bool:
                raise ValueError(f"{field} must be true or false.")
            target[key] = value
        elif isinstance(default, (int, float)):
            low, high = BOUNDS[key]
            if type(value) not in (int, float) or not low <= value <= high:
                raise ValueError(f"{field} must be a number between {low} and {high}.")
            target[key] = value
        elif prefix.startswith("palettes."):
            if not isinstance(value, str) or not re.fullmatch(r"#[\da-fA-F]{6}", value, re.ASCII):
                raise ValueError(f"{field} must be a six-digit hex color.")
            target[key] = value
        else:
            if (not isinstance(value, str) or not value.strip() or len(value) > 80
                    or any(ord(ch) < 32 or ord(ch) in (0xFFFE, 0xFFFF)
                           or 0xD800 <= ord(ch) <= 0xDFFF for ch in value)):
                raise ValueError(f"{field} must be a single line of 1 to 80 printable characters.")
            target[key] = value


def load_config(path: Path | None = None) -> dict:
    config = deepcopy(DEFAULTS)
    if path is not None:
        try:
            changes = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, UnicodeError):
            raise ValueError("Appearance configuration must be valid UTF-8 JSON.") from None
        _apply(config, changes)
    if config["buildings"]["min_height"] > config["buildings"]["max_height"]:
        raise ValueError("buildings.min_height cannot exceed buildings.max_height.")
    return config


def display_size(natural_width: int, natural_height: int,
                 width: int | None, height: int | None) -> tuple[int, int]:
    if width and not height:
        height = max(1, math.ceil(natural_height * width / natural_width))
    if height and not width:
        width = max(1, math.ceil(natural_width * height / natural_height))
    return width or natural_width, height or natural_height
