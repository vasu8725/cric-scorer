"""Tests for the ball-by-ball scoring engine in src/scorer.py.

Delivery types: 1 = legal, 2 = wide, 3 = no-ball.
User input is scripted with pytest's monkeypatch so whole innings can be replayed.
"""

import pytest
from src import scorer
from src.models import Player, Team


# ----------------------------------------------------------------- helpers

def make_player(name: str, n: int = 1) -> Player:
    return Player(name, f"hash{n}", n)


@pytest.fixture
def match():
    """A batting team, a bowling team, and the players in play."""
    bat, bowl = Team("Bats"), Team("Bowls")
    strike, non_strike, bowler = make_player("Asha", 1), make_player("Ben", 2), make_player("Cara", 3)
    bat.players += [strike, non_strike]
    bowl.players.append(bowler)
    return bat, bowl, strike, non_strike, bowler


def script_ints(monkeypatch, values):
    """Make prompt_int return the given values in order."""
    it = iter(values)
    monkeypatch.setattr(scorer, "prompt_int", lambda *a, **k: next(it))


def script_inputs(monkeypatch, values):
    it = iter(values)
    monkeypatch.setattr("builtins.input", lambda *a, **k: next(it))


# ----------------------------------------------------------------- strike rotation

@pytest.mark.parametrize("runs, rotates", [(0, False), (1, True), (2, False), (3, True), (4, False), (6, False)])
def test_rotate_only_on_odd_runs(runs, rotates):
    a, b = make_player("A", 1), make_player("B", 2)
    result = scorer._rotate(a, b, runs)
    assert result == ((b, a) if rotates else (a, b))


# ----------------------------------------------------------------- runs off the bat

def test_runs_from_bat_on_legal_ball(monkeypatch, match):
    bat, _, strike, non_strike, bowler = match
    script_ints(monkeypatch, [4])
    new_strike, new_non = scorer._from_bat(bat, strike, non_strike, bowler, 1)
    assert (strike.runs_scored, strike.balls_faced) == (4, 1)
    assert (bat.score, bat.balls) == (4, 1)
    assert (bowler.runs_conceded, bowler.balls_bowled) == (4, 1)
    assert (new_strike, new_non) == (strike, non_strike)  # even runs: no rotation


def test_single_rotates_strike(monkeypatch, match):
    bat, _, strike, non_strike, bowler = match
    script_ints(monkeypatch, [1])
    new_strike, new_non = scorer._from_bat(bat, strike, non_strike, bowler, 1)
    assert (new_strike, new_non) == (non_strike, strike)


def test_runs_from_bat_on_no_ball(monkeypatch, match):
    bat, _, strike, non_strike, bowler = match
    script_ints(monkeypatch, [2])
    scorer._from_bat(bat, strike, non_strike, bowler, 3)
    assert strike.runs_scored == 2 and strike.balls_faced == 1  # batter faces a no-ball
    assert bat.score == 3 and bat.balls == 0                    # +1 penalty run, ball not counted
    assert bowler.runs_conceded == 3 and bowler.balls_bowled == 0


def test_runs_from_bat_on_wide_is_rejected_without_changes(monkeypatch, match):
    bat, _, strike, non_strike, bowler = match
    with pytest.raises(ValueError, match="wide"):
        scorer._from_bat(bat, strike, non_strike, bowler, 2)
    assert (bat.score, bat.balls, strike.balls_faced, bowler.runs_conceded) == (0, 0, 0, 0)


def test_more_than_six_runs_needs_confirmation(monkeypatch, match):
    bat, _, strike, non_strike, bowler = match
    script_ints(monkeypatch, [8, 4])   # 8 is queried, declined, then 4 is entered
    script_inputs(monkeypatch, ["n"])
    scorer._from_bat(bat, strike, non_strike, bowler, 1)
    assert strike.runs_scored == 4


def test_more_than_six_runs_accepted_when_confirmed(monkeypatch, match):
    bat, _, strike, non_strike, bowler = match
    script_ints(monkeypatch, [8])
    script_inputs(monkeypatch, ["y"])
    scorer._from_bat(bat, strike, non_strike, bowler, 1)
    assert strike.runs_scored == 8 and bat.score == 8


# ----------------------------------------------------------------- byes

def test_byes_on_legal_ball_are_not_charged_to_bowler(monkeypatch, match):
    bat, _, strike, non_strike, bowler = match
    script_ints(monkeypatch, [2])
    scorer._byes(bat, strike, non_strike, bowler, 1)
    assert bat.score == 2 and bat.balls == 1
    assert strike.runs_scored == 0 and strike.balls_faced == 1
    assert bowler.runs_conceded == 0 and bowler.balls_bowled == 1


def test_byes_off_a_wide_charge_wide_and_byes_to_bowler(monkeypatch, match):
    bat, _, strike, non_strike, bowler = match
    script_ints(monkeypatch, [2])
    scorer._byes(bat, strike, non_strike, bowler, 2)
    assert bat.score == 3 and bat.balls == 0
    assert bowler.runs_conceded == 3 and bowler.balls_bowled == 0
    assert strike.balls_faced == 0  # a wide is not a ball faced


def test_byes_off_a_no_ball(monkeypatch, match):
    bat, _, strike, non_strike, bowler = match
    script_ints(monkeypatch, [1])
    new_strike, _ = scorer._byes(bat, strike, non_strike, bowler, 3)
    assert bat.score == 2 and bat.balls == 0
    assert bowler.runs_conceded == 1                 # only the no-ball penalty
    assert strike.balls_faced == 1
    assert new_strike == non_strike                  # one bye rotates the strike


