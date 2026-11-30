# CricScorer

### Description:

CricScorer is a Command Line Interface (CLI) application, built in Python and styled with the `rich` library, that scores a full cricket match ball by ball — a digital, automated alternative to the traditional paper scorecard.

It walks a scorer through an entire limited-overs match: squad setup (players are registered by name and a hashed mobile number, which doubles as a unique key), the toss, and then both innings ball by ball — every delivery, run, bye, wicket, and run-out is logged, with the live scoreboard, strike rotation, bowler eligibility, and target tracking all updated automatically. At the end, it prints the result and full scorecards, and folds this match's numbers into each player's persisted career stats, so their next match picks up right where this one left off. It's built for anyone currently keeping score with a paper scorebook or an ad-cluttered app — gully matches, club fixtures, college tournaments — where a player's stats should carry over automatically from one game to the next.

The project is intentionally **modular**: pure statistical formulas, data persistence, pre-match setup, the scoring engine, in-match selection prompts, and terminal rendering each live in their own file, with `project.py` acting only as a thin orchestrator. This keeps each piece easy to reason about, test, and extend — see the Architecture section below for the full breakdown.

**Note: The CricScorer CLI application is exclusively designed for limited-overs matches.** It is optimized to handle the rapid pace of T20s and ODIs without managing the day-tracking, follow-ons, and declaration logic associated with Test cricket.

## Installation and Setup

To run CricScorer on your local machine, ensure you have **Python 3.10 or newer** installed (the scoring engine uses `match` statements).
You can install it from here : https://www.python.org/downloads/

1. **Clone the Repository:** Ensure all files, including the `src/` directory, remain in their relative paths.

   ```bash
      git clone https://github.com/vasu8725/cric-scorer
      cd cric-scorer
   ```

2. **Set up a Virtual Environment:**

   Create a virtual environment with name .venv

   ```bash
      python -m venv .venv
   ```

   Activate the environment using :

   | OS                       | Command                      |
   | :----------------------- | :--------------------------- |
   | **Linux / macOS**        | `source .venv/bin/activate`  |
   | **Windows (PowerShell)** | `.venv\Scripts\Activate.ps1` |
   | **Windows (Cmd)**        | `.venv\Scripts\activate.bat` |

3. **Install Dependencies:**
   Install the required external libraries, after activating the virtual environment, using `requirements.txt`.

   ```bash
      pip install -r requirements.txt
   ```

4. **Environment Configuration:**
   Copy `.env.example` to a new file named `.env`.

   ```bash
      cp .env.example .env
   ```

   Set `MOBILE_HASH_KEY` to a long, random secret string — this is used to hash player mobile numbers with HMAC-SHA256 before anything touches disk, so raw numbers are never stored in `players.csv`. You can generate one with:

   ```bash
      python3 -c "import secrets; print(secrets.token_hex(32))"         # use python if python3 doesn't work for this command
   ```

   The key is mandatory: there is no built-in default. If `MOBILE_HASH_KEY` is missing, empty, or still the placeholder from `.env.example`, the app exits immediately with a clear error before any data is entered.

5. **Run the Application:**

   ```bash
      python project.py
   ```

6. **Run the Tests (optional):**

   ```bash
      python -m pytest
   ```

## Architecture and File Structure

CricScorer is deliberately **modular**: instead of one long script, the project is split into a `src/` package of small, single-responsibility modules, each owning exactly one concern — pure math, data persistence, pre-match setup, in-match selection, the scoring engine, or terminal rendering — and `project.py` sits on top as a thin orchestrator that wires them together. No module reaches into another's job: `src/calculator.py` never touches the terminal, `src/display.py` never mutates game state, and `src/storage.py` is the only file that ever opens `players.csv` or `new_ids.json`. This keeps each piece independently readable, independently testable, and safe to change without rippling side effects into unrelated parts of the app. `project.py` decides when player data is loaded and saved (it calls `src/storage.py`, the only module that opens files) and drives the overall match flow; everything else is imported into it (directly, or transitively through `src/scorer.py`).

```mermaid
graph TD;
    A[project.py] -->|"1, 9 . load/save player data"| H[storage.py];
    A -->|"2 . build teams & prompt match settings"| B[setup_helpers.py];
    A -->|"3, 8 . print squads & result/scorecards"| G[display.py];
    A -->|"4 . run each innings"| C[scorer.py];
    C -->|"5 . pick next batter/bowler"| D[input_helpers.py];
    C -->|"6 . refresh live scoreboard"| G;
    D -->|"7 . show selection tables"| G;
    G -->|run rate, strike rate, economy| E[calculator.py];
    B -.->|Player & Team objects| F[models.py];
    H -.->|Player & Team objects| F;
    F -->|batting/bowling stat tuples| E;
```

