import json

from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[2]

DATA_DIR = BASE_DIR / "data" / "processed"


def calculate_percentage(numerator, denominator):
    """Calcula porcentajes evitando divisiones entre cero."""

    if denominator == 0:

        return None

    return round(
        numerator / denominator * 100,
        2
    )


def calculate_freshness(timestamps, now):
    """Calcula la antigüedad de la última observación."""

    timestamps = pd.to_datetime(
        timestamps,
        utc=True,
        errors="coerce"
    )

    latest = timestamps.max()

    if pd.isna(latest):

        return {
            "latest_timestamp_utc": None,
            "age_hours": None,
            "timestamp_valid": False
        }

    age_hours = (
        now - latest
    ).total_seconds() / 3600

    return {
        "latest_timestamp_utc": latest.isoformat(),
        "age_hours": round(age_hours, 2),
        "timestamp_valid": age_hours >= 0
    }


def monitor_train_source(
    trains,
    source,
    timestamp_column,
    now
):
    """Evalúa la calidad de una fuente de posiciones."""

    total = len(trains)

    missing_delays = int(
        trains["delay_minutes"].isna().sum()
    )

    valid_coordinates = int(
        trains["valid_coordinates"]
        .fillna(False)
        .sum()
    )

    repeated_ids = int(
        trains["train_id"]
        .dropna()
        .duplicated()
        .sum()
    )

    freshness = calculate_freshness(
        trains[timestamp_column],
        now
    )

    return {
        "source": source,

        "total_records": total,

        "unique_train_ids": int(
            trains["train_id"].nunique()
        ),

        "repeated_train_ids": repeated_ids,

        "missing_delay_records": missing_delays,

        "missing_delay_pct": calculate_percentage(
            missing_delays,
            total
        ),

        "valid_coordinate_records": valid_coordinates,

        "valid_coordinates_pct": calculate_percentage(
            valid_coordinates,
            total
        ),

        "invalid_coordinate_records": (
            total - valid_coordinates
        ),

        **freshness
    }


def monitor_incidents(incidents, now):
    """Calcula indicadores de calidad de los avisos."""

    total = len(incidents)

    missing_descriptions = int(
        incidents["description"]
        .fillna("")
        .astype(str)
        .str.strip()
        .eq("")
        .sum()
    )

    repeated_ids = int(
        incidents["incident_id"]
        .dropna()
        .duplicated()
        .sum()
    )

    multiple_routes = int(
        (incidents["route_count"] > 1).sum()
    )

    freshness = calculate_freshness(
        incidents["snapshot_timestamp"],
        now
    )

    return {
        "source": "Renfe Data",

        "total_records": total,

        "unique_incidents": int(
            incidents["incident_id"].nunique()
        ),

        "repeated_incident_ids": repeated_ids,

        "missing_descriptions": missing_descriptions,

        "missing_description_pct": calculate_percentage(
            missing_descriptions,
            total
        ),

        "multiple_route_records": multiple_routes,

        **freshness
    }


def monitor_anomalies(anomalies):
    """Evalúa la cobertura de la detección de anomalías."""

    total = len(anomalies)

    evaluated = int(
        anomalies["is_anomaly"].notna().sum()
    )

    detected = int(
        anomalies["is_anomaly"]
        .fillna(False)
        .sum()
    )

    return {
        "method": "IQR",

        "total_records": total,

        "evaluated_records": evaluated,

        "not_evaluated_records": total - evaluated,

        "coverage_pct": calculate_percentage(
            evaluated,
            total
        ),

        "detected_anomalies": detected,

        "anomaly_rate_pct": calculate_percentage(
            detected,
            evaluated
        )
    }


def get_data_quality_metrics():
    """Genera las métricas de calidad de todas las fuentes."""

    now = pd.Timestamp.now(tz="UTC")

    radar_trains = pd.read_parquet(
        DATA_DIR / "trains.parquet"
    )

    trenalia_trains = pd.read_parquet(
        DATA_DIR / "trenalia_trains.parquet"
    )

    incidents = pd.read_parquet(
        DATA_DIR / "incidents.parquet"
    )

    anomalies = pd.read_parquet(
        DATA_DIR / "anomalies.parquet"
    )

    with open(
        DATA_DIR / "network_status.json",
        encoding="utf-8"
    ) as file:

        network_status = json.load(file)

    status_timestamp = pd.Series(
        [network_status.get("generatedAt")]
    )

    return {
        "checked_at_utc": now.isoformat(),

        "train_sources": [

            monitor_train_source(
                radar_trains,
                "RadarDeTrenes",
                "timestamp",
                now
            ),

            monitor_train_source(
                trenalia_trains,
                "Trenalia",
                "snapshot_timestamp",
                now
            )
        ],

        "incidents": monitor_incidents(
            incidents,
            now
        ),

        "anomalies": monitor_anomalies(
            anomalies
        ),

        "network_status": {
            "source": "Trenalia",

            **calculate_freshness(
                status_timestamp,
                now
            )
        }
    }


if __name__ == "__main__":

    metrics = get_data_quality_metrics()

    print(
        json.dumps(
            metrics,
            ensure_ascii=False,
            indent=4
        )
    )