# Contributing

Issues and pull requests are welcome. A few rules keep the repo honest.

## Before you open a PR

- Run the tests. Everything runs offline:

  ```bash
  uv run --with pytest --with pillow --with numpy --with pypdf --with cairosvg --with opencv-python-headless --with playwright==1.65.3 \
    python -m pytest tests -q
  ```

- Every script keeps its own PEP 723 header, so `uv run scripts/<name>.py` works with no setup. Add new
  dependencies there, not in a global requirements file.
- New gates and checks need a test with a fixture that fails and one that passes.

## Rules for docs and showcases

- Claims must be checkable. If the README says a gate catches something, a test or a showcase report should show it.
- Showcase work keeps its paper trail: brief, research, refs with licences, crit log, QA reports, provenance and a
  `CREDITS.md`. Generated images are labelled as generated.
- Report losses and failed crits as plainly as wins. A piece that doesn't pass `studio.py status` says so.
- Only commit assets whose licence allows it: CC0, OFL, MIT, Apache, or CC BY with credit. No font files under
  licences that forbid redistribution (for example Fontshare's ITF licence).
- No absolute home-directory paths, API keys or private brand data. Your own brands go in `house/HOUSE.md`, which is
  git-ignored.

## Security

Please report security problems privately, as described in [SECURITY.md](SECURITY.md).
