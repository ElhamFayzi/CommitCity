"""Paint the projected city as SVG. No assets, fonts, or scripts are loaded."""
from calendar import month_abbr
import math
from random import Random
from xml.etree.ElementTree import Element, SubElement, tostring

from .calendar import Day
from .config import display_size
from .geometry import Projection, building_height, calendar_positions

FIXED_PALETTES = {
    "daylight": ("#f4f8fc", "#172b46", "#dbe6f1", "#3794fc", "#2464bb", "#194d92"),
    "sunset": ("#211327", "#ffe8dc", "#432640", "#ffae83", "#bd5476", "#853e67"),
}


def add_windows(tile, walls, day, light, shadow, fraction):
    # Seeding by date keeps the window layout stable between renders and themes.
    rng = Random(day.toordinal())
    lit_windows, dark_windows = [], []
    for wall, columns in zip(walls, (2, 3)):
        bottom_left, bottom_right, _, top_left = wall
        height = bottom_left[1] - top_left[1]
        dx = (bottom_right[0] - bottom_left[0]) / columns
        dy = (bottom_right[1] - bottom_left[1]) / columns
        for floor in range(int(height / 9)):
            for column in range(columns):
                offset = column + 0.18
                x = bottom_left[0] + offset * dx
                y = bottom_left[1] + offset * dy - floor * 9 - 3
                window = (f"M{x:.1f},{y:.1f} l{dx * 0.62:.1f},{dy * 0.62:.1f} "
                          f"v-3.5 l{-dx * 0.62:.1f},{-dy * 0.62:.1f} Z")
                (lit_windows if rng.random() < fraction else dark_windows).append(window)
    for windows, color in ((dark_windows, shadow), (lit_windows, light)):
        if windows:
            SubElement(tile, "path", d=" ".join(windows), fill=color, attrib={"aria-hidden": "true"})


def add_grid(svg, width, height, palette, size):
    pattern = SubElement(SubElement(svg, "defs"), "pattern", id="city-grid",
                         width=str(size), height=str(size), patternUnits="userSpaceOnUse")
    SubElement(pattern, "path", d=f"M0 {size}V0H{size}", fill="none", stroke=palette["grid"],
               attrib={"stroke-opacity": "0.30"})
    SubElement(svg, "rect", width=str(width), height=str(height), rx="24", fill="url(#city-grid)")


def add_header(svg, width, display, palette, span, total, synthetic):
    header = SubElement(svg, "g", fill=palette["ink"], attrib={"font-family": "system-ui, sans-serif"})
    title_size = min(46, int((width - (360 if display["show_total"] else 42))
                              / (max(1, len(display["title"])) * 0.8)))
    SubElement(header, "text", x="18", y="62", attrib={
        "font-size": str(title_size), "font-weight": "700",
    }).text = display["title"]
    if display["show_command"]:
        command = SubElement(header, "text", x="18", y="97", attrib={
            "font-family": "ui-monospace, SFMono-Regular, Consolas, monospace",
            "font-size": "23", "font-weight": "600",
        })
        SubElement(command, "tspan", fill=palette["accent"]).text = "$"
        SubElement(command, "tspan").text = " commitcity" + (f" --last {span}d" if span <= 365 else "")
        comment = "synthetic demo data" if synthetic else "one building per active day"
        SubElement(command, "tspan", fill=palette["muted"], attrib={"font-size": "20"}).text = f"  # {comment}"
    if display["show_total"]:
        SubElement(header, "text", x=str(width - 18), y="62", fill=palette["accent"], attrib={
            "font-size": "46", "font-weight": "700", "text-anchor": "end",
        }).text = f"{total:,}"
        SubElement(header, "text", x=str(width - 18), y="97", fill=palette["muted"], attrib={
            "font-size": "24", "text-anchor": "end",
        }).text = "Contributions"


def add_labels(svg, projection, positions, week_end, transform, color, side):
    labels = SubElement(svg, "g", fill=color, transform=transform, attrib={
        "font-family": "system-ui, sans-serif", "font-size": "18",
        "text-anchor": "middle", "dominant-baseline": "central",
    })
    months = {}
    for day, week, _ in sorted(positions, key=lambda item: item[0].date):
        months.setdefault((day.date.year, day.date.month), week)
    month_starts = list(months.items())
    if len(month_starts) > 1 and month_starts[1][1] - month_starts[0][1] < 3:
        month_starts.pop(0)
    for (_, month), week in month_starts:
        x, y = projection.project(week + side / 2, 7)
        SubElement(labels, "text", x=f"{x:.2f}", y=f"{y + 27:.2f}").text = month_abbr[month]
    for weekday, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        x, y = projection.project(week_end, weekday + side / 2)
        SubElement(labels, "text", x=f"{x + 8:.2f}", y=f"{y + 10:.2f}", attrib={
            "font-size": "12", "text-anchor": "start",
        }).text = label


