"""Unit tests for NASA NEO JSON parsing, sorting, and metrics."""

from __future__ import annotations

import pytest

from src.processor import compute_summary_metrics, parse_neo_payload, sort_asteroids


SAMPLE_PAYLOAD = {
    "near_earth_objects": {
        "2026-12-25": [
            {
                "id": "1001",
                "name": "(2026 AA)",
                "absolute_magnitude_h": 21.5,
                "estimated_diameter": {
                    "meters": {
                        "estimated_diameter_min": 100.0,
                        "estimated_diameter_max": 200.0,
                    }
                },
                "is_potentially_hazardous_asteroid": True,
                "is_sentry_object": False,
                "nasa_jpl_url": "https://ssd.jpl.nasa.gov/tools/sbdb_lookup.html#/?sstr=1001",
                "close_approach_data": [
                    {
                        "close_approach_date": "2026-12-25",
                        "close_approach_date_full": "2026-Dec-25 12:00",
                        "orbiting_body": "Earth",
                        "miss_distance": {"kilometers": "768800", "lunar": "2.0"},
                        "relative_velocity": {
                            "kilometers_per_second": "18.5",
                            "kilometers_per_hour": "66600.0",
                        },
                    }
                ],
            },
            {
                "id": "1002",
                "name": "(2026 BB)",
                "absolute_magnitude_h": 25.2,
                "estimated_diameter": {
                    "meters": {
                        "estimated_diameter_min": 20.0,
                        "estimated_diameter_max": 40.0,
                    }
                },
                "is_potentially_hazardous_asteroid": False,
                "is_sentry_object": False,
                "nasa_jpl_url": "https://ssd.jpl.nasa.gov/tools/sbdb_lookup.html#/?sstr=1002",
                "close_approach_data": [
                    {
                        "close_approach_date": "2026-12-25",
                        "close_approach_date_full": "2026-Dec-25 18:30",
                        "orbiting_body": "Earth",
                        "miss_distance": {"kilometers": "3844000", "lunar": "10.0"},
                        "relative_velocity": {
                            "kilometers_per_second": "9.2",
                            "kilometers_per_hour": "33120.0",
                        },
                    }
                ],
            },
        ]
    }
}


def test_parse_neo_payload_extracts_expected_fields() -> None:
    df = parse_neo_payload(SAMPLE_PAYLOAD)
    assert len(df) == 2
    assert df.loc[0, "name"] == "2026 AA"
    assert df.loc[0, "estimated_diameter_avg_m"] == 150.0
    assert df.loc[0, "miss_distance_lunar"] == 2.0
    assert bool(df.loc[0, "is_potentially_hazardous"]) is True
    assert bool(df.loc[1, "is_potentially_hazardous"]) is False


def test_sort_asteroids_by_size_and_hazard_filter() -> None:
    df = parse_neo_payload(SAMPLE_PAYLOAD)
    by_size = sort_asteroids(df, sort_by="size")
    assert by_size.loc[0, "id"] == "1001"

    haz_only = sort_asteroids(df, sort_by="distance", hazardous_only=True)
    assert len(haz_only) == 1
    assert haz_only.loc[0, "id"] == "1001"

    with pytest.raises(ValueError, match="Unsupported sort key"):
        sort_asteroids(df, sort_by="invalid_key")


def test_parse_neo_payload_preserves_inner_parentheses() -> None:
    payload = {
        "near_earth_objects": {
            "2026-12-30": [
                {
                    "id": "2005693",
                    "name": "5693 (1993 EA)",
                    "absolute_magnitude_h": 16.9,
                    "estimated_diameter": {
                        "meters": {
                            "estimated_diameter_min": 1100.0,
                            "estimated_diameter_max": 2600.0,
                        }
                    },
                    "is_potentially_hazardous_asteroid": True,
                    "is_sentry_object": False,
                    "nasa_jpl_url": "https://ssd.jpl.nasa.gov/",
                    "close_approach_data": [
                        {
                            "close_approach_date": "2026-12-30",
                            "close_approach_date_full": "2026-Dec-30 09:00",
                            "orbiting_body": "Earth",
                            "miss_distance": {"kilometers": "7934016", "lunar": "20.64"},
                            "relative_velocity": {
                                "kilometers_per_second": "17.22",
                                "kilometers_per_hour": "61992.0",
                            },
                        }
                    ],
                }
            ]
        }
    }
    df = parse_neo_payload(payload)
    assert df.loc[0, "name"] == "5693 (1993 EA)"


def test_compute_summary_metrics() -> None:
    df = parse_neo_payload(SAMPLE_PAYLOAD)
    metrics = compute_summary_metrics(df, source="live_api")
    assert metrics["total_asteroids"] == 2
    assert metrics["hazardous_count"] == 1
    assert metrics["hazardous_ratio_pct"] == 50.0
    assert metrics["closest_approach"]["name"] == "2026 AA"
    assert metrics["largest_asteroid"]["avg_diameter_m"] == 150.0
    assert metrics["fastest_asteroid"]["relative_velocity_km_s"] == 18.5
