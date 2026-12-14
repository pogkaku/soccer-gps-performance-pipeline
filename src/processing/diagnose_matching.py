import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

GPS_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "gps_telemetry"
    / "gps_telemetry_cleaned.csv"
)

gps = pd.read_csv(GPS_FILE)

print("\n========== GPS MATCHING DIAGNOSTICS ==========")

print("\n1. SESSION TYPE DISTRIBUTION")

print(gps["session_type"].value_counts(dropna=False))


print("\n2. MISSING MATCH IDs BY SESSION TYPE")

print(
    gps.groupby("session_type", dropna=False)
    .agg(
        total_records=("match_id", "size"),
        missing_match_ids=("match_id", lambda x: x.isna().sum()),
        available_match_ids=("match_id", lambda x: x.notna().sum())
    )
)


print("\n3. SOURCE MATCH ID ANALYSIS")

if "source_match_id" in gps.columns:

    print(
        gps.groupby("session_type", dropna=False)
        .agg(
            total_records=("source_match_id", "size"),
            missing_source_ids=("source_match_id", lambda x: x.isna().sum()),
            available_source_ids=("source_match_id", lambda x: x.notna().sum())
        )
    )

else:
    print("source_match_id column not found.")


print("\n4. SAMPLE RECORDS WITH MISSING MATCH IDs")

print(
    gps.loc[
        gps["match_id"].isna(),
        ["session_id", "session_type", "match_id",
         "source_match_id", "player_name"]
    ].head(15).to_string(index=False)
)


print("\n5. UNIQUE PLAYERS BY SESSION TYPE")

print(
    gps.groupby("session_type")["player_name"]
    .nunique()
)


print("\n========== DIAGNOSTICS COMPLETED ==========")