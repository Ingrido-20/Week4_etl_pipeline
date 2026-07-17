from __future__ import annotations

import logging
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
LOG_FILE = BASE_DIR / "pipeline.log"


def configure_logging() -> None:
    """Configures logging format to write to pipeline.log file."""
    logging.basicConfig(
        filename=LOG_FILE,
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )


def env_path(value: str) -> Path:
    """Helper to convert paths to absolute, resolving relative to script location."""
    path = Path(value)
    return path if path.is_absolute() else BASE_DIR / path


def load_config() -> dict[str, Any]:
    """Loads configuration and verification thresholds from .env file using python-dotenv."""
    load_dotenv(BASE_DIR / ".env")
    config = {
        "source_type": os.getenv("SOURCE_TYPE", "csv").lower(),
        "source_csv": env_path(os.getenv("SOURCE_CSV", "data/sensor_data.csv")),
        "database_path": env_path(os.getenv("DATABASE_PATH", "output/operations_daily_snapshots.sqlite")),
        "target_table": os.getenv("TARGET_TABLE", "daily_sensor_snapshots"),
        "snapshot_date": os.getenv("SNAPSHOT_DATE", datetime.now(timezone.utc).date().isoformat()),
        "api_url": os.getenv("API_URL", ""),
        "api_key": os.getenv("API_KEY", ""),
        # Validation Thresholds loaded from environment
        "pressure_min": float(os.getenv("PRESSURE_MIN_PSI", "0")),
        "pressure_max": float(os.getenv("PRESSURE_MAX_PSI", "200")),
        "temp_min": float(os.getenv("TEMP_MIN_C", "-20")),
        "temp_max": float(os.getenv("TEMP_MAX_C", "120")),
    }
    return config


def extract_sensor_data(config: dict[str, Any]) -> pd.DataFrame:
    """
    Extract: Reads sensor data from local CSV or remote API.
    Logs extraction metrics.
    """
    if config["source_type"] == "csv":
        logging.info("Extracting CSV source: %s", config["source_csv"])
        return pd.read_csv(config["source_csv"])

    if config["source_type"] == "api":
        if not config["api_url"]:
            raise ValueError("SOURCE_TYPE is api, but API_URL is empty.")
        headers = {}
        if config["api_key"]:
            headers["Authorization"] = f"Bearer {config['api_key']}"
        logging.info("Extracting API source: %s", config["api_url"])
        response = requests.get(config["api_url"], headers=headers, timeout=30)
        response.raise_for_status()
        return pd.DataFrame(response.json())

    raise ValueError(f"Unsupported SOURCE_TYPE: {config['source_type']}")


def transform_sensor_data(raw_df: pd.DataFrame, snapshot_date: str) -> pd.DataFrame:
    """
    Transform: Cleans and shapes raw sensor data.
    - Strips whitespace and standardizes column names to lowercase.
    - Standardizes data types (timestamps, numeric values).
    - Removes duplicate sensor readings for the same timestamp (keeping the last entry).
    - Filters out obviously physically impossible negative pressure readings prior to validation.
    """
    df = raw_df.copy()
    df.columns = [column.strip().lower() for column in df.columns]

    required_columns = ["timestamp", "sensor_id", "pressure_psi", "temperature_c", "status"]
    missing_columns = sorted(set(required_columns) - set(df.columns))
    if missing_columns:
        raise ValueError(f"Input data is missing required columns: {missing_columns}")

    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["pressure_psi"] = pd.to_numeric(df["pressure_psi"], errors="coerce")
    df["temperature_c"] = pd.to_numeric(df["temperature_c"], errors="coerce")
    df["sensor_id"] = df["sensor_id"].astype("string").str.strip()
    df["status"] = df["status"].astype("string").str.strip().str.upper()

    # Deduplicate rows by timestamp and sensor_id
    before_dedup = len(df)
    df = df.drop_duplicates(subset=["timestamp", "sensor_id"], keep="last")
    logging.info("Removed %s duplicate rows", before_dedup - len(df))

    # Basic data cleaning: filter out negative pressure before validation rules run
    before_filter = len(df)
    df = df[df["pressure_psi"].isna() | (df["pressure_psi"] >= 0)].copy()
    logging.info("Filtered %s negative pressure rows", before_filter - len(df))

    # Add pipeline metadata columns
    df["snapshot_date"] = snapshot_date
    df["loaded_at_utc"] = datetime.now(timezone.utc).isoformat()
    return df.sort_values(["timestamp", "sensor_id"]).reset_index(drop=True)


