
import requests
import json
import logging
from pathlib import Path
from datetime import datetime, timezone
from time import perf_counter


# Project paths
BASE_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = BASE_DIR / "data" / "raw"

RAW_DIR.mkdir(parents=True, exist_ok=True)


# Logging configuration
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)



# Railway data sources
SOURCES = {
    "trenalia_trains": {
        "url": "https://trenalia.org/api/v1/trains",
        "params": {"limit": 1000}
    },
    "trenalia_status": {
        "url": "https://trenalia.org/api/v1/status",
        "params": {}
    },
    "radar_fleet": {
        "url": "https://radardetrenes.com/api/v1/fleet",
        "params": {"type": "all"}
    },
    "renfe_alerts": {
        "url": "https://gtfsrt.renfe.com/alerts.json",
        "params": {}
    }
}


def fetch_data(source_name, url, params=None):
    """Retrieve JSON data from a railway API."""

    start = perf_counter()

    try:
        response = requests.get(
            url,
            params=params,
            timeout=30
        )

        response.raise_for_status()
        data = response.json()

        if not isinstance(data, (dict, list)):
            raise ValueError("Unexpected JSON structure")

        latency = perf_counter() - start

        logger.info(
            "%s | HTTP %s | Latency: %.2f seconds",
            source_name,
            response.status_code,
            latency
        )

        return data

    except (requests.RequestException, ValueError) as error:
        logger.error("%s | %s", source_name, error)
        return None


def save_raw_data(data, source_name):
    """Store the original API response locally."""

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    file_path = RAW_DIR / f"{source_name}_{timestamp}.json"

    with file_path.open("w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=4
        )

    logger.info("File saved: %s", file_path.name)

    return file_path


def main():
    """Execute the railway data ingestion process."""

    for source_name, config in SOURCES.items():

        data = fetch_data(
            source_name,
            config["url"],
            config["params"]
        )

        if data is not None:
            save_raw_data(data, source_name)

            print(f"\nSource: {source_name}")

            if isinstance(data, dict):
                print(f"Available fields: {list(data.keys())}")

                for key, value in data.items():
                    if isinstance(value, list):
                        print(f"{key}: {len(value)} records")

            elif isinstance(data, list):
                print(f"Number of records: {len(data)}")

                if data and isinstance(data[0], dict):
                    print(f"Available fields: {list(data[0].keys())}")


if __name__ == "__main__":
    main()
