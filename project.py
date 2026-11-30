"""CricScorer: a terminal-based cricket match scoring application.

This module is the entry point of the project. It wires together the
`src` package (team/player setup, ball-by-ball scoring, and scorecard
display, player data persistence) into a single playable match:
Orchestrates a quick match by building teams, set overs and log toss.
Runs two innings of a match and prints the result and scorecards.
"""

# Built-in modules
from __future__ import annotations
# installed modules
from rich.panel import Panel
from rich.console import Console
# custom modules
from src.setup_helpers import *
from src.display import squads, scorecard
from src.models import Team
from src.scorer import innings
from src.storage import *


# storage files
PLAYERS_FILE = "players.csv"
CSV_FIELDS = ["name", "mobile", "player_id", "matches", "runs_scored", "balls_faced", "runs_conceded", "balls_bowled", "wickets"]
ASSIGNABLE_PLAYER_IDS = "new_ids.json"

# helper functions
def build_toss_string(home: Team, away: Team, toss: int, chose: int) -> str:
    """Return the "X won the toss and opt to Bat/Bowl" message."""
    toss_winner = home.name if toss == 1 else away.name
    opted = "Bat" if chose == 1 else "Bowl"
    return f"{toss_winner} won the toss and opt to {opted}"

def build_target_string(bowl_first: Team, target: int, overs: int) -> str:
    """Return the "X need N runs to win in M balls" message."""
    return f"{bowl_first.name} need {target} runs to win in {overs*6} balls"

def build_result_string(bat_first: Team, bowl_first: Team) -> str:
    """Return the match-result message from both innings' final scores."""
    if bat_first.score > bowl_first.score:
        return f"{bat_first.name} won by {bat_first.score - bowl_first.score} run(s)"
    elif bat_first.score < bowl_first.score:
        return f"{bowl_first.name} won by {10 - bowl_first.wickets} wicket(s)"
    return "Match Tied!"


def main():
    """Run a full two-innings CricScorer match from the terminal.

    Orchestrates the entire program flow:

    0. Verifies the MOBILE_HASH_KEY secret is configured (exits with a clear message if not).
    1. Loads persisted player career data and the assignable player-ID
       pool from disk.
    2. Builds the home and visiting teams and prompts for match
       settings (overs, toss winner, and bat/bowl choice).
    3. Displays the squads and plays out the first innings, then
       displays the target and plays out the second innings.
    4. Prints the match result and both innings' scorecards.
    5. Saves the updated player career stats and remaining player IDs
       back to their respective storage files.

    :return: None. Interacts with the user via the terminal and updates
        the players CSV and player-ID JSON files as side effects.
    """
    console = Console()
    # Fail early (before any data entry) if the hashing secret is not configured
    try:
        get_secret_key()
    except RuntimeError as err:
        console.print(f"[bold red]Configuration error:[/] {err}")
        raise SystemExit(1)

    console.print(Panel("[bold cyan]Welcome to CricScorer[/]", expand = True, padding=(1, 30), border_style="green"))

    #loading storage files
    player_data = load_players_from_csv(PLAYERS_FILE)
    id_data = load_available_player_ids(ASSIGNABLE_PLAYER_IDS)

    # match setup
    home = build_team("\nHome", player_data, id_data)
    away = build_team("\nVisiting", player_data, id_data)
        # instruction
    console.print(Panel("[bold]Enter only a number from now[/]", expand = True, padding=(0, 30), border_style="green"))

    overs = prompt_int("\nOvers per innings: ", 1)
    toss = prompt_int(f"Toss won by(1.{home.name}/2.{away.name}): ", 1, 2)
    chose = prompt_int(f"Chose to (1.Bat/2.Bowl): ", 1, 2)

    if (toss == 1 and chose == 1) or (toss == 2 and chose == 2):
        bat_first, bowl_first = home, away
    else:
        bat_first, bowl_first = away, home

    toss_str = build_toss_string(home, away, toss, chose)
    # display squads
    squads(home, away)
    console.print(f"[bold cyan]{toss_str}[/]\n")

    input("Press enter to start the match")

    # 1st Innings start
    console.rule("1st innings")
    innings(bat_first, bowl_first, overs)
    # print target
    console.rule("[bold red]Target[/]")
    target = bat_first.score + 1
    console.print(f"\n[bold red]{build_target_string(bowl_first, target, overs)}[/]\n")
    # innings break

    input("Press Enter to start 2nd innings")

    # 2nd Innings start
    console.rule("2nd innings")
    innings(bowl_first, bat_first, overs, target)

    #match result
    console.rule("[bold cyan]Result[/]")
    result_str = build_result_string(bat_first, bowl_first)
    style = "bold orange" if result_str == "Match Tied!" else "bold blue"
    console.print(f"\n[{style}]{result_str}[/]\n")
    #display match scorecard
    console.rule(f"[bold green]{bat_first.name}( 1st Inn )[/]")
    scorecard(bat_first, bowl_first)
    console.rule(f"[bold green]{bowl_first.name}( 2nd Inn )[/]")
    scorecard(bowl_first, bat_first)

    # saving players data and remaining ids back to files
    save_players_to_csv(PLAYERS_FILE, CSV_FIELDS, player_data, (home.players + away.players))

    save_remaining_player_ids(ASSIGNABLE_PLAYER_IDS, id_data)



if __name__ == "__main__":
    main()