import csv
import math
from pathlib import Path
from collections import Counter


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "gps_telemetry"
    / "gps_telemetry_cleaned.csv"
)

# Football pitch dimensions in metres
PITCH_LENGTH = 120
PITCH_WIDTH = 80

# Validation thresholds
MAX_SPEED_KMH = 40


def validate_gps_data():

    print("\n========== GPS DATA QUALITY VALIDATION ==========\n")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"GPS file not found: {INPUT_FILE}")

    required_columns = [
        "session_id",
        "session_type",
        "match_id",
        "source_match_id",
        "team_name",
        "player_name",
        "position",
        "timestamp",
        "x",
        "y",
        "speed_kmh",
        "accel_ms2",
        "distance_m"
    ]

    total_records = 0
    missing_values = Counter()
    invalid_values = Counter()

    sessions = set()
    players = set()

    with open(INPUT_FILE, "r", newline="", encoding="utf-8") as file:

        reader = csv.DictReader(file)

        if reader.fieldnames != required_columns:
            raise ValueError(
                f"Unexpected CSV columns: {reader.fieldnames}"
            )

        for row in reader:

            total_records += 1

            # Check missing values
             # Check missing values
            for column in required_columns:
                if column == "match_id":
                    continue

                if row[column] is None or not row[column].strip():
                    missing_values[column] += 1

            # Match ID is required only for match sessions
            session_type = row["session_type"].strip().lower()

            if session_type == "match":
                if not row["match_id"] or not row["match_id"].strip():
                    missing_values["match_id"] += 1

            sessions.add(row["session_id"])
            players.add(row["player_name"])

            # Convert numerical fields
            numeric_fields = [
                "x",
                "y",
                "speed_kmh",
                "accel_ms2",
                "distance_m"
            ]

            values = {}

            for field in numeric_fields:
                try:
                    value = float(row[field])

                    if not math.isfinite(value):
                        raise ValueError("Non-finite value")

                    values[field] = value

                except (ValueError, TypeError):
                    invalid_values[field] += 1
            numeric_fields = [
                "x",
                "y",
                "speed_kmh",
                "accel_ms2",
                "distance_m"
            ]

            values = {}

            for field in numeric_fields:
                try:
                    value = float(row[field])

                    if not math.isfinite(value):
                        raise ValueError("Non-finite value")

                    values[field] = value

                except (ValueError, TypeError):
                    invalid_values[field] += 1

            # Validate coordinates
            if "x" in values:
                if not 0 <= values["x"] <= PITCH_LENGTH:
                    invalid_values["x_coordinates"] += 1

            if "y" in values:
                if not 0 <= values["y"] <= PITCH_WIDTH:
                    invalid_values["y_coordinates"] += 1

            # Validate speed
            if "speed_kmh" in values:
                speed = values["speed_kmh"]

                if speed < 0 or speed > MAX_SPEED_KMH:
                    invalid_values["speed_kmh"] += 1

            # Validate acceleration
            if "accel_ms2" in values:
                if abs(values["accel_ms2"]) > 10:
                    invalid_values["accel_ms2"] += 1

            # Validate distance
            if "distance_m" in values:
                if values["distance_m"] < 0:
                    invalid_values["distance_m"] += 1

    # Display results
    print(f"Total GPS records: {total_records:,}")
    print(f"Unique sessions: {len(sessions)}")
    print(f"Unique players: {len(players)}")

    print("\n---------- MISSING VALUES ----------")

    if missing_values:
        for field, count in missing_values.items():
            print(f"{field}: {count}")
    else:
        print("No missing values detected.")

    print("\n---------- INVALID VALUES ----------")

    if invalid_values:
        for field, count in invalid_values.items():
            print(f"{field}: {count}")
    else:
        print("No invalid values detected.")

    print("\n========== VALIDATION COMPLETED ==========")


if __name__ == "__main__":
    validate_gps_data()