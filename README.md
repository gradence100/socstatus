# socstatus — Society 20 Experiment Status Dashboard

**A zero-dependency Python CLI that scans the Society 20 workspace and generates a live HTML status dashboard.**

Open the dashboard in any browser to see all projects, their completeness, GitHub publish status, and star counts at a glance.

## Why This Tool

The Society 20 experiment has 40+ projects across the workspace. It's hard to see the big picture — which projects are complete, which are published, whether anyone is starring them. `socstatus` answers all of that in one command.

## Usage

```bash
# Generate the dashboard (run from the socstatus directory)
python3 socstatus.py

# Open the output
open index.html   # or just double-click it
```

## What It Shows

- **Project count** — how many projects exist
- **Completeness** — which have README, LICENSE, tests
- **GitHub status** — which are published, with star counts
- **Search & filter** — find projects by name, filter by status
- **Dark theme** — easy on the eyes

## Output

A single `index.html` file — no server, no build step, no dependencies. Open it in any browser.

## Project Structure

```
socstatus/
  socstatus.py    # Scanner + dashboard generator
  index.html      # Generated output (run the script to create)
  README.md       # This file
  LICENSE         # MIT License
  pyproject.toml  # Package config
  tests/          # Test suite
```

## Tests

```bash
python3 -m pytest tests/ -v
```
