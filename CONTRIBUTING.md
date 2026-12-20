# Contributing to CommitCity

Use Python 3.10 or newer. Work from the source directory and run the standard-library test suite.

```sh
python3 -m unittest discover -s tests -v
python3 -m commitcity --demo --theme both --output output/smoke.svg
```

For changes to rendering, open both smoke images and check color contrast, face order, building edges, year and weekday labels, and small-screen readability. Use `--demo bursts` to check gaps. If you change animations, also view the SVG in a browser with reduced motion enabled.

- Put data and date cases in `tests/test_calendar.py`, HTTP behavior in `tests/test_github.py`, and SVG or CLI behavior in `tests/test_render_cli.py`.
- Use the synthetic generator, fictional fixtures, or mocked responses when adding tests. The tests and synthetic assets should run without credentials.
- Keep personal credentials and live GitHub output out of changes. Update the [usage guide](docs/USAGE.md) when adding options, and the [engine guide](docs/ENGINE.md) when changing geometry or data flow.
- In a proposed change, explain what changed, how you verified it, and include synthetic previews when the visuals changed.
