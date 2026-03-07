# PlayHQ Stats Tool

Python program to retrieve and analyze cricket statistics from PlayHQ.

## Usage

### Get Stats
```bash
python3 getstats.py get-stats [-p PATH] [-s SEASON] [-g GRADE]
```
Retrieves stats from PlayHQ and saves them as parquet files in the specified directory (default: `./stats`).

### Load Stats
```bash
python3 getstats.py load-stats -a ANALYSIS_TYPE [-p PATH] [-t TEAM] [-P PLAYER] [-n]
```
Loads parquet files and performs analysis.

**Analysis types:** `raw`, `bowling`, `batting`, `fielding`, `mvp`

**Options:**
- `-p, --path`: Directory containing parquet files (default: `./stats`)
- `-t, --filter-team`: Filter by team name (partial match)
- `-P, --player`: Filter by player name (partial match)
- `-n, --narrative`: Show narrative analysis instead of tables
- `-s, --season`: Filter by season name (get-stats only)
- `-g, --grade`: Filter by grade name (get-stats only)
