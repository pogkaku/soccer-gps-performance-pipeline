import json
import hashlib
from pathlib import Path

import pandas as pd
from pymongo import ReplaceOne

from src.storage.mongodb_connection import get_database


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data" / "processed"
RAW_DIR = PROJECT_ROOT / "data" / "raw" / "match_stats"

DRY_RUN = False
BATCH_SIZE = 10000
CSV_CHUNK_SIZE = 10000

COLLECTIONS = [
    "players",
    "gps_telemetry",
    "sessions",
    "match_statistics"
]


# ============================================================
# 2. HELPER FUNCTIONS
# ============================================================

def clean_value(value):
    """Convert pandas and NumPy values into MongoDB-safe values."""

    if pd.isna(value):
        return None

    if hasattr(value, "item"):
        return value.item()

    return value


def create_document_id(*values):
    """Generate a deterministic ID to prevent duplicate documents."""

    raw = "|".join(str(v) for v in values)

    return hashlib.sha256(
        raw.encode("utf-8")
    ).hexdigest()


def create_indexes(db):
    """Create indexes for efficient MongoDB queries."""

    print("\nCreating MongoDB indexes...")

    db["players"].create_index(
        "player_id",
        unique=True
    )

    db["sessions"].create_index(
        "session_id",
        unique=True
    )

    db["gps_telemetry"].create_index(
        [
            ("session_id", 1),
            ("player_id", 1),
            ("timestamp", 1)
        ]
    )

    db["gps_telemetry"].create_index(
        [
            ("player_id", 1),
            ("speed_kmh", -1)
        ]
    )

    db["match_statistics"].create_index(
        "match_id",
        unique=True
    )

    print("All indexes created successfully.")


def write_batch(collection, operations):
    """Execute a batch of idempotent MongoDB upserts."""

    if not operations:
        return

    if not DRY_RUN:
        collection.bulk_write(
            operations,
            ordered=False
        )

    operations.clear()


# ============================================================
# 3. LOAD PLAYERS
# ============================================================

def load_players(db):

    print("\nLoading players...")

    players_file = DATA_DIR / "players.csv"
    matches_file = DATA_DIR / "player_match.csv"

    players_df = pd.read_csv(players_file)
    matches_df = pd.read_csv(matches_file)

    # Organise match appearances by player ID.
    appearances = {}

    for _, row in matches_df.iterrows():

        player_id = clean_value(row["player_id"])

        appearance = {
            "match_id": clean_value(row["match_id"]),
            "team_id": clean_value(row["team_id"]),
            "team_name": clean_value(row["team_name"]),
            "position": clean_value(row["position"]),
            "jersey_number": clean_value(
                row["jersey_number"]
            )
        }

        appearances.setdefault(
            player_id, []
        ).append(appearance)

    operations = []
    count = 0

    collection = db["players"]

    for _, row in players_df.iterrows():

        player_id = clean_value(row["player_id"])

        positions = clean_value(row["positions"])

        document = {
            "player_id": player_id,
            "player_name": clean_value(
                row["player_name"]
            ),
            "positions": positions,
            "appearances": appearances.get(
                player_id, []
            )
        }

        operations.append(
            ReplaceOne(
                {"player_id": player_id},
                document,
                upsert=True
            )
        )

        count += 1

        if len(operations) >= BATCH_SIZE:
            write_batch(collection, operations)

    write_batch(collection, operations)

    print(f"Players prepared: {count}")

    return count


# ============================================================
# 4. LOAD GPS TELEMETRY AND SESSION INFORMATION
# ============================================================

