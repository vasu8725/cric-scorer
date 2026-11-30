from __future__ import annotations
import random
from .models import Player, Team
import os
import hmac
import hashlib
from dotenv import load_dotenv
load_dotenv()

PLAYERS_PER_TEAM = 11
PLACEHOLDER_KEY = "your_secure_random_key_string_here"  # value shipped in .env.example

def get_secret_key() -> bytes:
    """Return the HMAC secret from the MOBILE_HASH_KEY environment variable.

    There is deliberately no fallback value: a key that is public in the source
    code would let anyone reverse the hashes by trying every possible mobile number.

    :raises RuntimeError: if the variable is missing, empty, or still the
        placeholder from ``.env.example``.
    :return: The secret key as bytes.
    """
    key = os.environ.get("MOBILE_HASH_KEY", "").strip()
    if not key or key == PLACEHOLDER_KEY:
        raise RuntimeError(
            "MOBILE_HASH_KEY is not set. Copy .env.example to .env and set it to a long random "
            "value (python3 -c \"import secrets; print(secrets.token_hex(32))\")."
        )
    return key.encode()

def hash_mobile(mobile: str) -> str:
    """Deterministically hash a mobile number using HMAC-SHA256.

    Uses a secret key so the hash can't be brute-forced from the raw
    10-digit number space, while still being deterministic (same
    input always produces the same hash), which is required for
    dictionary/CSV lookups.

    :param mobile: The raw mobile number entered by the user.
    :type mobile: str
    :raises RuntimeError: if MOBILE_HASH_KEY is not configured.
    :return: A 64-character hex-encoded HMAC-SHA256 digest.
    :rtype: str
    """
    return hmac.new(get_secret_key(), mobile.encode(), hashlib.sha256).hexdigest()

def prompt_mobile() -> str:
    while True:
        mobile = input("Mobile: ").strip()

        if not mobile:
            print("Mobile cannot be empty")
            continue
        elif not mobile.isdigit():
            print("Enter a valid mobile number")
            continue
        hashed_mobile = hash_mobile(mobile)
        if hashed_mobile in Player._mobiles_in_session:
            print(f"{mobile} is already in this match. Enter a different mobile number.")
            continue
        else:
            Player._mobiles_in_session.add(hashed_mobile)
        break
    return hashed_mobile

def generate_id(id_data: dict) -> int:
    """Generates a random id from a list of available ids"""
    if len(id_data["player_ids"]) == 0:
        id_data["player_ids"] = [n for n in range(id_data["maximum_limit"] + 1,id_data["maximum_limit"] + 10001)]
        id_data["maximum_limit"] += 10000
    id = random.choice(id_data["player_ids"])
    id_data["player_ids"].remove(id)
    return id

def get_player(player_data: dict[str,dict], id_data: dict) -> Player:
    """
    Prompt for a mobile number.
    If found in CSV → load career stats.
    If not → prompt for name and create fresh instance.
    """
    mobile_after_hash = prompt_mobile()

    # check player existance
    if mobile_after_hash in player_data:
        p = Player(player_data[mobile_after_hash]["name"], mobile_after_hash, player_data[mobile_after_hash]["player_id"])
        # loading career stats
        p.career_matches        = int(player_data[mobile_after_hash]["matches"])
        p.career_runs_scored    = int(player_data[mobile_after_hash]["runs_scored"])
        p.career_balls_faced    = int(player_data[mobile_after_hash]["balls_faced"])
        p.career_runs_conceded  = int(player_data[mobile_after_hash]["runs_conceded"])
        p.career_balls_bowled   = int(player_data[mobile_after_hash]["balls_bowled"])
        p.career_wickets        = int(player_data[mobile_after_hash]["wickets"])
        return p
    # new player
    while True:
        name = input("Name: ").strip().title()
        if name:
            break
        print("Name cannot be empty!")
    id = generate_id(id_data)
    return Player(name, mobile_after_hash, id)

def prompt_int(prompt: str, low: int | None = None, high: int | None = None) -> int:
    """Prompts the user with custom prompt and returns the user input as integer"""
    while True:
        raw = input(f"{prompt}").strip()
        if raw.isdigit():
            if (low is None or int(raw) >= low) and (high is None or int(raw) <= high):
                return int(raw)
        hint = f"{(str(low)+'-') if low is not None else ''}{high if high is not None else ''}"
        print(f"Invalid input, Enter a number {hint}")

def build_team(label: str, player_data: dict[str,dict], id_data: dict) -> Team:
    while True:
        name = input(f"{label} team name: ").strip()
        if name:
            break
        print("Team name cannot be empty!")
    team = Team(name)
    print(f"Add {PLAYERS_PER_TEAM} players for {name}")
    for i in range(PLAYERS_PER_TEAM):
        print(f"\nPlayer {i+1}")
        p: Player = get_player(player_data, id_data)
        team.players.append(p)
        print(f"Player: {p.name}     id: {p.id}")
    return team