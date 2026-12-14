import pandas as pd
import numpy as np
from pathlib import Path

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "gps_telemetry"
    / "gps_telemetry.csv"
)

OUTPUT_DIR = PROJECT_ROOT / "data" / "processed" / "gps_telemetry"
OUTPUT_FILE = OUTPUT_DIR / "gps_telemetry_cleaned.csv"

# Cleaning threshold
MAX_ACCELERATION = 10.0

CHUNK_SIZE = 250_000


def clean_gps_data():

    print("\n========== GPS DATA CLEANING ==========\n")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Input file not found: {INPUT_FILE}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Remove previous output to prevent duplicate records
    if OUTPUT_FILE.exists():
        OUTPUT_FILE.unlink()

    total_records = 0
    corrected_acceleration = 0

    first_chunk = True

    for chunk in pd.read_csv(INPUT_FILE, chunksize=CHUNK_SIZE):

        total_records += len(chunk)

        # Convert acceleration to numeric
        chunk["accel_ms2"] = pd.to_numeric(
            chunk["accel_ms2"],
            errors="coerce"
        )

        # Stop rather than silently invent missing acceleration values
        if chunk["accel_ms2"].isna().any():
            raise ValueError(
                "Missing or non-numeric acceleration values detected."
            )

        if not np.isfinite(chunk["accel_ms2"]).all():
            raise ValueError(
                "Non-finite acceleration values detected."
            )

        # Identify acceleration outliers
        invalid_mask = (
            chunk["accel_ms2"].abs() > MAX_ACCELERATION
        )

        corrected_acceleration += int(invalid_mask.sum())

        # Correct outliers using clipping
        chunk["accel_ms2"] = chunk["accel_ms2"].clip(
            lower=-MAX_ACCELERATION,
            upper=MAX_ACCELERATION
        )

        # Save cleaned records
        chunk.to_csv(
            OUTPUT_FILE,
            mode="w" if first_chunk else "a",
            header=first_chunk,
            index=False
        )

        first_chunk = False

        print(f"Processed {total_records:,} records")

    print("\n========== CLEANING SUMMARY ==========")
    print(f"Total records: {total_records:,}")
    print(f"Corrected acceleration values: {corrected_acceleration:,}")
    print(f"Remaining records: {total_records:,}")
    print(f"Output file: {OUTPUT_FILE}")
    print("\nCleaning completed successfully.")


if __name__ == "__main__":
    clean_gps_data()