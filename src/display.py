"""Terminal rendering for CricScorer using the `rich` library.

This module contains all of the presentation logic for the app: it
turns `Team`/`Player` state into `rich` tables and panels for the
initial squads, the live scoreboard during an innings, and the final
scorecards, without mutating any game state itself.
"""

from __future__ import annotations
from .models import Team, Player
from .calculator import current_run_rate, required_run_rate, strike_rate, economy
from rich.console import Console
from rich.table   import Table
from rich         import box

PLAYERS_PER_TEAM = 11

console = Console()

def build_table(headers: list[str], rows: list[list[str]], title: str | None = None) -> Table:
    """Build a styled `rich` Table from headers and row data.

    :param headers: Column header labels, in display order.
    :param rows: Row data, where each inner list holds one string per
        column (must match the length and order of ``headers``).
    :param title: Optional title to display above the table.
    :return: A populated, ready-to-print `rich` table.
    """
    table = Table(title = title, title_style = "bold", box=box.SIMPLE, expand=False,show_header=True, header_style="bold", show_lines=True, width=60)
    for h in headers:
        table.add_column(h)
    for row in rows:
        table.add_row(*row)
    return table

def available_batters(bat: Team) -> list[Player] | None:
    """Print the batting team's yet-to-bat players and return them as a list.

    Filters ``bat.players`` down to those not already in
    ``bat.batters_played``, prints them as a numbered table (using
    each player's 1-based squad position, name, and ID), and returns
    the same list for use in selection prompts.

    :param bat: The batting team.
    :return: The list of players who have not yet batted, or None if
        every player has already batted.
    """
    available = [p for p in bat.players if p not in bat.batters_played]
    if not available:
        return None
    
    rows = [[str(bat.players.index(p) + 1), p.name, str(p.id)] for p in available]
    batter_table = build_table(["#","Name","ID"], rows, "Batters")
    console.print()
    console.print(batter_table)
    console.print()
    return available

def eligible_bowlers(bowl: Team, curr_bowler: Player | None = None) -> list[Player] | None:
    """Prints the bowlers still eligible to bowl the next over and return them as a list.

    A bowler is eligible if they are not the current bowler and have not already reached their
    per-bowler over limit (accounting for the extra over some bowlers
    are allowed under ``bowl.bowler_limit``). Eligible bowlers are
    printed as a numbered table (1-based squad position, name, and ID).

    :param bowl: The bowling team.
    :param curr_bowler: The bowler who bowled the previous over, if
        any, so they can be excluded from selection.
    :return: The list of eligible bowlers, or None if no bowler is
        currently eligible.
    """
    eligible = [
        p for p in bowl.players
        if p is not curr_bowler and p.balls_bowled <= (bowl.over_limit - (0 if bowl.bowler_limit else 1)) * 6
    ]
    if not eligible:
        return None
    
    rows = [[str(bowl.players.index(p) + 1), p.name, str(p.id)] for p in eligible]
    bowler_table = build_table(["#","Name","ID"], rows, "Bowlers")
    console.print()
    console.print(bowler_table)
    console.print()
    return eligible
    