def load_gps_telemetry(db):

    print("\nLoading GPS telemetry...")

    gps_file = DATA_DIR / "gps_player_integrated.csv"

    collection = db["gps_telemetry"]
    session_collection = db["sessions"]

    total_records = 0
    session_summary = {}

    operations = []

    for chunk in pd.read_csv(
        gps_file,
        chunksize=CSV_CHUNK_SIZE
    ):

        for record in chunk.to_dict("records"):

            record = {
                key: clean_value(value)
                for key, value in record.items()
            }

            session_id = record["session_id"]
            player_id = record["player_id"]
            timestamp = record["timestamp"]

            # Match and training sessions are treated separately.
            session_type = record["session_type"]

            # Training records legitimately have no match_id.
            match_id = record.get("match_id")

            document_id = create_document_id(
                session_id,
                player_id,
                timestamp
            )

            document = {
                "_id": document_id,
                **record
            }

            operations.append(
                ReplaceOne(
                    {"_id": document_id},
                    document,
                    upsert=True
                )
            )

            # Build session-level summaries.
            if session_id not in session_summary:

                session_summary[session_id] = {
                    "session_id": session_id,
                    "session_type": session_type,
                    "match_id": match_id,
                    "team_name": record.get("team_name"),
                    "record_count": 0,
                    "player_ids": set()
                }

            summary = session_summary[session_id]

            summary["record_count"] += 1
            summary["player_ids"].add(player_id)

            total_records += 1

            if len(operations) >= BATCH_SIZE:

                write_batch(
                    collection,
                    operations
                )

        print(
            f"GPS records processed: {total_records:,}"
        )

    write_batch(collection, operations)

    # Save session summaries.
    session_operations = []

    for session_id, summary in session_summary.items():

        document = {
            **summary,
            "player_ids": list(summary["player_ids"]),
            "player_count": len(summary["player_ids"])
        }

        session_operations.append(
            ReplaceOne(
                {"session_id": session_id},
                document,
                upsert=True
            )
        )

    write_batch(
        session_collection,
        session_operations
    )

    print(f"GPS records prepared: {total_records:,}")
    print(f"Unique sessions: {len(session_summary)}")

    return total_records, len(session_summary)


# ============================================================
# 5. LOAD MATCH EVENTS AND LINEUPS
# ============================================================

def load_match_statistics(db):

    print("\nLoading match statistics...")

    events_dir = RAW_DIR / "events"
    lineups_dir = RAW_DIR / "lineups"

    collection = db["match_statistics"]

    operations = []

    event_files = {
        file.stem: file
        for file in events_dir.glob("*.json")
    }

    lineup_files = {
        file.stem: file
        for file in lineups_dir.glob("*.json")
    }

    match_ids = sorted(
        set(event_files) | set(lineup_files)
    )

    count = 0

    for match_id in match_ids:

        events = []
        lineups = []

        # Read event data.
        if match_id in event_files:

            with open(
                event_files[match_id],
                "r",
                encoding="utf-8"
            ) as file:

                events = json.load(file)

        # Read lineup data.
        if match_id in lineup_files:

            with open(
                lineup_files[match_id],
                "r",
                encoding="utf-8"
            ) as file:

                lineups = json.load(file)

        document = {
            "match_id": int(match_id),
            "events": events,
            "lineups": lineups
        }

        operations.append(
            ReplaceOne(
                {"match_id": int(match_id)},
                document,
                upsert=True
            )
        )

        count += 1

        if len(operations) >= BATCH_SIZE:
            write_batch(collection, operations)

    write_batch(collection, operations)

    print(f"Match statistics prepared: {count}")

    return count


# ============================================================
# 6. MAIN DATA LOADING PIPELINE
# ============================================================

def main():

    print("=" * 60)
    print("FOOTBALL GPS PERFORMANCE PIPELINE")
    print("MONGODB DATA LOADER")
    print("=" * 60)

    client, db = get_database()

    try:

        # Verify database connection.
        client.admin.command("ping")

        print("\nMongoDB connection successful!")
        print(f"Database: {db.name}")

        # Create indexes.
        create_indexes(db)

        # Load the four data domains.
        player_count = load_players(db)

        gps_count, session_count = load_gps_telemetry(db)

        match_count = load_match_statistics(db)

        # Final summary.
        print("\n" + "=" * 60)
        print("DATA LOADING SUMMARY")
        print("=" * 60)

        print(f"Players: {player_count:,}")
        print(f"GPS records: {gps_count:,}")
        print(f"Sessions: {session_count:,}")
        print(f"Matches: {match_count:,}")

        if DRY_RUN:

            print("\nDRY RUN COMPLETE - No data inserted.")

        else:

            print("\nDATA LOADING COMPLETED SUCCESSFULLY!")

    except Exception as error:

        print(f"\nData loading failed: {error}")
        raise

    finally:

        client.close()

        print("\nMongoDB connection closed.")


# ============================================================
# 7. EXECUTION
# ============================================================

if __name__ == "__main__":
    main()