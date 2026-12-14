import json
import csv
import numpy as np

from pathlib import Path
from datetime import datetime, timedelta, timezone

# Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[2]

LINEUP_DIR = PROJECT_ROOT / "data/raw/match_stats/lineups"
OUTPUT_DIR = PROJECT_ROOT / "data/raw/gps_telemetry"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# GPS configuration
TOTAL_SESSIONS = 30
TRAINING_SESSIONS = 15
MATCH_SESSIONS = 15

PLAYERS_PER_SESSION = 22

DURATION_SECONDS = 600
SAMPLING_FREQUENCY = 10

TIME_INTERVAL = 1 / SAMPLING_FREQUENCY

PITCH_LENGTH = 120
PITCH_WIDTH = 80

RANDOM_SEED = 42

np.random.seed(RANDOM_SEED)

OUTPUT_FILE = OUTPUT_DIR / "gps_telemetry.csv"

def load_starting_players(lineup_file):
    """Load the 22 starting players from a StatsBomb lineup file."""

    with open(lineup_file, "r", encoding="utf-8") as file:
        teams = json.load(file)

    players = []

    for team in teams:
        team_name = team["team_name"]
        team_id = team.get("team_id")

        starting_players = [
            player
            for player in team["lineup"]
            if any(
                position.get("start_reason") == "Starting XI"
                for position in player.get("positions", [])
            )
        ]

        for player in starting_players:
            starting_position = next(
                position
                for position in player["positions"]
                if position.get("start_reason") == "Starting XI"
            )

            players.append({
                "player_id": player["player_id"],
                "player_name": player["player_name"],
                "team_id": team_id,
                "team_name": team_name,
                "position": starting_position["position"]
            })

    if len(players) != 22:
        raise ValueError(
            f"Expected 22 starting players, found {len(players)} "
            f"in {lineup_file.name}"
        )

    return players

def simulate_player_movement(player, session_type):
    """Generate synthetic GPS movement for one player."""

    num_samples = DURATION_SECONDS * SAMPLING_FREQUENCY

    timestamps = np.arange(num_samples) * TIME_INTERVAL

    # Position-dependent movement profiles
    position = player["position"].lower()

    if "goalkeeper" in position:
        max_speed = 12
    elif "back" in position or "defender" in position:
        max_speed = 25
    elif "midfield" in position:
        max_speed = 29
    elif "forward" in position or "wing" in position:
        max_speed = 32
    else:
        max_speed = 26

    # Session intensity
    intensity = 0.75 if session_type == "training" else 1.0
    max_speed *= intensity

    # Initial player position
    x = np.zeros(num_samples)
    y = np.zeros(num_samples)

    x[0] = np.random.uniform(10, PITCH_LENGTH - 10)
    y[0] = np.random.uniform(10, PITCH_WIDTH - 10)

    # Movement velocity
    vx = np.random.uniform(-2, 2)
    vy = np.random.uniform(-2, 2)

    # Simulate continuous movement
    for i in range(1, num_samples):

        # Smooth changes in velocity
        vx += np.random.normal(0, 0.08)
        vy += np.random.normal(0, 0.08)

        # Limit player speed
        speed = np.sqrt(vx**2 + vy**2)

        if speed > max_speed / 3.6:
            scale = (max_speed / 3.6) / speed
            vx *= scale
            vy *= scale

        # Update player position with boundary reflection
        next_x = x[i - 1] + vx * TIME_INTERVAL
        next_y = y[i - 1] + vy * TIME_INTERVAL

        # Reflect movement at horizontal boundaries
        if next_x < 0:
            next_x = -next_x
            vx = abs(vx)

        elif next_x > PITCH_LENGTH:
            next_x = 2 * PITCH_LENGTH - next_x
            vx = -abs(vx)

        # Reflect movement at vertical boundaries
        if next_y < 0:
            next_y = -next_y
            vy = abs(vy)

        elif next_y > PITCH_WIDTH:
            next_y = 2 * PITCH_WIDTH - next_y
            vy = -abs(vy)

        # Update player position
        x[i] = next_x
        y[i] = next_y

    # Calculate movement metrics (OUTSIDE THE LOOP)
    dx = np.diff(x, prepend=x[0])
    dy = np.diff(y, prepend=y[0])

    distance = np.sqrt(dx**2 + dy**2)

    speed_ms = distance / TIME_INTERVAL
    speed_kmh = speed_ms * 3.6

    acceleration = np.diff(
        speed_ms,
        prepend=speed_ms[0]
    ) / TIME_INTERVAL

    cumulative_distance = np.cumsum(distance)

    return {
        "timestamp": timestamps,
        "x": x,
        "y": y,
        "speed_kmh": speed_kmh,
        "accel_ms2": acceleration,
        "distance_m": cumulative_distance
    }


