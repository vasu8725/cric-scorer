"""Interactive selection prompts for choosing batters and bowlers.

Thin wrappers around the display helpers in `src.display` that add
the player based on the user input from the list of players printed,
validating the user's choice and updating team state (e.g. marking a
batter as having batted, or decrementing a bowler's extra-over limit)
as appropriate.
"""

from __future__ import annotations
from .models import Player, Team
from .display import available_batters, eligible_bowlers

def add_batter(bat: Team, prompt: str = "next Batter") -> Player | None:
    """Prompt the user to choose the next batter to come to the crease and return the chosen player

    Displays the batting team's yet-to-bat players (via
    :func:`~src.display.available_batters`) and repeatedly prompts
    until a valid selection number is entered. The chosen player is
    appended to ``bat.batters_played``.

    :param bat: The batting team.
    :param prompt: A short label describing which batting slot is
        being filled (e.g. ``"Striker"``, ``"Non striker"``), shown in
        the selection heading.
    :return: The chosen batter, or None if no players remain to bat.
    """
    print(f"\n        Select {prompt}")
    available = available_batters(bat)

    if not available:
        return None
    valid = {bat.players.index(p) + 1 for p in available}
    while True:
        raw = input(f"Choice: ").strip()
        if raw.isdigit() and int(raw) in valid:
            chosen = bat.players[int(raw) - 1]
            bat.batters_played.append(chosen)
            return chosen
        print("Invalid choice. Pick a number from the # list above.")
    
def add_bowler(bowl: Team, curr_bowler: Player | None = None) -> Player | None:
    """Prompt the user to choose the bowler for the next over.

    Displays the bowling team's currently eligible bowlers (via
    :func:`~src.display.eligible_bowlers`) and repeatedly prompts
    until a valid selection number is entered. If the chosen bowler
    has already reached the base over limit, ``bowl.bowler_limit`` is
    decremented to account for them using one of the permitted extra
    overs.

    :param bowl: The bowling team.
    :param curr_bowler: The bowler who bowled the previous over, if
        any, so they can be excluded from selection.
    :return: The chosen bowler, or None if no bowler is currently
        eligible.
    """
    print("\n        Select Bowler")
    eligible = eligible_bowlers(bowl, curr_bowler)
    
    if not eligible:
        return None

    valid = {bowl.players.index(p) + 1 for p in eligible}
    while True:
        raw = input("Choice: ").strip()
        if raw.isdigit() and int(raw) in valid:
            if bowl.players[int(raw) - 1].balls_bowled == bowl.over_limit * 6:
                bowl.bowler_limit -= 1
            return bowl.players[int(raw) - 1]
        print("Invalid choice. Pick a number from the # list above.")