def render(days: list[Day], config: dict, theme: str = "dark", *,
           width: int | None = None, height: int | None = None, synthetic: bool = False) -> str:
    positions = calendar_positions(days)
    projection = Projection(**config["projection"])
    settings, display = config["buildings"], config["display"]
    side = settings["tile_size"]
    peak = max(day.count for day in days)
    buildings = []
    for day, x, y in positions:
        elevation = building_height(day.count, peak, settings["min_height"],
                                    settings["max_height"], settings["height_power"])
        buildings.append((day, projection.faces(x, y, elevation, side)))

    week_end = max(x for _, x, _ in positions) + 1
    platform = [projection.project(x, y) for x, y in ((0, 0), (week_end, 0), (week_end, 7), (0, 7))]
    points = [point for _, building in buildings for face in building for point in face] + platform
    min_x, max_x = min(x for x, _ in points), max(x for x, _ in points)
    min_y, max_y = min(y for _, y in points), max(y for _, y in points)
    canvas_width = max(1404, math.ceil(max_x - min_x + 152))
    canvas_height = max(811, math.ceil(max_y - min_y + 350))
    output_width, output_height = display_size(canvas_width, canvas_height, width, height)

    fixed = theme in FIXED_PALETTES
    if fixed:
        background, ink, ground, roof, right, left = FIXED_PALETTES[theme]
        palette = dict(background=background, ink=ink, ground=ground, roof=roof,
                       right=right, left=left, muted=ink, edge=background,
                       windows=ink, accent=right if theme == "daylight" else roof)
    else:
        palette = config["palettes"][theme]
    svg = Element("svg", xmlns="http://www.w3.org/2000/svg",
                  viewBox=f"0 0 {canvas_width} {canvas_height}",
                  width=str(output_width), height=str(output_height), role="img",
                  attrib={"aria-labelledby": "title description"})
    SubElement(svg, "title", id="title").text = display["title"] + " contribution skyline"
    start, end = min(day.date for day in days), max(day.date for day in days)
    total = sum(day.count for day in days)
    description = f"{start:%b %Y} – {end:%b %Y}. Each tile is a day. Taller buildings represent more contributions."
    if display["show_total"]:
        description += f" {total:,} contributions."
    if synthetic:
        description = "Synthetic demo data. " + description
    SubElement(svg, "desc", id="description").text = description
    SubElement(svg, "rect", width=str(canvas_width), height=str(canvas_height), rx="24",
               fill=palette["background"])
    if display["show_grid"] and not fixed:
        add_grid(svg, canvas_width, canvas_height, palette, display["grid_size"])
    add_header(svg, canvas_width, display, palette, (end - start).days + 1, total, synthetic)

    if config["animation"]["fade"]:
        duration = config["animation"]["duration"]
        SubElement(svg, "style").text = (
            "@keyframes city-appear { from { opacity: .18 } to { opacity: 1 } }"
            f".city-tiles {{ animation: city-appear {duration}s ease-out both }}"
            "@media (prefers-reduced-motion: reduce) { .city-tiles { animation: none } }"
        )

    offset_x = (canvas_width - max_x - min_x) / 2 + 10
    offset_y = (canvas_height - max_y - min_y) / 2 - 10
    transform = f"translate({offset_x:.2f} {offset_y:.2f})"
    city = SubElement(svg, "g", transform=transform, attrib={"class": "city-tiles"})
    if display["show_platform"]:
        outline = " L ".join(f"{x:.2f},{y:.2f}" for x, y in platform)
        attrs = {"stroke-opacity": "0.32"}
        if theme == "light":
            attrs["style"] = f'filter:drop-shadow(0 5px 6px {palette["shadow"]}35)'
        SubElement(city, "path", d=f"M {outline} Z", fill=palette["ground"],
                   stroke=palette["muted"], attrib=attrs)

    roofs = ((palette["roof"],) * 3 if fixed else
             tuple(palette[key] for key in ("roof_low", "roof_medium", "roof")))
    for day, building in buildings:
        tile = SubElement(city, "g")
        if display["show_day_details"]:
            SubElement(tile, "title").text = f"{day.date} · {day.count} contributions"
        if day.count:
            roof_color = roofs[min(2, int(3 * day.count / peak))]
            colors = (palette["right"], palette["left"], roof_color)
        else:
            colors = (palette["ground"],)
        for face, color in zip(building, colors):
            points_attr = " ".join(f"{x:.2f},{y:.2f}" for x, y in face)
            SubElement(tile, "polygon", points=points_attr, fill=color, stroke=palette["edge"],
                       attrib={"stroke-width": "0.65", "stroke-linejoin": "round"})
        if day.count and display["show_windows"]:
            add_windows(tile, building[:2], day.date, palette["windows"], palette["background"],
                        settings["window_fraction"])
    if display["show_labels"]:
        add_labels(svg, projection, positions, week_end, transform, palette["muted"], side)
    return tostring(svg, encoding="unicode") + "\n"
