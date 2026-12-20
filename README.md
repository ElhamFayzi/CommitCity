# CommitCity

Turn a GitHub contribution calendar into an SVG cityscape. Each day occupies one tile, and its building height reflects how active that day was. View the same city in daylight or after dark.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="demos/steady.svg">
  <source media="(prefers-color-scheme: light)" srcset="demos/steady-light.svg">
  <img src="demos/steady.svg" alt="CommitCity demo showing a year of fictional contribution activity as blue buildings on a calendar grid" width="100%">
</picture>

*Synthetic calendar.* [Night](demos/steady.svg) · [Day](demos/steady-light.svg) · [Burst activity at night](demos/bursts.svg) · [Burst activity by day](demos/bursts-light.svg)

## Quick start

Use **Python 3.10 or newer**. Open a terminal in the project directory after downloading or cloning the source. The renderer uses the Python standard library, so you can run it directly from the checkout.

```sh
python3 -m commitcity --demo --theme both
```

Open `output/commitcity.svg` and `output/commitcity-light.svg` in a browser. Both are generated locally using the same fictional calendar. To try a different distribution, replace `--demo` with `--demo bursts`.

To use the `commitcity` command from other directories, install the checkout in a virtual environment.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
commitcity --help
```

This installation builds from the local source with setuptools. The direct command above skips the build step.

## Render your GitHub calendar

Set `GITHUB_TOKEN` in your shell through a secure prompt or your credential manager. The token needs access to the contribution calendar through GitHub GraphQL. The [usage guide](docs/USAGE.md#authenticate-locally) shows how to set it without adding the token to shell history.

```sh
python3 -m commitcity --user YOUR_USERNAME --last 365d \
  --theme both --output assets/commitcity.svg
```

- Omit the date flags to use GitHub’s default contribution calendar. Use `--last 90` for a trailing window, or `--from 2025-01-01 --to 2025-03-31` for an inclusive interval.
- Use `--theme dark` or `--theme light` for a single appearance. `--theme both` writes a second file with `-light` before the extension. Both images use one API response.
- Use `--width 1000` to fit an intrinsic width and retain the proportions. You can also specify a height.
- Add `--check-calendar` to confirm the dates and contribution total without creating any images.

Run `python3 -m commitcity --help` for the full argument list.

## Make it your own

Use a JSON file to override whichever defaults you want. This example makes the footprint narrower and the skyline shorter and adds a one-shot entrance fade.

```json
{
  "buildings": { "tile_size": 0.72, "max_height": 120 },
  "animation": { "fade": true, "duration": 1.2 }
}
```

Save the file as `commitcity.json`, then run:

```sh
python3 -m commitcity --demo --theme both --config commitcity.json
```

Start with [the example palette and projection](examples/cool-glass.json) or see the [complete configuration reference](docs/USAGE.md#configuration).

## Add it to your profile

Copy both rendered SVGs into the `assets/` directory of your GitHub profile repository. Add this snippet to its `README.md`.

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/commitcity.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/commitcity-light.svg">
  <img src="./assets/commitcity.svg" alt="My GitHub contribution history visualized as a city skyline" width="100%">
</picture>
```

To automate updates, copy [the example workflow](examples/update-profile.yml) to `.github/workflows/commitcity.yml` in your profile repository. The [setup instructions](docs/USAGE.md#automatic-updates) cover the renderer’s version pin, authentication, and the first manual run. The workflow uses a single calendar request and updates only the generated skyline files.

## How it works

The renderer maps each date to a week column and weekday row. Two angled vectors project the calendar grid onto the SVG canvas. Each active day becomes a shaded building with windows seeded by date. Heights are scaled to the busiest day in the selected range, so cities from different ranges are best compared by activity pattern. The renderer draws the buildings in depth order and applies a daylight or nighttime palette without changing their shapes.

[Rendering engine and extension guide](docs/ENGINE.md) · [CLI, configuration, and troubleshooting](docs/USAGE.md) · [Development and testing](CONTRIBUTING.md) · [Sharing rendered images](docs/PUBLISHING.md)

## License

CommitCity is available under the [MIT License](LICENSE).
