# Changelog

All notable changes to the PlayHQ Stats Tool will be documented in this file.

## [2026-02-01]

### Added
- Season name filter to `get_seasons()` function - accepts optional parameter for partial name matching
- Grade name filter to `get_grades()` function - accepts optional parameter for partial name matching
- Team name filtering for `load-stats` action across all analysis types (bowling, batting, fielding, raw)
- Player name filtering for `load-stats` raw data output via `-P/--player` argument
- Narrative mode flag (`-n/--narrative`) to toggle between data tables and analysis summaries
- Pandas display option to show all rows instead of truncating dataframes
- Directory-based parquet file storage for `get-stats` - creates separate files per grade
- Multi-file loading support for `load-stats` - reads all `.pq` files from directory
- `README.md` with basic usage instructions

### Changed
- `get_grades()` now returns dictionaries with grade metadata (id, name, competition, season) instead of just IDs
- `get-stats` saves files with naming format: `competition-season-grade.pq` (sanitized)
- Default path changed from `./stats.pq` to `./stats` (directory)
- Narrative flag behavior: when enabled shows only analysis, when disabled shows only tables
- `load-stats` supports both directory and single file paths for backward compatibility

### Technical
- Added `os` module import for file system operations
- Modified command line argument parsing to support `-n` as boolean flag
- Updated file naming to sanitize spaces and special characters