_Numbered solid arrows follow `project.py`'s actual call order top to bottom (`storage.py` is hit once to load and once to save; `display.py` is called at three separate points — squads, live scoreboard, and final scorecards). Dashed arrows are structural, not sequential: `models.py` and `calculator.py` hold shared state and stat formulas used throughout, rather than being one-off steps._

### What Each File Contains and Does

**`project.py`**: The main entry point for the application. It orchestrates file I/O (loading and saving data), establishes the initial team setup, prompts for match conditions (overs, toss), controls the flow of the two innings, and builds the toss/target/result messages shown to the user.

**`test_project.py`**: The core pytest suite (7 tests). It checks the message-building functions in `project.py` (`build_toss_string`, `build_target_string`, `build_result_string`) against expected output, including wins by runs, wins by wickets, and ties. It also tests the pure statistical functions in `src/calculator.py` (`current_run_rate`, `required_run_rate`, `strike_rate`, `economy`) for correct rounding, division-by-zero handling, and TypeError on non-integer arguments.

**`test_scorer.py`**: Tests for the ball-by-ball scoring engine in `src/scorer.py` (runs, byes, wides, no-balls, bowler wickets, run-outs, strike rotation) and for whole innings replayed with scripted user input, including chases that end at the target, all-out innings, and invalid delivery/event combinations being re-recorded.

**`test_storage_and_privacy.py`**: Tests for HMAC hashing (deterministic, key-dependent, no fallback key), the mobile-number prompt, player-ID generation, and career-stat persistence — including a check that the raw mobile number never appears in `players.csv`.

**`conftest.py`**: Shared pytest fixture that gives every test a known `MOBILE_HASH_KEY` and a clean per-session mobile registry.

**`requirements.txt`**: Lists the external dependencies required to run the project — `rich` for terminal formatting, `pytest` for testing, and `python-dotenv` for loading environment variables from `.env`.

**`.env.example`**: A template file showing the required environment variable (`MOBILE_HASH_KEY`) needed for local configuration, without exposing any real secret. The app refuses to run with the placeholder value left in place.

**`.gitignore`**: Specifies intentionally untracked files (like the `.venv` directory, the real `.env` secret, and the runtime data files `players.csv` and `new_ids.json`) that Git should ignore.

**`LICENSE`**: The MIT License.

**`players.csv`**: A flat-file database, created automatically after your first match, that persists player names, IDs, HMAC-hashed mobile numbers, and lifetime career statistics (matches, runs scored, balls faced, runs conceded, balls bowled, wickets) across sessions. It is listed in `.gitignore` because it holds personal data.

**`new_ids.json`**: A JSON file, also created automatically, that tracks and persists the pool of unique, assignable player IDs to ensure no two players share the same ID. It is listed in `.gitignore`.

**`src/__init__.py`**: An empty file that initializes `src` as a Python package, allowing its modules to be imported seamlessly.

**`src/models.py`**: Contains the object-oriented representations of the game (`Player` and `Team` classes). This isolates the state tracking of individual player statistics, runs, balls, and wickets during a live match.

**`src/scorer.py`**: The core engine of the match. It contains the primary ball-by-ball loop, processing delivery types, triggering strike rotations, and managing over changes.

**`src/calculator.py`**: A library of pure, side-effect-free functions that isolates mathematical cricket logic (e.g., Current Run Rate, Required Run Rate, Strike Rate, and Bowling Economy) and safely handles division-by-zero.

**`src/input_helpers.py`**: Manages robust user prompts and validation specifically for selecting the next batters and bowlers, to prevent runtime crashes.

**`src/display.py`**: Leverages the `rich` library to render structured, colorful tables for the squads, live scoreboards, and end-of-innings scorecards directly to the terminal.

**`src/setup_helpers.py`**: Manages the pre-match workflow, including building the teams, prompting for and validating user input, and generating secure player IDs and hashed mobile numbers via HMAC-SHA256.

## User Manual

Upon launching `python project.py`, the CLI will guide you through the pre-match setup. You will build the Home and Visiting squads by entering player names and mobile numbers, set the number of overs, and log the toss results.

**Usage Tip:**
For the fastest, most efficient scoring experience, only numeric input is expected once team building is complete and the match begins. The application validates every prompt and will simply re-ask on invalid input (e.g. typing "wide" instead of `2`) rather than crashing — but sticking to the numeric menu below is what keeps live scoring fast and frictionless during an actual match.

Once the first ball is bowled, the application uses a strict, rapid-fire numeric menu system to log deliveries. Simply input the corresponding integer when prompted:

**Select Delivery Type:**

- `1`: Legal Delivery
- `2`: Wide
- `3`: No-Ball

**Select Event:**

- `1`: Runs by batter (runs off the bat)
- `2`: Byes / Leg Byes (extras)
- `3`: Bowler's Wicket (caught, bowled, LBW, stumped, etc.)
- `4`: Run-out (requires specifying which end and which batter)

**Select Runs/Details:** Input the exact number of runs scored, or choose which batter was dismissed.

