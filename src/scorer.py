"""Ball-by-ball scoring engine for a single cricket innings.

This module drives the core gameplay loop: for each legal delivery,
wide, or no-ball, it prompts for what happened (runs off the bat,
byes, a bowler's wicket, or a run-out), updates the relevant
`Player`/`Team` stats, rotates the strike as needed, and refreshes the
live scoreboard, continuing until the innings ends (all out, overs
completed, or target reached).
"""

from __future__ import annotations
import copy
from .models import Player, Team
from .setup_helpers import prompt_int
from .input_helpers import add_batter, add_bowler
from .display import live

def _rotate(strike: Player, non_strike: Player, runs: int = 1) -> tuple[Player, Player]:
    """Return (strike, non_strike) after rotation on odd runs.

    :param strike: The batter currently on strike.
    :param non_strike: The batter at the non-striker's end.
    :param runs: Runs scored off the delivery; strike rotates only
        when this is odd.
    :return: The (possibly swapped) ``(strike, non_strike)`` pair for
        the next delivery.
    """
    if runs % 2 == 1:
        return non_strike, strike
    return strike, non_strike

def _from_bat(bat: Team, strike: Player, non_strike: Player, bowler: Player, delivery_type: int) -> tuple[Player, Player]:
    if delivery_type == 2:
        raise ValueError("Cannot score runs from bat on a wide ball.")
    while True:
        r = prompt_int("  Enter runs: ", 0)
        if r <= 6:
            break
        confirmation = input(f"Are you sure to log {r} runs? (y/n): ").lower()
        if confirmation == "y":
            break

    strike.runs_scored += r
    strike.balls_faced += 1
    bat.score += r
    bowler.runs_conceded += r
    if delivery_type == 1:
        bat.balls += 1
        bowler.balls_bowled += 1
    else:
        bat.score += 1
        bowler.runs_conceded += 1
    return _rotate(strike,non_strike,r)

def _byes(bat: Team, strike: Player, non_strike: Player, bowler: Player, delivery_type: int) -> tuple[Player, Player]:
    while True:
        r = prompt_int("  Enter runs: ", 0)
        if r <= 6:
            break
        confirmation = input(f"Are you sure to log {r} runs? (y/n): ").lower()
        if confirmation == "y":
            break

    bat.score += r
    if delivery_type == 1:
        strike.balls_faced += 1
        bowler.balls_bowled += 1
        bat.balls += 1
    elif delivery_type == 2:
        bowler.runs_conceded += (r+1)
        bat.score += 1
    else:
        strike.balls_faced += 1
        bat.score += 1
        bowler.runs_conceded += 1

    return _rotate(strike, non_strike, r)

def _bowler_wicket(bat: Team, strike: Player, non_strike: Player, bowler: Player, overs: int, delivery_type: int) -> tuple[Player | None, Player]:
    if delivery_type != 1:
        raise ValueError(f"Bowler can't take a wicket on a {'Wide ball' if delivery_type == 2 else 'No-ball'}")
    strike.balls_faced += 1
    bowler.balls_bowled += 1
    bowler.wickets_taken += 1
    bat.wickets += 1
    bat.balls += 1
    if bat.wickets < 10 and bat.balls < overs*6:
        return add_batter(bat), non_strike
    return strike, non_strike

def _run_out(bat: Team, strike: Player, non_strike: Player, bowler: Player,overs: int, delivery_type: int) -> tuple[Player, Player]:
    event = prompt_int("  Choose 1.Runs from bat/2.Byes: ", 1, 2)
    match event:
        case 1:
            strike, non_strike = _from_bat(bat, strike, non_strike, bowler, delivery_type)
        case 2:
            strike, non_strike = _byes(bat, strike, non_strike, bowler, delivery_type)

    bat.wickets += 1

    batter_out = prompt_int(f"  Who out (1.{strike.name}/2.{non_strike.name}): ", 1, 2)
    end = prompt_int(f"  Run out at (1.striker's/2.non striker's) end: ", 1, 2)

    if bat.wickets < 10 and bat.balls < overs*6:
        if batter_out == 1 and end == 1:
            strike = add_batter(bat)
        elif batter_out == 1 and end == 2:
            strike = add_batter(bat)
            strike, non_strike = _rotate(strike, non_strike)
        elif batter_out == 2 and end == 1:
            non_strike = add_batter(bat)
            strike, non_strike = _rotate(strike, non_strike)
        else:
            non_strike = add_batter(bat)
    return strike, non_strike

