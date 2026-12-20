import os
import subprocess
import sys
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]

RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

REQUIRED_FILES = [
    "trains.parquet",
    "trenalia_trains.parquet",
    "incidents.parquet",
    "network_status.json",
    "anomalies.parquet",
    "anomaly_thresholds.csv",
]

RAW_PREFIXES = [
    "radar_fleet",
    "trenalia_trains",
    "trenalia_status",
    "renfe_alerts",
]


def run_module(module):

    print(f"\nEjecutando: {module}", flush=True)

    subprocess.run(
        [sys.executable, "-m", module],
        cwd=BASE_DIR,
        check=True,
    )


def prepare_data():

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    if all(
        (PROCESSED_DIR / filename).is_file()
        for filename in REQUIRED_FILES
    ):
        print("Datos procesados disponibles.", flush=True)
        return

    print("Preparando datos ferroviarios...", flush=True)

    raw_available = all(
        any(RAW_DIR.glob(f"{prefix}_*.json"))
        for prefix in RAW_PREFIXES
    )

    if not raw_available:
        run_module("src.ingestion.api_client")

    missing_sources = [
        prefix
        for prefix in RAW_PREFIXES
        if not any(RAW_DIR.glob(f"{prefix}_*.json"))
    ]

    if missing_sources:
        raise RuntimeError(
            f"Capturas no disponibles: {missing_sources}"
        )

    run_module("src.processing.clean_data")
    run_module("src.analytics.anomaly_detection")

    missing_files = [
        filename
        for filename in REQUIRED_FILES
        if not (PROCESSED_DIR / filename).is_file()
    ]

    if missing_files:
        raise RuntimeError(
            f"Archivos procesados ausentes: {missing_files}"
        )


def prepare_knowledge():

    from src.rag.knowledge_base import index_documents

    print(
        "Inicializando la base de conocimiento RAG...",
        flush=True,
    )

    total = index_documents()

    if total == 0:
        raise RuntimeError(
            "No se han indexado documentos."
        )

    print(
        f"Base de conocimiento preparada: {total} fragmentos.",
        flush=True,
    )


def main():

    print("Iniciando RailMind AI...", flush=True)

    prepare_data()
    prepare_knowledge()

    print("Iniciando Streamlit...", flush=True)

    os.execv(
        sys.executable,
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "app.py",
            "--server.address=0.0.0.0",
            "--server.port=8501",
            "--server.headless=true",
        ],
    )


if __name__ == "__main__":
    main()