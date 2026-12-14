import json
import time
from pathlib import Path
from urllib.request import urlopen
from urllib.error import URLError, HTTPError

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]

MATCH_FILE = (
    PROJECT_ROOT
    / "data/raw/match_stats/matches_2020_2021.json"
)

EVENT_DIR = PROJECT_ROOT / "data/raw/match_stats/events"
LINEUP_DIR = PROJECT_ROOT / "data/raw/match_stats/lineups"

BASE_URL = (
    "https://raw.githubusercontent.com/"
    "statsbomb/open-data/master/data"
)

# Create directories if they do not exist
EVENT_DIR.mkdir(parents=True, exist_ok=True)
LINEUP_DIR.mkdir(parents=True, exist_ok=True)


def download_json(url, output_path):
    """Download and validate a JSON file."""

    # Skip files already downloaded
    if output_path.exists():
        print(f"Already exists: {output_path.name}")
        return "skipped"

    try:
        with urlopen(url, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))

        # Save validated JSON
        with open(output_path, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2)

        print(f"Downloaded: {output_path.name}")
        return "success"

    except (HTTPError, URLError, TimeoutError,
            json.JSONDecodeError, OSError) as error:
        print(f"Failed: {output_path.name} - {error}")
        return "failed"


def main():

    # Load match metadata
    with open(MATCH_FILE, "r", encoding="utf-8") as file:
        matches = json.load(file)

    print(f"Total matches found: {len(matches)}")

    successful = 0
    failed = 0
    skipped = 0

    # Process every match
    for index, match in enumerate(matches, start=1):

        match_id = match["match_id"]

        print(f"\nProcessing match {index}/{len(matches)}")
        print(f"Match ID: {match_id}")

        # Event data
        event_url = f"{BASE_URL}/events/{match_id}.json"
        event_path = EVENT_DIR / f"{match_id}.json"

        # Lineup data
        lineup_url = f"{BASE_URL}/lineups/{match_id}.json"
        lineup_path = LINEUP_DIR / f"{match_id}.json"

        for url, path in [
            (event_url, event_path),
            (lineup_url, lineup_path)
        ]:

            result = download_json(url, path)

            if result == "success":
                successful += 1
            elif result == "failed":
                failed += 1
            else:
                skipped += 1

            time.sleep(0.2)

    print("\n========== DOWNLOAD SUMMARY ==========")
    print(f"Successful downloads: {successful}")
    print(f"Skipped existing files: {skipped}")
    print(f"Failed downloads: {failed}")
    print("=======================================")


if __name__ == "__main__":
    main()