def build_session_plan():
    """Create 15 match and 15 training sessions."""

    lineup_files = sorted(LINEUP_DIR.glob("*.json"))

    if len(lineup_files) < MATCH_SESSIONS:
        raise ValueError(
            f"Need at least {MATCH_SESSIONS} lineup files. "
            f"Found {len(lineup_files)}."
        )

    selected_files = lineup_files[:MATCH_SESSIONS]

    sessions = []

    for index, lineup_file in enumerate(selected_files, start=1):

        match_id = lineup_file.stem

        players = load_starting_players(lineup_file)

        # Match session
        sessions.append({
            "session_id": f"MATCH_{index:03d}",
            "session_type": "match",
            "match_id": match_id,
            "source_match_id": match_id,
            "players": players
        })

        # Training session using the same player roster
        sessions.append({
            "session_id": f"TRAIN_{index:03d}",
            "session_type": "training",
            "match_id": "",
            "source_match_id": match_id,
            "players": players
        })

    if len(sessions) != TOTAL_SESSIONS:
        raise ValueError("Incorrect number of sessions generated.")

    return sessions

import csv

def write_gps_batch(sessions, output_file=OUTPUT_FILE, batch_size=50000):
    """Generate GPS records and write them to CSV in batches."""

    output_file.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "session_id",
        "session_type",
        "match_id",
        "source_match_id",
        "team_name",
        "player_name",
        "position",
        "timestamp",
        "x",
        "y",
        "speed_kmh",
        "accel_ms2",
        "distance_m"
    ]

    total_records = 0
    batch = []

    with open(output_file, "w", newline="", encoding="utf-8") as file:

        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()

        for session in sessions:

            session_id = session["session_id"]
            session_type = session["session_type"]
            match_id = session["match_id"]
            source_match_id = session["source_match_id"]

            print(f"Processing session: {session_id}")

            for player in session["players"]:

                gps_data = simulate_player_movement(
                    player,
                    session_type
                )

                timestamps = gps_data["timestamp"]
                x_values = gps_data["x"]
                y_values = gps_data["y"]
                speeds = gps_data["speed_kmh"]
                accelerations = gps_data["accel_ms2"]
                distances = gps_data["distance_m"]

                lengths = [
                    len(timestamps),
                    len(x_values),
                    len(y_values),
                    len(speeds),
                    len(accelerations),
                    len(distances)
                ]

                if len(set(lengths)) != 1:
                    raise ValueError(
                        f"Inconsistent GPS records for "
                        f"{player['player_name']}"
                    )

                for timestamp, x, y, speed, accel, distance in zip(
                    timestamps,
                    x_values,
                    y_values,
                    speeds,
                    accelerations,
                    distances
                ):

                    batch.append({
                        "session_id": session_id,
                        "session_type": session_type,
                        "match_id": match_id,
                        "source_match_id": source_match_id,
                        "team_name": player["team_name"],
                        "player_name": player["player_name"],
                        "position": player["position"],
                        "timestamp": timestamp,
                        "x": x,
                        "y": y,
                        "speed_kmh": speed,
                        "accel_ms2": accel,
                        "distance_m": distance
                    })

                    if len(batch) >= batch_size:
                        writer.writerows(batch)
                        total_records += len(batch)
                        batch.clear()

            print(f"Completed: {session_id}")

        # Write remaining records
        if batch:
            writer.writerows(batch)
            total_records += len(batch)
            batch.clear()

    print("\n========== GPS DATA GENERATION SUMMARY ==========")
    print(f"Total GPS records: {total_records:,}")
    print(f"Output file: {output_file}")
    print("Status: SUCCESS")