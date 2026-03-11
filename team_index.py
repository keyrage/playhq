"""Team strength index computations.

Functions accept player-level aggregated DataFrames (as produced by the app)
and compute team-level indices for batting, bowling and fielding.
"""
from typing import Dict, Optional

import numpy as np
import pandas as pd


def _ensure_columns(df: pd.DataFrame, cols):
    for c in cols:
        if c not in df.columns:
            df[c] = 0


def _normalize_player_df(df: pd.DataFrame) -> pd.DataFrame:
    # Accept either a DataFrame with MultiIndex (name, team) or columns 'name' and 'team'
    if df is None:
        return pd.DataFrame()
    out = df.copy()
    if isinstance(out.index, pd.MultiIndex) and out.index.names[:2] == ["name", "team"]:
        out = out.reset_index()
    # Ensure name and team exist
    if "name" not in out.columns:
        out["name"] = ""
    if "team" not in out.columns:
        out["team"] = ""
    return out


def filter_players_by_games(df: pd.DataFrame, pct_threshold: float = 0.5, drop_zero_games: bool = True) -> pd.DataFrame:
    df = _normalize_player_df(df)
    if df.empty:
        return df
    if "games" not in df.columns:
        df["games"] = 0
    if drop_zero_games:
        df = df[df["games"] > 0].copy()
    # compute per-team max games
    df["max_games_in_team"] = df.groupby("team")["games"].transform("max")
    keep = df["games"] >= (pct_threshold * df["max_games_in_team"])
    return df[keep].copy()


def compute_player_bowling_index(bowling_df: pd.DataFrame, baseline: float = 6.0, cap: Optional[float] = 500.0) -> pd.Series:
    bowling_df = _normalize_player_df(bowling_df)
    s = pd.Series(index=bowling_df.index, dtype=float)
    if bowling_df.empty:
        return s
    if "runs_less_wickets_per_over" not in bowling_df.columns:
        bowling_df["runs_less_wickets_per_over"] = pd.NA

    vals = pd.to_numeric(bowling_df["runs_less_wickets_per_over"], errors="coerce").replace({0: np.nan}).astype(float)
    # invalid (<=0 or NA) -> NaN
    safe = vals.copy()
    safe[safe <= 0] = np.nan
    idx = (safe.notna())
    out = pd.Series(index=bowling_df.index, dtype=float)
    out[idx] = (baseline / safe[idx]) * 100.0
    if cap is not None:
        out = out.clip(upper=cap)
    return out


def compute_player_fielding_index(fielding_df: pd.DataFrame, baseline_points: float = 2.0) -> pd.Series:
    fielding_df = _normalize_player_df(fielding_df)
    if fielding_df.empty:
        return pd.Series(dtype=float)
    if "fielding_points_per_game" not in fielding_df.columns:
        fielding_df["fielding_points_per_game"] = 0.0
    # scale so baseline_points -> 100
    scale = 100.0 / baseline_points if baseline_points else 25.0
    return (fielding_df["fielding_points_per_game"].astype(float) * scale)


