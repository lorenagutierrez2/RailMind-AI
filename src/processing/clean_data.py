
import json
import logging
from pathlib import Path

import pandas as pd

from src.ingestion.data_quality import load_latest


BASE_DIR = Path(__file__).resolve().parents[2]
PROCESSED_DIR = BASE_DIR / "data" / "processed"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)


def validate_coordinates(df):
    """Validate geographical coordinates."""

    df["latitude"] = pd.to_numeric(
        df["latitude"], errors="coerce"
    )

    df["longitude"] = pd.to_numeric(
        df["longitude"], errors="coerce"
    )

    df["valid_coordinates"] = (
        df["latitude"].between(-90, 90)
        & df["longitude"].between(-180, 180)
    )

    return df


def clean_radar(data):
    """Clean RadarDeTrenes records."""

    df = pd.json_normalize(data["trains"])

    columns = {
        "id": "record_id",
        "trainCode": "train_id",
        "type": "service_type",
        "latitude": "latitude",
        "longitude": "longitude",
        "timestamp": "timestamp",
        "fixSource": "position_source",
        "originCode": "origin_code",
        "destinationCode": "destination_code",
        "originName": "origin",
        "destinationName": "destination",
        "nextStationName": "next_station",
        "productName": "product",
        "productCategory": "category",
        "delayMinutes": "delay_minutes",
        "speedKmh": "speed_kmh",
        "line": "line"
    }

    df = df.reindex(columns=list(columns))
    df = df.rename(columns=columns)

    df = df.drop_duplicates()

    for column in [
        "record_id", "train_id",
        "origin_code", "destination_code"
    ]:
        df[column] = df[column].astype("string")

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        utc=True,
        errors="coerce"
    )

    for column in ["delay_minutes", "speed_kmh"]:
        df[column] = pd.to_numeric(
            df[column], errors="coerce"
        )

    df = validate_coordinates(df)

    df["source"] = "RadarDeTrenes"

    return df.reset_index(drop=True)


def clean_trenalia(data):
    """Clean Trenalia train records."""

    df = pd.json_normalize(data["trains"])

    columns = {
        "id": "train_id",
        "product": "product",
        "group": "category",
        "company": "operator",
        "origin.code": "origin_code",
        "origin.name": "origin",
        "dest.code": "destination_code",
        "dest.name": "destination",
        "lat": "latitude",
        "lon": "longitude",
        "delay": "delay_minutes",
        "shownDelay": "shown_delay",
        "projectedDelay": "projected_delay",
        "delaySource": "delay_source",
        "speedKmh": "speed_kmh",
        "live": "live",
        "estimated": "estimated",
        "scheduled": "scheduled",
        "precisionM": "precision_m"
    }

    df = df.reindex(columns=list(columns))
    df = df.rename(columns=columns)

    df = df.drop_duplicates()

    for column in [
        "train_id", "origin_code", "destination_code"
    ]:
        df[column] = df[column].astype("string")

    for column in [
        "delay_minutes",
        "shown_delay",
        "projected_delay",
        "speed_kmh",
        "precision_m"
    ]:
        df[column] = pd.to_numeric(
            df[column], errors="coerce"
        )

    df["snapshot_timestamp"] = pd.to_datetime(
        data.get("generatedAt"),
        utc=True,
        errors="coerce"
    )

    df = validate_coordinates(df)

    df["source"] = "Trenalia"

    return df.reset_index(drop=True)


def parse_unix_timestamp(value):
    """Convert Unix seconds into a UTC timestamp."""

    numeric_value = pd.to_numeric(
        value, errors="coerce"
    )

    return pd.to_datetime(
        numeric_value,
        unit="s",
        utc=True,
        errors="coerce"
    )


def clean_renfe(data):
    """Normalize official railway alerts."""

    records = []
    seen = set()

    snapshot_timestamp = parse_unix_timestamp(
        data.get("header", {}).get("timestamp")
    )

    for entity in data.get("entity", []):

        signature = json.dumps(
            entity, sort_keys=True
        )

        if signature in seen:
            continue

        seen.add(signature)

        alert = entity.get("alert", {})

        translations = alert.get(
            "descriptionText", {}
        ).get("translation", [])

        description = next(
            (
                item.get("text", "")
                for item in translations
                if item.get("language") == "es"
            ),
            translations[0].get("text", "")
            if translations else ""
        )

        affected = alert.get("informedEntity", [])

        routes = sorted({
            item["routeId"]
            for item in affected
            if item.get("routeId")
        })

        stations = sorted({
            item["stopId"]
            for item in affected
            if item.get("stopId")
        })

        periods = alert.get("activePeriod", [])

        starts = [
            parse_unix_timestamp(p["start"])
            for p in periods if p.get("start")
        ]

        ends = [
            parse_unix_timestamp(p["end"])
            for p in periods if p.get("end")
        ]

        starts = [x for x in starts if pd.notna(x)]
        ends = [x for x in ends if pd.notna(x)]

        records.append({
            "incident_id": entity.get("id"),
            "description": " ".join(
                description.split()
            ),
            "start_time": min(starts)
            if starts else pd.NaT,
            "end_time": max(ends)
            if ends and all(
                p.get("end") for p in periods
            ) else pd.NaT,
            "affected_routes": routes,
            "affected_stations": stations,
            "route_count": len(routes),
            "station_count": len(stations),
            "multiple_routes": len(routes) > 1,
            "snapshot_timestamp": snapshot_timestamp,
            "source": "Renfe Data"
        })

    df = pd.DataFrame(records, columns=[
        "incident_id", "description",
        "start_time", "end_time",
        "affected_routes", "affected_stations",
        "route_count", "station_count",
        "multiple_routes", "snapshot_timestamp",
        "source"
    ])

    df["incident_id"] = df["incident_id"].astype(
        "string"
    )

    df["repeated_id"] = df[
        "incident_id"
    ].duplicated(keep=False)

    return df


def save_processed(df, filename):
    """Save a processed dataset."""

    path = PROCESSED_DIR / filename

    df.to_parquet(path, index=False)

    logger.info(
        "%s | %s records | %s columns",
        filename,
        df.shape[0],
        df.shape[1]
    )


def main():

    radar = load_latest("radar_fleet")
    trenalia = load_latest("trenalia_trains")
    renfe = load_latest("renfe_alerts")
    status = load_latest("trenalia_status")

    radar_df = clean_radar(radar)
    trenalia_df = clean_trenalia(trenalia)
    incidents_df = clean_renfe(renfe)

    save_processed(
        radar_df, "trains.parquet"
    )

    save_processed(
        trenalia_df, "trenalia_trains.parquet"
    )

    save_processed(
        incidents_df, "incidents.parquet"
    )

    with (
        PROCESSED_DIR / "network_status.json"
    ).open("w", encoding="utf-8") as file:

        json.dump(
            status,
            file,
            ensure_ascii=False,
            indent=4
        )

    logger.info("Network status saved")

    print("\nPROCESSING SUMMARY")

    print("Radar trains:", len(radar_df))
    print("Trenalia trains:", len(trenalia_df))
    print("Renfe alerts:", len(incidents_df))

    print(
        "Alerts associated with multiple routes:",
        incidents_df["multiple_routes"].sum()
    )

    print(
        "Invalid Radar coordinates:",
        (~radar_df["valid_coordinates"]).sum()
    )

    print(
        "Invalid Trenalia coordinates:",
        (~trenalia_df["valid_coordinates"]).sum()
    )


if __name__ == "__main__":
    main()
