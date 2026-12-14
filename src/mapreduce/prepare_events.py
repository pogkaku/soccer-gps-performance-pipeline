import json
from pathlib import Path

# Input directory containing raw event JSON files
INPUT_DIR = Path("data/raw/match_stats/events")

# Output directory for flattened JSONL data
OUTPUT_DIR = Path("data/processed")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "events.jsonl"

total_events = 0

with open(OUTPUT_FILE, "w", encoding="utf-8") as output:

    for file_path in INPUT_DIR.glob("*.json"):

        match_id = file_path.stem

        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        # Handle either a list of events or a single event
        events = data if isinstance(data, list) else [data]

        for event in events:
            if not isinstance(event, dict):
                continue

            event["match_id"] = match_id

            output.write(
                json.dumps(event, ensure_ascii=False) + "\n"
            )

            total_events += 1

print(f"Preprocessing completed.")
print(f"Total events: {total_events}")
print(f"Output saved to: {OUTPUT_FILE}")