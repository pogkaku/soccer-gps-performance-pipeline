import pandas as pd
from pathlib import Path

# ==========================================
# PROJECT PATHS
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "gps_player_integrated.csv"
)

ORIGINAL_GPS_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "gps_telemetry"
    / "gps_telemetry_cleaned.csv"
)

OUTPUT_DIR = PROJECT_ROOT / "data" / "processed" / "analytics"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def analyze_dataset():

    print("\n========== GPS PLAYER DATA ANALYSIS ==========\n")

    # Load integrated dataset
    df = pd.read_csv(INPUT_FILE)

    print("1. DATASET OVERVIEW")
    print("-" * 45)

    print(f"Total records: {len(df):,}")
    print(f"Total columns: {len(df.columns)}")

    print("\nColumn names:")
    print(df.columns.tolist())

    print("\nData types:")
    print(df.dtypes)

    # ==========================================
    # 2. MISSING VALUES
    # ==========================================

    print("\n2. MISSING VALUE ANALYSIS")
    print("-" * 45)

    missing = df.isnull().sum()

    missing_report = pd.DataFrame({
        "missing_values": missing,
        "missing_percentage": (
            missing / len(df) * 100
        ).round(2)
    })

    print(missing_report)

    missing_report.to_csv(
        OUTPUT_DIR / "missing_values_report.csv"
    )

    # ==========================================
    # 3. DUPLICATE ANALYSIS
    # ==========================================

    print("\n3. DUPLICATE ANALYSIS")
    print("-" * 45)

    duplicates = df.duplicated().sum()

    print(f"Duplicate records: {duplicates:,}")

    # ==========================================
    # 4. PLAYER AND TEAM ANALYSIS
    # ==========================================

    print("\n4. PLAYER AND TEAM DISTRIBUTION")
    print("-" * 45)

    if "player_name" in df.columns:
        print(
            "Unique players:",
            df["player_name"].nunique()
        )

    if "team_name" in df.columns:
        print(
            "Unique teams:",
            df["team_name"].nunique()
        )

    if "session_id" in df.columns:
        print(
            "Unique sessions:",
            df["session_id"].nunique()
        )

    # ==========================================
    # 5. NUMERICAL FEATURE ANALYSIS
    # ==========================================

    print("\n5. NUMERICAL FEATURE STATISTICS")
    print("-" * 45)

    numerical_columns = [
        col for col in [
            "x",
            "y",
            "speed_kmh",
            "accel_ms2",
            "distance_m"
        ]
        if col in df.columns
    ]

    numeric_summary = df[numerical_columns].describe().T

    print(numeric_summary)

    numeric_summary.to_csv(
        OUTPUT_DIR / "numerical_summary.csv"
    )

    # ==========================================
    # 6. PLAYER PERFORMANCE SUMMARY
    # ==========================================

    print("\n6. PLAYER PERFORMANCE SUMMARY")
    print("-" * 45)

    if "player_name" in df.columns:

        aggregation = {}

        if "speed_kmh" in df.columns:
            aggregation["speed_kmh"] = [
                "mean", "max"
            ]

        if "accel_ms2" in df.columns:
            aggregation["accel_ms2"] = [
                "mean", "max"
            ]

        if "distance_m" in df.columns:
            aggregation["distance_m"] = "max"

        if aggregation:

            player_summary = (
                df.groupby("player_name")
                .agg(aggregation)
            )

            player_summary.columns = [
                "_".join(col).strip("_")
                for col in player_summary.columns
            ]

            player_summary = player_summary.reset_index()

            print(player_summary.head(10))

            player_summary.to_csv(
                OUTPUT_DIR / "player_performance_summary.csv",
                index=False
            )

    # ==========================================
    # 7. TEAM PERFORMANCE SUMMARY
    # ==========================================

    print("\n7. TEAM PERFORMANCE SUMMARY")
    print("-" * 45)

    if "team_name" in df.columns:

        team_columns = [
            col for col in [
                "speed_kmh",
                "accel_ms2"
            ]
            if col in df.columns
        ]

        if team_columns:

            team_summary = (
                df.groupby("team_name")[team_columns]
                .mean()
                .round(2)
            )

            print(team_summary)

            team_summary.to_csv(
                OUTPUT_DIR / "team_performance_summary.csv"
            )

    # ==========================================
    # 8. ORIGINAL VS INTEGRATED RECORD COUNTS
    # ==========================================

    print("\n8. RECORD COUNT COMPARISON")
    print("-" * 45)

    print(f"Integrated records: {len(df):,}")

    if ORIGINAL_GPS_FILE.exists():

        original_count = sum(
            len(chunk)
            for chunk in pd.read_csv(
                ORIGINAL_GPS_FILE,
                chunksize=200_000
            )
        )

        print(f"Cleaned GPS records: {original_count:,}")

        print(
            f"Records not present in integration: "
            f"{original_count - len(df):,}"
        )

    else:
        print("Original cleaned GPS file not found at expected path.")

    # ==========================================
    # 9. SAVE FINAL ANALYSIS
    # ==========================================

    print("\n9. ANALYSIS OUTPUTS")
    print("-" * 45)

    print(f"Reports saved in: {OUTPUT_DIR}")

    print("\n========== ANALYSIS COMPLETED ==========")


if __name__ == "__main__":
    analyze_dataset()