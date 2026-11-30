"""Tests for player persistence (src/storage.py) and mobile-number privacy (src/setup_helpers.py)."""

import csv
import re
import pytest
from src import setup_helpers, storage
from src.models import Player, Team

CSV_FIELDS = ["name", "mobile", "player_id", "matches", "runs_scored", "balls_faced",
              "runs_conceded", "balls_bowled", "wickets"]


# ----------------------------------------------------------------- hashing

def test_hash_is_deterministic_hex_digest():
    h = setup_helpers.hash_mobile("9876543210")
    assert h == setup_helpers.hash_mobile("9876543210")
    assert re.fullmatch(r"[0-9a-f]{64}", h)


def test_hash_differs_per_number_and_hides_the_number():
    a, b = setup_helpers.hash_mobile("9876543210"), setup_helpers.hash_mobile("9876543211")
    assert a != b
    assert "9876543210" not in a


def test_hash_depends_on_the_secret_key(monkeypatch):
    first = setup_helpers.hash_mobile("9876543210")
    monkeypatch.setenv("MOBILE_HASH_KEY", "a-different-secret")
    assert setup_helpers.hash_mobile("9876543210") != first


def test_missing_key_is_an_error_not_a_default(monkeypatch):
    monkeypatch.delenv("MOBILE_HASH_KEY", raising=False)
    with pytest.raises(RuntimeError, match="MOBILE_HASH_KEY"):
        setup_helpers.hash_mobile("9876543210")


def test_blank_or_placeholder_key_is_rejected(monkeypatch):
    for bad in ["", "   ", setup_helpers.PLACEHOLDER_KEY]:
        monkeypatch.setenv("MOBILE_HASH_KEY", bad)
        with pytest.raises(RuntimeError):
            setup_helpers.get_secret_key()


def test_app_refuses_to_start_without_a_key(monkeypatch, capsys):
    import project
    monkeypatch.delenv("MOBILE_HASH_KEY", raising=False)
    with pytest.raises(SystemExit) as exit_info:
        project.main()
    assert exit_info.value.code == 1
    assert "MOBILE_HASH_KEY" in capsys.readouterr().out


def test_prompt_mobile_rejects_non_digits_blanks_and_duplicates(monkeypatch, capsys):
    answers = iter(["", "98ab", "9876543210", "9876543210", "9123456789"])
    monkeypatch.setattr("builtins.input", lambda *a, **k: next(answers))
    first = setup_helpers.prompt_mobile()    # skips "", "98ab"
    second = setup_helpers.prompt_mobile()   # skips the duplicate, accepts 9123456789
    assert first == setup_helpers.hash_mobile("9876543210")
    assert second == setup_helpers.hash_mobile("9123456789")
    assert "already in this match" in capsys.readouterr().out


# ----------------------------------------------------------------- player ids

def test_generate_id_is_unique_and_refills_the_pool():
    id_data = {"player_ids": [], "maximum_limit": 0}
    ids = [setup_helpers.generate_id(id_data) for _ in range(50)]
    assert len(set(ids)) == 50
    assert all(1 <= i <= 10000 for i in ids)
    assert id_data["maximum_limit"] == 10000
    assert len(id_data["player_ids"]) == 10000 - 50


def test_second_block_of_ids_follows_the_first():
    id_data = {"player_ids": [], "maximum_limit": 10000}
    assert 10001 <= setup_helpers.generate_id(id_data) <= 20000


# ----------------------------------------------------------------- career persistence

def played(name, mobile_hash, pid, runs, balls, conceded, bowled, wickets):
    p = Player(name, mobile_hash, pid)
    p.runs_scored, p.balls_faced = runs, balls
    p.runs_conceded, p.balls_bowled, p.wickets_taken = conceded, bowled, wickets
    return p


def test_csv_never_contains_the_raw_mobile_number(tmp_path):
    raw = "9876543210"
    h = setup_helpers.hash_mobile(raw)
    path = tmp_path / "players.csv"
    storage.save_players_to_csv(str(path), CSV_FIELDS, {}, [played("Asha", h, 1, 10, 8, 0, 0, 0)])
    text = path.read_text()
    assert raw not in text
    assert h in text


def test_career_totals_accumulate_across_matches(tmp_path):
    path = str(tmp_path / "players.csv")
    h = setup_helpers.hash_mobile("9876543210")

    # match 1
    storage.save_players_to_csv(path, CSV_FIELDS, {}, [played("Asha", h, 7, 30, 20, 12, 18, 2)])
    data = storage.load_players_from_csv(path)
    assert data[h]["matches"] == "1" and data[h]["runs_scored"] == "30"

    # match 2: the player is looked up by hash, career stats are loaded onto the new Player
    again = played("Asha", h, 7, 15, 10, 6, 12, 1)
    row = data[h]
    again.career_matches = int(row["matches"])
    again.career_runs_scored, again.career_balls_faced = int(row["runs_scored"]), int(row["balls_faced"])
    again.career_runs_conceded, again.career_balls_bowled = int(row["runs_conceded"]), int(row["balls_bowled"])
    again.career_wickets = int(row["wickets"])
    storage.save_players_to_csv(path, CSV_FIELDS, data, [again])

    final = storage.load_players_from_csv(path)[h]
    assert final["matches"] == "2"
    assert final["runs_scored"] == "45" and final["balls_faced"] == "30"
    assert final["runs_conceded"] == "18" and final["balls_bowled"] == "30"
    assert final["wickets"] == "3"
    assert final["player_id"] == "7"


def test_other_players_are_preserved_when_saving(tmp_path):
    path = str(tmp_path / "players.csv")
    h1, h2 = setup_helpers.hash_mobile("9111111111"), setup_helpers.hash_mobile("9222222222")
    storage.save_players_to_csv(path, CSV_FIELDS, {}, [played("A", h1, 1, 5, 5, 0, 0, 0)])
    data = storage.load_players_from_csv(path)
    storage.save_players_to_csv(path, CSV_FIELDS, data, [played("B", h2, 2, 7, 6, 0, 0, 0)])
    assert set(storage.load_players_from_csv(path)) == {h1, h2}


def test_loading_a_missing_file_gives_empty_data(tmp_path):
    assert storage.load_players_from_csv(str(tmp_path / "nope.csv")) == {}
    assert storage.load_available_player_ids(str(tmp_path / "nope.json")) == {"player_ids": [], "maximum_limit": 0}


def test_id_pool_round_trips_through_json(tmp_path):
    path = str(tmp_path / "ids.json")
    storage.save_remaining_player_ids(path, {"player_ids": [3, 4], "maximum_limit": 10000})
    assert storage.load_available_player_ids(path) == {"player_ids": [3, 4], "maximum_limit": 10000}


# ----------------------------------------------------------------- models

def test_overs_string_and_bowling_figures():
    t = Team("X")
    t.balls = 76
    assert t.overs_str() == "12.4"
    p = played("Bo", "h", 1, 0, 0, 20, 22, 3)
    assert p.bowling_stat() == ("Bo", "3.4", 20, 3, "5.45")
