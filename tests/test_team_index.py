import pandas as pd
import numpy as np

from team_index import compute_player_bowling_index, compute_team_indices


def test_compute_player_bowling_index_handles_zero_and_negative_and_cap():
    df = pd.DataFrame(
        {
            "name": ["p1", "p2", "p3", "p4"],
            "team": ["A", "A", "B", "B"],
            "runs_less_wickets_per_over": [3.0, 0.0, -1.0, np.nan],
        }
    )
    idx = compute_player_bowling_index(df, baseline=6.0, cap=150.0)
    # p1 -> (6/3)*100 = 200, but cap should reduce to 150
    assert idx.iloc[0] == 150.0
    # p2, p3, p4 are invalid -> NaN
    assert pd.isna(idx.iloc[1])
    assert pd.isna(idx.iloc[2])
    assert pd.isna(idx.iloc[3])


def test_compute_team_indices_end_to_end():
    # batting: two players in team A, one in B
    batting = pd.DataFrame(
        {
            "name": ["alice", "bob", "carol"],
            "team": ["A", "A", "B"],
            "strike_rate": [120.0, 80.0, 90.0],
            "games": [5, 2, 3],
        }
    )
    # bowling: give alice and carol valid metrics, bob has no overs
    bowling = pd.DataFrame(
        {
            "name": ["alice", "bob", "carol"],
            "team": ["A", "A", "B"],
            "runs_less_wickets_per_over": [3.0, 0.0, 6.0],
            "games": [5, 2, 3],
        }
    )
    # fielding: points per game
    fielding = pd.DataFrame(
        {
            "name": ["alice", "bob", "carol"],
            "team": ["A", "A", "B"],
            "fielding_points_per_game": [4.0, 0.0, 2.0],
            "games": [5, 2, 3],
        }
    )

    teams = compute_team_indices(batting, bowling, fielding, games_threshold=0.5, bowling_index_cap=500.0)
    # team A should use only alice for batting (bob has 2 games; threshold 0.5*5=2.5)
    a_row = teams[teams["team"] == "A"].iloc[0]
    assert float(a_row["team_avg_strike_rate"]) == 120.0
    # team B batting mean is 90
    b_row = teams[teams["team"] == "B"].iloc[0]
    assert float(b_row["team_avg_strike_rate"]) == 90.0
    # overall index should be numeric
    assert not pd.isna(a_row["team_overall_index"]) 
    assert not pd.isna(b_row["team_overall_index"]) 
