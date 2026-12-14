import pandas as pd
import unicodedata
from pathlib import Path


# =====================================================
# 1. PROJECT PATHS
# =====================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

GPS_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "gps_telemetry"
    / "gps_telemetry_cleaned.csv"
)

PLAYER_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "player_match.csv"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "gps_player_integrated.csv"
)

UNMATCHED_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "gps_player_unmatched.csv"
)


# =====================================================
# 2. HELPER FUNCTION: NORMALIZE PLAYER NAMES
# =====================================================

def normalize_name(series):

    def clean_name(name):

        if pd.isna(name):
            return pd.NA

        name = str(name).strip().lower()

        # Normalize accented characters
        name = unicodedata.normalize("NFKD", name)

        name = "".join(
            char for char in name
            if not unicodedata.combining(char)
        )

        return name

    return series.apply(clean_name)


# =====================================================
# 3. LOAD DATASETS
# =====================================================

def integrate_datasets():

    print("\n========== LOADING DATASETS ==========")

    gps = pd.read_csv(GPS_FILE)

    players = pd.read_csv(PLAYER_FILE)

    print(f"GPS records loaded: {len(gps):,}")
    print(f"Player-match records loaded: {len(players):,}")


    # =================================================
    # 4. VALIDATE REQUIRED COLUMNS
    # =================================================

    required_gps = [
        "session_id",
        "session_type",
        "match_id",
        "source_match_id",
        "player_name"
    ]

    required_players = [
        "match_id",
        "player_id",
        "player_name",
        "team_id",
        "team_name",
        "position",
        "jersey_number"
    ]

    missing_gps = [
        col for col in required_gps
        if col not in gps.columns
    ]

    missing_players = [
        col for col in required_players
        if col not in players.columns
    ]

    if missing_gps:
        raise ValueError(
            f"Missing GPS columns: {missing_gps}"
        )

    if missing_players:
        raise ValueError(
            f"Missing player columns: {missing_players}"
        )


    # =================================================
    # 5. MATCHING KEY DIAGNOSTICS
    # =================================================

    print("\n========== MATCHING KEY DIAGNOSTICS ==========")

    print("\nSESSION TYPE DISTRIBUTION:")

    print(gps["session_type"].value_counts(dropna=False))

    print("\nMISSING MATCH IDS:")

    print(
        gps.groupby("session_type", dropna=False)
        .agg(
            total_records=("match_id", "size"),
            missing_match_ids=("match_id", "count")
        )
    )


    # =================================================
    # 6. NORMALIZE MATCH IDS
    # =================================================

    gps["match_id"] = pd.to_numeric(
        gps["match_id"],
        errors="coerce"
    )

    gps["source_match_id"] = pd.to_numeric(
        gps["source_match_id"],
        errors="coerce"
    )

    players["match_id"] = pd.to_numeric(
        players["match_id"],
        errors="coerce"
    )


    # =================================================
    # 7. NORMALIZE PLAYER NAMES
    # =================================================

    gps["_player_key"] = normalize_name(
        gps["player_name"]
    )

    players["_player_key"] = normalize_name(
        players["player_name"]
    )


    # =================================================
    # 8. CREATE FALLBACK MATCHING KEY
    # =================================================

    # Use match_id when available.
    # Otherwise use source_match_id.

    gps["_match_lookup_id"] = gps["match_id"].fillna(
        gps["source_match_id"]
    )

    print("\nMATCHING KEY AVAILABILITY:")

    print(
        "GPS records with usable match IDs:",
        f"{gps['_match_lookup_id'].notna().sum():,}"
    )

    print(
        "GPS records without usable match IDs:",
        f"{gps['_match_lookup_id'].isna().sum():,}"
    )


    # =================================================
    # 9. REMOVE INVALID MATCHING KEYS
    # =================================================

    gps_valid = gps.dropna(
        subset=[
            "_match_lookup_id",
            "_player_key"
        ]
    ).copy()

    players_valid = players.dropna(
        subset=[
            "match_id",
            "_player_key"
        ]
    ).copy()

    print("\nVALID RECORDS:")

    print(f"GPS valid records: {len(gps_valid):,}")

    print(
        f"Player valid records: {len(players_valid):,}"
    )


    # =================================================
    # 10. PREPARE PLAYER LOOKUP DATASET
    # =================================================

    player_columns = [
        "match_id",
        "_player_key",
        "player_id",
        "team_id",
        "team_name",
        "position",
        "jersey_number"
    ]

    player_lookup = players_valid[
        player_columns
    ].copy()

    # Rename match_id to common matching key

    player_lookup = player_lookup.rename(
        columns={
            "match_id": "_match_lookup_id",
            "team_name": "team_name_player",
            "position": "position_player"
        }
    )


    # =================================================
    # 11. REMOVE DUPLICATE PLAYER-MATCH KEYS
    # =================================================

    duplicates = player_lookup.duplicated(
        subset=[
            "_match_lookup_id",
            "_player_key"
        ]
    ).sum()

    print("\n========== DUPLICATE ANALYSIS ==========")

    print(f"Duplicate player-match keys: {duplicates:,}")

    player_lookup = player_lookup.drop_duplicates(
        subset=[
            "_match_lookup_id",
            "_player_key"
        ]
    )

    print(
        "Unique player lookup records:",
        f"{len(player_lookup):,}"
    )


    # =================================================
    # 12. INTEGRATE GPS WITH PLAYER INFORMATION
    # =================================================

    print("\n========== INTEGRATING DATASETS ==========")

    integrated = gps.merge(
        player_lookup,
        on=[
            "_match_lookup_id",
            "_player_key"
        ],
        how="left",
        validate="many_to_one",
        indicator=True
    )


    # =================================================
    # 13. MATCHING QUALITY REPORT
    # =================================================

    matched = (
        integrated["_merge"] == "both"
    ).sum()

    unmatched = (
        integrated["_merge"] == "left_only"
    ).sum()

    total = len(integrated)

    match_rate = (
        matched / total * 100
        if total > 0 else 0
    )

    print("\n========== INTEGRATION REPORT ==========")

    print(f"Original GPS records: {len(gps):,}")

    print(f"Total integrated records: {total:,}")

    print(f"Matched records: {matched:,}")

    print(f"Unmatched records: {unmatched:,}")

    print(f"Matching rate: {match_rate:.2f}%")


    # =================================================
    # 14. MATCHING BREAKDOWN
    # =================================================

    print("\n========== MATCHING BREAKDOWN ==========")

    print(
        integrated["_merge"].value_counts()
    )

    print("\nMATCHING BY SESSION TYPE:")

    matching_breakdown = (
        integrated.groupby("session_type")["_merge"]
        .value_counts()
        .unstack(fill_value=0)
    )

    print(matching_breakdown)


    # =================================================
    # 15. SAVE UNMATCHED RECORDS
    # =================================================

    unmatched_data = integrated[
        integrated["_merge"] == "left_only"
    ].copy()

    unmatched_data.drop(
        columns=[
            "_player_key",
            "_match_lookup_id",
            "_merge"
        ],
        inplace=True
    )

    unmatched_data.to_csv(
        UNMATCHED_FILE,
        index=False
    )

    print("\nUnmatched records saved to:")

    print(UNMATCHED_FILE)


    # =================================================
    # 16. REMOVE TEMPORARY COLUMNS
    # =================================================

    integrated.drop(
        columns=[
            "_player_key",
            "_match_lookup_id",
            "_merge"
        ],
        inplace=True
    )


    # =================================================
    # 17. DATA INTEGRITY CHECKS
    # =================================================

    print("\n========== DATA INTEGRITY CHECK ==========")

    assert len(integrated) == len(gps), (
        "ERROR: GPS records were lost during integration."
    )

    print("PASS: All original GPS records preserved.")

    print(
        "PASS: No duplicate records introduced by merge."
    )

    print(
        f"Original GPS records: {len(gps):,}"
    )

    print(
        f"Final integrated records: {len(integrated):,}"
    )


    # =================================================
    # 18. SAVE FINAL INTEGRATED DATASET
    # =================================================

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    integrated.to_csv(
        OUTPUT_FILE,
        index=False
    )


    # =================================================
    # 19. FINAL SUMMARY
    # =================================================

    print("\n========== INTEGRATION COMPLETED ==========")

    print(f"Final records: {len(integrated):,}")

    print(
        f"Final columns: {len(integrated.columns)}"
    )

    print(f"Matched records: {matched:,}")

    print(f"Unmatched records: {unmatched:,}")

    print(f"Matching rate: {match_rate:.2f}%")

    print(f"Saved to: {OUTPUT_FILE}")

    print("\nDataset preview:")

    print(integrated.head())

    print("\n============================================")


# =====================================================
# 20. MAIN EXECUTION
# =====================================================

if __name__ == "__main__":

    integrate_datasets()