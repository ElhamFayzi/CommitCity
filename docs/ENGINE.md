# Inside the rendering engine

[Project README](../README.md) · [Configuration and usage](USAGE.md) · [Testing and contributions](../CONTRIBUTING.md)

CommitCity turns calendar data into projected building geometry, then draws it using a day or night palette. Both palettes share the same layout and height scale. JSON configuration lets you change the geometry and appearance independently.

## Project map

| Path | Responsibility |
| --- | --- |
| [`commitcity/__main__.py`](../commitcity/__main__.py) | Entry point for `python -m commitcity`. |
| [`commitcity/cli.py`](../commitcity/cli.py) | Parse input, date range, appearance, and size options, then choose and write the outputs. |
| [`commitcity/github.py`](../commitcity/github.py) | Authenticated GraphQL client. Query one calendar and sanitize errors. |
| [`commitcity/calendar.py`](../commitcity/calendar.py) | `Day` and `DateRange` models, GraphQL JSON validation, and seeded synthetic input. |
| [`commitcity/geometry.py`](../commitcity/geometry.py) | Assign calendar coordinates, calculate heights, project points, and build visible faces. |
| [`commitcity/render.py`](../commitcity/render.py) | Assemble SVG layers, color surfaces, draw windows and labels, and optionally animate the city. |
| [`commitcity/config.py`](../commitcity/config.py) | Built-in palettes, numeric defaults, override validation, and output dimension calculations. |
| [`pyproject.toml`](../pyproject.toml) | Python version, setuptools build metadata, and the installed `commitcity` entry point. The renderer has no third-party runtime packages. |
| [`examples/`](../examples/) | A JSON appearance preset and a reusable profile workflow. |
| [`demos/`](../demos/) | Four checked-in SVGs rendered from two synthetic calendars. Regenerate them from source. |
| [`tests/`](../tests/) | Unit tests, mocked HTTP requests, CLI tests, and a small fictional GraphQL fixture. |
| [`.github/workflows/tests.yml`](../.github/workflows/tests.yml) | Runs credential-free tests and demo generation. |

```mermaid
flowchart LR
    GitHub[GitHub GraphQL] --> Fetch[github.fetch_calendar]
    Fetch --> Parser[calendar.parse_calendar]
    Fixture[Offline JSON] --> Parser
    Parser --> Days[Validated Day records]
    Demo[Seeded demo generator] --> Days
    Days --> Layout[Week and weekday coordinates]
    Config[Validated JSON overrides] --> Layout
    Config --> Renderer[SVG renderer]
    Layout --> Faces[Heights and projected faces]
    Faces --> Renderer
    Renderer --> Dark[Dark SVG]
    Renderer --> Light[Light SVG]
    Dark --> Image[README picture element]
    Light --> Image
```

## Calendar input

`fetch_calendar()` sends a POST query to `https://api.github.com/graphql` using Python’s `urllib.request`. The username and dates are GraphQL variables, and the token travels in the authorization header. With explicit dates, it sends UTC day bounds and filters the returned dates again. Both appearances use the same list of `Day` records. Timeouts and API errors surface as concise messages without logging response bodies or headers.

The response parser reads `data.user.contributionsCollection.contributionCalendar.weeks[].contributionDays[]`. It validates nonnegative integer counts, parses dates, rejects duplicate dates, and returns records in chronological order. It retains inactive days. Missing dates stay missing, so the middle of a chart can have a gap if a sparse fixture skips an entry. An all-zero calendar yields a flat city. An empty calendar is an error.

`synthetic_calendar()` generates 365 days starting on January 1, 2025. Both patterns use a fixed random seed and a weighted sample of possible counts. The steady generator makes weekdays more active, while bursts assigns most activity to short sprints. Synthetic renders identify the data as fictional in their SVG descriptions and in the command line when shown.

## From dates to buildings

### Align the calendar

`calendar_positions()` finds the Sunday on or before the first date. For each date, it calculates the number of elapsed days since that Sunday and uses `divmod(elapsed, 7)` to get the week column and weekday row. A Wednesday in the first partial week is at `(0, 3)`. The next Sunday starts at `(1, 0)`. This keeps the layout aligned even when the date range starts midweek.

### Scale the height

Let `c` be the day’s contribution count and `p` the maximum count among the selected days. The default elevation is:

