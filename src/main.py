"""CLI entrypoint for the NASA Asteroid Tracker."""

from __future__ import annotations

import argparse
import json
import logging
from datetime import date, timedelta

from .config import (
    CSV_FILENAME,
    DASHBOARD_FILENAME,
    DATA_DIR,
    DEFAULT_WINDOW_DAYS,
    METRICS_FILENAME,
    OUTPUTS_DIR,
)
from .dashboard import build_dashboard
from .fetcher import fetch_neo_feed
from .processor import (
    SORT_COLUMNS,
    compute_summary_metrics,
    parse_neo_payload,
    sort_asteroids,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch NASA Near-Earth Object data and build an interactive dashboard."
    )
    parser.add_argument(
        "--start-date",
        type=date.fromisoformat,
        default=date.today(),
        help="Start date in YYYY-MM-DD format (default: today).",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=DEFAULT_WINDOW_DAYS,
        help="Number of days to fetch (1-7, default: 7).",
    )
    parser.add_argument(
        "--api-key",
        type=str,
        default=None,
        help="NASA API key (defaults to NASA_API_KEY env var or DEMO_KEY).",
    )
    parser.add_argument(
        "--sort-by",
        choices=list(SORT_COLUMNS.keys()),
        default="distance",
        help="Sort order for CLI table output (default: distance).",
    )
    parser.add_argument(
        "--hazardous-only",
        action="store_true",
        help="Filter CLI preview to potentially hazardous asteroids only.",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Use cached JSON snapshot instead of calling NASA API.",
    )
    return parser.parse_args()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    args = parse_args()

    end_date = args.start_date + timedelta(days=args.days - 1)
    payload, source = fetch_neo_feed(
        start_date=args.start_date,
        end_date=end_date,
        api_key=args.api_key,
        offline=args.offline,
    )

    df = parse_neo_payload(payload)
    if df.empty:
        raise RuntimeError("No Near-Earth Objects found for the requested date window.")

    sorted_df = sort_asteroids(df, sort_by=args.sort_by, hazardous_only=args.hazardous_only)
    metrics = compute_summary_metrics(df, source=source)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

    csv_path = DATA_DIR / CSV_FILENAME
    metrics_path = OUTPUTS_DIR / METRICS_FILENAME
    dashboard_path = OUTPUTS_DIR / DASHBOARD_FILENAME

    sorted_df.to_csv(csv_path, index=False)
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    build_dashboard(df, metrics, dashboard_path)

    print(f"\nData source: {source}")
    print(
        f"Tracked {metrics['total_asteroids']} NEOs "
        f"({metrics['hazardous_count']} potentially hazardous, "
        f"{metrics['hazardous_ratio_pct']}%) "
        f"from {metrics['date_range']['start']} to {metrics['date_range']['end']}."
    )
    print("\nTop 10 asteroids (sorted by " + args.sort_by + "):")
    preview_cols = [
        "name",
        "close_approach_date",
        "estimated_diameter_avg_m",
        "miss_distance_lunar",
        "relative_velocity_km_s",
        "is_potentially_hazardous",
    ]
    print(sorted_df[preview_cols].head(10).to_string(index=False))
    print(f"\nSaved CSV:       {csv_path}")
    print(f"Saved metrics:   {metrics_path}")
    print(f"Saved dashboard: {dashboard_path}")


if __name__ == "__main__":
    main()
