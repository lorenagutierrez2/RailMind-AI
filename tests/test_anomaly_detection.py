import pandas as pd
import numpy as np
import pytest

from src.analytics.anomaly_detection import (
    calculate_thresholds,
    detect_anomalies
)


@pytest.fixture
def sample_trains():
    """Genera un conjunto de datos sintético para las pruebas."""

    return pd.DataFrame({
        "train_id": [str(i) for i in range(12)],
        "service_type": ["cercanias"] * 12,
        "delay_minutes": [
            0, 1, 2, 3, 4, 5,
            6, 7, 8, 9, 10, 100
        ]
    })


def test_calculate_thresholds(sample_trains):
    """Comprueba el cálculo del límite superior del IQR."""

    thresholds = calculate_thresholds(sample_trains)

    delays = sample_trains["delay_minutes"]

    q1 = delays.quantile(0.25)
    q3 = delays.quantile(0.75)

    expected = q3 + 1.5 * (q3 - q1)

    assert thresholds.loc[
        "cercanias", "upper_bound"
    ] == pytest.approx(expected)


def test_anomaly_detection(sample_trains):
    """Comprueba la detección de retrasos extremos."""

    result, _ = detect_anomalies(sample_trains)

    assert result["is_anomaly"].sum() == 1

    assert bool(result.iloc[-1]["is_anomaly"])

    assert result.iloc[-1]["anomaly_status"] == "anomaly"


def test_normal_observations(sample_trains):
    """Comprueba la clasificación de observaciones normales."""

    result, _ = detect_anomalies(sample_trains)

    normal = result.iloc[:-1]

    assert not normal["is_anomaly"].any()

    assert (normal["anomaly_status"] == "normal").all()


def test_missing_values(sample_trains):
    """Comprueba el tratamiento de retrasos desconocidos."""

    sample_trains.loc[0, "delay_minutes"] = np.nan

    result, _ = detect_anomalies(sample_trains)

    assert pd.isna(result.loc[0, "is_anomaly"])

    assert result.loc[
        0, "anomaly_status"
    ] == "not_evaluated"


def test_insufficient_group_size():
    """Comprueba el tratamiento de grupos pequeños."""

    trains = pd.DataFrame({
        "service_type": ["cercanias"] * 3,
        "delay_minutes": [1, 5, 100]
    })

    result, thresholds = detect_anomalies(trains)

    assert not bool(
        thresholds.loc["cercanias", "eligible"]
    )

    assert result["is_anomaly"].isna().all()

    assert (
        result["anomaly_status"] == "not_evaluated"
    ).all()


def test_zero_iqr():
    """Comprueba el tratamiento de distribuciones constantes."""

    trains = pd.DataFrame({
        "service_type": ["cercanias"] * 15,
        "delay_minutes": [5] * 15
    })

    result, thresholds = detect_anomalies(trains)

    assert thresholds.loc["cercanias", "iqr"] == 0

    assert result["is_anomaly"].isna().all()


def test_independent_service_thresholds(sample_trains):
    """Comprueba el cálculo independiente por servicio."""

    long_distance = pd.DataFrame({
        "service_type": ["long_distance"] * 12,
        "delay_minutes": [
            10, 12, 14, 16, 18, 20,
            22, 24, 26, 28, 30, 100
        ]
    })

    trains = pd.concat(
        [sample_trains, long_distance],
        ignore_index=True
    )

    result, thresholds = detect_anomalies(trains)

    assert len(thresholds) == 2

    assert (
        thresholds.loc["cercanias", "upper_bound"]
        != thresholds.loc["long_distance", "upper_bound"]
    )

    assert len(result) == len(trains)


def test_original_data_integrity(sample_trains):
    """Comprueba que no se modifican los datos originales."""

    original = sample_trains.copy(deep=True)

    result, _ = detect_anomalies(sample_trains)

    pd.testing.assert_frame_equal(
        sample_trains,
        original
    )

    assert len(result) == len(original)

    assert "is_anomaly" not in sample_trains.columns

    assert "is_anomaly" in result.columns