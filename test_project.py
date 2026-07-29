"""Tests for the module-level (top-level) functions in project.py and the core statistical logic for the game"""

import pytest
from project import build_toss_string, build_target_string, build_result_string
from src.calculator import *
from src.models import Team

def test_build_toss_string():
    home, away = Team("Mumbai"), Team("Chennai")
    assert build_toss_string(home, away, toss=1, chose=1) == "Mumbai won the toss and opt to Bat"
    assert build_toss_string(home, away, toss=1, chose=2) == "Mumbai won the toss and opt to Bowl"
    assert build_toss_string(home, away, toss=2, chose=1) == "Chennai won the toss and opt to Bat"
    assert build_toss_string(home, away, toss=2, chose=2) == "Chennai won the toss and opt to Bowl"

def test_build_target_string():
    bowl_first = Team("Chennai")
    assert build_target_string(bowl_first, target=151, overs=20) == "Chennai need 151 runs to win in 120 balls"
    assert build_target_string(bowl_first, target=1, overs=20) == "Chennai need 1 runs to win in 120 balls"

def test_build_result_string():
    bat_first, bowl_first = Team("Mumbai"), Team("Chennai")

    bat_first.score, bowl_first.score, bowl_first.wickets = 180, 150, 6
    assert build_result_string(bat_first, bowl_first) == "Mumbai won by 30 run(s)"

    bat_first.score, bowl_first.score, bowl_first.wickets = 150, 151, 4
    assert build_result_string(bat_first, bowl_first) == "Chennai won by 6 wicket(s)"

    bat_first.score, bowl_first.score = 160, 160
    assert build_result_string(bat_first, bowl_first) == "Match Tied!"


# Logic testing for src.calculator.py functions

def test_current_run_rate():
    with pytest.raises(TypeError, match="Only integers are expected as arguments"):
        current_run_rate(5,"6")
    with pytest.raises(TypeError, match="Only integers are expected as arguments"):
        current_run_rate(5.0,6)
    with pytest.raises(TypeError, match="Only integers are expected as arguments"):
        current_run_rate(5,6.0)
    assert current_run_rate(24,24) == "6.00"
    assert current_run_rate(0,6) == "0.00"
    assert current_run_rate(0,0) == "0.00"
    assert current_run_rate(10,0) == "0.00"
    assert current_run_rate(5,36) == "0.83"
    assert current_run_rate(1,36) == "0.17"

def test_required_run_rate():
    with pytest.raises(TypeError, match="Only integers are expected as arguments"):
        required_run_rate(5,"6")
    with pytest.raises(TypeError, match="Only integers are expected as arguments"):
        required_run_rate(5.0,6)
    with pytest.raises(TypeError, match="Only integers are expected as arguments"):
        required_run_rate(5,6.0)
    assert required_run_rate(36,24) == "9.00"
    assert required_run_rate(0,6) == "0.00"
    assert required_run_rate(0,0) == "--"
    assert required_run_rate(10,0) == "--"
    assert required_run_rate(5,36) == "0.83"
    assert required_run_rate(13,36) == "2.17"
    assert required_run_rate(-1, 6) == "--"

def test_strike_rate():
    with pytest.raises(TypeError, match="Only integers are expected as arguments"):
        strike_rate(5,"6")
    with pytest.raises(TypeError, match="Only integers are expected as arguments"):
        strike_rate(5.0,6)
    with pytest.raises(TypeError, match="Only integers are expected as arguments"):
        strike_rate(5,6.0)
    assert strike_rate(1,1) == "100.00"
    assert strike_rate(0,6) == "0.00"
    assert strike_rate(0,0) == "0.00"
    assert strike_rate(6,1) == "600.00"
    assert strike_rate(5,3) == "166.67"
    assert strike_rate(5,6) == "83.33"
    assert strike_rate(1,6) == "16.67"

def test_economy():
    with pytest.raises(TypeError, match="Only integers are expected as arguments"):
        economy(5,"6")
    with pytest.raises(TypeError, match="Only integers are expected as arguments"):
        economy(5.0,6)
    with pytest.raises(TypeError, match="Only integers are expected as arguments"):
        economy(5,6.0)
    assert economy(36,24) == "9.00"
    assert economy(0,6) == "0.00"
    assert economy(0,0) == "--"
    assert economy(10,0) == "--"
    assert economy(5,36) == "0.83"
    assert economy(13,36) == "2.17"