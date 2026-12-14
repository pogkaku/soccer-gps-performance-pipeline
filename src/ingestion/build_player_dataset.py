import json
import csv
from pathlib import Path
from collections import defaultdict

# Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[2]

LINEUP_DIR = PROJECT_ROOT / "data/raw/match_stats/lineups"
OUTPUT_DIR = PROJECT_ROOT / "data/processed"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Output files
PLAYERS_FILE = OUTPUT_DIR / "players.csv"
PLAYER_MATCH_FILE = OUTPUT_DIR / "player_match.csv"


def extract_player_data():

    player_appearances = []
    unique_players = {}

    lineup_files = sorted(LINEUP_DIR.glob("*.json"))

    print(f"Lineup files found: {len(lineup_files)}")

    if not lineup_files:
        raise FileNotFoundError("No lineup JSON files found.")

    # Process each match
    for file_path in lineup_files:

        match_id = file_path.stem

        with open(file_path, "r", encoding="utf-8") as file:
            teams = json.load(file)

        for team in teams:

            team_id = team.get("team_id")
            team_name = team.get("team_name")

            for player in team.get("lineup", []):

                player_id = player.get("player_id")
                player_name = player.get("player_name")

                if player_id is None:
                    continue

                # Extract playing positions
                positions = sorted({
                    position.get("position", "Unspecified")
                    for position in player.get("positions", [])
                    if position.get("position")
                })

                if not positions:
                    positions = ["Unspecified"]

                position_names = "; ".join(positions)

                # Player-match appearance record
                appearance = {
                    "match_id": match_id,
                    "player_id": player_id,
                    "player_name": player_name,
                    "team_id": team_id,
                    "team_name": team_name,
                    "position": position_names,
                    "jersey_number": player.get("jersey_number")
                }

                player_appearances.append(appearance)

                # Unique player record
                if player_id not in unique_players:

                    unique_players[player_id] = {
                        "player_id": player_id,
                        "player_name": player_name,
                        "positions": set()
                    }

                unique_players[player_id]["positions"].update(positions)

    return player_appearances, unique_players


def save_player_datasets(appearances, players):

    # Save player-match appearances
    appearance_columns = [
        "match_id",
        "player_id",
        "player_name",
        "team_id",
        "team_name",
        "position",
        "jersey_number"
    ]

    with open(PLAYER_MATCH_FILE, "w", newline="", encoding="utf-8") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=appearance_columns
        )

        writer.writeheader()
        writer.writerows(appearances)

    # Save unique players
    player_columns = [
        "player_id",
        "player_name",
        "positions"
    ]

    with open(PLAYERS_FILE, "w", newline="", encoding="utf-8") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=player_columns
        )

        writer.writeheader()

        for player in sorted(
            players.values(),
            key=lambda item: item["player_id"]
        ):

            writer.writerow({
                "player_id": player["player_id"],
                "player_name": player["player_name"],
                "positions": "; ".join(
                    sorted(player["positions"])
                )
            })

    print("\nDATASET CREATION COMPLETE")
    print("--------------------------------")
    print(f"Unique players: {len(players)}")
    print(f"Player appearances: {len(appearances)}")
    print(f"Saved: {PLAYERS_FILE}")
    print(f"Saved: {PLAYER_MATCH_FILE}")


def main():

    appearances, players = extract_player_data()

    save_player_datasets(appearances, players)


if __name__ == "__main__":
    main()