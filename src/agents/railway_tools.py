import json
from pathlib import Path

import pandas as pd


# Ruta a los datos procesados
BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data" / "processed"


def get_network_status() -> dict:
    """Consulta el estado de la red ferroviaria almacenado en local."""

    with open(
        DATA_DIR / "network_status.json",
        encoding="utf-8"
    ) as file:
        status = json.load(file)

    return {
        "network_status": status,
        "warning": "Información de la última captura almacenada."
    }


def get_delay_summary() -> dict:
    """Obtiene estadísticas de retrasos por tipo de servicio."""

    trains = pd.read_parquet(DATA_DIR / "trains.parquet")

    delays = trains["delay_minutes"].dropna()

    summary = (
        trains.groupby("service_type")["delay_minutes"]
        .agg(["count", "mean", "median", "max"])
        .round(2)
        .reset_index()
    )

    return {
        "total_records": len(trains),
        "known_delays": int(delays.count()),
        "missing_delays": int(
            trains["delay_minutes"].isna().sum()
        ),
        "delayed_records": int((delays > 0).sum()),
        "delay_by_service": json.loads(
            summary.to_json(orient="records")
        )
    }


def get_anomalies(limit: int = 10) -> dict:
    """Consulta los retrasos anómalos detectados mediante IQR."""

    trains = pd.read_parquet(
        DATA_DIR / "anomalies.parquet"
    )

    anomalies = trains[
        trains["is_anomaly"].fillna(False)
    ].copy()

    anomalies = anomalies.sort_values(
        "excess_delay",
        ascending=False
    )

    limit = max(1, min(limit, 20))

    columns = [
        "record_id",
        "train_id",
        "service_type",
        "origin",
        "destination",
        "delay_minutes",
        "iqr_threshold",
        "excess_delay"
    ]

    records = anomalies[columns].head(limit)

    return {
        "total_anomalies": len(anomalies),
        "method": "IQR",
        "anomalies": json.loads(
            records.to_json(orient="records")
        ),
        "warning": (
            "Una anomalía estadística no implica "
            "necesariamente una incidencia de seguridad."
        )
    }


def get_incidents(limit: int = 10) -> dict:
    """Consulta las incidencias priorizadas por rutas afectadas."""

    incidents = pd.read_parquet(
        DATA_DIR / "incidents.parquet"
    )

    limit = max(1, min(limit, 20))

    prioritized = incidents.sort_values(
        ["route_count", "station_count"],
        ascending=False
    ).head(limit)

    columns = [
        "incident_id",
        "description",
        "affected_routes",
        "affected_stations",
        "route_count",
        "station_count",
        "source"
    ]

    return {
        "total_records": len(incidents),
        "unique_incidents": int(
            incidents["incident_id"].nunique()
        ),
        "multiple_route_records": int(
            (incidents["route_count"] > 1).sum()
        ),
        "incidents": json.loads(
            prioritized[columns].to_json(
                orient="records"
            )
        ),
        "warning": (
            "Las rutas afectadas no equivalen "
            "al número de trenes afectados. "
            "La vigencia actual debe verificarse."
        )
    }