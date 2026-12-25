"""Configuration constants for the NASA Asteroid Tracker."""

from pathlib import Path
import os

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"

NASA_NEOWS_FEED_URL = "https://api.nasa.gov/neo/rest/v1/feed"
DEFAULT_API_KEY = os.environ.get("NASA_API_KEY", "DEMO_KEY")
DEFAULT_WINDOW_DAYS = 7  # NASA NeoWs feed API max span per request
MAX_API_DAYS = 7

# Conversion / reference constants
KM_PER_LUNAR_DISTANCE = 384_400.0
CACHE_FILENAME = "neo_raw_latest.json"
CSV_FILENAME = "asteroids_cleaned.csv"
DASHBOARD_FILENAME = "asteroid_dashboard.html"
METRICS_FILENAME = "summary_metrics.json"