#### Some events aren't valid for every delivery type, and the app will reject the entry and ask you to re-record the delivery if you pick an invalid combination:

- **Runs by batter** (`1`) cannot be recorded on a **Wide** (`2`) — a batter can't score off the bat on a wide, since it isn't a legal delivery. Use **Byes** (`2`) instead to record any runs run on a wide.
- **Bowler's Wicket** (`3`) can only be recorded on a **Legal Delivery** (`1`) — a bowler cannot be credited with a wicket on a **Wide** (`2`) or **No-ball** (`3`). (Run-outs are still possible on any delivery type, and they don't count as a bowler's dismissal.)

**Entering Mobile Numbers:** Each player is registered with a mobile number (digits only). The same number cannot be used twice within one match. Players are recognised across matches by their number, so **always enter it in the same format** (for example, always without a country code) or the app will treat it as a different player and start a new career record.

**Choosing a Batter or Bowler:** Whenever you're prompted to pick the next batter (e.g. after a wicket) or the next bowler (e.g. at the start of an over), the application prints a numbered table with `#`, `Name`, and `ID` columns. Always enter the number from the leftmost **`#` column** — this is the player's position in that table, not their `ID`. The `ID` column is just shown for reference (it's the player's permanent career identifier); entering it instead of the `#` will be rejected as an invalid choice.

The CLI automatically handles strike rotation (e.g., swapping ends on an odd number of runs or at the end of an over), bowler limits, and target tracking based entirely on these numeric inputs.

## Design Choices and Trade-offs

Building a robust CLI application requires balancing developer ergonomics, application speed, and user experience. Several key trade-offs were debated during the development of CricScorer:

### 1\. CLI vs. GUI Interface

Captaining a team to a silver medal at the Spardha 2025 sports festival and coordinating the tournament highlighted the friction of traditional paper scorecards and clumsy, ad-heavy mobile applications during high-pressure games. A Command Line Interface was chosen over a graphical user interface (GUI) or web app to maximize data-entry speed. GUIs require precise mouse clicks and context switching, whereas a CLI allows a scorer to operate the application entirely via the keyboard without taking their eyes off the pitch.

### 2\. Numeric Menus vs. Natural Language Processing (NLP)

A major design debate centered around how to input deliveries. Allowing the user to type "4 runs" or "wide" feels intuitive, but typing strings on the fly is highly prone to typos. Implementing a strict numeric mapping (1-4) sacrifices immediate readability for unparalleled speed. The trade-off is a slight learning curve for the scorer, but the reward is one-handed, error-free operation using only a keyboard's numpad.

### 3\. Flat Files (CSV/JSON) vs. Relational Database (SQL)

To persist career statistics and player IDs, the application uses `players.csv` and `new_ids.json` rather than a SQLite database.

- **Trade-off:** CSVs lack relational integrity and foreign key constraints.
- **Justification:** A CLI app meant for the sidelines needs to be highly portable. Flat files require zero database configuration, no server setup, and allow a user to manually inspect or back up the data instantly.

### 4\. Player Privacy and HMAC Hashing

To correctly track a player's career statistics across multiple matches and tournaments, the app uses a mobile number as a unique identifier.

- **Trade-off:** Storing raw mobile numbers in a plain-text CSV is a severe privacy risk.
- **Justification:** Instead of generating random, hard-to-remember usernames, the application accepts the mobile number and immediately passes it through an HMAC-SHA256 hashing function using a local `.env` secret key. The CSV only stores the resulting hex digest. This ensures the lookup remains deterministic for the application, but the actual phone numbers are never exposed in the file system. A secret key (rather than a plain unsalted hash) was used specifically so the hash can't be brute-forced from the relatively small space of valid mobile numbers. For the same reason there is deliberately no default key in the code: a key visible in the source would make the hashes reversible, so the app exits at startup if `MOBILE_HASH_KEY` is not configured.

## Future Enhancements (Roadmap)

While the current iteration of CricScorer functions perfectly as a quick-match scorer, the architecture was built with scalability in mind. Future development phases will focus on evolving the CLI into a comprehensive cricket management ecosystem similar to platforms like CricHeroes. Planned features include:

- **Tournament Management:** Expanding the data models to support multi-game tournaments, automatically generating points tables, tracking team Net Run Rates (NRR) across a series, and managing knockout brackets.
- **Cloud Integration & Global Player Profiles:** Upgrading the storage layer from local flat files to a centralized cloud database. This will allow scorers across different devices and locations to use the same global database, ensuring that a player's career statistics remain perfectly synced and consistent no matter where they play.
- **Advanced Analytics:** Implementing deeper statistical tracking such as partnership records, dot-ball percentages, and generating data structures to support visual Manhattan graphs for over-by-over run comparisons.
- **Web Interface Integration:** Building a REST API over the existing core Python logic to serve live match data to a modern web frontend, allowing fans to follow ball-by-ball updates in their browsers.
