import logging
from pathlib import Path

import pandas as pd
import numpy as np


BASE_DIR = Path(__file__).resolve().parents[2]

DATA_DIR = BASE_DIR / "data" / "processed"

IQR_FACTOR = 1.5
MIN_GROUP_SIZE = 10

logger = logging.getLogger(__name__)


def calculate_thresholds(trains):
    """Calcula los umbrales IQR por tipo de servicio."""

    valid = trains.dropna(
        subset=["delay_minutes", "service_type"]
    )

    thresholds = valid.groupby(
        "service_type"
    )["delay_minutes"].agg(
        count="count",
        q1=lambda x: x.quantile(0.25),
        median="median",
        q3=lambda x: x.quantile(0.75)
    )

    thresholds["iqr"] = (
        thresholds["q3"] - thresholds["q1"]
    )

    thresholds["upper_bound"] = (
        thresholds["q3"]
        + IQR_FACTOR * thresholds["iqr"]
    )

    thresholds["eligible"] = (
        (thresholds["count"] >= MIN_GROUP_SIZE)
        & (thresholds["iqr"] > 0)
    )

    return thresholds


def detect_anomalies(trains):
    """Identifica retrasos estadísticamente anómalos."""

    result = trains.copy()

    result["delay_minutes"] = pd.to_numeric(
        result["delay_minutes"],
        errors="coerce"
    ).replace([np.inf, -np.inf], np.nan)

    thresholds = calculate_thresholds(result)

    result["iqr_threshold"] = (
        result["service_type"].map(
            thresholds["upper_bound"]
        )
    )

    eligible = (
        result["service_type"]
        .map(thresholds["eligible"])
        .eq(True)
        & result["delay_minutes"].notna()
    )

    result["is_anomaly"] = pd.Series(
        pd.NA,
        index=result.index,
        dtype="boolean"
    )

    result.loc[eligible, "is_anomaly"] = (
        result.loc[eligible, "delay_minutes"]
        > result.loc[eligible, "iqr_threshold"]
    )

    result["excess_delay"] = (
        result["delay_minutes"]
        - result["iqr_threshold"]
    ).where(eligible).clip(lower=0)

    result["anomaly_status"] = "not_evaluated"

    result.loc[
        result["is_anomaly"].eq(False).fillna(False),
        "anomaly_status"
    ] = "normal"

    result.loc[
        result["is_anomaly"].eq(True).fillna(False),
        "anomaly_status"
    ] = "anomaly"

    result["detection_method"] = "IQR"

    logger.info(
        "Registros: %s | Evaluados: %s | Anomalías: %s",
        len(result),
        result["is_anomaly"].count(),
        result["is_anomaly"].sum()
    )

    return result, thresholds


def main():

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s"
    )

    trains = pd.read_parquet(
        DATA_DIR / "trains.parquet"
    )

    result, thresholds = detect_anomalies(trains)

    result.to_parquet(
        DATA_DIR / "anomalies.parquet",
        index=False
    )

    thresholds.to_csv(
        DATA_DIR / "anomaly_thresholds.csv"
    )

    print("\nUmbrales por tipo de servicio:")
    print(thresholds)

    print("\nResumen de detección:")
    print(result["anomaly_status"].value_counts())

    print("\nArchivos generados correctamente.")


if __name__ == "__main__":
    main()