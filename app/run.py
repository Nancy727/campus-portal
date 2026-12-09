"""Container entry point: start the Prometheus metrics server, then Streamlit, in ONE process.

Streamlit only runs main.py when a visitor opens a session, so starting metrics from the app code
left :8000 dark until the first student arrived, and Prometheus (and the "App down" alert) saw a healthy
container as down right after every deploy. Starting it here makes metrics available from second one.
Same process => the counters the app increments are the ones this server exports.
"""
import sys

from streamlit.web import cli

from core import metrics

if __name__ == "__main__":
    metrics.start()
    sys.argv = ["streamlit", "run", "main.py"]
    sys.exit(cli.main())
