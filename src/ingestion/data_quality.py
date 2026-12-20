
import json
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = BASE_DIR / "data" / "raw"


def load_latest(source):
    """Load the latest available snapshot."""

    files = sorted(RAW_DIR.glob(f"{source}_*.json"))

    if not files:
        raise FileNotFoundError(
            f"No files available for {source}"
        )

    with files[-1].open("r", encoding="utf-8") as file:
        return json.load(file)


def quality_report(df, source):
    """Generate a preliminary data quality report."""

    print("\n" + "=" * 65)
    print(f"DATA QUALITY REPORT: {source}")
    print("=" * 65)

    print(f"\nRecords: {df.shape[0]}")
    print(f"Variables: {df.shape[1]}")

    print("\nDATA TYPES")
    print(df.dtypes)

    print("\nMISSING VALUES")

    missing = pd.DataFrame({
        "missing_count": df.isna().sum(),
        "missing_pct": (
            df.isna().mean() * 100
        ).round(2)
    })

    print(
        missing.sort_values(
            "missing_pct",
            ascending=False
        )
    )

    if "id" in df.columns:
        print(
            "\nDuplicated identifiers:",
            df["id"].duplicated().sum()
        )

    return missing


def main():

    radar = load_latest("radar_fleet")
    trenalia = load_latest("trenalia_trains")
    renfe = load_latest("renfe_alerts")
    status = load_latest("trenalia_status")

    radar_df = pd.json_normalize(radar["trains"])
    trenalia_df = pd.json_normalize(trenalia["trains"])
    renfe_df = pd.json_normalize(renfe["entity"])

    quality_report(radar_df, "RadarDeTrenes")
    quality_report(trenalia_df, "Trenalia")
    quality_report(renfe_df, "Renfe Alerts")

    print("\nRADAR DELAY STATISTICS")
    print(radar_df["delayMinutes"].describe())

    print("\nTRENALIA DELAY STATISTICS")
    print(trenalia_df["delay"].describe())

    print("\nRADAR SERVICE DISTRIBUTION")
    print(radar_df["type"].value_counts())

    print("\nPOSITION SOURCE")
    print(radar_df["fixSource"].value_counts())

    print("\nTRENALIA PRODUCT DISTRIBUTION")
    print(trenalia_df["group"].value_counts())

    print("\nDUPLICATED RENFE IDENTIFIERS")
    print(
        renfe_df.loc[
            renfe_df["id"].duplicated(keep=False),
            "id"
        ]
    )

    common_ids = (
        set(radar_df["trainCode"])
        & set(trenalia_df["id"])
    )

    print("\nCOMMON TRAIN CODES:", len(common_ids))

    print("\nNETWORK STATUS")
    print(status["trains"])
    print("Incidents:", status["incidents"])

    print("\nUNAVAILABLE DATA SOURCES")

    for name, info in status["sources"].items():
        if not info.get("ok", False):
            print(name, info.get("lastOk"))


if __name__ == "__main__":
    main()