```text
                 ⎧ 0                                         c = 0
height(c, p) =   ⎨
                 ⎩ 8 + (150 − 8) × (c / p)^0.65             c > 0
```

The renderer scales against the selected calendar’s peak. A peak of 20 puts a day with 5 contributions at about 65.7 projected units. The default exponent makes lower counts more visible. The peak reaches 150 and an inactive day never enters the division. Heights are relative across different date selections.

### Project and shade the faces

The projection is orthographic and uses an isometric-style view with unequal axis slopes. With week `x`, weekday `y`, and height `z`, the default mapping is:

```text
u = 21x − 18y
v = 3.9x + 12y − z

week axis     (21, 3.9)
weekday axis (-18, 12)
up axis        (0, -1)
```

SVG coordinates increase downward, so height subtracts from `v`. To calculate a point at `(2, 3, 20)`, use `u = 42 − 54 = −12` and `v = 7.8 + 36 − 20 = 23.8`. Each side of the default footprint occupies 0.82 of one calendar cell, which leaves a gap for the streets. `Projection.faces()` constructs the four base corners once, projects a matching set at roof height, and joins the corners into two walls and a roof. Inactive days receive one flat polygon.

`calendar_positions()` sorts by `(week + weekday, week)`. The renderer draws the platform first, then paints each tile’s faces and detail paths together. A nearer tile can cover part of a farther wall or its windows because SVG paints later elements over earlier ones. This ordering is designed for the supported viewing directions and separate footprints. If you change the projection to face the city from a different quadrant or add overhanging geometry, reconsider which walls are visible and how to sort them.

### Add building details

`add_windows()` reads the lower edge and vertical height of each wall. It subdivides one wall into two columns and the other into three, then lays out a row every nine height units. The window paths follow the wall’s projected slope. A random generator seeded with the day’s ordinal picks the highlighted windows, so rendering the two themes preserves the exact window positions and pattern. Two SVG paths per building batch the highlighted and subdued windows.

`render()` picks one of three roof colors from the contribution count relative to the peak. The two walls use separate tones. Lit windows read as cyan accents at night. In daylight, the lighter walls use darker blue window details and the ground can cast a soft blue-gray shadow. The background grid is an SVG pattern with low-opacity lines. The platform stays behind flat calendar tiles, and weekday and month labels are added last.

### Fit the SVG

The renderer measures the projected corners of the platform and the buildings, creates a padded canvas of at least `1404 × 811` viewBox units, then centers the city in it. The size flags only change the intrinsic SVG dimensions. This preserves the projection even when a browser or README scales the image. The SVG uses local system font stacks, accessible titles and descriptions, and self-contained shapes and styles.

## Theme selection and animation

`config.py` provides semantic color maps. The same `render()` function uses either map to paint the same geometry. Legacy `daylight` and `sunset` have fixed colors and a simpler background. The README’s `picture` element lets the browser select one complete image using `prefers-color-scheme`.

The city is static by default. With `animation.fade` enabled, a CSS keyframe animates the platform and building groups from 18% opacity to full opacity using `ease-out`. It runs once per SVG load. `prefers-reduced-motion` removes the animation, and the groups are fully visible when CSS animation support is unavailable. Keep a complete static appearance when adding effects.

## Extend the renderer

1. **Try an appearance override first.** Use `projection.week_y` to change the slope of the week axis or `buildings.height_power` to change the contrast between quiet and busy days. Compare the exact same demo calendar between versions so changes are visible.
2. **Give geometry changes a predictable contract.** For example, to add diverse roof shapes, create the additional roof geometry in `geometry.py`. Keep the first two wall entries in `Projection.faces()` compatible with `add_windows()`, or change that interface and its callers together. Add the new vertices to the canvas bounds and preserve the painter order.
3. **Route paint through theme tokens.** To set an independent color for subdued windows, add a color to both `DARK` and `LIGHT` in `config.py`. Add a fallback for the fixed palettes, then change the renderer’s `add_windows()` call to use the new token. Document it and test a palette override.
4. **Test geometry and rendering separately.** Use direct assertions on projected coordinates and SVG XML assertions on polygons, paths, and colors. After tests pass, open both synthetic samples in a browser at normal and narrow widths.

### Rebuild the checked-in images

Run these from the project root. Both patterns and both appearances are generated offline.

```sh
python3 -m commitcity --demo steady --theme both --output demos/steady.svg
python3 -m commitcity --demo bursts --theme both --output demos/bursts.svg
```
