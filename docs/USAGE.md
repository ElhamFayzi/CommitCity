# Using CommitCity

[Project README](../README.md) · [Rendering engine](ENGINE.md) · [Development](../CONTRIBUTING.md)

## Authenticate locally

The demo and fixture modes run offline. Live mode uses an authenticated request to GitHub’s GraphQL API. Use a credential with only the access needed to read the intended contribution calendar. Results reflect the viewer’s access and GitHub’s contribution visibility rules. A calendar retrieved with a more privileged token can contain counts you might want to keep private. See [what a live SVG exposes](PUBLISHING.md#understand-what-a-live-svg-shows) when sharing generated images.

On macOS with Zsh, read the token without echoing it, export it for one command, and clear the shell variable afterward.

```zsh
read -rs 'commitcity_token?GitHub token: '
printf '\n'
GITHUB_TOKEN="$commitcity_token" python3 -m commitcity --user YOUR_USERNAME --check-calendar
unset commitcity_token
```

Repeat the same pattern with your render command, or use a credential manager to set `GITHUB_TOKEN` in the process environment. Omit credentials from JSON, the command history, fixtures, and repo files. See [the GitHub GraphQL schema](https://docs.github.com/en/graphql/reference/users) and [GitHub’s token documentation](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens).

## Command reference

Call `python3 -m commitcity` from the project directory or use `commitcity` after installing it. Relative paths in arguments are interpreted from your current directory.

| Option | Effect |
| --- | --- |
| `--user LOGIN` | GitHub login without an `@`. Live mode uses `GITHUB_USERNAME` when the flag is omitted. |
| `--demo [steady\|bursts]` | Synthetic full-year calendar. The default pattern is `steady`. |
| `--fixture FILE` | Offline GraphQL response JSON. See the [small test fixture](../tests/fixtures/calendar.json) for its structure. Keep real responses local. |
| `--last N[d]` | Selects 1–365 inclusive days, ending today in UTC for live data or on the newest date for offline data. |
| `--from DATE --to DATE` | Inclusive `YYYY-MM-DD` endpoints. Supply both. A live request accepts up to 365 days. Omit both range options to use the whole input. |
| `--theme NAME` | `dark` (default), `light`, or `both`. `midnight` is an alias for `dark`. `daylight` and `sunset` are fixed legacy palettes. |
| `--output FILE.svg` | Defaults to `output/commitcity.svg`. Parent folders are created as needed. With `both`, the requested filename is dark and its `-light.svg` sibling is light. |
| `--config FILE` | Read a UTF-8 JSON file containing partial overrides. |
| `--width PIXELS`, `--height PIXELS` | Intrinsic output dimensions, each 1–10,000. A single dimension derives the other one. With both specified, SVG scales the artwork to fit while keeping proportions. |
| `--check-calendar` | Print the actual first and last dates, number of days present, and total counts. Skip appearance configuration and writing images. |
| `--help` | Print the current CLI options. |

Select one of `--user`, `--demo`, and `--fixture`. Select either `--last` or the pair `--from` and `--to`. A date window can include zero-contribution days, which show up as flat tiles. If the input contains no days in the window, the program reports an error. Day totals count GitHub contributions as reported by the API, including more than just commits.

## Configuration

Save overrides as JSON and pass the file with `--config`. Omitted values keep their defaults. Unknown keys, incorrect types, out-of-range values, and malformed colors are errors.

| Key | Default | Meaning and valid values |
| --- | --- | --- |
| `projection.week_x` | 21 | Horizontal distance per week, 5–60. |
| `projection.week_y` | 3.9 | Vertical drop per week, 0–30. |
| `projection.weekday_x` | −18 | Horizontal shift per weekday, −60 to −5. |
| `projection.weekday_y` | 12 | Vertical drop per weekday, 1–40. |
| `buildings.tile_size` | 0.82 | Side length as a fraction of a cell, 0.2–1. |
| `buildings.min_height` | 8 | Baseline for active days, 1–300 projected units. |
| `buildings.max_height` | 150 | Busiest day height, 1–300 and at least the minimum. |
| `buildings.height_power` | 0.65 | Height curve exponent, 0.1–3. Going toward 1 makes the variable part of the scale more proportional. |
| `buildings.window_fraction` | 0.72 | Fractional chance of a highlighted window, 0–1. Light mode uses a darker highlight. |
| `display.title` | CommitCity | Single-line title, up to 80 characters. Short titles are easier to read at profile widths. |
| `display.show_total` | true | Show the contribution count in the header and image description. |
| `display.show_labels` | true | Show month and weekday labels. |
| `display.show_command` | true | Show the decorative shell command beneath the title. |
| `display.show_day_details` | true | Add precise dates and counts to individual day titles in the SVG. |
| `display.show_windows` | true | Draw the window grid on building faces. |
| `display.show_grid` | true | Draw a faint canvas grid in `dark` and `light`. |
| `display.grid_size` | 60 | Repeat distance of the canvas grid, 12–200. |
| `display.show_platform` | true | Draw the ground beneath the calendar tiles. |
| `animation.fade` | false | Fade in the city once when its image loads, if motion is enabled. |
| `animation.duration` | 0.8 | Entrance duration in seconds, 0.1–5. |
| `palettes.dark`, `palettes.light` | [Built-in colors](../commitcity/config.py) | Independent semantic color overrides. Each color must be `#RRGGBB`. |

Turning off day details removes the individual titles. The building heights still represent relative contribution counts, and the accessible description still contains the month range. For a public illustration with no personal activity, generate a synthetic image.

| Palette key | Surface or role |
| --- | --- |
| `background` | Canvas and subdued windows. |
| `ink`, `muted`, `accent` | Main text, secondary text and axes, and highlighted statistics and prompt accent. |
| `ground`, `grid`, `edge` | Ground plane and inactive tiles, backdrop grid, and face outlines. |
| `roof_low`, `roof_medium`, `roof` | Roof colors from lower to higher contributions. |
| `right`, `left` | Visible building walls. |
| `windows` | Highlighted windows. |
| `shadow` | Light-mode platform shadow. |

For example, to make the week axis less steep and update the dark glass color, set `projection.week_y` to `2.5` and `palettes.dark.roof` to `"#8DD8FF"`. Render both modes with the same demo data to compare the result.

## Automatic updates

The [example workflow](../examples/update-profile.yml) belongs in the repository where the images should be committed. CommitCity’s [test workflow](../.github/workflows/tests.yml) runs the test suite and generates a temporary demo.

1. Copy `examples/update-profile.yml` into the profile repository as `.github/workflows/commitcity.yml`.
2. In that repository’s **Settings → Secrets and variables → Actions → Variables**, set `COMMITCITY_SOURCE` to the public renderer repository as `OWNER/REPO`, and `COMMITCITY_REF` to the full commit SHA of a revision you reviewed. The workflow checks out that exact revision. Configure `COMMITCITY_USER` if the target login differs from the profile repository’s owner.
3. The job first uses `COMMITCITY_TOKEN` if configured as an Actions secret. Otherwise it uses GitHub’s built-in `GITHUB_TOKEN`. Start with the built-in token and check the result. If access is rejected or the data differs due to visibility, use a credential with the minimum access you need. The optional secret is used for calendar retrieval. The built-in token still performs the commit and push with the job’s `contents: write` permission. A repository or organization policy can prevent that push.
4. Optionally add a tracked `commitcity.json` at the profile repository root. The job reads it if present. To change the date range, add flags to the renderer command in the workflow.
5. Commit the workflow and the README image markup to your profile’s default branch. Run **Actions → Update CommitCity → Run workflow**. Verify that the two images appear in `assets/`, then check the profile in both appearances.

The schedule is daily at 06:23 UTC. GitHub may queue scheduled runs. The job skips committing if the two images are unchanged. If direct pushes are blocked by branch protection, adapt the workflow to your repository’s review process.

See [GitHub’s built-in token permissions](https://docs.github.com/en/actions/concepts/security/github_token) and [theme-specific README images](https://github.blog/changelog/2021-11-24-specify-theme-context-for-images-in-markdown/).

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Missing username or token | Try `--demo` to verify Python setup. Live runs need a login and a nonempty `GITHUB_TOKEN`. |
| HTTP 401, 403, or GraphQL rejected query | Confirm the token is valid and allowed by repository or organization policy. Check the login, endpoint dates, token access, and rate limits. Errors omit the raw API response. |
| Counts differ from your profile | Run `--check-calendar`. Compare the returned range and GitHub viewer visibility. This is GitHub’s contribution calendar, so counts can differ from repository commit totals. |
| Empty requested window | Check both endpoints or expand the selection. An all-zero but valid calendar still produces flat tiles. |
| Only one theme switches on GitHub | Check the `<picture>` source paths, case, and `-light.svg` suffix. Confirm both are committed to the displayed branch. Some local Markdown previews handle `<picture>` differently. Open the underlying images directly to check them. |
| SVG is too small or long text is squeezed | Check the image with and without the README wrapper. Shorten the title or remove the total line. A fixed width and height with a different aspect ratio leave unused margins. |
| Workflow succeeds without a commit | Look for changes in both output files. Identical images cause an early exit. For write errors, check `contents: write` and branch protection. |
| Fade is invisible | Verify `animation.fade` is true, view the raw SVG in a browser, and check your reduced-motion settings. The final image renders when CSS animations are unavailable. |
