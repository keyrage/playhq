from typing import Dict, List, Optional, Tuple
import os
import glob
import pandas as pd


def load_stats(path: str = "./stats", files: Optional[List[str]] = None) -> Tuple[pd.DataFrame, List[str]]:
    """Load parquet files from `path` (or the provided `files`) and return
    a concatenated DataFrame and list of numeric column names.

    - If `files` is None, all `*.pq` files under `path` are read.
    - Missing values are filled with 0 for numeric columns and '' for objects.
    """
    if files:
        paths = [os.path.join(path, f) if not os.path.isabs(f) else f for f in files]
    else:
        patterns = os.path.join(path, "*.pq")
        paths = sorted(glob.glob(patterns))

    frames: List[pd.DataFrame] = []
    for p in paths:
        try:
            df = pd.read_parquet(p)
            frames.append(df)
        except Exception:
            try:
                df = pd.read_parquet(p, engine="pyarrow")
                frames.append(df)
            except Exception:
                continue

    if not frames:
        return pd.DataFrame(), []

    df = pd.concat(frames, ignore_index=True)

    # Fill na: numeric -> 0, others -> empty string
    for col in df.columns:
        if pd.api.types.is_numeric_dtype(df[col]):
            df[col] = df[col].fillna(0)
        else:
            df[col] = df[col].fillna("")

    numeric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    return df, numeric_cols


def sample_preview(df: pd.DataFrame, n: int = 50) -> pd.DataFrame:
    """Return the top `n` rows for previewing in the UI."""
    if df is None:
        return pd.DataFrame()
    return df.head(n)


def apply_filters(
    df: pd.DataFrame,
    team_filter: Optional[str] = None,
    player_filter: Optional[str] = None,
    numeric_filter_spec: Optional[Dict] = None,
) -> pd.DataFrame:
    """Apply text and numeric filters to the dataframe and return a filtered copy.

    numeric_filter_spec example:
      {"column": "score", "op": ">", "value": 10}
      {"column": "score", "op": "between", "value": 5, "value2": 15}
    """
    if df is None or df.empty:
        return df

    mask = pd.Series([True] * len(df))

    if team_filter:
        mask &= df.get("team", pd.Series([""] * len(df))).astype(str).str.contains(team_filter, case=False, na=False)

    if player_filter:
        mask &= df.get("name", pd.Series([""] * len(df))).astype(str).str.contains(player_filter, case=False, na=False)

    if numeric_filter_spec and numeric_filter_spec.get("column"):
        col = numeric_filter_spec["column"]
        op = numeric_filter_spec.get("op")
        try:
            series = pd.to_numeric(df[col], errors="coerce").fillna(0)
        except Exception:
            series = pd.Series([0] * len(df))

        if op == ">":
            mask &= series > float(numeric_filter_spec.get("value", 0))
        elif op == "<":
            mask &= series < float(numeric_filter_spec.get("value", 0))
        elif op == ">=":
            mask &= series >= float(numeric_filter_spec.get("value", 0))
        elif op == "<=":
            mask &= series <= float(numeric_filter_spec.get("value", 0))
        elif op == "between":
            v1 = float(numeric_filter_spec.get("value", 0))
            v2 = float(numeric_filter_spec.get("value2", v1))
            low, high = (v1, v2) if v1 <= v2 else (v2, v1)
            mask &= (series >= low) & (series <= high)

    return df[mask].copy()
