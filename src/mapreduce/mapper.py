import sys
import json

# Read events from standard input
for line in sys.stdin:
    try:
        event = json.loads(line)

        # Extract team and event type
        team = event.get("team", {})
        event_type = event.get("type", {})

        team_name = team.get("name")
        event_name = event_type.get("name")

        # Emit team-event combination and count
        if team_name and event_name:
            key = f"{team_name}|{event_name}"
            print(f"{key}\t1")

    except (json.JSONDecodeError, AttributeError):
        continue
