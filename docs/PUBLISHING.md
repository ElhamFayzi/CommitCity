# Sharing CommitCity images

[Project README](../README.md) · [Usage guide](USAGE.md)

## Pick a data source

Use your GitHub calendar for a personal skyline. Use `--demo` for screenshots, examples, and bug reports that anyone can reproduce without a token.

```sh
python3 -m commitcity --demo bursts --theme both --output output/example.svg
```

The two images in `output/` show fictional activity and can be shared as examples. For profile integration, see the [README embed example](../README.md#add-it-to-your-profile) and the [automatic update guide](USAGE.md#automatic-updates).

## Understand what a live SVG shows

A live SVG reflects the contribution data visible to the credential that generated it. By default, the image includes a contribution total and embeds individual dates and counts as SVG titles. Anyone with access to the image can inspect those titles in its source.

Set `display.show_total` and `display.show_day_details` to `false` to omit the total and individual titles. The skyline still depicts the relative activity and the image description includes the month range. If the activity pattern itself is sensitive, use a synthetic calendar.

## Reuse the project

CommitCity is distributed under the [MIT License](../LICENSE). Include the copyright and license notices when redistributing the software or substantial portions of it. See the [rendering guide](ENGINE.md) for ways to adapt the engine and themes.