def live(bat: Team, strike: Player, non_strike: Player, bowler: Player, overs: int, target: int|None = None) -> None:
    """Renders the live in-progress scoreboard for the current innings.

    Prints the batting team's score/wickets/overs alongside the
    current run rate (and, if chasing a target, the required run rate
    and runs/balls still needed), plus small tables for the two
    batters at the crease and the current bowler's figures.

    :param bat: The team currently batting.
    :param strike: The batter currently on strike.
    :param non_strike: The batter at the non-striker's end.
    :param bowler: The bowler currently bowling.
    :param overs: Total overs allotted per innings in this match.
    :param target: The number of runs needed to win, if this is the
        second (chasing) innings; None otherwise.
    :return: None. Output is printed directly to the terminal.
    """
    crr_str = f"CRR: {current_run_rate(bat.score, bat.balls)}"
    rrr_str = f"RRR: {required_run_rate(target - bat.score, overs*6 - bat.balls)}" if target and target > bat.score else ""

    batters = [
        [f"{strike.name} *",
         str(strike.runs_scored),
         str(strike.balls_faced),
         strike_rate(strike.runs_scored, strike.balls_faced)
        ],
        [non_strike.name,
         str(non_strike.runs_scored),
         str(non_strike.balls_faced),
         strike_rate(non_strike.runs_scored, non_strike.balls_faced)
        ]
    ]
    bowlers = [
        [f"{bowler.name} *",
         f"{bowler.balls_bowled // 6}.{bowler.balls_bowled % 6}",
         str(bowler.runs_conceded),
         str(bowler.wickets_taken),
         economy(bowler.runs_conceded, bowler.balls_bowled)
        ]
    ]
    console.rule("[bold green]LIVE[/]")
    console.print(f"[bold cyan]{bat.name}[/]  [bold white]{bat.score}/{bat.wickets}[/] ({bat.overs_str()}/{overs})  {crr_str}  {rrr_str}\n")
    if target and target > bat.score:
        console.print(f"[bold red]Need {target - bat.score} runs in {overs*6 - bat.balls} balls[/]\n")
    console.print(build_table(["Batter", "R", "B", "SR"], batters))
    console.print(build_table(["Bowler", "O", "R", "W", "ECO"], bowlers))

def scorecard(bat: Team, bowl: Team) -> None:
    """Render the full end-of-innings scorecard.

    Prints a header with the team name and final score, a batting
    table for every player who batted, a footer with the total (and
    run rate) plus any players who did not bat, and a bowling table
    for every bowler who bowled at least one ball or conceded runs.

    :param bat: The team that batted in this innings.
    :param bowl: The team that bowled in this innings.
    :return: None. Output is printed directly to the terminal.
    """
    batters = [[p.name, str(p.runs_scored), str(p.balls_faced), strike_rate(p.runs_scored, p.balls_faced)] for p in bat.batters_played]
    bowlers = [
        [p.name,f"{p.balls_bowled//6}.{p.balls_bowled%6}", str(p.runs_conceded), str(p.wickets_taken), economy(p.runs_conceded, p.balls_bowled)]
        for i, p in enumerate(bowl.players)
        if p.runs_conceded or p.balls_bowled
    ]

    batting_card = build_table(["Batter", "R", "B", "SR"], batters)
    batting_card_width = console.measure(batting_card).maximum

    # build heading
    header = Table(width=batting_card_width, expand=False, box=None)
    header.add_column(justify="center")
    header.add_column(justify="center")
    header.add_row(f"[bold]{bat.name}[/]", f"{bat.score}/{bat.wickets} ({bat.overs_str()})")

    # build footer
    footer = Table(width=batting_card_width, expand=False, box=None)
    footer.add_column(justify="left")
    footer.add_column(justify="left")
    footer.add_row("Total", f"{bat.score}/{bat.wickets} ({bat.overs_str()} Overs, RR: {current_run_rate(bat.score, bat.balls)})")

    names = ", ".join(p.name for p in bat.players if p not in bat.batters_played)
    if names:
        footer.add_row("Did not Bat", f"{names}")

    # display
    console.print(header)
    console.print(batting_card)
    console.print(footer)
    console.print(build_table(["Bowler", "O", "R", "W", "ECO"], bowlers))
    print()

def squads(home: Team, away: Team) -> None:
    """Print both teams' full squads side by side before the match starts.

    :param home: The home team.
    :param away: The visiting/away team.
    :return: None. Output is printed directly to the terminal.
    """
    ls = []
    for i in range(PLAYERS_PER_TEAM):
        ls.append([home.players[i].name, str(home.players[i].id), away.players[i].name, str(away.players[i].id)])
    player_table = build_table(["Player", "ID", "Player", "ID"], ls)

    table_width = console.measure(player_table).maximum
    header = Table(width=table_width, expand=False, box=None)
    header.add_column(justify="center",style="bold cyan")
    header.add_column(justify="center",style="bold cyan")
    header.add_row(f"{home.name}", f"{away.name}")

    console.rule("[bold]Squads[/]")
    console.print(header)
    console.print(player_table)