def validate_with_great_expectations(df: pd.DataFrame, config: dict[str, Any]) -> bool:
    """
    Validation Suite: Defines 6 validation rules via Great Expectations.
    Rules:
      1. Timestamp column must not contain null values.
      2. Sensor ID column must not contain null values.
      3. Timestamps must be unique (only one reading per timestamp for the sensor).
      4. Pressure (PSI) must be between the configured min/max thresholds.
      5. Temperature (C) must be between the configured min/max thresholds.
      6. Status column values must be in the set: OK, WARN, FAIL.
    
    Generates a simple Data Docs summary report in html. Falls back to manual Python logic
    if the great_expectations package is unavailable.
    """
    p_min, p_max = config["pressure_min"], config["pressure_max"]
    t_min, t_max = config["temp_min"], config["temp_max"]

    try:
        import great_expectations as gx  # type: ignore
        from great_expectations.dataset import PandasDataset  # type: ignore

        class SensorDataset(PandasDataset):
            pass

        ge_df = SensorDataset(df)
        results = [
            ge_df.expect_column_values_to_not_be_null("timestamp"),
            ge_df.expect_column_values_to_not_be_null("sensor_id"),
            ge_df.expect_column_values_to_be_unique("timestamp"),
            ge_df.expect_column_values_to_be_between("pressure_psi", min_value=p_min, max_value=p_max),
            ge_df.expect_column_values_to_be_between("temperature_c", min_value=t_min, max_value=t_max),
            ge_df.expect_column_values_to_be_in_set("status", ["OK", "WARN", "FAIL"]),
        ]
        success = all(result["success"] for result in results)

        # Write Data Docs mock report
        docs_dir = BASE_DIR / "gx" / "uncommitted" / "data_docs" / "local_site"
        docs_dir.mkdir(parents=True, exist_ok=True)
        report_file = docs_dir / "index.html"
        report_rows = "".join(
            f"<tr><td style='padding: 8px; border: 1px solid #ddd;'>{result['expectation_config']['expectation_type']}</td>"
            f"<td style='padding: 8px; border: 1px solid #ddd; font-weight: bold; color: {'green' if result['success'] else 'red'};'>"
            f"{'PASSED' if result['success'] else 'FAILED'}</td></tr>"
            for result in results
        )
        report_file.write_text(
            f"<html><head><style>body{{font-family: Arial, sans-serif; margin: 40px; color: #333;}} table{{border-collapse: collapse; width: 100%;}} th, td{{text-align: left; padding: 12px; border: 1px solid #ddd;}} th{{background-color: #f2f2f2;}}</style></head>"
            f"<body><h1>Great Expectations Data Quality Gate</h1><p>Date: {datetime.now().isoformat()}</p>"
            f"<table><tr><th>Expectation Rule</th><th>Status</th></tr>{report_rows}</table></body></html>",
            encoding="utf-8",
        )
        logging.info("Great Expectations version loaded: %s", getattr(gx, "__version__", "unknown"))
        logging.info("Data Docs report generated at: %s", report_file)
        
        # Log failing expectations
        for r in results:
            if not r["success"]:
                logging.error("Validation failed: %s with result %s", r["expectation_config"]["expectation_type"], r["result"])

        return success

    except ModuleNotFoundError:
        logging.warning("Great Expectations not found. Running identical fallback validation rules.")

    checks = {
        "timestamp has no nulls": df["timestamp"].notna().all(),
        "sensor_id has no nulls": df["sensor_id"].notna().all(),
        "timestamps are unique": df["timestamp"].is_unique,
        "pressure is between thresholds": df["pressure_psi"].between(p_min, p_max).all(),
        "temperature is between thresholds": df["temperature_c"].between(t_min, t_max).all(),
        "status is recognized": df["status"].isin(["OK", "WARN", "FAIL"]).all(),
    }
    report_file = BASE_DIR / "docs" / "quality_gate_report.txt"
    report_file.parent.mkdir(parents=True, exist_ok=True)
    report_file.write_text("\n".join(f"{name}: {'PASSED' if passed else 'FAILED'}" for name, passed in checks.items()), encoding="utf-8")
    logging.info("Fallback quality report generated at: %s", report_file)
    
    for name, passed in checks.items():
        if not passed:
            logging.error("Validation check failed: %s", name)

    return all(checks.values())


def load_daily_snapshot(df: pd.DataFrame, config: dict[str, Any]) -> None:
    """
    Load: Writes the transformed dataset into SQLite database.
    Ensures idempotency by deleting any pre-existing records for the configured SNAPSHOT_DATE
    before inserting the new records.
    """
    db_path = config["database_path"]
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        conn.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {config["target_table"]} (
                timestamp TEXT NOT NULL,
                sensor_id TEXT NOT NULL,
                pressure_psi REAL NOT NULL,
                temperature_c REAL NOT NULL,
                status TEXT NOT NULL,
                snapshot_date TEXT NOT NULL,
                loaded_at_utc TEXT NOT NULL,
                PRIMARY KEY (snapshot_date, timestamp, sensor_id)
            )
            """
        )
        
        # Clear data for the current daily snapshot to ensure run is idempotent
        deleted = conn.execute(f"DELETE FROM {config['target_table']} WHERE snapshot_date = ?", (config["snapshot_date"],))
        logging.info("Idempotency clean: Deleted %s pre-existing records for snapshot_date %s", deleted.rowcount, config["snapshot_date"])
        
        # Write transformed records to the database
        df.to_sql(config["target_table"], conn, if_exists="append", index=False)


def run_pipeline() -> None:
    """ETL Orchestrator script."""
    configure_logging()
    logging.info("========================================")
    logging.info("Pipeline started execution")
    config = load_config()

    try:
        # Extract
        raw_df = extract_sensor_data(config)
        logging.info("Rows extracted: %s", len(raw_df))

        # Transform
        clean_df = transform_sensor_data(raw_df, config["snapshot_date"])
        logging.info("Rows after transform: %s", len(clean_df))

        # Validate (Quality Gate)
        validation_passed = validate_with_great_expectations(clean_df, config)
        if not validation_passed:
            raise ValueError("Quality gate failed. Load step halted.")
        logging.info("Quality gate passed successfully")

        # Load
        load_daily_snapshot(clean_df, config)
        logging.info("Rows loaded successfully: %s", len(clean_df))
        logging.info("Pipeline completed successfully")
    except Exception as e:
        logging.exception("Pipeline execution failed: %s", str(e))
        raise


if __name__ == "__main__":
    run_pipeline()
