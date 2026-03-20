import glob
from typing import List, Optional

import pandas as pd
import numpy as np
import streamlit as st

from st_aggrid import AgGrid, GridOptionsBuilder, JsCode

from streamlit_helpers import load_stats, sample_preview, apply_filters
from team_index import compute_team_indices


def main() -> None:
    st.set_page_config(layout="wide")
    st.title("PlayHQ Stats — Streamlit Prototype")

    st.sidebar.header("Data source")
    load_mode = st.sidebar.selectbox("Load mode", ["All files", "Choose file"])

    stats_files = sorted(glob.glob("./stats/*.pq"))
    selected_files: Optional[List[str]] = None
    if load_mode == "Choose file":
        # show relative filenames for convenience
        rel_files = [f.replace("./", "") for f in stats_files]
        selected_rel = st.sidebar.multiselect("Files", rel_files, default=rel_files[:1])
        selected_files = [('./' + f) if not f.startswith('./') else f for f in selected_rel]

    if st.sidebar.button("Load data") or load_mode == "All files":
        if load_mode == "All files":
            df, numeric_cols = load_stats("./stats", files=None)
        else:
            # convert back to paths
            paths = [s for s in selected_files] if selected_files else []
            df, numeric_cols = load_stats("./stats", files=paths)

        if df is None or df.empty:
            st.warning("No data loaded — ensure there are .pq files in ./stats")
            return

        st.sidebar.markdown(f"Rows loaded: **{len(df):,}**")

        # View selector
        st.sidebar.header("View")
        view = st.sidebar.selectbox("View", ["Raw", "Bowling", "Batting", "Fielding", "Team Index", "MVP"]) 

        # Filters
        st.sidebar.header("Filters")
        team_filter = st.sidebar.text_input("Team filter (contains)")
        player_filter = st.sidebar.text_input("Player filter (contains)")

        highlight_col = st.sidebar.selectbox("Highlight column", ["(none)"] + list(df.columns))
        highlight_value = st.sidebar.text_input("Highlight value (contains)")

        # Apply text filters to raw data (numeric filtering will be applied to the displayed/aggregated view)
        filtered = apply_filters(df, team_filter=team_filter or None, player_filter=player_filter or None, numeric_filter_spec=None)

        # Aggregation helpers (implement logic from getstats.create_* functions)
        def agg_bowling(src: pd.DataFrame):
            cols = ['RUNS', 'WIDES', 'OVERS', 'WICKETS', 'NO_BALLS', 'MAIDENS', 'round']
            for c in cols:
                if c not in src.columns:
                    src[c] = 0
            bowling = src.groupby(['name', 'team']).agg(
                runs_incurred=('RUNS', 'sum'),
                wides_bowled=('WIDES', 'sum'),
                overs_bowled=('OVERS', 'sum'),
                wickets_taken=('WICKETS', 'sum'),
                no_balls_bowled=('NO_BALLS', 'sum'),
                maidens=('MAIDENS', 'sum'),
                games=('round', 'count')
            )
            bowling['economy'] = bowling['runs_incurred'] / bowling['overs_bowled']
            bowling['extras'] = bowling['wides_bowled'] + bowling['no_balls_bowled']
            bowling['extras_per_over'] = bowling['extras'] / bowling['overs_bowled']
            bowling['runs_less_extras_per_over'] = (bowling['runs_incurred'] - bowling['extras']) / bowling['overs_bowled']
            bowling['overs_per_wicket'] = bowling['overs_bowled'] / bowling['wickets_taken']
            bowling['runs_less_wickets_per_over'] = (bowling['runs_incurred'] - (bowling['wickets_taken'] * 3)) / bowling['overs_bowled']
            return bowling

        def agg_batting(src: pd.DataFrame):
            cols = ['TOTAL_RUNS', 'FOURS', 'SIXES', 'BALLS_FACED', 'STRIKE_RATE', 'round']
            for c in cols:
                if c not in src.columns:
                    src[c] = 0
            batting = src.groupby(['name', 'team']).agg(
                runs=('TOTAL_RUNS', 'sum'),
                fours=('FOURS', 'sum'),
                sixes=('SIXES', 'sum'),
                balls_faced=('BALLS_FACED', 'sum'),
                strike_rate=('STRIKE_RATE', 'mean'),
                games=('round', 'count')
            )
            batting['runs_per_ball'] = batting['runs'] / batting['balls_faced']
            batting['fours_per_game'] = batting['fours'] / batting['games']
            return batting

        def agg_fielding(src: pd.DataFrame):
            cols = ['TOTAL_CATCHES', 'TOTAL_RUN_OUTS', 'round']
            for c in cols:
                if c not in src.columns:
                    src[c] = 0
            fielding = src.groupby(['name', 'team']).agg(
                catches=('TOTAL_CATCHES', 'sum'),
                run_outs=('TOTAL_RUN_OUTS', 'sum'),
                games=('round', 'count')
            )
            # Compute total fielding points (catches + run outs) * 3
            fielding['fielding_points'] = (fielding['catches'] + fielding['run_outs']) * 3
            # Normalize by games to get per-game value
            # if games is zero, avoid division by zero by replacing with NaN then filling with 0
            fielding['fielding_points_per_game'] = fielding['fielding_points'] / fielding['games'].replace({0: np.nan})
            fielding['fielding_points_per_game'] = fielding['fielding_points_per_game'].fillna(0)
            return fielding

        # Build the display dataframe based on selected view
        if view == 'Raw':
            display_df = filtered.copy()
        elif view == 'Bowling':
            display_df = agg_bowling(filtered).reset_index()
        elif view == 'Batting':
            display_df = agg_batting(filtered).reset_index()
        elif view == 'Fielding':
            display_df = agg_fielding(filtered).reset_index()
        elif view == 'Team Index':
            # controls for team index
            st.sidebar.header("Team Index parameters")
            games_threshold = st.sidebar.slider("Games threshold (pct of team max)", min_value=0.0, max_value=1.0, value=0.5, step=0.05)
            bowling_cap = st.sidebar.number_input("Bowling index cap", value=500.0)
            w_batting = st.sidebar.number_input("Batting weight", value=0.4, min_value=0.0, max_value=1.0, step=0.05)
            w_bowling = st.sidebar.number_input("Bowling weight", value=0.4, min_value=0.0, max_value=1.0, step=0.05)
            w_fielding = st.sidebar.number_input("Fielding weight", value=0.2, min_value=0.0, max_value=1.0, step=0.05)

            batting_agg = agg_batting(filtered)
            bowling_agg = agg_bowling(filtered)
            fielding_agg = agg_fielding(filtered)

            teams_df = compute_team_indices(
                batting_agg,
                bowling_agg,
                fielding_agg,
                games_threshold=games_threshold,
                bowling_index_cap=bowling_cap,
                drop_zero_games=True,
                weights={"batting": w_batting, "bowling": w_bowling, "fielding": w_fielding},
            )

            # remove internal player count columns — not needed in the UI
            drop_cols = [
                "players_total",
                "players_used_batting",
                "players_used_bowling",
                "players_used_fielding",
            ]
            display_df = teams_df.drop(columns=[c for c in drop_cols if c in teams_df.columns]).copy()
        elif view == 'MVP':
            # Compute aggregates needed for MVP (match getstats.py logic)
            batting_agg = agg_batting(filtered)
            bowling_agg = agg_bowling(filtered)
            fielding_agg = agg_fielding(filtered)

            # Union of players across aggregates
            players_index = batting_agg.index.union(bowling_agg.index).union(fielding_agg.index)

            points = pd.DataFrame(index=players_index)
            points['batting'] = batting_agg['runs'].reindex(players_index).fillna(0)
            points['bowling'] = bowling_agg['wickets_taken'].reindex(players_index).fillna(0) * 10
            # getstats.py uses catches * 5 for fielding contribution
            # ensure 'catches' exists on fielding_agg
            catches = fielding_agg['catches'] if 'catches' in fielding_agg.columns else pd.Series(0, index=fielding_agg.index)
            points['fielding'] = catches.reindex(players_index).fillna(0) * 5
            points['total'] = points.sum(axis=1)

            display_df = points.reset_index().rename(columns={'level_0': 'name', 'level_1': 'team'})
        else:
            display_df = filtered.copy()

        # After aggregation, allow numeric filtering based on the columns present in the displayed view
        display_df = display_df.replace([np.inf, -np.inf], 0)
        display_df = display_df.fillna(0)

        disp_num_cols = display_df.select_dtypes(include=["number"]).columns.tolist()
        num_choice = ["(none)"] + disp_num_cols
        numeric_col = st.sidebar.selectbox("Numeric column", num_choice)
        op = st.sidebar.selectbox("Operator", [">", "<", ">=", "<=", "between"]) if numeric_col != "(none)" else None
        val1 = None
        val2 = None
        if numeric_col != "(none)":
            val1 = st.sidebar.number_input("Value", value=0.0, format="%f")
            if op == "between":
                val2 = st.sidebar.number_input("Value 2", value=val1, format="%f")

            try:
                series = pd.to_numeric(display_df[numeric_col], errors="coerce").fillna(0)
            except Exception:
                series = pd.Series([0] * len(display_df))

            if op == ">":
                display_df = display_df[series > float(val1)]
            elif op == "<":
                display_df = display_df[series < float(val1)]
            elif op == ">=":
                display_df = display_df[series >= float(val1)]
            elif op == "<=":
                display_df = display_df[series <= float(val1)]
            elif op == "between":
                v1 = float(val1)
                v2 = float(val2)
                low, high = (v1, v2) if v1 <= v2 else (v2, v1)
                display_df = display_df[(series >= low) & (series <= high)]

        # Round numeric columns to whole numbers and ensure integers where possible
        num_cols = display_df.select_dtypes(include=["number"]).columns.tolist()
        if num_cols:
            for col in num_cols:
                try:
                    display_df[col] = pd.to_numeric(display_df[col], errors="coerce").fillna(0).round(0).astype(int)
                except Exception:
                    display_df[col] = pd.to_numeric(display_df[col], errors="coerce").fillna(0).round(0)

        # Compute highlight flag on the displayed dataframe
        if highlight_col and highlight_col != "(none)" and highlight_value:
            try:
                if highlight_col in display_df.columns:
                    display_df["_highlight"] = display_df[highlight_col].astype(str).str.contains(highlight_value, case=False, na=False)
                else:
                    display_df["_highlight"] = False
            except Exception:
                display_df["_highlight"] = False
        else:
            display_df["_highlight"] = False

        st.sidebar.markdown("---")
        st.sidebar.download_button("Export CSV (filtered)", data=display_df.to_csv(index=False), file_name="stats_filtered.csv", mime="text/csv")

        st.header("Summary")
        col1, col2, col3 = st.columns([1, 1, 2])
        col1.metric("Rows (filtered)", f"{len(filtered):,}")
        col2.metric("Distinct teams", f"{filtered['team'].nunique() if 'team' in filtered.columns else 0}")
        # Show a sample numeric column range from the displayed dataframe if available
        disp_num_cols = display_df.select_dtypes(include=["number"]).columns.tolist()
        if disp_num_cols:
            sample_col = disp_num_cols[0]
            rmin = display_df[sample_col].min()
            rmax = display_df[sample_col].max()
            col3.write(f"Numeric sample `{sample_col}` range: {rmin} — {rmax}")

        st.header("Interactive table")
        # Build AgGrid options and apply a small highlight style when _highlight is True
        builder = GridOptionsBuilder.from_dataframe(display_df)
        builder.configure_pagination(paginationAutoPageSize=False, paginationPageSize=100)
        builder.configure_default_column(sortable=True, filter=True, resizable=True)

        # JavaScript for conditional cell style
        highlight_js = JsCode(
            "function(params) { if(params.data && params.data._highlight) { return {'background-color':'#b2f7b2', 'color':'#000000'} } return null }"
        )

        for c in display_df.columns:
            # hide internal highlight column
            if c == '_highlight':
                builder.configure_column(c, hide=True)
                continue
            builder.configure_column(c, cellStyle=highlight_js)

        gridOptions = builder.build()

        # Determine a reasonable grid height so pagination shows more rows without page scroll
        row_count = len(display_df)
        row_height = 30
        header_height = 60
        # target height grows with rows but is capped
        height = min(max(300, row_count * row_height + header_height), 1400)

        grid_response = AgGrid(
            display_df,
            gridOptions=gridOptions,
            update_on="selection_changed",
            allow_unsafe_jscode=True,
            fit_columns_on_grid_load=True,
            height=height,
        )

        selected = grid_response.get("selected_rows", []) if isinstance(grid_response, dict) else []
        if selected:
            st.write(f"Selected rows: {len(selected)}")
            sel_df = pd.DataFrame(selected).drop(columns=["_selectedRowNodeInfo"], errors="ignore")
            st.download_button("Export selection (CSV)", data=sel_df.to_csv(index=False), file_name="selection.csv", mime="text/csv")
            st.text_area("Selection CSV (copy)", value=sel_df.to_csv(index=False), height=150)


if __name__ == "__main__":
    main()
