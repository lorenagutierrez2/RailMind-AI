import pandas as pd
import pytest

from src.monitoring.metrics import (
    initialize_db,
    record_request,
    read_requests,
)

from src.monitoring.data_monitor import (
    calculate_percentage,
    calculate_freshness,
)


def test_database_initialization(tmp_path):

    db_path = tmp_path / "test_metrics.sqlite3"

    initialize_db(db_path=db_path)

    assert db_path.exists()
    assert read_requests(db_path=db_path) == []


def test_successful_request(tmp_path):

    db_path = tmp_path / "test_metrics.sqlite3"

    initialize_db(db_path=db_path)

    record_request(
        model="test-model",
        status="success",
        latency_ms=1500,
        usage={
            "prompt_tokens": 100,
            "completion_tokens": 50,
            "total_tokens": 150,
            "successful_requests": 1,
        },
        db_path=db_path,
    )

    records = read_requests(db_path=db_path)

    assert len(records) == 1

    record = records[0]

    assert record["model"] == "test-model"
    assert record["status"] == "success"
    assert record["latency_ms"] == pytest.approx(1500)
    assert record["prompt_tokens"] == 100
    assert record["completion_tokens"] == 50
    assert record["total_tokens"] == 150
    assert record["successful_llm_requests"] == 1


def test_rejected_request(tmp_path):

    db_path = tmp_path / "test_metrics.sqlite3"

    initialize_db(db_path=db_path)

    record_request(
        model="test-model",
        status="rejected",
        latency_ms=0.01,
        error_type="ValueError",
        db_path=db_path,
    )

    records = read_requests(db_path=db_path)

    assert len(records) == 1
    assert records[0]["status"] == "rejected"
    assert records[0]["error_type"] == "ValueError"
    assert records[0]["total_tokens"] is None


def test_failed_request(tmp_path):

    db_path = tmp_path / "test_metrics.sqlite3"

    initialize_db(db_path=db_path)

    record_request(
        model="test-model",
        status="error",
        latency_ms=3000,
        error_type="ConnectionError",
        db_path=db_path,
    )

    records = read_requests(db_path=db_path)

    assert len(records) == 1
    assert records[0]["status"] == "error"
    assert records[0]["error_type"] == "ConnectionError"


def test_percentage_calculation():

    result = calculate_percentage(10, 100)

    assert result == pytest.approx(10.0)


def test_percentage_zero_denominator():

    result = calculate_percentage(0, 0)

    assert pd.isna(result)


def test_data_freshness():

    timestamps = pd.Series(
        [
            "2026-12-19T10:00:00+00:00",
            "2026-12-19T12:00:00+00:00",
        ]
    )

    now = pd.Timestamp(
        "2026-12-19T15:00:00+00:00"
    )

    result = calculate_freshness(timestamps, now)

    assert result["timestamp_valid"]
    assert result["age_hours"] == pytest.approx(3.0)


def test_invalid_timestamp():

    timestamps = pd.Series(["invalid_date"])

    now = pd.Timestamp(
        "2026-12-19T15:00:00+00:00"
    )

    result = calculate_freshness(timestamps, now)

    assert not result["timestamp_valid"]


def test_percentage_calculation():

    result = calculate_percentage(10, 100)

    assert result == pytest.approx(10.0)


def test_percentage_zero_denominator():

    result = calculate_percentage(0, 0)

    assert pd.isna(result)


def test_data_freshness():

    timestamps = pd.Series(
        [
            "2026-12-19T10:00:00+00:00",
            "2026-12-19T12:00:00+00:00",
        ]
    )

    now = pd.Timestamp(
        "2026-12-19T15:00:00+00:00"
    )

    result = calculate_freshness(timestamps, now)

    assert result["timestamp_valid"]
    assert result["age_hours"] == pytest.approx(3.0)


def test_invalid_timestamp():

    timestamps = pd.Series(["invalid_date"])

    now = pd.Timestamp(
        "2026-12-19T15:00:00+00:00"
    )

    result = calculate_freshness(timestamps, now)

    assert not result["timestamp_valid"]