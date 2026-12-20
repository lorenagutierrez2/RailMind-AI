import sqlite3

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]

LOGS_DIR = BASE_DIR / "logs"

METRICS_DB = LOGS_DIR / "metrics.sqlite3"


def initialize_db(db_path=METRICS_DB):
    """Inicializa la base de datos de monitorización."""

    db_path = Path(db_path)

    db_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with closing(sqlite3.connect(db_path)) as connection:

        with connection:

            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS request_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp_utc TEXT NOT NULL,
                    model TEXT NOT NULL,
                    status TEXT NOT NULL
                        CHECK (
                            status IN (
                                'success',
                                'error',
                                'rejected'
                            )
                        ),
                    latency_ms REAL NOT NULL,
                    prompt_tokens INTEGER,
                    completion_tokens INTEGER,
                    total_tokens INTEGER,
                    successful_llm_requests INTEGER,
                    error_type TEXT
                )
                """
            )


def record_request(
    model,
    status,
    latency_ms,
    usage=None,
    error_type=None,
    db_path=METRICS_DB
):
    """Registra las métricas de una consulta al agente."""

    initialize_db(db_path)

    usage = usage or {}

    timestamp = datetime.now(
        timezone.utc
    ).isoformat()

    with closing(sqlite3.connect(db_path)) as connection:

        with connection:

            connection.execute(
                """
                INSERT INTO request_metrics (
                    timestamp_utc,
                    model,
                    status,
                    latency_ms,
                    prompt_tokens,
                    completion_tokens,
                    total_tokens,
                    successful_llm_requests,
                    error_type
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    timestamp,
                    model,
                    status,
                    round(latency_ms, 2),
                    usage.get("prompt_tokens"),
                    usage.get("completion_tokens"),
                    usage.get("total_tokens"),
                    usage.get("successful_requests"),
                    error_type
                )
            )


def read_requests(db_path=METRICS_DB):
    """Recupera el histórico de peticiones registradas."""

    initialize_db(db_path)

    with closing(sqlite3.connect(db_path)) as connection:

        connection.row_factory = sqlite3.Row

        cursor = connection.execute(
            """
            SELECT *
            FROM request_metrics
            ORDER BY timestamp_utc DESC, id DESC
            """
        )

        return [
            dict(row)
            for row in cursor.fetchall()
        ]