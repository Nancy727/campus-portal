"""One-time process start-up: metrics server, DB schema, optional demo data."""
import os
import time
from pathlib import Path

import streamlit as st

from . import db, metrics


@st.cache_resource(show_spinner=False)
def boot():
    metrics.start()
    last_err = None
    for _ in range(15):
        try:
            db.init()
            break
        except Exception as e:  # DB not ready yet
            last_err = e
            time.sleep(2)
    else:
        # Raising means Streamlit does not cache the failure, so the next visit retries.
        raise RuntimeError(f"Database unavailable: {last_err}")

    if os.getenv("SEED_SAMPLE_DATA", "false").lower() == "true":
        _seed()
    return True


def _seed():
    import pandas as pd

    from . import results

    with db.cursor() as cur:
        cur.execute("SELECT COUNT(*) AS n FROM results")
        if cur.fetchone()["n"] > 0:
            return
    sample = Path(__file__).resolve().parent.parent / "sample_data" / "results.csv"
    if sample.exists():
        results.replace_all(pd.read_csv(sample, dtype=str))
