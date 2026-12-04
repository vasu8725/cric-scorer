"""Core data models for CricScorer: individual players and teams.

Defines the :class:`Player` class, which tracks an individual's
identity, current-match batting/bowling stats, and career stats
carried over from previous matches, and the :class:`Team` class,
which tracks a squad's roster and overall innings progress.
"""

from __future__ import annotations
from src.calculator import strike_rate, economy

class Player:
    """A cricket player, tracking identity and both match and career stats.

    :cvar _mobiles_in_session: Mobile numbers already registered to a
        player in the current program run, used to prevent the same
        mobile number being added to a match twice.

    :ivar runs_scored: Runs scored by this player in the current match.
    :ivar balls_faced: Balls faced by this player in the current match.
    :ivar runs_conceded: Runs conceded while bowling in the current match.
    :ivar balls_bowled: Balls bowled by this player in the current match.
    :ivar wickets_taken: Wickets taken while bowling in the current match.
    :ivar career_runs_scored: Runs scored in prior matches (loaded from CSV).
    :ivar career_balls_faced: Balls faced in prior matches (loaded from CSV).
    :ivar career_runs_conceded: Runs conceded in prior matches (loaded from CSV).
    :ivar career_balls_bowled: Balls bowled in prior matches (loaded from CSV).
    :ivar career_wickets: Wickets taken in prior matches (loaded from CSV).
    :ivar career_matches: Number of prior matches played (loaded from CSV).
    """
    _mobiles_in_session: set[str] = set()

    def __init__(self, name: str, mobile: str, id: int) -> None:
        """Initialize a new player with identity fields and zeroed stats.

        :param name: The player's display name.
        :param mobile: The player's mobile number, used as a unique
            identifier when looking up career stats.
        :param id: The player's assigned unique player ID.
        :return: None.
        """
        self.__name = name
        self.__mobile = mobile
        self.__id = id
        # current match stats
        self.runs_scored = 0
        self.balls_faced = 0
        self.runs_conceded = 0
        self.balls_bowled = 0
        self.wickets_taken = 0
        # career stats loaded from CSV for existing players
        self.career_runs_scored = 0
        self.career_balls_faced = 0
        self.career_runs_conceded = 0
        self.career_balls_bowled = 0
        self.career_wickets = 0
        self.career_matches = 0

    def __eq__(self, other):
        if not isinstance(other, Player):
            return NotImplemented
        # Compare all relevant attributes for equality.
        # Career stats are not included as they do not change during a match.
        return (
            self.__name == other.__name
            and self.__mobile == other.__mobile
            and self.__id == other.__id
            and self.runs_scored == other.runs_scored
            and self.balls_faced == other.balls_faced
            and self.runs_conceded == other.runs_conceded
            and self.balls_bowled == other.balls_bowled
            and self.wickets_taken == other.wickets_taken
        )

    def batting_stat(self)->tuple[str,int,int,str]:
        """Build this player's batting figures for display.

        :return: A tuple of ``(name, runs_scored, balls_faced,
            strike_rate)`` for the current match, suitable for a
            batting scorecard row.
        """
        return (self.name, self.runs_scored, self.balls_faced, strike_rate(self.runs_scored,self.balls_faced))

    def bowling_stat(self) -> tuple[str, str, int, int, str]:
        """Build this player's bowling figures for display.

        :return: A tuple of ``(name, overs_bowled, runs_conceded,
            wickets_taken, economy_rate)`` for the current match,
            where ``overs_bowled`` is formatted as ``"overs.balls"``
            (e.g. ``"3.2"``), suitable for a bowling scorecard row.
        """
        return (self.name, f"{self.balls_bowled//6}.{self.balls_bowled%6}", self.runs_conceded, self.wickets_taken, economy(self.runs_conceded, self.balls_bowled))

    @property
    def name(self) -> str:
        """Return the player's display name (read-only)."""
        return self.__name

    @property
    def mobile(self) -> str:
        """Return the player's mobile number (read-only)."""
        return self.__mobile

    @property
    def id(self) -> int:
        """Return the player's unique assigned ID (read-only)."""
        return self.__id

class Team:
    """A cricket team: its name, roster, and current innings progress.

    :ivar name: The team's display name.
    :ivar score: Total runs scored by the team in the current innings.
    :ivar balls: Total legal balls faced/bowled in the current innings.
    :ivar wickets: Number of wickets lost (while batting) in the
        current innings.
    :ivar players: The full squad of :class:`Player` objects for this team.
    :ivar batters_played: Players from this team who have batted so far
        in the current innings.
    :ivar over_limit: Maximum overs any single bowler may bowl in the
        current innings, before the bowler limit adjustment.
    :ivar bowler_limit: Number of bowlers permitted to bowl exactly one
        extra over beyond ``over_limit``.
    """
    def __init__(self, name: str) -> None:
        """Initialize a new, empty team ready to have players added.

        :param name: The team's display name.
        :return: None
        """
        self.name = name
        self.score = 0
        self.balls = 0
        self.wickets = 0
        self.players: list[Player] = []
        self.batters_played: list[Player] = []
        self.over_limit = 0                      #over limit for bowlers
        self.bowler_limit = 0                    #number of bowlers that can bowl exactly one extra over after reaching the limit

    def __eq__(self, other):
        if not isinstance(other, Team):
            return NotImplemented
        # Compare all relevant attributes for equality, including the list of players and batters played.
        return (
            self.name == other.name
            and self.score == other.score
            and self.balls == other.balls
            and self.wickets == other.wickets
            and self.players == other.players
            and self.batters_played == other.batters_played
            and self.over_limit == other.over_limit
            and self.bowler_limit == other.bowler_limit
        )

    def overs_str(self) -> str:
        """Format the team's balls faced as an overs string.

        :return: The current progress formatted as ``"overs.balls"``
            (e.g. ``"12.4"`` for 12 overs and 4 balls).
        """
        return f"{self.balls // 6}.{self.balls % 6}"
