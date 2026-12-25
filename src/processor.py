"""Parsing, cleaning, sorting, and summary statistics for NASA NEO payloads."""

from __future__ import annotations

from typing import Any

import pandas as pd

from .config import KM_PER_LUNAR_DISTANCE

SORT_COLUMNS = {
    "size": ("estimated_diameter_avg_m", False),
    "distance": ("miss_distance_km", True),
    "velocity": ("relative_velocity_km_s", False),
    "date": ("close_approach_date", True),
    "magnitude": ("absolute_magnitude_h", True),
}


def parse_neo_payload(payload: dict[str, Any]) -> pd.DataFrame:
    """Flatten raw NASA NeoWs feed JSON into a clean, typed pandas DataFrame."""
    records: list[dict[str, Any]] = []
    neo_by_date = payload.get("near_earth_objects", {})

    for feed_date, asteroids in sorted(neo_by_date.items()):
        for neo in asteroids:
            approaches = neo.get("close_approach_data") or [{}]
            approach = approaches[0]

            diameter_m = neo.get("estimated_diameter", {}).get("meters", {})
            min_m = _safe_float(diameter_m.get("estimated_diameter_min"))
            max_m = _safe_float(diameter_m.get("estimated_diameter_max"))
            avg_m = (min_m + max_m) / 2.0 if (min_m is not None and max_m is not None) else None

            miss_dict = approach.get("miss_distance", {})
            miss_km = _safe_float(miss_dict.get("kilometers"))
            miss_lunar = _safe_float(miss_dict.get("lunar"))
            if miss_lunar is None and miss_km is not None:
                miss_lunar = miss_km / KM_PER_LUNAR_DISTANCE

            vel_dict = approach.get("relative_velocity", {})
            vel_km_s = _safe_float(vel_dict.get("kilometers_per_second"))
            vel_km_h = _safe_float(vel_dict.get("kilometers_per_hour"))

            raw_name = str(neo.get("name", "Unknown")).strip()
            if raw_name.startswith("(") and raw_name.endswith(")"):
                clean_name = raw_name[1:-1].strip()
            else:
                clean_name = raw_name

            records.append(
                {
                    "id": str(neo.get("id", "")),
                    "name": clean_name,
                    "close_approach_date": approach.get("close_approach_date") or feed_date,
                    "close_approach_date_full": approach.get("close_approach_date_full") or feed_date,
                    "orbiting_body": approach.get("orbiting_body") or "Earth",
                    "absolute_magnitude_h": _safe_float(neo.get("absolute_magnitude_h")),
                    "estimated_diameter_min_m": round(min_m, 2) if min_m is not None else None,
                    "estimated_diameter_max_m": round(max_m, 2) if max_m is not None else None,
                    "estimated_diameter_avg_m": round(avg_m, 2) if avg_m is not None else None,
                    "miss_distance_km": round(miss_km, 1) if miss_km is not None else None,
                    "miss_distance_lunar": round(miss_lunar, 2) if miss_lunar is not None else None,
                    "relative_velocity_km_s": round(vel_km_s, 2) if vel_km_s is not None else None,
                    "relative_velocity_km_h": round(vel_km_h, 1) if vel_km_h is not None else None,
                    "is_potentially_hazardous": bool(
                        neo.get("is_potentially_hazardous_asteroid", False)
                    ),
                    "is_sentry_object": bool(neo.get("is_sentry_object", False)),
                    "nasa_jpl_url": str(neo.get("nasa_jpl_url", "")),
                }
            )

    df = pd.DataFrame(records)
    if df.empty:
        return df

    df = df.drop_duplicates(subset=["id", "close_approach_date"]).reset_index(drop=True)
    return df


def sort_asteroids(
    df: pd.DataFrame,
    sort_by: str = "distance",
    hazardous_only: bool = False,
) -> pd.DataFrame:
    """Filter and sort asteroids by a supported metric key."""
    if df.empty:
        return df.copy()

    filtered = df[df["is_potentially_hazardous"]].copy() if hazardous_only else df.copy()
    if sort_by not in SORT_COLUMNS:
        valid = ", ".join(SORT_COLUMNS)
        raise ValueError(f"Unsupported sort key '{sort_by}'. Choose from: {valid}.")

    column, ascending = SORT_COLUMNS[sort_by]
    return filtered.sort_values(by=column, ascending=ascending, na_position="last").reset_index(
        drop=True
    )


def compute_summary_metrics(df: pd.DataFrame, source: str = "unknown") -> dict[str, Any]:
    """Compute high-level KPI metrics from the cleaned NEO DataFrame."""
    if df.empty:
        return {
            "data_source": source,
            "total_asteroids": 0,
            "hazardous_count": 0,
            "hazardous_ratio_pct": 0.0,
            "date_range": {"start": None, "end": None},
            "closest_approach": None,
            "largest_asteroid": None,
            "fastest_asteroid": None,
        }

    total = int(len(df))
    hazardous_count = int(df["is_potentially_hazardous"].sum())

    closest_row = df.loc[df["miss_distance_km"].idxmin()]
    largest_row = df.loc[df["estimated_diameter_avg_m"].idxmax()]
    fastest_row = df.loc[df["relative_velocity_km_s"].idxmax()]

    dates = sorted(df["close_approach_date"].dropna().unique().tolist())

    return {
        "data_source": source,
        "total_asteroids": total,
        "hazardous_count": hazardous_count,
        "hazardous_ratio_pct": round((hazardous_count / total) * 100.0, 1),
        "date_range": {"start": dates[0] if dates else None, "end": dates[-1] if dates else None},
        "closest_approach": {
            "name": closest_row["name"],
            "date": closest_row["close_approach_date"],
            "miss_distance_km": float(closest_row["miss_distance_km"]),
            "miss_distance_lunar": float(closest_row["miss_distance_lunar"]),
            "is_potentially_hazardous": bool(closest_row["is_potentially_hazardous"]),
        },
        "largest_asteroid": {
            "name": largest_row["name"],
            "date": largest_row["close_approach_date"],
            "avg_diameter_m": float(largest_row["estimated_diameter_avg_m"]),
            "max_diameter_m": float(largest_row["estimated_diameter_max_m"]),
            "is_potentially_hazardous": bool(largest_row["is_potentially_hazardous"]),
        },
        "fastest_asteroid": {
            "name": fastest_row["name"],
            "date": fastest_row["close_approach_date"],
            "relative_velocity_km_s": float(fastest_row["relative_velocity_km_s"]),
            "relative_velocity_km_h": float(fastest_row["relative_velocity_km_h"]),
            "is_potentially_hazardous": bool(fastest_row["is_potentially_hazardous"]),
        },
        "median_diameter_m": round(float(df["estimated_diameter_avg_m"].median()), 1),
        "median_miss_distance_lunar": round(float(df["miss_distance_lunar"].median()), 1),
        "median_velocity_km_s": round(float(df["relative_velocity_km_s"].median()), 2),
    }


def _safe_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
