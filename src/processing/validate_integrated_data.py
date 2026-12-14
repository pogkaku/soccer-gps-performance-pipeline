import pandas as pd
from pathlib import Path

# ==========================================
# 1. PROJECT PATHS
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "gps_player_integrated.csv"
)

OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"
REPORT_FILE = OUTPUT_DIR / "validation_report.txt"

# ==========================================
# 2. LOAD DATASET
# ==========================================

def validate_dataset():

    print("\n========== GPS DATA VALIDATION ==========")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {INPUT_FILE}")

    df = pd.read_csv(INPUT_FILE)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    report = []

    def log(message=""):
        print(message)
        report.append(str(message))

    log(f"\nTotal records: {len(df):,}")
    log(f"Total columns: {len(df.columns)}")

    # ======================================
    # 3. REQUIRED COLUMN CHECK
    # ======================================

    log("\n1. REQUIRED COLUMN VALIDATION")

    required_columns = [
        "session_id",
        "session_type",
        "match_id",
        "source_match_id",
        "player_name",
        "player_id",
        "team_id",
        "team_name_player",
        "timestamp",
        "x",
        "y",
        "speed_kmh",
        "accel_ms2",
        "distance_m"
    ]

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        log(f"FAIL: Missing columns: {missing_columns}")
    else:
        log("PASS: All required columns are present.")

    if missing_columns:
        raise ValueError(
            f"Cannot continue. Missing columns: {missing_columns}"
        )

    # ======================================
    # 4. SESSION VALIDATION
    # ======================================

    log("\n2. SESSION TYPE VALIDATION")

    log("\nSession distribution:")
    log(df["session_type"].value_counts(dropna=False).to_string())

    invalid_sessions = df[
        ~df["session_type"].isin(["match", "training"])
    ]

    log(f"\nInvalid session records: {len(invalid_sessions):,}")

    # ======================================
    # 5. MATCH ID VALIDATION
    # ======================================

    log("\n3. MATCH ID VALIDATION")

    match_data = df[df["session_type"] == "match"]
    training_data = df[df["session_type"] == "training"]

    missing_match_ids = match_data["match_id"].isna().sum()
    missing_training_ids = training_data["match_id"].isna().sum()

    log(f"Match records: {len(match_data):,}")
    log(f"Match records missing match_id: {missing_match_ids:,}")

    log(f"\nTraining records: {len(training_data):,}")
    log(f"Training records missing match_id: {missing_training_ids:,}")

    if missing_match_ids == 0:
        log("PASS: All match sessions have match IDs.")
    else:
        log("WARNING: Some match sessions have missing match IDs.")

    log("Training sessions are checked separately.")

    # ======================================
    # 6. MISSING VALUE ANALYSIS
    # ======================================

    log("\n4. MISSING VALUE ANALYSIS")

    missing = df.isnull().sum()

    missing = missing[missing > 0]

    if missing.empty:
        log("PASS: No missing values detected.")
    else:
        log(missing.to_string())

    # ======================================
    # 7. DUPLICATE VALIDATION
    # ======================================

    log("\n5. DUPLICATE VALIDATION")

    duplicate_records = df.duplicated().sum()

    log(f"Duplicate records: {duplicate_records:,}")

    if duplicate_records == 0:
        log("PASS: No duplicate rows detected.")
    else:
        log("WARNING: Duplicate rows detected.")

    # ======================================
    # 8. PLAYER ID VALIDATION
    # ======================================

    log("\n6. PLAYER ID VALIDATION")

    player_mapping = (
        df[["player_id", "player_name"]]
        .dropna()
        .drop_duplicates()
    )

    player_conflicts = (
        player_mapping.groupby("player_id")["player_name"]
        .nunique()
    )

    player_conflicts = player_conflicts[
        player_conflicts > 1
    ]

    log(f"Unique player IDs: {df['player_id'].nunique():,}")
    log(f"Player ID conflicts: {len(player_conflicts):,}")

    # ======================================
    # 9. TEAM ID VALIDATION
    # ======================================

    log("\n7. TEAM ID VALIDATION")

    team_mapping = (
        df[["team_id", "team_name_player"]]
        .dropna()
        .drop_duplicates()
    )

    team_conflicts = (
        team_mapping.groupby("team_id")["team_name_player"]
        .nunique()
    )

    team_conflicts = team_conflicts[
        team_conflicts > 1
    ]

    log(f"Unique teams: {df['team_id'].nunique():,}")
    log(f"Team ID conflicts: {len(team_conflicts):,}")

    # ======================================
    # 10. NUMERICAL VALIDATION
    # ======================================

    log("\n8. NUMERICAL FEATURE VALIDATION")

    numeric_columns = [
        "x",
        "y",
        "speed_kmh",
        "accel_ms2",
        "distance_m"
    ]

    for column in numeric_columns:

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

        invalid = df[column].isna().sum()

        log(f"{column}: {invalid:,} invalid or missing values")

    negative_speed = (df["speed_kmh"] < 0).sum()
    negative_distance = (df["distance_m"] < 0).sum()

    log(f"\nNegative speed records: {negative_speed:,}")
    log(f"Negative distance records: {negative_distance:,}")

    # ======================================
    # 11. GPS COORDINATE VALIDATION
    # ======================================

    log("\n9. GPS COORDINATE VALIDATION")

    invalid_x = (
        (df["x"] < 0) | (df["x"] > 120)
    ).sum()

    invalid_y = (
        (df["y"] < 0) | (df["y"] > 80)
    ).sum()

    log(f"Invalid X coordinates: {invalid_x:,}")
    log(f"Invalid Y coordinates: {invalid_y:,}")

    # ======================================
    # 12. RECORD PRESERVATION
    # ======================================

    log("\n10. RECORD PRESERVATION")

    log(f"Integrated records: {len(df):,}")

    log("Original GPS record count: 3,960,000")

    if len(df) == 3_960_000:
        log("PASS: Expected GPS record count preserved.")
    else:
        log("WARNING: Record count differs from expected.")

    # ======================================
    # 13. FINAL VALIDATION REPORT
    # ======================================

    log("\n========== VALIDATION COMPLETED ==========")

    REPORT_FILE.write_text(
        "\n".join(report),
        encoding="utf-8"
    )

    log(f"\nValidation report saved to: {REPORT_FILE}")


# ==========================================
# 14. MAIN EXECUTION
# ==========================================

if __name__ == "__main__":
    validate_dataset()