def compute_team_indices(
    batting_df: pd.DataFrame,
    bowling_df: pd.DataFrame,
    fielding_df: pd.DataFrame,
    *,
    games_threshold: float = 0.5,
    bowling_index_cap: Optional[float] = 500.0,
    drop_zero_games: bool = True,
    weights: Optional[Dict[str, float]] = None,
) -> pd.DataFrame:
    """Compute team-level indices and return a DataFrame keyed by `team`.

    Returns columns: team, team_avg_strike_rate, team_batting_index,
    team_bowling_index, team_fielding_index, team_overall_index,
    players_total, players_used_batting, players_used_bowling, players_used_fielding
    """
    # Normalize inputs
    batting_df = _normalize_player_df(batting_df)
    bowling_df = _normalize_player_df(bowling_df)
    fielding_df = _normalize_player_df(fielding_df)

    # Total players per team (from union of datasets)
    teams = pd.Index(sorted(set(batting_df.get("team", pd.Series(dtype=object)).unique())
                             | set(bowling_df.get("team", pd.Series(dtype=object)).unique())
                             | set(fielding_df.get("team", pd.Series(dtype=object)).unique())))

    # Filter players
    b_filtered = filter_players_by_games(batting_df, pct_threshold=games_threshold, drop_zero_games=drop_zero_games)
    bo_filtered = filter_players_by_games(bowling_df, pct_threshold=games_threshold, drop_zero_games=drop_zero_games)
    f_filtered = filter_players_by_games(fielding_df, pct_threshold=games_threshold, drop_zero_games=drop_zero_games)

    # Batting: mean strike_rate
    if not b_filtered.empty and "strike_rate" in b_filtered.columns:
        batting_team = b_filtered.groupby("team")["strike_rate"].agg(["mean", "count"]).rename(columns={"mean": "team_avg_strike_rate", "count": "players_used_batting"})
    else:
        batting_team = pd.DataFrame(index=teams)

    # Bowling: compute player bowling index then mean
    bow_idx = compute_player_bowling_index(bowling_df, baseline=6.0, cap=bowling_index_cap)
    if not bo_filtered.empty:
        bo_filtered = bo_filtered.copy()
        bo_filtered["_bow_idx"] = bow_idx.reindex(bo_filtered.index).values
        bowling_team = bo_filtered.groupby("team")["_bow_idx"].agg(["mean", "count"]).rename(columns={"mean": "team_bowling_index", "count": "players_used_bowling"})
    else:
        bowling_team = pd.DataFrame(index=teams)

    # Fielding
    fld_idx = compute_player_fielding_index(fielding_df, baseline_points=2.0)
    if not f_filtered.empty:
        f_filtered = f_filtered.copy()
        f_filtered["_fld_idx"] = fld_idx.reindex(f_filtered.index).values
        fielding_team = f_filtered.groupby("team")["_fld_idx"].agg(["mean", "count"]).rename(columns={"mean": "team_fielding_index", "count": "players_used_fielding"})
    else:
        fielding_team = pd.DataFrame(index=teams)

    # Assemble
    parts = [batting_team, bowling_team, fielding_team]
    df = pd.concat(parts, axis=1)
    # ensure all teams appear
    df = df.reindex(teams).reset_index().rename(columns={"index": "team"})

    # Fill missing counts with 0
    for c in ["players_used_batting", "players_used_bowling", "players_used_fielding"]:
        if c in df.columns:
            df[c] = df[c].fillna(0).astype(int)
        else:
            df[c] = 0

    # players_total: attempt to compute from original datasets
    total_counts = {}
    for t in teams:
        names = set(batting_df[batting_df["team"] == t]["name"].unique()) | set(bowling_df[bowling_df["team"] == t]["name"].unique()) | set(fielding_df[fielding_df["team"] == t]["name"].unique())
        total_counts[t] = len(names)
    df["players_total"] = df["team"].map(total_counts).fillna(0).astype(int)

    # compute overall index using weights
    if weights is None:
        weights = {"batting": 0.4, "bowling": 0.4, "fielding": 0.2}

    def _weighted(row):
        parts = []
        wsum = 0.0
        # batting
        if not pd.isna(row.get("team_avg_strike_rate")):
            parts.append(weights.get("batting", 0.0) * float(row.get("team_avg_strike_rate") or 0.0))
            wsum += weights.get("batting", 0.0)
        # bowling
        if not pd.isna(row.get("team_bowling_index")):
            parts.append(weights.get("bowling", 0.0) * float(row.get("team_bowling_index") or 0.0))
            wsum += weights.get("bowling", 0.0)
        # fielding
        if not pd.isna(row.get("team_fielding_index")):
            parts.append(weights.get("fielding", 0.0) * float(row.get("team_fielding_index") or 0.0))
            wsum += weights.get("fielding", 0.0)
        if wsum == 0:
            return pd.NA
        return sum(parts) / wsum

    df["team_overall_index"] = df.apply(_weighted, axis=1)

    return df
