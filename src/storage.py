"""Data persistence and file management for CricScorer.

This module abstracts the file I/O layer, handling the loading and saving
of player career statistics to a CSV database, as well as managing the pool
of unique, assignable player IDs via a JSON file.
"""

import os
import csv
import json
from .models import Player

def load_players_from_csv(PLAYERS_FILE: str) -> dict[str, dict]:
    """Load player records from PLAYERS_FILE into a dict keyed by mobile hash, or {} if the file doesn't exist."""
    player_data: dict[str,dict] = {}

    if os.path.exists(PLAYERS_FILE):
        with open(PLAYERS_FILE, newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                player_data[row["mobile"]] = row
    return player_data

def save_players_to_csv(PLAYERS_FILE: str, CSV_FIELDS: list[str], player_data: dict, all_players: list[Player]) -> None:
    """Add this match's stats on top of each player's career totals and overwrite the CSV file with the result.

    Career totals are read from each ``Player`` instance's ``career_*`` attributes (set by
    ``src.setup_helpers.get_player`` on load), not from ``player_data`` directly.
    """

    for p in all_players:
        career_rs      = getattr(p, "career_runs_scored", 0)
        career_bf      = getattr(p, "career_balls_faced", 0)
        career_bb      = getattr(p, "career_balls_bowled", 0)
        career_rc      = getattr(p, "career_runs_conceded", 0)
        career_wickets = getattr(p, "career_wickets", 0)
        career_matches = getattr(p, "career_matches", 0)

        player_data[p.mobile] = {
            "name":             p.name,
            "mobile":           p.mobile,
            "player_id":        p.id,
            "matches":          career_matches + 1,
            "runs_scored":      career_rs      + p.runs_scored,
            "balls_faced":      career_bf      + p.balls_faced,
            "balls_bowled":     career_bb      + p.balls_bowled,
            "runs_conceded":    career_rc      + p.runs_conceded,
            "wickets":          career_wickets + p.wickets_taken,
        }

    with open(PLAYERS_FILE, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(player_data.values())

def load_available_player_ids(ASSIGNABLE_PLAYER_IDS: str) -> dict:
    """Load the assignable player-ID pool from JSON, or a fresh empty pool if the file doesn't exist yet."""
    if not os.path.exists(ASSIGNABLE_PLAYER_IDS):
        id_data = {
            "player_ids": [],
            "maximum_limit" : 0
        }
    else:
        with open(ASSIGNABLE_PLAYER_IDS, "r") as f:
            id_data = json.load(f)
    return id_data

def save_remaining_player_ids(ASSIGNABLE_PLAYER_IDS, id_data: dict) -> None:
    """Write the assignable player-ID pool (as returned by load_available_player_ids) back to JSON."""
    with open(ASSIGNABLE_PLAYER_IDS, "w") as f:
        json.dump(id_data, f)