# =========================== innings ===========================

def innings(bat: Team, bowl: Team, overs: int, target: int | None = None) -> None:
    bowl.over_limit = overs // 5
    bowl.bowler_limit = overs % 5

    # set up initial players
    strike     = add_batter(bat, "Striker")
    non_strike = add_batter(bat, "Non striker")
    bowler     = add_bowler(bowl)
    # set up undo copies to maintain state for reverting one delivery if the user chooses to undo.
    undo_strike = copy.deepcopy(strike)
    undo_non_strike = copy.deepcopy(non_strike)
    undo_bowler = copy.deepcopy(bowler)
    undo_bat = copy.deepcopy(bat)
    undo_bowl = copy.deepcopy(bowl)

    print(f"\n{strike.name} and {non_strike.name} are at the crease. {strike.name} is on strike. {bowler.name} will open the attack for {bowl.name}\n")
    live(bat, strike, non_strike, bowler, overs, target)

    while bat.wickets < 10 and bat.balls < overs * 6:
        # check target
        if target and bat.score >= target:
            break

        # Once continue is selected, there is no going back. Also user can undo only once before recording a new delivery.
        print("\n  1. Continue  2. Undo last delivery  3. Swap batters")
        action = prompt_int("  Action: ", 1, 3)

        # continue with the current delivery.
        if action == 1:
            undo_strike.__dict__.update(strike.__dict__)
            undo_non_strike.__dict__.update(non_strike.__dict__)
            undo_bowler.__dict__.update(bowler.__dict__)
            undo_bat.__dict__.update(bat.__dict__)
            undo_bowl.__dict__.update(bowl.__dict__)
        # undo the last delivery and restore the previous state of the game.
        elif action == 2:
            # if previous and current state of the game is same, then there is nothing to undo.
            if (undo_strike == strike
                and undo_non_strike == non_strike
                and undo_bowler == bowler
                and undo_bat == bat
                and undo_bowl == bowl
            ):
                print("\n  Cannot undo more than once/ nothing to undo. Please record the next delivery.")
            # else undo the last delivery and restore the previous state of the game.
            else:
                strike.__dict__.update(undo_strike.__dict__)
                non_strike.__dict__.update(undo_non_strike.__dict__)
                bowler.__dict__.update(undo_bowler.__dict__)
                bat.__dict__.update(undo_bat.__dict__)
                bowl.__dict__.update(undo_bowl.__dict__)
                print("\n  Last delivery undone. Please record the next delivery.")
            live(bat, strike, non_strike, bowler, overs, target)
            continue
        # swap the strike without recording a delivery.
        elif action == 3:
            strike, non_strike = _rotate(strike, non_strike)
            live(bat, strike, non_strike, bowler, overs, target)
            continue


        print("\n  1.Legal  2.Wide  3.No-ball")
        delivery_type = prompt_int("  Delivery type: ", 1, 3)
        print("\n  1.Runs by batter   2.Byes   3.Bowler's Wicket   4.Run-out")
        event_occured = prompt_int("  Choose event: ", 1, 4)                      # Taking in the event occured

        try:
            match event_occured:
                case 1:
                    strike, non_strike = _from_bat(bat, strike, non_strike, bowler, delivery_type)
                case 2:
                    strike, non_strike = _byes(bat, strike, non_strike, bowler, delivery_type)
                case 3:
                    strike, non_strike = _bowler_wicket(bat, strike, non_strike, bowler, overs, delivery_type)
                case 4:
                    strike, non_strike = _run_out(bat, strike, non_strike, bowler, overs, delivery_type)
        except ValueError as err:
            print(f"\n  {err}")
            print("  Please record this delivery again.")
            continue

        if bat.wickets == 10 or bat.balls == overs * 6:
            break

        if target and bat.score >= target:
            break

        live(bat, strike, non_strike, bowler, overs, target)

        if bat.balls % 6 == 0 and delivery_type == 1:
            bowler = add_bowler(bowl, bowler)
            strike, non_strike = non_strike, strike
            live(bat, strike, non_strike, bowler, overs, target)

    live(bat, strike, non_strike, bowler, overs, target)
