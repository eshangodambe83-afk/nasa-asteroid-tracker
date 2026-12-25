# NASA Asteroid Tracker

Interactive Near-Earth Object (NEO) tracker powered by NASA's public **NeoWs (Near Earth Object Web Service)** REST API.

- **Live Demo (Netlify):** https://nasa-asteroid-tracker-app.netlify.app
- **Source Code (GitHub):** https://github.com/eshangodambe83-afk/nasa-asteroid-tracker

## Features
- Pulls live 7-day asteroid close-approach data from NASA's NeoWs feed (`DEMO_KEY` by default, or your own `NASA_API_KEY`).
- Automatically caches raw JSON snapshots locally in `data/neo_raw_latest.json` with offline fallback.
- Cleans and normalizes nested API JSON into a typed CSV (`data/asteroids_cleaned.csv`) and summary metrics (`outputs/summary_metrics.json`).
- Generates a self-contained interactive dark-theme HTML dashboard (`outputs/asteroid_dashboard.html`) with:
  - KPI summary cards (total NEOs, potentially hazardous count, closest approach, largest asteroid, fastest velocity)
  - Size vs. Miss Distance scatter plot (bubble size = velocity, color = hazardous status)
  - Top 15 Largest NEOs bar chart
  - Top 15 Closest Approaches bar chart
  - Daily Close Approaches stacked bar chart
  - Relative Velocity distribution histogram
  - Live searchable, sortable, filterable asteroid table with NASA JPL links

## Setup & Usage

```bash
cd "asteroid-tracker"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Fetch live NASA data and build dashboard
python -m src.main --days 7 --sort-by size

# Use your own NASA API key (optional, higher rate limits)
export NASA_API_KEY="your_key_here"
python -m src.main --days 7

# Rebuild from cached snapshot offline
python -m src.main --offline
```

Open `outputs/asteroid_dashboard.html` in any browser to explore the interactive charts and table.

## Tests

```bash
pytest -v
```
