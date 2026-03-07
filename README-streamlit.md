# Streamlit prototype — PlayHQ stats

Quick instructions to run the prototype locally.

Prerequisites
- Python 3.9+ (virtualenv recommended)
- Parquet files produced by `getstats.py` available under `./stats`

Install

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Run

```bash
streamlit run streamlit_app.py
```

Notes
- The prototype reads Parquet files from `./stats` and does not modify them.
- Use the sidebar to filter, highlight, and export results.