# ----------------------------------------------------------------- wickets

def test_bowler_wicket_brings_in_next_batter(monkeypatch, match):
    bat, _, strike, non_strike, bowler = match
    incoming = make_player("Dev", 4)
    monkeypatch.setattr(scorer, "add_batter", lambda team: incoming)
    new_strike, new_non = scorer._bowler_wicket(bat, strike, non_strike, bowler, 5, 1)
    assert (bat.wickets, bat.balls) == (1, 1)
    assert (bowler.wickets_taken, bowler.balls_bowled) == (1, 1)
    assert (new_strike, new_non) == (incoming, non_strike)


def test_tenth_wicket_does_not_ask_for_another_batter(monkeypatch, match):
    bat, _, strike, non_strike, bowler = match
    bat.wickets = 9
    def fail(team):
        raise AssertionError("no batter should be requested after the 10th wicket")
    monkeypatch.setattr(scorer, "add_batter", fail)
    scorer._bowler_wicket(bat, strike, non_strike, bowler, 5, 1)
    assert bat.wickets == 10


@pytest.mark.parametrize("delivery_type", [2, 3])
def test_bowler_cannot_take_wicket_on_wide_or_no_ball(match, delivery_type):
    bat, _, strike, non_strike, bowler = match
    with pytest.raises(ValueError, match="can't take a wicket"):
        scorer._bowler_wicket(bat, strike, non_strike, bowler, 5, delivery_type)
    assert bat.wickets == 0 and bowler.wickets_taken == 0


# ----------------------------------------------------------------- run-outs

def test_run_out_of_striker_at_non_strikers_end(monkeypatch, match):
    """One run is completed (strike swaps), then the new non-striker is run out."""
    bat, _, a, b, bowler = match
    incoming = make_player("Dev", 4)
    monkeypatch.setattr(scorer, "add_batter", lambda team: incoming)
    # 1 = runs from bat, 1 run, 2 = non-striker (A after the swap) out, at non-striker's end
    script_ints(monkeypatch, [1, 1, 2, 2])
    strike, non_strike = scorer._run_out(bat, a, b, bowler, 5, 1)
    assert bat.wickets == 1 and bat.score == 1
    assert (strike, non_strike) == (b, incoming)


def test_run_out_of_striker_at_strikers_end(monkeypatch, match):
    bat, _, a, b, bowler = match
    incoming = make_player("Dev", 4)
    monkeypatch.setattr(scorer, "add_batter", lambda team: incoming)
    # 1 = runs from bat, 0 runs, 1 = striker out, at striker's end
    script_ints(monkeypatch, [1, 0, 1, 1])
    strike, non_strike = scorer._run_out(bat, a, b, bowler, 5, 1)
    assert (strike, non_strike) == (incoming, b)
    assert bat.wickets == 1


# ----------------------------------------------------------------- whole innings

def full_innings_setup(monkeypatch, bat, bowl, bowler):
    """Silence output and supply batters/bowler without prompting."""
    batters = iter([make_player(f"Bat{i}", 10 + i) for i in range(20)])
    monkeypatch.setattr(scorer, "add_batter", lambda team, prompt="next Batter": next(batters))
    monkeypatch.setattr(scorer, "add_bowler", lambda team, curr=None: bowler)
    monkeypatch.setattr(scorer, "live", lambda *a, **k: None)


def test_one_over_innings_totals(monkeypatch, match):
    bat, bowl, _, _, bowler = match
    full_innings_setup(monkeypatch, bat, bowl, bowler)
    runs = [1, 0, 4, 6, 2, 0]
    # each ball: delivery 1 (legal), event 1 (runs by batter), runs
    script_ints(monkeypatch, [v for r in runs for v in (1, 1, r)])
    scorer.innings(bat, bowl, overs=1)
    assert (bat.score, bat.balls, bat.wickets) == (13, 6, 0)
    assert (bowler.runs_conceded, bowler.balls_bowled) == (13, 6)
    assert bat.overs_str() == "1.0"


def test_chase_ends_as_soon_as_target_is_reached(monkeypatch, match):
    bat, bowl, _, _, bowler = match
    full_innings_setup(monkeypatch, bat, bowl, bowler)
    script_ints(monkeypatch, [1, 1, 4, 1, 1, 2])  # 4 then 2 -> 6 >= target 5
    scorer.innings(bat, bowl, overs=5, target=5)
    assert bat.score == 6 and bat.balls == 2


def test_invalid_delivery_event_combo_is_replayed_without_changes(monkeypatch, match):
    bat, bowl, _, _, bowler = match
    full_innings_setup(monkeypatch, bat, bowl, bowler)
    # wide + bowler's wicket is impossible -> rejected, then a legal single is recorded
    script_ints(monkeypatch, [2, 3,   1, 1, 1] + [1, 1, 0] * 5)
    scorer.innings(bat, bowl, overs=1)
    assert bat.wickets == 0
    assert bat.balls == 6
    assert bat.score == 1


def test_innings_ends_when_all_ten_wickets_fall(monkeypatch, match):
    bat, bowl, _, _, bowler = match
    full_innings_setup(monkeypatch, bat, bowl, bowler)
    script_ints(monkeypatch, [1, 3] * 10)  # ten legal deliveries, each a bowler's wicket
    scorer.innings(bat, bowl, overs=5)
    assert bat.wickets == 10
    assert bat.balls == 10
    assert bowler.wickets_taken == 10
