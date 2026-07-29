"""Cricket statistic formulas used throughout the CricScorer app.

Pure, side-effect-free helper functions that convert raw runs/balls
counts into the standard cricket statistics displayed on scoreboards
and scorecards: current run rate, required run rate, batting strike
rate, and bowling economy rate. Each function guards against
division by zero and returns a fixed placeholder string in that case.
"""

def current_run_rate(runs: int, balls: int) -> str:
    """Calculate a team's current run rate.

    :param runs: Total runs scored so far in the innings.
    :param balls: Total legal balls faced so far in the innings.
    :raises TypeError: if runs or balls is not an int
    :return: The run rate (runs per 6-ball over), formatted to 2
        decimal places, or ``"0.00"`` if no balls have been faced yet.
    """
    if type(runs) is not int or type(balls) is not int:
        raise TypeError("Only integers are expected as arguments for current_run_rate function")
    try:
        return f"{runs * 6 / balls:.2f}"
    except ZeroDivisionError:
        return "0.00"

def required_run_rate(runs_required: int, balls_remaining: int) -> str:
    """Calculate the run rate a chasing team needs to win.

    :param runs_required: Runs still needed to reach the target.
    :param balls_remaining: Legal balls remaining in the innings.
    :raises TypeError: if runs_required or balls_remaining is not int
    :return: The required run rate (runs per 6-ball over), formatted
        to 2 decimal places, or ``"--"`` if no balls remain.
    """
    if type(runs_required) is not int or type(balls_remaining) is not int:
        raise TypeError("Only integers are expected as arguments for required_run_rate function")
    if runs_required < 0:
        return "--"
    try:
        return f"{runs_required * 6 / balls_remaining:.2f}"
    except ZeroDivisionError:
        return "--"

def strike_rate(runs: int, balls: int) -> str:
    """Calculate a batter's strike rate.

    :param runs: Runs scored by the batter.
    :param balls: Balls faced by the batter.
    :raises TypeError: if runs or balls is not an int
    :return: The strike rate (runs per 100 balls faced), formatted to
        2 decimal places, or ``"0.00"`` if no balls have been faced yet.
    """
    if type(runs) is not int or type(balls) is not int:
        raise TypeError("Only integers are expected as arguments for strike_rate function")
    try:
        return f"{runs * 100 / balls:.2f}"
    except ZeroDivisionError:
        return "0.00"

def economy(runs: int, balls: int) -> str:
    """Calculate a bowler's economy rate.

    :param runs: Runs conceded by the bowler.
    :param balls: Balls bowled by the bowler.
    :raises TypeError: if runs or balls is not int
    :return: The economy rate (runs conceded per 6-ball over),
        formatted to 2 decimal places, or ``"--"`` if no balls have
        been bowled yet.
    """
    if type(runs) is not int or type(balls) is not int:
        raise TypeError("Only integers are expected as arguments for economy function")
    try:
        return f"{runs * 6 / balls:.2f}"
    except ZeroDivisionError:
        return "--"