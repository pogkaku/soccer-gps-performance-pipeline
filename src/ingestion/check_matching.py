import pandas as pd

# Load datasets
gps = pd.read_csv(
    "data/processed/gps_telemetry/gps_telemetry_cleaned.csv"
)

lineup = pd.read_csv(
    "data/processed/player_match.csv"
)

# 1. Session breakdown
print("\n========== SESSION TYPE BREAKDOWN ==========")

print(
    gps.groupby("session_type").agg(
        total_records=("player_name", "size"),
        unique_players=("player_name", "nunique"),
        unique_sessions=("session_id", "nunique"),
        missing_match_ids=("match_id", lambda x: x.isna().sum())
    )
)

# 2. Missing match IDs
print("\n========== MISSING MATCH IDS ==========")

missing = gps[gps["match_id"].isna()]

print(
    missing.groupby(["session_id", "session_type"]).size()
)

# 3. Check source match IDs
print("\n========== SOURCE MATCH ID ==========")
print("Missing source_match_id:",
      gps["source_match_id"].isna().sum())

# 4. Match-only comparison
match_gps = gps[
    (gps["session_type"] == "match") &
    (gps["match_id"].notna())
].copy()

# Normalize IDs
match_gps["match_id"] = pd.to_numeric(
    match_gps["match_id"], errors="coerce"
)

lineup["match_id"] = pd.to_numeric(
    lineup["match_id"], errors="coerce"
)

# Normalize names
match_gps["player_name"] = (
    match_gps["player_name"].str.strip().str.lower()
)

lineup["player_name"] = (
    lineup["player_name"].str.strip().str.lower()
)

# Compare unique player-match combinations
gps_keys = match_gps[
    ["match_id", "player_name"]
].drop_duplicates()

lineup_keys = lineup[
    ["match_id", "player_name"]
].drop_duplicates()

matched = gps_keys.merge(
    lineup_keys,
    on=["match_id", "player_name"],
    how="inner"
)

print("\n========== MATCHING QUALITY ==========")
print("Match GPS combinations:", len(gps_keys))
print("Successfully matched:", len(matched))

if len(gps_keys) > 0:
    percentage = len(matched) / len(gps_keys) * 100
    print("Match-only matching rate:", round(percentage, 2), "%")

print("\n========== CHECK COMPLETED ==========")